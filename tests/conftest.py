"""Shared fixtures for consolidation tests."""

from pathlib import Path

import pytest

from consolidate.config import load_config


@pytest.fixture
def config():
    """Load the project's default column-mapping and validation config."""
    return load_config(Path(__file__).resolve().parents[1] / "config.yaml")
