"""Data model (docs/PLAN.md Part D). Owner: Aditya. Change fields only by agreement; the frontend contract depends on them."""
from typing import Optional
from sqlmodel import SQLModel, Field, Column, JSON

MONTHS = ["Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DIMENSIONS = [
    "academics_pct", "class_attendance_pct", "yoga_days",
    "earn_learn_hrs", "volunteering_count", "duty_completion_pct",
]
# Conduct is recorded monthly but kept OUT of DIMENSIONS: it's a count of incidents, not a level to trend or match.
CONDUCT = "conduct_incidents"
CYCLE = "Jul–Dec"                                  # the six-month review cycle ending in the re-interview
DECISIONS = ["continue", "continue_with_conditions", "not_continue"]


class Student(SQLModel, table=True):
    id: str = Field(primary_key=True)          # e.g. "S012"
    alias: str                                 # always ends with "(DUMMY)"
    hostel: str
    gender: str
    year: str
    course: str
    cohort: str = "current"                    # "current" | "previous"
    archetype: Optional[str] = None            # seeded ground-truth label (eval only; never shown in the UI)
    source_ref: Optional[str] = None           # provenance, e.g. "UCI-por#123" (row the baseline was drawn from)


class Avlokan(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: str = Field(index=True, foreign_key="student.id")
    month: str
    academics_pct: Optional[float] = None
    class_attendance_pct: Optional[float] = None
    yoga_days: Optional[float] = None
    earn_learn_hrs: Optional[float] = None
    volunteering_count: Optional[float] = None
    duty_completion_pct: Optional[float] = None
    remark: Optional[str] = None
    conduct_incidents: Optional[int] = 0       # recorded conduct/behaviour issues this month
    conduct_note: Optional[str] = None         # what happened (factual, as recorded by the warden)
    source: str = "seed"                       # seed | form | csv | register_lens


class Intervention(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: str = Field(index=True, foreign_key="student.id")
    month: str
    type: str                                  # yoga_buddy | mentor_call | study_group | parent_call | other
    note: str = ""
    by: str = ""


class Note(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: str = Field(index=True, foreign_key="student.id")
    month: str
    text_mr: str = ""
    text_en: str = ""
    source: str = "form"                       # form | voice


class SelfCheck(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: str = Field(index=True, foreign_key="student.id")
    month: str
    yoga_self: int                             # 1 poor, 2 okay, 3 good
    studies_self: int
    hard_thing_mr: str = ""
    hard_thing_en: str = ""
    themes: list[str] = Field(default_factory=list, sa_column=Column(JSON))


class Flag(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: str = Field(index=True, foreign_key="student.id")
    type: str                                  # repeated_decline | sudden_change | missing_participation | improved_after_intervention
    dimension: str
    months: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    values: list[float] = Field(default_factory=list, sa_column=Column(JSON))
    rule: str
    status: str = "open"                       # open | dismissed
    dismiss_reason: Optional[str] = None


class MentorDecision(SQLModel, table=True):
    """The mentor's six-month continuation decision. Always made and written by a person; the system only records
    it next to the advisory suggestion that was shown at the time."""
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: str = Field(index=True, foreign_key="student.id")
    cycle: str = CYCLE
    decision: str                              # continue | continue_with_conditions | not_continue
    conditions: str = ""                       # required for continue_with_conditions
    report: str                                # the mentor's written report / reasoning (required)
    decided_by: str = ""
    decided_at: str = ""                       # ISO timestamp
    suggestion_shown: str = ""                 # the advisory suggestion at decision time (audit trail)
    differs_from_suggestion: bool = False
