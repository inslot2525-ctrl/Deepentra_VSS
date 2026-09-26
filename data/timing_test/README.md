# 20-student timing test (P6 proof)

**The question it answers:** how much faster, and how much more accurately, can a mentor spot the students who need attention with Avlokan Setu than with the register as it is today?

**Regenerate the files:** `cd backend && python timing_test.py`. The set is fixed: 20 students, 10 who need attention (including the hero S012) and 10 calm.

## Rules
- **Tester:** a teammate who has **not** looked at the data or the answer key. Ideally ask someone from another team, or a VSS volunteer.
- Do **not** open `answer_key.csv` until both runs are done.
- To avoid a memory advantage in run B, use a **different tester** for each run if you can. If only one tester is available, do run A first: the spreadsheet is the harder task, so this favours the spreadsheet.

## Run A: today's way (spreadsheet)
1. Open `register_20.csv` in Excel (120 rows: 20 students × 6 months).
2. Task: *"Mark every student who needs a mentor's attention, and write one line saying why."*
3. Start a timer. Stop when the tester says they're done. Record the minutes in `results.csv`.

## Run B: Avlokan Setu
1. Open the app's Overview (the flag queue), filtered to the same 20 students if the UI supports it; otherwise use the full queue and mark only these 20.
2. Same task, same timer.

## Score
Compare each run's list with `answer_key.csv`:
- **correct:** marked, and YES in the key (out of 10)
- **missed:** YES in the key but not marked
- **wrongly marked:** marked, but "no" in the key

## Pitch line (fill in)
> "Finding the students who needed attention took **A minutes** with the spreadsheet (**x/10** found) and **B minutes** with Avlokan Setu (**y/10** found), and every flag showed why."

**Caveat to say out loud:** this uses one tester and synthetic data. It shows the workflow difference; it's not a formal study.
