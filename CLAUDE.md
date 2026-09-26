# Avlokan Setu: deepEntra BuildFest 2026 (Team FORT)

Read this first. The full plan is in `docs/PLAN.md`; the current status is in `HANDOFF.md`.

## What we are building
**Problem HES-01:** a VSS Avlokan Student Development Early-Warning System. VSS (Vidyarthi Sahayyak Samiti, Pune) houses about 1,300 rural students across 9 hostels. Mentors record monthly "Avlokan" data (academics, attendance, yoga, Earn & Learn, volunteering, hostel duty), and a six-month review decides hostel continuation.

**Avlokan Setu** turns paper registers and Marathi voice into evidence-backed support conversations for mentors.

## Guardrails (never break these)
- **No single score** for a student: no risk score and no dropout prediction.
- **The app never decides hostel continuation.** The mentor decides after the six-month interview and writes the report.
  The app only gives an ADVISORY review suggestion: Continue / Continue with support plan / Discuss at interview.
  It never suggests discontinuation or expulsion; "Discuss at interview" is its strongest output. (Agreed with the team after VSS feedback.)
- **Dummy data only.** Every student alias ends with "(DUMMY)".
- **No emotion, voice-tone, personality or mental-health inference.** Analyse only what someone explicitly wrote or said.
- **Every AI claim must be verifiable.** Receipts link to data refs, and code checks every number.

## The VSS review cycle (from a VSS member, 26 Sep)
Monthly grade card → cards accumulate over 6 months → re-interview → the mentor decides stay / not stay and writes a report.
Misbehaviour and poor attendance are the main reasons students are asked to leave. In the app:
- `GET /students/{id}/grade-card?month=` shows the cumulative card as of that month. Flags are computed on data up to that month, each `active` / `resolved` / `positive`, with what's new or resolved this month.
- `GET /students/{id}/review` shows VSS criteria (Attendance, Conduct, Academics, Participation, Records), each OK / Watch / Concern with evidence, plus the advisory suggestion and the rule behind it.
- `POST /students/{id}/decision` records the mentor's decision (continue / continue_with_conditions / not_continue), a required report, and the suggestion shown (audit trail). `GET /reviews` is the review queue.
- `Avlokan.conduct_incidents` + `conduct_note` hold monthly conduct records. The `conduct_concern` flag fires on repeated or serious incidents only; a one-off never flags.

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

`backend/main.py` is already wired. Aditya's endpoints go in `backend/routes_core.py` and Om's in `backend/ai/routes_ai.py`; both routers are already included, so **no one needs to edit `main.py`**. Every endpoint exists as a stub that returns 501 "TODO". Replace the stub body; don't rename paths.

## Architecture (docs/PLAN.md Part D)
```
backend/
  main.py            wired app (don't edit)        db.py        SQLite engine + session
  models.py          tables: Student, Avlokan, Intervention, Note, SelfCheck, Flag (the contract)
  config.yaml        flag thresholds, normalisation, target goal, top_k
  routes_core.py     Aditya: /students, /journey, /flags, /interventions, /lookalikes, /target, /gap, /selfcheck, /insights/*
  seed.py flags.py similarity.py effects.py targets.py fairness.py eval.py     Aditya
  ai/routes_ai.py    Om: /capture/register, /capture/confirm, /voice, /ask, /review/{id}, /students/{id}/meeting-card, /tone
  ai/gemini.py       Om: the ONLY Gemini entry point (cache, retry, backup key, DEMO_MODE)
  ai/register_lens.py voice.py tools.py copilot.py review_pack.py factcheck.py selfcheck.py tone.py    Om
frontend/            Ayush: Vite React TS app; mock data in src/mocks/journey_S012.json (matches the Journey contract)
data/                register photos, voice clip, cache/ (git-ignored), eval_report.json
```
Each stub file's docstring states its spec and points to the relevant part of docs/PLAN.md.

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
