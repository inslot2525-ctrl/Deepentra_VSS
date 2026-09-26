# HANDOFF

Update this at every phase gate: what's done, what's in progress, what's next, and how to run it.

## Status: P1 backend (Aditya) done

### Aditya P1 (done)
- `seed.py`: 60 current + 120 previous students, 1,319 rows. Hero S012 matches `frontend/src/mocks/journey_S012.json` exactly (verified). 21 Oct self-checks (6 seeded gaps). S015 and S024 have a missing Nov record. The API auto-seeds when the DB is empty; `python seed.py` recreates it.
- `GET /students` (`?hostel=&year=&cohort=current|previous`) returns id, alias, hostel, gender, year, course, open_flags.
- `GET /students/{id}/journey` returns the Journey contract plus `missing_months`; series values are `null` where a record is missing. flags and targets are empty until P2/P4.
- `db.py` now uses an absolute DB path.
- **Real-data anchoring:** baselines (academics %, attendance %, gender) come from 187 real rural students in the UCI Student Performance dataset (`data/external/`); see its README. New field `Student.source_ref` (not exposed by the API). **After pulling, run `python seed.py` once**, because the schema changed.

### Om P1 (code done; live Gemini check pending the API key)
- `ai/gemini.py` hardened:
  - only 429/5xx errors are retried (a bad model name fails fast)
  - no wasted sleep after the last attempt
  - falls back to the primary key when `GEMINI_API_KEY_BACKUP` is empty
  - handles dict/None `parsed`
  - use `main_model()` / `lite_model()`
- `ai/check_gemini.py`: `cd backend && python -m ai.check_gemini` lists the Flash models the key can use and makes one live call to each of `GEMINI_MODEL` and `GEMINI_LITE`. **Run this at 9:30.** Note: `gemini-2.5-flash-lite` is announced to retire on 2026-10-20.
- Register Lens (P2 item, started early) works end-to-end, with Gemini stubbed in tests:
  - `POST /capture/register` (multipart `image`; JPEG/PNG/WEBP/HEIC) returns a preview; nothing is saved at this step
  - `POST /capture/confirm` upserts rows into `Avlokan` with `source='register_lens'`
  - A cell is **amber** when:
    - confidence < 0.7
    - the value is out of range (from config.yaml)
    - the student ID or month is unknown
    - `value` ≠ the digits in `raw_text` (Devanagari digits handled)
    - it is unreadable or missing
  - IDs like `s-12` / `स१२` are normalised to `S012`; Marathi month names are mapped.
  - Still to do: test on real photos (`data/register_clean.jpg`, `register_messy.jpg`) once the key is in.

**For Ayush (Capture page contract):**
```json
POST /capture/register -> {
  "rows": [{"student_id":"S012","month":"Oct",
            "cells":{"yoga_days":{"value":4,"raw_text":"४","confidence":0.95,"amber":false,"reasons":[]}, "...": {}}}],
  "unreadable_notes": ["..."], "stats": {"rows":1,"cells":6,"amber":0} }
POST /capture/confirm  {"rows":[{"student_id":"S012","month":"Oct","yoga_days":4,"academics_pct":58}]}
  -> {"saved":1,"created":0,"updated":1}     (422 {"detail":{"errors":[...]}} on unknown ID/month)
```
Every row has all 6 dimensions in `cells`. Show `reasons` on hover. A null value in confirm leaves the existing value unchanged.

## Earlier: P0 (architecture scaffolded)
### Done
- CLAUDE.md, docs/PLAN.md, docs/ROADMAP.md, `.gitignore`, `.env.example`
- The backend architecture is scaffolded and runs:
  - `main.py` with both routers already wired
  - `db.py` and `models.py` (all 6 tables)
  - `config.yaml` (thresholds)
  - all 20 endpoints exist as 501 stubs, split between `routes_core.py` (Aditya) and `ai/routes_ai.py` (Om)
  - `ai/gemini.py` fully written (cache, retry, backup key, DEMO_MODE)
  - stub modules, each with its spec in the docstring
- `frontend/src/mocks/journey_S012.json`: hero student mock matching the Journey contract

### Next (P1 Foundation, 10:00–11:00)
- **Aditya:** ✅ done. Next is P2: `flags.py` + `/flags` + dismiss, with flags included in `/journey`.
- **Om:** code done (see above). Remaining: add the key to `.env`, then run `python -m ai.check_gemini` and a real photo through `/capture/register`. Next is P3: Review Pack + `factcheck.py`.
- **Ayush:** create the Vite React TS app in `frontend/` (see frontend/README.md), routing, and render the Student Journey from the mock

### Gate for P1
`GET /students/S012/journey` returns seeded data, and the UI renders the mock.

### How to run
```bash
cd backend && pip install -r requirements.txt && uvicorn main:app --reload --port 8000   # docs at http://localhost:8000/docs
cd frontend && npm install && npm run dev
```

### Notes
- Everyone: copy `.env.example` to `.env` and add your Gemini key (shared on WhatsApp, never committed).
