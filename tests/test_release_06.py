"""Release 0.6: every new equation and interface has a test here."""

from __future__ import annotations

import csv
import math
from dataclasses import replace
from pathlib import Path

import pytest

from occs import Case, run
from occs.capture.absorber_ntu import ScreeningAbsorber

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "cases"
SMALL = CASES / "small_vessel_500kW.json"
REF = CASES / "reference_ship.json"


# --------------------------------------------------------------------- E12c
def test_integral_ntu_reduces_to_logmean_for_straight_dilute_lines():
    y_in, y_out = 2.0e-3, 2.0e-4
    # straight equilibrium line in y, not through the origin
    b, m = 5.0e-5, 0.35

    def y_star(y):
        return b + m * (y - y_out)

    n_int, df_min, _ = ScreeningAbsorber.n_og_integral(y_in, y_out, y_star)
    n_lm = ScreeningAbsorber.n_og_logmean(y_in, y_out, y_star(y_in), y_star(y_out))
    # the only difference is the (1-y)^-2 factor, < 0.5 % at y <= 0.2 %
    assert n_int == pytest.approx(n_lm, rel=5e-3)
    assert df_min > 0.0


def test_integral_ntu_detects_an_interior_pinch_logmean_cannot_see():
    y_in, y_out = 0.06, 0.006

    mid = 0.5 * (y_in + y_out)

    def y_star(y):   # curved: the driving force dips below zero half way up
        return y - (-1e-4 + (y - mid) ** 2)

    # both ends have positive driving force ...
    assert y_in - y_star(y_in) > 0 and y_out - y_star(y_out) > 0
    # ... so the log-mean form is satisfied, but the integral finds the pinch
    ScreeningAbsorber.n_og_logmean(y_in, y_out, y_star(y_in), y_star(y_out))
    with pytest.raises(ValueError, match="INTERIOR"):
        ScreeningAbsorber.n_og_integral(y_in, y_out, y_star)


def test_integral_is_default_and_logmean_is_reported_alongside():
    c = Case.from_json(REF)
    r = run(replace(c, membrane=None, cascade=None))["absorber"]
    d = r.capture.detail
    assert d["ntu_method"] == "integral"
    assert d["min_driving_force"] > 0.0
    # curvature and the solute-free basis move the height by less than 15 %
    lm = run(replace(c, membrane=None, cascade=None,
                     absorber=replace(c.absorber, ntu_method="logmean")))
    z_lm = lm["absorber"].capture.detail["packed_height"]
    assert abs(d["packed_height"] / z_lm - 1.0) < 0.15


# --------------------------------------------------------------------- E39b
def _small_cascade_case(sel=30.0, acc="anderson"):
    c = Case.from_json(SMALL)
    r = Case.from_json(REF)
    casc = replace(r.cascade, recycle_accelerator=acc,
                   permeance=replace(r.cascade.permeance, sel_co2_n2=sel,
                                     sel_co2_o2=sel / 3))
    return replace(c, absorber=None, membrane=None, cascade=casc, stripper=None)


def test_anderson_and_picard_reach_the_same_cascade_fixed_point():
    a = run(_small_cascade_case(acc="anderson"))["cascade"].capture.detail
    p = run(_small_cascade_case(acc="picard"))["cascade"].capture.detail
    assert a["recovery"] == pytest.approx(p["recovery"], rel=1e-6)
    assert a["purity_dry"] == pytest.approx(p["purity_dry"], rel=1e-6)
    assert a["recycle_iterations"] < p["recycle_iterations"] / 5


def test_anderson_converges_where_picard_did_not():
    d = run(_small_cascade_case(sel=100.0))["cascade"].capture.detail
    assert d["recycle_iterations"] < 200
    assert 0.0 < d["recovery"] < 1.0


# ------------------------------------------------------------------ E47-E48
def test_pump_formulas():
    from occs.auxiliaries import AuxiliarySpec, cooling_water, solvent_pumps

    s = AuxiliarySpec(line_losses=1e5, pump_efficiency=0.5, rho_solvent=1000.0)
    rich, lean = solvent_pumps(s, solvent_mass_flow=1.0, absorber_height=10.0,
                               P_absorber=1e5, P_stripper=2e5)
    g = 9.80665
    assert rich == pytest.approx(1e-3 * (1e5 + 1000 * g * 10 + 1e5) / 0.5)
    assert lean == pytest.approx(1e-3 * max(1000 * g * 10 + 1e5 - 1e5, 1e5) / 0.5)
    w, v = cooling_water(AuxiliarySpec(), 1e6)
    assert v == pytest.approx(1e6 / (1025 * 3990 * 10))
    assert w == pytest.approx(v * 2.5e5 / 0.7)
    assert solvent_pumps(AuxiliarySpec(charge_pumps=False), solvent_mass_flow=1,
                         absorber_height=1, P_absorber=1, P_stripper=1) == (0, 0)


def test_pumps_are_charged_in_the_chain():
    c = replace(Case.from_json(SMALL), membrane=None, cascade=None)
    on = run(c)["absorber"]
    off = run(replace(c, auxiliaries=replace(c.auxiliaries,
                                             charge_pumps=False)))["absorber"]
    assert on.auxiliaries.total > 0.0
    assert on.energy.electrical_duty == pytest.approx(
        off.energy.electrical_duty + on.auxiliaries.total, rel=1e-9)
    assert on.energy.net_reduction < off.energy.net_reduction


# ---------------------------------------------------------------------- E4b
def test_measured_single_point_reproduces_the_combustion_point():
    c = Case.from_json(REF)
    base = run(replace(c, membrane=None, cascade=None))["absorber"]
    ex = base.engine.exhaust
    e = replace(c.engine, exhaust=ex, exhaust_mass_flow=None, lam=None)
    meas = run(replace(c, engine=e, membrane=None, cascade=None))["absorber"]
    assert meas.engine.m_fuel == pytest.approx(base.engine.m_fuel, rel=1e-12)
    assert meas.engine.lam == pytest.approx(base.engine.lam, rel=1e-9)
    assert meas.energy.net_reduction == pytest.approx(
        base.energy.net_reduction, rel=1e-9)


def test_measured_engine_section_parses():
    raw = {
        "name": "t", "engine": {
            "shaft_power": [375, "kW"], "fuel": "MGO",
            "exhaust": {"mass_flow": [2600, "kg/h"], "T": [410, "degC"],
                        "composition": {"CO2": [6.3, "mol%"],
                                        "H2O": [6.7, "mol%"],
                                        "O2": [11.0, "mol%"],
                                        "N2": [76.0, "mol%"]}}},
        "membrane": {},
    }
    c = Case.from_dict(raw)
    assert c.engine.exhaust.y["CO2"] == pytest.approx(0.063, rel=1e-9)
    assert c.engine.sfoc is None
    r = run(c)["membrane"]
    assert r.engine.m_fuel > 0.0


# ------------------------------------------------------------- public API
@pytest.fixture(scope="module")
def evaluator():
    from occs import profile as pf

    c = Case.from_json(SMALL)
    ev = pf.ProfileEvaluator(c, c.engine_map, c.profile, c.off_design)
    return c, ev, ev.design()


def test_column_profile_public_api(evaluator):
    _, ev, design = evaluator
    prof = ev.column_profile(design, n_cells=24)
    assert len(prof.z) == 24
    assert all(b > a for a, b in zip(prof.z, prof.z[1:]))
    assert prof.y_co2[0] > prof.y_co2[-1]            # gas cleaned upward
    assert prof.loading[0] > prof.loading[-1]        # rich at the bottom
    assert 0.85 < prof.capture < 0.95
    assert set(prof.as_columns()) >= {"z", "T_liquid", "hatta"}


# ------------------------------------------------------------ E113-E114
def test_lag_is_exact_for_a_step():
    from occs.timeseries import lag

    out = lag([0.0, 1.0, 1.0], [0.0, 100.0, 100.0], tau=100.0)
    assert out[1] == pytest.approx(1 - math.exp(-1))
    assert out[2] == pytest.approx(1 - math.exp(-2))


def test_windowing_conserves_species_moles():
    from occs.timeseries import windows_from_rows

    rows = [{"time_s": 60.0 * k, "exhaust_mass_flow_kg_h": 2000.0 + 50 * k,
             "T_exhaust_C": 400.0, "y_CO2": 6.0 + 0.1 * k, "y_H2O": 6.0,
             "y_O2": 12.0 - 0.1 * k, "y_N2": 76.0} for k in range(10)]
    wins = windows_from_rows(rows, window=600.0)
    assert len(wins) == 1
    from occs.timeseries import _row_exhaust

    n_co2 = sum(_row_exhaust(r, 101325.0).species_molar_flow("CO2") * 60.0
                for r in rows) / 600.0
    assert wins[0].exhaust.species_molar_flow("CO2") == pytest.approx(n_co2)


def test_constant_series_equals_a_one_bin_profile(evaluator):
    from occs.profile import OperatingProfile, ProfileBin
    from occs.timeseries import evaluate_series

    c, ev, design = evaluator
    rows = [{"time_s": 600.0 * k, "load": 0.5} for k in range(4)]
    s = evaluate_series(c, rows, window=600.0, design=design)
    one = ev.run_operating_points(
        design, [(ProfileBin(load=0.5, hours=1.0),
                  c.engine_map.operating_point(0.5))])
    assert s.profile.totals["net_reduction_profile"] == pytest.approx(
        one.totals["net_reduction_profile"], rel=1e-6)


# --------------------------------------------------------------------- E115
def test_map_export_roundtrip(tmp_path, evaluator):
    from scipy.io import loadmat

    from occs.export import mea_map, write_map

    c, _, design = evaluator
    m = mea_map(c, [0.25, 0.5, 0.75, 1.0], design=design)
    assert list(m["load"]) == [0.25, 0.5, 0.75, 1.0]
    assert all(m["P_el_W"] > 0)
    got = loadmat(write_map(m, tmp_path / "m.mat"))
    assert got["Q_reb_W"].ravel() == pytest.approx(m["Q_reb_W"])
    p = write_map(m, tmp_path / "m.csv")
    rows = list(csv.DictReader(open(p)))
    assert len(rows) == 4 and "mdot_CO2_captured_kg_s" in rows[0]


# ------------------------------------------------------------ E120-E125
def test_crf_and_scaling():
    from occs.economics import crf, scaled_cost

    assert crf(0.08, 15) == pytest.approx(0.116830, rel=1e-5)
    assert crf(0.0, 10) == pytest.approx(0.1)
    item = (100.0, 10.0, 0.6, "u")
    assert scaled_cost(item, 20.0) == pytest.approx(100.0 * 2 ** 0.6)


def test_cost_per_tonne_identity():
    from occs.economics import EconomicsSpec, evaluate_chain

    c = replace(Case.from_json(SMALL), membrane=None, cascade=None)
    r = run(c)["absorber"]
    x = evaluate_chain(r, EconomicsSpec())
    total = x.annual_capex + x.opex_gross
    assert x.cost_per_t_avoided == pytest.approx(total / x.annual_net_avoided_t)
    assert x.cost_per_t_captured < x.cost_per_t_avoided


def test_economics_section_parses():
    raw = dict(__import__("json").load(open(SMALL)))
    raw["economics"] = {"fuel_price_aux": 900, "items": {
        "absorber": {"C_ref_USD": 1e5, "S_ref": 5, "exponent": 0.7}}}
    c = Case.from_dict(raw)
    assert c.economics.fuel_price_aux == 900
    assert c.economics.items["absorber"][:3] == (1e5, 5.0, 0.7)


# ------------------------------------------------------------ E130-E133
def test_lca_balance_identity():
    from occs.lca import evaluate_chain

    c = replace(Case.from_json(SMALL), membrane=None, cascade=None)
    r = run(c)["absorber"]
    x = evaluate_chain(r, c)
    assert x.benefit_t == pytest.approx(
        x.captured_t - x.parasitic_ttw_t - x.wtt_t - x.solvent_t - x.embodied_t)
    assert x.benefit_t < x.captured_t - x.parasitic_ttw_t


# ---------------------------------------------------------------- E102
def test_henry_law_is_accurate_at_flue_gas_partial_pressure():
    from occs.diagnostics import henry_check, second_virial

    b = second_virial("CO2", "CO2", 313.15) * 1e6
    assert -125.0 < b < -95.0                  # cm3/mol, CO2 at 40 degC
    h = henry_check({"CO2": 0.06, "N2": 0.83, "O2": 0.11})
    assert h.phi_co2 < 1.0
    assert h.law_error < 0.01
    assert h.x_co2_water < 1e-3                # infinitely dilute


# ---------------------------------------------------------------- E116
def test_effective_kga_explains_most_of_the_height_gap():
    from occs.diagnostics import compare_screening_rate

    k = compare_screening_rate(Case.from_json(SMALL))
    assert k.kga_node_min <= k.kga_effective <= k.kga_node_max
    assert k.kga_effective < k.kga_lumped
    gap = k.height_rate - k.height_screening
    left = k.height_rate - k.height_screening_with_effective
    assert abs(left) < 0.5 * abs(gap)


# ---------------------------------------------------------------- pfd
def test_pfd_writes_svg(tmp_path):
    from occs.pfd import write_pfds

    c = replace(Case.from_json(SMALL), membrane=None, cascade=None)
    out = write_pfds(c, tmp_path)
    assert out and out[0].read_text(encoding="utf-8").startswith("<svg")
