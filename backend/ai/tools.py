"""Read-only tools for Ask Avlokan (Part G.5). Every returned row carries ref='S012|Oct|yoga_days|4'. No free SQL.

Ref format: "<subject>|<month or ->|<field>|<values>". The receipt verifier (copilot.py) only trusts numbers that
appear in the LAST part of a cited ref, so every number a tool wants the model to be able to cite goes there.
Only student IDs, never names, are returned (names are shown by the frontend).

Gemini's automatic function calling reads each function's signature and docstring, so keep them plain.

Owner: Om. Spec: docs/PLAN.md.
"""
import hashlib
import json
import statistics

from sqlmodel import Session, select

import effects
from db import engine
from models import DIMENSIONS, MONTHS, Avlokan, Flag, Intervention, SelfCheck, Student


def _f(v):
    return "null" if v is None else (f"{int(v)}" if float(v).is_integer() else f"{v:g}")


def _current_ids(s: Session, hostel: str = "", year: str = "") -> list[str]:
    q = select(Student).where(Student.cohort == "current")
    if hostel:
        q = q.where(Student.hostel == hostel.upper())
    if year:
        q = q.where(Student.year == year.upper())
    return [st.id for st in s.exec(q).all()]


def filter_students(hostel: str = "", year: str = "", flag_type: str = "") -> dict:
    """List current students, optionally filtered by hostel (H1-H4), year (FY, SY, TY) and the type of an open
    flag they have (repeated_decline, sudden_change, missing_participation, improved_after_intervention).
    Returns the count and each student's id, hostel, year, course and open flag types."""
    with Session(engine) as s:
        ids = _current_ids(s, hostel, year)
        flags = s.exec(select(Flag).where(Flag.status == "open", Flag.student_id.in_(ids))).all()
        open_by = {}
        for f in flags:
            open_by.setdefault(f.student_id, []).append(f"{f.type}:{f.dimension}")
        rows = []
        for st in s.exec(select(Student).where(Student.id.in_(ids))).all():
            types = open_by.get(st.id, [])
            if flag_type and not any(t.startswith(flag_type + ":") for t in types):
                continue
            rows.append({"student_id": st.id, "hostel": st.hostel, "year": st.year, "course": st.course,
                         "open_flags": types, "ref": f"{st.id}|-|open_flags|{len(types)}"})
    scope = ",".join(x or "all" for x in (hostel, year, flag_type))
    return {"count": len(rows), "count_ref": f"students:{scope}|-|count|{len(rows)}", "students": rows}


def get_trajectory(student_id: str, dimension: str = "") -> list[dict]:
    """Monthly record (Jul-Dec) for one student. dimension is one of academics_pct, class_attendance_pct,
    yoga_days, earn_learn_hrs, volunteering_count, duty_completion_pct; empty means all six.
    value is null when the record for that month is missing."""
    dims = [dimension] if dimension in DIMENSIONS else DIMENSIONS
    with Session(engine) as s:
        recs = {r.month: r for r in s.exec(select(Avlokan).where(Avlokan.student_id == student_id.upper())).all()}
    out = []
    for d in dims:
        for m in MONTHS:
            v = getattr(recs[m], d) if m in recs else None
            out.append({"student_id": student_id.upper(), "month": m, "dimension": d, "value": v,
                        "ref": f"{student_id.upper()}|{m}|{d}|{_f(v)}"})
    return out


def list_flags(status: str = "open", flag_type: str = "", hostel: str = "") -> list[dict]:
    """Evidence flags for current students. status is open or dismissed; flag_type as in filter_students;
    hostel optional. Each flag lists the months and the recorded values that triggered its rule."""
    with Session(engine) as s:
        ids = _current_ids(s, hostel)
        q = select(Flag).where(Flag.student_id.in_(ids))
        if status:
            q = q.where(Flag.status == status)
        if flag_type:
            q = q.where(Flag.type == flag_type)
        flags = s.exec(q).all()
    return [{"flag_id": f.id, "student_id": f.student_id, "type": f.type, "dimension": f.dimension,
             "months": f.months, "values": f.values, "rule": f.rule, "status": f.status,
             "ref": f"{f.student_id}|{f.months[0] if f.months else '-'}-{f.months[-1] if f.months else '-'}|"
                    f"{f.type}:{f.dimension}|{','.join(_f(v) for v in f.values)}"}
            for f in flags]


def cohort_stats(dimension: str, month: str, hostel: str = "") -> dict:
    """Average, lowest and highest recorded value of one dimension in one month (Jul-Dec) across current
    students, optionally for one hostel. n is how many students have a record that month."""
    with Session(engine) as s:
        ids = _current_ids(s, hostel)
        recs = s.exec(select(Avlokan).where(Avlokan.student_id.in_(ids), Avlokan.month == month.title()[:3])).all()
    vals = [getattr(r, dimension) for r in recs if getattr(r, dimension, None) is not None]
    if not vals:
        return {"n": 0, "ref": f"{hostel or 'all'}|{month}|{dimension}:n|0"}
    mean = round(statistics.mean(vals), 1)
    return {"dimension": dimension, "month": month, "hostel": hostel or "all", "n": len(vals), "mean": mean,
            "min": min(vals), "max": max(vals),
            "ref": f"{hostel or 'all'}|{month}|{dimension}:n,mean,min,max|{len(vals)},{_f(mean)},{_f(min(vals))},{_f(max(vals))}"}


def intervention_effects(intervention_type: str = "") -> dict:
    """What happened after each intervention type (mentor_call, yoga_buddy, study_group, parent_call) in the
    previous cohort, compared with similar students who got none. Small samples: always call it indicative."""
    with Session(engine) as s:
        led = effects.ledger(s)
    rows = []
    for r in led["interventions"]:
        if intervention_type and r["type"] != intervention_type:
            continue
        nums = [r["n_treated"], r["treated_change_pts"], r["control_change_pts"], r["effect_pts"],
                r["treated_recovered_pct"], r["control_recovered_pct"]]
        rows.append({**{k: r[k] for k in ("type", "n_treated", "n_controls", "treated_change_pts",
                                          "control_change_pts", "effect_pts", "treated_recovered_pct",
                                          "control_recovered_pct")},
                     "ref": f"effect:{r['type']}|-|n,treated_pts,control_pts,effect_pts,recovered_pct,"
                            f"control_recovered_pct|{','.join(_f(v) for v in nums)}"})
    return {"method": led.get("method", ""), "note": "Indicative only: small samples from past VSS records.",
            "interventions": rows}


def get_selfchecks(student_id: str) -> list[dict]:
    """The student's own monthly self-check: self-ratings (1 poor, 2 okay, 3 good) for yoga and studies,
    what they wrote was hard (quote it, don't interpret it) and its themes."""
    with Session(engine) as s:
        rows = s.exec(select(SelfCheck).where(SelfCheck.student_id == student_id.upper())).all()
    return [{"month": c.month, "yoga_self": c.yoga_self, "studies_self": c.studies_self,
             "hard_thing_en": c.hard_thing_en, "hard_thing_mr": c.hard_thing_mr, "themes": c.themes,
             "ref": f"{c.student_id}|{c.month}|selfcheck:yoga_self,studies_self|{c.yoga_self},{c.studies_self}"}
            for c in rows]


def get_interventions(student_id: str) -> list[dict]:
    """Interventions logged for one student (month, type, note, who)."""
    with Session(engine) as s:
        rows = s.exec(select(Intervention).where(Intervention.student_id == student_id.upper())).all()
    return [{"month": i.month, "type": i.type, "note": i.note, "by": i.by,
             "ref": f"{i.student_id}|{i.month}|intervention:{i.type}|-"} for i in rows]


TOOLS = [filter_students, get_trajectory, list_flags, cohort_stats, intervention_effects, get_selfchecks,
         get_interventions]


def data_fingerprint() -> str:
    """Changes whenever any record, flag, intervention or self-check changes, so cached answers never go stale."""
    h = hashlib.sha256()
    with Session(engine) as s:
        for model in (Avlokan, Flag, Intervention, SelfCheck):
            for row in s.exec(select(model)).all():
                h.update(json.dumps(row.model_dump(), sort_keys=True, default=str).encode())
    return h.hexdigest()[:12]
