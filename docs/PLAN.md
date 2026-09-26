# Avlokan Setu: Build Plan, Ideation, Roadmap and AI Playbook
**Team FORT: Aditya Chimurkar, Om Soma, Ayush Agnihotri**
**Event:** deepEntra BuildFest, 26 Sep 2026, VSS, SB Road, Pune (report by 9:30 AM)
**Problem:** HES-01, VSS Avlokan Intelligence & Student Development Early-Warning System
**Constraints:** about 8 hours · React + FastAPI · Gemini free tier is the only AI

> **One line:** Avlokan Setu turns paper registers and Marathi voices into evidence-backed support conversations, and learns what actually helps VSS students. It uses no scores and makes no decisions; the mentor always decides.

---

## Part A: Ideation, stage by stage

### Stage 1: Who suffers, and what exactly hurts
| User | Today | Real pain |
|---|---|---|
| Mentor / warden | Keeps a paper Avlokan register monthly; runs a six-month review for continuation | Hours of collation; slow decline is spotted late; no memory of what was already tried |
| Student (rural, often first-generation, Marathi-medium) | Is observed, not heard | Feels judged by a register; problems like homesickness, money or health stay invisible |
| VSS management / trustees | Decide semester continuation; write donor reports | Can't see which programmes (yoga, Earn & Learn) actually help |

### Stage 2: What most teams will build (avoid the "sea of sameness")
The typical build is CSV upload → dashboard → red/amber/green **risk score** → ChatGPT summary → a generic chatbot.

Why that's weak:
- It assumes the data is already digital and the users work in English.
- The opaque score **breaks the HES-01 guardrail**.
- The AI is decoration, and nothing is proven.

### Stage 3: Our reframe
**"From report card to support conversation."**

Five principles:
1. **Paper-native and Marathi-first.** We start from the register and the voice.
2. **No score, evidence only.** Every flag shows its rule, months and values.
3. **Every AI claim has a receipt** and is fact-checked by code.
4. **The student has a voice** (two-sided Avlokan).
5. **The mentor always decides.**

### Stage 4: Feature ideation → selection
| Code | Feature | Why it's different | Cost | Priority |
|---|---|---|---|---|
| core | **Evidence flags**: 4 deterministic rules, each with an evidence card | Fits the guardrail exactly; auditable | S | **MUST** |
| A | **Register Lens**: a photo of a handwritten Marathi register becomes rows; unsure cells go to the mentor to confirm | Paper-native; other tools assume digital data | M | **MUST** |
| C | **Look-alike Journeys (सहप्रवासी)**: similar past students, and what helped them | Context without prediction | M | **MUST** |
| E | **Ask Avlokan with Receipts**: Marathi/English copilot with clickable data refs and a number verifier | A copilot that can't quietly make things up | M | **MUST** |
| F | **Fact-checked Review Pack**: bilingual; code verifies each claim and removes failures | The AI's fact-check is visible | M | **MUST** |
| H | **Two-sided Avlokan, Student Self-Check + Perception Gap**: the student answers 3 Marathi questions monthly. Where their self-view differs from the record, the app shows the gap as a conversation starter | Student voice; humane; not seen elsewhere | S–M | **SHOULD** |
| I | **Next-Month Target**: "yoga ≥12 days in Nov clears this flag", a deterministic "what would clear the flag" | Actionable goal the student can see | S | **SHOULD** |
| J | **Mentor Meeting Card**: a printable 1-pager with strengths first, 2 evidence points, 2 open questions, a look-alike suggestion and the next-month target | Works on paper and offline; every review ends in an action | S | **SHOULD** |
| B | **Bol voice notes**: a Marathi mentor voice note becomes a structured intervention | Zero typing | S–M | SHOULD |
| D | **Intervention Effect Ledger**: helped students vs similar unhelped students, with n shown | Learns what works at VSS | S | SHOULD |
| G | **Fairness & Tone Guard**: flag-rate parity plus rewrites of judgemental mentor notes | The AI audits the adults too | S | STRETCH |
| ✗ | Risk score, dropout prediction, sentiment or emotion from voice | Breaks the guardrails, and every other team will have it | — | **REJECT** |

**Demo spine (must work):** Register Lens → evidence flag → Look-alike → Ask with receipts → fact-checked Review Pack / Meeting Card.
**Cut order if late:** G first, then B, then H, then D. I and J are cheap, so keep them.

### VSS review cycle (added 26 Sep after VSS feedback)
A monthly grade card is generated; the cards accumulate over 6 months → re-interview → the mentor decides stay / not stay and writes a report. Misbehaviour and poor attendance are the main reasons to leave.
- **Conduct incidents** are recorded monthly; the `conduct_concern` flag fires on repeated or serious incidents (a one-off never flags).
- **Monthly grade card:** flags are computed as of each month and marked active / resolved / positive, so they change as reports come in.
- **Six-month review:** VSS criteria (Attendance, Conduct, Academics, Participation, Records), each OK / Watch / Concern with evidence, and an **advisory** suggestion: Continue / Continue with support plan / Discuss at interview. It never suggests expulsion.
- **Mentor decision:** continue / continue with conditions / not continue, a **required written report**, and the suggestion shown stored alongside (audit trail).

### Stage 5: The one story we demo
Hero student **S012 Rahul P. (DUMMY)**:
1. His register photo is digitised.
2. His yoga drops 20→9→4 days and is flagged with evidence.
3. His own Self-Check says "studies are fine, I miss home", which is the **perception gap**.
4. Three look-alikes appear; 2 recovered after a yoga-buddy (+14 vs +3 for similar students).
5. The mentor voice-logs the yoga-buddy intervention.
6. The Next-Month Target reads "≥12 yoga days", and the **Meeting Card** is printed.
7. Ask Avlokan answers in Marathi, with receipts.
8. The Review Pack shows one sentence **removed by fact-check**.
9. The proof numbers close the demo.

---

## Part B: Research in brief

**About VSS**
- VSS has run cheap hostels and a mess for needy rural students since 1955.
- It houses about 1,377 students in 8 Pune hostels and 2 in Ahilyanagar.
- Students are admitted **one semester at a time** and kept on only if their academics and behaviour are satisfactory.
- Yoga, Earn & Learn and about 4 hours a week of hostel work are compulsory.

**What existing early-warning systems do.** Sources: the ibl.ai guide, arXiv 2512.12493 and Scientific Reports 2025. They take LMS or login data, run an ML model, output a risk score, explain it with SHAP and show it on a dashboard.

**Our wedge.** Paper and voice input, no score, student voice, intervention learning, receipts and fact-check. We haven't seen these in any product or paper we checked. Say "we have not seen this", never "nobody ever did this".

**Gemini free tier (Sep 2026)**
- Flash: about 10 requests per minute and 250 per day. Flash-Lite: about 15 per minute and 1,000 per day. Both have a 1M-token context.
- Capabilities: image and audio input, function calling, JSON schema output.
- Free-tier data may be used by Google, so use **dummy data only**.
- Check the model names in AI Studio at 9:30.

---

## Part C: Phase-wise roadmap for tomorrow
Build window assumed ≈ 10:00–18:00; shift everything if the organisers announce different timings.
**Roles:** Aditya does core backend + analytics (`backend/`) · Om does the AI backend (`backend/ai/`) · Ayush does frontend (`frontend/`). Collaboration runs through the shared GitHub repo plus CLAUDE.md and HANDOFF.md.

| Phase | Time | Goal | Aditya | Ayush | Om | **Gate (must be true to move on)** |
|---|---|---|---|---|---|---|
| **P0 Tonight** | — | Remove day-of friction | Repo + CLAUDE.md + docs/PLAN.md; `seed.py` draft (if rules allow) | Vite + Tailwind shell | 2 Gemini keys tested; register photos (clean + messy); 20 s Marathi voice clip | Everyone can clone and run hello-world; keys work |
| **P1 Foundation** | 10:00–11:00 | Contracts + data | FastAPI skeleton, models, seed (60 + 120 students, hero S012) | Routing, layout, mock journey JSON | `gemini.py` (cache, retry, DEMO_MODE); verify model names | `GET /students/S012/journey` returns seeded data; the UI renders the mock |
| **P2 Core loop** | 11:00–12:45 | Evidence, not score | `flags.py`, `/flags`, `/journey`, dismiss | Overview (flag queue + heatmap); Student Journey charts + evidence cards | Register Lens end-to-end (`/capture/register` + confirm) | Click a flag → evidence card with months and values; photo → rows JSON |
| **Lunch** | 12:45–13:15 | — | | | | Commit + push |
| **P3 Signature AI I** | 13:15–14:45 | Trust | `similarity.py` + `/lookalikes` | Capture confirm grid; look-alike panel | Review Pack + `factcheck.py` | Hero journey shows look-alikes; review pack shows ✓ and at least one removed claim |
| **P4 Signature AI II** | 14:45–16:15 | Voice & dialogue | `effects.py`; next-month target; Self-Check table + API | Ask chat with receipt chips; Review / Meeting Card print page | Ask Avlokan tools + receipt verifier; Self-Check theme tagging | A Marathi question is answered with clickable receipts; the Meeting Card prints |
| **P5 Differentiators** | 16:15–17:00 | Extras (cut G → B → H) | Fairness parity (stretch) | Self-Check gap view; Insights page | Bol voice notes; Tone Guard (stretch) | **17:00 FEATURE FREEZE** |
| **P6 Proof & polish** | 17:00–17:45 | Win the judging | `eval.py` precision/recall; 20-student timing test | UI polish; empty and error states | Pre-warm all AI caches; DEMO_MODE on; record backup video | The demo runs fully offline in DEMO_MODE; numbers are on the final screen |
| **P7 Pitch** | 17:45–18:00+ | Deliver | All: rehearse the 3-min demo 3 times; update the deck's proof numbers; fill in Team ID and logo | | | A clean 3-minute run; backup video ready |

**Rules for the day**
- Hold a 5-minute stand-up at every gate, and commit and push at every gate.
- If something misses its gate by 20 minutes, cut it and move to the next priority.
- Don't edit a teammate's folder without telling them first.
- At the end of every work block, the AI-assisted teammate asks Claude Code to update `HANDOFF.md` and push.

---

## Part D: Product and architecture

### Mentor workflow
```
[1 Capture]  register photo ─► Register Lens ─► confirm amber cells ─► saved   (or form / CSV)
[1b Student] Self-Check (3 Marathi questions, monthly) ─► themes tagged (self-reported content only)
      ▼
[2 Overview] flag queue (ordered by #active flags + persistence, shown openly) · heatmap · fairness strip
      ▼
[3 Student Journey] 6 charts · flag markers + evidence cards · intervention pins · notes
      │   ├─► Perception Gap: student's self-view vs record
      │   ├─► Look-alike Journeys: similar past students, what happened, what helped
      │   └─► Next-Month Target: what would clear each flag
      ▼
[4 Act] log intervention (form or Marathi voice) ◄── suggestions from the Effect Ledger
      ▼
[5 Ask] Ask Avlokan copilot, answers carry receipts
      ▼
[6 Review] Meeting Card (1 page) + fact-checked bilingual six-month Review Pack ─► PDF ─► MENTOR decides
```

### Folder layout
```
Deepentra_VSS/   (https://github.com/inslot2525-ctrl/Deepentra_VSS)
  CLAUDE.md  HANDOFF.md  docs/PLAN.md  docs/ROADMAP.md  .env.example  .gitignore
  backend/                                   (Aditya + Om)
    main.py        both routers already wired; nobody edits it
    db.py · models.py · config.yaml
    routes_core.py (Aditya)  seed.py · flags.py · similarity.py · effects.py · targets.py · fairness.py · eval.py
    ai/routes_ai.py (Om)     ai/gemini.py · register_lens.py · voice.py · tools.py · copilot.py
                             review_pack.py · factcheck.py · selfcheck.py · tone.py
  frontend/                                  (Ayush: Vite + React + TS + Tailwind + Recharts)
    src/mocks/journey_S012.json   hero student mock (matches the Journey contract)
    pages: Overview · Student · Capture · SelfCheck · Ask · Review · Insights
  data/      register_clean.jpg · register_messy.jpg · voice_demo.webm · cache/*.json · eval_report.json
```

**Install**
```bash
pip install fastapi uvicorn sqlmodel pandas numpy pyyaml python-multipart google-genai python-dotenv
npm create vite@latest frontend -- --template react-ts && cd frontend && npm i recharts react-router-dom && npm i -D tailwindcss
```

**.env** (never commit it; commit `.env.example` with the names only)
```
GEMINI_API_KEY=...
GEMINI_API_KEY_BACKUP=...
GEMINI_MODEL=gemini-3.8-flash       # verified: 2.5 models are closed to new keys
GEMINI_LITE=gemini-3.5-flash-lite
DEMO_MODE=0
```

### Data model (SQLite via SQLModel)
| Table | Fields |
|---|---|
| `students` | id, alias, hostel, gender, year, course |
| `avlokan` | student_id, month, academics_pct, class_attendance_pct, yoga_days, earn_learn_hrs, volunteering_count, duty_completion_pct, remark |
| `interventions` | id, student_id, month, type, note, by |
| `notes` | id, student_id, month, text_mr, text_en, source |
| `selfchecks` | id, student_id, month, yoga_self (1–3), studies_self (1–3), hard_thing_mr, hard_thing_en, themes[] |
| `flags` | id, student_id, type, dimension, months[], values[], rule, status, dismiss_reason |
| `ai_cache` | hash, json |

### Endpoints
| Method | Path | Owner |
|---|---|---|
| GET | `/students` · `/students/{id}/journey` · `/flags?status=open` | Aditya |
| POST | `/flags/{id}/dismiss` {reason} · `/interventions` | Aditya |
| GET | `/students/{id}/lookalikes` · `/students/{id}/target` · `/insights/effects` · `/insights/fairness` | Aditya |
| POST/GET | `/selfcheck` · `/students/{id}/gap` | Aditya (storage + gap), Om (theme tagging) |
| POST | `/capture/register` (image) → preview · `/capture/confirm` | Om |
| POST | `/voice` (audio) · `/ask` · `/review/{id}` · `/students/{id}/meeting-card` · `/tone` | Om |

**Journey JSON contract** (agree on it in P1 so Ayush can mock it):
```json
{ "student": {"id":"S012","alias":"Rahul P. (DUMMY)","hostel":"H2","year":"FY","course":"B.Sc"},
  "months": ["Jul","Aug","Sep","Oct","Nov","Dec"],
  "series": {"academics_pct":[72,70,64,58,61,66], "yoga_days":[22,20,9,4,12,19], "...": []},
  "flags": [{"id":"F7","type":"repeated_decline","dimension":"yoga_days","months":["Aug","Sep","Oct"],
             "values":[20,9,4],"rule":"2+ consecutive drops ≥3","status":"open"}],
  "interventions": [{"month":"Oct","type":"yoga_buddy","note":"Paired with S031","by":"Mentor A"}],
  "notes": [{"month":"Oct","text_mr":"...","text_en":"...","source":"voice"}],
  "selfchecks": [{"month":"Oct","yoga_self":3,"studies_self":3,"hard_thing_en":"I miss home","themes":["homesickness"]}],
  "targets": [{"flag_id":"F7","dimension":"yoga_days","month":"Nov","clear_if":">= 12"}] }
```

---

## Part E: Algorithms (non-AI, deterministic)

**Flags** (thresholds live in `config.yaml` and can be tuned per hostel; days and hours are normalised to 0–100 for the rules):
| Flag | Rule |
|---|---|
| repeated_decline | 2 or more consecutive monthly drops, each at least 3 pts (or a 3-month slope below −4 pts/month) |
| sudden_change | \|Δ\| > max(2 × std of the student's own previous deltas, 15 pts) |
| missing_participation | yoga_days < 4, or earn_learn_hrs = 0, or volunteering = 0 for 2 months, or the record is missing |
| improved_after_intervention | mean(2 months after) − mean(2 months before) ≥ 10 pts |

**Next-Month Target (I):** for each open flag, compute the smallest value next month that makes the rule false.
- repeated_decline: a value ≥ last month + 3.
- missing_participation: yoga_days ≥ the threshold, rounded up to a humane goal such as 12.
- Wording: "What would clear this flag", never "the student must".

**Perception Gap (H):** map the student's self-rating (1 = poor, 2 = okay, 3 = good) and the recorded value (tercile within the cohort) onto the same 3-level scale. A gap of 2 or more levels is shown as a conversation starter: "Rahul rates yoga 'good'; the register shows 4/30 days in Oct." Never show it as a verdict.

**Look-alike Journeys (C):**
1. Z-normalise each dimension across the previous cohort.
2. Build the student's vector for months 1..k × 6 dimensions.
3. Take the Euclidean top 5 (DTW is optional).
4. Show the matched dimensions, the outcome in months k+1..6, and the interventions that came before any recovery.

**Effect Ledger (D):** per intervention type, Δ(post-2 − pre-2) for helped students, minus the same Δ for their 3 nearest unhelped look-alikes. Show n and "indicative".

**Fairness (G):** flag rate per hostel, gender, year and course. Highlight any group above 1.5× the overall rate.

---

## Part F: Synthetic data (`seed.py`, `random.seed(42)`)
- **Current cohort:** 60 students × 6 months (Jul–Dec), 4 hostels.
- **Previous cohort:** 120 students, used for look-alikes and the effect ledger.
- Every alias is suffixed "(DUMMY)".
- **Real-data anchoring:** each student's baseline academics %, attendance % and gender come from a distinct real rural student in the UCI Student Performance dataset (`data/external/`, CC BY 4.0). The monthly patterns stay synthetic. See `data/external/README.md`.

| Archetype | Count | Pattern | Label |
|---|---|---|---|
| steady | 20 | noise ±4 | none |
| gradual_decline | 8 | −6/month from month 3 | repeated_decline |
| sudden_drop | 6 | −25 in one month | sudden_change |
| disengaged | 6 | yoga 0–3 days, E&L 0 | missing_participation |
| recovered | 8 | decline → intervention → +12–20 | improved_after_intervention |
| noisy_normal | 12 | ±9 noise | none (tests false alarms) |

- **Previous cohort:** about half the decliners get an intervention (yoga_buddy, mentor_call, study_group, parent_call), with different recovery rates so the ledger shows a contrast.
- **Self-checks:** about 20 students plus the hero. About 6 have a deliberate perception gap. The hard_thing texts are Marathi, e.g. "घरची आठवण येते" (I miss home), "कॉलेजचा अभ्यास कठीण वाटतो" (college studies feel hard), "कामाचे तास जास्त आहेत" (the work hours are too long).
- **Hero S012:** yoga 22→20→9→4→12→19; academics dip one month after yoga; yoga_buddy in Oct; self-check in Oct says yoga 3, studies 3, "घरची आठवण येते".

---

## Part G: Gemini playbook (ready-to-paste)

### G.1 Client with cache (`ai/gemini.py`)
```python
import os, json, hashlib, time
from google import genai
from google.genai import types

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODEL, LITE = os.getenv("GEMINI_MODEL"), os.getenv("GEMINI_LITE")
CACHE = "data/cache"; os.makedirs(CACHE, exist_ok=True)

def call(key_parts, contents, schema=None, model=None, tools=None, system=None):
    h = hashlib.sha256(json.dumps(key_parts, default=str).encode()).hexdigest()[:16]
    path = f"{CACHE}/{h}.json"
    if os.path.exists(path):
        return json.load(open(path, encoding="utf-8"))
    if os.getenv("DEMO_MODE") == "1":
        raise RuntimeError("DEMO_MODE: no cached response")
    cfg = types.GenerateContentConfig(system_instruction=system, tools=tools, temperature=0.2)
    if schema:
        cfg.response_mime_type, cfg.response_schema = "application/json", schema
    for attempt in range(4):
        try:
            r = client.models.generate_content(model=model or MODEL, contents=contents, config=cfg)
            out = r.parsed.model_dump() if schema else {"text": r.text}
            json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False)
            return out
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt * 3)   # 429 backoff
```

### G.2 A · Register Lens
```python
from pydantic import BaseModel
class Cell(BaseModel):
    student_id: str; month: str; field: str; value: float | None
    raw_text: str; confidence: float
class Extraction(BaseModel):
    rows: list[Cell]; unreadable_notes: list[str]

SYSTEM = """You digitise a VSS hostel 'Avlokan' register photo. Headers may be Marathi or English.
Map columns: academics_pct (गुण/Marks %), class_attendance_pct (उपस्थिती), yoga_days (योग),
earn_learn_hrs (कमवा व शिका), volunteering_count (सेवा), duty_completion_pct (काम).
Convert Devanagari digits (०-९) to Arabic numerals. Copy exactly what is written into raw_text.
confidence < 0.7 if handwriting is ambiguous, overwritten or smudged. Never guess a student ID: if unreadable,
value=null and explain in unreadable_notes. Output only the schema."""
img = types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg")
res = call(["lens", hashlib.md5(image_bytes).hexdigest()], [img, "Extract all rows."], schema=Extraction, system=SYSTEM)
```
The backend validates each cell: the range per field, the ID exists, the month is valid. Any failure forces the cell amber, and the grid shows `raw_text` next to `value`.

### G.3 B · Bol voice note
```python
class VoiceNote(BaseModel):
    transcript_mr: str; translation_en: str; dimensions: list[str]
    intervention_type: str | None; month: str | None; action_items: list[str]
SYSTEM = """Transcribe this mentor's voice note (Marathi or mixed) verbatim, translate to English, tag the Avlokan
dimensions it concerns. Analyse CONTENT ONLY: do not infer emotion, tone of voice, personality or mental health.
If no intervention is described, intervention_type = null."""
audio = types.Part.from_bytes(data=audio_bytes, mime_type="audio/webm")
```

### G.4 H · Self-Check theme tagging (Flash-Lite)
```python
class SelfCheckTags(BaseModel):
    hard_thing_en: str
    themes: list[str]   # from: homesickness, finances, academics_difficulty, health, workload, peers, family, other
    needs_human_followup: bool   # true only if the student explicitly asks for help or mentions safety
SYSTEM = """A hostel student wrote what feels hard this month (Marathi or English). Translate to English and tag
themes ONLY from what the student explicitly wrote. Do not infer emotions, mental state or personality.
Do not diagnose. If the student explicitly asks for help or mentions safety, needs_human_followup = true."""
```

### G.5 E · Ask Avlokan with receipts
Read-only Python tools; the google-genai SDK does automatic function calling. **There is no free SQL.** Every tool returns rows with a `ref` field, e.g. `"S012|Oct|yoga_days|4"`.
```python
def filter_students(hostel: str = "", year: str = "", flag_type: str = "") -> list[dict]: ...
def get_trajectory(student_id: str, dimension: str) -> list[dict]: ...
def list_flags(status: str = "open", flag_type: str = "") -> list[dict]: ...
def intervention_effects(intervention_type: str = "") -> list[dict]: ...
def get_selfchecks(student_id: str) -> list[dict]: ...

SYSTEM = """You are Ask Avlokan, an assistant for VSS hostel mentors. Answer in the language of the question.
Use ONLY data returned by tools. After every factual claim append [[ref]] using the exact 'ref' strings from tool
results. Never rank students by a single score, never recommend continuation or discontinuation; the mentor decides.
If data is insufficient, say so."""
```
**Receipt verifier:**
1. Every `[[ref]]` must exist in the tool outputs.
2. Every number in the answer must match a cited value.
3. Anything that fails is shown in red, with the banner "⚠ n claims unverified".

### G.6 F · Fact-checked Review Pack and J · Meeting Card
```python
class Claim(BaseModel):
    student_id: str; dimension: str; month: str; value: float
class Sentence(BaseModel):
    text_en: str; text_mr: str; claims: list[Claim]
class ReviewPack(BaseModel):
    strengths: list[Sentence]; concerns: list[Sentence]; interventions_and_effect: list[Sentence]
    student_voice: list[Sentence]              # from self-checks, quoted, not interpreted
    questions_for_mentor_meeting: list[str]
SYSTEM = """Write a six-month development review for ONE student from the JSON provided. Strengths first.
Every factual sentence must list the exact claims it relies on. No rating, no score, no recommendation on
continuation. Quote the student's own self-check words; do not interpret their feelings. Neutral, respectful."""
```
**`factcheck.py`:** a claim passes if the DB value matches within ±0.5.
- If every claim passes, the sentence gets ✓. If any fails, the sentence is removed and listed under "Removed by fact-check".
- A sentence with no claims is shown as "opinion" in grey.

**Meeting Card (J):** reuses the verified sentences, picking 2 strengths, 2 evidence points and 2 questions. It adds the top look-alike suggestion (from C/D) and the next-month target (from I). Print it as one A4 page.

### G.7 G · Tone Guard (Flash-Lite, stretch)
```python
class ToneCheck(BaseModel):
    flagged: bool; issues: list[str]; suggested_rewrite_en: str; suggested_rewrite_mr: str
SYSTEM = """Review a hostel mentor's note about a student. Flag labelling, judgemental, caste/region/gender-based or
speculative language. Suggest a rewrite that states observable facts (use the data provided) and a next step."""
```

**Call budget:** about 60 live calls across the whole day. Pre-warm the cache for every demo input in P6, and use Flash-Lite for anything text-only.

---

## Part H: Screens (Ayush)
1. **Overview:**
   - KPI chips at the top.
   - Flag queue cards: student, flag-type colour, one-line evidence, "View".
   - Heatmap of students × months, with a dimension selector.
   - Fairness strip.
2. **Student Journey:**
   - Header, then 6 small-multiple charts. Flag dots open their evidence cards; interventions are pins.
   - Right rail, top to bottom:
     1. **Perception Gap** card
     2. **Next-Month Target** chips
     3. **Look-alike Journeys** (sparklines + "what helped")
     4. notes timeline + mic button
3. **Capture:** photo upload → confirm grid (amber cells editable; `raw_text` on hover) → "Save N rows".
4. **Self-Check:** a mobile-sized Marathi form with 3 questions (emoji scale 1–3 + one text box). Keep it simple, as if on a hostel tablet.
5. **Ask:** chat, suggestion chips (Marathi/English), receipt chips, an "unverified" banner.
6. **Review:** English | मराठी columns, ✓ per sentence, a "Removed by fact-check" drawer, a **Meeting Card** tab, Print.
7. **Insights:** effect-ledger bars (with n), fairness table, eval results.

**Palette:** navy `#01368F`. Flag colours: decline `#C63B3B`, sudden `#E07A10`, missing `#6B4BC8`, improved `#1E8E4E`.

---

## Part I: Demo script (3 minutes)
| t | Action | Line |
|---|---|---|
| 0:00 | Title | "VSS mentors review 1,377 students every semester, from paper registers. Most tools give them a risk score. We give them a conversation." |
| 0:15 | Register Lens → confirm amber cell | "It reads Marathi handwriting. Where it's unsure, it asks. It never guesses." |
| 0:40 | Overview → Rahul (DUMMY) → evidence flag | "No score. Evidence: yoga 20 → 9 → 4 days; academics dipped a month later." |
| 1:00 | Perception Gap | "Rahul says yoga is fine and writes 'घरची आठवण येते', 'I miss home'. That gap is where the mentor's conversation starts." |
| 1:20 | Look-alikes + Effect Ledger | "Three past students looked like this. Two recovered after yoga-buddy pairing: +14 vs +3 for similar students." |
| 1:40 | Voice note → intervention logged; Next-Month Target | "Mentors talk; it's logged. The student gets a clear target: 12 yoga days clears this flag." |
| 2:00 | Ask Avlokan in Marathi → click a receipt | "Every sentence has a receipt. Click it and you see the record." |
| 2:25 | Review Pack + Meeting Card | "A bilingual review, machine fact-checked. This sentence was removed. The mentor walks into the meeting with this one page." |
| 2:45 | Proof | "Flag precision X / recall Y; reviewing 20 students took A min instead of B; Register Lens Z% cell accuracy. The mentor decides, always." |

---

## Part J: Proof and evaluation
- **`eval.py`:** precision and recall per flag type against the seeded labels.
- **Time test:** a teammate reviews 20 students with the spreadsheet, then with the app.
- **Register Lens:** cell accuracy on the clean and messy photos; % flagged amber.
- **Fact-check:** claims checked and sentences removed across 5 review packs.
- **Self-Check:** of the seeded gaps, how many were surfaced (should be 6/6, since it's deterministic).

---

## Part K: Risks, fallbacks and judge Q&A
| Risk | Fallback |
|---|---|
| Gemini 429 or outage | Cache + `DEMO_MODE=1`; backup key; recorded video |
| Messy handwriting fails | The confirm grid is the feature; use the clean photo |
| Model name changed | Model is an env var; check at 9:30 |
| Audio format rejected | Record webm via MediaRecorder; fall back to uploading an mp3 |
| Running late | Cut at each gate by the +20 min rule; freeze at 17:00 |

**Judge Q&A (prepare these answers)**
- **"Just a dashboard?"** Show the Register Lens, the receipts, the fact-check, the perception gap and the effect numbers.
- **"Why no ML prediction?"** The guardrail forbids opaque scores. Look-alikes give context without predicting anyone.
- **"Is the student self-check surveillance?"** No. It's voluntary, self-reported and quoted rather than interpreted. There's no emotion or mental-health inference, and it opens a conversation rather than feeding a score.
- **"Bias?"** No score, the mentor decides, the tone guard and the parity table.
- **"Privacy?"** Dummy data for the prototype, an on-premise option, and only anonymised IDs reach the LLM.
- **"How does VSS adopt it?"** The paper registers stay. Photos and Marathi voice mean no new habit. Pilot 1 hostel for 1 term.
- **"What does it cost?"** Open-source stack, and Gemini Flash-Lite costs are negligible at 1,377 students.

---

## Part L: Tonight's checklist (if the rules allow preparation)
- [ ] Create a GitHub repo, add teammates, and commit CLAUDE.md + docs/PLAN.md (this file) + .gitignore + .env.example.
- [ ] Every member: create a Gemini key in AI Studio and test one call.
- [ ] Print an Avlokan register with Marathi headers, fill in 8 rows by hand, and photograph clean and messy versions.
- [ ] Record a 20 s Marathi mentor voice note ("राहुलला योगासाठी मित्रासोबत जोडले…", "Paired Rahul with a friend for yoga…").
- [ ] Install Node, Python 3.11+ and the packages from Part D.
- [ ] Everyone reads Part A (Stages 3–5), Part C (roadmap) and Part I (demo).

## Sources
- VSS: https://samiti.org/en/admission/ · http://swapune.blogspot.com/p/admission.html · https://samiti.org/en/about-us/
- Gemini limits: https://ai.google.dev/gemini-api/docs/rate-limits · https://www.aifreeapi.com/en/posts/gemini-api-free-tier-rate-limits
- Early-warning literature: https://arxiv.org/html/2512.12493 · https://ibl.ai/resources/guides/ai-student-retention · https://www.nature.com/articles/s41598-025-19159-4
