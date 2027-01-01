#!/usr/bin/env python3
"""Generate fake weekly site timesheets with deliberate inconsistencies.

The three workbooks mimic a typical weekly drop: one file per site, each
with slightly different headers, date formats, and hours formats. A few
rows are invalid on purpose so the Exceptions sheet has something to show.
"""

from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook

INBOX = Path(__file__).resolve().parent / "inbox"


def _write(path: Path, headers: list[str], rows: list[list[object]]) -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Timesheet"
    sheet.append(headers)
    for row in rows:
        sheet.append(row)
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(path)


def generate(inbox: Path = INBOX) -> list[Path]:
    """Write the three sample site workbooks and return their paths."""
    inbox.mkdir(parents=True, exist_ok=True)

    # North Depot: tidy headers, ISO dates, numeric hours. No site column,
    # so the consolidator has to infer the site from the filename.
    north = inbox / "north_depot_week12.xlsx"
    _write(
        north,
        ["Date", "Job Code", "Employee", "Hours", "Notes"],
        [
            ["2026-03-16", "JOB-101", "A. Cole", 8, "Yard intake"],
            ["2026-03-16", "JOB-204", "B. Shah", 7.5, ""],
            ["2026-03-17", "JOB-101", "A. Cole", 8, ""],
            ["2026-03-17", "JOB-310", "C. Ng", 6, "Overtime prep"],
        ],
    )

    # East Yard: different header names, UK dates, hours as text with a
    # comma decimal, plus two rows that should land on Exceptions.
    east = inbox / "east_yard_w12.xlsx"
    _write(
        east,
        ["Work Date", "Job", "Staff Name", "Hrs", "Site"],
        [
            ["16/03/2026", "JOB-101", "D. Ruiz", "8", "East Yard"],
            ["16/03/2026", "JOB-204", "E. Walsh", "8,5", "East Yard"],
            ["17/03/2026", "", "E. Walsh", "4", "East Yard"],
            ["17/03/2026", "JOB-310", "D. Ruiz", -2, "East Yard"],
        ],
    )

    # West Hub: uppercase headers, hours with a unit suffix, a blank row,
    # and one excessive-hours row.
    west = inbox / "west_hub_timesheet.xlsx"
    _write(
        west,
        ["DAY", "JOB_CODE", "WORKER", "HOURS WORKED"],
        [
            ["2026-03-16", "JOB-204", "F. Okonkwo", "8 hrs"],
            ["2026-03-17", "JOB-101", "F. Okonkwo", "18 hrs"],
            ["2026-03-18", "JOB-310", "G. Patel", "7.5 hrs"],
            [None, None, None, None],
            ["2026-03-18", "JOB-204", "G. Patel", "6 hrs"],
        ],
    )

    return [north, east, west]


if __name__ == "__main__":
    written = generate()
    for path in written:
        print(f"Wrote {path}")
