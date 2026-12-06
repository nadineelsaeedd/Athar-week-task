# Copilot prompt log

Record every prompt **exactly as you typed it**, in order. Add a note on what Copilot did with it.
Copy Copilot's first full answer into `copilot_first_draft.py` before you change anything,
so the critique can show the original code.

Setup used: VS Code 1.149.0 on macOS, GitHub Copilot Chat extension, model shown in the chat picker: not recorded (the default model at the time)
Did Copilot have SPEC.md / the tests open as context? The week 4 folder (with SPEC.md) was open as the workspace; the tests file was closed. The code uses details that are only in SPEC.md (status names, round-half-up, blank cells), so Copilot most likely read SPEC.md from the workspace. The "References" line under the answer was not recorded.

| # | Where (Chat / inline suggestion / Ctrl-I) | Prompt (exact text) | What Copilot produced | Kept / changed / rejected |
|---|---|---|---|---|
| 1 | Chat | Write a Python module lab_checker.py that reads submissions.csv (submission_id, student_code, lab, submitted_at, score) and deadlines.csv (lab, deadline), applies a 10% per day late penalty up to 3 days, rejects later work, and writes report.csv with one row per student per lab. Use only the standard library. Functions: load_deadlines(path), check_submissions(submissions_path, deadlines), write_report(rows, path), plus a command line: python lab_checker.py submissions.csv deadlines.csv report.csv | The full module in one answer (136 lines, saved unchanged as copilot_first_draft.py). It passed all 19 spec tests (test_run_1.txt). The extra probes found 3 crashes and 2 silent wrong answers (probe_run_1.txt). | Kept as the first draft; changes listed in CRITIQUE.md |
| 2 | Chat (Agent/Edit mode) | When I run lab_checker.py with a deadlines.csv that I saved from Excel as "CSV UTF-8", it crashes with KeyError: 'lab'. Fix lab_checker.py so it reads CSV files saved from Excel. Don't change anything else. | Changed `encoding="utf-8"` to `"utf-8-sig"` on the two lines that read CSVs; left the report writing unchanged. | Kept. 21/26 tests pass, problem 1 test passes, no earlier test broken (test_run_fix1.txt) |
| 3 | Chat (Agent/Edit mode) | lab_checker.py crashes with AttributeError: 'NoneType' object has no attribute 'strip' when a row in submissions.csv is missing its last cell, for example: 2,S002,Lab1,2026-11-20 22:00 (no score and no trailing comma). My spec says a missing score must give the status missing_score without crashing. Fix it and don't change anything else. | Changed `row["score"].strip()` to `(row["score"] or "").strip()`. Only the score cell was protected. | Kept, but only partly right: the problem 2 test passes (22/26, test_run_fix2.txt), yet a row missing its time cell (`2,S002,Lab1`) still crashes the same way (probe_run_fix2.txt). Added a test for it. |
| 4 | Chat (Agent/Edit mode) | Two more crashes in lab_checker.py. (1) One row with a date like 20/11/2026 22:00 makes the whole run stop with a ValueError, so nobody gets a report. (2) A row cut off early, like 2,S002,Lab1, still crashes with AttributeError on .strip(). Follow rules 9 and 10 in SPEC.md: a missing cell counts as blank, and a submitted_at that is missing or not in YYYY-MM-DD HH:MM format gives the status invalid_timestamp for that row only, with days_late and final_score empty. A row with a bad timestamp must never replace a valid submission when choosing the latest one. Don't change anything else. | Used `row.get(...) or ""` for every cell, wrapped the date parsing in try/except, added a round-trip check that rejects non-zero-padded times, added the `invalid_timestamp` status, and kept a bad row from replacing a valid one. | Kept. 25/27 tests pass (test_run_fix3.txt); extra probes behave sensibly (probe_run_fix3.txt). |
| 5 | Chat (Agent/Edit mode) | In lab_checker.py, if a student submits the same lab twice with exactly the same submitted_at, the first row in the file counts. For example, S001 submits 40 and then 95, both at 2026-11-20 22:00, and the report shows 40. Follow rule 11 in SPEC.md: on a tie, the row lower down in the file counts. Don't change anything else. | Changed `submitted_at > latest[key][0]` to `>=`, a one-character change. | Kept. 26/27 tests pass (test_run_fix4.txt). |
| 6 | Chat (Agent/Edit mode) | In lab_checker.py, if a lab appears twice in deadlines.csv (for example Lab1 with 2026-11-22 23:59 and again with 2026-11-20 23:59), load_deadlines silently keeps the last one, so an extension can be lost. Follow rule 12 in SPEC.md: load_deadlines must stop with a ValueError whose message names the lab. Don't change anything else. | Added a check in load_deadlines: `if lab in deadlines: raise ValueError(f"Duplicate deadline for lab {lab!r}")`. | Kept. All 27 tests pass (test_run_final.txt); original probes rerun (probe_run_final.txt). |

---

## Suggested opening prompts (use them or write your own, but log what you actually send)

**Prompt 1 (Chat, short, the way you'd ask in real work; keep the tests file CLOSED):**
> Write a Python module lab_checker.py that reads submissions.csv (submission_id, student_code, lab, submitted_at, score) and deadlines.csv (lab, deadline), applies a 10% per day late penalty up to 3 days, rejects later work, and writes report.csv with one row per student per lab. Use only the standard library. Functions: load_deadlines(path), check_submissions(submissions_path, deadlines), write_report(rows, path), plus a command line: python lab_checker.py submissions.csv deadlines.csv report.csv

Then run the tests (`python -m pytest -v`) and save the result. The failures are your critique material.

**Prompt 2 (Chat, give it the full rules):**
> Here is my specification: [paste the Rules and Outputs sections of SPEC.md]. Update lab_checker.py to follow it exactly.

**Prompt 3 and after:** paste one failing test's message and ask Copilot to fix it. Note whether its fix is right,
or whether you had to fix it yourself.

**Also try one inline suggestion:** in an empty function, type only the `def` line and docstring and accept
Copilot's grey suggestion with Tab. Log it as an "inline suggestion" row.
