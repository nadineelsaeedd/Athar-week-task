"""Extra inputs, beyond the spec tests, that real files contain.

Each probe writes a small made-up CSV, runs Copilot's code on it, and prints
what happened. Run:  python probe_edge_cases.py
"""

import subprocess
import sys
import tempfile
from pathlib import Path

import lab_checker

HEADER = "submission_id,student_code,lab,submitted_at,score\n"
DEADLINES = "lab,deadline\nLab1,2026-11-20 23:59\n"


def run(name, submissions, deadlines=DEADLINES, deadlines_bytes=None):
    print(f"\n=== {name}")
    with tempfile.TemporaryDirectory() as d:
        s, dl = Path(d, "s.csv"), Path(d, "d.csv")
        s.write_text(submissions)
        if deadlines_bytes is not None:
            dl.write_bytes(deadlines_bytes)
        else:
            dl.write_text(deadlines)
        try:
            rows = lab_checker.check_submissions(s, lab_checker.load_deadlines(dl))
            for r in rows:
                print("   ", r)
        except Exception as e:  # show the crash instead of stopping the probes
            print(f"    CRASH: {type(e).__name__}: {e}")


# 1. Excel "CSV UTF-8" adds an invisible byte-order mark (BOM) to the first header.
run("deadlines.csv saved from Excel (UTF-8 with BOM)",
    HEADER + "1,S001,Lab1,2026-11-20 22:00,80\n",
    deadlines_bytes=b"\xef\xbb\xbf" + DEADLINES.encode())

# 2. A row with the last cell missing entirely (no trailing comma).
run("row with no score cell at all",
    HEADER + "1,S001,Lab1,2026-11-20 22:00,80\n2,S002,Lab1,2026-11-20 22:00\n")

# 3. One mistyped date in a file of good rows.
run("one mistyped date among good rows",
    HEADER + "1,S001,Lab1,2026-11-20 22:00,80\n2,S002,Lab1,20/11/2026 22:00,90\n")

# 4. Two submissions at the same minute (LMS timestamps are per minute).
run("two submissions in the same minute",
    HEADER + "1,S001,Lab1,2026-11-20 22:00,40\n2,S001,Lab1,2026-11-20 22:00,95\n")

# 5. Same lab listed twice in deadlines.csv (e.g. an extension added at the bottom).
run("lab listed twice in deadlines.csv",
    HEADER + "1,S001,Lab1,2026-11-21 10:00,80\n",
    deadlines="lab,deadline\nLab1,2026-11-22 23:59\nLab1,2026-11-20 23:59\n")

# 6. Command line with a mistyped file name.
print("\n=== command line, mistyped file name")
proc = subprocess.run([sys.executable, "lab_checker.py", "submision.csv",
                       "data/deadlines.csv", "out.csv"], capture_output=True, text=True)
print("    exit code:", proc.returncode)
print("    last line of error:", (proc.stderr.strip().splitlines() or [""])[-1])
