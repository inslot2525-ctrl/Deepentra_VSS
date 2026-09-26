"""Next-Month Target (I), docs/PLAN.md Part E. Owner: Aditya.

For each open concern flag: what value next month would clear it, stated as a goal, never as "the student must".
If next month's record already exists, report whether the goal was met, so mentors can see the loop close.

Goals (raw units, rounded up to whole numbers):
- repeated_decline / sudden_change: recover at least halfway from the low back to the pre-fall level.
  For yoga days, the goal is capped at the humane goal in config.yaml (12 days), since halfway can be demanding.
- missing_participation: yoga -> the humane goal; Earn & Learn -> any hours (>= 4); volunteering -> at least 1;
  missing record -> submit that month's Avlokan record.
- improved_after_intervention: positive, so no target.
One target per dimension: taken from the flag on that dimension that ends latest (the most current concern).
"""
import math

from sqlmodel import Session, select

from flags import CFG, LABEL
from models import DIMENSIONS, MONTHS, Avlokan, Flag

UNIT = {"academics_pct": "%", "class_attendance_pct": "%", "yoga_days": " yoga days", "earn_learn_hrs": " hours",
        "volunteering_count": " activities", "duty_completion_pct": "%"}
EARN_LEARN_MIN = 4
NEXT_AFTER_DATA = "Jan"          # the month after the last Avlokan month (Dec)


def _goal(flag: Flag) -> int | None:
    humane = CFG["targets"]["humane_yoga_goal_days"]
    vals = [v for v in flag.values if v is not None]
    d = flag.dimension
    if flag.type in ("repeated_decline", "sudden_change") and vals:
        high, low = max(vals), vals[-1]
        goal = math.ceil(low + 0.5 * (high - low))
        if d == "yoga_days":
            goal = min(goal, humane)
        return max(goal, math.ceil(low) + 1)
    if flag.type == "missing_participation":
        return {"yoga_days": humane, "earn_learn_hrs": EARN_LEARN_MIN, "volunteering_count": 1}.get(d)
    return None


def targets_for(session: Session, student_id: str) -> list[dict]:
    rows = {r.month: r for r in session.exec(select(Avlokan).where(Avlokan.student_id == student_id)).all()}
    flags = session.exec(select(Flag).where(Flag.student_id == student_id, Flag.status == "open")).all()
    latest = {}                                          # dimension -> the flag that ends latest
    for f in flags:
        if f.type == "improved_after_intervention" or not f.months:
            continue
        end = MONTHS.index(f.months[-1])
        cur = latest.get(f.dimension)
        if cur is None or end > MONTHS.index(cur.months[-1]) or (
                end == MONTHS.index(cur.months[-1]) and (_goal(f) or 0) > (_goal(cur) or 0)):
            latest[f.dimension] = f
    out = []
    for f in latest.values():
        last_i = MONTHS.index(f.months[-1])
        month = MONTHS[last_i + 1] if last_i + 1 < len(MONTHS) else NEXT_AFTER_DATA

        if f.dimension == "record":
            gap = f.months[0]
            met = gap in rows
            out.append({"flag_id": f.id, "flag_type": f.type, "dimension": "record", "label": "Avlokan record",
                        "month": gap, "clear_if": "record submitted", "goal": None,
                        "actual": None, "status": "met" if met else "pending",
                        "text": f"Submitting the {gap} Avlokan record would clear this flag."})
            continue

        goal = _goal(f)
        if goal is None or f.dimension not in DIMENSIONS:
            continue
        actual = getattr(rows[month], f.dimension) if month in rows else None
        status = "pending" if actual is None else ("met" if actual >= goal else "not met")
        out.append({
            "flag_id": f.id, "flag_type": f.type, "dimension": f.dimension, "label": LABEL[f.dimension],
            "month": month, "clear_if": f">= {goal}", "goal": goal, "actual": actual, "status": status,
            "text": f"{goal}{UNIT[f.dimension]} or more in {month} would clear this flag.",
        })
    out.sort(key=lambda t: ({"not met": 0, "pending": 1, "met": 2}[t["status"]], t["label"]))
    return out
