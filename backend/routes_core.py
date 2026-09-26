"""Core API routes. Owner: Aditya. Contract: docs/PLAN.md Part D (Journey JSON)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

import flags as flag_engine
import effects as effect_ledger
import similarity
import targets as target_engine
from db import get_session
from models import DIMENSIONS, MONTHS, Avlokan, Flag, Intervention, Note, SelfCheck, Student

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
def perception_gap(student_id: str):
    _todo("perception_gap")  # selfcheck storage + gap calc (Aditya); theme tagging in ai/selfcheck.py (Om)


@router.post("/selfcheck")
def add_selfcheck(payload: dict):
    _todo("add_selfcheck")


@router.get("/insights/effects")
def effects(session: Session = Depends(get_session)):
    """Intervention Effect Ledger (D): per intervention type, change on the struggling area vs similar unhelped
    students (previous cohort), with n and recovery rates. Indicative only."""
    return effect_ledger.ledger(session)


@router.get("/insights/fairness")
def fairness():
    _todo("fairness")  # fairness.py (stretch)
