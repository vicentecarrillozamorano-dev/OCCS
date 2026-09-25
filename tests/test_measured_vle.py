"""Cases V1-V2: the VLE against measured data (validation/datasets.md D4-D6).

Two kinds of test. The integrity tests guard the hand-transcribed CSVs; the
record tests re-run the comparison against the committed
validation/results/measured_vle_comparison.json, so a change to the VLE that
moves the agreement with measurement cannot go unnoticed -- the same pattern as
test_oracle.py for the IDAES record.
"""
from __future__ import annotations

import csv
import importlib.util
import json
import math
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "validation" / "data"
RECORD = ROOT / "validation" / "results" / "measured_vle_comparison.json"
SOURCES = {"A2011", "J1995", "KS2007"}


def _rows(name):
    with open(DATA / name, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _comparison():
    spec = importlib.util.spec_from_file_location(
        "measured_vle_comparison", ROOT / "validation" / "measured_vle_comparison.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_every_vle_row_has_a_known_source_and_one_measured_quantity():
    for r in _rows("measured_mea_vle.csv"):
        assert r["source_id"] in SOURCES
        assert r["measured"] in ("p_co2", "P_total")
        # exactly the measured column is filled: a model p_co2 must never sit
        # in the p_co2 column (Aronu's 100-120 degC values are model output)
        filled = "p_co2_kPa" if r["measured"] == "p_co2" else "P_total_kPa"
        other = "P_total_kPa" if filled == "p_co2_kPa" else "p_co2_kPa"
        assert float(r[filled]) > 0.0 and r[other] == ""
        assert 0.0 < float(r["loading"]) < 1.5
        assert 0.10 <= float(r["w_mea"]) <= 0.60


def test_isotherms_are_monotone_except_where_the_source_says_so():
    groups: dict = {}
    for r in _rows("measured_mea_vle.csv"):
        if r["measured"] == "p_co2":
            groups.setdefault((r["source_id"], r["w_mea"], r["T_C"]), []).append(r)
    for key, rows in groups.items():
        rows.sort(key=lambda r: float(r["p_co2_kPa"]))
        for a, b in zip(rows, rows[1:]):
            if float(b["loading"]) < float(a["loading"]):
                assert "non-monotone" in b["note"], (key, b)


def test_heat_rows_are_30_wt_percent_mea_at_the_three_temperatures():
    rows = _rows("measured_mea_dh_abs.csv")
    assert {r["T_C"] for r in rows} == {"40", "80", "120"}
    assert all(r["source_id"] == "KS2007" and r["w_mea"] == "0.30" for r in rows)


@pytest.mark.parametrize("block", ["stored_calibration", "calibration_0_6_idaes"])
def test_committed_record_is_reproduced(block):
    mod = _comparison()
    rec = json.loads(RECORD.read_text(encoding="utf-8"))
    pco2, ptot = mod.load_vle()
    dhs = mod.load_dh()
    assert rec["n_points"] == {"p_co2": len(pco2), "P_total": len(ptot), "dh_abs": len(dhs)}
    was = rec[block]
    now = mod.evaluate(None if block == "stored_calibration" else np.array(was["params"]),
                       pco2, ptot, dhs)
    for region, s in was["p_co2"].items():
        if s.get("n"):
            assert now["p_co2"][region]["mean_ln_residual"] == pytest.approx(
                s["mean_ln_residual"], abs=2e-3), region
    for k, s in was["dh_abs_vs_Kim_Svendsen"].items():
        assert now["dh_abs_vs_Kim_Svendsen"][k]["mean_diff_kJ"] == pytest.approx(
            s["mean_diff_kJ"], abs=0.2), k


def test_the_0_6_findings_still_hold():
    """What the IDAES-fitted calibration of 0.4-0.6 got wrong (theory.md 6.9)."""
    rec = json.loads(RECORD.read_text(encoding="utf-8"))["calibration_0_6_idaes"]
    p = rec["p_co2"]
    # p* too LOW at the lean absorber end, too HIGH at the rich end
    assert p["absorber lean (loading <= 0.25, T <= 70 C)"]["mean_ln_residual"] < -0.15
    assert p["absorber rich (loading >= 0.30, T <= 70 C)"]["mean_ln_residual"] > 0.25
    # heat of absorption fine at 40 degC below saturation, low at 120 degC
    dh = rec["dh_abs_vs_Kim_Svendsen"]
    assert abs(dh["40 C, loading <= 0.45"]["mean_diff_kJ"]) < 5.0
    assert dh["120 C, loading <= 0.45"]["mean_diff_kJ"] < -10.0


def test_the_idaes_target_carries_the_0_6_bias():
    """The bias was inherited from D1, which is why the D1/D2 circularity hid it."""
    rec = json.loads(RECORD.read_text(encoding="utf-8"))
    d1, occs = rec["idaes_D1_vs_measured"], rec["calibration_0_6_idaes"]["p_co2"]
    for region in ("absorber lean (loading <= 0.25, T <= 70 C)",
                   "absorber rich (loading >= 0.30, T <= 70 C)"):
        assert math.copysign(1, d1[region]["mean_ln_residual"]) == math.copysign(
            1, occs[region]["mean_ln_residual"])


def test_the_measured_calibration_removes_the_rich_end_bias():
    p = json.loads(RECORD.read_text(encoding="utf-8"))["stored_calibration"]["p_co2"]
    assert abs(p["absorber rich (loading >= 0.30, T <= 70 C)"]["mean_ln_residual"]) < 0.10
    assert abs(p["fitted range (loading 0.10-0.50, 20-40 wt%)"]["mean_ln_residual"]) < 0.02
    # the lean end is NOT fixed by two offsets; recorded, not hidden
    assert p["absorber lean (loading <= 0.25, T <= 70 C)"]["mean_ln_residual"] < -0.15


def test_stored_offsets_reproduce_the_fit_to_measured_data():
    from occs.properties import mea_speciation as ms
    cal = ms.chemistry()["calibration"]
    assert cal["_target"] == "MEASURED_VLE"
    fit = ms.fit_offsets()
    for k in ("d_ln_K_carbamate_reversion", "d_ln_K_mea_protonation"):
        for c in ("a", "b"):
            assert fit[k][c] == pytest.approx(cal[k][c], abs=2e-4), (k, c)
    # every point of the target is a measured p_CO2 at 30 wt%
    pts = ms.calibration_target()
    assert pts and all(q["source"] in ("A2011", "J1995") and q["w_mea"] == 0.30 for q in pts)


def test_the_idaes_target_stays_selectable():
    from occs.properties import mea_speciation as ms
    assert len(ms.calibration_target("idaes")) == 243
    with pytest.raises(ValueError):
        ms.calibration_target("anchors")


# --------------------------------------------------------------------------
# E68: the calorimetric heat of absorption and the stripper choice
# --------------------------------------------------------------------------
def test_e68_stored_coefficients_reproduce_the_fit():
    from occs.properties import mea_calorimetry as mc
    stored = mc._params()["coefficients_kJ_mol"]
    assert mc.fit()["coefficients_kJ_mol"] == pytest.approx(stored, abs=2e-3)


def test_e68_passes_through_each_isotherm_mean():
    """Three temperatures, three coefficients: the fit must hit the plateau
    mean of each isotherm -- an exact property of the least-squares solution."""
    from occs.properties import mea_calorimetry as mc
    pts = mc.measured_points()
    for T in (313.15, 353.15, 393.15):
        mean = np.mean([q["dh_kJ"] for q in pts if q["T_K"] == T])
        assert mc.dh_absorption(0.3, T) / 1e3 == pytest.approx(mean, abs=0.01)


def test_e68_refuses_to_extrapolate():
    from occs.properties import mea_calorimetry as mc
    for args in ((0.3, 403.15, 0.30), (0.50, 393.15, 0.30), (0.3, 393.15, 0.40)):
        with pytest.raises(ValueError, match="gibbs_helmholtz"):
            mc.dh_absorption(*args)
    assert mc.dh_absorption(0.3, 403.15, strict=False) > mc.dh_absorption(0.3, 393.15)


def test_the_stripper_uses_calorimetry_by_default_and_gibbs_helmholtz_on_request():
    from occs.loop import StripperSpec, solve_loop
    from occs.properties import mea_calorimetry as mc
    from occs.properties import vle
    kw = dict(solvent_mass_flow=10.0, n_mea=10.0 * 0.30 / 0.06108, rich_loading=0.45,
              T_rich=320.0)
    cal = solve_loop(StripperSpec(), **kw)
    gh = solve_loop(StripperSpec(dh_desorption="gibbs_helmholtz"), **kw)
    a = 0.5 * (0.45 + cal.lean_loading)
    assert cal.dh_source == "calorimetric" and gh.dh_source == "gibbs_helmholtz"
    assert cal.dh_absorption == pytest.approx(mc.dh_absorption(a, 393.15))
    assert gh.dh_absorption == pytest.approx(vle.dh_absorption(a, 393.15, 0.30))
    # same lean loading (E70 does not involve the heat), larger duty
    assert cal.lean_loading == gh.lean_loading
    assert cal.dh_absorption > gh.dh_absorption and cal.reboiler_duty > gh.reboiler_duty
    with pytest.raises(ValueError):
        StripperSpec(dh_desorption="anchors")


def test_the_case_file_chooses_the_heat_and_reports_the_default(tmp_path):
    from occs.case import Case, CaseError
    raw = json.loads((ROOT / "cases" / "reference_ship.json").read_text(encoding="utf-8"))
    raw.setdefault("stripper", {}).pop("dh_desorption", None)
    p = tmp_path / "c.json"
    p.write_text(json.dumps(raw), encoding="utf-8")
    c = Case.from_json(p)
    assert c.stripper.dh_desorption == "calorimetric"
    assert any(d.startswith("stripper.dh_desorption") for d in c.defaults_used)
    raw["stripper"]["dh_desorption"] = "Gibbs_Helmholtz"
    p.write_text(json.dumps(raw), encoding="utf-8")
    assert Case.from_json(p).stripper.dh_desorption == "gibbs_helmholtz"
    raw["stripper"]["dh_desorption"] = "anchors"
    p.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(CaseError):
        Case.from_json(p)
