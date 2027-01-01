"""Scan a folder of site workbooks and write the consolidated master file."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from consolidate.normalize import normalise_frame
from consolidate.summary import build_summary
from consolidate.validate import split_valid_and_exceptions
from consolidate.workbook import (
    list_input_workbooks,
    read_site_workbook,
    write_master_workbook,
)


@dataclass(frozen=True)
class ConsolidationResult:
    """Counts returned after a successful consolidation run."""

    files_read: int
    valid_rows: int
    exception_rows: int
    total_hours: float
    output_path: Path


def consolidate_folder(
    input_dir: str | Path,
    output_path: str | Path,
    config: dict[str, Any],
) -> ConsolidationResult:
    """Normalise, validate, summarise, and write every workbook in *input_dir*.

    Each ``.xlsx`` file is treated as one site submission. Rows that fail
    validation are written to the Exceptions sheet and left out of Summary.
    """
    folder = Path(input_dir)
    if not folder.is_dir():
        raise FileNotFoundError(f"Input folder not found: {folder}")

    workbooks = list_input_workbooks(folder)
    if not workbooks:
        raise FileNotFoundError(f"No .xlsx files found in {folder}")

    frames = []
    for path in workbooks:
        raw = read_site_workbook(path)
        frames.append(normalise_frame(raw, config, source_file=path.name))

    combined = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    valid, exceptions = split_valid_and_exceptions(combined, config)
    summary = build_summary(valid)

    destination = Path(output_path)
    write_master_workbook(destination, valid, summary, exceptions)

    total_hours = float(valid["hours"].sum()) if not valid.empty else 0.0
    return ConsolidationResult(
        files_read=len(workbooks),
        valid_rows=len(valid),
        exception_rows=len(exceptions),
        total_hours=total_hours,
        output_path=destination,
    )
