"""Check lab submissions against deadlines and write a score report."""

import argparse
import csv
import math
from collections import Counter
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


DATE_FORMAT = "%Y-%m-%d %H:%M"
REPORT_COLUMNS = [
    "student_code",
    "lab",
    "submitted_at",
    "days_late",
    "raw_score",
    "final_score",
    "status",
]
STATUSES = (
    "on_time",
    "late",
    "rejected",
    "missing_score",
    "invalid_score",
    "invalid_timestamp",
    "unknown_lab",
)


def load_deadlines(path):
    """Load lab deadlines as a mapping from lab name to datetime."""
    deadlines = {}
    with open(path, newline="", encoding="utf-8-sig") as csvfile:
        for row in csv.DictReader(csvfile):
            lab = row["lab"].strip()
            deadline = row["deadline"].strip()
            if lab in deadlines:
                raise ValueError(f"Duplicate deadline for lab {lab!r}")
            deadlines[lab] = datetime.strptime(deadline, DATE_FORMAT)
    return deadlines


def check_submissions(submissions_path, deadlines):
    """Return one scored report row for each student's latest lab submission."""
    latest = {}
    with open(submissions_path, newline="", encoding="utf-8-sig") as csvfile:
        for row in csv.DictReader(csvfile):
            student_code = (row.get("student_code") or "").strip()
            lab = (row.get("lab") or "").strip()
            submitted_text = (row.get("submitted_at") or "").strip()
            try:
                submitted_at = datetime.strptime(submitted_text, DATE_FORMAT)
                if submitted_at.strftime(DATE_FORMAT) != submitted_text:
                    submitted_at = None
            except ValueError:
                submitted_at = None
            key = (student_code, lab)
            score_text = (row.get("score") or "").strip()

            if submitted_at is None:
                if key not in latest:
                    latest[key] = (None, submitted_text, score_text)
            elif (
                key not in latest
                or latest[key][0] is None
                or submitted_at >= latest[key][0]
            ):
                latest[key] = (submitted_at, submitted_text, score_text)

    report = []
    for (student_code, lab), (submitted_at, submitted_text, score_text) in latest.items():
        row = {
            "student_code": student_code,
            "lab": lab,
            "submitted_at": submitted_text,
            "days_late": None,
            "raw_score": None,
            "final_score": None,
            "status": "",
        }

        if not score_text:
            row["status"] = "missing_score"
        else:
            try:
                score_decimal = Decimal(score_text)
            except (InvalidOperation, ValueError):
                row["status"] = "invalid_score"
            else:
                if not score_decimal.is_finite() or not 0 <= score_decimal <= 100:
                    row["status"] = "invalid_score"
                else:
                    row["raw_score"] = float(score_decimal)

        if submitted_at is None:
            row["status"] = "invalid_timestamp"

        if not row["status"]:
            deadline = deadlines.get(lab)
            if deadline is None:
                row["status"] = "unknown_lab"
            else:
                delta = submitted_at - deadline
                if delta.total_seconds() <= 0:
                    days_late = 0
                    row["status"] = "on_time"
                else:
                    days_late = math.ceil(delta.total_seconds() / 86400)
                    row["status"] = "late" if days_late <= 3 else "rejected"

                row["days_late"] = days_late
                if row["status"] == "rejected":
                    row["final_score"] = 0
                else:
                    adjusted = score_decimal * (
                        Decimal(1) - Decimal("0.10") * days_late
                    )
                    row["final_score"] = int(
                        adjusted.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
                    )

        report.append(row)

    report.sort(key=lambda row: (row["lab"], row["student_code"]))
    return report


def write_report(rows, path):
    """Write report rows as a CSV with the prescribed columns."""
    with open(path, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=REPORT_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("submissions_csv")
    parser.add_argument("deadlines_csv")
    parser.add_argument("report_csv")
    args = parser.parse_args()

    deadlines = load_deadlines(args.deadlines_csv)
    rows = check_submissions(args.submissions_csv, deadlines)
    write_report(rows, args.report_csv)

    counts = Counter(row["status"] for row in rows)
    for status in STATUSES:
        print(f"{status}: {counts[status]}")


if __name__ == "__main__":
    main()
