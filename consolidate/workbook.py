"""Read site workbooks and write a formatted master workbook."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.worksheet.worksheet import Worksheet

HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
HEADER_FONT = Font(bold=True, color="FFFFFF")
EXCEPTION_FILL = PatternFill("solid", fgColor="FCE4D6")
THIN = Border(
    left=Side(style="thin", color="D9D9D9"),
    right=Side(style="thin", color="D9D9D9"),
    top=Side(style="thin", color="D9D9D9"),
    bottom=Side(style="thin", color="D9D9D9"),
)
ZEBRA = PatternFill("solid", fgColor="F2F2F2")

DATA_COLUMNS = [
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
EXCEPTION_COLUMNS = DATA_COLUMNS + ["reason"]


def list_input_workbooks(folder: Path) -> list[Path]:
    """Return ``.xlsx`` files in *folder*, ignoring Excel lock files."""
    files = [
        path
        for path in sorted(folder.glob("*.xlsx"))
        if not path.name.startswith("~$")
    ]
    return files


def read_site_workbook(path: Path) -> pd.DataFrame:
    """Read the first sheet of a site workbook as raw strings/values."""
    return pd.read_excel(path, sheet_name=0, dtype=object)


def write_master_workbook(
    path: Path,
    data: pd.DataFrame,
    summary: pd.DataFrame,
    exceptions: pd.DataFrame,
) -> None:
    """Write Data, Summary, and Exceptions sheets with simple formatting."""
    path.parent.mkdir(parents=True, exist_ok=True)

    workbook = Workbook()
    data_sheet = workbook.active
    data_sheet.title = "Data"
    _write_table(data_sheet, data, DATA_COLUMNS, date_columns={"work_date"})

    summary_sheet = workbook.create_sheet("Summary")
    _write_table(summary_sheet, summary, list(summary.columns))

    exceptions_sheet = workbook.create_sheet("Exceptions")
    _write_table(
        exceptions_sheet,
        exceptions,
        EXCEPTION_COLUMNS,
        date_columns={"work_date"},
        highlight_exceptions=True,
    )

    workbook.save(path)


def _write_table(
    sheet: Worksheet,
    frame: pd.DataFrame,
    columns: list[str],
    date_columns: set[str] | None = None,
    highlight_exceptions: bool = False,
) -> None:
    date_columns = date_columns or set()
    export = frame.reindex(columns=columns).copy()

    for row in dataframe_to_rows(export, index=False, header=True):
        sheet.append(row)

    for cell in sheet[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")

    hours_idx = columns.index("hours") + 1 if "hours" in columns else None
    date_indexes = [columns.index(name) + 1 for name in date_columns if name in columns]

    for row_idx in range(2, sheet.max_row + 1):
        for col_idx in range(1, len(columns) + 1):
            cell = sheet.cell(row_idx, col_idx)
            cell.border = THIN
            cell.alignment = Alignment(vertical="center")
            if highlight_exceptions:
                cell.fill = EXCEPTION_FILL
            elif row_idx % 2 == 0:
                cell.fill = ZEBRA
        if hours_idx is not None:
            sheet.cell(row_idx, hours_idx).number_format = "0.00"
        for date_idx in date_indexes:
            sheet.cell(row_idx, date_idx).number_format = "YYYY-MM-DD"

    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    sheet.row_dimensions[1].height = 20

    for col_idx, column in enumerate(columns, start=1):
        width = max(len(str(column)) + 2, 12)
        for row_idx in range(2, min(sheet.max_row, 50) + 1):
            value = sheet.cell(row_idx, col_idx).value
            if value is not None:
                width = max(width, min(len(str(value)) + 2, 40))
        sheet.column_dimensions[get_column_letter(col_idx)].width = width
