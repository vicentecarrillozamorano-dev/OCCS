"""Case V8: the regeneration loop against the TCM 2015 MEA baseline (dataset D7).

Re-runs validation/tcm_loop_comparison.py and checks it against the committed
record, then pins the two findings stated in validation/datasets.md D7.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / "validation" / "results" / "tcm_loop_comparison.json"


@pytest.fixture(scope="module")
def now() -> dict:
    spec = importlib.util.spec_from_file_location(
        "tcm_loop_comparison", ROOT / "validation" / "tcm_loop_comparison.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.run()


def test_committed_record_is_reproduced(now):
    was = json.loads(RECORD.read_text(encoding="utf-8"))
    assert now["runs"].keys() == was["runs"].keys()
    for k, v in was["runs"].items():
        assert now["runs"][k]["srd_GJ_t"] == pytest.approx(v["srd_GJ_t"], abs=0.01), k


def test_calorimetric_heat_with_the_measured_stripper_top_meets_the_gate(now):
    """The V8 gate, SRD within 10 % of the measured 3.62 GJ/t."""
    r = now["runs"]["measured top, calorimetric"]
    assert abs(r["error_vs_measured"]) < 0.10


def test_the_default_top_approach_overstates_the_stripping_steam(now):
    """Finding: with the 15 K default the packing top sits at 106 degC against
    96 degC measured, the overhead carries ~1.3 mol H2O/mol CO2 against the
    ~0.9 the reflux implies, and the duty is ~20 % high."""
    d = now["runs"]["default top (15 K), calorimetric"]
    assert d["overhead_h2o_per_co2"] > 1.3 * now["measured_overhead_h2o_per_co2_lower_bound"]
    assert d["error_vs_measured"] > 0.15


def test_gibbs_helmholtz_heat_only_looks_right_with_the_wrong_top(now):
    """The E63 heat is ~26 kJ/mol below calorimetry here; with the default top
    it lands near the measured duty by cancelling the steam error, and with the
    measured top it is 12 % low. Pinned so the cancellation stays visible."""
    runs = now["runs"]
    assert abs(runs["default top (15 K), gibbs_helmholtz"]["error_vs_measured"]) < 0.10
    assert runs["measured top, gibbs_helmholtz"]["error_vs_measured"] < -0.08


def test_the_121_degC_sump_is_flagged_as_an_e68_extrapolation(now):
    w = now["runs"]["measured top, calorimetric"]["warnings"]
    assert any("extrapolated" in x for x in w)
