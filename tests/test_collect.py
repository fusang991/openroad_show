"""End-to-end test for the parser orchestrator."""
from pathlib import Path

from orpt.parsers.openroad.collect import parse_reports_dir


def test_parse_gcd_examples_dir():
    examples = Path(__file__).parent.parent / "examples" / "gcd"
    report = parse_reports_dir(examples)

    assert report.design == "gcd"
    assert "metrics.json" in report.source_files
    assert "6_finish.rpt" in report.source_files

    # Timing - merged from both sources, JSON wins on precision but rpt fills gaps
    assert report.timing.wns is not None
    assert report.timing.wns < 0  # known violated
    assert report.timing.setup_violations == 11
    assert report.timing.hold_violations == 0
    assert len(report.timing.critical_paths) > 0
    assert len(report.timing.clock_skews) > 0

    # Power
    assert report.power.total is not None
    assert report.power.total > 0
    assert len(report.power.breakdown) >= 3

    # Area
    assert report.area.total is not None
    assert report.area.instance_count == 970


def test_missing_dir_raises():
    import pytest
    with pytest.raises(FileNotFoundError):
        parse_reports_dir(Path("/nonexistent/path"))
