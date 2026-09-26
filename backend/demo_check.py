"""P6 gate: walk the hero demo story (docs/PLAN.md Part A, Stage 5) through the API and print pass/warn/fail.
Owner: Aditya. Read-only: it never writes to the database.

Run before every rehearsal:   python demo_check.py
With DEMO_MODE=1 in .env it also proves the AI steps work offline from the cache (the P6 gate).
Exit code 1 if any core (non-AI) step fails.
"""
import os
import sys

from fastapi.testclient import TestClient

import main

HERO = "S012"
results = []


def check(step, ok, detail="", ai=False):
    status = "PASS" if ok else ("WARN" if ai else "FAIL")
    results.append((status, step, detail, ai))


def ai_step(c, step, method, path, **kw):
    r = getattr(c, method)(path, **kw)
    if r.status_code == 200:
        check(step, True, "ok", ai=True)
        return r.json()
    reason = {501: "not built yet (TODO stub)", 503: "no API key / DEMO_MODE cache miss"}.get(r.status_code, r.text[:120])
    check(step, False, f"HTTP {r.status_code}: {reason}", ai=True)
    return None


def run():
    with TestClient(main.app) as c:
        check("API up", c.get("/health").status_code == 200)

        q = c.get("/flags").json()
        hero_q = [f for f in q if f["student"]["id"] == HERO]
        check("1. Rahul is in the flag queue", bool(hero_q), f"{len(hero_q)} open flags; queue has {len(q)}")

        j = c.get(f"/students/{HERO}/journey").json()
        types = sorted((f["type"], f["dimension"]) for f in j["flags"])
        want = sorted([("repeated_decline", "yoga_days"), ("sudden_change", "yoga_days"),
                       ("improved_after_intervention", "yoga_days")])
        check("2. Evidence flags: 3 yoga flags", types == want, "; ".join(f["rule"][:70] for f in j["flags"]))
        yoga, acad = j["series"]["yoga_days"], j["series"]["academics_pct"]
        check("2b. Story numbers: yoga 20→9→4, academics dip in Oct", yoga[1:4] == [20, 9, 4] and acad[3] < acad[2],
              f"yoga {yoga}, academics {acad}")

        g = c.get(f"/students/{HERO}/gap").json()
        starter = next((a["starter"] for sc in g["selfchecks"] for a in sc["areas"] if a["starter"]), None)
        words = g["selfchecks"][0]["student_words"]["mr"] if g["selfchecks"] else ""
        check("3. Perception gap + student's own words", bool(starter) and bool(words), f"{starter} | '{words}'")

        la = c.get(f"/students/{HERO}/lookalikes").json()
        check("4. Look-alike journeys", len(la["matches"]) == 5 and la["key_dimension"] == "yoga_days", la["summary"])

        ef = c.get("/insights/effects").json()
        check("4b. Effect ledger headline", bool(ef["headline"]), ef["headline"])

        t = c.get(f"/students/{HERO}/target").json()
        met = [x for x in t if x["status"] == "met"]
        check("5. Next-month target met", bool(met), met[0]["text"] + f" (actual {met[0]['actual']:g})" if met else str(t))

        cards = {m: c.get(f"/students/{HERO}/grade-card?month={m}").json() for m in ("Sep", "Nov")}
        check("6. Grade cards change month by month",
              len(cards["Sep"]["changes"]["new"]) >= 1 and len(cards["Nov"]["changes"]["resolved_this_month"]) >= 1,
              f"Sep: {cards['Sep']['summary']} | Nov: {cards['Nov']['summary']}")
        rv = c.get(f"/students/{HERO}/review").json()
        check("7. Six-month review suggestion (advisory)", rv["suggestion"] == "continue_with_support_plan",
              f"{rv['suggestion_label']}; criteria " + ", ".join(f"{x['criterion'].split(' (')[0]}={x['status']}" for x in rv["criteria"]))
        rq = c.get("/reviews").json()
        check("7b. Review queue", len(rq) == 60, f"{sum(x['suggestion'] == 'discuss_at_interview' for x in rq)} to discuss at interview")

        fa = c.get("/insights/fairness").json()
        check("5b. Fairness audit", "summary" in fa, fa["summary"])

        # ---- AI steps (Om) ----
        img = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "register_clean.jpg")
        if os.path.exists(img):
            with open(img, "rb") as f:
                ai_step(c, "A. Register Lens on register_clean.jpg", "post", "/capture/register",
                        files={"image": ("register_clean.jpg", f, "image/jpeg")})
        else:
            check("A. Register Lens", False, "data/register_clean.jpg missing: add the demo photo", ai=True)
        clip = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "voice_demo.mp3")
        if os.path.exists(clip):
            with open(clip, "rb") as f:   # save=false: the check stays read-only
                ai_step(c, "B. Voice note (data/voice_demo.mp3)", "post", f"/voice?student_id={HERO}&month=Oct&save=false",
                        files={"audio": ("voice_demo.mp3", f, "audio/mpeg")})
        else:
            check("B. Voice note", False, "data/voice_demo.mp3 missing", ai=True)
        ai_step(c, "E. Ask Avlokan (Marathi)", "post", "/ask",
                json={"question": "कोणत्या विद्यार्थ्यांचा योग सहभाग सलग दोन महिने कमी झाला?"})
        rp = ai_step(c, "F. Fact-checked Review Pack", "post", f"/review/{HERO}")
        if rp is not None:
            removed = rp.get("removed") or rp.get("removed_by_factcheck") or []
            check("F2. Review pack shows a removed sentence", bool(removed), f"{len(removed)} removed", ai=True)
        ai_step(c, "J. Meeting Card", "get", f"/students/{HERO}/meeting-card")

    width = max(len(r[1]) for r in results)
    for status, step, detail, _ in results:
        print(f"[{status}] {step:<{width}}  {detail}")
    core_fail = [r for r in results if r[0] == "FAIL"]
    ai_warn = [r for r in results if r[0] == "WARN"]
    print(f"\nCore: {'ALL PASS' if not core_fail else f'{len(core_fail)} FAIL'} | AI steps not ready: {len(ai_warn)}"
          f" | DEMO_MODE={os.getenv('DEMO_MODE', '0')}")
    return 1 if core_fail else 0


if __name__ == "__main__":
    sys.exit(run())
