# Specification: Lab Submission Checker (`lab_checker.py`)

Written before building with Copilot.

## In two sentences
The module reads a CSV of programming-lab submissions and a CSV of lab deadlines, and decides for each student and lab whether the work was on time, late or rejected. It applies the course late penalty to the autograder score and writes one report row per student per lab.

## Context
In the CS labs I teach, students submit code to the LMS and an autograder gives a score out of 100. Late work loses marks by the day. Today a TA checks timestamps by hand, which is slow and inconsistent between sections. All data used here is made up; student codes such as `S001` are not real people.

## Inputs
1. **`submissions.csv`** with the columns:
   - `submission_id`: text, unique per row
   - `student_code`: anonymised code, e.g. `S001`
   - `lab`: e.g. `Lab1`
   - `submitted_at`: local time as `YYYY-MM-DD HH:MM` (no time zone)
   - `score`: autograder score from 0 to 100; may have decimals; may be blank
2. **`deadlines.csv`** with the columns `lab` and `deadline` (same time format).

Values may have spaces around them (e.g. `" 77 "`); spaces are ignored.

## Rules
1. **Which submission counts:** if a student submits the same lab more than once, the submission with the **latest `submitted_at`** counts, whatever its score and wherever it appears in the file.
2. **On time:** `submitted_at` at or before the deadline (exactly at the deadline is on time).
3. **Days late:** every started 24-hour period after the deadline counts as one day. 1 minute late = 1 day; exactly 24 h late = 1 day; 24 h 1 min late = 2 days.
4. **Penalty:** 10% of the score per day late, for up to 3 days: `final = score × (1 − 0.10 × days_late)`.
5. **Rejected:** more than 3 days late (more than 72 h). Final score is 0.
6. **Rounding:** every final score is rounded to a whole number, with halves rounded **up** (58.5 → 59, 91.5 → 92).
7. **Problems in a row** (the counting submission is reported with a status and no final score, and the program does not crash):
   - blank score → `missing_score`
   - score below 0 or above 100, or not a number → `invalid_score`
   - lab not in `deadlines.csv` → `unknown_lab`

## Outputs
1. **`report.csv`**, one row per student per lab, sorted by `lab`, then `student_code`, with the columns:
   `student_code, lab, submitted_at, days_late, raw_score, final_score, status`
   - `status` is one of `on_time`, `late`, `rejected`, `missing_score`, `invalid_score`, `unknown_lab`
   - `days_late` is 0 when on time; `days_late` and `final_score` are blank for the three problem statuses
2. A summary printed to the screen: how many rows have each status.

## Functions (the interface the tests use)
- `load_deadlines(path) -> dict[str, datetime]`
- `check_submissions(submissions_path, deadlines) -> list[dict]`: each dict has the output columns as keys. `days_late` and `final_score` are `int` or `None`; `raw_score` is `float` or `None`; `submitted_at` is the text from the file with spaces removed.
- `write_report(rows, path) -> None`
- Command line: `python lab_checker.py submissions.csv deadlines.csv report.csv`

## Edge cases (at least one required; all are in `data/` and the tests)
| Case | Example | Expected |
|---|---|---|
| Exactly at the deadline | 23:59 on deadline day | `on_time` |
| 1 minute late | 00:00 next day | 1 day late, −10% |
| Exactly 24 h late | 23:59 next day | 1 day late |
| Exactly 72 h late | 3 days later, 23:59 | 3 days late, −30% |
| Just over 72 h | 3 days later + 1 min | `rejected`, 0 |
| Two submissions, later one listed first, earlier one has the higher score | S008 | latest counts |
| Half-way rounding | 65 × 0.9 = 58.5 | 59 |
| Blank score | S009 | `missing_score` |
| Score 105 | S010 | `invalid_score` |
| Lab not in deadlines | Lab3 | `unknown_lab` |
| Spaces around values | `" 77 "` | read as 77 |

## Out of scope
Time zones, students who never submitted, and extensions for individual students.
(v1 also listed malformed timestamps here; see v2 below.)

## v2 additions (after testing Copilot's first draft)
Testing the first draft with real-world inputs showed cases this spec did not define. These rules were added afterwards:
8. **Files saved from Excel:** CSV files that start with a byte-order mark (Excel's "CSV UTF-8") must be read correctly.
9. **Missing cells:** a row with a cell missing entirely (not just blank) is treated like a blank cell, so a missing score gives `missing_score`.
10. **Bad timestamp:** a `submitted_at` that does not match `YYYY-MM-DD HH:MM` gives the status `invalid_timestamp` for that row (no `days_late` or `final_score`); all other rows are still processed. Such a row never replaces a valid submission when picking the latest one.
11. **Same-minute ties:** if two submissions by a student for a lab have the same `submitted_at`, the one lower down in the file counts.
12. **Duplicate deadline:** if a lab appears more than once in `deadlines.csv`, `load_deadlines` stops with a `ValueError` whose message names the lab, because guessing which deadline is right could penalise students wrongly.
