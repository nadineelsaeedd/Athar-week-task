"""Tests for SPEC.md v2 rules 8-12, added after probing Copilot's first draft.

One test per problem found in CRITIQUE.md Part 4. Each failed on copilot_first_draft.py.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import lab_checker  # noqa: E402

HEADER = "submission_id,student_code,lab,submitted_at,score\n"
DEADLINES = "lab,deadline\nLab1,2026-11-20 23:59\n"


def check(tmp_path, submissions, deadlines=DEADLINES, deadlines_bytes=None):
    s, d = tmp_path / "s.csv", tmp_path / "d.csv"
    s.write_text(submissions)
    if deadlines_bytes is not None:
        d.write_bytes(deadlines_bytes)
    else:
        d.write_text(deadlines)
    rows = lab_checker.check_submissions(s, lab_checker.load_deadlines(d))
    return {r["student_code"]: r for r in rows}


def test_problem1_excel_bom_in_deadlines(tmp_path):        # rule 8
    rows = check(tmp_path, HEADER + "1,S001,Lab1,2026-11-20 22:00,80\n",
                 deadlines_bytes=b"\xef\xbb\xbf" + DEADLINES.encode())
    assert rows["S001"]["status"] == "on_time"


def test_problem1_excel_bom_in_submissions(tmp_path):      # rule 8
    s, d = tmp_path / "s.csv", tmp_path / "d.csv"
    s.write_bytes(b"\xef\xbb\xbf" + (HEADER + "1,S001,Lab1,2026-11-20 22:00,80\n").encode())
    d.write_text(DEADLINES)
    rows = lab_checker.check_submissions(s, lab_checker.load_deadlines(d))
    assert rows[0]["final_score"] == 80


def test_problem2_missing_score_cell(tmp_path):            # rule 9
    rows = check(tmp_path, HEADER + "1,S001,Lab1,2026-11-20 22:00,80\n"
                                    "2,S002,Lab1,2026-11-20 22:00\n")
    assert rows["S002"]["status"] == "missing_score"
    assert rows["S001"]["final_score"] == 80


def test_problem2_missing_time_cell(tmp_path):             # rules 9 + 10
    # Added after fix 2: Copilot guarded only the score cell, so a row cut
    # off earlier still crashed (probe_run_fix2.txt).
    rows = check(tmp_path, HEADER + "1,S001,Lab1,2026-11-20 22:00,80\n"
                                    "2,S002,Lab1\n")
    assert rows["S002"]["status"] == "invalid_timestamp"
    assert rows["S001"]["final_score"] == 80


def test_problem3_bad_timestamp_does_not_stop_report(tmp_path):   # rule 10
    rows = check(tmp_path, HEADER + "1,S001,Lab1,2026-11-20 22:00,80\n"
                                    "2,S002,Lab1,20/11/2026 22:00,90\n")
    assert rows["S001"]["final_score"] == 80
    assert rows["S002"]["status"] == "invalid_timestamp"
    assert rows["S002"]["final_score"] is None
    assert rows["S002"]["days_late"] is None


def test_problem3_bad_timestamp_does_not_replace_valid_one(tmp_path):   # rule 10
    rows = check(tmp_path, HEADER + "1,S001,Lab1,2026-11-20 22:00,80\n"
                                    "2,S001,Lab1,not a date,10\n")
    assert rows["S001"]["final_score"] == 80


def test_problem4_same_minute_later_row_counts(tmp_path):   # rule 11
    rows = check(tmp_path, HEADER + "1,S001,Lab1,2026-11-20 22:00,40\n"
                                    "2,S001,Lab1,2026-11-20 22:00,95\n")
    assert rows["S001"]["final_score"] == 95


def test_problem5_duplicate_deadline_is_an_error(tmp_path):   # rule 12
    d = tmp_path / "d.csv"
    d.write_text("lab,deadline\nLab1,2026-11-22 23:59\nLab1,2026-11-20 23:59\n")
    with pytest.raises(ValueError, match="Lab1"):
        lab_checker.load_deadlines(d)
