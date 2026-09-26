"""AI API routes. Owner: Om. Prompts and schemas: docs/PLAN.md Part G."""
from fastapi import APIRouter, Depends, HTTPException, UploadFile
from google.genai import errors as genai_errors
from sqlmodel import Session, select

import flags
from ai import copilot, register_lens, review_pack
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
    Flags are recomputed for every saved student. Returns {saved, created, updated, open_flags}.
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

    # New register data should raise (or clear) flags straight away.
    open_flags = 0
    for sid in sorted({r["student_id"] for r in rows}):
        open_flags += sum(f.status == "open" for f in flags.recompute_student(session, sid, commit=False))
    session.commit()
    return {"saved": created + updated, "created": created, "updated": updated, "open_flags": open_flags}


@router.post("/voice")
async def voice(audio: UploadFile, student_id: str):
    """Bol (B): Marathi voice note -> transcript, translation, dimensions, intervention. See voice.py."""
    _todo("voice")


@router.post("/ask")
def ask(payload: dict):
    """Ask Avlokan (E): {question} -> {answer, sentences[], receipts[], unverified[], tools_used[], model}.
    See copilot.py + tools.py. sentences[]: {text, refs[], ok, reasons[]}; show !ok sentences in red and
    the banner "⚠ n claims unverified" when unverified is non-empty. receipts[]: {ref, parts[]} for the chips."""
    q = (payload.get("question") or "").strip()
    if not q:
        raise HTTPException(422, "question is required")
    try:
        return copilot.ask(q)
    except (RuntimeError, genai_errors.APIError) as e:
        raise HTTPException(503, f"Ask Avlokan unavailable, try again: {e}")


@router.post("/review/{student_id}")
def review(student_id: str, session: Session = Depends(get_session)):
    """Fact-checked Review Pack (F): {student, sections, questions_for_mentor_meeting, removed[], stats}.
    See review_pack.py + factcheck.py. Each sentence: {text_en, text_mr, status: verified|quote|opinion,
    claims: [{dimension, month, value, recorded, ok}]}; removed[] items add `section` and `reasons`."""
    try:
        return review_pack.build_review(session, student_id)
    except (RuntimeError, genai_errors.APIError) as e:
        raise HTTPException(503, f"Review Pack unavailable, try again: {e}")


@router.get("/students/{student_id}/meeting-card")
def meeting_card(student_id: str, session: Session = Depends(get_session)):
    """Mentor Meeting Card (J): reuses verified review sentences + look-alike + target."""
    try:
        return review_pack.meeting_card(session, student_id)
    except (RuntimeError, genai_errors.APIError) as e:
        raise HTTPException(503, f"Meeting Card unavailable, try again: {e}")


@router.post("/tone")
def tone(payload: dict):
    """Tone Guard (G, stretch). See tone.py."""
    _todo("tone")
