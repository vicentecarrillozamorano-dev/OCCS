"""Release 0.8 (tug study): storage modes E55-E58 and plant layout E150-E155."""

from __future__ import annotations

import math
from dataclasses import replace
from pathlib import Path

import pytest

from occs import Case, layout, storage
from occs.case import CaseError

ROOT = Path(__file__).resolve().parents[1]
TUG = ROOT / "cases" / "tug_man_d2676_478kW.json"
TUG_CONST = ROOT / "cases" / "tug_man_d2676_478kW_afr_const.json"


# ----------------------------------------------------------------- E55-E58
def test_saturation_table_nodes_and_range():
    P, rho = storage.co2_saturation(273.15)
    assert P == pytest.approx(34.851e5) and rho == pytest.approx(927.9)
    P20, _ = storage.co2_saturation(293.15)
    assert P20 > P                                   # monotone
    with pytest.raises(ValueError):
        storage.co2_saturation(310.0)                # above the table: error


def test_compression_work_bounds():
    T = 298.15
    w1, n1 = storage.compression_work(1e5, 3e5, T_in=T, eta_is=1.0, r_max=3.5)
    assert n1 == 1
    # intercooled polytropic work exceeds the isothermal minimum ...
    w_iso = 8.314462618 * T / 0.04401 * math.log(60.0)
    w, n = storage.compression_work(1e5, 60e5, T_in=T, eta_is=1.0, r_max=3.5)
    assert w > w_iso
    # ... and tends to it with many stages
    w_many, _ = storage.compression_work(1e5, 60e5, T_in=T, eta_is=1.0, r_max=1.01)
    assert w_many == pytest.approx(w_iso, rel=2e-3)
    assert storage.compression_work(2e5, 1e5, T_in=T) == (0.0, 0)


def test_vessel_mass_scales_with_pressure():
    a = storage.vessel_mass_per_volume(10e5)
    b = storage.vessel_mass_per_volume(20e5)
    assert b == pytest.approx(2 * a)


def test_peng_robinson_limits():
    T = 298.15
    ideal = 1e3 * 0.04401 / (8.314462618 * T)
    assert storage.co2_gas_density(T, 1e3) == pytest.approx(ideal, rel=1e-3)
    # saturated vapour at 20 degC, 57.29 bar: 194 kg/m3 (NIST); PR within 5 %
    assert storage.co2_gas_density(293.15, 57.29e5) == pytest.approx(194.2, rel=0.05)


def test_refrigerated_mode_is_the_old_behaviour():
    spec = storage.StorageSpec(voyage_duration=86400.0)
    r = storage.size_storage(spec, 0.05)
    assert r.liquefaction_power == pytest.approx(spec.specific_power * 0.05)
    assert r.tank_volume == pytest.approx(0.05 * 86400 / 1150.0 / 0.95)
    assert r.mode == "refrigerated"


def test_pressurised_trades_power_for_steel():
    ref = storage.size_storage(storage.StorageSpec(voyage_duration=86400.0), 0.05)
    pre = storage.size_storage(
        storage.StorageSpec(voyage_duration=86400.0, mode="pressurised",
                            T_condense=293.15), 0.05)
    assert pre.liquefaction_power < ref.liquefaction_power
    assert pre.tank_volume > ref.tank_volume
    assert pre.tank_mass_empty > ref.tank_mass_empty
    assert pre.storage_P > storage.co2_saturation(293.15)[0]


def test_unknown_storage_mode_is_refused():
    with pytest.raises(ValueError):
        storage.StorageSpec(mode="cryogenic")


def test_old_cases_list_no_new_storage_defaults():
    c = Case.from_json(ROOT / "cases" / "small_vessel_500kW.json")
    assert c.storage.mode == "refrigerated"
    assert not [d for d in c.defaults_used if "T_condense" in d]


# ----------------------------------------------------------------- E150-E155
def test_column_height_allowances():
    s = layout.LayoutSpec()
    H, nb, hs = layout.column_height(s.bed_max, 0.6, 0.0, s, wash=False)
    assert nb == 1 and hs == s.h_sump_min
    assert H == pytest.approx(s.bed_max + s.h_sump_min + s.h_distributor + s.h_top)
    H2, nb2, _ = layout.column_height(s.bed_max + 0.1, 0.6, 0.0, s, wash=True)
    assert nb2 == 2 and H2 > H + s.h_wash


def test_shell_mass_analytic():
    s = layout.LayoutSpec(internals_fraction=0.0)
    D, H = 1.0, 10.0
    expect = s.rho_steel * s.wall_thickness * (math.pi * D * H + 2.2 * math.pi / 4)
    assert layout.shell_mass(D, H, s) == pytest.approx(expect)


def test_exchanger_area_definition():
    it = layout.exchanger("x", 100e3, 1000.0, 10.0, 50.0, 20.0)
    assert it.volume == pytest.approx(10.0 / 50.0)
    assert it.dry_mass == pytest.approx(200.0)


def test_lmtd_refuses_a_cross():
    with pytest.raises(ValueError):
        layout.lmtd(-1.0, 5.0)


@pytest.fixture(scope="module")
def tug_layout():
    case = Case.from_json(TUG)
    return case, layout.evaluate(case)


def test_layout_totals_are_sums(tug_layout):
    _, lay = tug_layout
    s = lay.spec
    assert lay.dry_mass == pytest.approx(sum(i.dry_mass for i in lay.items))
    assert lay.plan_area == pytest.approx(
        s.access_factor * sum(i.plan_area for i in lay.items))
    assert lay.volume == pytest.approx(
        s.access_factor * sum(i.plan_area * i.height for i in lay.items))
    assert lay.envelope_height == max(i.height for i in lay.items)
    assert lay.operating_mass >= lay.dry_mass
    names = [i.name for i in lay.items]
    assert names[0] == "Absorber" and "CO2 tank" in names
    # the absorber is the tallest item of a small plant
    assert lay.items[0].height == lay.envelope_height


def test_vessel_limits_are_checked(tug_layout):
    case, _ = tug_layout
    v = layout.VesselLimits(free_height=4.0, admissible_mass=1e9,
                            enclosed_volume=1e4)
    lay = layout.evaluate(case, vessel=v)
    assert lay.checks["height_m"][2] is False
    assert lay.checks["operating_mass_kg"][2] is True
    assert any("height_m" in w for w in lay.warnings)


def test_layout_section_units_enforced():
    import json
    raw = json.loads(TUG.read_text(encoding="utf-8"))
    raw["layout"] = {"h_wash": 1.5}                   # no unit
    with pytest.raises(CaseError):
        Case.from_dict(raw)
    raw["layout"] = {"not_an_input": 1}
    with pytest.raises(CaseError):
        Case.from_dict(raw)


# ----------------------------------------------------------------- tug cases
def test_tug_cases_differ_only_in_excess_air():
    a, b = Case.from_json(TUG), Case.from_json(TUG_CONST)
    full_a, full_b = a.engine_map.operating_point(1.0), b.engine_map.operating_point(1.0)
    assert full_a.exhaust.y["CO2"] == pytest.approx(full_b.exhaust.y["CO2"])
    lo_a, lo_b = a.engine_map.operating_point(0.1), b.engine_map.operating_point(0.1)
    assert lo_b.exhaust.y["CO2"] > lo_a.exhaust.y["CO2"]       # richer at idle
    assert lo_a.co2_stoichiometric == pytest.approx(lo_b.co2_stoichiometric)
    assert a.storage.mode == "pressurised"
    assert a.profile.total_hours == pytest.approx(2600.0)
