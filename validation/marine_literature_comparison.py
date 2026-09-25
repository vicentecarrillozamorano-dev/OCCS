"""Case V10 of validation/verification_matrix.md: published marine OCCS studies
against occs (datasets D9-D10).

* **Luo & Wang (2017)**, Applied Energy 195, 402-413 -- cargo ship, 2 x Wartsila
  9L46 at 85 % load on diesel, Aspen Plus rate-based MEA 35 wt%, Mellapak 250Y.
  Case 1: 73 % capture with the ship's own utilities; Case 2: 90 % with an
  added diesel gas turbine whose exhaust is also treated.
* **Guler & Ergin (2021)**, IJGGC 110, 103438 -- VLCC, MAN 8S70ME-C10.5 at 75 %
  MCR on HFO 380, Aspen HYSYS equilibrium-stage MEA 35 wt%.

Both are MODEL results, so this is a comparison between models (as with the
IDAES oracle), not validation. What can be compared without importing their
column models -- occs has no structured packing yet (task 0.8-T4) and neither
paper gives enough of the column to re-solve it -- is:

1. the exhaust: CO2 content predicted by E1-E4 from their fuel and exhaust
   flows;
2. the internal consistency of the published mass and CO2 balances;
3. whether the exhaust can supply the reboiler duty directly (E46);
4. the regeneration duty the occs loop predicts at their loadings (E70-E76);
5. the NET reduction on the occs basis (E43), charging every utility the
   capture plant takes from the ship;
6. specific energy of pumps and CO2 conditioning, per tonne captured.

Every number taken from the papers is in the constants below, with its table.
Run from the repository root:  python validation/marine_literature_comparison.py
Writes validation/results/marine_literature_comparison.json.
"""
from __future__ import annotations

import json
from pathlib import Path

from scipy.optimize import brentq

from occs import Case, run as run_chain
from occs.constants import MW
from occs.energy import exhaust_waste_heat
from occs.fuel import Ambient, Fuel, engine_exhaust
from occs.loop import StripperSpec, achievable_lean_loading, solve_loop
from occs.properties import mea_calorimetry, vle

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "validation" / "results" / "marine_literature_comparison.json"

LUO = {   # Luo & Wang (2017); table numbers of the accepted manuscript
    "engines": 2,
    "load": 0.85,
    "power_per_engine_kW": 9180.0,          # Table 2, handbook, 85 %
    "fuel_per_engine_kg_s": 0.441,          # Table 2, 85 %
    "air_per_engine_kg_s": 15.98,           # Table 2, 85 %
    "exhaust_per_engine_kg_s": 16.42,       # Table 3
    "exhaust_T_C": 362.0,                   # Table 3
    "fuel": "MGO",                          # "specified to be diesel", Sec. 2.1
    "trip_h": 58.0,                         # Table 6
    "fuel_per_trip_t": {"ref": 184.22, "case1": 184.22, "case2": 223.67},    # Table 8
    "co2_emitted_per_trip_t": {"ref": 593.10, "case1": 172.00, "case2": 59.31},
    "power_shortfall_case1_MWe": 2.18,      # Sec. 5.1
    "case1": {"flue_kg_s": 32.84, "y_co2": 0.0569, "capture": 0.73, "co2_captured_kg_s": 2.07,
              "L_over_G": 1.73, "lean": 0.308, "rich": 0.481, "Q_reb_MW": 7.80, "srd_GJ_t": 3.77,
              "capture_aux_MWe": 0.10, "compression_MWe": 0.76},
    "case2": {"flue_kg_s": 40.13, "y_co2": 0.0566, "capture": 0.90, "co2_captured_kg_s": 3.17,
              "L_over_G": 2.06, "lean": 0.308, "rich": 0.457, "Q_reb_MW": 12.21, "srd_GJ_t": 3.85,
              "capture_aux_MWe": 0.11, "compression_MWe": 1.01},
    "w_mea": 0.35,
    "stripper_top_bar": 2.0,                # "around 2.0 bar", Sec. 3.3
    "compression": "2-stage shock-wave to 100 bar, 20 degC (Table 5)",
}

GULER = {  # Guler & Ergin (2021)
    "engine": "MAN 8S70ME-C10.5",
    "power_75_kW": 20580.0,                 # Tables 2 and 6
    "sfoc_75_g_kWh": 162.7,                 # Table 2 (HFO-fuelled; Table 6 gives 162.6)
    "fuel": "HFO",                          # HFO 380, 3.5 wt% S, Sec. 2.2
    "scavenge_air_kg_s": 46.9,              # Table 2
    "exhaust_T_C": 435.0, "egb_out_C": 180.0,
    "co2_captured_t_h": 6.104,              # Table 5
    "capture_power_kW": 44.43,              # Table 5, pumps
    "liquefaction_power_kW": 820.7,         # Table 5, 17.5 bar / -24 degC, NH3 cycle
    "absorber_D_m": 7.5, "absorber_H_m": 4.5, "absorber_flooding": 0.227,   # Table 4
    "w_mea": 0.35,
}


def luo() -> dict:
    L = LUO
    fuel = Fuel.standard(L["fuel"])
    amb = Ambient()
    n_eng = L["engines"]
    m_fuel = n_eng * L["fuel_per_engine_kg_s"]
    m_exh = n_eng * L["exhaust_per_engine_kg_s"]
    op = engine_exhaust(fuel, n_eng * L["power_per_engine_kW"] * 1e3,
                        m_fuel / (n_eng * L["power_per_engine_kW"] * 1e3),
                        m_exhaust=m_exh, T_exhaust=L["exhaust_T_C"] + 273.15, P_exhaust=1.03e5,
                        ambient=amb)
    out: dict = {}
    c1, c2 = L["case1"], L["case2"]

    # 1. exhaust
    co2_flue_published = c1["co2_captured_kg_s"] / c1["capture"]
    out["exhaust"] = {
        "table2_closure_air_plus_fuel_over_exhaust": round(
            (L["air_per_engine_kg_s"] + L["fuel_per_engine_kg_s"]) / L["exhaust_per_engine_kg_s"], 4),
        "sfoc_g_kWh": round(L["fuel_per_engine_kg_s"] / L["power_per_engine_kW"] * 3.6e6, 1),
        "lambda": round(op.lam, 3),
        "y_co2_wet_occs": round(op.exhaust.y["CO2"], 4),
        "y_co2_published": c1["y_co2"],
        "co2_kg_s_occs_stoich": round(op.co2_stoichiometric, 3),
        "co2_kg_s_occs_statutory": round(op.co2_statutory, 3),
        "co2_kg_s_published_captured_over_capture": round(co2_flue_published, 3),
    }

    # 2. published balances
    trip_s = L["trip_h"] * 3600
    cf_implied = L["co2_emitted_per_trip_t"]["ref"] / L["fuel_per_trip_t"]["ref"]
    bal = {"implied_kg_co2_per_kg_fuel": round(cf_implied, 4),
           "statutory_cf_diesel": fuel.carbon_factor}
    for k, c in (("case1", c1), ("case2", c2)):
        generated = L["fuel_per_trip_t"][k] * cf_implied                       # t/trip
        captured = c["co2_captured_kg_s"] * trip_s / 1e3
        emitted = generated - captured
        # solvent: lean-solvent mass = CO2-free solvent (1 + alpha_lean n_MEA/kg M_CO2)
        m_sol = c["L_over_G"] * c["flue_kg_s"]
        mea_per_kg_free = L["w_mea"] / MW["MEA"]
        m_free = m_sol / (1 + c["lean"] * mea_per_kg_free * MW["CO2"])
        co2_from_loadings = m_free * mea_per_kg_free * (c["rich"] - c["lean"]) * MW["CO2"]
        bal[k] = {
            "co2_generated_t_trip": round(generated, 1),
            "co2_captured_t_trip": round(captured, 1),
            "co2_emitted_t_trip_from_balance": round(emitted, 1),
            "co2_emitted_t_trip_published": L["co2_emitted_per_trip_t"][k],
            "reduction_vs_reference_published": round(
                1 - L["co2_emitted_per_trip_t"][k] / L["co2_emitted_per_trip_t"]["ref"], 4),
            "reduction_vs_reference_from_balance": round(
                1 - emitted / L["co2_emitted_per_trip_t"]["ref"], 4),
            "co2_kg_s_from_loadings_and_L_over_G": round(co2_from_loadings, 3),
            "co2_kg_s_published": c["co2_captured_kg_s"],
            "srd_check_Q_over_m": round(c["Q_reb_MW"] / c["co2_captured_kg_s"], 3),
        }
    out["published_balances"] = bal

    # 3. can the exhaust supply case 1's reboiler directly (their design: no WHR)?
    heat = {}
    for T_out in (170.0, 150.0, 130.0):
        heat[f"to {T_out:.0f} C"] = round(exhaust_waste_heat(op.exhaust, T_out + 273.15) / 1e6, 3)
    t_needed = brentq(lambda T: exhaust_waste_heat(op.exhaust, T) - c1["Q_reb_MW"] * 1e6,
                      300.0, op.exhaust.T - 1.0)
    out["exhaust_heat_MW"] = {**heat, "reboiler_case1_MW": c1["Q_reb_MW"],
                              "exhaust_T_out_needed_C": round(t_needed - 273.15, 1)}

    # 4. the occs loop at their loadings (E68 is for 28-32 wt%: E63 is used,
    #    and the desorption term is ALSO shown rescaled to E68 extrapolated)
    P = L["stripper_top_bar"] * 1e5
    w = L["w_mea"]
    T_reb = brentq(lambda T: achievable_lean_loading(
        StripperSpec(pressure=P, T_reboiler=T, mea_mass_fraction=w))[0] - c1["lean"], 373.15, 395.0, xtol=1e-3)
    loop = {"T_reboiler_C_for_lean_0_308": round(T_reb - 273.15, 1)}
    for k, c in (("case1", c1), ("case2", c2)):
        m_sol = c["L_over_G"] * c["flue_kg_s"]
        mea_per_kg_free = w / MW["MEA"]
        n_mea = m_sol / (1 + c["lean"] * mea_per_kg_free * MW["CO2"]) * mea_per_kg_free
        for dx in (5.0, 10.0):
            r = solve_loop(StripperSpec(pressure=P, T_reboiler=T_reb, cross_exchanger_approach=dx,
                                        mea_mass_fraction=w, dh_desorption="gibbs_helmholtz"),
                           solvent_mass_flow=m_sol, n_mea=n_mea, rich_loading=c["rich"],
                           T_rich=313.15, lean_loading=c["lean"])
            a_mean = 0.5 * (c["rich"] + c["lean"])
            dh_e68 = mea_calorimetry.dh_absorption(a_mean, T_reb, 0.30, strict=False)
            m_co2 = r.reboiler_duty / r.specific_duty
            srd_e68 = (r.reboiler_duty + r.desorption_duty * (dh_e68 / r.dh_absorption - 1)) / m_co2 / 1e6
            loop[f"{k}, exchanger {dx:.0f} K"] = {
                "srd_GJ_t_E63": round(r.specific_duty_gj_per_t, 3),
                "srd_GJ_t_E68_extrapolated_to_35wt": round(srd_e68, 3),
                "srd_published": c["srd_GJ_t"],
                "dh_E63_kJ": round(r.dh_absorption / 1e3, 1), "dh_E68_kJ": round(dh_e68 / 1e3, 1),
                "overhead_h2o_per_co2": round(r.overhead_water_ratio, 3)}
    out["loop"] = loop

    # 5. net reduction on the occs basis (E43): the case 1 electricity shortfall
    #    is charged at the propulsion-engine SFOC through the shaft generators
    sfoc = L["fuel_per_engine_kg_s"] / (L["power_per_engine_kW"] * 1e3)       # kg/J
    eta_gen = 0.95                                                              # ASSUMED
    fuel_short = L["power_shortfall_case1_MWe"] * 1e6 / eta_gen * sfoc * trip_s / 1e3   # t/trip
    ref = L["co2_emitted_per_trip_t"]["ref"]
    emitted1 = bal["case1"]["co2_emitted_t_trip_from_balance"] + fuel_short * cf_implied
    out["net_reduction_occs_basis"] = {
        "_assumption": f"shortfall supplied by the shaft generators at the propulsion SFOC, "
                       f"generator efficiency {eta_gen} (ASSUMED)",
        "case1_extra_fuel_t_trip": round(fuel_short, 2),
        "case1_published": bal["case1"]["reduction_vs_reference_published"],
        "case1_occs_basis": round(1 - emitted1 / ref, 4),
        "case2_published": bal["case2"]["reduction_vs_reference_published"],
        "case2_occs_basis": bal["case2"]["reduction_vs_reference_from_balance"],
    }

    # 6. specific energies
    out["specific_energy_kWh_per_t"] = {
        "capture_auxiliaries_case1": round(c1["capture_aux_MWe"] * 1e3 / (c1["co2_captured_kg_s"] * 3.6), 1),
        "compression_to_100_bar_case1": round(c1["compression_MWe"] * 1e3 / (c1["co2_captured_kg_s"] * 3.6), 1),
        "compression_to_100_bar_case2": round(c2["compression_MWe"] * 1e3 / (c2["co2_captured_kg_s"] * 3.6), 1),
    }
    return out


def guler() -> dict:
    G = GULER
    fuel = Fuel.standard(G["fuel"])
    m_fuel = G["power_75_kW"] * G["sfoc_75_g_kWh"] / 3.6e6                     # kg/s
    op = engine_exhaust(fuel, G["power_75_kW"] * 1e3, m_fuel / (G["power_75_kW"] * 1e3),
                        m_exhaust=G["scavenge_air_kg_s"] + m_fuel,
                        T_exhaust=G["exhaust_T_C"] + 273.15, P_exhaust=1.06e5)
    cap = G["co2_captured_t_h"] / 3.6
    q_egb = exhaust_waste_heat(op.exhaust, G["egb_out_C"] + 273.15)
    return {
        "exhaust": {"lambda": round(op.lam, 3), "y_co2_wet_occs": round(op.exhaust.y["CO2"], 4),
                    "co2_kg_s_statutory": round(op.co2_statutory, 3),
                    "co2_kg_s_stoich": round(op.co2_stoichiometric, 3)},
        "implied_capture_fraction_statutory": round(cap / op.co2_statutory, 4),
        "implied_capture_fraction_stoich": round(cap / op.co2_stoichiometric, 4),
        "egb_heat_435_to_180_C_MW": round(q_egb / 1e6, 3),
        "srd_if_all_egb_heat_went_to_the_reboiler_GJ_t": round(q_egb / cap / 1e6, 2),
        "specific_energy_kWh_per_t": {
            "capture_pumps": round(G["capture_power_kW"] / G["co2_captured_t_h"], 1),
            "liquefaction_17_5_bar_minus_24_C": round(G["liquefaction_power_kW"] / G["co2_captured_t_h"], 1)},
        "not_comparable": ["capture fraction and solvent flow are not stated for the VLCC",
                           "equilibrium-stage columns with plate efficiencies; no loadings given",
                           "reboiler duty not stated"],
    }


def occs_reference_specific_energies() -> dict:
    """The same per-tonne figures from occs on its 6.5 MW reference case."""
    r = run_chain(Case.from_json(ROOT / "cases" / "reference_ship.json"))["absorber"]
    t_h = r.capture.co2_captured * 3.6
    aux = r.auxiliaries
    return {"co2_captured_t_h": round(t_h, 3),
            "solvent_pumps_kWh_per_t": round((aux.rich_pump + aux.lean_pump) / 1e3 / t_h, 1),
            "seawater_pumps_kWh_per_t": round(aux.cooling_water / 1e3 / t_h, 1),
            "liquefaction_kWh_per_t_input": "226 (case input storage.specific_power, 7 bar / -49 degC)"}


def run() -> dict:
    return {"_what": "Published marine OCCS models against occs (case V10). Model-to-model, not "
                     "validation. Generated by validation/marine_literature_comparison.py; do not edit.",
            "luo_wang_2017": luo(), "guler_ergin_2021": guler(),
            "occs_reference_case": occs_reference_specific_energies()}


def main() -> None:
    rec = run()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main()
