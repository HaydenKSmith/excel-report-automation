"""Tests for the hours-by-site-job-week summary."""

from datetime import date

import pandas as pd

from consolidate.summary import build_summary


def test_summary_totals_hours_by_site_job_and_week():
    data = pd.DataFrame(
        [
            {
                "site": "North Depot",
                "job_code": "JOB-101",
                "week": "2026-W12",
                "hours": 8.0,
                "work_date": date(2026, 3, 16),
            },
            {
                "site": "North Depot",
                "job_code": "JOB-101",
                "week": "2026-W12",
                "hours": 8.0,
                "work_date": date(2026, 3, 17),
            },
            {
                "site": "East Yard",
                "job_code": "JOB-204",
                "week": "2026-W12",
                "hours": 8.5,
                "work_date": date(2026, 3, 16),
            },
        ]
    )
    summary = build_summary(data)
    north = summary[
        (summary["site"] == "North Depot") & (summary["job_code"] == "JOB-101")
    ].iloc[0]
    east = summary[summary["site"] == "East Yard"].iloc[0]
    assert north["hours"] == 16.0
    assert north["entries"] == 2
    assert east["hours"] == 8.5
    assert summary["hours"].sum() == 24.5


def test_empty_data_returns_empty_summary_with_columns():
    summary = build_summary(pd.DataFrame(columns=["site", "job_code", "week", "hours"]))
    assert list(summary.columns) == ["site", "job_code", "week", "hours", "entries"]
    assert summary.empty
