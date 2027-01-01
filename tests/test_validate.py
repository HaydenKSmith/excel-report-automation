"""Tests for row-level validation rules."""

from datetime import date

import pandas as pd

from consolidate.validate import split_valid_and_exceptions


def _row(**overrides):
    """Build one already-normalised timesheet row, with optional overrides."""
    base = {
        "site": "North Depot",
        "work_date": date(2026, 3, 16),
        "week": "2026-W12",
        "job_code": "JOB-101",
        "worker": "A. Cole",
        "hours": 8.0,
        "notes": "",
        "source_file": "north_depot_week12.xlsx",
        "source_row": 2,
    }
    base.update(overrides)
    return base


def test_valid_row_is_kept(config):
    frame = pd.DataFrame([_row()])
    valid, exceptions = split_valid_and_exceptions(frame, config)
    assert len(valid) == 1
    assert exceptions.empty


def test_missing_job_code_goes_to_exceptions(config):
    frame = pd.DataFrame([_row(job_code=""), _row(job_code=None, source_row=3)])
    valid, exceptions = split_valid_and_exceptions(frame, config)
    assert valid.empty
    assert len(exceptions) == 2
    assert all("Missing job code" in reason for reason in exceptions["reason"])


def test_negative_hours_go_to_exceptions(config):
    frame = pd.DataFrame([_row(hours=-2.0)])
    valid, exceptions = split_valid_and_exceptions(frame, config)
    assert valid.empty
    assert "Negative hours" in exceptions.loc[0, "reason"]


def test_excessive_hours_go_to_exceptions(config):
    frame = pd.DataFrame([_row(hours=18.0)])
    valid, exceptions = split_valid_and_exceptions(frame, config)
    assert valid.empty
    assert "Excessive hours" in exceptions.loc[0, "reason"]


def test_unparseable_hours_go_to_exceptions(config):
    frame = pd.DataFrame([_row(hours=None)])
    valid, exceptions = split_valid_and_exceptions(frame, config)
    assert valid.empty
    assert "Hours could not be read" in exceptions.loc[0, "reason"]


def test_missing_date_goes_to_exceptions(config):
    frame = pd.DataFrame([_row(work_date=None, week=None)])
    valid, exceptions = split_valid_and_exceptions(frame, config)
    assert valid.empty
    assert "Missing or invalid date" in exceptions.loc[0, "reason"]


def test_row_can_collect_more_than_one_reason(config):
    frame = pd.DataFrame([_row(job_code="", hours=-1.0)])
    _, exceptions = split_valid_and_exceptions(frame, config)
    reason = exceptions.loc[0, "reason"]
    assert "Missing job code" in reason
    assert "Negative hours" in reason


def test_exceptions_are_not_silently_dropped(config):
    frame = pd.DataFrame(
        [
            _row(),
            _row(job_code="", source_row=3),
            _row(hours=-2.0, source_row=4),
        ]
    )
    valid, exceptions = split_valid_and_exceptions(frame, config)
    assert len(valid) + len(exceptions) == 3
