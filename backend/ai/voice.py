"""Bol voice notes (B), Part G.3: audio -> VoiceNote schema. Content only, no emotion/tone inference.

Uses the main Flash model, not Flash-Lite: in testing, Lite misheard Marathi ("योगादा" for "योगाला") and a verbatim
transcript is saved as a record. Flash-Lite is still the automatic fallback in gemini.call.

Code checks the model's output:
  - every number the mentor says about a dimension is compared with the register for that month
    (matches / differs / no record), so a voice note can never quietly contradict the data;
  - the name the mentor says is compared with the selected student, to catch a note recorded for the wrong student;
  - dimensions and intervention types outside the fixed lists are dropped.

Owner: Om. Spec: docs/PLAN.md.
"""
import hashlib
import os
from typing import Literal, Optional

from pydantic import BaseModel

from ai import gemini
from models import DIMENSIONS, MONTHS

PROMPT_VERSION = 1
INTERVENTIONS = ["yoga_buddy", "mentor_call", "study_group", "parent_call", "other"]
AUDIO_TYPES = {".mp3": "audio/mpeg", ".webm": "audio/webm", ".wav": "audio/wav", ".m4a": "audio/mp4",
               ".mp4": "audio/mp4", ".ogg": "audio/ogg", ".aac": "audio/aac", ".flac": "audio/flac"}


class Mention(BaseModel):
    dimension: str
    value: float
    as_said: str  # the words used, e.g. "चार दिवस"


class VoiceNote(BaseModel):
    transcript_mr: str
    translation_en: str
    student_name_said: Optional[str] = None  # in Latin script
    month: Optional[str] = None
    dimensions: list[str]
    mentioned_values: list[Mention]
    intervention_type: Optional[Literal["yoga_buddy", "mentor_call", "study_group", "parent_call", "other"]] = None
    intervention_status: Optional[Literal["done", "planned"]] = None
    intervention_note: Optional[str] = None
    action_items: list[str]


SYSTEM = f"""Transcribe this mentor's voice note (Marathi or mixed) verbatim in Devanagari, then translate it to
English. Analyse CONTENT ONLY: do not infer emotion, tone of voice, personality or mental health; if the mentor
reports what the student said, keep it as reported speech.
student_name_said: the student's name as spoken, in Latin script, or null.
month: the month the note is about as Jul, Aug, Sep, Oct, Nov or Dec, or null if not said.
dimensions: which of {", ".join(DIMENSIONS)} the note talks about
(yoga = yoga_days, कमवा व शिका / Earn & Learn = earn_learn_hrs, मेस/वसतिगृह काम / hostel duty = duty_completion_pct,
सेवा = volunteering_count, गुण/marks = academics_pct, वर्ग उपस्थिती = class_attendance_pct).
mentioned_values: ONLY numbers the mentor explicitly says, in that dimension's own unit (days, hours, %, count).
Do not convert units (e.g. "absent two weeks" is not a number of hours: leave it out).
intervention_type: {", ".join(INTERVENTIONS)} or null; intervention_status: done or planned.
action_items: short English to-dos the mentor committed to."""


def mime_for(filename: str, content_type: Optional[str]) -> str:
    if content_type and content_type.startswith("audio/"):
        return content_type.split(";")[0]
    return AUDIO_TYPES.get(os.path.splitext(filename or "")[1].lower(), "audio/webm")


def transcribe(audio: bytes, mime: str) -> dict:
    from google.genai import types
    part = types.Part.from_bytes(data=audio, mime_type=mime)
    return gemini.call(["voice", hashlib.md5(audio).hexdigest(), PROMPT_VERSION],
                       [part, "Process this voice note."], schema=VoiceNote, system=SYSTEM,
                       model=gemini.main_model(), temperature=0, timeout_s=45)


def check(note: dict, student: dict, series: dict, month_hint: Optional[str]) -> dict:
    """Pure function: compare the note with the register and the selected student."""
    month = note.get("month") if note.get("month") in MONTHS else (month_hint if month_hint in MONTHS else None)

    record_checks = []
    for m in note.get("mentioned_values", []):
        d = m.get("dimension")
        if d not in DIMENSIONS:
            continue
        rec = series[d][MONTHS.index(month)] if month else None
        if month is None:
            status, text = "no_month", "The note doesn't say which month; not compared with the register."
        elif rec is None:
            status, text = "no_record", f"No register entry for {d} in {month}."
        elif abs(rec - m["value"]) <= 0.5:
            status, text = "matches", f"Matches the register ({rec:g} in {month})."
        else:
            status, text = "differs", f"The register says {rec:g} for {month}, the note says {m['value']:g}."
        record_checks.append({"dimension": d, "month": month, "said": m["value"], "as_said": m.get("as_said", ""),
                              "register": rec, "status": status, "text": text})

    said = (note.get("student_name_said") or "").strip()
    first = student["alias"].split()[0].lower()
    name_check = None
    if said:
        ok = first in said.lower()
        name_check = {"said": said, "student": student["alias"], "ok": ok,
                      "text": "" if ok else f"The note mentions '{said}', but it is being saved for {student['alias']}."}

    itype = note.get("intervention_type") if note.get("intervention_type") in INTERVENTIONS else None
    suggestion = None
    if itype:
        status = note.get("intervention_status") or "done"
        suggestion = {"student_id": student["id"], "month": month or "", "type": itype,
                      "note": ("Planned: " if status == "planned" else "") + (note.get("intervention_note") or ""),
                      "status": status}

    return {
        "month": month,
        "transcript_mr": note.get("transcript_mr", ""),
        "translation_en": note.get("translation_en", ""),
        "dimensions": [d for d in note.get("dimensions", []) if d in DIMENSIONS],
        "record_checks": record_checks,
        "name_check": name_check,
        "intervention_suggestion": suggestion,  # the mentor confirms it via POST /interventions
        "action_items": note.get("action_items", []),
    }
