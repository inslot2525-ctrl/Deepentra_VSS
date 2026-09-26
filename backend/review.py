"""VSS review cycle: monthly grade cards -> six-month review -> the mentor's decision. Owner: Aditya.

How VSS works (from a VSS member): every month a grade card is produced; the cards accumulate over six months;
at the six-month re-interview the mentor decides whether the student stays, and writes a report.

1. grade_card(sid, month): the cumulative card as of that month. Flags are computed with data up to that month
   only, so they appear, continue and clear month by month as reports come in.
2. review_readiness(sid): at the end of the cycle, a checklist against VSS's criteria (attendance, conduct,
   academics, participation, records), each OK / Watch / Concern with evidence, and an ADVISORY suggestion:
       Continue  |  Continue with support plan  |  Discuss at interview
   The system never suggests expulsion and never decides: "Discuss at interview" is its strongest output.
3. record_decision(...): the mentor's decision (continue / continue with conditions / not continue) with a required
   written report, stored next to the suggestion that was shown (audit trail).
"""
import statistics
from datetime import datetime, timezone
from types import SimpleNamespace

from sqlmodel import Session, select

import flags as flag_engine
from flags import CFG, LABEL
from models import (CONDUCT, CYCLE, DECISIONS, DIMENSIONS, MONTHS, Avlokan, Intervention, MentorDecision,
                    Student)
from targets import _goal

CONCERN_TYPES = ("repeated_decline", "sudden_change", "missing_participation", "conduct_concern")
PARTICIPATION = ["yoga_days", "earn_learn_hrs", "volunteering_count", "duty_completion_pct"]
SUGGESTION_LABEL = {"continue": "Continue", "continue_with_support_plan": "Continue with support plan",
                    "discuss_at_interview": "Discuss at interview"}
COMPATIBLE = {"continue": {"continue"},
              "continue_with_support_plan": {"continue", "continue_with_conditions"},
              "discuss_at_interview": set(DECISIONS)}


def _rows(session: Session, sid: str) -> dict:
    return {r.month: r for r in session.exec(select(Avlokan).where(Avlokan.student_id == sid)).all()}


def _last_month(rows: dict) -> str:
    present = [m for m in MONTHS if m in rows]
    return present[-1] if present else MONTHS[0]


# ---------------------------------------------------------------- 1. monthly grade card
def grade_card(session: Session, sid: str, month: str | None = None) -> dict:
    """Each flag on the card is 'active' or 'resolved' AS OF this month: a concern resolves when the latest value
    is back at its Next-Month goal. So flags appear, stay active and resolve month by month as reports come in."""
    rows = _rows(session, sid)
    month = month if month in MONTHS else _last_month(rows)
    i = MONTHS.index(month)
    months = MONTHS[:i + 1]

    def card_flags(upto_i):
        upto = MONTHS[upto_i]
        asof_rows = {m: r for m, r in rows.items() if MONTHS.index(m) <= upto_i}
        out = []
        for f in flag_engine.compute(session, sid, upto=upto):
            state = ("positive" if f["type"] == "improved_after_intervention"
                     else "resolved" if _resolved(f, asof_rows) else "active")
            out.append({**f, "state": state})
        return out

    now = card_flags(i)
    before = card_flags(i - 1) if i > 0 else []
    key = lambda f: (f["type"], f["dimension"])
    prev_state = {key(f): f["state"] for f in before}
    new = [f for f in now if key(f) not in prev_state]
    resolved_now = [f for f in now if f["state"] == "resolved" and prev_state.get(key(f)) == "active"]
    still_active = [f for f in now if f["state"] == "active" and key(f) in prev_state]

    this = rows.get(month)
    prev = rows.get(MONTHS[i - 1]) if i > 0 else None
    this_month = {d: {"value": getattr(this, d) if this else None,
                      "change": (getattr(this, d) - getattr(prev, d))
                      if this and prev and getattr(this, d) is not None and getattr(prev, d) is not None else None}
                  for d in DIMENSIONS}
    active = [f for f in now if f["state"] == "active"]
    return {
        "student_id": sid, "cycle": CYCLE, "month": month, "months_covered": months,
        "record_present": this is not None,
        "table": {d: [getattr(rows[m], d) if m in rows else None for m in months] for d in DIMENSIONS},
        "conduct": {"incidents": [(rows[m].conduct_incidents or 0) if m in rows else None for m in months],
                    "notes": [rows[m].conduct_note if m in rows else None for m in months]},
        "this_month": this_month,
        "flags": now,                                           # each with state: active | resolved | positive
        "changes": {"new": new, "still_active": still_active, "resolved_this_month": resolved_now},
        "summary": (f"{month} grade card ({len(months)} of 6 months): {len(active)} active concern(s); "
                    f"{len(new)} new, {len(resolved_now)} resolved this month."),
    }


# ---------------------------------------------------------------- 2. six-month review readiness
def _resolved(f: dict, rows: dict) -> bool:
    """A decline/participation concern counts as resolved if the latest value is back at its Next-Month goal."""
    if f["dimension"] not in DIMENSIONS:
        return False
    goal = _goal(SimpleNamespace(**f))
    latest = next((getattr(rows[m], f["dimension"]) for m in reversed(MONTHS) if m in rows
                   and getattr(rows[m], f["dimension"]) is not None), None)
    return goal is not None and latest is not None and latest >= goal


def _criterion(name, status, evidence):
    return {"criterion": name, "status": status, "evidence": evidence}


def review_readiness(session: Session, sid: str) -> dict:
    rows = _rows(session, sid)
    flags = flag_engine.compute(session, sid)
    ivs = session.exec(select(Intervention).where(Intervention.student_id == sid)).all()
    concerns = [f for f in flags if f["type"] in CONCERN_TYPES]
    improved = [f for f in flags if f["type"] == "improved_after_intervention"]
    last2 = set(MONTHS[-2:])
    cfg = CFG["review"]
    crit = []

    # Attendance
    att = [getattr(rows[m], "class_attendance_pct") for m in MONTHS if m in rows
           and getattr(rows[m], "class_attendance_pct") is not None]
    att3 = statistics.mean(att[-3:]) if att else None
    att_flags = [f for f in concerns if f["dimension"] == "class_attendance_pct"]
    unresolved = [f for f in att_flags if not _resolved(f, rows)]
    status = ("Concern" if att3 is None or att3 < cfg["attendance_concern_pct"] or unresolved
              else "Watch" if att3 < cfg["attendance_ok_pct"] or att_flags else "OK")
    crit.append(_criterion("Attendance", status, (f"last 3 months average {att3:.0f}%" if att3 is not None else "no data")
                           + ("; " + "; ".join(f["rule"] for f in att_flags) if att_flags else "")))

    # Conduct
    inc = [(m, rows[m].conduct_incidents or 0, rows[m].conduct_note) for m in MONTHS if m in rows]
    total = sum(n for _, n, _ in inc)
    cflag = [f for f in concerns if f["type"] == "conduct_concern"]
    status = "Concern" if cflag else ("Watch" if total else "OK")
    ev = cflag[0]["rule"] if cflag else (
        "one incident: " + "; ".join(f"{m}: {note}" for m, n, note in inc if n) if total else "no incidents recorded")
    crit.append(_criterion("Conduct", status, ev))

    # Academics
    ac = [getattr(rows[m], "academics_pct") for m in MONTHS if m in rows and getattr(rows[m], "academics_pct") is not None]
    ac_flags = [f for f in concerns if f["dimension"] == "academics_pct"]
    unresolved = [f for f in ac_flags if not _resolved(f, rows)]
    dipped = bool(ac) and ac[-1] < max(ac) - 5
    status = "Concern" if unresolved else ("Watch" if ac_flags or dipped else "OK")
    ev = f"{' → '.join(f'{v:g}' for v in ac)}" if ac else "no data"
    if ac_flags:
        ev += "; " + "; ".join(f["rule"] for f in ac_flags) + ("" if unresolved else " (since recovered)")
    crit.append(_criterion("Academics", status, ev))

    # Participation (yoga, Earn & Learn, volunteering, hostel duty)
    p_flags = [f for f in concerns if f["dimension"] in PARTICIPATION]
    recent_missing = [f for f in p_flags if f["type"] == "missing_participation" and last2 & set(f["months"])]
    unresolved = [f for f in p_flags if f["type"] != "missing_participation" and not _resolved(f, rows)]
    status = "Concern" if recent_missing or unresolved else ("Watch" if p_flags else "OK")
    ev = "; ".join(f["rule"] for f in (recent_missing or unresolved or p_flags)) or "steady participation"
    if p_flags and not (recent_missing or unresolved):
        ev += " (since recovered" + (f": {improved[0]['rule']}" if improved else "") + ")"
    crit.append(_criterion("Participation (yoga, Earn & Learn, volunteering, duty)", status, ev))

    # Records
    missing = [m for m in MONTHS if m not in rows]
    status = "OK" if not missing else ("Watch" if len(missing) == 1 else "Concern")
    crit.append(_criterion("Monthly records", status,
                           "all 6 months recorded" if not missing else f"missing: {', '.join(missing)}"))

    # Advisory suggestion (transparent rule, printed with the result)
    n_concern = sum(c["status"] == "Concern" for c in crit)
    n_watch = sum(c["status"] == "Watch" for c in crit)
    if n_concern:
        sugg = "discuss_at_interview"
        because = [f"{c['criterion']}: {c['evidence']}" for c in crit if c["status"] == "Concern"]
    elif n_watch and (ivs or n_watch >= 2):
        sugg = "continue_with_support_plan"
        because = [f"{c['criterion']}: {c['evidence']}" for c in crit if c["status"] == "Watch"]
        if ivs:
            because.append("keep the support that is in place: " + ", ".join(
                f"{iv.type.replace('_', ' ')} ({iv.month})" for iv in ivs))
    else:
        sugg = "continue"
        because = ["no concerns in the six-month record"] if not n_watch else \
                  [f"{c['criterion']}: {c['evidence']}" for c in crit if c["status"] == "Watch"]

    latest = session.exec(select(MentorDecision).where(MentorDecision.student_id == sid)
                          .order_by(MentorDecision.id.desc())).first()
    return {
        "student_id": sid, "cycle": CYCLE,
        "criteria": crit,
        "suggestion": sugg, "suggestion_label": SUGGESTION_LABEL[sugg], "because": because,
        "rule": ("Any Concern → Discuss at interview; otherwise any Watch with an intervention in place, or 2+ "
                 "Watch → Continue with support plan; otherwise Continue."),
        "advisory_note": ("Advisory only. The system never recommends discontinuation and never decides: "
                          "the mentor decides after the interview and writes the report."),
        "decision": latest.model_dump() if latest else None,
    }


# ---------------------------------------------------------------- 3. the mentor's decision
def record_decision(session: Session, sid: str, decision: str, report: str, conditions: str = "",
                    decided_by: str = "") -> MentorDecision:
    shown = review_readiness(session, sid)["suggestion"]
    d = MentorDecision(student_id=sid, decision=decision, report=report.strip(), conditions=conditions.strip(),
                       decided_by=decided_by, decided_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                       suggestion_shown=shown, differs_from_suggestion=decision not in COMPATIBLE[shown])
    session.add(d)
    session.commit()
    session.refresh(d)
    return d


def review_queue(session: Session) -> list[dict]:
    order = {"discuss_at_interview": 0, "continue_with_support_plan": 1, "continue": 2}
    out = []
    for st in session.exec(select(Student).where(Student.cohort == "current")).all():
        r = review_readiness(session, st.id)
        out.append({"student": {"id": st.id, "alias": st.alias, "hostel": st.hostel, "year": st.year},
                    "suggestion": r["suggestion"], "suggestion_label": r["suggestion_label"],
                    "criteria": {c["criterion"].split(" (")[0]: c["status"] for c in r["criteria"]},
                    "decision": r["decision"]["decision"] if r["decision"] else None})
    out.sort(key=lambda x: (x["decision"] is not None, order[x["suggestion"]], x["student"]["id"]))
    return out
