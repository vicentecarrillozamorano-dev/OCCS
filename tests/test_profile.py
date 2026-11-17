"""Load-profile evaluation (release 0.5, E110-E112).

The method is that of Oh et al. (2024), Chem. Eng. J. 483, 149136: size the
column at one engine load, then hold its geometry and vary only the solvent
flow across the profile, bypassing exhaust above the design load and respecting
the distributor turndown below it. These tests check the machinery, not any
particular vessel.
"""

import json
from pathlib import Path

import pytest

from occs import profile as pf
from occs.case import Case, CaseError

ROOT = Path(__file__).resolve().parents[1]
SMALL = ROOT / "cases" / "small_vessel_500kW.json"
OH = ROOT / "cases" / "oh2024_container_lng.json"


def _raw(path=SMALL):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _small(**od):
    raw = _raw()
    raw["off_design"].update({"n_cells": 8}, **od)
    return Case.from_dict(raw)


@pytest.fixture(scope="module")
def small_result():
    """One design and a four-bin profile on a coarse grid. A few seconds."""
    case = _small()
    return pf.evaluate(case, case.engine_map, case.profile, case.off_design)


# --- engine map -----------------------------------------------------------
def test_engine_map_reproduces_its_nodes_and_interpolates_between():
    case = Case.from_dict(_raw())
    m = case.engine_map
    lo, hi = m.operating_point(0.50), m.operating_point(0.75)
    mid = m.operating_point(0.625)
    assert lo.shaft_power == pytest.approx(250e3)
    assert mid.lam == pytest.approx(0.5 * (lo.lam + hi.lam), rel=1e-12)
    assert mid.exhaust.T == pytest.approx(0.5 * (lo.exhaust.T + hi.exhaust.T))
    sfoc_mid = mid.m_fuel / mid.shaft_power
    assert sfoc_mid == pytest.approx(
        0.5 * (lo.m_fuel / lo.shaft_power + hi.m_fuel / hi.shaft_power),
        rel=1e-12)


def test_engine_map_is_never_extrapolated():
    case = Case.from_dict(_raw())
    with pytest.raises(ValueError, match="outside the engine map"):
        case.engine_map.operating_point(0.10)


def test_small_engine_exhaust_is_richer_in_co2_at_high_load():
    """A small high-speed diesel runs near lambda = 2 at full load, so its
    exhaust carries far more CO2 than a large two-stroke's 3.6 vol%."""
    m = Case.from_dict(_raw()).engine_map
    assert m.operating_point(1.0).exhaust.y["CO2"] > 0.06
    assert m.operating_point(0.25).exhaust.y["CO2"] < 0.045


def test_measured_exhaust_map_reproduces_the_published_table():
    """The Oh et al. case gives the exhaust per load as measured composition
    and mass flow (their Table 3); the map must return exactly those."""
    case = Case.from_dict(_raw(OH))
    op = case.engine_map.operating_point(0.7)
    # the published composition sums to 99.99 % and is renormalised
    assert op.exhaust.y["CO2"] == pytest.approx(0.0272, rel=2e-4)
    assert op.exhaust.mass_flow * 3.6 == pytest.approx(118.45, rel=1e-9)
    assert op.exhaust.T == pytest.approx(203.0 + 273.15)
    # fuel inferred from exhaust CO2 and LNG carbon: about 0.155 kg/kWh
    assert 0.13 < op.m_fuel / op.shaft_power * 3.6e6 < 0.18


def test_profile_case_needs_off_design():
    raw = _raw()
    del raw["off_design"]
    with pytest.raises(CaseError, match="off_design"):
        Case.from_dict(raw)


# --- E110: design ---------------------------------------------------------
def test_design_height_reaches_the_target_at_the_design_load(small_result):
    r = small_result
    design_pt = [p for p in r.points if p.load == r.design.design_load]
    assert design_pt, "the design load is one of the profile bins"
    assert design_pt[0].capture_of_treated == pytest.approx(0.90, abs=2e-3)
    assert 0.3 < r.design.packed_height < 20.0


# --- E111: off-design -----------------------------------------------------
def test_above_design_load_the_excess_is_bypassed(small_result):
    above = [p for p in small_result.points if p.load > 0.75]
    assert above and all(p.bypass_fraction > 0.0 for p in above)
    for p in above:
        # the treated gas still meets the target; the ENGINE does not
        assert p.capture_of_treated == pytest.approx(0.90, abs=2e-3)
        assert p.capture_of_engine < 0.90


def test_turndown_sets_the_solvent_range(small_result):
    r = small_result
    assert r.solvent_max / r.solvent_min == pytest.approx(2.5, rel=1e-12)
    for p in r.points:
        assert p.solvent_flow >= r.solvent_min * (1 - 1e-9)
        assert p.solvent_flow <= r.solvent_max * (1 + 1e-9)


def test_below_turndown_min_solvent_over_captures(small_result):
    low = [p for p in small_result.points if p.mode == "min_solvent"]
    assert low, "the 25 % bin sits below the 2.5:1 turndown in this case"
    for p in low:
        assert p.capture_of_treated > 0.90


def test_shutdown_policy_captures_nothing_below_turndown():
    """Oh et al. report loads below the turndown as outside the operating
    range; with that policy those hours capture nothing."""
    raw = _raw()
    raw["off_design"].update({"n_cells": 8, "below_turndown": "shutdown",
                              "turndown": 1.5})
    raw["operating_profile"]["bins"] = [
        {"load": 0.25, "hours": 100}, {"load": 0.75, "hours": 100}]
    case = Case.from_dict(raw)
    r = pf.evaluate(case, case.engine_map, case.profile, case.off_design)
    off = [p for p in r.points if p.mode == "shutdown"]
    assert off and all(p.co2_captured == 0.0 for p in off)
    assert r.totals["hours_shutdown"] == 100.0


# --- E112: totals ---------------------------------------------------------
def test_profile_totals_are_mass_weighted_sums(small_result):
    r = small_result
    t = r.totals
    base = sum(p.co2_engine * p.hours * 3.6 for p in r.points)
    net = sum(p.net_avoided * p.hours * 3.6 for p in r.points)
    assert t["co2_baseline_t"] == pytest.approx(base, rel=1e-12)
    assert t["net_reduction_profile"] == pytest.approx(net / base, rel=1e-12)
    # and NOT the hour-weighted mean of the per-bin percentages
    naive = (sum(p.net_reduction * p.hours for p in r.points)
             / sum(p.hours for p in r.points))
    assert abs(naive - t["net_reduction_profile"]) > 1e-6


def test_waste_heat_credit_falls_at_low_load(small_result):
    """E46 at every load: a cooler, smaller exhaust gives less carbon-free
    heat, which is part of why low load is expensive."""
    pts = sorted(small_result.points, key=lambda p: p.load)
    assert pts[0].waste_heat_available < pts[-1].waste_heat_available


def test_report_renders(small_result):
    text = pf.report_profile(small_result, "test")
    assert "Over the profile" in text and "NET reduction, profile" in text
