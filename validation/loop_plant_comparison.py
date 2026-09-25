"""Case V8 of validation/verification_matrix.md: the regeneration loop against
two plants (datasets D7 and D8).

* **TCM 2015 MEA baseline** -- Faramarzi et al. (2017), Energy Procedia 114,
  1128-1145, Table 12 (period C3-4) and Table 5. 30 wt% MEA on CHP flue gas at
  3.7 vol% CO2 dry, the closest public analogue of marine exhaust at plant
  scale. Measured SRD 3.62 GJ/t.
* **Kaiserslautern pilot, reference experiments 1 and 2** -- Notz, Mangalapally
  & Hasse (2012), IJGGC 6, 84-112, Table 5 and Sec. 4.3. 2.5 m desorber at
  2.0 bar; SRD after heat-loss correction 5.01 / 3.98 GJ/t, split by the
  authors' desorber energy balance into desorption 2.35 / 2.27, stripping steam
  1.76 / 0.94 and the rest. The desorber temperatures are given only as
  figures, so the reboiler temperature is the one at which the loop's
  equilibrium lean loading equals the measured one -- the equilibrium-bottom
  assumption Notz et al. make themselves.

The loop (E70-E76) is driven with measured loadings and flows, so what is
tested is the duty model, not the absorber. Two questions:

1. With the occs defaults, how close is the SRD, and term by term?
2. Which stripper-top approach (``T_top_approach``, the one free parameter of
   the overhead water E72) does each plant imply? It is solved for from the
   overhead water-to-CO2 ratio: TCM's reflux gives a LOWER bound on the water
   (hence an upper bound on the approach), Notz's stripping-steam term gives
   the ratio directly.

Run from the repository root:   python validation/loop_plant_comparison.py
Writes validation/results/loop_plant_comparison.json.
"""
from __future__ import annotations

import json
from pathlib import Path

from scipy.optimize import brentq

from occs.constants import MW
from occs.conditioning import dhvap_h2o
from occs.loop import StripperSpec, achievable_lean_loading, solve_loop

OUT = Path(__file__).resolve().parent / "results" / "loop_plant_comparison.json"

TCM = {   # Faramarzi et al. (2017), Table 12 unless stated
    "lean_flow_kg_h": 57434.0,
    "mea_wt_incl_co2": 0.30,          # "Lean MEA concentration (incl CO2)"
    "lean_loading": 0.20,
    "rich_loading": 0.48,
    "stripper_overhead_barg": 0.91,
    "stripper_sump_C": 121.0,
    "stripper_overhead_C": 96.1,
    "rich_to_stripper_C": 110.7,
    "lean_from_stripper_C": 121.3,
    "rich_from_absorber_C": 33.2,
    "lean_to_absorber_C": 37.0,
    "reflux_kg_h": 1227.0,
    "product_co2_kg_h": 3325.0,
    "srd_GJ_t": 3.62,                 # Table 5 / Table 7
    "srd_range_GJ_t": [3.58, 3.66],
}

NOTZ = {  # Notz et al. (2012), Table 5; loadings in mol CO2 per kg CO2-free solvent
    "exp1": {"solvent_flow_kg_h": 200.1, "w_mea_co2_free": 0.288, "X_lean": 1.26, "X_rich": 1.81,
             "desorber_mbar": 1999.1, "srd_GJ_t": 5.01, "desorption_GJ_t": 2.35, "steam_GJ_t": 1.76},
    "exp2": {"solvent_flow_kg_h": 200.0, "w_mea_co2_free": 0.303, "X_lean": 1.53, "X_rich": 2.30,
             "desorber_mbar": 1999.5, "srd_GJ_t": 3.98, "desorption_GJ_t": 2.27, "steam_GJ_t": 0.94},
    "_rich_lean_exchanger_hot_side_K": [5.0, 10.0],   # "about 5-10 K", Sec. 4.3
}

DEFAULT_TOP = StripperSpec().T_top_approach


def _summary(r, srd_measured) -> dict:
    m_co2 = r.reboiler_duty / r.specific_duty
    g = lambda w: round(w / m_co2 / 1e6, 3)   # noqa: E731, W -> GJ/t
    return {"srd_GJ_t": round(r.specific_duty_gj_per_t, 3),
            "error_vs_measured": round(r.specific_duty_gj_per_t / srd_measured - 1, 3),
            "dh_kJ_mol": round(r.dh_absorption / 1e3, 1),
            "overhead_h2o_per_co2": round(r.overhead_water_ratio, 3),
            "terms_GJ_t": {"desorption": g(r.desorption_duty), "stripping_steam": g(r.stripping_steam_duty),
                           "sensible": g(r.sensible_duty), "reflux": g(r.reflux_duty)},
            "warnings": r.warnings}


def _implied_top(f, target_ratio) -> float | None:
    try:
        return round(brentq(lambda top: f(top).overhead_water_ratio - target_ratio, 2.0, 45.0, xtol=0.05), 1)
    except ValueError:
        return None


def tcm() -> dict:
    t = TCM
    m_l = t["lean_flow_kg_h"] / 3600
    n_mea = m_l * t["mea_wt_incl_co2"] / MW["MEA"]
    base = dict(pressure=(t["stripper_overhead_barg"] + 1.01325) * 1e5,
                T_reboiler=t["stripper_sump_C"] + 273.15,
                cross_exchanger_approach=t["lean_from_stripper_C"] - t["rich_to_stripper_C"],
                mea_mass_fraction=t["mea_wt_incl_co2"], T_lean_in=t["lean_to_absorber_C"] + 273.15)

    def f(top, heat="calorimetric"):
        return solve_loop(StripperSpec(T_top_approach=top, dh_desorption=heat, **base),
                          solvent_mass_flow=m_l, n_mea=n_mea, rich_loading=t["rich_loading"],
                          T_rich=t["rich_from_absorber_C"] + 273.15, lean_loading=t["lean_loading"])

    ratio_lb = (t["reflux_kg_h"] / MW["H2O"]) / (t["product_co2_kg_h"] / MW["CO2"])
    runs = {}
    for label, top in ((f"default top ({DEFAULT_TOP:.0f} K)", DEFAULT_TOP),
                       ("measured top", t["stripper_sump_C"] - t["stripper_overhead_C"])):
        for heat in ("calorimetric", "gibbs_helmholtz"):
            runs[f"{label}, {heat}"] = _summary(f(top, heat), t["srd_GJ_t"])
    return {"measured": t, "measured_overhead_h2o_per_co2_lower_bound": round(ratio_lb, 3),
            "runs": runs,
            "implied_top_approach_K_upper_bound": _implied_top(f, ratio_lb),
            "measured_top_approach_K": round(t["stripper_sump_C"] - t["stripper_overhead_C"], 1)}


def notz() -> dict:
    out = {"measured": NOTZ, "experiments": {}}
    for k in ("exp1", "exp2"):
        e = NOTZ[k]
        w = e["w_mea_co2_free"]
        mpk = w / MW["MEA"]                                  # mol MEA per kg CO2-free solvent
        al, ar = e["X_lean"] / mpk, e["X_rich"] / mpk
        m_l = e["solvent_flow_kg_h"] / 3600
        n_mea = m_l / (1 + e["X_lean"] * MW["CO2"]) * mpk
        P = e["desorber_mbar"] * 100.0
        T_reb = brentq(lambda T: achievable_lean_loading(
            StripperSpec(pressure=P, T_reboiler=T, mea_mass_fraction=w))[0] - al, 373.15, 396.15, xtol=1e-3)
        ratio = e["steam_GJ_t"] * 1e6 * MW["CO2"] / dhvap_h2o(T_reb)   # mol H2O / mol CO2

        def f(top, dx, heat="calorimetric"):
            return solve_loop(StripperSpec(pressure=P, T_reboiler=T_reb, T_top_approach=top,
                                           cross_exchanger_approach=dx, mea_mass_fraction=w,
                                           dh_desorption=heat),
                              solvent_mass_flow=m_l, n_mea=n_mea, rich_loading=ar,
                              T_rich=313.15, lean_loading=al)

        runs = {}
        for dx in NOTZ["_rich_lean_exchanger_hot_side_K"]:
            for top in (DEFAULT_TOP, 25.0):
                runs[f"exchanger {dx:.0f} K, top {top:.0f} K"] = _summary(f(top, dx), e["srd_GJ_t"])
        out["experiments"][k] = {
            "lean_loading": round(al, 3), "rich_loading": round(ar, 3),
            "T_reboiler_C_for_measured_lean": round(T_reb - 273.15, 1),
            "overhead_h2o_per_co2_from_steam_term": round(ratio, 3),
            "implied_top_approach_K": _implied_top(lambda top: f(top, 7.5), ratio),
            "runs": runs}
    return out


def run() -> dict:
    return {"_what": "occs loop against TCM (D7) and the Kaiserslautern pilot (D8), case V8. "
                     "Generated by validation/loop_plant_comparison.py; do not edit.",
            "default_top_approach_K": DEFAULT_TOP,
            "tcm": tcm(), "notz": notz()}


def main() -> None:
    rec = run()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    t = rec["tcm"]
    print(f"TCM: measured SRD {TCM['srd_GJ_t']} GJ/t, overhead H2O/CO2 >= "
          f"{t['measured_overhead_h2o_per_co2_lower_bound']}; implied top approach <= "
          f"{t['implied_top_approach_K_upper_bound']} K (measured sump-overhead {t['measured_top_approach_K']} K)")
    for k, v in t["runs"].items():
        print(f"  {k:40s} SRD {v['srd_GJ_t']:.2f} ({100 * v['error_vs_measured']:+5.1f} %)  "
              f"H2O/CO2 {v['overhead_h2o_per_co2']:.2f}")
    for k, e in rec["notz"]["experiments"].items():
        m = NOTZ[k]
        print(f"Notz {k}: lean {e['lean_loading']} rich {e['rich_loading']}, T_reb {e['T_reboiler_C_for_measured_lean']} C; "
              f"SRD {m['srd_GJ_t']} (steam {m['steam_GJ_t']}); implied top approach {e['implied_top_approach_K']} K")
        for rk, v in e["runs"].items():
            print(f"  {rk:28s} SRD {v['srd_GJ_t']:.2f} ({100 * v['error_vs_measured']:+5.1f} %)  "
                  f"steam {v['terms_GJ_t']['stripping_steam']:.2f}  des {v['terms_GJ_t']['desorption']:.2f}")


if __name__ == "__main__":
    main()
