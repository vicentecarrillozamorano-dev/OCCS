"""Case-file and chain corrections of release 0.5.

Each test pins a defect the 0.5 review found, so it cannot come back.
"""

import json
from pathlib import Path

import pytest

from occs import chain
from occs.case import Case, CaseError

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "cases" / "reference_ship.json"


def _raw():
    with open(REF, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _absorber_only(raw):
    for k in ("membrane", "membrane_cascade"):
        raw.pop(k, None)
    return raw


def test_bare_number_for_a_dimensional_input_is_refused():
    """Through 0.4, 3.6 here meant 3.6 J/kg and the ship captured for free."""
    raw = _raw()
    raw["absorber"]["q_reboiler_specific"] = 3.6
    with pytest.raises(CaseError, match="no unit"):
        Case.from_dict(raw)


def test_bare_number_for_a_dimensionless_input_is_accepted():
    raw = _raw()
    raw["absorber"]["capture_fraction"] = 0.6
    Case.from_dict(raw)


def test_approach_temperature_in_degC_is_refused():
    """to_si would add 273.15 to a 10 K approach."""
    raw = _raw()
    raw["stripper"]["cross_exchanger_approach"] = [10, "degC"]
    with pytest.raises(CaseError, match="DIFFERENCE"):
        Case.from_dict(raw)


def test_loop_mode_without_a_stripper_is_refused():
    """Through 0.4 this made regeneration heat free: net 48 % instead of 26."""
    raw = _raw()
    del raw["stripper"]
    with pytest.raises(CaseError, match="stripper"):
        Case.from_dict(raw)


def test_stripper_and_absorber_are_one_solvent():
    raw = _raw()
    raw["stripper"]["mea_mass_fraction"] = 0.40
    with pytest.raises(CaseError, match="one solvent"):
        Case.from_dict(raw)
    raw = _raw()
    del raw["stripper"]["mea_mass_fraction"]
    del raw["stripper"]["cp_solvent"]
    raw["absorber"]["mea_mass_fraction"] = 0.35
    case = Case.from_dict(raw)
    assert case.stripper.mea_mass_fraction == 0.35


def test_unknown_or_lowercase_fuel_names():
    raw = _raw()
    raw["utilities"]["aux_fuel"] = "mgo"
    assert Case.from_dict(raw).utilities.aux_fuel == "MGO"
    raw["utilities"]["aux_fuel"] = "diesel"
    with pytest.raises(CaseError, match="not a known fuel"):
        Case.from_dict(raw)


def test_every_default_used_is_recorded():
    case = Case.from_dict(_raw())
    assert "ambient.relative_humidity = 0.3" in case.defaults_used
    assert not any(d.startswith("utilities.electrical_margin")
                   for d in case.defaults_used)


@pytest.fixture(scope="module")
def absorber_result():
    case = Case.from_dict(_absorber_only(_raw()))
    return case, chain.run(case)["absorber"]


def test_blower_moves_the_quenched_gas_not_the_hot_exhaust(absorber_result):
    """Through 0.4 the blower was sized on the 340 degC raw exhaust."""
    _, r = absorber_result
    v_quenched = r.quench.gas_out.volumetric_flow
    expected = v_quenched * r.dP_total / 0.7
    assert r.blower_power == pytest.approx(expected, rel=1e-9)
    assert r.engine.exhaust.volumetric_flow > 1.5 * v_quenched


def test_waste_heat_credit_is_bounded_by_the_spare_steam(absorber_result):
    case, r = absorber_result
    en = r.energy
    u = case.utilities
    assert en.thermal_from_waste_heat == pytest.approx(
        min(u.steam_capacity * u.dh_steam, en.waste_heat_available,
            en.thermal_duty), rel=1e-9)
    assert en.thermal_from_boiler == pytest.approx(
        en.thermal_duty - en.thermal_from_waste_heat, rel=1e-9)


def test_lean_cooler_is_booked_and_the_adiabatic_column_books_none(absorber_result):
    _, r = absorber_result
    assert r.capture.cooling_duty == 0.0
    assert r.loop.lean_cooler_duty > 0.0


def test_default_baseline_is_the_physical_exhaust_co2():
    """So that captured / baseline IS the capture fraction."""
    raw = _absorber_only(_raw())
    del raw["engine"]["baseline_co2"]
    r = chain.run(Case.from_dict(raw))["absorber"]
    assert r.energy.co2_baseline == pytest.approx(
        r.engine.co2_stoichiometric, rel=1e-12)
    assert r.energy.co2_captured / r.energy.co2_baseline == pytest.approx(
        r.capture.capture_fraction, rel=1e-9)
