"""Normalise headers, dates, hours, and site names from site workbooks."""

from __future__ import annotations

import re
from datetime import date, datetime
from pathlib import Path
from typing import Any

import pandas as pd

# Hours values such as "8.5 hrs" or "8,5" appear in exported timesheets.
_HOURS_NUMBER = re.compile(r"[-+]?\d+(?:[.,]\d+)?")

# Date strings used by the sample sites and commonly typed into Excel.
_DATE_FORMATS = (
    "%Y-%m-%d",
    "%d/%m/%Y",
    "%d-%m-%Y",
    "%d %b %Y",
    "%d %B %Y",
    "%m/%d/%Y",
)


def normalise_column_name(name: Any) -> str:
    """Return a comparable header: lowercase, single spaces, no _ or -."""
    text = "" if name is None else str(name)
    text = text.strip().lower()
    text = text.replace("_", " ").replace("-", " ")
    return re.sub(r"\s+", " ", text)


def build_alias_lookup(config: dict[str, Any]) -> dict[str, str]:
    """Map every configured alias (already normalised) to its canonical name."""
    lookup: dict[str, str] = {}
    for canonical, aliases in config["column_aliases"].items():
        lookup[normalise_column_name(canonical)] = canonical
        for alias in aliases:
            lookup[normalise_column_name(alias)] = canonical
    return lookup


def parse_hours(value: Any) -> float | None:
    """Parse an hours cell into a float.

    Accepts numbers, ``8.5``, European decimals such as ``8,5``, and values
    with a unit suffix such as ``8.5 hrs``. Blank or unreadable cells return
    ``None`` so validation can flag them instead of guessing.
    """
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)

    text = str(value).strip()
    if not text:
        return None

    match = _HOURS_NUMBER.search(text.replace(" ", ""))
    if match is None:
        # Retry on the original text so "8.5 hrs" still matches after the
        # unit is left in place.
        match = _HOURS_NUMBER.search(text)
    if match is None:
        return None

    number = match.group(0).replace(",", ".")
    try:
        return float(number)
    except ValueError:
        return None


def parse_work_date(value: Any) -> date | None:
    """Parse a work-date cell from Excel serials, datetimes, or text.

    Day-first text (``16/03/2026``) is tried before month-first, because the
    site files in this project use UK-style dates. Unreadable values return
    ``None``.
    """
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, pd.Timestamp):
        if pd.isna(value):
            return None
        return value.date()

    # Excel stores dates as serial numbers when a cell is not typed as text.
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            parsed = pd.to_datetime(value, unit="D", origin="1899-12-30")
        except (ValueError, OverflowError):
            return None
        if pd.isna(parsed):
            return None
        return parsed.date()

    text = str(value).strip()
    if not text:
        return None

    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue

    parsed = pd.to_datetime(text, dayfirst=True, errors="coerce")
    if pd.isna(parsed):
        return None
    return parsed.date()


def iso_week_label(value: date | None) -> str | None:
    """Return an ISO week label such as ``2026-W12``, or ``None``."""
    if value is None:
        return None
    iso = value.isocalendar()
    return f"{iso.year}-W{iso.week:02d}"


def site_from_filename(filename: str, config: dict[str, Any]) -> str | None:
    """Look up a site name from the workbook filename using the config map.

    Matching uses the start of the stem, so ``north_depot_week12.xlsx`` maps
    to ``North Depot`` via the ``north_depot`` key.
    """
    stem = Path(filename).stem.lower()
    mapping = config.get("filename_sites") or {}
    # Longer keys first so a more specific prefix wins if two overlap.
    for prefix, site in sorted(mapping.items(), key=lambda item: len(item[0]), reverse=True):
        if stem.startswith(str(prefix).lower()):
            return str(site)
    return None


def _clean_text(value: Any) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    return str(value).strip()


def normalise_frame(
    raw: pd.DataFrame,
    config: dict[str, Any],
    source_file: str,
) -> pd.DataFrame:
    """Rename columns, parse types, and attach site / week / source fields.

    Unknown extra columns are dropped. Completely blank rows are removed.
    Missing site values are filled from the filename map when possible.
    """
    lookup = build_alias_lookup(config)
    renamed = raw.copy()
    renamed.columns = [
        lookup.get(normalise_column_name(column), normalise_column_name(column))
        for column in renamed.columns
    ]

    # If two source headers map to the same canonical name, keep the first.
    renamed = renamed.loc[:, ~renamed.columns.duplicated()]

    for column in ("site", "work_date", "job_code", "worker", "hours", "notes"):
        if column not in renamed.columns:
            renamed[column] = pd.NA

    inferred_site = site_from_filename(source_file, config)
    rows: list[dict[str, Any]] = []

    for offset, record in enumerate(renamed.to_dict(orient="records"), start=2):
        # Excel row 1 is the header, so the first data row is row 2.
        source_site = _clean_text(record.get("site"))
        work_date = parse_work_date(record.get("work_date"))
        job_code = _clean_text(record.get("job_code"))
        worker = _clean_text(record.get("worker"))
        hours = parse_hours(record.get("hours"))
        notes = _clean_text(record.get("notes"))

        # Skip spacer rows. Site is checked before filename inference so a
        # blank line is not kept just because the workbook name maps to a site.
        if not any(
            [source_site, work_date, job_code, worker, hours is not None, notes]
        ):
            continue

        site = source_site or (inferred_site or "")

        rows.append(
            {
                "site": site,
                "work_date": work_date,
                "week": iso_week_label(work_date),
                "job_code": job_code,
                "worker": worker,
                "hours": hours,
                "notes": notes,
                "source_file": Path(source_file).name,
                "source_row": offset,
            }
        )

    columns = [
        "site",
        "work_date",
        "week",
        "job_code",
        "worker",
        "hours",
        "notes",
        "source_file",
        "source_row",
    ]
    return pd.DataFrame(rows, columns=columns)
