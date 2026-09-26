# Frontend: Avlokan Setu (Vite + React + TS + Tailwind v4 + Recharts)

Styled after the Pulse AI dashboard look (our own implementation, not the paid template): royal-blue accents, white rounded cards, a left sidebar and a search top bar.

## Run
```bash
# terminal 1: backend
cd backend && uvicorn main:app --reload --port 8000
# terminal 2: frontend
cd frontend && npm install && npm run dev      # http://localhost:5173
```
Every call goes to `/api/...`, which Vite proxies to `http://127.0.0.1:8000` (see `vite.config.ts`).

## Pages
| Route | What |
|---|---|
| `/` | Landing: blue hero, problems, how it works, guardrails |
| `/app` | Dashboard: KPI cards, cohort trend, new concerns by month, students needing attention, Ask Avlokan |
| `/app/students` | Student list with search and filters |
| `/app/students/:id` | Tabs: **Journey** (6 charts, evidence flags, own view / perception gap, targets, look-alikes, log intervention + Marathi voice note), **Monthly grade cards** (month picker; flags active/resolved as of each month), **Six-month review** (VSS criteria, advisory suggestion, fact-checked AI review pack, meeting card, mentor decision + required report) |
| `/app/reviews` | Six-month review queue |
| `/app/capture` | Register Lens: photo → rows → confirm amber cells → save |
| `/app/self-check` | Student self-check (Marathi, tablet-style) |
| `/app/ask` | Ask Avlokan with receipts |
| `/app/insights` | Effect ledger, flag accuracy (proof), fairness audit |

## Code map
- `src/lib/api.ts`: types for every endpoint, `api.get/post/upload`, and the `useApi(path)` hook
- `src/lib/ui.ts`: labels and colours (flags, suggestions, statuses)
- `src/components/`: `AppShell` (sidebar + top bar), `ui.tsx` (Card, pills, Sparkline…), `AskAvlokan`
- `src/pages/`: one file per route; `pages/student/` holds the three student tabs
- `src/mocks/`: real API snapshots (`cd backend && python make_mocks.py`), useful for offline UI work
