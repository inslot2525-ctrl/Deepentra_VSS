"""Fact-check (F): recompute each claim from the DB (+-0.5). Pass -> check mark; fail -> removed list; no claims -> 'opinion'.

Deterministic, no AI. A sentence is kept only if ALL of these hold:
  1. every claim matches the student's recorded value within +-0.5 (right student, dimension and month);
  2. every number written in the English and Marathi text is a claimed value, or the difference of two claimed values
     (so the model can't cite 4 and then write 2);
     and the Marathi text contains exactly the same numbers as the English (catches translation drift and
     numbers written as Marathi words, which can't be checked);
  3. every quoted phrase ("...") is the student's or mentor's own recorded words (no invented quotes);
  4. no guardrail words (score, risk, dropout, continuation, mental-health labels) outside quotes.
Status: "verified" (has claims, all pass), "quote" (no claims, quotes verified), "opinion" (no claims, no numbers).

Owner: Om. Spec: docs/PLAN.md.
"""
import re
from itertools import combinations

from models import DIMENSIONS, MONTHS

TOLERANCE = 0.5

_DEVANAGARI = str.maketrans("०१२३४५६७८९", "0123456789")
_STUDENT_ID = re.compile(r"\b[sSpP]\d{2,4}\b")  # S012 (current), P051 (previous cohort)
_QUOTE = re.compile(r"[\"“”](.+?)[\"“”]")
_NUMBER = re.compile(r"\d+(?:\.\d+)?")
# "one" and "six" are left out: "one intervention", "six-month review" read naturally and rarely carry data.
_NUMBER_WORDS = re.compile(
    r"\b(zero|two|three|four|five|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|"
    r"seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|fifties|"
    r"sixties|seventies|eighties|nineties)\b",
    re.IGNORECASE,
)
GUARDRAIL = re.compile(
    r"\b(score|scores|scored|risk|risky|at-risk|dropout|drop(?:s|ped|ping)? out|predict\w*|rating|continuation|expel\w*|"
    r"depress\w*|anxi\w*|mental|lazy|unmotivated|careless|attitude)\b",
    re.IGNORECASE,
)


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().strip(".!?।").lower())


def check_claim(claim: dict, student_id: str, series: dict) -> tuple[bool, str, float | None]:
    """Returns (ok, reason, recorded_value)."""
    if claim.get("student_id") != student_id:
        return False, f"claim is about {claim.get('student_id')}, not {student_id}", None
    dim, month = claim.get("dimension"), claim.get("month")
    if dim not in DIMENSIONS:
        return False, f"unknown dimension '{dim}'", None
    if month not in MONTHS:
        return False, f"unknown month '{month}'", None
    recorded = series[dim][MONTHS.index(month)]
    if recorded is None:
        return False, f"no record for {dim} in {month}", None
    if abs(recorded - claim.get("value", float("nan"))) > TOLERANCE:
        return False, f"{dim} in {month} is {recorded:g}, not {claim.get('value'):g}", recorded
    return True, "", recorded


def _numbers(text: str) -> list[float]:
    text = _STUDENT_ID.sub(" ", (text or "").translate(_DEVANAGARI))
    return [float(n) for n in _NUMBER.findall(text)]


def _allowed_numbers(claims: list[dict]) -> list[float]:
    vals = [c["value"] for c in claims if isinstance(c.get("value"), (int, float))]
    return vals + [abs(a - b) for a, b in combinations(vals, 2)]


def check_sentence(sentence: dict, student_id: str, series: dict, quotable: list[str]) -> dict:
    """Returns the sentence with `status` and per-claim results, or with `status='removed'` and `reasons`."""
    claims = sentence.get("claims") or []
    reasons, checked = [], []
    for c in claims:
        ok, reason, recorded = check_claim(c, student_id, series)
        checked.append({**c, "ok": ok, "recorded": recorded})
        if not ok:
            reasons.append(reason)

    allowed = _allowed_numbers(claims)
    for lang in ("text_en", "text_mr"):
        text = _QUOTE.sub(" ", sentence.get(lang, ""))  # numbers inside verified quotes are the student's own
        for n in _numbers(text):
            if not any(abs(n - a) <= TOLERANCE for a in allowed):
                reasons.append(f"number {n:g} in {lang} is not backed by a claim")

    words = _NUMBER_WORDS.findall(_QUOTE.sub(" ", sentence.get("text_en", "")))
    if words:
        reasons.append(f"number written as a word ('{words[0]}'), which can't be checked")

    # The Marathi must carry the same numbers as the English; numbers written as Marathi words can't be checked.
    nums_en = sorted(_numbers(_QUOTE.sub(" ", sentence.get("text_en", ""))))
    nums_mr = sorted(_numbers(_QUOTE.sub(" ", sentence.get("text_mr", ""))))
    if sentence.get("text_mr") and nums_en != nums_mr:
        reasons.append(f"Marathi numbers {[f'{n:g}' for n in nums_mr]} differ from English {[f'{n:g}' for n in nums_en]}")

    sources = [_norm(q) for q in quotable if q]
    quotes = _QUOTE.findall(sentence.get("text_en", "")) + _QUOTE.findall(sentence.get("text_mr", ""))
    for q in quotes:
        if not any(_norm(q) in s for s in sources):
            reasons.append(f"quote \"{q}\" is not in the student's or mentor's recorded words")

    bad = GUARDRAIL.findall(_QUOTE.sub(" ", sentence.get("text_en", "")))
    if bad:
        reasons.append(f"guardrail: uses '{bad[0]}'")

    if reasons:
        status = "removed"
    elif claims:
        status = "verified"
    elif quotes:
        status = "quote"
    else:
        status = "opinion"
    return {**sentence, "claims": checked, "status": status, "reasons": reasons}


def check_question(q: str) -> list[str]:
    """Questions for the mentor meeting carry no claims: they must not contain numbers or guardrail words."""
    reasons = []
    if _numbers(q):
        reasons.append("questions must not contain numbers")
    bad = GUARDRAIL.findall(q)
    if bad:
        reasons.append(f"guardrail: uses '{bad[0]}'")
    return reasons
