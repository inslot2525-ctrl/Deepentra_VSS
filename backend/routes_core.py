"""Core API routes. Owner: Aditya. Contract: docs/PLAN.md Part D (Journey JSON)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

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
        "targets": [],                       # filled by targets.py (P4)
    }


@router.get("/flags")
def list_flags(status: str = "open", type: str = ""):
    _todo("list_flags")


@router.post("/flags/{flag_id}/dismiss")
def dismiss_flag(flag_id: int, reason: str):
    _todo("dismiss_flag")


@router.post("/interventions")
def add_intervention(payload: dict):
    _todo("add_intervention")


# ---- P3 / P4 ----
@router.get("/students/{student_id}/lookalikes")
def lookalikes(student_id: str, k: int = 5):
    _todo("lookalikes")  # similarity.py


@router.get("/students/{student_id}/target")
def targets(student_id: str):
    _todo("targets")  # targets.py


@router.get("/students/{student_id}/gap")
def perception_gap(student_id: str):
    _todo("perception_gap")  # selfcheck storage + gap calc (Aditya); theme tagging in ai/selfcheck.py (Om)


@router.post("/selfcheck")
def add_selfcheck(payload: dict):
    _todo("add_selfcheck")


@router.get("/insights/effects")
def effects():
    _todo("effects")  # effects.py


@router.get("/insights/fairness")
def fairness():
    _todo("fairness")  # fairness.py (stretch)
