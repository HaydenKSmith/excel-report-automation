"""Flag incomplete or implausible timesheet rows without dropping them."""

from __future__ import annotations

from typing import Any

import pandas as pd


def _is_blank(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and pd.isna(value):
        return True
    return str(value).strip() == ""


def row_reasons(row: pd.Series, config: dict[str, Any]) -> list[str]:
    """Return every validation failure for one normalised row.

    Rules
    -----
    * Missing job code — hours cannot be attributed to a job.
    * Missing site — the row cannot be placed in the site summary.
    * Missing or invalid date — the row cannot be placed in a week.
    * Hours could not be read — the cell was blank or not numeric.
    * Negative hours — timesheets should not contain credit-style hours.
    * Excessive hours — a single person/job/day row above the configured
      maximum (default 16) is treated as a data-entry error.
    """
    reasons: list[str] = []
    max_hours = float(config["validation"]["max_hours_per_row"])

    # Job codes are the key used in the weekly summary.
    if _is_blank(row.get("job_code")):
        reasons.append("Missing job code")

    # Site is required for the hours-by-site roll-up. Filename inference
    # already ran during normalisation; a blank here means both failed.
    if _is_blank(row.get("site")):
        reasons.append("Missing site")

    # A week label is derived from the date, so an unreadable date blocks
    # both the Data sheet week column and the Summary grouping.
    if row.get("work_date") is None or (
        isinstance(row.get("work_date"), float) and pd.isna(row.get("work_date"))
    ):
        reasons.append("Missing or invalid date")

    hours = row.get("hours")
    if hours is None or (isinstance(hours, float) and pd.isna(hours)):
        reasons.append("Hours could not be read")
    else:
        hours_value = float(hours)
        # Negative hours are almost always a sign error or a correction
        # typed into the wrong column.
        if hours_value < 0:
            reasons.append("Negative hours")
        # One row is one person on one job on one day.
        elif hours_value > max_hours:
            reasons.append(f"Excessive hours (over {max_hours:g})")

    return reasons


def split_valid_and_exceptions(
    frame: pd.DataFrame,
    config: dict[str, Any],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split normalised rows into clean data and an Exceptions table.

    Failed rows are copied to Exceptions with a ``reason`` column. They are
    never discarded, so a reviewer can correct the source workbook and rerun.
    """
    if frame.empty:
        empty_valid = frame.copy()
        empty_exceptions = frame.copy()
        empty_exceptions["reason"] = pd.Series(dtype="object")
        return empty_valid, empty_exceptions

    reasons = frame.apply(lambda row: row_reasons(row, config), axis=1)
    failed = reasons.map(bool)
    valid = frame.loc[~failed].reset_index(drop=True)
    exceptions = frame.loc[failed].copy()
    exceptions["reason"] = reasons.loc[failed].map(lambda items: "; ".join(items))
    exceptions = exceptions.reset_index(drop=True)
    return valid, exceptions
