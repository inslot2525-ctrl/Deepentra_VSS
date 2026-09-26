# Avlokan Setu: how it works, with the maths

A presenter's guide to the technical side: every calculation the app does, with the exact formula from the code, a
worked example using the hero student **S012, Rahul P. (DUMMY)**, and the file where it lives.
Short Q&A versions are in [TECH_FAQ.md](TECH_FAQ.md).

**The one idea to keep in mind:** the numbers are computed by **plain, deterministic code** (no machine learning, no
score). The **AI (Gemini)** only reads (photos, voice) and writes (reviews, answers), and **code checks everything the
AI says** against the database before a mentor sees it.

---

## Contents
1. [System overview](#1-system-overview)
2. [The data and normalisation](#2-the-data-and-normalisation)
3. [Evidence flags: the five rules](#3-evidence-flags-the-five-rules)
4. [Flag queue ordering](#4-flag-queue-ordering-no-score)
5. [Next-Month Target](#5-next-month-target)
6. [Monthly grade card: flags as of a month](#6-monthly-grade-card-flags-as-of-a-month)
7. [Six-month review: criteria and advisory suggestion](#7-six-month-review-criteria-and-advisory-suggestion)
8. [Perception Gap](#8-perception-gap)
9. [Look-alike Journeys](#9-look-alike-journeys)
10. [Intervention Effect Ledger](#10-intervention-effect-ledger)
11. [Fairness audit](#11-fairness-audit)
12. [Evaluation: precision and recall](#12-evaluation-precision-and-recall)
13. [How the synthetic data is generated](#13-how-the-synthetic-data-is-generated)
14. [The AI layer and its verification maths](#14-the-ai-layer-and-its-verification-maths)
15. [Reliability: cache, fallback, offline mode](#15-reliability-cache-fallback-offline-mode)
16. [Cheat sheet: all constants](#16-cheat-sheet-all-constants)

---

## 1. System overview

```
 Paper register photo ──► Register Lens (Gemini reads) ──► code validates ──► mentor confirms ──┐
 Mentor voice note ──────► Bol (Gemini transcribes) ────► code checks vs register ──────────────┤
 Student self-check ─────► theme tags (Gemini) ─────────► code filters themes ──────────────────┤
                                                                                                 ▼
                                                                      SQLite database (Avlokan records)
                                                                                                 │
   Deterministic core (no AI):  flags · targets · grade cards · six-month review · perception gap
                                look-alikes · effect ledger · fairness audit · evaluation
                                                                                                 │
   AI on top, always verified:  Ask Avlokan (receipts) · Review Pack (fact-check) · Tone Guard   ▼
                                                                  React frontend ──► mentor decides
```

| Layer | Tech | Files |
|---|---|---|
| API | FastAPI (Python) | `backend/main.py`, `routes_core.py`, `ai/routes_ai.py` |
| Database | SQLite via SQLModel | `backend/models.py`, `db.py` |
| Core maths | plain Python (`statistics`) | `flags.py`, `targets.py`, `review.py`, `perception.py`, `similarity.py`, `effects.py`, `fairness.py`, `eval.py` |
| AI | Google Gemini (`gemini-3.5-flash-lite`; `gemini-3.8-flash` for voice) | `backend/ai/*.py` |
| Frontend | React 19 + TypeScript + Tailwind + Recharts | `frontend/src/` |
| Tunable thresholds | YAML | `backend/config.yaml` |

---

## 2. The data and normalisation

Each student has one **Avlokan record per month** for the six-month cycle **Jul → Dec** (months indexed 0..5).
A record holds six **dimensions** plus conduct:

| Dimension | Unit | Range |
|---|---|---|
| `academics_pct` | % | 0–100 |
| `class_attendance_pct` | % | 0–100 |
| `yoga_days` | days in the month | 0–30 |
| `earn_learn_hrs` | hours | 0–40 |
| `volunteering_count` | activities | 0–8 |
| `duty_completion_pct` | % (hostel duty) | 0–100 |
| `conduct_incidents` | count (kept separate: it's a count, not a level) | 0+ |

### Normalisation to "points" (0–100)
Rules must work the same way for "4 yoga days" and "62% academics", so every value is first converted to **points
on a 0–100 scale** (`flags.norm`):

```
norm(v) = v × 100 / scale
scale:  yoga_days = 30,   earn_learn_hrs = 40,   volunteering_count = 8,   percentages = 100
```

**Example (S012 yoga):** raw days `22, 20, 9, 4, 12, 19` → points `73.3, 66.7, 30.0, 13.3, 40.0, 63.3`.

The rules run on **points**, but every flag stores the **raw** months and values, so the mentor sees "yoga 20 → 9
days", exactly as in the register.

---

## 3. Evidence flags: the five rules

File: `backend/flags.py`; thresholds: `backend/config.yaml`. Every flag has a type, a dimension, the months, the raw
values and a human-readable rule. **No score is ever produced.**

Notation: `x_m` is the normalised value in month m; `Δ_m = x_m − x_(m−1)` is the month-on-month change.

### 3.1 Repeated decline
*"It kept falling, month after month."*

```
Find a run of consecutive months i … j where every step drops by at least 3 points:
        x_(m) − x_(m+1) ≥ 3      for every m in i … j−1
Flag if:   number of drops (j − i) ≥ 2
      and  total fall  x_i − x_j ≥ 15 points
```
If several runs qualify, the longest (then the latest) one is kept. The "total ≥ 15" condition filters out small
month-to-month noise.

**S012 yoga (points 73.3 → 66.7 → 30.0 → 13.3):**
- the drops are 6.7, 36.7 and 16.7, each ≥ 3, so there are 3 consecutive drops (Jul → Oct);
- the total is 73.3 − 13.3 = **60 pts** ≥ 15, so it **flags**.

The rule reads "Yoga days fell 3 months in a row: 22 → 20 → 9 → 4 (Jul–Oct)".

### 3.2 Sudden change
*"A drop far bigger than this student's own usual ups and downs."* The threshold adapts to each student.

```
For each month k (in order), with the student's previous changes D = [Δ_1 … Δ_(k−1)]:
    σ = population standard deviation of D      (σ = 0 if fewer than 2 previous changes)
    threshold = max( 2 × σ ,  18 points )
Flag if the drop  −Δ_k > threshold      (the largest such drop is reported)
```
The σ part means a student who normally swings ±10 needs a bigger drop to flag than a very steady student; the 18-point
floor stops tiny wobbles in very steady students from flagging.

**S012 yoga:**
| Month | Δ (pts) | Previous changes | σ | Threshold | Flag? |
|---|---|---|---|---|---|
| Aug | −6.7 | – | 0 | 18 | no |
| Sep | **−36.7** | [−6.7] (fewer than 2 → σ = 0) | 0 | 18 | **yes (36.7 > 18)** |
| Oct | −16.7 | [−6.7, −36.7] | 15.0 | 30 | no |

Result: "Yoga days dropped 20 → 9 in Sep (37 pts, above this student's usual variation of 18 pts)".

### 3.3 Missing participation
*"Not taking part at all."* It fires when any of these is true:
```
yoga_days < 4                         in any month
earn_learn_hrs = 0                    in any month
volunteering_count = 0                for 2 consecutive months
a month's Avlokan record is missing   (no record at all)
```
S012's lowest yoga is 4, which is not < 4, so this rule doesn't fire.

### 3.4 Conduct concern
*"Repeated or serious recorded conduct issues."* A single one-off incident never flags.
```
Flag if:  incidents recorded in ≥ 2 different months
      or  ≥ 2 incidents in a single month
```

### 3.5 Improved after intervention (a positive flag)
*"Things got better after the mentor did something."*
```
For an intervention in month i, with a window w = 2 months:
    before = mean of x over months i−1, i          (the 2 months up to and including the intervention)
    after  = mean of x over months i+1, i+2        (the 2 months after)
    gain   = after − before
Flag the dimension with the largest gain if  gain ≥ 10 points
```

**S012** (yoga buddy in Oct, i = 3):
- before = mean(Sep 30.0, Oct 13.3) = 21.7;
- after = mean(Nov 40.0, Dec 63.3) = 51.7;
- gain = **+30 pts** ≥ 10, so it flags: "Yoga days improved after 'yoga buddy' in Oct: 9 4 → 12 19 (+30 pts)".

**So S012 has exactly 3 yoga flags:** a repeated decline, a sudden change, and an improvement after the intervention.

### Dismissing a flag
A mentor can dismiss a flag with a reason. When flags are recomputed (for example after a new register photo), a flag
with the same (type, dimension, months) stays dismissed.

---

## 4. Flag queue ordering (no score)

The Dashboard's flag queue is **sorted**, not scored (`routes_core.list_flags`):
```
sort by:  (1) number of open flags the student has   (more first)
          (2) how many months the flag spans          (longer = more persistent, first)
          (3) student ID
```
The ordering rule is visible, and every item shows its evidence. That's why it isn't a hidden risk score.

---

## 5. Next-Month Target

File: `backend/targets.py`. For each open concern flag: *what value next month would clear it*. It's worded as a
goal ("… would clear this flag"), never "the student must".

```
Decline / sudden change:   high = highest value in the flag,  low = latest value
                           goal = ceil( low + 0.5 × (high − low) )        ← recover halfway back
                           for yoga:  goal = min(goal, 12)                 ← humane cap (config)
                           goal = max(goal, ceil(low) + 1)                 ← always at least +1
Missing participation:     yoga → 12 days,   Earn & Learn → 4 hours,   volunteering → 1
Missing record:            "submit the record"
```
Only one target is kept per dimension: the one from the flag that ends latest. If next month's record exists, the
status is `met` or `not met`; otherwise it's `pending`.

**S012 yoga** (decline flag 22 → 20 → 9 → 4):
- goal = ceil(4 + 0.5 × (22 − 4)) = ceil(13) = 13;
- capped at the humane goal: min(13, 12) = **12 days in Nov**;
- actual Nov = 12, so the target is **met**.

---

## 6. Monthly grade card: flags "as of" a month

File: `backend/review.py` (`grade_card`). VSS produces a grade card every month. For month M, flags are recomputed
**using only the data up to M**, so they appear, stay active and clear month by month:
```
state(flag) = positive   if it's an improvement flag
            = resolved   if the latest value ≥ its Next-Month goal (section 5)
            = active     otherwise
changes = new (not on last month's card) · still active · resolved this month
```
**S012:**
- Sep card: 2 new concerns;
- Oct card: still active;
- Nov card: 2 resolved (yoga back to 12, the goal);
- Dec card: the improvement shows as positive.

---

## 7. Six-month review: criteria and advisory suggestion

File: `backend/review.py` (`review_readiness`). At the end of the cycle, each VSS criterion gets **OK / Watch /
Concern** with its evidence. Here "resolved" means the latest value ≥ the flag's goal.

| Criterion | Concern if | Watch if | else |
|---|---|---|---|
| Attendance | mean of the last 3 months < 60%, or an unresolved attendance flag | mean of the last 3 months < 75%, or any attendance flag | OK |
| Conduct | a conduct_concern flag | any incident at all | OK |
| Academics | an unresolved academics flag | any academics flag, or latest < (best − 5) | OK |
| Participation (yoga, Earn & Learn, volunteering, duty) | missing participation in Nov/Dec, or an unresolved decline on these | any such flag | OK |
| Monthly records | 2+ months missing | 1 month missing | OK |

**Advisory suggestion** (the rule is printed on screen):
```
any Concern                                           → "Discuss at interview"
else any Watch with an intervention in place,
     or 2+ Watch                                       → "Continue with support plan"
else                                                   → "Continue"
```
The strongest possible output is "Discuss at interview"; **it never suggests expulsion**.

The mentor then records **continue / continue with conditions / not continue** plus a required written report. The
system stores whether the decision *differs* from the suggestion (an audit trail):

| Suggestion shown | Decisions counted as consistent |
|---|---|
| Continue | continue |
| Continue with support plan | continue, continue with conditions |
| Discuss at interview | any |

**S012:** Attendance OK, Conduct OK, Academics OK, **Participation Watch** (yoga dipped, since recovered), Records OK.
That's 1 Watch with an intervention in place, so the suggestion is **"Continue with support plan"**.

The Review Queue orders students: undecided first, then Discuss → Support plan → Continue.

---

## 8. Perception Gap

File: `backend/perception.py`. The student rates their own month: **1 = poor, 2 = okay, 3 = good** (yoga, studies).
The register is put on the **same 3-level scale relative to hostel peers that month** (terciles):

```
sort the cohort's values for that month: v_0 ≤ v_1 ≤ … ≤ v_(n−1)
lo = v_(⌊n/3⌋),   hi = v_(⌊2n/3⌋)
record level = 1 (lower third) if value < lo
             = 3 (upper third) if value ≥ hi
             = 2 (middle third) otherwise
gap = self rating − record level
|gap| ≥ 2  →  show a conversation starter (never a verdict)
```
- gap ≥ +2: "rates it 'good'; the register shows … Worth asking how it feels to them."
- gap ≤ −2: "… They may be doing better than they think."

**S012 (Oct):** self-rating yoga = 3 ("good"); register 4/30 days is in the lower third, so level 1. Gap = 3 − 1 = **2**, so
the card shows "Rahul rates yoga 'good'; the register shows 4/30 yoga days in Oct (lower third of the hostel)", next to
his own words "घरची आठवण येते" (I miss home).

**Check:** on the seed data, 6/6 planted gaps surface, and 0/14 consistent self-checks are falsely flagged.

---

## 9. Look-alike Journeys

File: `backend/similarity.py`. *"Which past students looked like this one up to now, and what happened next?"* It's
context, not a prediction. The search pool is the 120 previous-cohort students.

**Step 1: the comparison window.** Compare months 0..k, where k = the end of the student's latest open
decline/sudden flag (S012: Oct, k = 3). The **key dimension** is that flag's dimension (S012: yoga).

**Step 2: distance per dimension** (on normalised points; a = this student, b = a past student):
```
shape(a, b) = mean over m in 0..k of  [ (a_m − a_0) − (b_m − b_0) ]²     ← compares the change since July
level(a, b) = mean over m in 0..k of  [  a_m − b_m ]²                     ← compares the absolute level
d(a, b)     = shape + 0.25 × level
```
Shape counts 4× more than level, so "fell from 20 to 4 days" matches other falls even if the other student
started at 26 days.

**Step 3: overall distance** (the key dimension counts double):
```
D = ( Σ_dims d_dim  +  d_key ) / ( number_of_dims + 1 )
```
Sort ascending and take the **top 5**. The distance is used for ordering only and is never shown as a score.

**Step 4: what happened next** on the key dimension (`_outcome`), with x_k the value at the last compared month:
```
if  max(values up to k) − x_k < 10          → "no real dip"
change = mean(values after k) − x_k
change ≥ +10   → "recovered"
change ≤ −10   → "declined further"
otherwise      → "stayed low"
```
**S012:** "5 past students had a similar yoga journey up to Oct; 2 recovered afterwards". Each match also lists the
interventions it received, summed up in "what helped" (counts only, small n stated).

---

## 10. Intervention Effect Ledger

File: `backend/effects.py`. *"When VSS tried X, did it help, compared with similar students who got nothing?"* This
is a small **difference-in-differences with matched controls** on the previous cohort.

```
For each intervention of type T, in month i, for student s:
  key dim   = the dimension s fell most on by month i:   argmax_d ( max(x_d up to i) − x_d,i )
  change(s) = mean(x over the 2 months after i) − mean(x over the 2 months up to i)        [points]

  controls  = students with NO intervention who also dipped ≥ 10 pts on the same dimension by month i,
              sorted by shape distance (section 9, shape term only); take the closest 3

  treated change  = mean of change(s)          over all treated students of type T
  control change  = mean of change(control)    over all their controls
  EFFECT(T)       = treated change − control change
  recovery rates  = share of treated / controls whose outcome is "recovered" (section 9)
```
Rows are sorted by effect. Current headline: **"Yoga buddy: +17 pts on the struggling area vs −8 pts for similar
students who got no intervention (n = 9, indicative)"**.

> **Say this honestly:** in the synthetic data we set each intervention's recovery odds (yoga buddy 0.8, mentor call
> 0.6, study group 0.5, parent call 0.35, none 0.15), so the ledger recovers what we planted. We're demonstrating the
> **method**: with real records, VSS would learn what actually works. We always show n and "indicative".

---

## 11. Fairness audit

File: `backend/fairness.py`. *"Do the rules flag some group much more than others?"* It audits the rules, not the
students.

```
flagged = students with ≥ 1 open CONCERN flag (improvements don't count)
overall rate   = flagged / all students
group rate     = flagged in group / students in group           (per hostel, gender, year, course)
ratio          = group rate / overall rate
HIGHLIGHT if   ratio > 1.5   and   group size ≥ 5               (smaller groups shown, not judged)
```
Current data: 52% flagged overall (the demo cohort is deliberately problem-heavy), and **no group is highlighted**.

---

## 12. Evaluation: precision and recall

File: `backend/eval.py`. The synthetic students have a hidden **archetype** (ground truth, never shown in the app).
For each flag type T:

```
predicted T  = the engine raised at least one T flag for the student
actual T     = the student's archetype should produce T

TP = predicted and actual            FP = predicted but not actual          FN = actual but not predicted
precision = TP / (TP + FP)           "when we flag, how often we're right"
recall    = TP / (TP + FN)           "of the real cases, how many we catch"
```
Expected flags per archetype:

| Archetype | Expected flags |
|---|---|
| gradual_decline | repeated decline |
| sudden_drop | sudden change |
| disengaged | missing participation, conduct |
| recovered | repeated decline + improved |
| steady, noisy_normal | none: "calm" students, used to count false alarms |

A flag that's genuinely true but isn't the archetype's defining signal (for example, a disengaged student's yoga
falling suddenly) is reported separately as "co-occurring", not counted as a false positive.

**Robustness:** `python eval.py --robustness` regenerates the cohort with 4 random seeds (42, 1, 2, 3):

| Flag | Precision | Recall |
|---|---|---|
| repeated decline | 0.75–0.94 | 0.94–1.00 |
| sudden change | 0.86–1.00 | 1.00 |
| missing participation | 0.86–1.00 | 1.00 |
| conduct concern | 1.00 | 0.83–1.00 |
| improved after intervention | 1.00 | 1.00 |

Calm students wrongly flagged: **2–5 of 32**. Caveat: the data is synthetic and the patterns were planted, so this shows
the rules work as designed, not real-world accuracy.

---

## 13. How the synthetic data is generated

File: `backend/seed.py` (fixed seed = 42, so it's reproducible). Real VSS records are private, so we simulate, but we
anchor to real students.

**Cohorts:**
- 60 current students (S001–S060) × 6 months;
- 120 previous-cohort students (P001–P120), used by look-alikes and the ledger;
- 1,078 records in total (2 are deliberately missing).

**Archetype mix (current cohort):**

| steady | noisy_normal | gradual_decline | recovered | sudden_drop | disengaged |
|---|---|---|---|---|---|
| 20 | 12 | 8 | 8 | 6 | 6 |

**Baseline per student:** normal (Gaussian) draws, then anchored to a **real rural student** from the UCI Student
Performance dataset (187 rows with `address = R`, CC BY 4.0):
```
academics %   = mean(G1, G2, G3) × 5                          (UCI grades are 0–20 → %)
attendance %  = min(99, 100 − 1.5 × absences + N(−3, 2))
gender        = UCI sex
yoga ~ N(21, 3) days, Earn & Learn ~ N(22, 4) h, volunteering ~ N(3, 0.8), duty ~ N(92, 3) %   (no UCI equivalent)
```
**Monthly value:**
```
value_m = base + pattern_m(points) × scale / 100          then rounded and clipped to the valid range
noise   = uniform(−3, +3) points each month   (uniform(−9, +9) for noisy_normal)
```
**Patterns** (in points, on one target dimension):
- **gradual_decline:** from Sep, add −7 × (m − 1) (about −7 pts/month);
- **sudden_drop:** from a random month (Sep, Oct or Nov), add −uniform(25, 32);
- **disengaged:** from Sep, yoga 0–3 days and Earn & Learn 0; conduct incidents in 2–3 months;
- **recovered / decliner:** Aug–Oct fall at uniform(9, 20) pts/month with an intervention in Oct. If it recovers, Nov and Dec regain 45–60% and 65–90% of the drop.
- **Recovery odds by intervention:** yoga buddy 0.8, mentor call 0.6, study group 0.5, parent call 0.35, none 0.15.

**Hero S012** is hand-set: yoga `22, 20, 9, 4, 12, 19`; academics `72, 70, 68, 62, 64, 68`.

---

## 14. The AI layer and its verification maths

**Principle: Gemini proposes, code verifies.** All calls go through one function, `backend/ai/gemini.py`.

### 14.1 Common checks (used by several features)
**Number tolerance:**
```
a claimed number n matches a recorded value r   if   |n − r| ≤ 0.5
```
**Allowed numbers in a sentence:** with the claim values C = {c_1 … c_k},
```
allowed = C  ∪  { |c_i − c_j|  for every pair i < j }
```
The pairwise differences let the AI say "fell by 16 days" when it cites 20 and 4. Any other number in the sentence
fails it. Digits in Devanagari (०–९) are converted first, and student IDs (S012, P051) are ignored.

**Guardrail words** (outside quotes, which fail the sentence): score, scores, risk, at-risk, dropout,
drop(s/ped/ping) out, predict…, rating, continuation, expel…, depress…, anxi…, mental, lazy, unmotivated, careless,
attitude.

### 14.2 Review Pack fact-check (`ai/review_pack.py` + `ai/factcheck.py`)
Gemini returns sentences as `{text_en, text_mr, claims[{student_id, dimension, month, value}]}`. For each sentence:

```
1. every claim:   right student, known dimension and month, a record exists,  |value − record| ≤ 0.5
2. every number in text_en AND text_mr  ∈ allowed(claims)                      (section 14.1)
3. sorted(numbers in Marathi) = sorted(numbers in English)                     (catches translation drift)
4. no English number words (two, twenty, fifties…)                             (they can't be checked)
5. every "quoted phrase" is a substring of the student's/mentor's recorded words
6. no guardrail words
status = removed   if any check fails   (shown in "Removed by fact-check" with the reason)
       = verified  if it has claims and all pass
       = quote     if no claims, only verified quotes
       = opinion   if no claims and no numbers
```
The check runs **on every request against the live DB**, even when Gemini's answer is cached.

**Live results:** a 5-student run gave 41 sentences: 34 verified, 2 quote, 4 opinion, and 1 removed ("98% duty in Dec";
the record says 97).

### 14.3 Ask Avlokan receipts (`ai/tools.py` + `ai/copilot.py`)
Gemini can only call 7 **read-only** tools, with no SQL. Every value a tool returns carries a **ref**:
```
ref = "subject | month | field | values"          e.g.  "S012|Oct|yoga_days|4"
                                                        "H2|Oct|yoga_days:n,mean,min,max|13,13.8,0,23"
values(ref) = the numbers in the LAST part only
```
The answer must append `[[ref]]` after each claim. Per sentence:
```
1. every cited ref ∈ refs returned by the tools          (no invented receipts)
2. every number in the sentence ∈ allowed(values of its cited refs)
3. no number words;  no guardrail words
failing sentence → flagged, with the banner "n claims unverified"
```
Before checking, the recorded tool calls are **replayed against the live database**, so a cached answer is verified
against today's data.

Prediction or ranking questions ("who will drop out?") are matched by a pattern and get a fixed bilingual answer
**without calling Gemini**.

### 14.4 Register Lens (`ai/register_lens.py`)
Gemini reads the table verbatim (every header, every cell, a confidence 0–1) and suggests a field per column. Code:
```
column mapping   ∈ {6 dimensions, conduct_incidents, conduct_note, student_id, student_name, month}  else "not in dataset"
                 (+ Marathi/English header synonyms as backup; a duplicate mapping → extra column)
value            = first number in the written text (Devanagari digits converted)
cell is AMBER if confidence < 0.7,  or empty,  or not a number,
              or outside 0..max  (max: % = 100, yoga = 31, Earn & Learn = 40, volunteering = 8, conduct = 31)
student match    by ID (a bare "1" is never assumed to be S001) or by name (first name + surname initial);
                 a written name matching nobody overrides the ID; unmatched → shown, not saveable
month            = month column  →  the column's own month ("Yoga Oct")  →  the title  →  the mentor's choice
```
Nothing is saved until the mentor confirms; then flags are recomputed for those students.

### 14.5 Voice notes (`ai/voice.py`)
Gemini returns the transcript, translation, the numbers spoken per dimension, the name said, and any intervention.
```
record check:  |said − register(month)| ≤ 0.5  → "matches"   else "differs"  (or "no record" / "no month")
name check:    selected student's first name ⊂ name spoken   else → NOT saved unless the mentor confirms
```

### 14.6 Self-Check tags and Tone Guard
- **Self-check themes** must be in the fixed list {homesickness, finances, academics_difficulty, health, workload, peers, family, other}. Explicit help or safety words (EN + MR) force `needs_human_followup = true`; the model can add a follow-up, never remove one.
- **Tone Guard:** a fixed English + Marathi label list (lazy/आळशी, careless/निष्काळजी, "गावाकडची मुले"…) always flags a note. The suggested rewrite goes through the same fact-check as the Review Pack (section 14.2).

---

## 15. Reliability: cache, fallback, offline mode

**Retry and fallback plan** (`gemini.call`):
```
attempt 1: requested model   → attempt 2: requested model   → attempt 3: Flash-Lite   → attempt 4: Flash-Lite (backup key)
retry only on 429 / 5xx / network errors;  a 400/404 (e.g. a retired model name) fails immediately
per-attempt timeout: 15 s text · 45 s voice · 60 s register photo
```
**Cache:**
```
cache key = first 16 hex characters of SHA-256( JSON of the request's key parts )
key parts include a fingerprint of the relevant data  →  editing a record regenerates the answer
```
**Offline demo (`DEMO_MODE=1`):** only cached answers are served, with no network. Every answer is also stored under a
stable "demo key" without the data fingerprint, so demo actions that change data don't cause a cache miss. Cached
answers are still re-verified against the live DB (sections 14.2 and 14.3).

**Measured latency (live):**

| Feature | Time |
|---|---|
| Ask | 2–3 s |
| Review Pack | 3–5 s |
| Tone Guard | ~2 s |
| Self-check | ~1.5 s |
| Voice | ~8 s |
| Register Lens | 8–10 s |

Cached calls are instant.

---

## 16. Cheat sheet: all constants

| What | Value | Where |
|---|---|---|
| Normalisation scales | yoga /30, Earn & Learn /40, volunteering /8, % /100 | `config.yaml` |
| Repeated decline | ≥ 2 consecutive drops, each ≥ 3 pts, total ≥ 15 pts | `config.yaml` |
| Sudden change | drop > max(2σ, 18 pts) | `config.yaml` |
| Missing participation | yoga < 4 · Earn & Learn = 0 · volunteering 0 for 2 months · missing record | `config.yaml` |
| Conduct concern | ≥ 2 months with incidents, or ≥ 2 in one month | `config.yaml` |
| Improvement | 2-month mean after − 2-month mean before ≥ 10 pts | `config.yaml` |
| Target | halfway back: ceil(low + 0.5 × (high − low)); yoga capped at 12 | `targets.py` |
| Review: attendance | OK ≥ 75%, Concern < 60% (mean of the last 3 months) | `config.yaml` |
| Review: academics watch | latest < best − 5 | `review.py` |
| Perception gap | self level − tercile level, shown if \|gap\| ≥ 2 | `perception.py` |
| Look-alikes | d = shape + 0.25 × level; key dimension ×2; top 5; outcome thresholds ±10 pts | `similarity.py` |
| Effect ledger | 2-month windows; 3 controls with dip ≥ 10 pts | `effects.py` |
| Fairness | highlight if ratio > 1.5 and n ≥ 5 | `config.yaml`, `fairness.py` |
| Fact-check tolerance | ±0.5 | `ai/factcheck.py` |
| Register Lens amber | confidence < 0.7 | `ai/register_lens.py` |
| Data | 60 current + 120 previous students, seed 42, 187 UCI rural anchors | `seed.py` |

### Ten-second answers
- **"Is there any ML?"** No trained model. The rules are transparent arithmetic; the AI only reads and writes, and code verifies it.
- **"Why normalise?"** So one rule, "a 3-point drop", means the same for days, hours and percentages.
- **"Why 2σ?"** A drop counts as sudden relative to *this student's* own usual swings, with an 18-point floor for very steady students.
- **"Why is shape weighted over level in look-alikes?"** We care about the *journey* (a fall), not the starting point.
- **"How do you stop hallucinated numbers?"** Every number must equal a database value (±0.5) or a difference of two cited values, in both English and Marathi, or the sentence is removed.
