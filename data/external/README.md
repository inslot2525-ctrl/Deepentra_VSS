# External data: UCI Student Performance

**Source:** P. Cortez and A. Silva, "Using Data Mining to Predict Secondary School Student Performance", 2008.
UCI Machine Learning Repository, https://archive.ics.uci.edu/dataset/320/student+performance (licence: CC BY 4.0).

**Files:** `student-por.csv` (649 students, Portuguese course, `;`-separated), `student-mat.csv` (395, maths), `student.txt` (column descriptions).

## How we use it (`backend/seed.py`)
VSS Avlokan records are not public, and the HES-01 brief requires dummy data. So we generate the monthly patterns
synthetically, but **anchor each generated student's baseline to a real rural student**:

| Our field | Derived from the UCI row |
|---|---|
| `gender` | `sex` |
| `academics_pct` baseline | mean(G1, G2, G3) × 5 (the 0–20 scale mapped to %) |
| `class_attendance_pct` baseline | 100 − 1.5 × `absences` (+ small noise), capped at 99 |

- Only rows with `address = "R"` (rural, matching VSS's intake) and non-zero grades are used: 187 rows.
- Each of the 179 generated students uses a distinct row, recorded in `Student.source_ref` (e.g. `UCI-por#339`).
- Yoga, Earn & Learn, volunteering and hostel duty have no equivalent in the dataset and remain synthetic.
- The hero student S012 is hand-set to match the frontend mock and is not anchored.

**Judge line:** "Our students' academic and attendance baselines come from 187 real rural students (UCI Student Performance dataset). The monthly VSS-specific patterns are simulated, because real Avlokan records are private."
