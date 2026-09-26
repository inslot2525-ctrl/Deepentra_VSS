"""Tone Guard (G, stretch), Part G.7, Flash-Lite.

Reviews a mentor's note for labelling, judgemental, caste/region/gender-based or speculative language and suggests
a rewrite that states observable facts and a next step. It audits the adult's wording, never the student.

Code checks the model:
  - a fixed list of labelling words (English + Marathi) always flags the note (the model can add flags, not remove them);
  - the suggested rewrite's numbers go through factcheck.check_sentence, so a rewrite can't invent data.

Owner: Om. Spec: docs/PLAN.md.
"""
import json
import re
from typing import Optional

from pydantic import BaseModel

from ai import factcheck, gemini
from ai.review_pack import MR_GLOSSARY, Claim
from models import MONTHS

PROMPT_VERSION = 3


class ToneCheck(BaseModel):
    flagged: bool
    issues: list[str]
    suggested_rewrite_en: str
    suggested_rewrite_mr: str
    claims: list[Claim]


SYSTEM = """Review a hostel mentor's note about a student. Flag labelling, judgemental, caste/region/gender-based or
speculative language (guessing at motives, feelings, character or family background). Each issue quotes the words
and says briefly why. If the note is already factual and respectful, flagged = false, no issues, and empty rewrites.
Otherwise suggest a rewrite (English and a faithful Marathi translation with the same digits and full Marathi month
names) that keeps the note's topic, states observable facts from the student's record and one supportive next step.
Write dimensions in plain words ("4 yoga days in Oct", "54% academics"), refer to "the student" / "विद्यार्थी",
and use only months and values present in the record. List a claim for every number in the rewrite (student_id,
dimension key, 3-letter month, value exactly as in the record). Without a record, the rewrite describes what to
observe instead, with no numbers. Never add a score, risk or prediction.
""" + MR_GLOSSARY

_LABELS = re.compile(
    r"\b(lazy|careless|useless|hopeless|stupid|dumb|dull|idiot\w*|good[- ]for[- ]nothing|bad attitude|attitude problem|"
    r"arrogant|spoil(?:ed|t)|irresponsible|not serious|no interest in anything|troublemaker|village (?:boys?|girls?|kids?)|"
    r"these (?:boys|girls|kids) from|always like this|never improves?)\b"
    r"|आळशी|निष्काळजी|बेजबाबदार|मठ्ठ|टवाळ|उनाड|कामचुकार|गावाकडच",
    re.IGNORECASE,
)


def check_tone(text: str, student_id: Optional[str] = None, series: Optional[dict] = None,
               quotable: Optional[list] = None) -> dict:
    text = (text or "").strip()
    if not text:
        return {"flagged": False, "issues": [], "rewrite": None}
    record = None
    if student_id and series:
        record = {d: {m: (int(v) if isinstance(v, float) and v.is_integer() else v)
                      for m, v in zip(MONTHS, vs) if v is not None}
                  for d, vs in series.items()}
    prompt = (f"Mentor's note:\n{text}\n\n"
              + (f"Student {student_id}'s record, by dimension and month (missing months left out):\n"
                 f"{json.dumps(record, ensure_ascii=False)}" if record else "No record provided: the rewrite has no numbers."))
    out = gemini.call(["tone", text, student_id, str(series), PROMPT_VERSION], prompt, schema=ToneCheck,
                      demo_key=["tone", text, student_id, PROMPT_VERSION],
                      system=SYSTEM, model=gemini.lite_model(), temperature=0)

    issues = list(out.get("issues", []))
    labels = sorted({m.group(0) for m in _LABELS.finditer(text)})
    for w in labels:
        if not any(w.lower() in i.lower() for i in issues):
            issues.append(f"'{w}' labels the student rather than describing what happened.")
    flagged = bool(out.get("flagged")) or bool(labels)

    rewrite = None
    if flagged and (out.get("suggested_rewrite_en") or "").strip():
        sentence = {"text_en": out["suggested_rewrite_en"], "text_mr": out.get("suggested_rewrite_mr", ""),
                    "claims": out.get("claims", [])}
        if record:
            checked = factcheck.check_sentence(sentence, student_id, series, quotable or [])
            rewrite = {"text_en": checked["text_en"], "text_mr": checked["text_mr"],
                       "verified": checked["status"] != "removed", "reasons": checked["reasons"],
                       "claims": checked["claims"]}
        else:
            nums = factcheck._numbers(sentence["text_en"]) + factcheck._numbers(sentence["text_mr"])
            rewrite = {"text_en": sentence["text_en"], "text_mr": sentence["text_mr"], "verified": not nums,
                       "reasons": ["numbers can't be checked without a student_id"] if nums else [], "claims": []}
    return {"flagged": flagged, "issues": issues, "rewrite": rewrite,
            "note": "Tone Guard reviews the wording of notes, not the student."}
