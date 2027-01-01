"""Consolidate weekly site timesheets into one validated Excel workbook."""

from consolidate.pipeline import ConsolidationResult, consolidate_folder

__all__ = ["ConsolidationResult", "consolidate_folder"]
__version__ = "1.0.0"
