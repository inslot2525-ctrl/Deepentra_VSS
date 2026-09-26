# HANDOFF

Update this at every phase gate: what's done, what's in progress, what's next, and how to run it.

## Status: P1 backend (Aditya) done

### Aditya P1 (done)
- `seed.py`: 60 current + 120 previous students, 1,319 rows. Hero S012 matches `frontend/src/mocks/journey_S012.json` exactly (verified). 21 Oct self-checks (6 seeded gaps). S015 and S024 have a missing Nov record. The API auto-seeds when the DB is empty; `python seed.py` recreates it.
- `GET /students` (`?hostel=&year=&cohort=current|previous`) returns id, alias, hostel, gender, year, course, open_flags.
- `GET /students/{id}/journey` returns the Journey contract plus `missing_months`; series values are `null` where a record is missing. flags and targets are empty until P2/P4.
- `db.py` now uses an absolute DB path.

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
- **Om:** fill in `.env`; test `ai/gemini.py` with one call; verify the free-tier model names; start `register_lens.py`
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
