"""Tests for lab_checker.py, written from SPEC.md BEFORE the code existed.

Run from the week 4 folder:   python -m pytest -v
Each test names the spec rule it checks, so a failure points at a rule.
"""

import csv
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DATA = ROOT / "data"

import lab_checker  # noqa: E402  (the module Copilot helps build)


@pytest.fixture
def rows():
    deadlines = lab_checker.load_deadlines(DATA / "deadlines.csv")
    result = lab_checker.check_submissions(DATA / "submissions.csv", deadlines)
    return {(r["student_code"], r["lab"]): r for r in result}


# (student, lab) -> (days_late, final_score, status), worked out by hand from SPEC.md
EXPECTED = {
    ("S001", "Lab1"): (0, 88, "on_time"),         # before the deadline
    ("S002", "Lab1"): (0, 75, "on_time"),         # Rule 2: exactly at the deadline
    ("S003", "Lab1"): (1, 72, "late"),            # Rule 3: 1 minute late = 1 day
    ("S004", "Lab1"): (1, 59, "late"),            # Rule 3 + 6: exactly 24 h; 58.5 rounds UP
    ("S005", "Lab1"): (2, 72, "late"),            # Rule 3: 24 h 31 min = 2 days
    ("S006", "Lab1"): (3, 70, "late"),            # Rule 4: exactly 72 h is still late, not rejected
    ("S007", "Lab1"): (4, 0, "rejected"),         # Rule 5: just over 72 h
    ("S008", "Lab1"): (1, 63, "late"),            # Rule 1: latest counts (not the 92, not the last row)
    ("S009", "Lab1"): (None, None, "missing_score"),
    ("S010", "Lab1"): (None, None, "invalid_score"),
    ("S011", "Lab3"): (None, None, "unknown_lab"),
    ("S001", "Lab2"): (0, 92, "on_time"),         # Rule 6: 91.5 rounds UP
    ("S012", "Lab2"): (1, 69, "late"),            # spaces around values are ignored
}


def test_load_deadlines_returns_datetimes():
    deadlines = lab_checker.load_deadlines(DATA / "deadlines.csv")
    assert deadlines == {
        "Lab1": datetime(2026, 11, 20, 23, 59),
        "Lab2": datetime(2026, 11, 27, 23, 59),
    }


def test_one_row_per_student_per_lab(rows):
    assert set(rows) == set(EXPECTED)


@pytest.mark.parametrize("key", list(EXPECTED), ids=lambda k: f"{k[0]}-{k[1]}")
def test_each_case(rows, key):
    days_late, final_score, status = EXPECTED[key]
    row = rows[key]
    assert row["status"] == status
    assert row["days_late"] == days_late
    assert row["final_score"] == final_score


def test_raw_score_and_timestamp_are_cleaned(rows):
    assert rows[("S012", "Lab2")]["raw_score"] == 77.0
    assert rows[("S012", "Lab2")]["submitted_at"] == "2026-11-28 01:00"
    assert rows[("S009", "Lab1")]["raw_score"] is None


def test_report_sorted_by_lab_then_student():
    deadlines = lab_checker.load_deadlines(DATA / "deadlines.csv")
    result = lab_checker.check_submissions(DATA / "submissions.csv", deadlines)
    keys = [(r["lab"], r["student_code"]) for r in result]
    assert keys == sorted(keys)


def test_write_report_columns(tmp_path):
    deadlines = lab_checker.load_deadlines(DATA / "deadlines.csv")
    result = lab_checker.check_submissions(DATA / "submissions.csv", deadlines)
    out = tmp_path / "report.csv"
    lab_checker.write_report(result, out)
    with open(out, newline="") as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == ["student_code", "lab", "submitted_at",
                                     "days_late", "raw_score", "final_score", "status"]
        written = list(reader)
    assert len(written) == len(EXPECTED)
    s009 = next(r for r in written if r["student_code"] == "S009")
    assert s009["final_score"] == "" and s009["days_late"] == ""   # blank, not "None"


def test_command_line_runs_and_prints_summary(tmp_path):
    out = tmp_path / "report.csv"
    proc = subprocess.run(
        [sys.executable, str(ROOT / "lab_checker.py"),
         str(DATA / "submissions.csv"), str(DATA / "deadlines.csv"), str(out)],
        capture_output=True, text=True, timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    assert out.exists()
    for status in ["on_time", "late", "rejected", "missing_score", "invalid_score", "unknown_lab"]:
        assert status in proc.stdout
