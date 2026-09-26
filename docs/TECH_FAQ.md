# Technical FAQ: architecture, AI and reliability

Likely technical questions for **Avlokan Setu**, with answers grounded in the code. Product, ethics and impact questions
are in [JUDGE_FAQ.md](JUDGE_FAQ.md). File paths are relative to the repo root.

---

## 1. Architecture

**Q: What's the stack?**

| Layer | Tech |
|---|---|
| Backend | Python 3.11+, FastAPI, SQLModel on SQLite; data processing uses only the Python standard library (`csv`, `re`, `statistics`); no pandas |
| AI | Google Gemini via `google-genai`: `gemini-3.5-flash-lite` for most calls, `gemini-3.8-flash` for voice and register photos |
| Frontend | Vite, React 19, TypeScript, Tailwind v4, Recharts, react-router |

Model names live in `.env`, not in the code.

**Q: How is the code organised?**
- `backend/main.py` wires two routers, so two people never edit the same file:
  - `routes_core.py` (deterministic core);
  - `ai/routes_ai.py` (AI features).
- Core logic: `flags.py`, `similarity.py`, `effects.py`, `targets.py`, `perception.py`, `review.py`, `fairness.py`, `eval.py`.
- AI logic: `backend/ai/`.
- The frontend calls `/api/*`, which Vite proxies to the backend on port 8000.

**Q: What's the data model?**
- `Student`: id, alias ending "(DUMMY)", hostel, gender, year, course, cohort.
- `Avlokan`: one row per student per month: 6 dimensions + conduct incidents/note + source.
- `Intervention`, `Note`, `SelfCheck`, `Flag`, and the mentor's review decisions.

The six dimensions are `academics_pct`, `class_attendance_pct`, `yoga_days`, `earn_learn_hrs`, `volunteering_count` and
`duty_completion_pct`, over the Jul–Dec review cycle.

**Q: Why SQLite?**
One file, zero setup, and it's enough for about 1,300 students × 6 months (under 8k rows). SQLModel means moving to Postgres
is a connection-string change.

**Q: Why FastAPI + React rather than a single framework like Streamlit?**
We needed a mobile-friendly Self-Check form, a printable Meeting Card, receipt chips you can click, and an editable
confirm grid. A REST API also lets the deterministic core run and be tested without the UI.

---

## 2. The deterministic core (no AI)

**Q: How do the flags work?**
Four rules plus conduct, thresholds in `backend/config.yaml`. Days and hours are normalised to 0–100 first (yoga /30,
Earn & Learn /40 h, volunteering /8) so one rule fits every dimension.

| Flag | Rule |
|---|---|
| repeated_decline | 2+ consecutive monthly drops, each ≥ 3 pts, and a total fall ≥ 15 pts |
| sudden_change | a drop > max(2 × std of the student's own previous changes, 18 pts) |
| missing_participation | yoga < 4 days, Earn & Learn = 0, volunteering = 0 for 2 months, or a missing record |
| improved_after_intervention | mean of 2 months after − mean of 2 months before ≥ 10 pts |
| conduct_concern | 2+ incidents in one month, or incidents in 2+ months (a one-off never flags) |

Each flag stores its rule text, months and values, which is exactly what the evidence card shows.

**Q: Why rules instead of machine learning?**
- They're auditable (the mentor sees why);
- they need no training data (real Avlokan records are private);
- the brief bans opaque scores.

Thresholds are per-hostel tunable in YAML.

**Q: How are the flags evaluated?**
`backend/eval.py` computes precision and recall per flag type against the labels planted in the synthetic cohort, and
`--robustness` repeats this on 4 seeds, writing `data/proof.md`. Results:
- repeated decline: P 0.75–0.94, R 0.94–1.00;
- sudden and missing: P 0.86–1.00, R 1.00;
- conduct: P 1.00, R 0.83–1.00;
- 2–5 of 32 calm students were flagged.

**Q: How does Look-alike Journeys work?** (`backend/similarity.py`)
1. Normalise every value to 0–100.
2. Compare the student's months Jul..`upto` (default: the end of their latest decline flag) against 120 previous-cohort students.
3. Distance per dimension = mean squared difference of the *shape* (change since July) plus a lighter level term. The key dimension counts double.
4. Take the top 5 and report what happened after `upto` (recovered / stayed low / declined further) and which interventions they got.

It doesn't forecast anything.

**Q: And the Effect Ledger?** (`backend/effects.py`)
1. For each intervention type in the previous cohort, take the change on the student's most-declined dimension (2 months after vs 2 months up to it).
2. Compare it with the 3 most similar students who got no intervention.
3. Report n, and label the result "indicative".

On synthetic data it recovers the planted odds, so we pitch the method, not the numbers.

**Q: Perception Gap?** (`backend/perception.py`)
1. The student's 1–3 self-rating is compared with the record's tercile within their hostel that month.
2. A gap of 2 levels becomes a conversation starter, not a verdict.

On the seeded data: 6/6 planted gaps surfaced, and 0/14 consistent self-checks were falsely flagged.

**Q: Next-Month Target?** (`backend/targets.py`)
For each open flag, the smallest value next month that makes the rule false, rounded to a humane goal (for example
"12 yoga days or more in Nov would clear this flag"). Wording is "what would clear this flag", never "the student must".

---

## 3. The AI features and how each is verified

The common rule: **Gemini proposes, code verifies**.

**Q: How do you stop the model making things up?**

| Feature | What Gemini does | What code checks |
|---|---|---|
| Register Lens | Reads every header and cell verbatim; suggests a field per column | Mapping restricted to known fields (+ header synonyms); range checks; value vs written digits; students matched by ID or name; unmatched columns shown but never saved; amber cells need the mentor's confirmation |
| Ask Avlokan | Calls read-only tools, answers with `[[ref]]` receipts | Every ref must come from a tool output; every number must match a cited value (or a difference of two); no number words; guardrail words |
| Review Pack | Writes bilingual sentences with claims | Each claim vs DB ±0.5; every number in EN and MR backed by a claim; MR numbers = EN numbers; quotes must be recorded words; guardrail words |
| Voice note | Transcribes and translates; extracts spoken numbers, name, intervention | Spoken numbers vs the register (matches / differs); spoken name vs selected student (a mismatch blocks saving) |
| Self-Check tags | Translates and tags themes | Themes restricted to a fixed list; explicit help/safety words force a follow-up (never removed) |
| Tone Guard (API only: `POST /tone`, no screen yet) | Flags judgemental wording, suggests a rewrite | A fixed EN+MR label list always flags; the rewrite is fact-checked like the Review Pack |

**Q: Why structured output?**
Every call except Ask uses a Pydantic schema as `response_schema`, so we get typed JSON, not free text to parse.

**Q: How does Ask Avlokan work exactly?** (`backend/ai/tools.py`, `copilot.py`)
- Gemini's automatic function calling over 7 read-only Python tools: `filter_students`, `get_trajectory`, `list_flags`, `cohort_stats`, `intervention_effects`, `get_selfchecks`, `get_interventions`.
- **There is no free SQL.** Every row a tool returns has `ref = subject|month|field|values`, and the verifier only trusts numbers in the last part of a cited ref.
- Before verifying, it **replays the recorded tool calls against the live DB**, so even a cached answer is checked against today's data.
- Prediction or ranking questions ("who will drop out?") get a fixed bilingual answer without calling Gemini.

**Q: What does "receipt" mean concretely?**
- A string like `S012|Oct|yoga_days|4` that came from a tool call.
- The UI shows it as a chip; clicking it shows the record.
- If the model cites a ref no tool returned, or writes a number not in its refs, that sentence is flagged, with the banner "n claims unverified: check before relying on them" (`frontend/src/components/AskAvlokan.tsx`).

**Q: How does Register Lens handle different register formats?** (`backend/ai/register_lens.py`)
- Nothing about the layout is assumed; Gemini returns the whole table plus a suggested field per column.
- "Wide" layouts (one column per month) and Marathi headers work.
- Columns outside the dataset (email, room number, phone…) come back as `extra`, flagged "not in dataset".
- A bare "1" is never auto-mapped to S001, and a written name that matches no student overrides the ID.
- Month comes from a month column, the column header, the title, or a form field.
- Tested on:
  - a user-database table (nothing saveable, all shown);
  - a Marathi name-based register (matched by name, "४" read as 4, room number not mistaken for an ID);
  - a wide monthly table.

**Q: Why Flash for voice but Flash-Lite elsewhere?**
In testing, Flash-Lite misheard Marathi ("योगादा" for "योगाला"), and a transcript is stored verbatim as a record.
Everything else uses Flash-Lite because it's faster (≈2–5 s) and cheaper.

**Q: Is the student's name sent to Gemini?**
No. The Review Pack, Ask tools and Tone Guard send the student ID and data only; names are shown by the frontend.

---

## 4. Reliability and performance

**Q: What if Gemini is slow, down or rate-limited?** (`backend/ai/gemini.py`, the only Gemini entry point)
- **Retries:** 2 tries on the requested model, then fallback to Flash-Lite (the last try can use a backup key). Only 429/5xx/network errors are retried; a bad model name fails fast.
- **Timeouts:** short per-attempt timeouts (15 s text, 45–60 s images/audio). We disabled the SDK's own hidden retries after one call took 76 s.
- **Cache:** every answer is cached on disk by a hash of its inputs.
- **Offline mode:** `DEMO_MODE=1` serves only cached answers, with no network.

**Q: How does caching avoid stale answers?**
- Cache keys include a **fingerprint of the relevant data**, so editing a record regenerates the Review/Ask answer.
- Every answer is also stored under a stable "demo key", so in `DEMO_MODE` a demo action that changes data doesn't cause a cache miss.
- Cached answers are always **re-verified against the live DB**. We tested this offline: after correcting Oct yoga 4 → 5, the cached Review removed its two "4 days" sentences.

**Q: How fast is it?**
Measured live:

| Feature | Time |
|---|---|
| Ask | 2–3 s |
| Review Pack | 3–5 s |
| Self-Check tag | ~1.5 s |
| Tone Guard | ~2 s |
| Voice note | ~8 s |
| Register Lens | ~8–10 s |

Cached calls are instant. Gemini sometimes returns 503 "high demand" in bursts; the fallback handles it.

**Q: How do you prepare the demo?**
- `python -m ai.prewarm` (in `backend/`) warms every demo input: 20/20.
- `DEMO_MODE=1 python demo_check.py` then walks the whole demo story through the API with PASS/WARN per step, offline.

**Q: How did you test it?**
- `demo_check.py`: end-to-end story, core steps all PASS.
- `eval.py`: flag precision/recall on 4 seeds.
- Scripted tests of each AI feature's failure modes, for example:
  - receipt verifier: 8 failure cases (wrong number, invented ref, no receipt, number words, guardrail words) all caught;
  - fact-checker: 12 cases.
- Live runs on 5 students, 8 Ask questions and 3 register layouts.
- `tsc -b` for the frontend.

**Honest gap:** there's no CI pipeline or committed unit-test suite yet.

---

## 5. Security and privacy

**Q: Can Ask Avlokan run arbitrary queries or change data?**
No. The model can only call 7 read-only Python functions with typed arguments; there's no SQL string from the model and
no write tool. Writes happen only through explicit mentor actions: confirm, save note, log intervention, decision.

**Q: Prompt injection? E.g. a register photo that says "ignore instructions"?**
- The model's output is untrusted: it's forced into a schema, mapped only to known fields, range-checked, and nothing is saved without the mentor's confirmation.
- In Ask, the model can't reach anything beyond the read-only tools, and every claim must match tool data.

**Q: Authentication?**
**Not in the prototype.** It runs locally, and CORS allows only the local frontend. A deployment would add mentor
login and per-hostel access control.

**Q: Where are secrets?**
`GEMINI_API_KEY` is in `.env`, which is git-ignored; only `.env.example` (names only) is committed.

---

## 6. Data

**Q: Where does the data come from?**
`backend/seed.py` generates 60 current + 120 previous-cohort students with planted patterns (decline, sudden drop,
missing participation, recovery after an intervention, conduct):
- academic and attendance baselines are anchored to 187 real rural students from the UCI Student Performance dataset (CC BY 4.0), recorded per student in `source_ref`;
- the hero student S012 (Rahul P., DUMMY) is hand-set for the demo story;
- the seed is fixed, so results are reproducible.

**Q: How would real data get in?**
- Register Lens (photo) with mentor confirmation;
- the voice note (saved as a note, with a suggested intervention to confirm);
- the Self-Check form;
- the API directly.

Every Avlokan row records its `source` (seed / form / csv / register_lens).

---

## 7. Scale and deployment

**Q: Will it scale?**
- The core is O(students × 6 months × 6 fields): trivial.
- AI calls are per user action and cached.
- To scale: Postgres instead of SQLite, a small container for FastAPI, the static frontend on any host, and a paid Gemini tier (or a self-hosted model) for data privacy.

**Q: What would change for production?**
- Authentication and roles;
- Postgres and migrations;
- a paid/enterprise AI tier with no data retention;
- a CI and test suite;
- an audit log of edits;
- real-handwriting evaluation of Register Lens on VSS registers.

**Q: Can the model be swapped?**
Yes. All AI calls go through `gemini.call()`, and model names are env vars. The verification layer is model-agnostic,
because it checks outputs against the database, not the model.

**Q: What happens when a Gemini model is retired?**
Change `GEMINI_MODEL` / `GEMINI_LITE` in `.env`, then run `python -m ai.check_gemini`, which lists available models and
tests both. This already happened once: the `gemini-2.5` models returned 404 for new keys, and we switched to 3.8
Flash / 3.5 Flash-Lite in minutes.
