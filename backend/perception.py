"""Two-sided Avlokan: Perception Gap (H), docs/PLAN.md Part E. Owner: Aditya.

The student rates their own month (1 = poor, 2 = okay, 3 = good) for yoga and studies. We put the register on the
same 3-level scale, relative to hostel peers that month (lower / middle / upper third), and show where the two
differ by 2 levels as a *conversation starter*, never as a verdict. The student's own words are quoted as-is.
"""
from sqlmodel import Session, select

from models import MONTHS, Avlokan, SelfCheck, Student

AREAS = {"yoga": ("yoga_self", "yoga_days", "{v:g}/30 yoga days"),
         "studies": ("studies_self", "academics_pct", "{v:g}% in academics")}
SELF_LABEL = {1: "poor", 2: "okay", 3: "good"}
RECORD_LABEL = {1: "lower third of the hostel", 2: "middle third of the hostel", 3: "upper third of the hostel"}
GAP_LEVELS = 2


def _terciles(session: Session, dim: str, month: str) -> tuple[float, float]:
    ids = session.exec(select(Student.id).where(Student.cohort == "current")).all()
    vals = sorted(getattr(r, dim) for r in session.exec(
        select(Avlokan).where(Avlokan.month == month, Avlokan.student_id.in_(ids))).all()
        if getattr(r, dim) is not None)
    if not vals:
        return 0, 0
    return vals[len(vals) // 3], vals[(2 * len(vals)) // 3]


def _level(v: float, cuts: tuple[float, float]) -> int:
    lo, hi = cuts
    return 1 if v < lo else (3 if v >= hi else 2)


def gaps_for(session: Session, student_id: str) -> dict:
    st = session.get(Student, student_id)
    first = st.alias.split(" ")[0] if st else student_id
    checks = sorted(session.exec(select(SelfCheck).where(SelfCheck.student_id == student_id)).all(),
                    key=lambda c: MONTHS.index(c.month) if c.month in MONTHS else 99)
    rows = {r.month: r for r in session.exec(select(Avlokan).where(Avlokan.student_id == student_id)).all()}
    out = []
    for c in checks:
        areas = []
        for area, (self_field, dim, fmt) in AREAS.items():
            s_level = getattr(c, self_field)
            rec = rows.get(c.month)
            value = getattr(rec, dim) if rec else None
            if value is None:
                areas.append({"area": area, "self_rating": s_level, "self_label": SELF_LABEL.get(s_level),
                              "record_value": None, "record_level": None, "gap": None, "starter": None})
                continue
            r_level = _level(value, _terciles(session, dim, c.month))
            gap = s_level - r_level
            starter = None
            if gap >= GAP_LEVELS:
                starter = (f"{first} rates {area} '{SELF_LABEL[s_level]}'; the register shows "
                           f"{fmt.format(v=value)} in {c.month} ({RECORD_LABEL[r_level]}). Worth asking how {area} feels to them.")
            elif gap <= -GAP_LEVELS:
                starter = (f"{first} rates {area} '{SELF_LABEL[s_level]}', but the register shows "
                           f"{fmt.format(v=value)} in {c.month} ({RECORD_LABEL[r_level]}). They may be doing better than they think.")
            areas.append({"area": area, "self_rating": s_level, "self_label": SELF_LABEL.get(s_level),
                          "record_value": value, "record_level": r_level, "record_label": RECORD_LABEL[r_level],
                          "gap": gap, "starter": starter})
        out.append({"month": c.month, "areas": areas,
                    "student_words": {"mr": c.hard_thing_mr, "en": c.hard_thing_en, "themes": c.themes},
                    "has_gap": any(a["starter"] for a in areas)})
    return {"student_id": student_id, "selfchecks": out,
            "note": "Self-reported and quoted as written. A gap is a conversation starter, not a judgement."}
