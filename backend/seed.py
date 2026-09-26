"""Synthetic cohorts (docs/PLAN.md Part F). Owner: Aditya.

- Current cohort: 60 students (S001-S060) x 6 months (Jul-Dec), 4 hostels, seeded archetypes.
- Previous cohort: 120 students (P001-P120), used by look-alikes and the effect ledger. About half the decliners
  received an intervention, and the recovery odds differ by type, so the ledger shows a real contrast.
- Hero S012 "Rahul P. (DUMMY)" matches frontend/src/mocks/journey_S012.json exactly.
- About 20 self-checks (Oct), 6 of them with a deliberate perception gap.
- Two disengaged students have a missing Nov record.

Real-data anchoring: each generated student's baseline academics %, class attendance % and gender come from a
real RURAL student in the UCI Student Performance dataset (data/external/student-por.csv, Cortez & Silva 2008,
CC BY 4.0): academics = mean(G1, G2, G3) x 5, attendance = 100 - 1.5 x absences (+ small noise), gender = sex.
Monthly patterns (decline, drop, recovery) stay synthetic, so the ground-truth labels for eval.py hold.
Student.source_ref records which UCI row was used.

`Student.archetype` is the ground-truth label for eval.py only; it is never exposed by the API.
Run `python seed.py` to recreate avlokan.db. The API also auto-seeds on startup when the DB is empty.
"""
import csv
import os
import random

from sqlmodel import Session, SQLModel

from models import DIMENSIONS, MONTHS, Avlokan, Intervention, Note, SelfCheck, Student

SEED = 42
UCI_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "external", "student-por.csv")
HOSTELS = ["H1", "H2", "H3", "H4"]
YEARS = ["FY", "SY", "TY"]
COURSES = ["B.Sc", "B.Com", "B.A", "B.E", "Diploma", "B.Pharm"]
FIRST_M = ["Rahul", "Sagar", "Omkar", "Pratik", "Ganesh", "Akash", "Sachin", "Vaibhav", "Nikhil", "Tushar",
           "Mahesh", "Suraj", "Ajay", "Kiran", "Yogesh", "Aniket", "Shubham", "Rohit", "Amol", "Datta"]
FIRST_F = ["Pooja", "Snehal", "Priya", "Komal", "Sayali", "Ashwini", "Rutuja", "Shital", "Pallavi", "Manisha",
           "Aarti", "Vaishnavi", "Prajakta", "Sonali", "Dipali", "Kajal", "Monika", "Neha", "Rupali", "Swati"]
SURNAME_INITIALS = "BCDGJKMNPSTW"

# value = base + pts * SCALE / 100, so every pattern below is written in normalised 0-100 points
SCALE = {"academics_pct": 100, "class_attendance_pct": 100, "yoga_days": 30,
         "earn_learn_hrs": 40, "volunteering_count": 8, "duty_completion_pct": 100}
LIMIT = {"academics_pct": (0, 100), "class_attendance_pct": (0, 100), "yoga_days": (0, 30),
         "earn_learn_hrs": (0, 40), "volunteering_count": (0, 8), "duty_completion_pct": (0, 100)}
TARGET_DIMS = ["yoga_days", "academics_pct", "class_attendance_pct", "earn_learn_hrs"]

CURRENT_MIX = {"steady": 20, "gradual_decline": 8, "sudden_drop": 6, "disengaged": 6,
               "recovered": 8, "noisy_normal": 12}
RECOVERY_P = {"yoga_buddy": 0.8, "mentor_call": 0.6, "study_group": 0.5, "parent_call": 0.35, None: 0.15}

HERO = {
    "student": dict(id="S012", alias="Rahul P. (DUMMY)", hostel="H2", gender="M", year="FY", course="B.Sc"),
    "series": {"academics_pct": [72, 70, 68, 62, 64, 68],
               "class_attendance_pct": [92, 91, 89, 84, 86, 90],
               "yoga_days": [22, 20, 9, 4, 12, 19],
               "earn_learn_hrs": [24, 23, 22, 18, 21, 23],
               "volunteering_count": [3, 3, 3, 2, 3, 3],
               "duty_completion_pct": [95, 94, 93, 88, 92, 94]},
}

CONDUCT_NOTES = ["Returned to hostel after curfew", "Missed assigned mess duty without informing",
                 "Argument with roommate reported by warden", "Absent from hostel overnight without permission",
                 "Mobile phone use during study hours after warning"]

HARD_THINGS = [
    ("घरची आठवण येते", "I miss home", ["homesickness"]),
    ("कॉलेजचा अभ्यास कठीण वाटतो", "College studies feel hard", ["academics_difficulty"]),
    ("कामाचे तास जास्त आहेत", "The work hours are too long", ["workload"]),
    ("घरी पैशांची अडचण आहे", "There is a money problem at home", ["finances", "family"]),
    ("तब्येत बरी नव्हती", "My health was not good", ["health"]),
    ("इंग्रजीत शिकवलेले समजत नाही", "I don't understand lessons taught in English", ["academics_difficulty"]),
    ("सगळं ठीक आहे", "Everything is fine", []),
]


def load_uci_rural():
    """Real rural students with complete grades from the UCI dataset; [] if the file is absent."""
    if not os.path.exists(UCI_CSV):
        return []
    with open(UCI_CSV, encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    out = []
    for i, r in enumerate(rows, start=1):
        grades = [int(r[g]) for g in ("G1", "G2", "G3")]
        if r["address"] == "R" and all(grades):
            out.append({"ref": f"UCI-por#{i}", "gender": r["sex"],
                        "academics_pct": sum(grades) / 3 * 5, "absences": int(r["absences"])})
    return out


def _base(rng, real=None):
    base = {"academics_pct": rng.gauss(70, 8), "class_attendance_pct": rng.gauss(88, 5),
            "yoga_days": rng.gauss(21, 3), "earn_learn_hrs": rng.gauss(22, 4),
            "volunteering_count": rng.gauss(3, 0.8), "duty_completion_pct": rng.gauss(92, 3)}
    if real:
        base["academics_pct"] = real["academics_pct"]
        base["class_attendance_pct"] = min(99, 100 - 1.5 * real["absences"] + rng.gauss(-3, 2))
    return base


def _clip(dim, v):
    lo, hi = LIMIT[dim]
    return int(round(min(hi, max(lo, v))))


def _series(rng, archetype, target, recovers=False, real=None):
    """Returns ({dim: [6 values]}, intervention_month_index or None)."""
    base = _base(rng, real)
    noise = 9 if archetype == "noisy_normal" else 3
    pts = {d: [rng.uniform(-noise, noise) for _ in MONTHS] for d in DIMENSIONS}
    iv_month = None
    t = pts[target]

    if archetype == "gradual_decline":
        for m in range(2, 6):                         # Sep onwards, about -7 pts/month
            t[m] += -7 * (m - 1) + rng.uniform(-1, 1)
    elif archetype == "sudden_drop":
        at = rng.choice([2, 3, 4])
        for m in range(at, 6):
            t[m] += -rng.uniform(25, 32)
    elif archetype == "disengaged":
        for m in range(2, 6):
            pts["yoga_days"][m] = -100                # clipped to 0 below, then 0-3 days added
            pts["earn_learn_hrs"][m] = -100
    elif archetype in ("recovered", "decliner"):
        slope = rng.uniform(9, 20)                    # pts/month; some declines are as steep as the hero's
        drop = 3 * slope
        for m in (1, 2, 3):                           # Aug-Oct decline
            t[m] += -slope * m + rng.uniform(-1, 1)
        iv_month = 3                                  # intervention in Oct
        if recovers or archetype == "recovered":
            t[4] += -drop + drop * rng.uniform(0.45, 0.6)
            t[5] += -drop + drop * rng.uniform(0.65, 0.9)
        else:
            t[4] += -drop - rng.uniform(0, 4)
            t[5] += -drop - rng.uniform(0, 6)

    out = {}
    for d in DIMENSIONS:
        vals = [base[d] + p * SCALE[d] / 100 for p in pts[d]]
        out[d] = [_clip(d, v) for v in vals]
    if archetype == "disengaged":
        for m in range(2, 6):
            out["yoga_days"][m] = rng.randint(0, 3)
    return out, iv_month


def _student(rng, sid, cohort, archetype, real=None):
    gender = real["gender"] if real else rng.choice(["M", "F"])
    first = rng.choice(FIRST_M if gender == "M" else FIRST_F)
    return Student(id=sid, alias=f"{first} {rng.choice(SURNAME_INITIALS)}. (DUMMY)", hostel=rng.choice(HOSTELS),
                   gender=gender, year=rng.choice(YEARS), course=rng.choice(COURSES), cohort=cohort,
                   archetype=archetype, source_ref=real["ref"] if real else None)


def _rows(sid, series, skip_months=()):
    return [Avlokan(student_id=sid, month=mo, **{d: series[d][i] for d in DIMENSIONS})
            for i, mo in enumerate(MONTHS) if mo not in skip_months]


def _add_conduct(objs, current):
    """Conduct incidents, with their own random stream so no other seeded number changes.
    - disengaged students: incidents in 2-3 months from Sep (a real, repeated conduct concern)
    - 5 calm students: one single incident (a one-off must NOT raise a flag)
    - everyone else, including the hero: none."""
    crng = random.Random(SEED * 7 + 3)
    rows = {(o.student_id, o.month): o for o in objs if isinstance(o, Avlokan)}
    disengaged = sorted(sid for sid, (arch, _) in current.items() if arch == "disengaged")
    calm = sorted(sid for sid, (arch, _) in current.items() if arch in ("steady", "noisy_normal"))
    plan = {sid: crng.sample(["Sep", "Oct", "Nov", "Dec"], crng.choice([2, 3])) for sid in disengaged}
    plan.update({sid: [crng.choice(MONTHS)] for sid in crng.sample(calm, 5)})
    for sid, months in plan.items():
        for m in months:
            row = rows.get((sid, m))
            if row is None:                       # e.g. a missing-record month
                continue
            row.conduct_incidents = 2 if (sid in disengaged and crng.random() < 0.25) else 1
            row.conduct_note = crng.choice(CONDUCT_NOTES)


def seed(session: Session):
    rng = random.Random(SEED)
    objs = []
    uci = load_uci_rural()
    rng.shuffle(uci)
    real_iter = iter(uci)                             # one distinct real student per generated student

    def next_real():
        return next(real_iter, None)

    # ---- current cohort ----
    archetypes = [a for a, n in CURRENT_MIX.items() for _ in range(n)]
    archetypes.remove("recovered")                    # one "recovered" slot is the hero
    rng.shuffle(archetypes)
    ids = [f"S{i:03d}" for i in range(1, 61) if i != 12]
    current = {}
    missing_left = 2
    for sid, arch in zip(ids, archetypes):
        real = next_real()
        st = _student(rng, sid, "current", arch, real)
        target = "yoga_days" if arch == "recovered" else rng.choice(TARGET_DIMS)
        series, iv = _series(rng, arch, target, real=real)
        skip = ()
        if arch == "disengaged" and missing_left:
            skip, missing_left = ("Nov",), missing_left - 1
        objs += [st, *_rows(sid, series, skip)]
        if iv is not None:
            objs.append(Intervention(student_id=sid, month=MONTHS[iv], type=rng.choice(["yoga_buddy", "mentor_call"]),
                                     note="Seeded intervention", by=rng.choice(["Mentor A", "Mentor B", "Mentor C"])))
        current[sid] = (arch, series)

    # hero
    objs.append(Student(**HERO["student"], cohort="current", archetype="recovered"))
    objs += _rows("S012", HERO["series"])
    objs.append(Intervention(student_id="S012", month="Oct", type="yoga_buddy",
                             note="Paired with S031 for morning yoga", by="Mentor A"))
    objs.append(Note(student_id="S012", month="Oct", text_mr="राहुलला योगासाठी मित्रासोबत जोडले.",
                     text_en="Paired Rahul with a friend for yoga.", source="voice"))
    objs.append(SelfCheck(student_id="S012", month="Oct", yoga_self=3, studies_self=3,
                          hard_thing_mr="घरची आठवण येते", hard_thing_en="I miss home", themes=["homesickness"]))

    # ---- self-checks (Oct): 6 deliberate gaps + 14 consistent ----
    # Record levels use the same rule as perception.py: thirds of the current cohort's Oct values.
    OCT = MONTHS.index("Oct")

    def cuts(dim):
        vals = sorted([ser[dim][OCT] for _, ser in current.values()] + [HERO["series"][dim][OCT]])
        return vals[len(vals) // 3], vals[(2 * len(vals)) // 3]

    yoga_cuts, acad_cuts = cuts("yoga_days"), cuts("academics_pct")

    def level(v, c):
        return 1 if v < c[0] else (3 if v >= c[1] else 2)

    levels = {sid: (level(ser["yoga_days"][OCT], yoga_cuts), level(ser["academics_pct"][OCT], acad_cuts))
              for sid, (_, ser) in current.items()}
    # gap: the record is in the lower third on yoga or studies, but the student rates that area "good"
    gap_pool = [sid for sid, (arch, _) in current.items()
                if arch in ("disengaged", "gradual_decline", "sudden_drop") and 1 in levels[sid]]
    gap_ids = rng.sample(gap_pool, min(6, len(gap_pool)))
    for sid in gap_ids:
        y, a_ = levels[sid]
        mr, en, th = rng.choice(HARD_THINGS[:6])
        objs.append(SelfCheck(student_id=sid, month="Oct", yoga_self=3 if y == 1 else y,
                              studies_self=3 if a_ == 1 else a_, hard_thing_mr=mr, hard_thing_en=en, themes=th))
    # consistent: the student's own rating matches the record's level
    ok_pool = [sid for sid, (arch, _) in current.items() if arch in ("steady", "noisy_normal")]
    for sid in rng.sample(ok_pool, 14):
        y, a_ = levels[sid]
        mr, en, th = rng.choice(HARD_THINGS)
        objs.append(SelfCheck(student_id=sid, month="Oct", yoga_self=y, studies_self=a_,
                              hard_thing_mr=mr, hard_thing_en=en, themes=th))

    # ---- previous cohort (look-alikes + effect ledger) ----
    # Its own random stream, so edits to the current cohort never reshuffle the past (keeps demo numbers stable).
    prng = random.Random(SEED * 1000 + 1)
    prev_mix = ["steady"] * 40 + ["noisy_normal"] * 24 + ["decliner"] * 56
    prng.shuffle(prev_mix)
    for i, arch in enumerate(prev_mix, start=1):
        sid = f"P{i:03d}"
        iv_type = None
        if arch == "decliner" and prng.random() < 0.55:
            iv_type = prng.choice(list(k for k in RECOVERY_P if k))
        recovers = arch == "decliner" and prng.random() < RECOVERY_P[iv_type]
        label = arch if arch != "decliner" else ("recovered" if recovers else "gradual_decline")
        real = next_real()
        st = _student(prng, sid, "previous", label, real)
        target = "academics_pct" if iv_type == "study_group" else prng.choice(["yoga_days", "yoga_days", "academics_pct"])
        series, _ = _series(prng, arch, target, recovers=recovers, real=real)
        objs += [st, *_rows(sid, series)]
        if iv_type:
            objs.append(Intervention(student_id=sid, month="Oct", type=iv_type, note="Previous-cohort intervention",
                                     by=prng.choice(["Mentor A", "Mentor B", "Mentor C"])))

    _add_conduct(objs, current)
    session.add_all(objs)
    session.commit()
    return len(objs)


if __name__ == "__main__":
    from db import DB_PATH, engine
    import models  # noqa: F401

    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    SQLModel.metadata.create_all(engine)
    with Session(engine) as s:
        n = seed(s)
    print(f"Seeded {n} rows into {DB_PATH}")
