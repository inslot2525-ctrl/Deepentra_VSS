"""AI API routes. Owner: Om. Prompts and schemas: docs/PLAN.md Part G."""
from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from google.genai import errors as genai_errors
from sqlmodel import Session, select

import flags
import routes_core
from ai import copilot, register_lens, review_pack
from ai import tone as tone_guard
from ai import voice as voice_notes
from db import get_session
from models import CONDUCT, DIMENSIONS, Avlokan, Note, Student

router = APIRouter(tags=["ai"])

IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/heic", "image/heif"}


def _todo(name: str):
    raise HTTPException(status_code=501, detail=f"TODO: {name}")


@router.post("/capture/register")
async def capture_register(image: UploadFile, month: str = Form(""), session: Session = Depends(get_session)):
    """Register Lens (A): any table photo -> preview. See register_lens.py.

    Multipart `image` + optional form field `month` (used when the register doesn't say which month).
    Returns {title, columns[{index, header, maps_to, month, in_dataset, note}], fields_found[], extra_columns[],
             rows[{student_id|null, student_label, student_name_read, student_reasons[], month|null, saveable,
                   cells{<field>: {value, raw_text, confidence, amber, reasons[]}}, extra{<header>: {raw_text,
                   confidence}}, source_row}], unreadable_notes[], stats}.
    Columns not in the dataset are read and returned in `extra` but never saved. Nothing is saved until confirm.
    """
    mime = image.content_type or "image/jpeg"
    if mime not in IMAGE_TYPES:
        raise HTTPException(415, f"Unsupported image type {mime}; use JPEG, PNG, WEBP or HEIC")
    data = await image.read()
    students = {s.id: s.alias for s in session.exec(select(Student)).all()}
    try:
        return register_lens.read_register(data, mime, students, month or None)
    except (RuntimeError, genai_errors.APIError) as e:  # DEMO_MODE cache miss, missing key, Gemini overloaded
        raise HTTPException(503, f"Register Lens unavailable, try again: {e}")


@router.post("/capture/csv")
async def capture_csv(file: UploadFile, month: str = Form(""), session: Session = Depends(get_session)):
    """CSV upload (Excel: File > Save As > CSV UTF-8). No AI: columns are mapped by name, then the same validation
    as Register Lens. Same response shape as /capture/register, so the same confirm grid is used."""
    name = file.filename or "upload.csv"
    if not name.lower().endswith((".csv", ".tsv", ".txt")):
        raise HTTPException(415, "Upload a .csv file (in Excel: File > Save As > CSV UTF-8)")
    data = await file.read()
    if not data.strip():
        raise HTTPException(422, "The file is empty")
    students = {s.id: s.alias for s in session.exec(select(Student)).all()}
    return register_lens.read_csv(data, name, students, month or None)


@router.post("/capture/confirm")
def capture_confirm(payload: dict, session: Session = Depends(get_session)):
    """Save mentor-confirmed rows into the Avlokan table (source='register_lens').

    Payload: {rows: [{student_id, month, <dimension>|conduct_incidents: number|null, conduct_note?}]}. A null or missing dimension leaves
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
        if r.get(CONDUCT) is not None:
            row.conduct_incidents = int(r[CONDUCT])
        if r.get("conduct_note"):
            row.conduct_note = str(r["conduct_note"])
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
async def voice(audio: UploadFile, student_id: str, month: str = "", save: bool = True, confirm_name: bool = False,
                session: Session = Depends(get_session)):
    """Bol (B): Marathi voice note -> transcript, translation, dimensions, intervention. See voice.py.

    Multipart `audio` (webm/mp3/wav/m4a/ogg) + query `student_id`, optional `month` (used if the note doesn't say one)
    and `save` (default true: saves the transcript as a Note, source='voice'; the audio itself is never stored).
    Returns {month, transcript_mr, translation_en, dimensions[], record_checks[{dimension, month, said, as_said,
    register, status: matches|differs|no_record|no_month, text}], name_check {said, student, ok, text} | null,
    intervention_suggestion {student_id, month, type, note, status} | null, action_items[], note_saved,
    not_saved_reason?}. If the spoken name doesn't match the student, nothing is saved unless confirm_name=true.
    The mentor confirms the suggestion with POST /interventions.
    """
    st = session.get(Student, student_id)
    if st is None:
        raise HTTPException(404, f"Student {student_id} not found")
    data = await audio.read()
    if not data:
        raise HTTPException(422, "The audio file is empty")
    try:
        note = voice_notes.transcribe(data, voice_notes.mime_for(audio.filename, audio.content_type))
    except (RuntimeError, genai_errors.APIError) as e:
        raise HTTPException(503, f"Voice note unavailable, try again: {e}")

    j = routes_core.journey(student_id, session)
    out = voice_notes.check(note, j["student"], j["series"], month.title()[:3] if month else None)

    out["note_saved"] = False
    name_ok = out["name_check"] is None or out["name_check"]["ok"] or confirm_name
    if not name_ok:
        out["not_saved_reason"] = out["name_check"]["text"] + " Resend with confirm_name=true to save it anyway."
    elif save and not out["month"]:
        out["not_saved_reason"] = "The note doesn't say which month; resend with ?month=Oct (for example)."
    if save and name_ok and out["month"] and out["transcript_mr"]:
        exists = session.exec(select(Note).where(Note.student_id == student_id, Note.month == out["month"],
                                                 Note.text_mr == out["transcript_mr"])).first()
        if exists is None:  # re-uploading the same clip doesn't duplicate the note
            session.add(Note(student_id=student_id, month=out["month"], text_mr=out["transcript_mr"],
                             text_en=out["translation_en"], source="voice"))
            session.commit()
        out["note_saved"] = True
    return out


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
def tone(payload: dict, session: Session = Depends(get_session)):
    """Tone Guard (G, stretch). See tone.py.

    Body: {text, student_id?}. With student_id, the rewrite may cite the student's record and is fact-checked.
    Returns {flagged, issues[], rewrite: {text_en, text_mr, verified, reasons[], claims[]} | null, note}.
    """
    text = (payload.get("text") or "").strip()
    if not text:
        raise HTTPException(422, "text is required")
    sid = payload.get("student_id") or None
    series = quotable = None
    if sid:
        j = routes_core.journey(sid, session)  # 404 for an unknown student
        series = j["series"]
        quotable = review_pack._quotable(j)
    try:
        return tone_guard.check_tone(text, sid, series, quotable)
    except (RuntimeError, genai_errors.APIError) as e:
        raise HTTPException(503, f"Tone Guard unavailable, try again: {e}")
