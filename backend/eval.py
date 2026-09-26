"""Proof (docs/PLAN.md Part J): flag precision/recall vs the seeded archetype labels. Owner: Aditya.

A student counts as "predicted T" if the engine raises at least one flag of type T for them, and as "actually T"
if their seeded archetype should produce T. Writes data/eval_report.json and prints a table.
Run: python eval.py
"""
import json
import os
from collections import Counter

from sqlmodel import Session, select

import flags as flag_engine
from db import engine, init_db
from models import Student

EXPECTED = {
    "gradual_decline": {"repeated_decline"},
    "sudden_drop": {"sudden_change"},
    "disengaged": {"missing_participation"},
    "recovered": {"repeated_decline", "improved_after_intervention"},   # they did decline, then improved
    "steady": set(),
    "noisy_normal": set(),
}
# Flags that are genuinely true for an archetype but not its defining signal. A disengaged student whose yoga
# falls from ~21 days to 2 really did have a sudden change, so it is neither required nor a false positive.
# These are reported separately ("co-occurring") rather than hidden.
ALLOWED = {
    "disengaged": {"sudden_change", "repeated_decline"},
    "sudden_drop": {"repeated_decline"},
    "recovered": {"sudden_change", "missing_participation"},   # a steep fall can take yoga below 4 days
}
TYPES = ["repeated_decline", "sudden_change", "missing_participation", "improved_after_intervention"]
REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "eval_report.json")


def evaluate(session: Session) -> dict:
    students = session.exec(select(Student).where(Student.cohort == "current")).all()
    predicted = {s.id: {f["type"] for f in flag_engine.compute(session, s.id)} for s in students}
    per_type = {}
    for t in TYPES:
        tp = fp = fn = 0
        for s in students:
            pred, act = t in predicted[s.id], t in EXPECTED[s.archetype]
            ok_extra = t in ALLOWED.get(s.archetype, set())
            tp += pred and act
            fp += pred and not act and not ok_extra
            fn += act and not pred
        per_type[t] = {"tp": tp, "fp": fp, "fn": fn,
                       "precision": round(tp / (tp + fp), 3) if tp + fp else None,
                       "recall": round(tp / (tp + fn), 3) if tp + fn else None}
    calm = [s for s in students if not EXPECTED[s.archetype]]
    false_alarm = [s.id for s in calm if predicted[s.id]]
    fp_by_arch = Counter(s.archetype for s in students for t in predicted[s.id]
                         if t not in EXPECTED[s.archetype] and t not in ALLOWED.get(s.archetype, set()))
    co_by_arch = Counter(f"{s.archetype}:{t}" for s in students for t in predicted[s.id]
                         if t in ALLOWED.get(s.archetype, set()))
    return {
        "students": len(students),
        "per_type": per_type,
        "calm_students": len(calm),
        "calm_students_with_any_flag": len(false_alarm),
        "false_alarm_ids": false_alarm,
        "unexpected_flags_by_archetype": dict(fp_by_arch),
        "co_occurring_flags": dict(co_by_arch),
    }


if __name__ == "__main__":
    init_db()
    with Session(engine) as s:
        report = evaluate(s)
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"{'flag type':30} {'precision':>9} {'recall':>7}   tp fp fn")
    for t, m in report["per_type"].items():
        print(f"{t:30} {str(m['precision']):>9} {str(m['recall']):>7}   {m['tp']:2} {m['fp']:2} {m['fn']:2}")
    print(f"calm students (steady/noisy) with any flag: {report['calm_students_with_any_flag']}"
          f"/{report['calm_students']} {report['false_alarm_ids']}")
    print("unexpected flags by archetype:", report["unexpected_flags_by_archetype"])
    print("co-occurring (true, not the defining signal):", report["co_occurring_flags"])
