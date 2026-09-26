"""Deterministic flag engine (docs/PLAN.md Part E). Owner: Aditya.

Four explainable rules; thresholds live in config.yaml. Rules run on values normalised to 0-100 points
(yoga days /30, Earn & Learn hours /40, volunteering /8; percentages as they are), but every flag stores the RAW
months and values, so the evidence card shows what the mentor would see in the register.

No score is produced anywhere. A student's position in the queue is just "number of open flags, then persistence".

Public API:
    recompute_student(session, student_id)  -> list[Flag]   (call after new data, e.g. /capture/confirm)
    recompute_all(session)                  -> int          (current cohort; runs at startup)
Dismissed flags survive recomputation: if the same (type, dimension, months) is found again, it stays dismissed.
"""
import os
import statistics

import yaml
from sqlmodel import Session, delete, select

from models import CONDUCT, DIMENSIONS, MONTHS, Avlokan, Flag, Intervention, Student

_CFG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.yaml")
with open(_CFG_PATH, encoding="utf-8") as _f:
    CFG = yaml.safe_load(_f)

LABEL = {CONDUCT: "Conduct incidents", "academics_pct": "Academics %", "class_attendance_pct": "Class attendance %", "yoga_days": "Yoga days",
         "earn_learn_hrs": "Earn & Learn hours", "volunteering_count": "Volunteering",
         "duty_completion_pct": "Hostel duty %"}


def norm(dim: str, v):
    if v is None:
        return None
    n = CFG["normalise"]
    scale = {"yoga_days": n["yoga_days_max"], "earn_learn_hrs": n["earn_learn_hrs_max"],
             "volunteering_count": n["volunteering_count_max"]}.get(dim, 100)
    return v * 100 / scale


def _fmt(v):
    return "-" if v is None else f"{v:g}"


# ---------------------------------------------------------------- rules
def repeated_decline(raw: dict) -> list[dict]:
    c = CFG["flags"]["repeated_decline"]
    out = []
    for d in DIMENSIONS:
        vals = raw[d]
        best = None
        i = 0
        while i < len(MONTHS) - 1:
            j = i
            while (j + 1 < len(MONTHS) and vals[j] is not None and vals[j + 1] is not None
                   and norm(d, vals[j]) - norm(d, vals[j + 1]) >= c["min_drop_pts"]):
                j += 1
            drops, total = j - i, (norm(d, vals[i]) - norm(d, vals[j])) if j > i else 0
            if drops >= c["min_consecutive_drops"] and total >= c["min_total_drop_pts"]:
                if best is None or drops > best[1] - best[0] or j > best[1]:
                    best = (i, j)
            i = max(j, i + 1)
        if best:
            i, j = best
            months, values = MONTHS[i:j + 1], vals[i:j + 1]
            out.append(dict(type="repeated_decline", dimension=d, months=months, values=values,
                            rule=f"{LABEL[d]} fell {j - i} months in a row: {' → '.join(map(_fmt, values))} "
                                 f"({months[0]}–{months[-1]}); each drop ≥ {c['min_drop_pts']} pts, "
                                 f"total ≥ {c['min_total_drop_pts']} pts"))
    return out


def sudden_change(raw: dict) -> list[dict]:
    c = CFG["flags"]["sudden_change"]
    out = []
    for d in DIMENSIONS:
        vals = raw[d]
        deltas = []                                     # this student's own previous month-on-month changes
        biggest = None
        for k in range(1, len(MONTHS)):
            if vals[k] is None or vals[k - 1] is None:
                continue
            delta = norm(d, vals[k]) - norm(d, vals[k - 1])
            sigma = statistics.pstdev(deltas) if len(deltas) >= 2 else 0
            threshold = max(c["sigma_multiplier"] * sigma, c["min_abs_change_pts"])
            if -delta > threshold and (biggest is None or delta < biggest[1]):
                biggest = (k, delta, threshold)
            deltas.append(delta)
        if biggest:
            k, delta, threshold = biggest
            months, values = MONTHS[k - 1:k + 1], vals[k - 1:k + 1]
            out.append(dict(type="sudden_change", dimension=d, months=months, values=values,
                            rule=f"{LABEL[d]} dropped {_fmt(values[0])} → {_fmt(values[1])} in {months[1]} "
                                 f"({abs(delta):.0f} pts, above this student's usual variation of "
                                 f"{threshold:.0f} pts)"))
    return out


def missing_participation(raw: dict, missing_months: list[str]) -> list[dict]:
    c = CFG["flags"]["missing_participation"]
    out = []
    low_yoga = [(m, v) for m, v in zip(MONTHS, raw["yoga_days"]) if v is not None and v < c["yoga_days_below"]]
    if low_yoga:
        out.append(dict(type="missing_participation", dimension="yoga_days", months=[m for m, _ in low_yoga],
                        values=[v for _, v in low_yoga],
                        rule=f"Yoga days below {c['yoga_days_below']} in {', '.join(m for m, _ in low_yoga)}"))
    if c.get("earn_learn_hrs_zero"):
        zero = [m for m, v in zip(MONTHS, raw["earn_learn_hrs"]) if v == 0]
        if zero:
            out.append(dict(type="missing_participation", dimension="earn_learn_hrs", months=zero,
                            values=[0] * len(zero), rule=f"No Earn & Learn hours in {', '.join(zero)}"))
    need = c["volunteering_zero_months"]
    vol = raw["volunteering_count"]
    for k in range(len(MONTHS) - need + 1):
        window = vol[k:k + need]
        if all(v == 0 for v in window):
            months = MONTHS[k:k + need]
            out.append(dict(type="missing_participation", dimension="volunteering_count", months=months,
                            values=window, rule=f"No volunteering for {need} months in a row ({', '.join(months)})"))
            break
    if missing_months:
        out.append(dict(type="missing_participation", dimension="record", months=missing_months, values=[],
                        rule=f"No Avlokan record for {', '.join(missing_months)}"))
    return out


def conduct_concern(incidents: list, notes: list) -> list[dict]:
    """Repeated or serious recorded conduct issues. A single one-off incident is never flagged."""
    c = CFG["flags"]["conduct_concern"]
    months = [m for m, n in zip(MONTHS, incidents) if n]
    counts = [n for n in incidents if n]
    if len(months) >= c["months_with_incidents"] or any(n >= c["incidents_in_one_month"] for n in counts):
        detail = "; ".join(f"{m}: {n} ({note})" if note else f"{m}: {n}"
                           for m, n, note in zip(MONTHS, incidents, notes) if n)
        return [dict(type="conduct_concern", dimension=CONDUCT, months=months, values=counts,
                     rule=f"Conduct incidents recorded in {len(months)} month(s), {sum(counts)} in total: {detail}")]
    return []


def improved_after_intervention(raw: dict, interventions: list[Intervention]) -> list[dict]:
    c = CFG["flags"]["improved_after_intervention"]
    w = c["window_months"]
    out = []
    for iv in interventions:
        if iv.month not in MONTHS:
            continue
        i = MONTHS.index(iv.month)
        pre_idx, post_idx = list(range(i - w + 1, i + 1)), list(range(i + 1, i + 1 + w))
        if pre_idx[0] < 0 or post_idx[-1] >= len(MONTHS):
            continue
        best = None
        for d in DIMENSIONS:
            pre = [norm(d, raw[d][k]) for k in pre_idx]
            post = [norm(d, raw[d][k]) for k in post_idx]
            if None in pre or None in post:
                continue
            gain = statistics.mean(post) - statistics.mean(pre)
            if gain >= c["min_gain_pts"] and (best is None or gain > best[1]):
                best = (d, gain)
        if best:
            d, gain = best
            idx = pre_idx + post_idx
            months, values = [MONTHS[k] for k in idx], [raw[d][k] for k in idx]
            out.append(dict(type="improved_after_intervention", dimension=d, months=months, values=values,
                            rule=f"{LABEL[d]} improved after '{iv.type.replace('_', ' ')}' in {iv.month}: "
                                 f"{' '.join(map(_fmt, values[:w]))} → {' '.join(map(_fmt, values[w:]))} "
                                 f"(+{gain:.0f} pts, 2-month average)"))
    return out


# ---------------------------------------------------------------- engine
def compute(session: Session, student_id: str, upto: str | None = None) -> list[dict]:
    """All flags for a student. With `upto` (e.g. "Oct"), only data up to and including that month is used:
    this is the "as of that month's grade card" view, so flags appear, change and clear month by month."""
    months = MONTHS[:MONTHS.index(upto) + 1] if upto in MONTHS else MONTHS
    rows = {r.month: r for r in session.exec(select(Avlokan).where(Avlokan.student_id == student_id)).all()
            if r.month in months}
    pad = [None] * (len(MONTHS) - len(months))
    raw = {d: [getattr(rows[m], d) if m in rows else None for m in months] + pad for d in DIMENSIONS}
    missing = [m for m in months if m not in rows]
    incidents = [(rows[m].conduct_incidents or 0) if m in rows else 0 for m in months]
    notes = [rows[m].conduct_note if m in rows else None for m in months]
    ivs = [iv for iv in session.exec(select(Intervention).where(Intervention.student_id == student_id)).all()
           if iv.month in months]
    return (repeated_decline(raw) + sudden_change(raw) + missing_participation(raw, missing)
            + conduct_concern(incidents, notes) + improved_after_intervention(raw, ivs))


def _key(f) -> tuple:
    get = f.get if isinstance(f, dict) else lambda k: getattr(f, k)
    return get("type"), get("dimension"), tuple(get("months"))


def recompute_student(session: Session, student_id: str, commit: bool = True) -> list[Flag]:
    old = session.exec(select(Flag).where(Flag.student_id == student_id)).all()
    dismissed = {_key(f): f.dismiss_reason for f in old if f.status == "dismissed"}
    session.exec(delete(Flag).where(Flag.student_id == student_id))
    new = []
    for f in compute(session, student_id):
        k = _key(f)
        flag = Flag(student_id=student_id, **f)
        if k in dismissed:
            flag.status, flag.dismiss_reason = "dismissed", dismissed[k]
        session.add(flag)
        new.append(flag)
    if commit:
        session.commit()
    return new


def recompute_all(session: Session, cohort: str = "current") -> int:
    ids = session.exec(select(Student.id).where(Student.cohort == cohort)).all()
    n = sum(len(recompute_student(session, sid, commit=False)) for sid in ids)
    session.commit()
    return n
