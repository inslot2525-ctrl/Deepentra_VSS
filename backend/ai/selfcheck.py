"""Self-Check theme tagging (H), Part G.4, Flash-Lite. Only explicitly written content; no emotion inference.

Called by Aditya's POST /selfcheck as `tag(text)`. Code, not the model, has the last word:
themes outside the fixed list are dropped, and an explicit request for help or a safety word always sets
needs_human_followup (the model can add follow-ups, never remove them).

Owner: Om. Spec: docs/PLAN.md.
"""
import re

from pydantic import BaseModel

from ai import gemini

PROMPT_VERSION = 1
THEMES = ["homesickness", "finances", "academics_difficulty", "health", "workload", "peers", "family", "other"]


class SelfCheckTags(BaseModel):
    hard_thing_en: str
    themes: list[str]
    needs_human_followup: bool


SYSTEM = f"""A hostel student wrote what feels hard this month (Marathi or English). Translate it to English
(if it is already English, copy it) and tag themes ONLY from what the student explicitly wrote.
Allowed themes: {", ".join(THEMES)}. Use "other" only if nothing else fits; use no theme for an empty or "nothing" answer.
Do not infer emotions, mental state or personality. Do not diagnose.
needs_human_followup = true only if the student explicitly asks for help or mentions safety (being hurt,
threatened, harassed, unsafe, or wanting to harm themselves)."""

# Explicit words only (English + Marathi). A match forces a follow-up; it never labels the student.
_FOLLOWUP = re.compile(
    r"\b(help me|need help|please help|unsafe|not safe|harass\w*|threat\w*|beat me|hurt me|hurting me|"
    r"kill myself|suicide|end my life|abuse\w*)\b|मदत करा|मदत हवी|मदत पाहिजे|असुरक्षित|छळ|धमकी|मारहाण|आत्महत्या",
    re.IGNORECASE,
)


def tag(text: str) -> dict:
    text = (text or "").strip()
    if not text:
        return {"hard_thing_en": "", "themes": [], "needs_human_followup": False}
    out = gemini.call(["selfcheck", text, PROMPT_VERSION], text, schema=SelfCheckTags, system=SYSTEM,
                      model=gemini.lite_model(), temperature=0)
    themes = [t for t in dict.fromkeys(out.get("themes", [])) if t in THEMES]
    explicit = bool(_FOLLOWUP.search(text) or _FOLLOWUP.search(out.get("hard_thing_en", "")))
    return {
        "hard_thing_en": out.get("hard_thing_en", "").strip(),
        "themes": themes,
        "needs_human_followup": bool(out.get("needs_human_followup")) or explicit,
        "followup_reason": "explicit words" if explicit else ("model" if out.get("needs_human_followup") else ""),
    }
