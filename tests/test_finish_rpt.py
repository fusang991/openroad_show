"""Tests for the 6_finish.rpt parser."""
from pathlib import Path

from orpt.parsers.openroad.finish_rpt import parse_finish_rpt

FIXTURES = Path(__file__).parent / "fixtures"


def test_parse_gcd_timing():
    data = parse_finish_rpt(FIXTURES / "gcd_6_finish.rpt")
    timing = data["timing"]
    assert timing.wns == -0.03
    assert timing.tns == -0.30
    assert timing.worst_slack == -0.03
    assert timing.setup_violations == 11
    assert timing.hold_violations == 0
    assert timing.fmax == 2021.64
    assert timing.clock_period_min == 0.49


def test_parse_gcd_critical_paths():
    data = parse_finish_rpt(FIXTURES / "gcd_6_finish.rpt")
    paths = data["timing"].critical_paths
    assert len(paths) >= 1

    violated = [p for p in paths if p.slack < 0]
    assert len(violated) >= 1
    assert any("dpath.a_reg" in p.startpoint for p in paths)


def test_critical_paths_have_unique_ids():
    data = parse_finish_rpt(FIXTURES / "gcd_6_finish.rpt")
    paths = data["timing"].critical_paths
    ids = [p.id for p in paths]
    assert len(set(ids)) == len(ids), "Path IDs should be unique"
    assert min(ids) == 1


def test_critical_paths_have_elements():
    data = parse_finish_rpt(FIXTURES / "gcd_6_finish.rpt")
    paths = data["timing"].critical_paths
    for p in paths:
        assert len(p.elements) > 0, f"Path #{p.id} has no elements"
        # At least some cells
        cells = [el for el in p.elements if el.kind == "cell"]
        assert len(cells) > 0


def test_critical_paths_have_delay_breakdown():
    data = parse_finish_rpt(FIXTURES / "gcd_6_finish.rpt")
    paths = data["timing"].critical_paths
    for p in paths:
        # Either cell_delay or net_delay should be set (or both)
        assert p.cell_delay is not None or p.net_delay is not None
        assert p.logic_levels is not None and p.logic_levels > 0


def test_critical_paths_have_bottleneck_classification():
    data = parse_finish_rpt(FIXTURES / "gcd_6_finish.rpt")
    paths = data["timing"].critical_paths
    valid = {"cell-dominated", "net-dominated", "deep-logic", "balanced", "unknown"}
    for p in paths:
        assert p.bottleneck in valid


def test_critical_paths_extract_clocks():
    data = parse_finish_rpt(FIXTURES / "gcd_6_finish.rpt")
    paths = data["timing"].critical_paths
    # gcd has core_clock — at least some paths should have it
    clocks = {p.start_clock for p in paths if p.start_clock} | {
        p.end_clock for p in paths if p.end_clock
    }
    assert "core_clock" in clocks


def test_parse_gcd_clock_skew():
    data = parse_finish_rpt(FIXTURES / "gcd_6_finish.rpt")
    skews = data["timing"].clock_skews
    assert len(skews) >= 1
    assert skews[0].clock_name == "core_clock"


def test_parse_gcd_power_breakdown():
    data = parse_finish_rpt(FIXTURES / "gcd_6_finish.rpt")
    power = data["power"]
    groups = [b.group for b in power.breakdown]
    assert "Sequential" in groups
    assert "Combinational" in groups
    assert "Clock" in groups

    seq = next(b for b in power.breakdown if b.group == "Sequential")
    assert seq.percentage == 18.6

    comb = next(b for b in power.breakdown if b.group == "Combinational")
    assert comb.percentage == 73.2

    assert power.total == 3.50e-03
