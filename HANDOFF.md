# HANDOFF

Update this at every phase gate: what's done, what's in progress, what's next, and how to run it.

## Status: Frontend built (Aditya) in the Pulse-AI style, wired to the real API · Om P6: offline demo ready (python -m ai.prewarm) · Register Lens reads any table layout + CSV upload (Om)

### Om: CSV upload (new `POST /capture/csv`) + docs/TOOLS_AND_DATA_PIPELINE.md
- **`POST /capture/csv`** (multipart `file`, optional form `month`): **no AI**. It returns the **same response as `/capture/register`**, so the Capture page's confirm grid and `/capture/confirm` are shared.
  - **Parsing:** auto-detects the delimiter (`,` `;` tab `|`) and the encoding (UTF-8/BOM or cp1252, with a warning); blank lines are dropped; ragged rows are padded; max 5,000 rows.
  - **Column mapping:** exact field names → the app's labels → Marathi/English synonyms. Month words in headers ("Yoga Oct") give wide layouts. `.xlsx` is rejected ("save as CSV UTF-8").
- **Validation fixes** (photo and CSV):
  - IDs keep their S/P prefix (`P051` was being read as `S001`);
  - names match with or without "(DUMMY)";
  - an ID in the name column is accepted;
  - a blank or identical repeat is ignored;
  - a **conflicting** repeat (same student/month/field, different value) turns the cell amber, showing both values.
- **Tested:**
  - `data/dataset/avlokan.csv`: 1,078/1,078 rows matched, 0 amber;
  - `data/timing_test/register_20.csv`: 119/119;
  - a messy Marathi `;` file: a conflict, an out-of-range value, a non-number and an unknown student all caught;
  - a wide file.
  - `tsc -b` is clean.
- **Frontend** (`Capture.tsx`): a new "Or upload a CSV file" button (separate from the camera input, so it works on phones); the file name is shown instead of a preview.
- **Docs:** `docs/TOOLS_AND_DATA_PIPELINE.md` covers every tool, and how data is collected, validated and cleaned (for the judges' "how is your data processed?" questions).

### Om: Register Lens now reads ANY table (the `/capture/register` response changed)
- Why: a real register (or any table photo) was rejected because the reader assumed one fixed layout.
- **Backend** (`ai/register_lens.py`): Gemini reads every header and cell verbatim and suggests a field per column. Code then validates:
  - Only known targets are accepted: 6 dimensions + `conduct_incidents`, `conduct_note`, `student_id`, `student_name`, `month`. Marathi/English header synonyms back up the model.
  - **Wide layouts work** ("Yoga Sep | Yoga Oct" → one entry per month).
  - **Columns not in the dataset** (email, room no., phone…) are still read and returned per row in `extra`, flagged "not in dataset", and never saved.
  - **Students are matched by ID or name.** A bare number ("1") is not assumed to be S001. A written name that matches nobody overrides the ID. Unknown students are shown but `saveable: false`.
  - **Month** comes from a month column (incl. "10" → Oct), the column itself, the title, or the new optional form field `month`.
  - Only the dataset fields the table actually has are returned (`fields_found`); no more amber "not found" columns.
- New response:
  ```
  {title, columns[{index, header, maps_to, month, in_dataset, note}], fields_found[], extra_columns[],
   rows[{student_id|null, student_label, student_name_read, student_reasons[], month, saveable, source_row,
         cells{<field>: {value, raw_text, confidence, amber, reasons[]}}, extra{<header>: {raw_text, confidence}}}],
   unreadable_notes[], stats{table_rows, rows, cells, amber, saveable_rows, extra_columns}}
  ```
- `/capture/confirm` also saves `conduct_incidents` and `conduct_note`.
- **Frontend** (`pages/Capture.tsx`, updated by Om at the user's request; **Ayush/Aditya:** polish freely):
  - a month picker
  - "Columns found" chips (green = mapped field, grey = not in dataset)
  - the grid shows only the found fields, plus greyed "not in dataset" columns
  - unknown-student rows are greyed and skipped
  - an amber student cell must be clicked to confirm, like an amber value
  - `tsc -b` is clean
- **Live-tested on 3 layouts:**
  - (A) a user-database table (id/name/email/age/city/plan): 3 rows shown, 4 extra columns, 0 saveable, and "1" is not taken as S001
  - (B) a Marathi register with names, no IDs, the month only in the title, a room-number column and a phone column: Rahul/Sagar matched by name, the unknown name skipped, "४" read as 4, and the room number was not mistaken for an ID
  - (C) a wide Yoga Sep/Oct/Nov table: 6 student-month entries
  - B confirmed through the UI proxy and saved correctly.

### Frontend (done; `cd frontend && npm install && npm run dev`, then http://localhost:5173)
- Stack: Vite + React 19 + TS + Tailwind v4 + Recharts + react-router + lucide. `/api` is proxied to the backend on :8000.
- Look: the Pulse AI dashboard style the team chose (our own code; the template itself is paid, so nothing was copied). Royal-blue accents, white rounded cards, sidebar + search top bar, KPI cards with pills, AI Assistant card.
- Pages: Landing `/`, Dashboard `/app`, Students, Student detail (Journey / Monthly grade cards / Six-month review tabs), Reviews queue, Register Lens, Self-check, Ask Avlokan, Insights. See `frontend/README.md`.
- Verified: `tsc -b` clean, `vite build` OK, all pages screenshot-checked against the live API. Charts animate in real browsers.
- **Ayush:** take over polish from here: mobile layout, empty/error states, the dark-mode toggle if wanted, and running the 20-student timing test. Keep `src/lib/api.ts` types in sync if the backend changes.
- **Om:** the AI buttons call your endpoints: `/capture/register` + `/capture/confirm`, `/voice`, `/ask`, `/review/{id}`, `/students/{id}/meeting-card`. They show your 503 message if there's no key or cache.

## Earlier: VSS review cycle integrated (Aditya), from VSS member feedback · P6 AI (Om): offline demo ready (python -m ai.prewarm)

### What VSS told us
A monthly grade card is generated, and the cards accumulate over 6 months. At the six-month re-interview the mentor decides whether the student stays (misbehaviour and no attendance are the main reasons to leave) and writes a report/suggestion.

### What's built (all tested; `python demo_check.py` shows ALL PASS)
- **Conduct**: `Avlokan.conduct_incidents` (int) + `conduct_note`, and a new flag `conduct_concern` (2+ incidents in a month, or incidents in 2+ months; a one-off never flags). Seed: disengaged students have repeated incidents; 5 calm students have a one-off. Eval: precision 1.0, recall 0.83–1.0 across 4 datasets. Journey now includes `conduct: {incidents[], notes[]}`.
- **Monthly grade card**: `GET /students/{id}/grade-card?month=Oct`. Cumulative table up to that month plus flags computed **as of that month**, each `state: active | resolved | positive`, and `changes: {new, still_active, resolved_this_month}` + `summary`. Hero: Sep 2 new concerns → Oct still active → Nov 2 resolved (hit the 12-day target) → Dec improvement.
- **Six-month review**: `GET /students/{id}/review`. `criteria[]` (Attendance, Conduct, Academics, Participation, Monthly records), each OK/Watch/Concern + evidence, plus an **advisory** `suggestion` of continue / continue_with_support_plan / discuss_at_interview, with `because[]`, the `rule` and the latest `decision`. **It never suggests expulsion.** Hero: "Continue with support plan" (Participation = Watch, recovered; keep the yoga buddy).
- **Review queue**: `GET /reviews` lists all students; undecided first, then Discuss → Support plan → Continue.
- **Mentor decision**: `POST /students/{id}/decision` body `{decision: continue|continue_with_conditions|not_continue, report (20+ chars, required), conditions (required for continue_with_conditions), decided_by}`. It stores `suggestion_shown` + `differs_from_suggestion` (audit trail). `GET /students/{id}/decision` returns the history.
- **Ayush:** new mocks `review_S012.json`, `reviews.json`, `grade_card_S012_{Jul..Dec}.json`. New screens are needed: **Grade card** (month picker, with new/resolved flags highlighted) and **Six-month review** (criteria checklist + suggestion + decision form with a required report).
- **Om:** optional. Your Review Pack could pre-draft the mentor's report text from `/students/{id}/review` (the mentor edits it before saving). Register Lens could also read a conduct column (`conduct_incidents`); it's additive, and nothing breaks if you don't.
- **Pitch line:** "The app follows VSS's own cycle: monthly grade cards where flags appear and resolve, then a six-month review with evidence against VSS's criteria. The mentor decides and writes the report; we never suggest expulsion."

## Earlier: P6 prep (Aditya) done: proof kit + demo check ready · P4 AI (Om) done

### Aditya P6 prep (done)
- **`python demo_check.py`**: walks the hero demo story through the API and prints PASS/WARN/FAIL per step. It's read-only. **Run it before every rehearsal.** Core steps: ALL PASS. The AI steps show WARN until built or cached: Register Lens needs `data/register_clean.jpg`; `/voice`, `/ask` and `/tone` are still stubs; Review/Meeting Card need a key or cache. With `DEMO_MODE=1` it proves the offline demo works, which is the P6 gate.
- **`python eval.py --robustness`** writes `data/proof.md`: accuracy across 4 generated cohorts, plus ready-made pitch lines. Decline flags caught 94–100% of planted declines, 75–94% of decline flags were correct, and 2–5 of 32 normal students were flagged. It includes the honest caveat (synthetic, planted patterns).
- **Timing test kit**: `python timing_test.py` writes `data/timing_test/` (register_20.csv = today's spreadsheet, answer_key.csv, results.csv, README.md). 20 fixed students: 10 need attention including S012, 10 calm. **Run it once Ayush's Overview works.**
- **Stable demo numbers**: the previous cohort now has its own random stream, so changing the current cohort no longer reshuffles the look-alikes or the ledger. The ledger headline is now "Yoga buddy: +17 pts vs −8 pts for similar unhelped students (n=9, indicative)". Rahul's look-alikes: 2 of 5 recovered. Still circular (planted odds): pitch the method, not the numbers.
- **`python make_mocks.py`** regenerates every mock in `frontend/src/mocks/` from the real API (students, flags, journey, look-alikes, gap, targets, effects, fairness). **Ayush:** all mocks were refreshed just now; run this yourself any time the backend changes.
- **Everyone: run `python seed.py` after pulling** (the data changed).

## Earlier: P5 backend (Aditya) done: all core endpoints implemented

### Aditya P5 (done)
- **Fairness parity**: `fairness.py` + `GET /insights/fairness`. For hostel / gender / year / course, it returns `rows[] {value, n, flagged, rate_pct, ratio_to_overall, too_small, highlight}` plus `overall_flagged_pct`, `highlights[]`, `summary` and `note`. A group is highlighted above 1.5x the overall rate (config) when n ≥ 5. It audits the rules, not the students.
- Current data: 52% flagged overall (the demo cohort is deliberately problem-heavy), and **no group is highlighted**. Highlighting was verified to fire with a stricter ratio.
- **No core endpoint is a stub any more.** All 8 core GETs return 200. **Ayush:** new mock `fairness.json`.

## Earlier: P4 backend (Aditya) done · P3 AI (Om) done

### Om P3 (done, live-tested)
- **Fact-checked Review Pack**: `POST /review/{id}` (`ai/review_pack.py` + `ai/factcheck.py`).
  - Gemini **Flash-Lite** (3–5 s) writes bilingual sentences, each with its claims. Only the student ID, never the name, is sent to Gemini.
  - `factcheck.py` (deterministic) re-checks every sentence against the DB **on every request**, even when the Gemini answer is cached. A sentence is removed if any of these fail:
    - a claim ≠ the record (±0.5)
    - a number in the EN or MR text isn't backed by a claim
    - the Marathi numbers differ from the English ones
    - a number is written as a word
    - a quote isn't the student's or mentor's recorded words
    - a guardrail word appears (score, risk, dropout, continuation, mental-health labels…)
  - Questions with numbers or guardrail words are removed too.
  - Response:
    ```
    {student, sections: {strengths, concerns, interventions_and_effect, student_voice},
     questions_for_mentor_meeting[], removed[], stats, model, note}
    ```
    - Each sentence: `{text_en, text_mr, status: verified|quote|opinion, claims: [{dimension, month, value, recorded, ok}], reasons[]}`
    - `removed[]` items add `section` + `reasons` (show them in the "Removed by fact-check" drawer)
- **Proof numbers (Part J)**: 5 review packs (S012, S008, S017, S003, S025) gave 41 sentences: 34 verified, 2 quotes, 4 opinion, 1 removed, 39 claims checked. The removal was a real catch: "98% duty completion in Dec", but the record says 97. Earlier prompt versions had many removals (numbers written as words, invented thresholds). Each of these made us tighten the prompt, not loosen the checker.
- **Meeting Card**: `GET /students/{id}/meeting-card` returns `{student, strengths[2], evidence[2], student_voice[1], questions[2], lookalike: {summary, example, what_helped, note}, targets, removed_count, note}`. It reuses the verified review sentences, the look-alikes and Aditya's targets.
- `/capture/confirm` now calls `flags.recompute_student` for each saved student and returns `open_flags` (as Aditya asked). Verified: changing S012 Oct yoga 4→14 shortens the decline flag.
- **Demo idea (real, not staged):** correct a register value via Capture, then reload the Review. The data fingerprint changes, the review regenerates, and every sentence is re-checked against the new record.
- Changing `SYSTEM` in `review_pack.py`? Bump `PROMPT_VERSION` so cached reviews regenerate.

### Om P4 (done, live-tested)
- **Self-Check tagging**: `ai/selfcheck.tag(text)` (Flash-Lite, about 1.5 s), picked up automatically by Aditya's `POST /selfcheck`.
  - Themes come only from the fixed list; code drops anything else.
  - Emotional words are not tagged: "मला खूप दुःख होते, मी आळशी आहे" gets no themes, and the student's own words are kept.
  - `needs_human_followup` is also forced by explicit words ("please help", "मदत हवी", threat/harass/unsafe…). Code can only add a follow-up, never remove one. `tagging.followup_reason` says why.
- **Ask Avlokan**: `POST /ask {question}` returns `{answer, sentences[{text, refs[], ok, reasons[]}], receipts[{ref, parts[]}], unverified[], tools_used[], model}`. About 2–3 s on Flash-Lite.
  - Read-only tools in `ai/tools.py` (no SQL from the model): `filter_students`, `get_trajectory`, `list_flags`, `cohort_stats`, `intervention_effects`, `get_selfchecks`, `get_interventions`. Every row has `ref = subject|month|field|values`.
  - Receipt verifier (`copilot.verify`), per sentence:
    - every `[[ref]]` must have been returned by a tool
    - every number must be in the values of its cited refs (or be the difference of two)
    - no number words
    - no guardrail words
    - Failing sentences are marked red, not silently dropped.
  - Tested offline against 8 failure modes: all caught.
  - Prediction/ranking questions ("Who is most likely to drop out?", "कोणता विद्यार्थी वसतिगृह सोडेल?") get a fixed bilingual answer that offers the evidence instead, without calling Gemini (`guardrail: true`).
  - Live: 8 questions (EN + MR) gave 14/14 sentences verified.
  - Answers are cached per question + a data fingerprint, so they never go stale after edits.
- **`gemini.py`**: the SDK's hidden retries are now off (one call had taken 76 s). There is a per-call timeout (15 s for text, 45 s for Register Lens), and then the fallback to Flash-Lite.
- **Aditya:** `demo_check.py` crashes on Windows consoles at the "→" character (cp1252). Run it with `PYTHONIOENCODING=utf-8`, or add `sys.stdout.reconfigure(encoding="utf-8")` at the top. With that, E (Ask), F (Review) and J (Meeting Card) PASS. F2 "0 removed" is honest: the model now gets the numbers right, so we're not forcing an error.

### Om P6 (offline demo ready)
- **`python -m ai.prewarm`** (from `backend/`, needs the key, about 1 min) warms every demo input:
  - Ask: `DEMO_QUESTIONS`, including demo_check's Marathi question
  - Review Pack for S012/S008/S017/S003/S025, plus the Meeting Card
  - the voice clip (not saved)
  - Tone Guard: `DEMO_NOTES`
  - self-check texts
  - register photos, once they exist
  - Result: 20/20 warmed. Then `DEMO_MODE=1 python demo_check.py` gives Core ALL PASS, and E/F/J PASS **offline**.
  - **Run prewarm on the laptop that runs the demo**, because `data/cache/` is git-ignored.
- **Ayush:** use `ai/prewarm.py`'s `DEMO_QUESTIONS` as the Ask page's suggestion chips and `DEMO_NOTES` for the Tone Guard demo. Any other question returns 503 in DEMO_MODE; show "offline: try a suggested question".
- **Demo actions can't break offline mode.** Every answer is also stored under a stable demo key without the data fingerprint. So after the voice note, the intervention or a register confirm changes the data, Ask/Review/Tone still load in `DEMO_MODE`, and they're re-checked against the live DB:
  - `/ask` now replays Gemini's recorded tool calls against the live DB before verifying receipts (always, not just offline);
  - the Review Pack is fact-checked live, as before.
  - Tested offline with no network: voice note saved, `parent_call` logged, then S012 Oct yoga corrected 4→5 via `/capture/confirm`. Ask marks the "4 days" sentence red, and the Review **removes 2 sentences ("yoga_days in Oct is 5, not 4")**.
  - **That's the real "This sentence was removed" demo moment:** correct a register value, then open the review.

### Om P5 (done, live-tested)
- **Bol voice notes**: `POST /voice?student_id=S012[&month=Oct][&save=true][&confirm_name=false]`, multipart `audio` (mp3/webm/wav/m4a/ogg).
  - Uses **3.8 Flash**, not Lite, for voice only: Lite misheard the Marathi ("योगादा"), and the transcript is saved verbatim.
  - Returns `{month, transcript_mr, translation_en, dimensions[], record_checks[], name_check, intervention_suggestion, action_items[], note_saved, not_saved_reason?}`.
  - **record_checks**: every number the mentor says is compared with the register (`matches | differs | no_record | no_month`). Demo clip: "चार दिवस" yoga in Oct gives "Matches the register (4 in Oct)".
  - **name_check**: the spoken name vs the selected student. On a mismatch, **nothing is saved** unless `confirm_name=true` (tested: the Rahul clip sent to S013 is blocked).
  - Saves a `Note` (source='voice', text only, never the audio). Re-uploading the same clip doesn't duplicate it.
  - `intervention_suggestion` (demo clip: planned `parent_call`) is for the mentor to confirm via `POST /interventions`.
  - About 8 s live (sometimes more when Gemini is busy); instant once cached.
  - **Demo clip:** `data/voice_demo.mp3` (20 s, Rahul, Oct) is in git. It is AI-generated (ElevenLabs), not a real person's voice.
  - **Aditya:** `demo_check.py` step B uploads empty bytes, which now gets a 422. Point it at `../data/voice_demo.mp3` when that file exists.
- **Tone Guard**: `POST /tone {text, student_id?}` returns `{flagged, issues[], rewrite: {text_en, text_mr, verified, reasons[], claims[]} | null, note}` (Flash-Lite, about 2 s).
  - A fixed English + Marathi label list (lazy/आळशी, careless/निष्काळजी, "गावाकडची मुले"…) always flags a note; the model can add flags, never remove them.
  - With `student_id`, the rewrite cites the record and goes through `factcheck.check_sentence`, so it can't invent numbers.
  - Live: 5/5 judgemental notes flagged (labels, regional and gender stereotypes, "probably depressed"), all 5 rewrites verified, and the factual note was not flagged. (Early runs invented months; the fact-check caught every one.)
  - **Ayush:** call it when a mentor saves a note (the form or a voice note's `translation_en`), and show the issues plus a suggested rewrite with ✓ if `verified`.
- `factcheck.py`: "scored" was removed from the guardrail words ("scored 54% in academics" is factual); "score"/"scores" are still blocked.
- **All Om endpoints are built.** Remaining for P6:
  - pre-warm the caches for every demo input
  - `DEMO_MODE=1` run
  - register photos (`data/register_clean.jpg`, `register_messy.jpg`) are still needed

### Aditya P4 (done)
- **Effect Ledger**: `effects.py` + `GET /insights/effects`. For each intervention type in the previous cohort, it compares the change on the student's most-declined area (2 months after vs 2 up to it) with the 3 most similar unhelped students. Returns rows `{type, n_treated, n_controls, treated_change_pts, control_change_pts, effect_pts, treated_recovered_pct, control_recovered_pct, dimensions}` plus `headline` and `method`. Current headline: "Yoga buddy: +21 pts vs −4 pts for similar students who got no intervention (n=8, indicative)".
  - ⚠ **Pitch honestly:** `seed.py` sets each intervention's recovery odds, so on this data the ledger recovers what we planted. Demo the **method** ("VSS learns what works from its own records"), not the numbers as a finding.
- **Next-Month Targets**: `targets.py` + `GET /students/{id}/target`, also included in `/journey` as `targets`. One target per area, from its latest open concern flag: `{flag_id, flag_type, dimension, label, month, clear_if, goal, actual, status: met|not met|pending, text}`. Hero: "12 yoga days or more in Nov would clear this flag", actual 12, so it's **met**.
- **Self-Check + Perception Gap**: `perception.py`.
  - `POST /selfcheck` body `{student_id, month, yoga_self 1-3, studies_self 1-3, hard_thing_mr?, hard_thing_en?}`. One per student per month (a resubmission replaces it). Returns the saved check + `gap`.
  - `GET /students/{id}/gap` returns, per month, `areas[]` `{area, self_label, record_value, record_label, gap, starter}` + `student_words` + `has_gap`. The record level is the lower / middle / upper third of the hostel that month; a starter appears when self and record differ by 2 levels.
  - Seeded check: 6/6 planted gaps surfaced, 0/14 consistent self-checks falsely flagged. Hero: "Rahul rates yoga 'good'; the register shows 4/30 yoga days in Oct (lower third of the hostel)."
  - **Om:** `POST /selfcheck` calls `ai.selfcheck.tag(text: str) -> {"hard_thing_en": str, "themes": [str], "needs_human_followup": bool}` if you define it (Flash-Lite, prompt in PLAN G.4). Until then themes stay `[]`. Errors never block saving.
- **Ayush:** new mocks `effects.json`, `gap_S012.json`; `journey_S012.json` refreshed (now has real `targets`).

## Earlier: P3 backend (Aditya) done

### Aditya P3 (done)
- `similarity.py` + `GET /students/{id}/lookalikes?k=5&upto=Oct`: Look-alike Journeys.
  - Compares the student's months Jul..`upto` (default: end of their latest open decline flag) against the 120 previous-cohort students. It matches on *shape* (change since July) more than level; the key dimension counts double.
  - Returns `key_dimension`/`key_label`, `compared_months`, `outcome_months`, `student_key_series`, and `matches[]`, each with `{student, distance (ordering only), matched_on[], outcome, key_series (raw Jul..Dec, for sparklines), interventions[]}`. Also `what_helped` ({type: {n, recovered}}), a plain-language `summary`, and a "not a prediction" `note`.
  - `outcome` is one of: recovered · stayed low · declined further · no real dip · unknown.
- The seed now gives past declines varied steepness (9–20 pts/month), so steep cases like the hero have real look-alikes. Hero S012 still has exactly 3 yoga flags.
- Honest data point for the demo: Rahul's 5 look-alikes are 1 recovered (after a mentor call) and 4 stayed low (2 with no intervention). The "which intervention works" line comes from the Effect Ledger (P4), which uses all past students, not these 5.
- eval (updated): across 4 random datasets, precision 0.75–1.0, recall 0.94–1.0, 2–5 of 32 calm students flagged.
- **Ayush:** new mock `frontend/src/mocks/lookalikes_S012.json` (real API output); `journey_S012.json` refreshed (new flag ids).

## Earlier: P2 backend (Aditya) done

### Aditya P2 (done)
- `flags.py`: 4 deterministic rules (thresholds in `config.yaml`). Each flag stores raw months + values and a plain-language `rule` sentence, which is the evidence card text. Flags are recomputed at startup; dismissals survive recomputation.
- `GET /flags?status=open&type=`: the queue, ordered by the student's open-flag count then persistence (no score). Each item includes `student` info and `student_open_flags`.
- `POST /flags/{id}/dismiss` body `{"reason": "..."}`: a reason is required.
- `POST /flags/recompute?student_id=`: re-runs flags. **Om:** call `flags.recompute_student(session, sid)` for each saved student at the end of `/capture/confirm`, so new register data produces flags straight away.
- `POST /interventions` body `{student_id, month, type, note, by}`, with type one of yoga_buddy / mentor_call / study_group / parent_call / other. Re-runs that student's flags.
- `/students/{id}/journey` now includes real flags.
- `eval.py`: precision/recall vs the planted patterns, written to `data/eval_report.json`. On the seed-42 data: repeated_decline P 0.94 / R 1.0 · sudden_change P 0.86 / R 1.0 · missing_participation P 1.0 / R 1.0 · improved_after_intervention P 1.0 / R 0.875 · 1 of 32 calm students flagged. Across 3 other random datasets, precision is 0.75–1.0 and recall 0.75–1.0; **quote this range, not only the best case.**
- **Hero S012 softened** so the demo story is clean: exactly 3 yoga flags (repeated decline Jul–Oct, sudden drop Aug→Sep, improved after yoga buddy). Academics dips 68→62 in Oct (visible, not flagged). **Ayush:** `frontend/src/mocks/journey_S012.json` was regenerated from the real API, with the same structure and new values and flag ids.

## Earlier: P1 backend (Aditya) done

### Aditya P1 (done)
- `seed.py`: 60 current + 120 previous students, 1,319 rows. Hero S012 matches `frontend/src/mocks/journey_S012.json` exactly (verified). 21 Oct self-checks (6 seeded gaps). S008 and S017 have a missing Nov record. The API auto-seeds when the DB is empty; `python seed.py` recreates it.
- `GET /students` (`?hostel=&year=&cohort=current|previous`) returns id, alias, hostel, gender, year, course, open_flags.
- `GET /students/{id}/journey` returns the Journey contract plus `missing_months`; series values are `null` where a record is missing. flags and targets are empty until P2/P4.
- `db.py` now uses an absolute DB path.
- **Real-data anchoring:** baselines (academics %, attendance %, gender) come from 187 real rural students in the UCI Student Performance dataset (`data/external/`); see its README. New field `Student.source_ref` (not exposed by the API). **After pulling, run `python seed.py` once**, because the schema changed.

### Om P1 (done, verified with a live key)
- ⚠️ **Everyone: update your `.env`.** `gemini-2.5-flash` and `gemini-2.5-flash-lite` now return 404 "no longer available to new users". Use:
  ```
  GEMINI_MODEL=gemini-3.8-flash
  GEMINI_LITE=gemini-3.5-flash-lite
  ```
  (`.env.example` and the defaults in `gemini.py` are updated.)
- `ai/gemini.py` hardened:
  - only 429/5xx errors are retried (a bad model name fails fast)
  - Gemini gives bursty `503 high demand` errors (seen live). `call()` now tries the requested model twice, then falls back to Flash-Lite, and uses the backup key on the last try
  - falls back to the primary key when `GEMINI_API_KEY_BACKUP` is empty
  - handles dict/None `parsed`
  - use `main_model()` / `lite_model()`
- `ai/check_gemini.py`: `cd backend && python -m ai.check_gemini` lists the Flash models the key can use and makes one live call to each of `GEMINI_MODEL` and `GEMINI_LITE`. Rerun it before the demo.
- Register Lens (P2 item, started early) works end-to-end. **Live test:** a synthetic register image (3 students × 6 columns, with Devanagari digits) was read with 18/18 cells correct and 0 amber, in about 7–16 s; the cached rerun is instant. `/capture/register` returns 503 "try again" if Gemini is down:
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
- **Aditya:** ✅ P1–P5 done. Next: P6 proof. The eval numbers are in `data/eval_report.json`; the 20-student timing test needs the frontend.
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
