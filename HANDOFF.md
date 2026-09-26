# HANDOFF

Update this at every phase gate: what's done, what's in progress, what's next, and how to run it.

## Status: P0 (repo setup)
### Done
- Repo scaffold: CLAUDE.md, docs/PLAN.md, the folder layout, `.gitignore`, `.env.example`
- `backend/main.py`: a hello-world FastAPI app with `GET /health`

### Next (P1 Foundation, see docs/PLAN.md Part C)
- **Aditya:** models, `seed.py` (60 current + 120 previous students, hero S012), `GET /students/{id}/journey`
- **Om:** create the Vite React TS app in `frontend/`, routing, and a mock journey JSON in `frontend/src/mocks/`
- **Ayush:** `backend/ai/gemini.py` (cache, retry, DEMO_MODE); verify the Gemini free-tier model names

### Blockers / notes
- Everyone: copy `.env.example` to `.env` and add your Gemini key (shared on WhatsApp, never committed).
