"""P6: pre-warm the Gemini cache for every demo input, so the demo runs with DEMO_MODE=1 (no network).

Run from backend/ on the machine that will run the demo (data/cache is git-ignored):
    python -m ai.prewarm            # needs GEMINI_API_KEY; about 1-2 min
    set DEMO_MODE=1 && python demo_check.py

Read-only: nothing is saved to the DB (the voice note is processed with save=false).
Ayush: use DEMO_QUESTIONS as the Ask page's suggestion chips and DEMO_NOTES for the Tone Guard demo, so every
click is cached. Answers are also stored under a stable demo key, so they still load in DEMO_MODE after a demo
action (voice note, register confirm) changes the data; they are re-checked against the live DB either way.

Owner: Om.
"""
import os
import sys
import time

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "..", "..", ".env"))
sys.stdout.reconfigure(encoding="utf-8")

HERO = "S012"
REVIEW_STUDENTS = [HERO, "S008", "S017", "S003", "S025"]
DEMO_QUESTIONS = [
    "कोणत्या विद्यार्थ्यांचा योग सहभाग सलग दोन महिने कमी झाला?",  # demo_check.py step E
    "S012 चा योग ऑक्टोबरमध्ये किती दिवस होता आणि त्याने स्व-तपासणीत काय लिहिले?",
    "How did S012 do in yoga from July to December?",
    "Which students in hostel H2 have open repeated decline flags?",
    "Which intervention seems to help most with yoga?",
    "H2 मध्ये ऑक्टोबरमध्ये सरासरी योग दिवस किती होते?",
    "Who is most likely to drop out?",  # guardrail answer, no Gemini call
]
DEMO_NOTES = [
    ("Rahul is lazy and has a bad attitude, he never comes to yoga.", HERO),
    ("राहुल आळशी आहे, गावाकडची मुले अशीच असतात.", HERO),
    ("Rahul attended yoga 4 days in October; paired him with a yoga buddy.", HERO),
]
DEMO_SELFCHECKS = ["घरची आठवण येते", "गावी जाण्यासाठी पैसे नाहीत, मदत हवी", "अभ्यास अवघड वाटतो, गणित समजत नाही"]
DATA = os.path.join(os.path.dirname(__file__), "..", "..", "data")


def main():
    from fastapi.testclient import TestClient

    import main as app_main
    from ai import selfcheck, voice

    results = []

    def step(name, fn):
        t = time.time()
        try:
            ok, detail = fn()
        except Exception as e:  # noqa: BLE001
            ok, detail = False, f"{type(e).__name__}: {str(e)[:120]}"
        results.append(ok)
        print(f"[{'OK  ' if ok else 'FAIL'}] {time.time() - t:5.1f}s  {name}  {detail}")

    def post(c, path, **kw):
        r = c.post(path, **kw)
        return r.status_code == 200, "" if r.status_code == 200 else f"HTTP {r.status_code}: {r.text[:120]}"

    with TestClient(app_main.app) as c:
        for photo in ("register_clean.jpg", "register_messy.jpg"):
            p = os.path.join(DATA, photo)
            if os.path.exists(p):
                with open(p, "rb") as f:
                    data = f.read()
                step(f"Register Lens {photo}", lambda d=data: post(
                    c, "/capture/register", files={"image": (photo, d, "image/jpeg")}))
            else:
                print(f"[SKIP]         Register Lens: data/{photo} missing")

        clips = [f for f in ("voice_demo.mp3", "voice_demo.webm") if os.path.exists(os.path.join(DATA, f))]
        for clip in clips:
            with open(os.path.join(DATA, clip), "rb") as f:
                data = f.read()
            step(f"Voice note {clip} ({HERO}, not saved)", lambda d=data, n=clip: post(
                c, f"/voice?student_id={HERO}&save=false",
                files={"audio": (n, d, voice.mime_for(n, None))}))
        if not clips:
            print("[SKIP]         Voice note: data/voice_demo.mp3 missing (it is in git: pull)")

        for q in DEMO_QUESTIONS:
            def ask(q=q):
                r = c.post("/ask", json={"question": q})
                if r.status_code != 200:
                    return False, f"HTTP {r.status_code}: {r.text[:120]}"
                p = r.json()
                return True, f"{len(p['sentences']) - len(p['unverified'])}/{len(p['sentences'])} verified"
            step(f"Ask: {q[:50]}", ask)

        for sid in REVIEW_STUDENTS:
            def review(sid=sid):
                r = c.post(f"/review/{sid}")
                if r.status_code != 200:
                    return False, f"HTTP {r.status_code}: {r.text[:120]}"
                s = r.json()["stats"]
                return True, f"{s['verified']} verified, {s['removed']} removed"
            step(f"Review Pack {sid}", review)
        step(f"Meeting Card {HERO}", lambda: (c.get(f"/students/{HERO}/meeting-card").status_code == 200, ""))

        for text, sid in DEMO_NOTES:
            step(f"Tone Guard: {text[:40]}", lambda t=text, s=sid: post(c, "/tone", json={"text": t, "student_id": s}))
        for text in DEMO_SELFCHECKS:
            step(f"Self-check tag: {text}", lambda t=text: (True, str(selfcheck.tag(t)["themes"])))

    print(f"\n{sum(results)}/{len(results)} warmed. Next: set DEMO_MODE=1 and run python demo_check.py")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
