"""Single Gemini entry point: hash cache, retry/backoff, DEMO_MODE. Owner: Om. See docs/PLAN.md Part G.1.

Every AI module calls `call(...)`. Never call the SDK directly, so that caching and demo mode always apply.
"""
import hashlib
import json
import os
import time

CACHE = os.path.join(os.path.dirname(__file__), "..", "..", "data", "cache")
os.makedirs(CACHE, exist_ok=True)

_client = None


def _get_client(backup: bool = False):
    global _client
    from google import genai
    key = os.getenv("GEMINI_API_KEY_BACKUP" if backup else "GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY missing; copy .env.example to .env")
    if _client is None or backup:
        _client = genai.Client(api_key=key)
    return _client


def call(key_parts, contents, schema=None, model=None, tools=None, system=None, temperature=0.2):
    from google.genai import types

    h = hashlib.sha256(json.dumps(key_parts, default=str, ensure_ascii=False).encode()).hexdigest()[:16]
    path = os.path.join(CACHE, f"{h}.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    if os.getenv("DEMO_MODE") == "1":
        raise RuntimeError(f"DEMO_MODE: no cached response for {key_parts[:1]}")

    cfg = types.GenerateContentConfig(system_instruction=system, tools=tools, temperature=temperature)
    if schema:
        cfg.response_mime_type, cfg.response_schema = "application/json", schema

    last_err = None
    for attempt in range(4):
        try:
            client = _get_client(backup=attempt == 3)          # last try uses the backup key
            r = client.models.generate_content(
                model=model or os.getenv("GEMINI_MODEL"), contents=contents, config=cfg
            )
            out = r.parsed.model_dump() if schema else {"text": r.text}
            with open(path, "w", encoding="utf-8") as f:
                json.dump(out, f, ensure_ascii=False)
            return out
        except Exception as e:  # 429 / transient
            last_err = e
            time.sleep(2 ** attempt * 3)
    raise last_err
