"""Look-alike Journeys (C), docs/PLAN.md Part E. Owner: Aditya.

"Which past students looked like this one, up to this month, and what happened to them next?"
Context from VSS's own history, not a prediction: nothing here scores or forecasts the current student.

Method (deterministic, explainable):
1. Every value is normalised to 0-100 points (flags.norm), so yoga days, hours and percentages compare fairly.
2. Only months Jul..`upto` are compared. By default, `upto` is the end of the student's latest open decline flag
   (the moment a mentor would ask the question); otherwise it's the latest month with data.
3. Distance per dimension = mean squared difference of the *shape* (change since July) plus a lighter
   level term, so "fell from 20 to 4 days" matches other falls even if the starting level differs.
   Overall distance = mean over dimensions. Missing months are skipped.
4. The previous cohort (120 students, full Jul-Dec history) is searched; the top-k closest are returned with
   the dimensions they matched on, what happened after `upto` on the key dimension, and the interventions they got.
"""
import statistics

from sqlmodel import Session, select

from flags import CFG, LABEL, norm
from models import DIMENSIONS, MONTHS, Avlokan, Flag, Intervention, Student

LEVEL_WEIGHT = 0.25          # shape matters more than starting level
OUTCOME_PTS = 10             # change after `upto` needed to call it "recovered" / "declined further"


def _series(session: Session, sid: str) -> dict:
    rows = {r.month: r for r in session.exec(select(Avlokan).where(Avlokan.student_id == sid)).all()}
    return {d: [norm(d, getattr(rows[m], d)) if m in rows else None for m in MONTHS] for d in DIMENSIONS}


def _raw(session: Session, sid: str) -> dict:
    rows = {r.month: r for r in session.exec(select(Avlokan).where(Avlokan.student_id == sid)).all()}
    return {d: [getattr(rows[m], d) if m in rows else None for m in MONTHS] for d in DIMENSIONS}


def _dim_distance(a: list, b: list, k: int):
    pairs = [(a[m], b[m]) for m in range(k + 1) if a[m] is not None and b[m] is not None]
    if len(pairs) < 2:
        return None
    a0, b0 = pairs[0]
    shape = statistics.mean(((x - a0) - (y - b0)) ** 2 for x, y in pairs)
    level = statistics.mean((x - y) ** 2 for x, y in pairs)
    return shape + LEVEL_WEIGHT * level


def _default_upto(session: Session, sid: str, series: dict) -> tuple[int, str | None]:
    """End month of the latest open decline flag, and its dimension (the 'key' dimension)."""
    flags = session.exec(select(Flag).where(Flag.student_id == sid, Flag.status == "open",
                                            Flag.type.in_(["repeated_decline", "sudden_change"]))).all()
    flags = [f for f in flags if f.dimension in DIMENSIONS and f.months]
    if flags:
        f = max(flags, key=lambda f: (MONTHS.index(f.months[-1]), len(f.months)))
        return MONTHS.index(f.months[-1]), f.dimension
    last = max((m for m in range(len(MONTHS)) if any(series[d][m] is not None for d in DIMENSIONS)), default=0)
    return last, None


def _key_dimension(series: dict, k: int) -> str:
    """The dimension that fell most from July to `upto` (used if no flag names one)."""
    def fall(d):
        vals = [v for v in series[d][:k + 1] if v is not None]
        return (vals[0] - min(vals)) if len(vals) >= 2 else 0
    return max(DIMENSIONS, key=fall)


def _outcome(series_d: list, k: int) -> str:
    after = [v for v in series_d[k + 1:] if v is not None]
    before = [v for v in series_d[:k + 1] if v is not None]
    if series_d[k] is None or not after or not before:
        return "unknown"
    if max(before) - series_d[k] < OUTCOME_PTS:
        return "no real dip"
    change = statistics.mean(after) - series_d[k]
    if change >= OUTCOME_PTS:
        return "recovered"
    if change <= -OUTCOME_PTS:
        return "declined further"
    return "stayed low"


def lookalikes(session: Session, student_id: str, k: int | None = None, upto: str | None = None) -> dict:
    top_k = k or CFG["lookalikes"]["top_k"]
    me = _series(session, student_id)
    if upto in MONTHS:
        upto_i, key_dim = MONTHS.index(upto), None
    else:
        upto_i, key_dim = _default_upto(session, student_id, me)
    key_dim = key_dim or _key_dimension(me, upto_i)
    if upto_i >= len(MONTHS) - 1:
        upto_i = len(MONTHS) - 2            # need at least one later month to show "what happened next"

    past = session.exec(select(Student).where(Student.cohort == "previous")).all()
    ivs_by_student = {}
    for iv in session.exec(select(Intervention).where(Intervention.student_id.in_([p.id for p in past]))).all():
        ivs_by_student.setdefault(iv.student_id, []).append(iv)

    scored = []
    for p in past:
        ps = _series(session, p.id)
        per_dim = {d: _dim_distance(me[d], ps[d], upto_i) for d in DIMENSIONS}
        per_dim = {d: v for d, v in per_dim.items() if v is not None}
        if not per_dim:
            continue
        # the key dimension counts double: it's the one the mentor is worried about
        total = (sum(per_dim.values()) + per_dim.get(key_dim, 0)) / (len(per_dim) + (key_dim in per_dim))
        scored.append((total, p, ps, per_dim))
    scored.sort(key=lambda t: t[0])

    matches = []
    for total, p, ps, per_dim in scored[:top_k]:
        # always lead with the key dimension, then the closest other one
        others = sorted((d for d in per_dim if d != key_dim), key=per_dim.get)
        matched_on = ([key_dim] if key_dim in per_dim else []) + others[:1]
        raw = _raw(session, p.id)
        ivs = sorted(ivs_by_student.get(p.id, []), key=lambda iv: MONTHS.index(iv.month))
        matches.append({
            "student": {"id": p.id, "alias": p.alias, "hostel": p.hostel, "year": p.year},
            "distance": round(total, 1),                     # lower = more similar; ordering only, not a score
            "matched_on": [LABEL[d] for d in matched_on],
            "outcome": _outcome(ps[key_dim], upto_i),
            "key_series": raw[key_dim],                      # raw values Jul..Dec, for the sparkline
            "interventions": [{"month": iv.month, "type": iv.type} for iv in ivs],
        })

    # what helped, among these look-alikes (counts only; small n, stated plainly)
    helped = {}
    for m in matches:
        types = [iv["type"] for iv in m["interventions"]] or ["no intervention"]
        for t in types:
            h = helped.setdefault(t, {"n": 0, "recovered": 0})
            h["n"] += 1
            h["recovered"] += m["outcome"] == "recovered"
    recovered = sum(m["outcome"] == "recovered" for m in matches)

    raw_me = _raw(session, student_id)
    return {
        "student_id": student_id,
        "key_dimension": key_dim,
        "key_label": LABEL[key_dim],
        "compared_months": MONTHS[:upto_i + 1],
        "outcome_months": MONTHS[upto_i + 1:],
        "student_key_series": raw_me[key_dim],
        "matches": matches,
        "what_helped": helped,
        "summary": (f"{len(matches)} past students had a similar {LABEL[key_dim].lower()} journey up to "
                    f"{MONTHS[upto_i]}; {recovered} recovered afterwards."),
        "note": "Similar past journeys from VSS history, for context only. This is not a prediction about this student.",
    }
