# Avlokan Setu: deepEntra BuildFest 2026 (Team FORT)

Read this first. The full plan is in `docs/PLAN.md`; the current status is in `HANDOFF.md`.

## What we are building
**Problem HES-01:** a VSS Avlokan Student Development Early-Warning System. VSS (Vidyarthi Sahayyak Samiti, Pune) houses about 1,377 rural students. Mentors record monthly "Avlokan" data (academics, attendance, yoga, Earn & Learn, volunteering, hostel duty), and a six-month review decides hostel continuation.

**Avlokan Setu** turns paper registers and Marathi voice into evidence-backed support conversations for mentors.

## Guardrails (never break these)
- **No single score** for a student: no risk score and no dropout prediction.
- **The app never decides hostel continuation.** The mentor decides.
- **Dummy data only.** Every student alias ends with "(DUMMY)".
- **No emotion, voice-tone, personality or mental-health inference.** Analyse only what someone explicitly wrote or said.
- **Every AI claim must be verifiable.** Receipts link to data refs, and code checks every number.

## Features (priority order; see docs/PLAN.md Part A)
- **MUST:** evidence flags (4 rules) · Register Lens (photo → rows) · Look-alike Journeys · Ask Avlokan with receipts · fact-checked Review Pack
- **SHOULD:** Student Self-Check + Perception Gap · Next-Month Target · Mentor Meeting Card · Bol voice notes · Effect Ledger
- **STRETCH:** Fairness & Tone Guard

## Stack
- **Backend:** Python 3.11+, FastAPI, SQLModel/SQLite, pandas
- **AI:** Gemini via `google-genai`. Model names come from `.env`, and every call goes through `backend/ai/gemini.py`, which handles the cache, retry and DEMO_MODE.
- **Frontend:** Vite + React + TypeScript + Tailwind + Recharts. Palette: navy `#01368F`; flag colours: decline `#C63B3B`, sudden `#E07A10`, missing `#6B4BC8`, improved `#1E8E4E`.

## Folder ownership (edit only your own area unless you've agreed otherwise)
| Folder | Owner | Contents |
|---|---|---|
| `backend/` (except `ai/`) | Aditya | models, seed, flags, similarity, effects, targets, eval, routes |
| `backend/ai/` | Om | gemini client, register lens, voice, copilot, review pack, factcheck, selfcheck, tone |
| `frontend/` | Ayush | all pages |
| `docs/`, `CLAUDE.md` | anyone, but say so in the team chat | |

`backend/main.py` is shared. Add routes via `APIRouter` in your own module and include them in `main.py` with a one-line change, so you don't collide with a teammate.

## The API contract is fixed. Change it only by agreement.
The journey JSON is in `docs/PLAN.md` Part D. The frontend builds against mocks in `frontend/src/mocks/` until the backend is ready.

## How we collaborate (two people with Claude Code)
- Before starting any task: `git pull --rebase`.
- After each working piece: commit with a clear message and push. Keep commits small.
- At every phase gate (see the roadmap in docs/PLAN.md Part C): update `HANDOFF.md` (done / in progress / next / how to run), then commit and push.
- When you pick up work, read `HANDOFF.md`, then continue.
- Never commit `.env`, API keys or real student data.
- If a push is rejected: `git pull --rebase`, resolve any conflict, then push. Never force-push to `main`.

## Run
```bash
# backend
cd backend && pip install -r requirements.txt && uvicorn main:app --reload --port 8000
# frontend
cd frontend && npm install && npm run dev
```
