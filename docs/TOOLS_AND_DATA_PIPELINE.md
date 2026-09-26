# Tools used, and how data is collected, validated and cleaned

Part 1 lists every tool in Avlokan Setu and why we chose it. Part 2 answers the judges' data questions: *How is the
data collected? What happens when a register photo or a CSV sheet is uploaded? How is it validated and cleaned?*
Formulas are in [TECH_EXPLAINED.md](TECH_EXPLAINED.md); short answers are in [TECH_FAQ.md](TECH_FAQ.md).

---

# Part 1: Tools used

## 1.1 Backend (Python)

| Tool | What we use it for | Why this one |
|---|---|---|
| **Python 3.11+** | All server-side logic | The team knows it; great for data work |
| **FastAPI** | The REST API (about 30 endpoints), request validation, auto-generated API docs at `/docs` | Fast to build, typed, and gives interactive docs for free |
| **Uvicorn** | The server that runs FastAPI | Standard ASGI server for FastAPI |
| **SQLModel** (SQLAlchemy + Pydantic) | Database tables as Python classes (`models.py`) | One class is both the table and the validation model |
| **SQLite** | The database (one file, `backend/avlokan.db`) | Zero setup; enough for about 1,300 students × 6 months. Moving to Postgres is a connection-string change |
| **Pydantic** | Typed schemas, including the JSON schemas Gemini must answer in | The AI can't return free-form text where we need structured data |
| **PyYAML** | Reads `config.yaml` (all flag thresholds) | Thresholds are tunable per hostel without code changes |
| **python-multipart** | Receives uploaded files (photos, CSV, audio) | Required by FastAPI for file uploads |
| **python-dotenv** | Loads the API key and model names from `.env` | Secrets stay out of the code and out of git |
| **`csv`, `statistics`, `hashlib`, `re`** (Python standard library) | CSV parsing, means and standard deviations, cache keys, text checks | No heavy dependencies needed for the maths |

> **Is pandas used? No.** `pandas` and `numpy` are listed in `requirements.txt` from the original plan, but **no code
> imports them**. All data processing (CSV parsing, cleaning, validation, flag maths) uses the Python standard library,
> with Pydantic/SQLModel for typed records. Why: the data is small (about 8k monthly rows), every rule is simple
> row-by-row arithmetic, and plain Python keeps each step readable and easy to explain line by line.

**Which library does which processing step:**

| Step | Photo upload | CSV upload |
|---|---|---|
| Receive the file | FastAPI `UploadFile` (python-multipart) | same |
| Read the table | **Gemini vision** (`google-genai`) → JSON forced into a **Pydantic** schema (`TableRead`) | Python **`csv`** (`csv.Sniffer` detects the delimiter) + `bytes.decode` (UTF-8 / cp1252) |
| Map columns | Gemini's suggestion, checked against the allowed fields + **`re`** synonym patterns | **`re`** + exact-name lookup (no AI) |
| Clean values | **`re`** (first number in the text) + `str.translate` (Devanagari → Arabic digits) | same |
| Validate | plain Python rules in `register_lens.validate()` (range, type, duplicates, student, month) | same function |
| Store | **SQLModel** → SQLite, after the mentor confirms | same |
| Analyse (flags etc.) | **`statistics`** (mean, population std-dev), plain arithmetic | same |

## 1.2 AI

| Tool | Used for | Notes |
|---|---|---|
| **Google Gemini API** (`google-genai` SDK) | Reading register photos, transcribing Marathi voice, writing reviews, answering questions, tagging self-checks, tone review | Multimodal (image + audio), function calling, JSON-schema output |
| `gemini-3.5-flash-lite` | Almost everything: Ask, Review Pack, self-check tags, Tone Guard, and the fallback | Fastest and cheapest (≈ 2–5 s) |
| `gemini-3.8-flash` | Voice transcription and register photos | Better Marathi accuracy; a transcript is stored as a record |

All AI calls go through one file, `backend/ai/gemini.py` (cache, retries, fallback, offline mode). Model names are
set in `.env`.

## 1.3 Frontend

| Tool | Used for |
|---|---|
| **React 19** + **TypeScript** | The web app (pages, forms, the confirm grid) with type safety |
| **Vite** | Dev server and build; proxies `/api` to the backend |
| **Tailwind CSS v4** | Styling |
| **Recharts** | Journey charts, sparklines, dashboard trends |
| **React Router** | Page navigation |
| **lucide-react** | Icons |
| **clsx** | Conditional CSS classes |
| **oxlint**, **tsc** | Linting and type-checking |

## 1.4 Data and evaluation

| Tool / dataset | Used for |
|---|---|
| **UCI Student Performance dataset** (Cortez & Silva, 2008; CC BY 4.0) | Real academic and attendance baselines for 187 rural students that anchor our synthetic cohort (`data/external/`) |
| `backend/seed.py` | Generates the dummy dataset (fixed seed, reproducible) |
| `backend/eval.py` | Precision/recall of the flags; `--robustness` over 4 seeds → `data/proof.md` |
| `backend/demo_check.py` | Walks the whole demo story through the API and prints PASS / WARN / FAIL |
| `backend/ai/prewarm.py`, `ai/check_gemini.py` | Pre-computes AI answers for the offline demo; checks the API key and model names |
| **ElevenLabs** | Generated the demo Marathi voice clip (`data/voice_demo.mp3`); an AI voice, not a real person |
| **Pillow** (dev only) | Generating test register images during development |

## 1.5 Collaboration

| Tool | Used for |
|---|---|
| **Git + GitHub** | One shared repo; small commits; `HANDOFF.md` updated at every phase |
| **Claude Code** | AI pair programmer used by team members; the repo's `CLAUDE.md` holds the shared rules and guardrails |

---

# Part 2: How data gets in, and how it's checked

## 2.1 Where the data comes from (collection)

In the prototype, **all student data is dummy**. Real VSS records are private, and the brief requires dummy data.
In real use, data would enter through these five channels, all of which are built:

| # | Channel | Who | Endpoint | AI used? |
|---|---|---|---|---|
| 1 | **Register photo** (paper Avlokan register, any layout) | Mentor | `POST /capture/register` → `POST /capture/confirm` | Yes: Gemini reads the image |
| 2 | **CSV sheet** (for example exported from Excel) | Mentor / office | `POST /capture/csv` → `POST /capture/confirm` | **No**: mapped by column names |
| 3 | **Marathi voice note** | Mentor | `POST /voice` | Yes: transcription |
| 4 | **Student Self-Check form** (3 questions) | Student | `POST /selfcheck` | Yes: theme tags only |
| 5 | **Intervention / decision forms** | Mentor | `POST /interventions`, `POST /students/{id}/decision` | No |

Every monthly record stores its **`source`** (`seed`, `register_lens`, …), so you can always tell where a number came
from.

**The demo dataset** (`backend/seed.py`) has 60 current + 120 previous-cohort students, with 1,078 monthly records.
Academic and attendance baselines come from real rural students (UCI dataset); the monthly VSS patterns are simulated.
A readable export is in `data/dataset/*.csv`.

## 2.2 The key design decision

> **Nothing the machine reads is saved until a mentor confirms it.**
> Uploads (photo or CSV) produce a **preview**. Code checks every cell and marks anything doubtful in **amber**. The
> mentor must click each amber cell to confirm it (or correct it) before **Save** is enabled.

So validation means: **code finds the problems, and a human resolves them**. We never silently "fix" a number.

## 2.3 Register photo upload, step by step

File: `backend/ai/register_lens.py`.

```
Photo ──► 1. Read (Gemini) ──► 2. Map columns ──► 3. Match students ──► 4. Find the month
      ──► 5. Validate each cell ──► 6. Preview (amber cells) ──► 7. Mentor confirms ──► 8. Save + recompute flags
```

1. **Read.** Gemini (a vision model) returns the **whole table verbatim**: every header and every cell exactly as written, each with a confidence (0–1). It also suggests which dataset field each column is. The answer must fit a fixed JSON schema.
2. **Map columns.** The suggested mapping is accepted only if it's one of our fields:
   - the 6 dimensions (academics, attendance, yoga, Earn & Learn, volunteering, hostel duty);
   - conduct incidents and conduct note;
   - student ID, student name, month.
   Marathi and English header synonyms are a backup (योग → yoga, कमवा व शिका → Earn & Learn…). Any other column (phone, room no., email) is kept as **"not in dataset"**: shown, never saved.
3. **Match students** against the database:
   - by **ID** (`S012`, `s-12`, `स१२` all become `S012`; `P051` stays a previous-cohort ID);
   - or by **name** (first name + surname initial).
   - A bare number like "1" is **never** assumed to be S001.
   - A written name that matches nobody overrides the ID.
   - If ID and name point to different students, the row is blocked.
   - Unknown students are shown greyed out and not saved.
4. **Find the month**, in this order:
   1. a month column (Oct, October, ऑक्टोबर, or 10);
   2. the column itself (for example "Yoga Oct" in wide layouts);
   3. the table title;
   4. the month the mentor chose on screen.
   With no month, the row isn't saveable.
5. **Validate each cell** (next section).
6. **Preview:** the grid shows found fields, amber cells (hover to see the reason and what was written), and greyed extra columns.
7. **Mentor confirms:** they click or correct every amber cell and every amber student. Only then is Save enabled.
8. **Save** (`/capture/confirm`) re-checks each row (known student, valid month), writes it with `source = register_lens`, and **recomputes that student's flags** immediately.

## 2.4 CSV sheet upload, step by step

Files: `backend/ai/register_lens.py` (`parse_csv`, `map_headers`, `read_csv`) and the `/capture/csv` endpoint. **No AI**
is involved, because typed data has no reading uncertainty.

```
CSV ──► 1. Decode + detect format ──► 2. Clean rows ──► 3. Map columns by name ──► then the SAME steps 3–8 as photos
```

1. **Decode and detect the format.**
   - **Encoding:** UTF-8 (including the invisible marker Excel adds); if that fails, Windows-1252, with a warning that Marathi text may be damaged ("save as CSV UTF-8").
   - **Delimiter:** detected automatically (comma, semicolon, tab or `|`), so European-style `;` files and TSVs work.
2. **Clean the rows.**
   - Blank lines are dropped.
   - The first row is the header.
   - Rows with too many or too few cells are padded or trimmed, and the number of such rows is reported.
   - Whitespace is trimmed.
   - At most 5,000 rows are read per upload (reported if cut).
3. **Map columns by name (deterministic)**, in priority order:
   1. **exact field names** (`yoga_days`, `student_id`, `month`, …);
   2. the app's own labels ("Yoga days", "Academics %", …);
   3. Marathi/English synonyms (योग, गुण, उपस्थिती, …).
   - Exact matches win, so a file with both `id` (a row number) and `student_id` maps the right one.
   - A month word in a header ("Yoga Oct") makes it a wide-layout column. Only whole words count: "Decline notes" is not December.
   - Unmatched columns become "not in dataset".
4. From here it's **identical to the photo path**: student matching, month, cell validation, preview, confirmation, save and flag recompute. Every cell has confidence 1.0, so amber comes only from real data problems.

**Tested on:**

| File | Result |
|---|---|
| Our own export (`data/dataset/avlokan.csv`, 1,078 rows) | All rows matched; extra columns (`id`, `remark`, `source`) flagged |
| The timing-test register (`data/timing_test/register_20.csv`) | 119 rows matched by ID and name |
| A messy Marathi file (`;`-separated, Devanagari digits, a blank line, a duplicate row, a bad value) | Every problem caught (listed below) |

**Excel files:** save as **CSV UTF-8** first (File → Save As). `.xlsx` is rejected with that instruction.

## 2.5 Validation rules (the same for photos and CSV)

Each numeric cell is checked in this order. **Any failure marks the cell amber**, with the reason shown to the mentor:

| Check | Rule | Example caught |
|---|---|---|
| Empty | the cell has no text | a blank yoga cell |
| Not a number | no number can be found in the text | "abc" |
| Out of range | outside 0 … max. Max: % → 100, yoga → 31 days, Earn & Learn → 40 h, volunteering → 8, conduct → 31 | yoga = 45 |
| Low confidence (photos) | Gemini's confidence < 0.7 (smudged, overwritten, ambiguous) | a smudged "4" or "9" |
| Conflict | the same student + month + field appears twice with **different** values | Rahul Oct yoga "४" in one row, "5" in another |

Each row is also checked:

| Check | Rule |
|---|---|
| Student exists | by ID or name, as in 2.3 step 3; otherwise shown, not saved |
| ID/name agree | if both are given and point to different students → blocked |
| Month known | Jul–Dec from a column, header, title or the mentor's choice; otherwise not saved |

On save, the server **re-validates** (unknown student or month → rejected with a list of errors), so a modified
request can't bypass the preview.

## 2.6 Cleaning: what we normalise, and what we deliberately don't

**Automatically cleaned** (safe, lossless conversions):

| Cleaning step | Example |
|---|---|
| Devanagari digits → Arabic digits | ४ → 4, ६२ → 62 |
| Units and symbols stripped when reading the number | "62%" → 62, "18 hrs" → 18 |
| Student ID formats normalised | `s-12`, `S 12`, `स१२` → `S012`; `P051` / `प५१` → `P051` |
| Month formats normalised | "October", "oct", "ऑक्टोबर", "10" → `Oct` |
| Names matched with or without "(DUMMY)" and punctuation | "Komal C. (DUMMY)" = "Komal C." |
| Whitespace trimmed; blank lines dropped; ragged rows padded | |
| Blank or identical repeated values ignored | a duplicate row with the same value doesn't raise a conflict |
| Encoding / delimiter detection | UTF-8 or cp1252; `,` `;` tab `\|` |

**Deliberately NOT done automatically** (these would hide problems or invent data):

| We don't… | Instead… | Why |
|---|---|---|
| Fill in (impute) missing values | leave them empty; a missing month raises a *missing record* flag | a guessed number could create or hide a flag |
| Clip or "fix" out-of-range values | mark amber for the mentor | 45 yoga days is an error to check, not a value to cap |
| Pick one value when duplicates conflict | mark amber, showing both values | only the mentor knows which is right |
| Guess a student from a bare number | require an S/P prefix or a matching name | saving data to the wrong student is the worst error |
| Save unknown columns | show them as "not in dataset" | we only store fields the model understands |

## 2.7 After saving: how data is processed for analysis

1. **Normalisation for the rules:** each value becomes 0–100 points (yoga ÷ 30, Earn & Learn ÷ 40, volunteering ÷ 8, % as is). The raw value is still what the mentor sees.
2. **Flags are recomputed** for the students whose data changed: repeated decline, sudden change, missing participation, conduct concern, improvement.
3. Grade cards, targets, the six-month review, the perception gap, look-alikes, the effect ledger and the fairness audit all read the updated records live.
4. The AI's cached answers are keyed on a fingerprint of the data, so reviews and answers **regenerate** after an edit, and are always **re-checked against the live database**.

## 2.8 The other channels

| Channel | Validation / cleaning |
|---|---|
| **Voice note** (`/voice`) | Audio → Marathi transcript + English translation (Gemini, content only, no emotion analysis). Spoken numbers are compared with the register (matches / differs). The spoken name must match the selected student, or nothing is saved. Only the text is stored, never the audio. Re-uploading the same clip doesn't duplicate the note. |
| **Self-Check** (`/selfcheck`) | Ratings must be 1, 2 or 3; the month must be Jul–Dec; the student must exist; one per student per month (a resubmission replaces it). Themes only from a fixed list; explicit help/safety words always trigger a follow-up. |
| **Intervention** (`/interventions`) | Student must exist; month Jul–Dec; type ∈ {yoga buddy, mentor call, study group, parent call, other}. Flags are recomputed afterwards. |
| **Mentor decision** | Decision ∈ {continue, continue with conditions, not continue}; a **written report of at least 20 characters is required**; conditions are required for "continue with conditions"; the suggestion shown is stored (audit trail). |

## 2.9 Likely judge questions: short answers

**"How do you ensure data quality?"**
Code validates every cell (type, range, duplicates, student, month), and a mentor must confirm every doubtful cell
before anything is saved. The server re-validates on save.

**"What if the OCR/AI misreads a number?"**
The cell is amber if the model's confidence is under 0.7 or the value is out of range, and the grid shows exactly
what was written next to what was read. Plus, every AI-written sentence later is fact-checked against the saved record.

**"How do you handle missing data?"**
We don't impute. A missing month raises a *missing record* flag, and the rules skip empty values, so no guessed
number ever drives a flag.

**"Can you import data VSS already has in Excel?"**
Yes: save as CSV and upload. Columns are matched by name, in English or Marathi, in any order, long or wide
layout. It goes through the same validation and confirmation.

**"What about duplicates?"**
The same student and month twice with the same value: kept once. With different values: marked amber showing both,
and the mentor decides.

**"Do you use pandas for cleaning?"**
No. It's plain Python: `csv` to parse, `re` and `str.translate` to clean (digits, IDs, months), and our own
validation function. The same function checks photos and CSVs. The data is small and the rules are simple, so every step is
readable and auditable. See the table in section 1.1.

**"Where is the data stored? Is it secure?"**
A local SQLite database; only the student ID (never the name) is sent to the AI; the API key is in a git-ignored
`.env`. The prototype has no login (a production item), and all data is dummy.
