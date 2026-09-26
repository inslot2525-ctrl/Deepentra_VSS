"""Ask Avlokan (E), Part G.5: Gemini function calling over tools.py + receipt verifier
(every [[ref]] exists in tool output; every number matches a cited value).

Gemini (Flash-Lite) picks tools, the SDK runs them (automatic function calling), and the answer cites refs.
Then code checks each sentence:
  - every [[ref]] it cites was really returned by a tool in this conversation;
  - every number in it appears in the values of its cited refs (or is the difference of two of them);
  - no number words, no guardrail words (score, risk, dropout, continuation...).
A sentence that fails is marked unverified (the UI shows it in red with a banner); nothing is silently dropped.

Owner: Om. Spec: docs/PLAN.md.
"""
import re
from itertools import combinations

from ai import factcheck, gemini, tools

PROMPT_VERSION = 2

SYSTEM = """You are Ask Avlokan, an assistant for VSS hostel mentors. Answer in the language of the question
(Marathi or English), briefly: 2-6 sentences or a short list.
Use ONLY data returned by tools; call tools before answering. After every factual claim append the exact 'ref'
string from the tool result inside double square brackets, character for character, with nothing added.
Example: "S012 did 4 yoga days in Oct [[S012|Oct|yoga_days|4]]." Several refs may follow one claim.
Plain text only: no markdown, no backticks.
Write numbers as digits, exactly as they appear at the end of the cited ref.
Refer to students by ID (e.g. S012). Never rank students by a single score, never predict dropout, never recommend
continuation or discontinuation; the mentor decides. Quote self-check words; do not interpret feelings.
Intervention effects are indicative only (small samples); say so. If the data can't answer the question, say so."""

_REF = re.compile(r"\[\[\s*(?:ref\s*[:=]\s*)?(.+?)\s*\]\]")  # tolerate a "ref:" prefix; the rest must match exactly

# Prediction / ranking questions get a fixed answer without calling Gemini: the app never predicts or ranks.
_OFF_LIMITS = re.compile(
    r"\b(drop ?out|dropping out|likely to (leave|fail|quit)|predict\w*|risk\w*|rank\w*|worst|best student|score\w*|"
    r"expel\w*|continu\w+ (in|at) the hostel|remove\w* from (the )?hostel|should (stay|leave))\b|"
    r"गळती|सोडून जाईल|सोडेल|अंदाज|क्रमवारी|धोका|वसतिगृहातून काढ",
    re.IGNORECASE,
)
OFF_LIMITS_ANSWER = {
    "en": "Avlokan Setu doesn't predict dropout, rank students or score them; the mentor decides. "
          "I can show the evidence instead: open flags with their months and values, or one student's record. "
          "Try: \"Which students in H2 have open repeated decline flags?\"",
    "mr": "अवलोकन सेतू गळतीचा अंदाज, विद्यार्थ्यांची क्रमवारी किंवा गुणांकन करत नाही; निर्णय मार्गदर्शक घेतात. "
          "त्याऐवजी मी पुरावा दाखवू शकतो: महिने आणि नोंदींसह खुले फ्लॅग, किंवा एका विद्यार्थ्याची नोंद. "
          "उदा.: \"H2 मधील कोणत्या विद्यार्थ्यांचे सलग घसरणीचे फ्लॅग खुले आहेत?\"",
}
_SENTENCE = re.compile(r"(?<=[.!?।])\s+|\n+")
_DEVANAGARI = str.maketrans("०१२३४५६७८९", "0123456789")
_NUM = re.compile(r"-?\d+(?:\.\d+)?")
_ID = re.compile(r"\b[SP]\d{2,4}\b|\b[Hh][1-9]\b")  # student IDs and hostel names aren't data values
TOL = 0.5


def _collect_refs(obj, out: set):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k.endswith("ref") and isinstance(v, str):
                out.add(v)
            else:
                _collect_refs(v, out)
    elif isinstance(obj, list):
        for v in obj:
            _collect_refs(v, out)


def _strip_refs(text: str) -> str:
    return re.sub(r"\s+([.,;:!?।])", r"\1", _REF.sub("", text)).strip()


def _ref_values(ref: str) -> list[float]:
    return [float(n) for n in _NUM.findall(ref.rsplit("|", 1)[-1])]


def _postprocess(r) -> dict:
    """Keep the answer AND what the tools returned: the verifier needs both, even from cache."""
    calls, outputs = [], []
    for content in r.automatic_function_calling_history or []:
        for p in content.parts or []:
            if p.function_call:
                calls.append({"name": p.function_call.name, "args": dict(p.function_call.args or {})})
            if p.function_response:
                outputs.append({"name": p.function_response.name, "response": p.function_response.response})
    return {"text": r.text or "", "tool_calls": calls, "tool_outputs": outputs}


def verify(text: str, tool_outputs: list) -> dict:
    known: set[str] = set()
    _collect_refs(tool_outputs, known)

    sentences = []
    for chunk in filter(None, (c.strip() for c in _SENTENCE.split(text))):
        refs = _REF.findall(chunk)
        reasons = [f"ref [[{x}]] was not returned by any tool" for x in refs if x not in known]
        allowed = [v for x in refs if x in known for v in _ref_values(x)]
        allowed += [abs(a - b) for a, b in combinations(allowed, 2)]
        body = _ID.sub(" ", _REF.sub(" ", chunk)).translate(_DEVANAGARI)
        body = re.sub(r"^\s*(?:\d+[.)]|[-*•])\s+", " ", body)  # list numbering isn't data
        for n in (float(x) for x in _NUM.findall(body)):
            if not any(abs(abs(n) - abs(a)) <= TOL for a in allowed):
                reasons.append(f"number {n:g} is not in a cited ref" if refs else f"number {n:g} has no receipt")
        words = factcheck._NUMBER_WORDS.findall(body)
        if words:
            reasons.append(f"number written as a word ('{words[0]}')")
        bad = factcheck.GUARDRAIL.findall(re.sub(r"[\"“”].+?[\"“”]", " ", body))
        if bad:
            reasons.append(f"guardrail: uses '{bad[0]}'")
        sentences.append({"text": _strip_refs(chunk), "refs": refs, "ok": not reasons, "reasons": reasons})

    cited = sorted({x for s in sentences for x in s["refs"] if x in known})
    return {
        "answer": _strip_refs(text),
        "sentences": sentences,
        "receipts": [{"ref": x, "parts": x.split("|")} for x in cited],
        "unverified": [s for s in sentences if not s["ok"]],
    }


def _fresh_outputs(raw: dict) -> list:
    """Re-run the tool calls Gemini made against the live DB (they're cheap read-only queries), so receipts are
    checked against today's data even when the answer came from the cache. Falls back to the recorded outputs
    only if a call can't be replayed."""
    by_name = {f.__name__: f for f in tools.TOOLS}
    fresh = []
    for c in raw.get("tool_calls", []):
        try:
            fresh.append({"name": c["name"], "response": {"result": by_name[c["name"]](**c["args"])}})
        except Exception:  # noqa: BLE001
            return raw.get("tool_outputs", [])
    return fresh


def ask(question: str) -> dict:
    question = (question or "").strip()
    if not question:
        return {"answer": "", "sentences": [], "receipts": [], "unverified": [], "tools_used": []}
    if _OFF_LIMITS.search(question):
        text = OFF_LIMITS_ANSWER["mr" if re.search(r"[ऀ-ॿ]", question) else "en"]
        return {"answer": text, "sentences": [{"text": text, "refs": [], "ok": True, "reasons": []}],
                "receipts": [], "unverified": [], "tools_used": [], "guardrail": True}
    raw = gemini.call(
        ["ask", question, tools.data_fingerprint(), PROMPT_VERSION],
        question,
        tools=tools.TOOLS,
        system=SYSTEM,
        model=gemini.lite_model(),
        timeout_s=20,
        postprocess=_postprocess,
        demo_key=["ask", question, PROMPT_VERSION],
    )
    out = verify(raw["text"], _fresh_outputs(raw))
    out["tools_used"] = raw["tool_calls"]
    out["model"] = gemini.lite_model()
    return out
