"""AI API routes. Owner: Om. Prompts and schemas: docs/PLAN.md Part G."""
from fastapi import APIRouter, Depends, HTTPException, UploadFile
from google.genai import errors as genai_errors
from sqlmodel import Session, select

from ai import register_lens
from db import get_session
from models import DIMENSIONS, Avlokan, Student

router = APIRouter(tags=["ai"])

IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/heic", "image/heif"}


def _todo(name: str):
    raise HTTPException(status_code=501, detail=f"TODO: {name}")


@router.post("/capture/register")
async def capture_register(image: UploadFile, session: Session = Depends(get_session)):
    """Register Lens (A): image -> preview rows with confidence. See register_lens.py.

    Returns {rows: [{student_id, month, cells: {<dimension>: {value, raw_text, confidence, amber, reasons[]}}}],
             unreadable_notes[], stats: {rows, cells, amber}}. Nothing is saved until /capture/confirm.
    """
    mime = image.content_type or "image/jpeg"
    if mime not in IMAGE_TYPES:
        raise HTTPException(415, f"Unsupported image type {mime}; use JPEG, PNG, WEBP or HEIC")
    data = await image.read()
    known_ids = set(session.exec(select(Student.id)).all())
    try:
        return register_lens.read_register(data, mime, known_ids)
    except (RuntimeError, genai_errors.APIError) as e:  # DEMO_MODE cache miss, missing key, Gemini overloaded
        raise HTTPException(503, f"Register Lens unavailable, try again: {e}")


@router.post("/capture/confirm")
def capture_confirm(payload: dict, session: Session = Depends(get_session)):
    """Save mentor-confirmed rows into the Avlokan table (source='register_lens').

    Payload: {rows: [{student_id, month, <dimension>: number|null, ...}]}. A null or missing dimension leaves
    any existing value alone. An existing (student_id, month) row is updated; otherwise a new one is created.
    Returns {saved, created, updated}.
    """
    rows = payload.get("rows") or []
    known_ids = set(session.exec(select(Student.id)).all())
    errors = []
    for i, r in enumerate(rows):
        if r.get("student_id") not in known_ids:
            errors.append(f"row {i}: unknown student_id {r.get('student_id')!r}")
        if register_lens.normalise_month(r.get("month", "")) is None:
            errors.append(f"row {i}: unknown month {r.get('month')!r}")
    if errors:
        raise HTTPException(422, {"errors": errors})

    created = updated = 0
    for r in rows:
        month = register_lens.normalise_month(r["month"])
        row = session.exec(
            select(Avlokan).where(Avlokan.student_id == r["student_id"], Avlokan.month == month)
        ).first()
        if row is None:
            row = Avlokan(student_id=r["student_id"], month=month)
            created += 1
        else:
            updated += 1
        for d in DIMENSIONS:
            if r.get(d) is not None:
                setattr(row, d, float(r[d]))
        row.source = "register_lens"
        session.add(row)
    session.commit()
    return {"saved": created + updated, "created": created, "updated": updated}


@router.post("/voice")
async def voice(audio: UploadFile, student_id: str):
    """Bol (B): Marathi voice note -> transcript, translation, dimensions, intervention. See voice.py."""
    _todo("voice")


@router.post("/ask")
def ask(payload: dict):
    """Ask Avlokan (E): {question} -> {answer, receipts[], unverified[]}. See copilot.py + tools.py."""
    _todo("ask")


@router.post("/review/{student_id}")
def review(student_id: str):
    """Fact-checked Review Pack (F): {sections, removed[]}. See review_pack.py + factcheck.py."""
    _todo("review")


@router.get("/students/{student_id}/meeting-card")
def meeting_card(student_id: str):
    """Mentor Meeting Card (J): reuses verified review sentences + look-alike + target."""
    _todo("meeting_card")


@router.post("/tone")
def tone(payload: dict):
    """Tone Guard (G, stretch). See tone.py."""
    _todo("tone")
