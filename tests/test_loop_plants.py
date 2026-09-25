"""Case V8: the regeneration loop against two plants (datasets D7, D8).

Re-runs validation/loop_plant_comparison.py, checks it against the committed
record, and pins the findings stated in validation/datasets.md D7-D8 and
docs/theory.md 6.9.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / "validation" / "results" / "loop_plant_comparison.json"


@pytest.fixture(scope="module")
def now() -> dict:
    spec = importlib.util.spec_from_file_location(
        "loop_plant_comparison", ROOT / "validation" / "loop_plant_comparison.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.run()


def test_committed_record_is_reproduced(now):
    was = json.loads(RECORD.read_text(encoding="utf-8"))
    for k, v in was["tcm"]["runs"].items():
        assert now["tcm"]["runs"][k]["srd_GJ_t"] == pytest.approx(v["srd_GJ_t"], abs=0.01), k
    for e, block in was["notz"]["experiments"].items():
        for k, v in block["runs"].items():
            got = now["notz"]["experiments"][e]["runs"][k]["srd_GJ_t"]
            assert got == pytest.approx(v["srd_GJ_t"], abs=0.01), (e, k)


def test_the_default_top_approach_lies_inside_the_band_the_plants_imply(now):
    """Overhead water per CO2 implies a top approach of ~9 K (Notz exp 1),
    ~14 K (Notz exp 2) and at most ~20 K (TCM, whose reflux is a lower bound
    on the water). The default must sit inside that band; 25 K is outside it,
    which is why the default was NOT moved to TCM's sump-to-overhead 25 K."""
    implied = [e["implied_top_approach_K"] for e in now["notz"]["experiments"].values()]
    upper = now["tcm"]["implied_top_approach_K_upper_bound"]
    assert all(v is not None for v in implied) and upper is not None
    assert 7.0 < min(implied) and max(implied) < upper < 22.0
    assert min(implied) <= now["default_top_approach_K"] <= upper
    assert upper < 25.0


def test_notz_duty_is_reproduced_within_the_stated_exchanger_approach(now):
    """The paper gives the rich-lean hot-side difference only as 5-10 K; with
    the default top approach the measured duty is reached within 5 % at one
    end of that range for both experiments."""
    for e, block in now["notz"]["experiments"].items():
        errs = [abs(r["error_vs_measured"]) for k, r in block["runs"].items() if "top 15 K" in k]
        assert min(errs) < 0.05, e


def test_desorption_term_is_within_ten_percent_of_the_authors_balance(now):
    """E68 at the reboiler temperature against Notz's desorption term (2.35 and
    2.27 GJ/t): occs is 5-8 % high, since desorption happens over the whole
    column at lower temperature than the sump."""
    for e, block in now["notz"]["experiments"].items():
        measured = now["notz"]["measured"][e]["desorption_GJ_t"]
        for r in block["runs"].values():
            assert 1.0 < r["terms_GJ_t"]["desorption"] / measured < 1.10, e


def test_hard_stripping_steam_is_underpredicted(now):
    """Known limitation: E72 sets the steam from the pinch at the stripper TOP
    only. At Notz exp 1 (lean 0.267) the authors attribute 1.76 GJ/t to
    stripping steam; the loop gives ~1.0 with the default approach."""
    block = now["notz"]["experiments"]["exp1"]
    steam = block["runs"]["exchanger 5 K, top 15 K"]["terms_GJ_t"]["stripping_steam"]
    assert steam < 0.7 * now["notz"]["measured"]["exp1"]["steam_GJ_t"]


def test_tcm_with_the_measured_top_is_within_ten_percent_but_by_compensation(now):
    t = now["tcm"]
    r = t["runs"]["measured top, calorimetric"]
    assert abs(r["error_vs_measured"]) < 0.10
    # ...while carrying less overhead water than the reflux alone implies
    assert r["overhead_h2o_per_co2"] < t["measured_overhead_h2o_per_co2_lower_bound"]
    assert any("extrapolated" in x for x in r["warnings"])     # 121 degC sump, E68 ends at 120
