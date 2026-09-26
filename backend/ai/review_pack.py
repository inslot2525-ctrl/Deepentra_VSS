"""Review Pack (F) + Meeting Card (J), Part G.6: ReviewPack schema; claims per sentence.

Gemini (Flash-Lite, for speed) writes the bilingual review and lists the claims behind each sentence.
factcheck.py then checks every sentence against the DB on every request (even when the Gemini answer is cached),
so an edited record can never leave a stale "verified" sentence. Only the student ID, never the name, reaches Gemini.

Owner: Om. Spec: docs/PLAN.md.
"""
import hashlib
import json

from pydantic import BaseModel
from sqlmodel import Session

import routes_core
import similarity
from ai import factcheck, gemini

PROMPT_VERSION = 7  # bump when SYSTEM or the input shape changes, so cached reviews are regenerated

SECTIONS = ["strengths", "concerns", "interventions_and_effect", "student_voice"]


class Claim(BaseModel):
    student_id: str
    dimension: str
    month: str
    value: float


class Sentence(BaseModel):
    text_en: str
    text_mr: str
    claims: list[Claim]


class ReviewPack(BaseModel):
    strengths: list[Sentence]
    concerns: list[Sentence]
    interventions_and_effect: list[Sentence]
    student_voice: list[Sentence]  # from self-checks, quoted, not interpreted
    questions_for_mentor_meeting: list[str]


MR_GLOSSARY = """Use VSS terms in Marathi:
academics = गुण, class attendance = वर्ग उपस्थिती, yoga = योग, Earn & Learn = कमवा व शिका,
volunteering = सेवा, hostel duty = वसतिगृह काम, mentor = मार्गदर्शक."""

SYSTEM = """Write a six-month development review for ONE student from the JSON provided. Strengths first.
Every factual sentence must list the exact claims it relies on: one claim per number you mention, with the
student_id, the dimension key (e.g. yoga_days), the 3-letter month and the value exactly as in `series`.
Write every number as digits (22, not twenty-two), in both languages. Only write numbers that appear in your claims
(or the difference between two of them): no ranges or thresholds like "above 90" or "in the fifties".
No rating, no score, no risk, no prediction, no recommendation on hostel continuation: the mentor decides.
Claims only use the six `series` dimensions. In student_voice, quote the student's own self-check words
(hard_thing_en) in double quotes, exactly as recorded, with no claims; do not interpret their feelings. Never guess at emotions, personality or mental health. Neutral, respectful, specific.
text_mr is a faithful Marathi translation of text_en with the SAME numbers written as digits (never as words);
use full Marathi month names (जुलै, ऑगस्ट, सप्टेंबर, ऑक्टोबर, नोव्हेंबर, डिसेंबर).
Refer to the student as "the student" / "विद्यार्थी", not by ID. """ + MR_GLOSSARY + """
Keep one idea per sentence; say the unit ("92% class attendance", "4 yoga days").
Write 2-4 sentences per section and 2-3 open questions the mentor could ask the student. Questions contain no numbers
and are asked to the student ("you"), e.g. "What helped you get back to morning yoga?"."""


def _clean(v):
    """22.0 -> 22, so the review says '22 days', not '22.0 days'."""
    return int(v) if isinstance(v, float) and v.is_integer() else v


def _llm_input(j: dict) -> dict:
    """What Gemini sees: the record without the student's name."""
    st = j["student"]
    return {
        "student": {"id": st["id"], "hostel": st["hostel"], "year": st["year"], "course": st["course"]},
        "months": j["months"],
        "series": {d: [_clean(v) for v in vs] for d, vs in j["series"].items()},
        "missing_months": j.get("missing_months", []),
        "flags": [{k: f[k] for k in ("type", "dimension", "months", "values", "rule", "status")} for f in j["flags"]],
        "interventions": j["interventions"],
        "mentor_notes": [{"month": n["month"], "text_en": n["text_en"]} for n in j["notes"]],
        "self_checks": [{"month": c["month"], "yoga_self_1to3": c["yoga_self"], "studies_self_1to3": c["studies_self"],
                         "hard_thing_en": c["hard_thing_en"]} for c in j["selfchecks"]],
    }


def _quotable(j: dict) -> list[str]:
    words = []
    for c in j["selfchecks"]:
        words += [c.get("hard_thing_en", ""), c.get("hard_thing_mr", "")]
    for n in j["notes"]:
        words += [n.get("text_en", ""), n.get("text_mr", "")]
    return words


def generate(j: dict) -> dict:
    data = _llm_input(j)
    digest = hashlib.sha256(json.dumps(data, sort_keys=True, default=str).encode()).hexdigest()[:12]
    return gemini.call(
        ["review", data["student"]["id"], digest, PROMPT_VERSION],
        json.dumps(data, ensure_ascii=False, default=str),
        schema=ReviewPack,
        system=SYSTEM,
        model=gemini.lite_model(),
        demo_key=["review", data["student"]["id"], PROMPT_VERSION],
    )


def build_review(session: Session, student_id: str) -> dict:
    return _review(routes_core.journey(student_id, session))  # journey() raises 404 for an unknown student


def _review(j: dict) -> dict:
    student_id = j["student"]["id"]
    raw = generate(j)
    quotable = _quotable(j)

    sections, removed = {}, []
    for sec in SECTIONS:
        sections[sec] = []
        for s in raw.get(sec, []):
            checked = factcheck.check_sentence(s, student_id, j["series"], quotable)
            if checked["status"] == "removed":
                removed.append({"section": sec, **checked})
            else:
                sections[sec].append(checked)

    questions = []
    for q in raw.get("questions_for_mentor_meeting", []):
        reasons = factcheck.check_question(q)
        if reasons:
            removed.append({"section": "questions", "text_en": q, "text_mr": "", "claims": [],
                            "status": "removed", "reasons": reasons})
        else:
            questions.append(q)

    kept = [s for sec in SECTIONS for s in sections[sec]]
    return {
        "student": j["student"],
        "sections": sections,
        "questions_for_mentor_meeting": questions,
        "removed": removed,
        "stats": {
            "sentences": len(kept) + sum(r["section"] != "questions" for r in removed),
            "verified": sum(s["status"] == "verified" for s in kept),
            "quote": sum(s["status"] == "quote" for s in kept),
            "opinion": sum(s["status"] == "opinion" for s in kept),
            "removed": len(removed),
            "claims_checked": sum(len(s["claims"]) for s in kept) + sum(len(r["claims"]) for r in removed),
        },
        "model": gemini.lite_model(),
        "note": "Every number was checked against the record. This review supports the mentor; the mentor decides.",
    }


def meeting_card(session: Session, student_id: str) -> dict:
    """One A4 page: 2 strengths, 2 evidence points, 2 questions (all from the fact-checked review),
    the top look-alike suggestion and the next-month targets."""
    j = routes_core.journey(student_id, session)
    review = _review(j)
    secs = review["sections"]
    verified = lambda xs: [s for s in xs if s["status"] == "verified"]  # noqa: E731

    la = similarity.lookalikes(session, student_id)
    recovered = [m for m in la["matches"] if m["outcome"] == "recovered"]
    top = recovered[0] if recovered else (la["matches"][0] if la["matches"] else None)
    lookalike = None
    if top:
        lookalike = {
            "summary": la["summary"],
            "example": {"student": top["student"], "outcome": top["outcome"], "interventions": top["interventions"]},
            "what_helped": la["what_helped"],
            "note": la["note"],
        }

    return {
        "student": review["student"],
        "strengths": verified(secs["strengths"])[:2],
        "evidence": verified(secs["concerns"])[:2],
        "student_voice": secs["student_voice"][:1],
        "questions": review["questions_for_mentor_meeting"][:2],
        "lookalike": lookalike,
        "targets": j["targets"],  # filled by targets.py (Aditya, P4)
        "removed_count": review["stats"]["removed"],
        "note": review["note"],
    }
