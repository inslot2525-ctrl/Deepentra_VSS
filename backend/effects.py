"""Intervention Effect Ledger (D), docs/PLAN.md Part E. Owner: Aditya.

"When VSS tried X on a struggling student, did it help, compared with similar students who got nothing?"

Method (difference-in-differences on the previous cohort, deterministic):
1. Treated: previous-cohort students with an intervention of type T in month i.
   Their key dimension is the one that fell most from July to month i.
2. change = mean(2 months after i) - mean(2 months up to i), in normalised points, on that key dimension.
3. Controls: for each treated student, the 3 closest unhelped students (no intervention at all) who also
   dipped on the same dimension by month i, matched on the shape of that dimension up to month i.
4. Effect = mean change (treated) - mean change (controls). Recovery rates are reported alongside.
Always shown with n and labelled "indicative": these are small groups, not a controlled trial.
"""
import statistics

from sqlmodel import Session, select

from flags import CFG, LABEL, norm
from models import DIMENSIONS, MONTHS, Avlokan, Intervention, Student
from similarity import OUTCOME_PTS, _outcome

N_CONTROLS = 3
MIN_DIP = 10          # a control must have dipped at least this much (pts) on the same dimension


def _all_series(session: Session, ids: list[str]) -> dict:
    out = {sid: {d: [None] * len(MONTHS) for d in DIMENSIONS} for sid in ids}
    for r in session.exec(select(Avlokan).where(Avlokan.student_id.in_(ids))).all():
        m = MONTHS.index(r.month)
        for d in DIMENSIONS:
            out[r.student_id][d][m] = norm(d, getattr(r, d))
    return out


def _change(vals: list, i: int, w: int):
    pre, post = vals[i - w + 1:i + 1], vals[i + 1:i + 1 + w]
    if len(pre) < w or len(post) < w or None in pre or None in post:
        return None
    return statistics.mean(post) - statistics.mean(pre)


def _fall(vals: list, i: int) -> float:
    before = [v for v in vals[:i + 1] if v is not None]
    return (max(before) - vals[i]) if before and vals[i] is not None else 0


def _shape_dist(a: list, b: list, i: int) -> float:
    pairs = [(x, y) for x, y in zip(a[:i + 1], b[:i + 1]) if x is not None and y is not None]
    if len(pairs) < 2:
        return float("inf")
    a0, b0 = pairs[0]
    return statistics.mean(((x - a0) - (y - b0)) ** 2 for x, y in pairs)


def ledger(session: Session, cohort: str = "previous") -> dict:
    w = CFG["flags"]["improved_after_intervention"]["window_months"]
    students = session.exec(select(Student.id).where(Student.cohort == cohort)).all()
    series = _all_series(session, list(students))
    ivs = session.exec(select(Intervention).where(Intervention.student_id.in_(students))).all()
    helped_ids = {iv.student_id for iv in ivs}
    unhelped = [sid for sid in students if sid not in helped_ids]

    by_type: dict[str, list] = {}
    for iv in ivs:
        if iv.month in MONTHS:
            by_type.setdefault(iv.type, []).append(iv)

    rows = []
    for itype, items in sorted(by_type.items()):
        t_changes, c_changes, t_rec, c_rec, dims = [], [], [], [], []
        for iv in items:
            i = MONTHS.index(iv.month)
            s = series[iv.student_id]
            key = max(DIMENSIONS, key=lambda d: _fall(s[d], i))
            ch = _change(s[key], i, w)
            if ch is None:
                continue
            t_changes.append(ch)
            t_rec.append(_outcome(s[key], i) == "recovered")
            dims.append(key)
            pool = [u for u in unhelped if _fall(series[u][key], i) >= MIN_DIP and _change(series[u][key], i, w) is not None]
            pool.sort(key=lambda u: _shape_dist(s[key], series[u][key], i))
            for u in pool[:N_CONTROLS]:
                c_changes.append(_change(series[u][key], i, w))
                c_rec.append(_outcome(series[u][key], i) == "recovered")
        if not t_changes:
            continue
        mt = statistics.mean(t_changes)
        mc = statistics.mean(c_changes) if c_changes else None
        rows.append({
            "type": itype,
            "n_treated": len(t_changes),
            "n_controls": len(c_changes),
            "dimensions": {LABEL[d]: dims.count(d) for d in sorted(set(dims))},
            "treated_change_pts": round(mt, 1),
            "control_change_pts": round(mc, 1) if mc is not None else None,
            "effect_pts": round(mt - mc, 1) if mc is not None else None,
            "treated_recovered_pct": round(100 * sum(t_rec) / len(t_rec)),
            "control_recovered_pct": round(100 * sum(c_rec) / len(c_rec)) if c_rec else None,
        })
    rows.sort(key=lambda r: -(r["effect_pts"] or -999))
    best = rows[0] if rows else None
    return {
        "cohort": cohort,
        "window_months": w,
        "interventions": rows,
        "headline": (f"{best['type'].replace('_', ' ').capitalize()}: {best['treated_change_pts']:+.0f} pts on the "
                     f"struggling area vs {best['control_change_pts']:+.0f} pts for similar students who got no "
                     f"intervention (n={best['n_treated']}, indicative)") if best and best["control_change_pts"] is not None else "",
        "method": (f"Change = average of the {w} months after the intervention minus the {w} months up to it, on each "
                   f"student's most-declined area (0-100 pts). Controls: the {N_CONTROLS} most similar unhelped "
                   f"students per treated student. Small groups: indicative, not proof."),
        "recovered_means": f"the area rose by at least {OUTCOME_PTS} pts after the intervention month",
    }
