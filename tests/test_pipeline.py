"""End-to-end tests: read a folder of workbooks and write the master file."""

from pathlib import Path

import pandas as pd
from openpyxl import Workbook, load_workbook

from consolidate.pipeline import consolidate_folder


def _write_sheet(path: Path, headers, rows):
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(headers)
    for row in rows:
        sheet.append(row)
    workbook.save(path)


def test_pipeline_consolidates_inconsistent_site_files(tmp_path, config):
    inbox = tmp_path / "inbox"
    inbox.mkdir()

    _write_sheet(
        inbox / "north_depot_week12.xlsx",
        ["Date", "Job Code", "Employee", "Hours"],
        [
            ["2026-03-16", "JOB-101", "A. Cole", 8],
            ["2026-03-17", "JOB-101", "A. Cole", 8],
        ],
    )
    _write_sheet(
        inbox / "east_yard_w12.xlsx",
        ["Work Date", "Job", "Staff Name", "Hrs", "Site"],
        [
            ["16/03/2026", "JOB-204", "E. Walsh", "8,5", "East Yard"],
            ["17/03/2026", "", "E. Walsh", 4, "East Yard"],
            ["17/03/2026", "JOB-310", "D. Ruiz", -2, "East Yard"],
        ],
    )
    _write_sheet(
        inbox / "west_hub_timesheet.xlsx",
        ["DAY", "JOB_CODE", "WORKER", "HOURS WORKED"],
        [
            ["2026-03-16", "JOB-204", "F. Okonkwo", "8 hrs"],
            ["2026-03-17", "JOB-101", "F. Okonkwo", "18 hrs"],
        ],
    )

    output = tmp_path / "master.xlsx"
    result = consolidate_folder(inbox, output, config)

    assert output.exists()
    assert result.valid_rows == 4
    assert result.exception_rows == 3
    assert result.total_hours == 32.5

    workbook = load_workbook(output)
    assert workbook.sheetnames == ["Data", "Summary", "Exceptions"]

    data = pd.read_excel(output, sheet_name="Data")
    summary = pd.read_excel(output, sheet_name="Summary")
    exceptions = pd.read_excel(output, sheet_name="Exceptions")

    assert len(data) == 4
    assert set(data["site"]) == {"North Depot", "East Yard", "West Hub"}
    assert summary["hours"].sum() == 32.5
    assert len(exceptions) == 3
    reasons = " ".join(exceptions["reason"].astype(str))
    assert "Missing job code" in reasons
    assert "Negative hours" in reasons
    assert "Excessive hours" in reasons


def test_cli_writes_master_workbook(tmp_path, config):
    from consolidate.cli import main

    inbox = tmp_path / "inbox"
    inbox.mkdir()
    _write_sheet(
        inbox / "north_depot_week12.xlsx",
        ["Date", "Job Code", "Employee", "Hours"],
        [["2026-03-16", "JOB-101", "A. Cole", 8]],
    )
    output = tmp_path / "out.xlsx"
    exit_code = main([str(inbox), "--out", str(output)])
    assert exit_code == 0
    assert output.exists()
    data = pd.read_excel(output, sheet_name="Data")
    assert data.loc[0, "hours"] == 8
