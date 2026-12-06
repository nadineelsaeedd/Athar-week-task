# Build It with Copilot, Then Critique It: Lab Submission Checker

Nadine Yousry Elsaeed · Week 4

## Part 1: The module

### Specification
Written before any code; rules 8 to 12 were added after testing (marked v2). Also in SPEC.md.

#### In two sentences
The module reads a CSV of programming-lab submissions and a CSV of lab deadlines, and decides for each student and lab whether the work was on time, late or rejected. It applies the course late penalty to the autograder score and writes one report row per student per lab.

#### Context
In the CS labs I teach, students submit code to the LMS and an autograder gives a score out of 100. Late work loses marks by the day. Today a TA checks timestamps by hand, which is slow and inconsistent between sections. All data used here is made up; student codes such as `S001` are not real people.

#### Inputs
1. **`submissions.csv`** with the columns:
   - `submission_id`: text, unique per row
   - `student_code`: anonymised code, e.g. `S001`
   - `lab`: e.g. `Lab1`
   - `submitted_at`: local time as `YYYY-MM-DD HH:MM` (no time zone)
   - `score`: autograder score from 0 to 100; may have decimals; may be blank
2. **`deadlines.csv`** with the columns `lab` and `deadline` (same time format).

Values may have spaces around them (e.g. `" 77 "`); spaces are ignored.

#### Rules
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

#### Outputs
1. **`report.csv`**, one row per student per lab, sorted by `lab`, then `student_code`, with the columns:
   `student_code, lab, submitted_at, days_late, raw_score, final_score, status`
   - `status` is one of `on_time`, `late`, `rejected`, `missing_score`, `invalid_score`, `unknown_lab`
   - `days_late` is 0 when on time; `days_late` and `final_score` are blank for the three problem statuses
2. A summary printed to the screen: how many rows have each status.

#### Functions (the interface the tests use)
- `load_deadlines(path) -> dict[str, datetime]`
- `check_submissions(submissions_path, deadlines) -> list[dict]`: each dict has the output columns as keys. `days_late` and `final_score` are `int` or `None`; `raw_score` is `float` or `None`; `submitted_at` is the text from the file with spaces removed.
- `write_report(rows, path) -> None`
- Command line: `python lab_checker.py submissions.csv deadlines.csv report.csv`

#### Edge cases (at least one required; all are in `data/` and the tests)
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

#### Out of scope
Time zones, students who never submitted, and extensions for individual students.
(v1 also listed malformed timestamps here; see v2 below.)

#### v2 additions (after testing Copilot's first draft)
Testing the first draft with real-world inputs showed cases this spec did not define. These rules were added afterwards:
8. **Files saved from Excel:** CSV files that start with a byte-order mark (Excel's "CSV UTF-8") must be read correctly.
9. **Missing cells:** a row with a cell missing entirely (not just blank) is treated like a blank cell, so a missing score gives `missing_score`.
10. **Bad timestamp:** a `submitted_at` that does not match `YYYY-MM-DD HH:MM` gives the status `invalid_timestamp` for that row (no `days_late` or `final_score`); all other rows are still processed. Such a row never replaces a valid submission when picking the latest one.
11. **Same-minute ties:** if two submissions by a student for a lab have the same `submitted_at`, the one lower down in the file counts.
12. **Duplicate deadline:** if a lab appears more than once in `deadlines.csv`, `load_deadlines` stops with a `ValueError` whose message names the lab, because guessing which deadline is right could penalise students wrongly.

### How I built it
I wrote the specification and 19 tests from it before asking Copilot for code. I opened the project folder in VS Code (1.149.0, macOS) with GitHub Copilot Chat and sent one chat prompt (PROMPTS.md, prompt 1). Copilot answered with the whole 136-line module, which I saved unchanged as `copilot_first_draft.py`. I then tested it, found five problems, and sent Copilot one fix prompt per problem in Agent mode (prompts 2 to 6). That makes six chat prompts in total, all logged with the result of each in PROMPTS.md. I kept the tests file closed so Copilot could not copy the expected answers. SPEC.md was in the open folder, though, and the code uses details that appear only there, so Copilot most likely read it as context.

## Part 2: The critique

### 3. What Copilot got right
Evidence: all **19 of 19** spec tests passed on the first draft, unchanged (`test_run_1.txt`).

- **The tricky rules were right on the first try.**
  - An on-time submission is `<= 0` seconds after the deadline, so a submission exactly at the deadline counts as on time.
  - Days late use `math.ceil(seconds / 86400)`, so 1 minute late is 1 day and exactly 72 h late is still "late", not rejected.
  - Tests S002 to S007 cover these cases.
- **Rounding was right, for a reason that's easy to miss.**
  - Copilot used `Decimal` with `ROUND_HALF_UP`, not Python's built-in `round()`. `round(58.5)` gives 58, because Python rounds halves to the nearest even number. The spec needs 59.
  - Doing the sum in `Decimal` also avoids floating-point error. With floats, a score of 85 that is 3 days late gives `85 * (1 - 0.1 * 3) = 59.49999999999999`, which rounds to 59 instead of 60. I checked this in Python.
  - Tests S004 (58.5 → 59) and S001-Lab2 (91.5 → 92) cover this.
- **"Latest submission counts" was done properly.**
  - The code compares timestamps instead of taking the last row in the file or the best score.
  - In test S008, the later submission is listed first and the earlier one has the higher score (92), and the result is still 63.
- **Problem rows are handled for the cases in the spec.**
  - A blank score, a score of 105 and a lab missing from the deadlines each get the right status, with no crash.
  - The code also rejects `nan` and `inf` scores with `is_finite()`, which the spec didn't mention.
- **The output is clean and readable.**
  - The report CSV writes blank cells, not the text "None". The rows are sorted, and the summary lists every status.
  - The code is short, has docstrings and uses only the standard library, as asked.

### 4. What Copilot got wrong
The spec tests only check the cases I thought of in advance. To go further, I ran `probe_edge_cases.py` with inputs that real department files contain (`probe_run_1.txt`).

**Problem 1: a deadlines file saved from Excel crashes the program** (unstated assumption)
- **Copilot's code:** `open(path, newline="", encoding="utf-8")` in `load_deadlines`, followed by `row["lab"]`.
- **Input that showed it:** `deadlines.csv` saved from Excel as "CSV UTF-8". Excel adds an invisible byte-order mark (BOM) to the start of the file.
- **What happened:** `KeyError: 'lab'`. With `"utf-8"`, the BOM stays attached to the first column name, which becomes `"﻿lab"`.
- **How I found it:** a probe that writes the file with the 3 BOM bytes in front. Excel is how staff in my department usually make these files.
- **Category:** unstated assumption (the file never comes from Excel). The code looks right, but it fails on the most common real input.

**Problem 2: a row with a missing cell crashes the whole run, against the spec** (looks right but wrong)
- **Copilot's code:** `row["score"].strip()`
- **Input that showed it:** `2,S002,Lab1,2026-11-20 22:00`, a row with no trailing comma, so the score cell is missing rather than blank.
- **What happened:** `AttributeError: 'NoneType' object has no attribute 'strip'`. Python's csv module gives `None` for a missing cell and `""` for a blank one.
- **Why it matters:** SPEC.md rule 7 says a missing score is reported as `missing_score` and the program does not crash. Copilot handled the blank-cell case that the tests check, but not the missing-cell case.
- **How I found it:** a probe with one short row.
- **Category:** looks right but wrong. `if not score_text` appears to handle missing scores, but the crash happens one line earlier.

**Problem 3: one mistyped date stops the whole report** (unstated assumption)
- **Copilot's code:** `datetime.strptime(submitted_text, DATE_FORMAT)`, run on every row with no error handling.
- **Input that showed it:** one row dated `20/11/2026 22:00` among good rows.
- **What happened:** `ValueError`. No report at all is produced for anyone in the course.
- **How I found it:** a probe that mixes a good row with one bad one.
- **Category:** unstated assumption (every timestamp is valid). My spec put malformed dates out of scope. Even so, one bad row should not cost the whole section its report.

**Problem 4: two submissions in the same minute: the wrong one may count, with no warning** (unstated assumption)
- **Copilot's code:** `if key not in latest or submitted_at > latest[key][0]:`. Because of the strict `>`, when two timestamps are equal, the row that comes first in the file wins.
- **Input that showed it:** S001 submits a score of 40 and then a score of 95, both at `2026-11-20 22:00`. The report gives 40.
- **Why it matters:** the LMS records times to the minute, so quick resubmissions really happen. The student's last attempt is probably the second row.
- **How I found it:** a probe, then reading the comparison line.
- **Category:** unstated assumption. My spec didn't cover ties either, so this is a gap in both.

**Problem 5: a lab listed twice in deadlines.csv: the last line wins, with no warning** (unstated assumption)
- **Copilot's code:** `deadlines[lab] = ...` overwrites any earlier value.
- **Input that showed it:** Lab1 extended to 22 Nov on the first line, and the original 20 Nov deadline left on a later line. The student was penalised 1 day even though the extension should have applied.
- **How I found it:** a probe.
- **Category:** unstated assumption (each lab appears once).

**Smaller point: unfriendly errors.** A mistyped file name on the command line prints a full Python traceback that ends in `FileNotFoundError`, instead of a one-line message a TA would understand.

### 5. What I had to change
Before asking for fixes, I made two changes of my own:
- **Spec v2:** I wrote down what *should* happen in the cases my first spec didn't cover (rules 8 to 12).
- **New tests:** I added one test per problem (`tests/test_v2_real_world_inputs.py`).

I checked every new test both ways: it failed on Copilot's first draft and passed on a correct version. I then had Copilot make each fix from a separate prompt. After every fix, I re-ran **all** the tests, to show the fix worked and broke nothing else, and reviewed the diff.

| # | Change | Why | How I checked it works |
|---|---|---|---|
| 1 | Read both CSVs with `encoding="utf-8-sig"` instead of `"utf-8"` (made by Copilot from a symptom-only prompt, PROMPTS.md #2). The report is still written as plain UTF-8. | Problem 1: Excel's byte-order mark broke the first column name | New tests `test_problem1_excel_bom_*` pass; all 19 original tests still pass; report header checked to have no BOM (`test_write_report_columns`). `test_run_fix1.txt` |
| 2 | Treat a missing score cell (`None`) as blank: `(row["score"] or "").strip()` (Copilot, PROMPTS.md #3). **Only partly right:** Copilot fixed the exact example in my prompt, not the general rule. A row missing its time cell (`2,S002,Lab1`) still crashed with the same error. | Problem 2: `None` from a missing cell crashed `.strip()` | `test_problem2_missing_score_cell` passes, 22/26 (`test_run_fix2.txt`). A new probe of a shorter row still crashed (`probe_run_fix2.txt`), so I added `test_problem2_missing_time_cell` and carried it into fix 3. |
| 3 | Parse each date inside `try/except`. A missing or badly formatted `submitted_at` gives `invalid_timestamp` for that row only, and every cell is read with `row.get(...) or ""` (Copilot, PROMPTS.md #4). This time I pointed Copilot to the spec rules instead of one example, and it fixed the general case, including the leftover from fix 2. It also added a round-trip check, so `2026-11-20 9:05` is rejected as not `HH:MM`. That matches the spec, but it may be stricter than a real LMS export needs. | Problem 3 (and the rest of problem 2): one bad row stopped the whole report | Both problem 3 tests and `test_problem2_missing_time_cell` pass, 25/27 (`test_run_fix3.txt`). Probes: one-digit hour, bad date with blank score, and bad row before a valid one (`probe_run_fix3.txt`). |
| 4 | `submitted_at > latest[key][0]` became `>=`, so on a same-minute tie the row lower in the file counts (Copilot, PROMPTS.md #5). The whole bug was one character that looked perfectly reasonable. | Problem 4: a tie kept the first row in the file | `test_problem4_same_minute_later_row_counts` passes (95, not 40), and all earlier tests still pass: 26/27 (`test_run_fix4.txt`). |
| 5 | `load_deadlines` now raises `ValueError("Duplicate deadline for lab 'Lab1'")` when a lab appears twice (Copilot, PROMPTS.md #6). | Problem 5: a duplicate silently overwrote the deadline, and an extension could be lost | `test_problem5_duplicate_deadline_is_an_error` passes; **all 27 tests pass** (`test_run_final.txt`). Re-running the original probes gives no crashes, the right answer for the tie, and a clear error for the duplicate (`probe_run_final.txt`). The real command still produces the correct report. |

**Not changed:** a mistyped file name, and a duplicate deadline on the command line, still show a full Python traceback. The last line of the traceback is clear, so I left this as a known limitation rather than add more code.

### Reflection
_Draft: rewrite in your own words._

- **The first draft was impressive.** Copilot's code passed all 19 tests I had written in advance, including the two rules I expected it to get wrong: rounding halves up, and "exactly 72 hours is still late". If I had only run my own tests, I would have shipped it.
- **Every problem was outside the tests, in real-world input.** These were Excel files, short rows, mistyped dates, same-minute resubmissions and a duplicated deadline. None of them is exotic in a department. All five were assumptions the code made without saying so, and two of them (ties and duplicates) were gaps in my own spec as well.
- **How I asked mattered.**
  - When my prompt showed one example (prompt 3), Copilot fixed exactly that example and missed the general case.
  - When my prompt pointed it to the rule in the spec (prompt 4), it fixed the general case and even added a stricter check.
  - Copilot's fixes were small and accurate once the problem was stated clearly. The hard part, finding the problems and deciding what the right behaviour is, was mine.
- **What I would keep doing:**
  - write the spec and tests before generating code;
  - test with messy, realistic files, not just the clean examples;
  - review every diff;
  - never trust a single passing test run.

For a tool that changes students' marks, a person must still own the rules and the checking.
