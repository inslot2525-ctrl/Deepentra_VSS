"""Proof (docs/PLAN.md Part J): flag precision/recall vs the seeded archetype labels. Owner: Aditya.

A student counts as "predicted T" if the engine raises at least one flag of type T for them, and as "actually T"
if their seeded archetype should produce T. Writes data/eval_report.json and prints a table.
Run: python eval.py                 (current DB -> data/eval_report.json)
     python eval.py --robustness    (4 freshly generated datasets -> data/proof.md, the numbers for the pitch)
"""
import sys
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
    "disengaged": {"missing_participation", "conduct_concern"},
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
TYPES = ["repeated_decline", "sudden_change", "missing_participation", "conduct_concern", "improved_after_intervention"]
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


def robustness(seeds=(42, 1, 2, 3)) -> str:
    """Re-generates the cohort with different random seeds (in memory) and reports the range of each metric."""
    from sqlmodel import SQLModel, create_engine
    import seed as seeder
    results = []
    original = seeder.SEED
    for sd in seeds:
        seeder.SEED = sd
        eng = create_engine("sqlite://")
        SQLModel.metadata.create_all(eng)
        with Session(eng) as s:
            seeder.seed(s)
            results.append((sd, evaluate(s)))
    seeder.SEED = original

    def rng(vals):
        vals = [v for v in vals if v is not None]
        lo, hi = min(vals), max(vals)
        return f"{lo:.2f}" if lo == hi else f"{lo:.2f}–{hi:.2f}"

    def pct(vals):
        vals = [v for v in vals if v is not None]
        lo, hi = round(100 * min(vals)), round(100 * max(vals))
        return f"{lo}%" if lo == hi else f"{lo}–{hi}%"

    lines = ["# Proof: early-warning flag accuracy", "",
             f"Measured on {len(seeds)} independently generated cohorts (60 students each, seeds {', '.join(map(str, seeds))}).",
             "Each cohort has planted patterns with known answers; baselines are anchored to real rural students (UCI dataset).", "",
             "| Flag | Precision | Recall |", "|---|---|---|"]
    for t in TYPES:
        lines.append(f"| {t.replace('_', ' ')} | {rng([r['per_type'][t]['precision'] for _, r in results])} "
                     f"| {rng([r['per_type'][t]['recall'] for _, r in results])} |")
    calm = [r["calm_students_with_any_flag"] for _, r in results]
    lines += ["", f"Calm students (steady / noisy-but-normal) wrongly flagged: {min(calm)}–{max(calm)} of {results[0][1]['calm_students']}.",
              "", "## Lines for the pitch",
              f"- \"Across {len(seeds)} test cohorts, our flags caught {pct([r['per_type']['repeated_decline']['recall'] for _, r in results])} "
              f"of planted declines, and {pct([r['per_type']['repeated_decline']['precision'] for _, r in results])} of decline flags were correct.\"",
              f"- \"Only {min(calm)}–{max(calm)} of {results[0][1]['calm_students']} students with normal ups and downs were flagged.\"",
              "- \"Every flag shows its rule, months and values, so a mentor can check it in seconds.\"",
              "- Honest caveat: the data is synthetic (real Avlokan records are private); the patterns were planted, so this shows the rules work as designed, not real-world accuracy.",
              "", "| Seed | " + " | ".join(t.split('_')[0] + " P/R" for t in TYPES) + " | calm flagged |",
              "|---|" + "---|" * (len(TYPES) + 1)]
    for sd, r in results:
        lines.append(f"| {sd} | " + " | ".join(f"{r['per_type'][t]['precision']}/{r['per_type'][t]['recall']}" for t in TYPES)
                     + f" | {r['calm_students_with_any_flag']}/{r['calm_students']} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    if "--robustness" in sys.argv:
        md = robustness()
        out = os.path.join(os.path.dirname(REPORT), "proof.md")
        with open(out, "w", encoding="utf-8") as f:
            f.write(md)
        print(md)
        sys.exit(0)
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
