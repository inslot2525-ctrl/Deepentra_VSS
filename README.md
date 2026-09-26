<div align="center">

<img src="frontend/public/vss-logo.jpg" alt="Vidyarthi Sahayyak Samiti" width="96" />

# Avlokan Setu · अवलोकन सेतू

### From Avlokan to support conversation

**Paper registers and Marathi voices → evidence-backed early warnings → a mentor who decides.**<br/>
Built for **Vidyarthi Sahayyak Samiti (VSS), Pune**: about 1,300 rural students across 9 hostels.

[![deepEntra BuildFest 2026](https://img.shields.io/badge/deepEntra%20BuildFest-2026-1d4ed8?style=for-the-badge)](#)
[![Problem HES-01](https://img.shields.io/badge/Problem-HES--01-6b4bc8?style=for-the-badge)](#)
[![Team FORT](https://img.shields.io/badge/Team-FORT-0f172a?style=for-the-badge)](#-team-fort)

![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React%2019-20232a?style=flat-square&logo=react&logoColor=61DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-3178c6?style=flat-square&logo=typescript&logoColor=white)
![Tailwind](https://img.shields.io/badge/Tailwind%20v4-0ea5e9?style=flat-square&logo=tailwindcss&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003b57?style=flat-square&logo=sqlite&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-guarded%20by%20code-8e75b2?style=flat-square&logo=googlegemini&logoColor=white)
![Marathi](https://img.shields.io/badge/भाषा-मराठी%20%2B%20English-e07a10?style=flat-square)

<br/>

<img src="docs/screenshots/landing.png" alt="Avlokan Setu landing page" width="92%" />

<br/><br/>

> **No risk scores. No black boxes. No expulsions suggested.**<br/>
> Every flag shows its evidence, every AI sentence is fact-checked by code, and the mentor always decides.

</div>

---

## 🧭 Contents
[The problem](#-the-problem) · [What it does](#-what-it-does-one-students-story) · [Features](#-features) · [How it thinks](#-how-it-thinks-no-magic-just-rules-you-can-read) · [AI you can check](#-ai-you-can-check) · [Proof](#-proof) · [Architecture](#-architecture) · [Quick start](#-quick-start-3-minutes) · [API](#-api-at-a-glance) · [Guardrails](#-guardrails) · [Docs](#-docs) · [Team](#-team-fort)

---

## 🔥 The problem

Every semester, VSS mentors decide whether a student keeps their hostel place. The evidence is the **Avlokan**, a monthly paper register of academics, attendance, yoga, Earn & Learn, volunteering, hostel duty and conduct. Grade cards accumulate over six months, and then comes the **re-interview**.

| Today | Why it hurts |
|---|---|
| 📄 Six months of paper, compared by hand | Hours of collation at every review |
| ⏰ A slow slide is noticed at the interview | By then it's a crisis, not a conversation |
| 🎯 Typical "AI" tools give a **risk score** | Explains nothing, labels a teenager, and the brief forbids it |
| 🤐 The student is observed, never heard | Homesickness, money and health stay invisible |

**Avlokan Setu keeps the paper, keeps the mentor in charge, and adds the evidence.**

---

## 🎬 What it does: one student's story

Meet **Rahul P. (S012, dummy)**. His story is the demo.

```text
 Jul   Aug   Sep   Oct   Nov   Dec
 22 → 20 →  9 →  4 → 12 → 19   yoga days
            ▲     ▲     ▲
            │     │     └─ 🎯 target "12 days in Nov" met → concerns RESOLVED on the Nov grade card
            │     └─ 🤝 mentor pairs him with a yoga buddy
            └─ 🚩 repeated decline + sudden drop, with evidence
```

1. **🚩 Flagged with evidence:** *"Yoga days fell 3 months in a row: 22 → 20 → 9 → 4 (Jul–Oct)"*. There's no score.
2. **💬 His own voice:** he rates yoga "good" but the register says 4/30, and he wrote **"घरची आठवण येते"** *(I miss home)*. That gap becomes a conversation starter.
3. **👥 Look-alike journeys:** 5 past students fell the same way; 2 recovered. It's context, not a prediction.
4. **🎯 Next-month target:** "12 yoga days in November would clear this flag". He did 12.
5. **🗓️ Monthly grade cards:** Sep: 2 new concerns → Oct: active → **Nov: resolved**.
6. **📋 Six-month review:** VSS criteria, each OK / Watch / Concern → advisory **"Continue with support plan"**.
7. **🧑‍🏫 The mentor decides** and writes the report. The suggestion shown is stored beside it.

<div align="center">
<img src="docs/screenshots/journey.png" alt="Student journey" width="92%" />
</div>

---

## ✨ Features

<table>
<tr>
<td width="50%" valign="top">

### 🧱 Deterministic core (no AI)
- **🚩 Evidence flags:** repeated decline, sudden drop, missing participation, conduct concern, improved after help
- **🗓️ Monthly grade cards:** flags re-computed *as of* each month: **active → resolved**
- **📋 Six-month review:** VSS criteria plus an advisory suggestion from a rule written on screen
- **🧑‍🏫 Mentor decision:** continue / with conditions / not continue; a **written report is required**
- **👥 Look-alike journeys:** similar past students, what happened next, what helped
- **📈 Intervention effect ledger:** helped vs similar unhelped students, with *n* shown
- **🎯 Next-month targets:** "what would clear this flag", written as a goal, never an order
- **💬 Perception gap:** the student's self-view vs the register
- **⚖️ Fairness audit:** flag rates by hostel, gender, year, course

</td>
<td width="50%" valign="top">

### 🤖 AI, verified by code (Gemini)
- **📸 Register Lens:** photo of a handwritten Marathi register → rows; unsure cells glow **amber** for the mentor to confirm (CSV upload too, no AI)
- **🎙️ Bol:** a Marathi voice note → transcript + translation + a suggested intervention
- **🧾 Ask Avlokan:** Marathi/English Q&A over read-only tools; every claim has a **clickable receipt**
- **✅ Fact-checked review pack:** a bilingual draft; **code checks every number** and removes what fails
- **🗒️ Meeting card:** a one-page brief (strengths first, questions to ask), printable
- **🏷️ Self-check tagging:** themes from what the student *wrote*, never emotion inference
- **🛡️ Tone Guard:** catches judgemental mentor notes and suggests factual wording

</td>
</tr>
</table>

<div align="center">
<img src="docs/screenshots/grade-card.png" alt="Monthly grade card" width="49%" />
<img src="docs/screenshots/review.png" alt="Six-month review" width="49%" />
<img src="docs/screenshots/reviews.png" alt="Review queue" width="49%" />
<img src="docs/screenshots/self-check.png" alt="Student self-check" width="49%" />
</div>

---

## 🧠 How it thinks: no magic, just rules you can read

Every area is put on a 0–100 scale (yoga days ÷ 30, Earn & Learn hours ÷ 40, volunteering ÷ 8; percentages as they are). The flags store and display the **raw** register values. Thresholds live in [`backend/config.yaml`](backend/config.yaml).

| Flag | Fires when | Rahul |
|---|---|---|
| 🔴 **Repeated decline** | ≥ 2 consecutive monthly drops, each ≥ 3 pts, total ≥ 15 pts | yoga 73 → 67 → 30 → 13 pts ✔ |
| 🟠 **Sudden drop** | one drop > max(18 pts, 2 × *the student's own* usual variation) | 20 → 9 days = 37 pts ✔ |
| 🟣 **Missing participation** | yoga < 4 days · 0 Earn & Learn hours · no volunteering for 2 months · missing record | – |
| 🩷 **Conduct concern** | ≥ 2 incidents in a month, or incidents in ≥ 2 months (a one-off **never** flags) | – |
| 🟢 **Improved after help** | 2-month average after an intervention ≥ 2-month average before + 10 pts | +30 pts after yoga buddy ✔ |

**Six-month suggestion rule (advisory, printed on screen):**
`any Concern → Discuss at interview` · `Watch + support in place, or 2+ Watch → Continue with support plan` · `else → Continue`.
The strongest output is *"Discuss at interview"*. **It never suggests expulsion.**

➡️ Every formula, worked with Rahul's real numbers: [`docs/TECH_EXPLAINED.md`](docs/TECH_EXPLAINED.md)

---

## 🔍 AI you can check

```mermaid
flowchart LR
    Q[Mentor asks in Marathi] --> G[Gemini + read-only tools]
    G -->|answer + receipts<br/>S012 · Oct · yoga_days · 4| V{Code verifies<br/>every receipt and number}
    V -->|✔| A[Answer with clickable receipts]
    V -->|✘| R[Shown in red: unverified]
    P[Review pack draft] --> F{Fact-check<br/>vs register ±0.5}
    F -->|✔| K[Kept with a tick]
    F -->|✘| X[Removed and listed]
```

- **Receipts, not vibes:** each Ask Avlokan claim cites a record like `S012 | Oct | yoga_days | 4`, and code checks that it came from a real lookup.
- **Fact-check:** in a 5-student run, 41 sentences were written and **1 was removed** (the model said 98% hostel duty; the record said 97).
- **Content only:** no emotion, voice-tone or personality inference, ever.
- **Resilient:** one Gemini entry point with a hash cache, retries, model fallback and an offline `DEMO_MODE`.

---

## 📊 Proof

Measured on **4 independently generated cohorts** (60 students each) with planted patterns ([`data/proof.md`](data/proof.md), `python eval.py --robustness`):

| Flag | Precision | Recall |
|---|:---:|:---:|
| Repeated decline | 0.75 – 0.94 | 0.94 – 1.00 |
| Sudden drop | 0.86 – 1.00 | 1.00 |
| Missing participation | 0.86 – 1.00 | 1.00 |
| Conduct concern | 1.00 | 0.83 – 1.00 |
| Improved after help | 1.00 | 1.00 |

**Only 2–5 of 32** students with normal ups and downs were flagged. Perception gap: **6/6** planted gaps surfaced, 0/14 false.

> 🧪 **Honest caveat:** real Avlokan records are private, and the brief requires dummy data. The data is synthetic, **anchored to 187 real rural students** from the [UCI Student Performance dataset](https://archive.ics.uci.edu/dataset/320/student+performance) (CC BY 4.0) for academic and attendance levels. These numbers show the rules work as designed, not real-world accuracy; that's what a pilot is for. Likewise, the effect ledger demonstrates the **method**, not a finding.

---

## 🏗️ Architecture

```mermaid
flowchart TB
    subgraph Input["📥 Input: no new habits"]
        P[📸 Register photo]:::ai
        C[📄 CSV upload]
        V[🎙️ Marathi voice note]:::ai
        S[💬 Student self-check]
    end
    subgraph Core["🧱 Deterministic core (FastAPI + SQLite)"]
        FL[flags.py<br/>5 evidence rules]
        GC[review.py<br/>grade cards · six-month review]
        SIM[similarity.py · effects.py<br/>look-alikes · ledger]
        TG[targets.py · perception.py · fairness.py]
    end
    subgraph AI["🤖 Guarded AI (ai/gemini.py: cache · retry · fallback · DEMO_MODE)"]
        ASK[Ask Avlokan + receipts]:::ai
        RP[Review pack + fact-check]:::ai
    end
    UI[🖥️ React dashboard<br/>Vite · Tailwind · Recharts]
    M[🧑‍🏫 Mentor decides + writes report]
    Input --> Core --> UI
    Core <--> AI --> UI
    UI --> M
    classDef ai fill:#eef4ff,stroke:#1d4ed8,color:#1e40af
```

```text
Deepentra_VSS/
├── backend/                FastAPI app
│   ├── main.py             app + routers (loads .env explicitly)
│   ├── models.py · db.py   SQLite tables (students, avlokan, flags, interventions, notes, self-checks, decisions)
│   ├── seed.py             synthetic cohorts anchored to UCI data · hero S012
│   ├── flags.py            the 5 evidence rules          ← config.yaml
│   ├── review.py           grade cards · six-month review · mentor decision
│   ├── similarity.py       look-alike journeys
│   ├── effects.py          intervention effect ledger
│   ├── targets.py · perception.py · fairness.py
│   ├── eval.py             precision/recall + robustness proof
│   ├── demo_check.py       walks the demo story end to end
│   └── ai/                 gemini.py · register_lens · voice · copilot/tools · review_pack · factcheck · selfcheck · tone
├── frontend/               React 19 + TS + Tailwind v4 + Recharts (Pulse-style dashboard)
├── data/                   dataset/ (CSV export) · external/ (UCI) · proof.md · timing_test/
└── docs/                   JUDGE_FAQ · TECH_FAQ · TECH_EXPLAINED · TOOLS_AND_DATA_PIPELINE · PLAN
```

---

## 🚀 Quick start (3 minutes)

**Needs:** Python 3.11+, Node 20+, and a Gemini API key for the AI features (the core runs without one).

```bash
git clone https://github.com/inslot2525-ctrl/Deepentra_VSS && cd Deepentra_VSS

# 1. secrets (never committed)
cp .env.example .env          # then put your key after GEMINI_API_KEY=

# 2. backend → http://localhost:8000/docs
cd backend
pip install -r requirements.txt
python seed.py                # 60 + 120 dummy students, hero S012
uvicorn main:app --port 8000

# 3. frontend → http://localhost:5173   (new terminal)
cd frontend
npm install && npm run dev
```

**Check the demo end to end:** `cd backend && python demo_check.py` → `Core: ALL PASS`.
**Offline demo:** `python -m ai.prewarm`, set `DEMO_MODE=1` in `.env`, then restart the backend.

---

## 🔌 API at a glance

| | Endpoint | What |
|---|---|---|
| 👤 | `GET /students` · `GET /students/{id}/journey` | cohort list · a student's full journey |
| 🚩 | `GET /flags` · `POST /flags/{id}/dismiss` | evidence queue · dismiss **with a reason** |
| 🗓️ | `GET /students/{id}/grade-card?month=Oct` | cumulative card; flags active/resolved as of that month |
| 📋 | `GET /students/{id}/review` · `GET /reviews` | six-month criteria + advisory suggestion · queue |
| 🧑‍🏫 | `POST /students/{id}/decision` | mentor's decision + required report |
| 👥 | `GET /students/{id}/lookalikes` · `GET /insights/effects` | look-alikes · effect ledger |
| 🎯 | `GET /students/{id}/target` · `GET /students/{id}/gap` · `POST /selfcheck` | targets · perception gap · self-check |
| ⚖️ | `GET /insights/fairness` · `/insights/trends` · `/insights/eval` | fairness · cohort trend · accuracy |
| 🤖 | `POST /capture/register` · `/capture/csv` · `/capture/confirm` | Register Lens (photo / CSV) → confirm |
| 🤖 | `POST /voice` · `POST /ask` · `POST /review/{id}` · `GET /students/{id}/meeting-card` · `POST /tone` | voice · Ask · review pack · meeting card · tone |

Interactive docs: **http://localhost:8000/docs**

---

## 🛡️ Guardrails

| ❌ We never | ✅ Instead |
|---|---|
| Reduce a student to one score | Evidence flags with rule, months and values |
| Decide or suggest expulsion | Advisory suggestion; the **mentor decides and writes the report** |
| Let AI numbers go unchecked | Receipts + code fact-check; failures removed or shown in red |
| Infer emotions, tone or mental health | Quote the student's own words; tag only what they wrote |
| Use real student data | Dummy data (`(DUMMY)` in every name); can run on VSS's own machine |
| Hide flag dismissals | A dismissal requires a reason, and it's kept |

---

## 📚 Docs

| Doc | For |
|---|---|
| [`docs/JUDGE_FAQ.md`](docs/JUDGE_FAQ.md) | Product, ethics, impact: the questions judges ask |
| [`docs/TECH_FAQ.md`](docs/TECH_FAQ.md) | Architecture, AI verification, reliability |
| [`docs/TECH_EXPLAINED.md`](docs/TECH_EXPLAINED.md) | Every formula, worked with Rahul's numbers |
| [`docs/TOOLS_AND_DATA_PIPELINE.md`](docs/TOOLS_AND_DATA_PIPELINE.md) | Which library does what, photo → database |
| [`data/dataset/`](data/dataset/) | The full dummy dataset as CSV |
| [`docs/PLAN.md`](docs/PLAN.md) | Ideation, roadmap and the original build plan |

---

## 👥 Team FORT

| | | |
|---|---|---|
| **Aditya Chimurkar** | Core backend & analytics | flags, grade cards, six-month review, look-alikes, effect ledger, eval, frontend |
| **Om Soma** | AI backend | Gemini client, Register Lens, Bol voice notes, Ask Avlokan, fact-checked review pack, Tone Guard |
| **Ayush Agnihotri** | Frontend | UI polish and usability testing |

Built at **deepEntra BuildFest 2026** · Vidyarthi Sahayyak Samiti, Pune · Problem **HES-01**.
With thanks to the VSS member whose explanation of the monthly grade card and six-month re-interview shaped the review cycle.

<div align="center">
<br/>

**We don't score students. We help mentors support them.**

<sub>Dummy data only · Advisory, never a decision · Data credit: Cortez & Silva (2008), UCI Student Performance, CC BY 4.0</sub>

</div>
