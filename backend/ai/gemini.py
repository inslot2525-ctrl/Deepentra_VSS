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
        _clients[key] = genai.Client(api_key=key)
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


def call(key_parts, contents, schema=None, model=None, tools=None, system=None, temperature=0.2):
    """key_parts: a small JSON-able list identifying the request (e.g. ["lens", image_md5]).
    The same key_parts return the same cached answer, so include everything that changes the output."""
    from google.genai import types

    path = os.path.join(CACHE, f"{cache_key(key_parts)}.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    if os.getenv("DEMO_MODE") == "1":
        raise RuntimeError(f"DEMO_MODE: no cached response for {key_parts[:1]}")

    cfg = types.GenerateContentConfig(system_instruction=system, tools=tools, temperature=temperature)
    if schema:
        cfg.response_mime_type, cfg.response_schema = "application/json", schema

    # Gemini returns 503 "high demand" in bursts, often per model: two tries on the requested model,
    # then fall back to Flash-Lite, and use the backup key on the last try.
    m = model or main_model()
    plan = [(m, False), (m, False), (lite_model(), False), (lite_model(), True)]
    for i, (use_model, backup) in enumerate(plan):
        try:
            r = _get_client(backup).models.generate_content(model=use_model, contents=contents, config=cfg)
            out = _to_json(r, schema)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(out, f, ensure_ascii=False)
            return out
        except Exception as e:
            if i == len(plan) - 1 or not _retryable(e):
                raise
            time.sleep(2 ** i * 2)  # 2s, 4s, 8s
