"""The committed sample inbox should consolidate to the figures in the README."""

from pathlib import Path

from consolidate.pipeline import consolidate_folder

ROOT = Path(__file__).resolve().parents[1]


def test_sample_inbox_matches_documented_totals(tmp_path, config):
    output = tmp_path / "master.xlsx"
    result = consolidate_folder(ROOT / "sample_data" / "inbox", output, config)
    assert result.files_read == 3
    assert result.valid_rows == 9
    assert result.exception_rows == 3
    assert result.total_hours == 67.5
    assert output.exists()
