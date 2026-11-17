"""Case V1/V2 of validation/verification_matrix.md: the occs VLE against MEASURED data.

Datasets (validation/datasets.md D4-D6), transcribed by hand from the papers:

  data/measured_mea_vle.csv     Aronu et al. (2011, corrigendum 2012) and
                                Jou, Mather & Otto (1995): p*_CO2 vs loading;
                                Aronu's 100-120 degC points as TOTAL pressure
  data/measured_mea_dh_abs.csv  Kim & Svendsen (2007): differential heat of
                                absorption, 30 wt% MEA, 40/80/120 degC

Three questions, answered in that order:

  1. How far is the STORED calibration (fitted to measured p* since 0.7) from
     measurement, by operating region -- and how far was the 0.4-0.6 one,
     fitted to the IDAES surface D1?
  2. How far is the IDAES surface D1 itself from the same measurements? If D1
     is biased, the circularity of datasets.md D2 hides it.
  3. How does the heat of absorption compare with calorimetry: the
     Gibbs-Helmholtz prediction (E63) of each calibration, and the
     calorimetric fit E68 the stripper uses by default?

Run from the repository root:   python validation/measured_vle_comparison.py
Writes validation/results/measured_vle_comparison.json.
"""
from __future__ import annotations

import csv
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

from occs.properties import mea_speciation as ms
from occs.properties.gas import psat_h2o

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
OUT = HERE / "results" / "measured_vle_comparison.json"

# region definitions follow mea_speciation.calibration_residuals, so the numbers
# are comparable with the committed record against D1
REGIONS = {
    "absorber lean (loading <= 0.25, T <= 70 C)":
        lambda r: r["loading"] <= 0.25 and r["T_K"] <= 343.15,
    "absorber rich (loading >= 0.30, T <= 70 C)":
        lambda r: r["loading"] >= 0.30 and r["T_K"] <= 343.15,
    "hot (T > 70 C)": lambda r: r["T_K"] > 343.15,
}
FITTED = lambda r: 0.10 <= r["loading"] <= 0.50 and 0.20 <= r["w_mea"] <= 0.40  # noqa: E731


def load_vle() -> tuple[list[dict], list[dict]]:
    """(p_co2 points, total-pressure points), inside the model's validity."""
    v = ms.chemistry()["validity"]
    pco2, ptot = [], []
    with open(DATA / "measured_mea_vle.csv", newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            r = {"source": row["source_id"], "w_mea": float(row["w_mea"]),
                 "T_K": float(row["T_C"]) + 273.15, "loading": float(row["loading"])}
            if not (v["loading"][0] <= r["loading"] <= v["loading"][1]
                    and v["T_K"][0] <= r["T_K"] <= v["T_K"][1]
                    and v["mea_mass_fraction"][0] <= r["w_mea"] <= v["mea_mass_fraction"][1]):
                continue
            if row["measured"] == "p_co2":
                r["p_co2_Pa"] = 1e3 * float(row["p_co2_kPa"])
                pco2.append(r)
            else:
                r["P_total_Pa"] = 1e3 * float(row["P_total_kPa"])
                ptot.append(r)
    return pco2, ptot


def load_dh() -> list[dict]:
    out = []
    with open(DATA / "measured_mea_dh_abs.csv", newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["note"].startswith("first point"):
                continue          # the authors omit these; so do we
            out.append({"run": row["run"], "w_mea": float(row["w_mea"]),
                        "T_K": float(row["T_C"]) + 273.15,
                        "loading": float(row["loading"]),
                        "dh_kJ": float(row["dh_diff_kJ_mol"])})
    return out


# --------------------------------------------------------------------------
# model evaluations, with the stored calibration or a trial one
# --------------------------------------------------------------------------
def _speciate(r, params):
    off = None if params is None else ms._offsets_from_params(params, r["T_K"], 313.15)
    return ms.speciate(r["T_K"], r["w_mea"], r["loading"], offsets=off, strict=False)


def p_star(r, params=None) -> float:
    return ms.henry_co2_water(r["T_K"]) * _speciate(r, params).x["CO2"]


def p_total(r, params=None) -> float:
    """p*_CO2 + Raoult water over the TRUE water mole fraction; MEA neglected
    (< 1 % of P at 120 degC). The water term is itself a model (ideal)."""
    s = _speciate(r, params)
    return ms.henry_co2_water(r["T_K"]) * s.x["CO2"] + s.x_h2o * psat_h2o(r["T_K"])


def dh(r, params=None, dT=10.0) -> float:
    lo, hi = dict(r, T_K=r["T_K"] - dT), dict(r, T_K=r["T_K"] + dT)
    d = math.log(p_star(hi, params)) - math.log(p_star(lo, params))
    return -ms.R_GAS * d / (1 / hi["T_K"] - 1 / lo["T_K"]) / 1e3


def stats(res: list[float]) -> dict:
    a = np.array(res)
    if a.size == 0:
        return {"n": 0}
    return {"n": int(a.size),
            "mean_ln_residual": round(float(a.mean()), 4),
            "rms_ln_residual": round(float(np.sqrt((a ** 2).mean())), 4),
            "median_rel_error": round(float(np.median(np.abs(np.exp(a) - 1))), 4),
            "max_rel_error": round(float(np.abs(np.exp(a) - 1).max()), 4)}


def by_region(points, resid) -> dict:
    out = {name: stats([e for p, e in zip(points, resid) if sel(p)])
           for name, sel in REGIONS.items()}
    for src in sorted({p["source"] for p in points}):
        out[f"source {src}"] = stats([e for p, e in zip(points, resid) if p["source"] == src])
    out["fitted range (loading 0.10-0.50, 20-40 wt%)"] = stats(
        [e for p, e in zip(points, resid) if FITTED(p)])
    out["all"] = stats(resid)
    return out


# --------------------------------------------------------------------------
# the IDAES surface D1 at the measured points (question 2)
# --------------------------------------------------------------------------
def d1_at(points) -> list[tuple[dict, float]]:
    """log-linear interpolation of D1 in loading, at D1's own T and w grid nodes
    only (no interpolation in T or w, so nothing is invented)."""
    grid = {}
    for q in ms.calibration_target("idaes"):
        grid.setdefault((round(q["w_mea"], 3), round(q["T_K"], 2)), []).append(
            (q["loading"], math.log(q["p_co2_Pa"])))
    out = []
    for r in points:
        key = (round(r["w_mea"], 3), round(r["T_K"], 2))
        if key not in grid:
            continue
        a, lp = zip(*sorted(grid[key]))
        if not a[0] <= r["loading"] <= a[-1]:
            continue
        out.append((r, float(np.interp(r["loading"], a, lp))))
    return out


# --------------------------------------------------------------------------
def evaluate(params, pco2, ptot, dhs) -> dict:
    res_p = [math.log(p_star(r, params)) - math.log(r["p_co2_Pa"]) for r in pco2]
    res_t = [math.log(p_total(r, params)) - math.log(r["P_total_Pa"]) for r in ptot]
    dh_rows = []
    for r in dhs:
        m = dh(r, params)
        dh_rows.append({"T_C": round(r["T_K"] - 273.15), "loading": r["loading"],
                        "run": r["run"], "measured_kJ": r["dh_kJ"],
                        "occs_kJ": round(m, 2), "diff_kJ": round(m - r["dh_kJ"], 2)})
    dh_summary = {}
    for T in (40, 80, 120):
        for band, sel in (("loading <= 0.45", lambda x: x <= 0.45),
                          ("loading 0.45-0.55", lambda x: 0.45 < x <= 0.55)):
            d = [x["diff_kJ"] for x in dh_rows if x["T_C"] == T and sel(x["loading"])]
            if d:
                dh_summary[f"{T} C, {band}"] = {
                    "n": len(d), "mean_diff_kJ": round(float(np.mean(d)), 2),
                    "rms_diff_kJ": round(float(np.sqrt(np.mean(np.square(d)))), 2)}
    return {"p_co2": by_region(pco2, res_p),
            "P_total_Aronu_100_120C": stats(res_t),
            "dh_abs_vs_Kim_Svendsen": dh_summary,
            "dh_abs_rows": dh_rows}


def _params(block: dict) -> np.ndarray:
    return np.array([block["d_ln_K_carbamate_reversion"]["a"], block["d_ln_K_carbamate_reversion"]["b"],
                     block["d_ln_K_mea_protonation"]["a"], block["d_ln_K_mea_protonation"]["b"]])


def calorimetric_vs_measured(dhs) -> dict:
    """E68 against the points it was fitted to, and against the saturation
    branch it excludes (reported, not hidden)."""
    from occs.properties import mea_calorimetry as mc
    plateau = {(q["T_K"], q["loading"], q["run"]) for q in mc.measured_points()}
    out = {}
    for T in (40, 80, 120):
        d_pl, d_sat = [], []
        for r in dhs:
            if round(r["T_K"] - 273.15) != T:
                continue
            m = mc.dh_absorption(r["loading"], r["T_K"], strict=False) / 1e3
            (d_pl if (r["T_K"], r["loading"], r["run"]) in plateau else d_sat).append(m - r["dh_kJ"])
        out[f"{T} C plateau"] = {"n": len(d_pl), "mean_diff_kJ": round(float(np.mean(d_pl)), 2),
                                 "rms_diff_kJ": round(float(np.sqrt(np.mean(np.square(d_pl)))), 2)}
        if d_sat:
            out[f"{T} C saturation branch (excluded, outside validity)"] = {
                "n": len(d_sat), "mean_diff_kJ": round(float(np.mean(d_sat)), 2)}
    return out


def main() -> None:
    t0 = time.time()
    pco2, ptot = load_vle()
    dhs = load_dh()
    cal = ms.chemistry()["calibration"]
    stored = _params(cal)
    idaes = _params(cal["_superseded_0_4_to_0_6"])

    record = {
        "_what": "occs VLE against measured data (cases V1, V2). Generated by "
                 "validation/measured_vle_comparison.py; do not edit.",
        "_residual": "ln(p_model) - ln(p_measured); positive = model over-predicts p*",
        "n_points": {"p_co2": len(pco2), "P_total": len(ptot), "dh_abs": len(dhs)},
        "stored_calibration": {"target": cal["_target"], "params": stored.tolist(),
                               **evaluate(None, pco2, ptot, dhs)},
        "calibration_0_6_idaes": {"target": "IDAES_MEA_SOLVENT (D1)", "params": idaes.tolist(),
                                  **evaluate(idaes, pco2, ptot, dhs)},
    }

    d1 = d1_at(pco2)
    record["idaes_D1_vs_measured"] = by_region(
        [r for r, _ in d1], [lp - math.log(r["p_co2_Pa"]) for r, lp in d1])

    refit = ms.fit_offsets()                      # default target = the stored one
    record["refit_reproduces_stored"] = {
        "fit": refit, "max_abs_param_diff": float(np.max(np.abs(_params(refit) - stored)))}
    record["calorimetric_E68_vs_Kim_Svendsen"] = calorimetric_vs_measured(dhs)
    record["runtime_s"] = round(time.time() - t0, 1)

    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(record, fh, indent=1)

    def show(title, block):
        print(f"\n== {title}")
        for k, v in block["p_co2"].items():
            if v.get("n"):
                print(f"  {k:48s} n={v['n']:3d}  mean ln={v['mean_ln_residual']:+.3f}  "
                      f"median |err|={100*v['median_rel_error']:5.1f} %")
        t = block["P_total_Aronu_100_120C"]
        print(f"  {'P_total, Aronu 100-120 C':48s} n={t['n']:3d}  mean ln={t['mean_ln_residual']:+.3f}")
        for k, v in block["dh_abs_vs_Kim_Svendsen"].items():
            print(f"  dH {k:45s} n={v['n']:3d}  mean diff={v['mean_diff_kJ']:+6.1f} kJ/mol")

    show(f"stored calibration (target {cal['_target']})", record["stored_calibration"])
    show("0.6 calibration (fitted to IDAES D1)", record["calibration_0_6_idaes"])
    print("\n== IDAES surface D1 at the same points")
    for k, v in record["idaes_D1_vs_measured"].items():
        if v.get("n"):
            print(f"  {k:48s} n={v['n']:3d}  mean ln={v['mean_ln_residual']:+.3f}  "
                  f"median |err|={100*v['median_rel_error']:5.1f} %")
    print("\n== E68 calorimetric heat of absorption vs Kim & Svendsen")
    for k, v in record["calorimetric_E68_vs_Kim_Svendsen"].items():
        print(f"  {k:52s} n={v['n']:3d}  mean diff={v['mean_diff_kJ']:+6.1f} kJ/mol")
    print(f"\nrefit reproduces stored to {record['refit_reproduces_stored']['max_abs_param_diff']:.1e}")
    print(f"wrote {OUT.relative_to(HERE.parent)} in {record['runtime_s']} s")


if __name__ == "__main__":
    sys.exit(main())
