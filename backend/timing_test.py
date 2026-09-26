"""P6 proof kit: the 20-student timing test (docs/PLAN.md Part J). Owner: Aditya.

Builds data/timing_test/:
  register_20.csv   what a mentor has today: raw monthly Avlokan rows for 20 students (opens in Excel)
  answer_key.csv    which students need attention and why (from the flag engine); hidden from the tester
  results.csv       blank sheet to record both runs
The 20 students are fixed (seeded): the hero S012, 9 other students with open concerns, and 10 calm students,
shuffled so the order gives nothing away. Instructions are in data/timing_test/README.md.
Run: python timing_test.py
"""
import csv
import os
import random

from sqlmodel import Session, select

from db import engine, init_db
from flags import LABEL
from models import DIMENSIONS, MONTHS, Avlokan, Flag, Student

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "timing_test")
CONCERN = ("repeated_decline", "sudden_change", "missing_participation")


def build():
    init_db()
    rng = random.Random(7)
    with Session(engine) as s:
        students = {st.id: st for st in s.exec(select(Student).where(Student.cohort == "current")).all()}
        flags = s.exec(select(Flag).where(Flag.status == "open", Flag.type.in_(CONCERN))).all()
        by_student = {}
        for f in flags:
            by_student.setdefault(f.student_id, []).append(f)
        concern = sorted(sid for sid in by_student if sid != "S012")
        calm = sorted(sid for sid in students if sid not in by_student)
        chosen = ["S012"] + rng.sample(concern, 9) + rng.sample(calm, 10)
        rng.shuffle(chosen)
        rows = s.exec(select(Avlokan).where(Avlokan.student_id.in_(chosen))).all()

    os.makedirs(OUT, exist_ok=True)
    order = {sid: i for i, sid in enumerate(chosen)}
    rows.sort(key=lambda r: (order[r.student_id], MONTHS.index(r.month)))
    with open(os.path.join(OUT, "register_20.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["student_id", "name", "hostel", "month"] + [LABEL[d] for d in DIMENSIONS])
        for r in rows:
            st = students[r.student_id]
            w.writerow([r.student_id, st.alias, st.hostel, r.month] + [
                "" if getattr(r, d) is None else f"{getattr(r, d):g}" for d in DIMENSIONS])

    with open(os.path.join(OUT, "answer_key.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["student_id", "name", "needs_attention", "reasons"])
        for sid in sorted(chosen):
            fl = by_student.get(sid, [])
            w.writerow([sid, students[sid].alias, "YES" if fl else "no",
                        " | ".join(f.rule for f in fl)])

    with open(os.path.join(OUT, "results.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["run", "tester", "tool", "minutes", "students_marked_needs_attention",
                    "correct (of 10)", "missed", "wrongly_marked", "notes"])
        w.writerow(["A", "", "spreadsheet (register_20.csv)", "", "", "", "", "", ""])
        w.writerow(["B", "", "Avlokan Setu app", "", "", "", "", "", ""])
    return chosen, by_student


if __name__ == "__main__":
    chosen, by_student = build()
    need = [sid for sid in chosen if sid in by_student]
    print(f"Wrote {OUT}: 20 students ({len(need)} need attention, {20 - len(need)} calm), "
          f"{len(chosen) * len(MONTHS)} register rows (minus any missing months).")
