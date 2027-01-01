"""Tests for column-name, date, hours, and site normalisation."""

from datetime import date, datetime

import pandas as pd
import pytest

from consolidate.normalize import (
    iso_week_label,
    normalise_column_name,
    normalise_frame,
    parse_hours,
    parse_work_date,
    site_from_filename,
)


def test_normalise_column_name_strips_case_and_separators():
    assert normalise_column_name("  Job Code ") == "job code"
    assert normalise_column_name("JOB_CODE") == "job code"
    assert normalise_column_name("Hours-Worked") == "hours worked"


def test_maps_inconsistent_headers_to_canonical_names(config):
    raw = pd.DataFrame(
        {
            "JOB_CODE": ["JOB-101"],
            "HOURS WORKED": ["8"],
            "Staff Name": ["A. Cole"],
            "DAY": ["2026-03-16"],
        }
    )
    result = normalise_frame(raw, config, source_file="west_hub.xlsx")
    assert list(result.columns[:6]) == [
        "site",
        "work_date",
        "week",
        "job_code",
        "worker",
        "hours",
    ]
    assert result.loc[0, "job_code"] == "JOB-101"
    assert result.loc[0, "worker"] == "A. Cole"


@pytest.mark.parametrize(
    "value, expected",
    [
        (8, 8.0),
        (7.5, 7.5),
        ("8.5", 8.5),
        ("8,5", 8.5),
        ("8.5 hrs", 8.5),
        (" 6 hrs ", 6.0),
        ("", None),
        (None, None),
        ("n/a", None),
    ],
)
def test_parse_hours_accepts_common_spreadsheet_formats(value, expected):
    assert parse_hours(value) == expected


@pytest.mark.parametrize(
    "value, expected",
    [
        (date(2026, 3, 16), date(2026, 3, 16)),
        (datetime(2026, 3, 16, 9, 0), date(2026, 3, 16)),
        ("2026-03-16", date(2026, 3, 16)),
        ("16/03/2026", date(2026, 3, 16)),
        ("16-03-2026", date(2026, 3, 16)),
        ("16 Mar 2026", date(2026, 3, 16)),
        ("", None),
        ("not a date", None),
    ],
)
def test_parse_work_date_accepts_excel_and_text_dates(value, expected):
    assert parse_work_date(value) == expected


def test_site_from_filename_uses_config_map(config):
    assert site_from_filename("north_depot_week12.xlsx", config) == "North Depot"
    assert site_from_filename("east_yard_w12.xlsx", config) == "East Yard"


def test_missing_site_column_is_filled_from_filename(config):
    raw = pd.DataFrame(
        {
            "Date": ["2026-03-16"],
            "Job Code": ["JOB-101"],
            "Employee": ["A. Cole"],
            "Hours": [8],
        }
    )
    result = normalise_frame(raw, config, source_file="north_depot_week12.xlsx")
    assert result.loc[0, "site"] == "North Depot"


def test_iso_week_label_uses_iso_year_and_week():
    assert iso_week_label(date(2026, 3, 16)) == "2026-W12"
    assert iso_week_label(None) is None


def test_blank_rows_are_skipped_even_when_site_comes_from_filename(config):
    raw = pd.DataFrame(
        {
            "DAY": ["2026-03-16", None],
            "JOB_CODE": ["JOB-204", None],
            "WORKER": ["F. Okonkwo", None],
            "HOURS WORKED": ["8 hrs", None],
        }
    )
    result = normalise_frame(raw, config, source_file="west_hub_timesheet.xlsx")
    assert len(result) == 1
    assert result.loc[0, "job_code"] == "JOB-204"
