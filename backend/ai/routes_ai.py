"""AI API routes. Owner: Om. Prompts and schemas: docs/PLAN.md Part G."""
from fastapi import APIRouter, HTTPException, UploadFile

router = APIRouter(tags=["ai"])


def _todo(name: str):
    raise HTTPException(status_code=501, detail=f"TODO: {name}")


@router.post("/capture/register")
async def capture_register(image: UploadFile):
    """Register Lens (A): image -> preview rows with confidence. See register_lens.py."""
    _todo("capture_register")


@router.post("/capture/confirm")
def capture_confirm(payload: dict):
    """Save mentor-confirmed rows into the Avlokan table (source='register_lens')."""
    _todo("capture_confirm")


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
