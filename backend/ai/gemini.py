"""Single Gemini entry point: hash cache, retry/backoff, backup key, DEMO_MODE. Owner: Om. See docs/PLAN.md Part G.1.

Every AI module calls `call(...)`. Never call the SDK directly, so that caching and demo mode always apply.
Pass `model=lite_model()` for Flash-Lite tasks (self-check tagging, tone guard); the default is `main_model()`.
"""
import hashlib
import json
import os
import time

CACHE = os.path.join(os.path.dirname(__file__), "..", "..", "data", "cache")
os.makedirs(CACHE, exist_ok=True)

_clients: dict = {}


def main_model() -> str:
    return os.getenv("GEMINI_MODEL") or "gemini-3.8-flash"


def lite_model() -> str:
    return os.getenv("GEMINI_LITE") or "gemini-3.5-flash-lite"


def _get_client(backup: bool = False):
    from google import genai
    key = (os.getenv("GEMINI_API_KEY_BACKUP") if backup else None) or os.getenv("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY missing; copy .env.example to .env")
    if key not in _clients:
        from google.genai import types
        # The SDK's own retries stack on top of ours (one call took 76 s); turn them off so call() can
        # move on to the fallback model quickly. The per-call timeout is set in call().
        _clients[key] = genai.Client(api_key=key, http_options=types.HttpOptions(
            retry_options=types.HttpRetryOptions(attempts=1)))
    return _clients[key]


def _retryable(e: Exception) -> bool:
    """429 and 5xx are worth retrying; 400/403/404 (bad model name, bad key) are not."""
    code = getattr(e, "code", None)
    if not isinstance(code, int):  # network errors etc.
        return True
    return code == 429 or code >= 500


def _to_json(r, schema):
    if not schema:
        return {"text": r.text}
    p = r.parsed
    if p is None:  # schema given but the SDK couldn't parse it
        return json.loads(r.text)
    return p.model_dump() if hasattr(p, "model_dump") else p


def cache_key(key_parts) -> str:
    return hashlib.sha256(json.dumps(key_parts, default=str, ensure_ascii=False).encode()).hexdigest()[:16]


def _save(path: str, out):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)


def call(key_parts, contents, schema=None, model=None, tools=None, system=None, temperature=0.2,
         timeout_s=15, postprocess=None, demo_key=None):
    """key_parts: a small JSON-able list identifying the request (e.g. ["lens", image_md5]).
    The same key_parts return the same cached answer, so include everything that changes the output.
    timeout_s: per attempt. Gemini normally answers in 1-5 s but sometimes hangs; a short timeout moves on sooner.
    postprocess(response) -> JSON-able: what to cache instead of the text/schema (e.g. tool-call history).
    demo_key: a stable key WITHOUT the data fingerprint (e.g. ["ask", question]). Every answer is also stored
    under it, and in DEMO_MODE only, an exact-key miss falls back to it. That way a demo action that changes
    the data (saving a voice note) can't cause a cache miss mid-demo. Callers re-check fallback answers
    against the live DB (factcheck / receipt verifier), so a stale number shows up as unverified."""
    from google.genai import types

    path = os.path.join(CACHE, f"{cache_key(key_parts)}.json")
    demo_path = os.path.join(CACHE, f"demo_{cache_key(demo_key)}.json") if demo_key else None
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            out = json.load(f)
        if demo_path and not os.path.exists(demo_path):
            _save(demo_path, out)
        return out
    if os.getenv("DEMO_MODE") == "1":
        if demo_path and os.path.exists(demo_path):
            with open(demo_path, encoding="utf-8") as f:
                return json.load(f)
        raise RuntimeError(f"DEMO_MODE: no cached response for {key_parts[:1]}")

    cfg = types.GenerateContentConfig(system_instruction=system, tools=tools, temperature=temperature,
                                      http_options=types.HttpOptions(timeout=int(timeout_s * 1000)))
    if schema:
        cfg.response_mime_type, cfg.response_schema = "application/json", schema

    # Gemini returns 503 "high demand" or hangs in bursts, often per model: two tries on the requested model,
    # then fall back to Flash-Lite (the 4th try uses GEMINI_API_KEY_BACKUP if set, else the same key).
    m = model or main_model()
    plan = [(m, False), (m, False), (lite_model(), False), (lite_model(), True)]
    for i, (use_model, backup) in enumerate(plan):
        try:
            r = _get_client(backup).models.generate_content(model=use_model, contents=contents, config=cfg)
            out = postprocess(r) if postprocess else _to_json(r, schema)
            _save(path, out)
            if demo_path:
                _save(demo_path, out)  # the latest live answer wins
            return out
        except Exception as e:
            if i == len(plan) - 1 or not _retryable(e):
                raise
            time.sleep(i + 1)  # 1s, 2s, 3s: the fallback model, not waiting, is what helps
