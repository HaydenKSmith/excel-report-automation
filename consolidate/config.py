"""Load column-name mappings and validation limits from YAML."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[1] / "config.yaml"


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    """Read the YAML config and return it as a dictionary.

    Parameters
    ----------
    path:
        Config file to load. When omitted, the repository ``config.yaml``
        next to this package is used.
    """
    config_path = Path(path) if path is not None else DEFAULT_CONFIG_PATH
    if not config_path.is_file():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with config_path.open(encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}

    _require_keys(data, ("canonical_columns", "column_aliases", "validation"))
    data.setdefault("filename_sites", {})
    data["validation"].setdefault("max_hours_per_row", 16)
    return data


def _require_keys(data: dict[str, Any], keys: tuple[str, ...]) -> None:
    missing = [key for key in keys if key not in data]
    if missing:
        raise ValueError(f"Config is missing required keys: {', '.join(missing)}")
