"""Register Lens (A), Part G.2: read ANY table photo, map its columns to the dataset, flag the rest.

Registers differ from hostel to hostel, so nothing about the layout is assumed:
  1. Gemini reads the whole table verbatim: every header and every cell, in column order, with a confidence,
     and suggests which dataset field each column is (or "none"). Wide layouts are supported: a column can carry
     its own month ("Yoga Oct").
  2. Code decides:
     - column mapping: only known targets are accepted; header synonyms back up the model; a second column mapped to
       the same field is treated as extra;
     - columns that aren't in the dataset are still returned (`extra`) and flagged "not in dataset", never saved;
     - each row's student is matched by ID or by name against the DB. A bare number ("1") is NOT assumed to be S001;
     - month comes from a month column, the column itself, the table title, or the mentor's choice (`month_hint`);
     - a cell is amber if the model is unsure, the value is out of range, or `value` disagrees with the written digits.
Nothing is saved until the mentor confirms (/capture/confirm).

Owner: Om. Spec: docs/PLAN.md.
"""
import hashlib
import os
import re
from typing import Optional

import yaml
from pydantic import BaseModel

from ai import gemini
from models import CONDUCT, DIMENSIONS, MONTHS

PROMPT_VERSION = 2
AMBER_CONFIDENCE = 0.7
ID_TARGETS = ["student_id", "student_name", "month"]
VALUE_TARGETS = DIMENSIONS + [CONDUCT]
TEXT_TARGETS = ["conduct_note"]
TARGETS = ID_TARGETS + VALUE_TARGETS + TEXT_TARGETS


class Column(BaseModel):
    header: str               # exactly as written
    maps_to: str              # one of TARGETS, or "none"
    month: Optional[str] = None  # only for wide layouts where the column itself is one month


class RawCell(BaseModel):
    text: str                 # exactly as written ("" if empty)
    confidence: float


class TableRow(BaseModel):
    cells: list[RawCell]      # one per column, same order as `columns`


class TableRead(BaseModel):
    title: str
    month_hint: Optional[str] = None   # a month named in the title or page, as Jul..Dec
    columns: list[Column]
    rows: list[TableRow]
    unreadable_notes: list[str]


SYSTEM = f"""You read a photo of a table (usually a VSS hostel 'Avlokan' register, but it may be any table).
Headers may be Marathi or English, handwritten or printed, in any order. Read EVERY column and EVERY row
verbatim; never skip a column because it seems irrelevant. Copy each cell exactly as written into `text`
(keep Devanagari digits as written), "" if empty. confidence < 0.7 if a cell is ambiguous, overwritten or smudged.
For each column, maps_to is the dataset field it holds, or "none" if it is not one of them:
  student_id (ID / क्रमांक / roll no), student_name (name / नाव), month (महिना),
  academics_pct (marks %, गुण), class_attendance_pct (attendance %, उपस्थिती), yoga_days (योग),
  earn_learn_hrs (Earn & Learn hours, कमवा व शिका), volunteering_count (सेवा / volunteering),
  duty_completion_pct (hostel/mess duty %, काम), {CONDUCT} (conduct/behaviour incidents, count),
  conduct_note (conduct remark text).
Only map a column if you are confident it measures that field in that unit; otherwise "none".
If a column is one month of a field (e.g. "Yoga Oct"), set maps_to to the field and month to Jul..Dec.
month_hint: a month named in the title/page, as Jul, Aug, Sep, Oct, Nov or Dec, else null.
Put anything you cannot read in unreadable_notes. Output only the schema."""

_DEVANAGARI = str.maketrans("०१२३४५६७८९", "0123456789")
_MARATHI_MONTHS = {
    "जुलै": "Jul", "ऑगस्ट": "Aug", "सप्टेंबर": "Sep", "ऑक्टोबर": "Oct", "नोव्हेंबर": "Nov", "डिसेंबर": "Dec",
}
# Backup for the model's mapping: header words -> field (checked only when the model said "none").
_SYNONYMS = [
    (r"\b(roll|student\s*id|id)\b|क्रमांक", "student_id"),
    (r"\bname\b|नाव", "student_name"),
    (r"\bmonth\b|महिना", "month"),
    (r"\b(marks?|academics?|score)\b|गुण", "academics_pct"),
    (r"\battendance\b|उपस्थिती", "class_attendance_pct"),
    (r"\byoga\b|योग", "yoga_days"),
    (r"earn\s*(&|and)?\s*learn|कमवा", "earn_learn_hrs"),
    (r"\b(volunteer\w*|seva)\b|सेवा", "volunteering_count"),
    (r"\b(duty|mess)\b|काम", "duty_completion_pct"),
    (r"\b(conduct|incidents?|behaviou?r)\b|वर्तन", CONDUCT),
]


def _field_max() -> dict:
    with open(os.path.join(os.path.dirname(__file__), "..", "config.yaml"), encoding="utf-8") as f:
        norm = yaml.safe_load(f)["normalise"]
    return {
        "academics_pct": 100, "class_attendance_pct": 100, "duty_completion_pct": 100,
        "yoga_days": 31,
        "earn_learn_hrs": norm["earn_learn_hrs_max"],
        "volunteering_count": norm["volunteering_count_max"],
        CONDUCT: 31,
    }


def normalise_month(m: Optional[str]) -> Optional[str]:
    m = (m or "").strip()
    for mr, en in _MARATHI_MONTHS.items():
        if mr in m:
            return en
    num = m.translate(_DEVANAGARI)
    if num.isdigit():  # "10" -> Oct (only Jul..Dec are in the cycle)
        return {7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec"}.get(int(num))
    m = m[:3].title()
    return m if m in MONTHS else None


def normalise_id(s: str) -> str:
    """'s 12', 'S-012', 'स१२' -> 'S012'. Returns the input unchanged if there are no digits."""
    digits = re.sub(r"\D", "", (s or "").translate(_DEVANAGARI))
    return f"S{int(digits):03d}" if digits else (s or "").strip()


def parse_number(raw: str) -> Optional[float]:
    m = re.search(r"-?\d+(?:\.\d+)?", (raw or "").translate(_DEVANAGARI))
    return float(m.group()) if m else None


def _map_columns(columns: list[dict]) -> list[dict]:
    """Validate the model's mapping; returns one entry per column: {index, header, maps_to, month, in_dataset, note}."""
    out, used = [], set()
    for i, c in enumerate(columns):
        header = (c.get("header") or "").strip()
        target = c.get("maps_to") if c.get("maps_to") in TARGETS else "none"
        note = ""
        if target == "none":
            for pat, t in _SYNONYMS:
                if re.search(pat, header, re.IGNORECASE):
                    target, note = t, "matched by header name"
                    break
        month = normalise_month(c.get("month")) if target in VALUE_TARGETS else None
        key = (target, month)
        if target != "none" and key in used:
            target, note = "none", f"a second '{header}' column; only the first is used"
        if target != "none":
            used.add(key)
        out.append({"index": i, "header": header or f"Column {i + 1}", "maps_to": target, "month": month,
                    "in_dataset": target != "none", "note": note or ("" if target != "none" else "not in dataset")})
    return out


def _match_student(id_text: str, name_text: str, students: dict[str, str]) -> tuple[Optional[str], list[str]]:
    """students: {id: alias}. Returns (student_id or None, reasons)."""
    reasons = []
    by_id = None
    raw_id = (id_text or "").strip()
    if raw_id:
        has_prefix = bool(re.match(r"^\s*([sSपp]|स)", raw_id))
        cand = normalise_id(raw_id)
        if cand in students and has_prefix:
            by_id = cand
        elif cand in students:
            reasons.append(f"ID written as '{raw_id}' (no S prefix): check it is {cand}")
            by_id = cand
        else:
            reasons.append(f"ID '{raw_id}' is not in the dataset")

    by_name = None
    name = (name_text or "").strip().lower()
    if name:
        parts = name.split()
        hits = [sid for sid, alias in students.items()
                if parts and alias.lower().split()[0] == parts[0]
                and (len(parts) == 1 or alias.lower().split()[1][:1] == parts[-1][:1])]
        if len(hits) == 1:
            by_name = hits[0]
        elif by_id in hits:
            by_name = by_id  # the ID picks one of several students with this name
        elif len(hits) > 1:
            reasons.append(f"name '{name_text}' matches {len(hits)} students")
        else:
            # a written name that matches nobody outweighs an ID: "1" next to "Aarav Sharma" is not S001
            ignored = f" (ID '{raw_id}' ignored)" if raw_id else ""
            return None, [f"'{name_text}' is not in the dataset{ignored}"]

    if by_id and by_name and by_id != by_name:
        return None, reasons + [f"ID {by_id} and name '{name_text}' point to different students"]
    sid = by_id or by_name
    if sid and not by_id and raw_id == "":
        reasons.append(f"matched by name to {sid}: check")
    return sid, reasons


def validate(table: dict, students: dict[str, str], month_hint: Optional[str] = None) -> dict:
    """Pure function (no DB, no AI). students: {id: alias}. Returns the preview the Capture grid renders."""
    maxes = _field_max()
    cols = _map_columns(table.get("columns", []))
    col_of = {c["maps_to"]: c for c in cols if c["maps_to"] in ID_TARGETS}
    default_month = normalise_month(month_hint) or normalise_month(table.get("month_hint"))

    def text(row, c):
        cells = row.get("cells", [])
        return cells[c["index"]] if c and c["index"] < len(cells) else {"text": "", "confidence": 0}

    rows: dict[tuple, dict] = {}
    order = []
    for n, row in enumerate(table.get("rows", [])):
        id_cell, name_cell = text(row, col_of.get("student_id")), text(row, col_of.get("student_name"))
        if not any((c.get("text") or "").strip() for c in row.get("cells", [])):
            continue  # blank line
        sid, student_reasons = _match_student(id_cell["text"], name_cell["text"], students)
        label = sid or (name_cell["text"] or id_cell["text"] or f"row {n + 1}").strip()
        row_month = normalise_month(text(row, col_of.get("month"))["text"]) if "month" in col_of else None
        extra = {c["header"]: {"raw_text": text(row, c).get("text", ""), "confidence": text(row, c).get("confidence", 0)}
                 for c in cols if not c["in_dataset"]}

        if not any(c["maps_to"] in VALUE_TARGETS + TEXT_TARGETS for c in cols):
            # nothing to save, but the row is still read and shown (e.g. a table with none of our fields)
            rows[(label, "?", n)] = {"student_id": sid, "student_label": label, "student_name_read": name_cell["text"],
                                     "student_reasons": student_reasons, "month": row_month or default_month,
                                     "cells": {}, "extra": extra, "saveable": False, "source_row": n + 1}
            order.append((label, "?", n))
            continue
        for c in cols:
            if c["maps_to"] not in VALUE_TARGETS + TEXT_TARGETS:
                continue
            month = c["month"] or row_month or default_month
            key = (label, month or "?", n if not sid else None)
            if key not in rows:
                rows[key] = {"student_id": sid, "student_label": label, "student_name_read": name_cell["text"],
                             "student_reasons": student_reasons, "month": month, "cells": {}, "extra": extra,
                             "saveable": bool(sid and month), "source_row": n + 1}
                order.append(key)
            cell = text(row, c)
            raw, conf = (cell.get("text") or "").strip(), cell.get("confidence", 0)
            if c["maps_to"] in TEXT_TARGETS:
                rows[key]["cells"][c["maps_to"]] = {"value": raw or None, "raw_text": raw, "confidence": conf,
                                                    "amber": conf < AMBER_CONFIDENCE and bool(raw),
                                                    "reasons": [] if conf >= AMBER_CONFIDENCE or not raw else
                                                    [f"low confidence {conf:.2f}"]}
                continue
            v = parse_number(raw)
            reasons = []
            if not raw:
                reasons.append("empty")
            elif v is None:
                reasons.append(f"not a number: '{raw}'")
            elif not 0 <= v <= maxes[c["maps_to"]]:
                reasons.append(f"out of range 0-{maxes[c['maps_to']]}")
            if raw and conf < AMBER_CONFIDENCE:
                reasons.append(f"low confidence {conf:.2f}")
            rows[key]["cells"][c["maps_to"]] = {"value": v, "raw_text": raw, "confidence": conf,
                                                "amber": bool(reasons), "reasons": reasons}

    out_rows = [rows[k] for k in order]
    for r in out_rows:
        if not r["cells"]:
            r["student_reasons"] = r["student_reasons"] + ["no dataset columns in this table: shown, not saved"]
        elif r["month"] is None:
            r["student_reasons"] = r["student_reasons"] + ["month unknown: choose the month before reading"]
    n_cells = sum(len(r["cells"]) for r in out_rows)
    return {
        "title": table.get("title", ""),
        "columns": cols,
        "fields_found": [f for f in VALUE_TARGETS + TEXT_TARGETS if any(f in r["cells"] for r in out_rows)],
        "extra_columns": [c["header"] for c in cols if not c["in_dataset"]],
        "rows": out_rows,
        "unreadable_notes": table.get("unreadable_notes", []),
        "stats": {"table_rows": len(table.get("rows", [])), "rows": len(out_rows), "cells": n_cells,
                  "amber": sum(c["amber"] for r in out_rows for c in r["cells"].values()),
                  "saveable_rows": sum(r["saveable"] for r in out_rows),
                  "extra_columns": sum(not c["in_dataset"] for c in cols)},
    }


def extract(image_bytes: bytes, mime_type: str = "image/jpeg") -> dict:
    from google.genai import types
    img = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
    return gemini.call(
        ["lens", hashlib.md5(image_bytes).hexdigest(), PROMPT_VERSION],
        [img, "Read the whole table."],
        schema=TableRead,
        system=SYSTEM,
        temperature=0,
        timeout_s=60,  # a whole table photo takes longer than text
    )


def read_register(image_bytes: bytes, mime_type: str, students: dict[str, str], month_hint: Optional[str] = None) -> dict:
    return validate(extract(image_bytes, mime_type), students, month_hint)
