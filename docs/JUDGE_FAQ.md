# Judge FAQ: product, impact and ethics

Likely judge questions for **Avlokan Setu** (HES-01, VSS Student Development Early-Warning System), with a short answer to
say out loud, what to **show** on screen, and the honest caveat where there is one. Technical questions are in
[TECH_FAQ.md](TECH_FAQ.md).

> **One-line pitch:** "VSS mentors review about 1,300 students from paper registers. Most tools give them a risk score. We turn
> the register and the mentor's Marathi voice into evidence, and the mentor decides."

---

## 1. The problem and the idea

**Q: What problem are you solving, in one sentence?**
Mentors at VSS keep a monthly paper *Avlokan* register and must decide every six months whether a student keeps their
hostel place. Slow declines are spotted late, collating the register takes hours, and nobody remembers what was already
tried. We turn that register into evidence the mentor can act on early.

**Q: Who is the user?**
The hostel mentor / warden first. The student is the second user (Student Self-Check), and VSS management the third
(Insights: what interventions help, fairness across hostels).

**Q: Isn't this just a dashboard?**
No. **Show:**
- Register Lens: a photo of the paper register becomes data;
- an evidence flag with its rule, months and values;
- Ask Avlokan answering in Marathi with clickable receipts;
- the Review Pack with a sentence removed by the fact-check;
- the Perception Gap between the student's self-view and the record.

A dashboard assumes the data is already digital and in English; ours starts from paper and Marathi.

**Q: What's different from other early-warning systems?**
Most take LMS/login data, run an ML model and show a red/amber/green **risk score**. We deliberately don't. What we do:
- read paper and Marathi voice;
- show evidence, not a score;
- give the student a voice;
- learn which interventions help;
- make every AI claim carry a receipt that code checks.

We haven't seen that combination in the products and papers we checked (we say "we haven't seen it", not "nobody has").

**Q: Why did you name it Avlokan Setu?**
*Avlokan* is VSS's own word for the monthly observation; *Setu* means bridge: from the register to a support conversation.

---

## 2. "Why no risk score / prediction?"

**Q: Why don't you predict dropout? Wouldn't that be more useful?**
The HES-01 brief forbids a single score, and for good reason:
- a score labels a teenager, is hard to explain, and invites decisions without looking at the evidence;
- a flag that says "yoga 20 → 9 → 4 days, Aug–Oct, rule: 2+ consecutive drops ≥ 3" can be checked by the mentor in seconds and talked about with the student.

**Show:** ask Avlokan "Who is most likely to drop out?": it declines and offers the evidence flags instead.

**Q: Then how do you help a mentor prioritise about 1,300 students?**
The flag queue is ordered by the number of active flags and how long they've persisted, and that ordering is shown
openly. The Six-month Review Queue puts "Discuss at interview" first. Both are transparent ordering, not a hidden score.

**Q: Look-alike Journeys: isn't that a prediction in disguise?**
No. It shows *past* VSS students whose journey looked similar, what happened to them, and what help they got. The
screen says "context, not a prediction about this student". For Rahul, 2 of 5 look-alikes recovered: that's context the
mentor weighs, not a forecast.

**Q: Does the app decide who stays in the hostel?**
**Never.** The Six-month Review shows VSS's criteria (Attendance, Conduct, Academics, Participation, Monthly records),
each OK / Watch / Concern with evidence, and an **advisory** suggestion:
- Continue;
- Continue with support plan;
- Discuss at interview.

It never suggests expulsion. The mentor records the decision with a **required written report**. If the mentor
disagrees with the suggestion, that's stored as an audit trail.

---

## 3. Trust in the AI

**Q: LLMs hallucinate. Why should a mentor trust the AI's text?**
Because code, not the model, has the last word:
- **Review Pack:** each sentence lists the numbers it relies on, and code checks every one against the database (±0.5). Any failure → the sentence is removed and shown in a "Removed by fact-check" drawer with the reason.
- **Ask Avlokan:** every claim cites a receipt such as `S012|Oct|yoga_days|4`. Code checks that the receipt came from a real database lookup and that every number matches; otherwise the sentence is flagged, with the banner "n claims unverified: check before relying on them".

**Show:** correct Rahul's Oct yoga from 4 to 5 in Register Lens, reopen the Review: the sentences citing "4" are removed with "yoga_days in Oct is 5, not 4".

**Q: How often does the fact-check catch something?**
On a final 5-student run, 41 sentences: 34 verified, 2 quotes, 4 opinion, and 1 removed (the model wrote 98% hostel duty; the record says 97).

In early prompt versions it removed up to 24 of 39 sentences:
- numbers written as words;
- Marathi translation numbers not matching the English;
- invented thresholds like "above 90".

We fixed the prompt each time and never loosened the checker.

**Q: What if the model writes a wrong number in the Marathi text only?**
Caught: the Marathi sentence must contain exactly the same numbers as the English. Numbers written as Marathi words are
rejected because they can't be checked.

**Q: Could the AI invent something the student said?**
Quotes are checked: any text in quotation marks must be the student's or mentor's recorded words, or the sentence is removed.

---

## 4. The student's side, privacy and ethics

**Q: Isn't the Student Self-Check surveillance?**
No:
- it's voluntary and self-reported (3 questions in Marathi: yoga and studies on a 1–3 scale, plus "what feels hard");
- we **quote** the student's words, never interpret them;
- there's no emotion or mental-health inference;
- it opens a conversation; it doesn't feed a score.

**Show:** the Perception Gap card: "Rahul rates yoga 'good'; the register shows 4/30 days in Oct. Worth asking how
yoga feels to them." plus "घरची आठवण येते" ("I miss home").

**Q: What if a student writes something serious, like asking for help or reporting a threat?**
Explicit words ("please help", "मदत हवी", threat, harassment, unsafe…) always set **needs human follow-up**. The AI can
add a follow-up but can never remove one. We tag only what the student wrote; we don't diagnose.

**Q: Do you analyse the mentor's tone of voice or the student's emotions?**
No. Voice notes are analysed for **content only** (what was said), never tone, emotion or personality. That's a
guardrail in the brief and in our prompts.

**Q: Where does student data go? Privacy?**
- The prototype uses **dummy data only**: every student alias ends with "(DUMMY)".
- Only the student **ID**, never the name, is sent to the AI.
- The Gemini free tier may use data to improve Google's products, which is why we use dummy data now. A real deployment would use a paid/enterprise Gemini tier (no training on customer data) or a self-hosted model.
- The deterministic core (flags, grade cards, reviews, look-alikes) needs no AI at all.

**Q: Could the system be biased against some group?**
We check it:
- **Fairness audit** (Insights): flag rates by hostel, gender, year and course; any group above 1.5× the overall rate is highlighted. On current data no group is.
- It audits the *rules*, not the students.
- **Tone Guard** flags judgemental or stereotyped mentor notes ("lazy", "गावाकडची मुले अशीच असतात", "girls are weak in maths") and suggests a factual rewrite, which is itself fact-checked. *It's built in the API (`POST /tone`) but has no screen yet: demo it from http://localhost:8000/docs if asked.*
- There's no score to be biased, and the mentor decides.

---

## 5. Evidence that it works

**Q: How accurate are your flags?**
Across 4 independently generated cohorts:
- decline flags caught **94–100%** of planted declines, and **75–94%** of decline flags were correct;
- sudden-change, missing-participation and improvement flags were 86–100% precise with 100% recall;
- conduct flags were 100% precise;
- only **2–5 of 32** students with normal ups and downs were flagged.

**Honest caveat:** the data is synthetic and the patterns were planted, so this shows the rules work as designed, not
real-world accuracy.

**Q: Is your data real?**
Real VSS records are private and the brief requires dummy data, so the data is synthetic but **anchored**:
- academic and attendance baselines come from 187 real rural students in the UCI Student Performance dataset (CC BY 4.0);
- the VSS-specific patterns (yoga, Earn & Learn, duty) are simulated.

The demo voice note is AI-generated (ElevenLabs) Marathi, not a real mentor.

**Q: "Yoga buddy: +17 pts vs −8 pts": is that a real finding?**
No, and we say so. On synthetic data the Effect Ledger recovers the recovery odds we planted. What we're demonstrating
is the **method**: VSS can learn what works from its own records, compared with similar students who got no help,
with n shown and the result labelled "indicative".

**Q: How much time does it save?**
There's a timing-test kit (the same 20 students reviewed with a spreadsheet vs the app). *Quote a number only if the
team has actually run it; otherwise say "we built the test; results will come from the pilot."*

---

## 6. Adoption, cost and scale

**Q: How would VSS actually adopt this?**
There's no new habit:
- the paper register stays; a mentor photographs it;
- mentors speak notes in Marathi instead of typing;
- the Meeting Card prints on one page.

Pilot: one hostel for one term, then compare review time and how early declines are spotted.

**Q: What if the handwriting is messy or the register layout differs?**
Register Lens reads **any** table layout. It maps columns it recognises (Marathi or English headers, even one column per
month), shows the rest as "not in dataset", and marks anything unsure in amber for the mentor to confirm. Nothing is
saved without the mentor's confirmation, and a bare number like "1" is never assumed to be student S001.

**Q: What does it cost to run?**
- The stack is open source (FastAPI, SQLite, React).
- AI uses Gemini Flash-Lite, the cheapest tier, for almost everything; only voice transcription uses Flash, because verbatim Marathi accuracy matters there.
- Answers are cached, so repeated views cost nothing.
- The core (flags, grade cards, reviews) runs with no AI cost at all.

**Q: Can it work offline / with bad internet?**
The deterministic core is local. The AI features have a cache and a `DEMO_MODE` that serves pre-computed answers with
no network, and even cached answers are re-checked against the live database.

**Q: Will it scale to about 1,300 students?**
Yes. The rules are simple arithmetic over 6 months × 6 fields per student, and AI calls happen only when a mentor opens a
review, asks a question or uploads a register.

---

## 7. Tough / curveball questions

**Q: What's the weakest part of your project?**
- The evaluation is on synthetic data.
- The Effect Ledger numbers are planted.
- We haven't tested with real mentors yet.

We designed for that: every claim shows its evidence, so errors are visible rather than hidden, and the pilot is the next step.

**Q: What if the AI service goes down during use?**
It falls back from Flash to Flash-Lite automatically, uses short timeouts, and serves cached answers. The core
(flags, grade cards, reviews, look-alikes) doesn't depend on AI at all.

**Q: What would you build next?**
1. A pilot with one VSS hostel.
2. Real handwriting evaluation (cell accuracy on real registers).
3. Parent-facing Marathi summaries.
4. An on-premise model option.

**Q: How did your team split the work?**
- Aditya: core backend and analytics, then the frontend;
- Om: the AI backend (Register Lens, voice, Ask Avlokan, Review Pack + fact-check, Tone Guard, offline demo);
- Ayush: the frontend.

We coordinated through one repo with a shared `CLAUDE.md` and `HANDOFF.md`.

**Q: Did you use AI to build it?**
Yes: we used Claude Code as a pair programmer. The design decisions and guardrails are ours, and every AI feature is
backed by deterministic checks we can explain line by line.
