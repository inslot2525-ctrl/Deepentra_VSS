"""Core API routes. Owner: Aditya. Contract: docs/PLAN.md Part D (Journey JSON)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

import flags as flag_engine
import effects as effect_ledger
import fairness as fairness_audit
import perception
import review as review_cycle
import similarity
import targets as target_engine
from db import get_session
from models import CONDUCT, DECISIONS, DIMENSIONS, MONTHS, Avlokan, Flag, Intervention, Note, SelfCheck, Student

router = APIRouter(tags=["core"])

STUDENT_FIELDS = ("id", "alias", "hostel", "gender", "year", "course")   # archetype is eval-only, never exposed


def _todo(name: str):
    raise HTTPException(status_code=501, detail=f"TODO: {name}")


def _student_dict(st: Student) -> dict:
    return {f: getattr(st, f) for f in STUDENT_FIELDS}


# ---- P1 / P2 ----
@router.get("/students")
def list_students(hostel: str = "", year: str = "", cohort: str = "current",
                  session: Session = Depends(get_session)):
    q = select(Student).where(Student.cohort == cohort)
    if hostel:
        q = q.where(Student.hostel == hostel)
    if year:
        q = q.where(Student.year == year)
    students = session.exec(q.order_by(Student.id)).all()
    open_flags = {}
    for f in session.exec(select(Flag).where(Flag.status == "open")).all():
        open_flags[f.student_id] = open_flags.get(f.student_id, 0) + 1
    return [{**_student_dict(s), "open_flags": open_flags.get(s.id, 0)} for s in students]


@router.get("/students/{student_id}/journey")
def journey(student_id: str, session: Session = Depends(get_session)):
    """Returns the Journey JSON: student, months, series, flags, interventions, notes, selfchecks, targets."""
    st = session.get(Student, student_id)
    if st is None:
        raise HTTPException(status_code=404, detail=f"Student {student_id} not found")

    rows = {r.month: r for r in session.exec(select(Avlokan).where(Avlokan.student_id == student_id)).all()}
    series = {d: [getattr(rows[m], d) if m in rows else None for m in MONTHS] for d in DIMENSIONS}

    def by_student(model):
        return session.exec(select(model).where(model.student_id == student_id)).all()

    flags = [f.model_dump(exclude={"student_id"}) for f in by_student(Flag)]
    interventions = [i.model_dump(include={"month", "type", "note", "by"}) for i in by_student(Intervention)]
    notes = [n.model_dump(include={"month", "text_mr", "text_en", "source"}) for n in by_student(Note)]
    selfchecks = [c.model_dump(exclude={"id", "student_id"}) for c in by_student(SelfCheck)]

    return {
        "student": _student_dict(st),
        "months": MONTHS,
        "series": series,                    # None = record missing for that month
        "missing_months": [m for m in MONTHS if m not in rows],
        "conduct": {"incidents": [(rows[m].conduct_incidents or 0) if m in rows else None for m in MONTHS],
                    "notes": [rows[m].conduct_note if m in rows else None for m in MONTHS]},
        "flags": flags,                      # filled by flags.py (P2)
        "interventions": interventions,
        "notes": notes,
        "selfchecks": selfchecks,
        "targets": target_engine.targets_for(session, student_id),
    }


@router.get("/flags")
def list_flags(status: str = "open", type: str = "", session: Session = Depends(get_session)):
    """Flag queue. Ordered by the student's number of open flags, then persistence (months covered): shown openly,
    never as a score. Each item carries the evidence (months, values, rule) and the student's basic info."""
    q = select(Flag)
    if status:
        q = q.where(Flag.status == status)
    if type:
        q = q.where(Flag.type == type)
    items = session.exec(q).all()
    students = {s.id: s for s in session.exec(select(Student).where(Student.cohort == "current")).all()}
    open_count = {}
    for f in session.exec(select(Flag).where(Flag.status == "open")).all():
        open_count[f.student_id] = open_count.get(f.student_id, 0) + 1
    items = [f for f in items if f.student_id in students]
    items.sort(key=lambda f: (-open_count.get(f.student_id, 0), -len(f.months), f.student_id))
    return [{**f.model_dump(), "student": _student_dict(students[f.student_id]),
             "student_open_flags": open_count.get(f.student_id, 0)} for f in items]


@router.post("/flags/{flag_id}/dismiss")
def dismiss_flag(flag_id: int, payload: dict, session: Session = Depends(get_session)):
    """Body: {"reason": "..."}. A reason is required, so the mentor's judgement is recorded, not just hidden."""
    reason = (payload.get("reason") or "").strip()
    if not reason:
        raise HTTPException(status_code=422, detail="A dismiss reason is required")
    f = session.get(Flag, flag_id)
    if f is None:
        raise HTTPException(status_code=404, detail=f"Flag {flag_id} not found")
    f.status, f.dismiss_reason = "dismissed", reason
    session.add(f)
    session.commit()
    session.refresh(f)
    return f


@router.post("/flags/recompute")
def recompute_flags(student_id: str = "", session: Session = Depends(get_session)):
    """Re-run the flag engine (one student, or the whole current cohort). Dismissed flags stay dismissed."""
    if student_id:
        return {"student_id": student_id, "flags": len(flag_engine.recompute_student(session, student_id))}
    return {"flags": flag_engine.recompute_all(session)}


INTERVENTION_TYPES = {"yoga_buddy", "mentor_call", "study_group", "parent_call", "other"}


@router.post("/interventions")
def add_intervention(payload: dict, session: Session = Depends(get_session)):
    """Body: {student_id, month, type, note?, by?}. Re-runs that student's flags so
    'improved after intervention' can appear once later months exist."""
    sid, month, itype = payload.get("student_id"), payload.get("month"), payload.get("type")
    if session.get(Student, sid) is None:
        raise HTTPException(status_code=404, detail=f"Student {sid} not found")
    if month not in MONTHS:
        raise HTTPException(status_code=422, detail=f"month must be one of {MONTHS}")
    if itype not in INTERVENTION_TYPES:
        raise HTTPException(status_code=422, detail=f"type must be one of {sorted(INTERVENTION_TYPES)}")
    iv = Intervention(student_id=sid, month=month, type=itype, note=payload.get("note", ""), by=payload.get("by", ""))
    session.add(iv)
    session.commit()
    session.refresh(iv)
    out = iv.model_dump()
    flag_engine.recompute_student(session, sid)
    return out


# ---- P3 / P4 ----
@router.get("/students/{student_id}/lookalikes")
def lookalikes(student_id: str, k: int = 5, upto: str = "", session: Session = Depends(get_session)):
    """Look-alike Journeys (C): past students whose journey matched this one up to `upto` (default: end of the
    latest open decline flag), what happened next on the key dimension, and which interventions they got.
    Context only, never a prediction."""
    if session.get(Student, student_id) is None:
        raise HTTPException(status_code=404, detail=f"Student {student_id} not found")
    if upto and upto not in MONTHS:
        raise HTTPException(status_code=422, detail=f"upto must be one of {MONTHS}")
    return similarity.lookalikes(session, student_id, k=k, upto=upto or None)


@router.get("/students/{student_id}/target")
def targets(student_id: str, session: Session = Depends(get_session)):
    """Next-Month Target (I): for each open concern flag, the value next month that would clear it, and whether
    it was met if that month's record already exists. Goals, not orders."""
    if session.get(Student, student_id) is None:
        raise HTTPException(status_code=404, detail=f"Student {student_id} not found")
    return target_engine.targets_for(session, student_id)


@router.get("/students/{student_id}/gap")
def perception_gap(student_id: str, session: Session = Depends(get_session)):
    """Perception Gap (H): the student's self-ratings vs the register on the same 3-level scale (relative to hostel
    peers), with conversation starters where they differ by 2 levels, plus the student's own words."""
    if session.get(Student, student_id) is None:
        raise HTTPException(status_code=404, detail=f"Student {student_id} not found")
    return perception.gaps_for(session, student_id)


def _tag_selfcheck(text_mr: str, text_en: str) -> dict:
    """Theme tagging is Om's (ai/selfcheck.py). Expected: tag(text: str) -> {hard_thing_en, themes[], ...}.
    A tagging failure (no key, rate limit, stub) never blocks saving the student's self-check."""
    text = (text_mr or text_en or "").strip()
    if not text:
        return {}
    try:
        from ai import selfcheck as ai_selfcheck
        tag = getattr(ai_selfcheck, "tag", None)
        return tag(text) if tag else {}
    except Exception as e:  # noqa: BLE001
        return {"tagging_error": str(e)[:200]}


@router.post("/selfcheck")
def add_selfcheck(payload: dict, session: Session = Depends(get_session)):
    """Body: {student_id, month, yoga_self: 1-3, studies_self: 1-3, hard_thing_mr?, hard_thing_en?}.
    One self-check per student per month (a resubmission replaces it). Themes are tagged if the AI tagger exists."""
    sid, month = payload.get("student_id"), payload.get("month")
    if session.get(Student, sid) is None:
        raise HTTPException(status_code=404, detail=f"Student {sid} not found")
    if month not in MONTHS:
        raise HTTPException(status_code=422, detail=f"month must be one of {MONTHS}")
    ratings = {k: payload.get(k) for k in ("yoga_self", "studies_self")}
    if any(v not in (1, 2, 3) for v in ratings.values()):
        raise HTTPException(status_code=422, detail="yoga_self and studies_self must be 1, 2 or 3")
    mr, en = payload.get("hard_thing_mr") or "", payload.get("hard_thing_en") or ""
    tags = _tag_selfcheck(mr, en)
    sc = session.exec(select(SelfCheck).where(SelfCheck.student_id == sid, SelfCheck.month == month)).first()
    sc = sc or SelfCheck(student_id=sid, month=month, **ratings)
    sc.yoga_self, sc.studies_self = ratings["yoga_self"], ratings["studies_self"]
    sc.hard_thing_mr = mr
    sc.hard_thing_en = en or tags.get("hard_thing_en", "")
    sc.themes = tags.get("themes", [])
    session.add(sc)
    session.commit()
    session.refresh(sc)
    return {**sc.model_dump(), "tagging": {k: v for k, v in tags.items() if k not in ("hard_thing_en", "themes")},
            "gap": perception.gaps_for(session, sid)}


@router.get("/insights/effects")
def effects(session: Session = Depends(get_session)):
    """Intervention Effect Ledger (D): per intervention type, change on the struggling area vs similar unhelped
    students (previous cohort), with n and recovery rates. Indicative only."""
    return effect_ledger.ledger(session)


@router.get("/insights/fairness")
def fairness(session: Session = Depends(get_session)):
    """Fairness parity (G): share of students with an open concern flag per hostel / gender / year / course, vs
    overall. Highlights groups above the configured ratio (n >= 5). Audits the rules, not the students."""
    return fairness_audit.parity(session)


# ---- VSS review cycle: monthly grade card -> six-month review -> mentor decision (review.py) ----
def _require_student(session: Session, sid: str):
    if session.get(Student, sid) is None:
        raise HTTPException(status_code=404, detail=f"Student {sid} not found")


@router.get("/students/{student_id}/grade-card")
def grade_card(student_id: str, month: str = "", session: Session = Depends(get_session)):
    """Cumulative monthly grade card as of `month` (default: latest). Flags use data up to that month only,
    with what's new / continuing / cleared since the previous month."""
    _require_student(session, student_id)
    if month and month not in MONTHS:
        raise HTTPException(status_code=422, detail=f"month must be one of {MONTHS}")
    return review_cycle.grade_card(session, student_id, month or None)


@router.get("/students/{student_id}/review")
def six_month_review(student_id: str, session: Session = Depends(get_session)):
    """Six-month review readiness: VSS criteria (OK / Watch / Concern, with evidence) and an ADVISORY suggestion
    (Continue / Continue with support plan / Discuss at interview), plus the mentor's latest decision if any."""
    _require_student(session, student_id)
    return review_cycle.review_readiness(session, student_id)


@router.get("/reviews")
def review_queue(session: Session = Depends(get_session)):
    """All current students for the six-month review: undecided first, then Discuss → Support plan → Continue."""
    return review_cycle.review_queue(session)


@router.post("/students/{student_id}/decision")
def record_decision(student_id: str, payload: dict, session: Session = Depends(get_session)):
    """The mentor's decision. Body: {decision: continue|continue_with_conditions|not_continue, report (required,
    20+ chars), conditions (required for continue_with_conditions), decided_by}. Stored with the suggestion shown."""
    _require_student(session, student_id)
    decision, report = payload.get("decision"), (payload.get("report") or "").strip()
    conditions = (payload.get("conditions") or "").strip()
    if decision not in DECISIONS:
        raise HTTPException(status_code=422, detail=f"decision must be one of {DECISIONS}")
    if len(report) < 20:
        raise HTTPException(status_code=422, detail="A written report (at least 20 characters) is required")
    if decision == "continue_with_conditions" and not conditions:
        raise HTTPException(status_code=422, detail="Conditions are required for 'continue_with_conditions'")
    d = review_cycle.record_decision(session, student_id, decision, report, conditions, payload.get("decided_by", ""))
    return d.model_dump()


@router.get("/students/{student_id}/decision")
def list_decisions(student_id: str, session: Session = Depends(get_session)):
    _require_student(session, student_id)
    from models import MentorDecision
    return [d.model_dump() for d in session.exec(select(MentorDecision).where(MentorDecision.student_id == student_id)
                                                 .order_by(MentorDecision.id.desc())).all()]


# ---- dashboard helpers ----
@router.get("/insights/trends")
def cohort_trends(session: Session = Depends(get_session)):
    """Monthly cohort averages per dimension (current cohort) and concern flags raised per month, by type."""
    import statistics
    ids = session.exec(select(Student.id).where(Student.cohort == "current")).all()
    rows = session.exec(select(Avlokan).where(Avlokan.student_id.in_(ids))).all()
    averages = []
    for m in MONTHS:
        mr = [r for r in rows if r.month == m]
        averages.append({"month": m, "records": len(mr),
                         **{d: round(statistics.mean(v for r in mr if (v := getattr(r, d)) is not None), 1)
                            for d in DIMENSIONS if any(getattr(r, d) is not None for r in mr)},
                         "conduct_incidents": sum((r.conduct_incidents or 0) for r in mr)})
    raised = {m: {} for m in MONTHS}
    for f in session.exec(select(Flag).where(Flag.student_id.in_(ids))).all():
        if not f.months or f.type == "improved_after_intervention":
            continue
        # the month the flag first became true: a decline needs its 3rd month, a sudden change its 2nd,
        # a conduct concern its 2nd incident month (or the month of a 2+ incident), missing participation its 1st
        raised_at = {"repeated_decline": min(2, len(f.months) - 1), "sudden_change": 1,
                     "conduct_concern": 1 if len(f.months) > 1 else 0}.get(f.type, 0)
        month = f.months[min(raised_at, len(f.months) - 1)]
        raised[month][f.type] = raised[month].get(f.type, 0) + 1
    return {"averages": averages, "flags_raised": [{"month": m, **raised[m]} for m in MONTHS]}


@router.get("/insights/eval")
def eval_report():
    """The latest flag accuracy report (python eval.py) and the robustness proof (python eval.py --robustness)."""
    import json
    import os
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
    out = {}
    try:
        with open(os.path.join(base, "eval_report.json"), encoding="utf-8") as f:
            out["report"] = json.load(f)
    except OSError:
        out["report"] = None
    try:
        with open(os.path.join(base, "proof.md"), encoding="utf-8") as f:
            out["proof_md"] = f.read()
    except OSError:
        out["proof_md"] = None
    return out
