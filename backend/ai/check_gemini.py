"""P1 check: lists the Flash models this key can use and makes one real call per configured model.

Run from backend/:  python -m ai.check_gemini
Owner: Om.
"""
import os
import sys

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "..", "..", ".env"))
sys.stdout.reconfigure(encoding="utf-8")

from ai import gemini  # noqa: E402


def main():
    client = gemini._get_client()
    names = sorted(
        m.name.removeprefix("models/")
        for m in client.models.list()
        if "flash" in m.name and "generateContent" in (m.supported_actions or [])
    )
    print("Flash models available to this key:")
    for n in names:
        print("  ", n)

    ok = True
    for label, name in [("GEMINI_MODEL", gemini.main_model()), ("GEMINI_LITE", gemini.lite_model())]:
        status = "listed" if name in names else "NOT LISTED"
        try:
            # Not cached: this checks the key, not the cache.
            r = client.models.generate_content(model=name, contents="नमस्कार. Reply with one word: OK")
            print(f"{label}={name} [{status}] -> call OK: {r.text.strip()!r}")
        except Exception as e:
            ok = False
            print(f"{label}={name} [{status}] -> call FAILED: {e}")

    if os.getenv("GEMINI_API_KEY_BACKUP"):
        try:
            gemini._get_client(backup=True).models.generate_content(model=gemini.lite_model(), contents="OK")
            print("Backup key -> call OK")
        except Exception as e:
            ok = False
            print(f"Backup key -> call FAILED: {e}")
    else:
        print("Backup key not set (optional; the primary key is reused on the last retry)")

    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
