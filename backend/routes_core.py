"""Core API routes. Owner: Aditya. Contract: docs/PLAN.md Part D (Journey JSON)."""
from fastapi import APIRouter, HTTPException

router = APIRouter(tags=["core"])


def _todo(name: str):
    raise HTTPException(status_code=501, detail=f"TODO: {name}")


# ---- P1 / P2 ----
@router.get("/students")
def list_students(hostel: str = "", year: str = ""):
    _todo("list_students")


@router.get("/students/{student_id}/journey")
def journey(student_id: str):
    """Returns the Journey JSON: student, months, series, flags, interventions, notes, selfchecks, targets."""
    _todo("journey")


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
