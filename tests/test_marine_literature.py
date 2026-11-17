"""Case V10: published marine OCCS models against occs (datasets D9-D10).

Model-to-model. Re-runs validation/marine_literature_comparison.py, checks the
committed record, and pins the findings stated in validation/datasets.md and
docs/theory.md 6.10.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / "validation" / "results" / "marine_literature_comparison.json"


@pytest.fixture(scope="module")
def now() -> dict:
    spec = importlib.util.spec_from_file_location(
        "marine_literature_comparison", ROOT / "validation" / "marine_literature_comparison.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.run()


@pytest.fixture(scope="module")
def luo(now):
    return now["luo_wang_2017"]


def test_committed_record_is_reproduced(now):
    was = json.loads(RECORD.read_text(encoding="utf-8"))
    for k, v in was["luo_wang_2017"]["loop"].items():
        if isinstance(v, dict):
            assert now["luo_wang_2017"]["loop"][k]["srd_GJ_t_E63"] == pytest.approx(
                v["srd_GJ_t_E63"], abs=0.01), k
    assert now["luo_wang_2017"]["exhaust"] == was["luo_wang_2017"]["exhaust"]
    assert now["guler_ergin_2021"]["exhaust"] == was["guler_ergin_2021"]["exhaust"]


def test_luo_exhaust_co2_is_predicted_from_fuel_and_flow(luo):
    """E1-E4 from their fuel and exhaust flows: CO2 within 3 % of theirs."""
    e = luo["exhaust"]
    assert e["table2_closure_air_plus_fuel_over_exhaust"] == pytest.approx(1.0, abs=1e-3)
    assert e["y_co2_wet_occs"] == pytest.approx(e["y_co2_published"], rel=0.03)
    assert e["co2_kg_s_occs_statutory"] == pytest.approx(
        e["co2_kg_s_published_captured_over_capture"], rel=0.02)


def test_luo_srd_is_bracketed_by_the_loop_with_the_calorimetric_heat(luo):
    """At their loadings and a 5-10 K exchanger approach, the loop with E68
    (extrapolated from 30 to 35 wt%) brackets their SRD from above within
    15 %; with E63 it falls below it -- the same pattern as at the plants."""
    for case in ("case1", "case2"):
        lo = luo["loop"][f"{case}, exchanger 5 K"]
        hi = luo["loop"][f"{case}, exchanger 10 K"]
        pub = lo["srd_published"]
        assert lo["srd_GJ_t_E68_extrapolated_to_35wt"] == pytest.approx(pub, rel=0.05)
        assert hi["srd_GJ_t_E68_extrapolated_to_35wt"] < 1.18 * pub
        assert lo["srd_GJ_t_E63"] < pub


def test_luo_case1_reboiler_needs_the_exhaust_below_the_occs_economizer_limit(luo):
    h = luo["exhaust_heat_MW"]
    assert h["to 170 C"] < h["reboiler_case1_MW"] < h["to 130 C"]
    assert 135.0 < h["exhaust_T_out_needed_C"] < 155.0


def test_luo_case1_net_reduction_falls_when_the_shortfall_is_charged(luo):
    """The finding the occs framing exists for: 73 % capture, 71 % published
    reduction, ~60 % once the 2.18 MWe the plant takes from the ship is paid."""
    n = luo["net_reduction_occs_basis"]
    assert n["case1_occs_basis"] < n["case1_published"] - 0.08
    assert n["case2_occs_basis"] == pytest.approx(n["case2_published"], abs=0.01)


def test_luo_published_balances_close_to_the_stated_tolerance(luo):
    b = luo["published_balances"]
    # the CO2 books: case 2 closes to 2 %, case 1's emitted figure is 7 % high
    assert b["case2"]["co2_emitted_t_trip_from_balance"] == pytest.approx(
        b["case2"]["co2_emitted_t_trip_published"], rel=0.03)
    assert 1.03 < b["case1"]["co2_emitted_t_trip_published"] / b["case1"][
        "co2_emitted_t_trip_from_balance"] < 1.10
    # the solvent books do not close: loadings x L/G miss the captured CO2 by ~10 %
    for c in ("case1", "case2"):
        ratio = b[c]["co2_kg_s_from_loadings_and_L_over_G"] / b[c]["co2_kg_s_published"]
        assert 0.85 < ratio < 1.15 and abs(ratio - 1) > 0.05, c
    # SRD = Q/m holds as printed
    for c in ("case1", "case2"):
        published = luo["loop"][f"{c}, exchanger 5 K"]["srd_published"]
        assert b[c]["srd_check_Q_over_m"] == pytest.approx(published, abs=0.01)


def test_guler_implied_capture_and_waste_heat(now):
    g = now["guler_ergin_2021"]
    assert 0.55 < g["implied_capture_fraction_statutory"] < 0.62
    # the economizer heat would cover ~7.8 GJ/t: waste heat alone does not
    # explain a capture limit near 58 % unless most of it is used elsewhere
    assert g["srd_if_all_egb_heat_went_to_the_reboiler_GJ_t"] > 6.0


def test_published_conditioning_energies_bracket_the_occs_input():
    """Compression to 100 bar dense (Luo) < liquefaction at 17.5 bar / -24 C
    (Guler) < the occs default input at 7 bar / -49 C: the ordering the
    storage temperatures predict."""
    rec = json.loads(RECORD.read_text(encoding="utf-8"))
    luo_c = rec["luo_wang_2017"]["specific_energy_kWh_per_t"]["compression_to_100_bar_case1"]
    gul_l = rec["guler_ergin_2021"]["specific_energy_kWh_per_t"]["liquefaction_17_5_bar_minus_24_C"]
    assert luo_c < gul_l < 226.0
