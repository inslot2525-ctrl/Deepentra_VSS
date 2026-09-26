"""Register Lens (A), Part G.2: Gemini vision -> Extraction schema; backend validation forces amber cells.

Gemini only reads the photo. Code decides what is trustworthy: a cell is amber if the model is unsure,
the value is out of range, the student ID or month is unknown, or `value` disagrees with the digits in `raw_text`.
The mentor confirms amber cells in the grid before anything is saved.

Owner: Om. Spec: docs/PLAN.md.
"""
import hashlib
import os
import re
from typing import Optional

import yaml
from pydantic import BaseModel

from ai import gemini
from models import DIMENSIONS, MONTHS

AMBER_CONFIDENCE = 0.7


class Cell(BaseModel):
    student_id: str
    month: str
    field: str
    value: Optional[float] = None
    raw_text: str
    confidence: float


class Extraction(BaseModel):
    rows: list[Cell]
    unreadable_notes: list[str]


SYSTEM = """You digitise a VSS hostel 'Avlokan' register photo. Headers may be Marathi or English.
Map columns: academics_pct (गुण/Marks %), class_attendance_pct (उपस्थिती), yoga_days (योग),
earn_learn_hrs (कमवा व शिका), volunteering_count (सेवा), duty_completion_pct (काम).
Output one cell per student per month per column. month is a 3-letter English month: Jul, Aug, Sep, Oct, Nov, Dec.
Convert Devanagari digits (०-९) to Arabic numerals. Copy exactly what is written into raw_text.
confidence < 0.7 if handwriting is ambiguous, overwritten or smudged. Never guess a student ID: if unreadable,
value=null and explain in unreadable_notes. Output only the schema."""

_DEVANAGARI = str.maketrans("०१२३४५६७८९", "0123456789")
_MARATHI_MONTHS = {
    "जुलै": "Jul", "ऑगस्ट": "Aug", "सप्टेंबर": "Sep", "ऑक्टोबर": "Oct", "नोव्हेंबर": "Nov", "डिसेंबर": "Dec",
}


def _field_max() -> dict:
    with open(os.path.join(os.path.dirname(__file__), "..", "config.yaml"), encoding="utf-8") as f:
        norm = yaml.safe_load(f)["normalise"]
    return {
        "academics_pct": 100, "class_attendance_pct": 100, "duty_completion_pct": 100,
        "yoga_days": 31,
        "earn_learn_hrs": norm["earn_learn_hrs_max"],
        "volunteering_count": norm["volunteering_count_max"],
    }


def normalise_month(m: str) -> Optional[str]:
    m = (m or "").strip()
    if m in _MARATHI_MONTHS:
        return _MARATHI_MONTHS[m]
    m = m[:3].title()
    return m if m in MONTHS else None


def normalise_id(s: str) -> str:
    """'s 12', 'S-012', 'स१२' -> 'S012'. Returns the input unchanged if there are no digits."""
    digits = re.sub(r"\D", "", (s or "").translate(_DEVANAGARI))
    return f"S{int(digits):03d}" if digits else (s or "").strip()


def parse_number(raw: str) -> Optional[float]:
    m = re.search(r"\d+(?:\.\d+)?", (raw or "").translate(_DEVANAGARI))
    return float(m.group()) if m else None


def validate(extraction: dict, known_ids: set[str]) -> dict:
    """Pure function (no DB, no AI) so it can be tested. Returns the preview the Capture grid renders:
    rows grouped by (student_id, month), each with every DIMENSION as a cell {value, raw_text, confidence, amber, reasons}.
    """
    maxes = _field_max()
    rows: dict[tuple, dict] = {}
    for c in extraction.get("rows", []):
        sid, month = normalise_id(c["student_id"]), normalise_month(c["month"])
        reasons = []
        if sid not in known_ids:
            reasons.append(f"unknown student ID '{c['student_id']}'")
        if month is None:
            reasons.append(f"unknown month '{c['month']}'")
        if c["field"] not in DIMENSIONS:
            continue  # a column we don't track (e.g. a serial number); nothing to save
        v = c.get("value")
        if v is None:
            reasons.append("unreadable")
        else:
            if not 0 <= v <= maxes[c["field"]]:
                reasons.append(f"out of range 0-{maxes[c['field']]}")
            parsed = parse_number(c.get("raw_text", ""))
            if parsed is not None and abs(parsed - v) > 0.01:
                reasons.append(f"value {v:g} differs from written '{c['raw_text']}'")
        if c.get("confidence", 0) < AMBER_CONFIDENCE:
            reasons.append(f"low confidence {c.get('confidence', 0):.2f}")

        key = (sid, month or c["month"])
        row = rows.setdefault(key, {"student_id": key[0], "month": key[1], "cells": {}})
        row["cells"][c["field"]] = {
            "value": v, "raw_text": c.get("raw_text", ""), "confidence": c.get("confidence", 0),
            "amber": bool(reasons), "reasons": reasons,
        }

    out_rows = sorted(rows.values(), key=lambda r: (r["student_id"], MONTHS.index(r["month"]) if r["month"] in MONTHS else 99))
    for r in out_rows:  # columns the model didn't return at all are missing, and therefore amber
        for d in DIMENSIONS:
            r["cells"].setdefault(d, {"value": None, "raw_text": "", "confidence": 0, "amber": True, "reasons": ["not found"]})
    n_cells = sum(len(r["cells"]) for r in out_rows)
    n_amber = sum(c["amber"] for r in out_rows for c in r["cells"].values())
    return {
        "rows": out_rows,
        "unreadable_notes": extraction.get("unreadable_notes", []),
        "stats": {"rows": len(out_rows), "cells": n_cells, "amber": n_amber},
    }


def extract(image_bytes: bytes, mime_type: str = "image/jpeg") -> dict:
    from google.genai import types
    img = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
    return gemini.call(
        ["lens", hashlib.md5(image_bytes).hexdigest()],
        [img, "Extract all rows."],
        schema=Extraction,
        system=SYSTEM,
        temperature=0,
        timeout_s=45,  # a photo takes longer than text
    )


def read_register(image_bytes: bytes, mime_type: str, known_ids: set[str]) -> dict:
    return validate(extract(image_bytes, mime_type), known_ids)
