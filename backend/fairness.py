"""Fairness parity (G, stretch), docs/PLAN.md Part E. Owner: Aditya.

"Is the early-warning system flagging some groups much more than others?"
For each attribute (hostel, gender, year, course): the share of students in each group with at least one open
*concern* flag (improvements don't count), compared with the overall share. A group is highlighted when its rate
is above `highlight_ratio` x overall (config.yaml) and it has at least MIN_GROUP students; smaller groups are
shown but marked as too small to judge. This audits the system, not the students: a highlight means
"check whether the rules or the data treat this group differently", not "this group is worse".
"""
from sqlmodel import Session, select

from flags import CFG
from models import Flag, Student

ATTRIBUTES = ["hostel", "gender", "year", "course"]
CONCERN_TYPES = ["repeated_decline", "sudden_change", "missing_participation", "conduct_concern"]
MIN_GROUP = 5


def parity(session: Session, cohort: str = "current") -> dict:
    ratio_limit = CFG["fairness"]["highlight_ratio"]
    students = session.exec(select(Student).where(Student.cohort == cohort)).all()
    flagged = {f.student_id for f in session.exec(
        select(Flag).where(Flag.status == "open", Flag.type.in_(CONCERN_TYPES))).all()}
    n_all = len(students)
    overall = sum(s.id in flagged for s in students) / n_all if n_all else 0

    attributes, highlights = {}, []
    for attr in ATTRIBUTES:
        groups = {}
        for s in students:
            g = groups.setdefault(getattr(s, attr), [0, 0])
            g[0] += 1
            g[1] += s.id in flagged
        rows = []
        for value, (n, k) in sorted(groups.items()):
            rate = k / n
            ratio = rate / overall if overall else None
            small = n < MIN_GROUP
            hi = bool(ratio and ratio > ratio_limit and not small)
            row = {"value": value, "n": n, "flagged": k, "rate_pct": round(100 * rate),
                   "ratio_to_overall": round(ratio, 2) if ratio is not None else None,
                   "too_small": small, "highlight": hi}
            rows.append(row)
            if hi:
                highlights.append(f"{attr} {value}: {row['rate_pct']}% flagged vs {round(100 * overall)}% overall "
                                  f"({k} of {n} students)")
        attributes[attr] = rows

    return {
        "cohort": cohort,
        "students": n_all,
        "overall_flagged_pct": round(100 * overall),
        "highlight_ratio": ratio_limit,
        "attributes": attributes,
        "highlights": highlights,
        "summary": (f"No group is flagged more than {ratio_limit}x the overall rate ({round(100 * overall)}%)."
                    if not highlights else f"{len(highlights)} group(s) flagged more than {ratio_limit}x the overall rate: review the rules and data for them."),
        "note": ("Audits the early-warning rules, not the students. A highlight means 'check whether the rules or "
                 "data treat this group differently'. Groups under 5 students are shown but not judged."),
    }
