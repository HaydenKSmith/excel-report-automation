"""Build the hours-by-site, job, and week summary table."""

from __future__ import annotations

import pandas as pd

SUMMARY_COLUMNS = ["site", "job_code", "week", "hours", "entries"]


def build_summary(data: pd.DataFrame) -> pd.DataFrame:
    """Aggregate valid rows into hours and entry counts.

    Grouping is site → job code → ISO week, which is the pivot the weekly
    master workbook is meant to replace. Only validated rows should be
    passed in; exception hours are excluded from the totals.
    """
    if data.empty:
        return pd.DataFrame(columns=SUMMARY_COLUMNS)

    grouped = (
        data.groupby(["site", "job_code", "week"], dropna=False, as_index=False)
        .agg(hours=("hours", "sum"), entries=("hours", "size"))
        .sort_values(["site", "job_code", "week"])
        .reset_index(drop=True)
    )
    grouped["hours"] = grouped["hours"].astype(float)
    grouped["entries"] = grouped["entries"].astype(int)
    return grouped[SUMMARY_COLUMNS]
