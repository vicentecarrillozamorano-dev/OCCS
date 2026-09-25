"""Derived quantities and consistency checks for engines_450-500kW.csv.

Run from this folder with occs installed:   python derive.py
Writes derived.csv. Every assumption is a named constant below; change it here,
not in the CSV (the CSV holds only what the documents state).

For each engine with enough data it computes
  m_fuel      = SFOC * P                     (E1)   [or fuel_rate * rho_fuel]
  lambda      from the exhaust mass flow       (E3)   occs.fuel.lambda_from_exhaust_flow
  y_i (wet)   exhaust composition              (E4)   occs.fuel.exhaust_composition
and two consistency checks:
  closure     = m_exhaust / (m_air + m_fuel), with m_air from the published
                intake volume at ISO 3046-1 intake conditions (25 degC, 100 kPa)
  vol_check   = published exhaust volume / volume implied by the mass flow at
                exhaust_T and 101.325 kPa (ideal gas, wet exhaust)
"""
from __future__ import annotations

import csv
from pathlib import Path

from occs.fuel import Ambient, Fuel, exhaust_composition, lambda_from_exhaust_flow
from occs.constants import MW

HERE = Path(__file__).resolve().parent
FUEL = "MGO"                 # ASSUMED: all engines on MGO (DMA)
RHO_FUEL = 0.84              # kg/L, ASSUMED, MGO at ~40 degC
SFOC_ASSUMED = {             # g/kWh, ASSUMED where the document gives none
    "MAN_5L1624_1200": 195.0,    # typical medium-speed genset at MCR; the guide's
    "MAN_5L1624_1000": 195.0,    # table B 11 01 0 should replace these
}
T_INTAKE, P_INTAKE = 298.15, 1.0e5   # ISO 3046-1 reference for intake volumes
R = 8.314462618


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def main():
    fuel = Fuel.standard(FUEL)
    amb = Ambient()
    rows = list(csv.DictReader(open(HERE / "engines_450-500kW.csv", newline="")))
    out = []
    for r in rows:
        eid, P = r["engine_id"], f(r["rating_kW"])
        sfoc, basis = f(r["sfoc_rated_g_kWh"]), "published"
        if sfoc is None and f(r["fuel_rate_L_h"]):
            sfoc, basis = f(r["fuel_rate_L_h"]) * RHO_FUEL * 1e3 / P, "from fuel_rate x RHO_FUEL"
        if sfoc is None and eid in SFOC_ASSUMED:
            sfoc, basis = SFOC_ASSUMED[eid], "ASSUMED"
        m_fuel = sfoc * P / 1e3 if sfoc else None                       # kg/h
        air_v = f(r["intake_air_m3_h"])
        m_air = air_v * P_INTAKE * 0.02896 / (R * T_INTAKE) if air_v else None  # kg/h, dry-air density
        m_exh, ex_basis = f(r["exhaust_mass_flow_kg_h"]), "published"
        if m_exh is None and m_air and m_fuel:
            m_exh, ex_basis = m_air + m_fuel, "intake air + fuel"
        d = dict(engine_id=eid, rating_kW=P, sfoc_g_kWh=round(sfoc, 1) if sfoc else "",
                 sfoc_basis=basis if sfoc else "", m_fuel_kg_h=round(m_fuel, 1) if m_fuel else "",
                 exhaust_mass_flow_kg_h=round(m_exh) if m_exh else "", exhaust_basis=ex_basis if m_exh else "")
        if m_exh and m_fuel:
            lam = lambda_from_exhaust_flow(fuel, m_exh / 3600, m_fuel / 3600, amb)
            y = exhaust_composition(fuel, lam, amb)
            d.update(excess_air_ratio=round(lam, 3), **{f"y_{k}_wet_pct": round(100 * y[k], 2)
                                                       for k in ("CO2", "H2O", "O2", "N2")})
            mw = sum(y[k] * MW[k] for k in y)                              # kg/mol
            if m_air:
                d["closure_exh_over_air_plus_fuel"] = round(m_exh / (m_air + m_fuel), 3)
            v_pub, T = f(r["exhaust_volume_flow_m3_h"]), f(r["exhaust_T_C"])
            if v_pub and T:
                v_impl = m_exh / (101325 * mw / (R * (T + 273.15)))
                d["vol_check_published_over_implied"] = round(v_pub / v_impl, 3)
        out.append(d)
    keys = []
    for d in out:
        keys += [k for k in d if k not in keys]
    with open(HERE / "derived.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(out)
    write_json(rows, out)
    for d in out:
        print(d)


UNITS = {"displacement_L": "L", "rating_kW": "kW", "speed_rpm": "rpm",
         "sfoc_rated_g_kWh": "g/kWh", "sfoc_min_g_kWh": "g/kWh",
         "sfoc_75pct_g_kWh": "g/kWh", "sfoc_50pct_g_kWh": "g/kWh",
         "fuel_rate_L_h": "L/h", "intake_air_m3_h": "m3/h",
         "exhaust_mass_flow_kg_h": "kg/h", "exhaust_volume_flow_m3_h": "m3/h",
         "exhaust_T_C": "degC", "exhaust_heat_kW": "kW", "dry_mass_kg": "kg"}


def write_json(rows, derived):
    """engines_450-500kW.json: the CSV in occs's [value, unit] convention,
    with the derived block kept separate from the published values."""
    import json
    by_id = {d["engine_id"]: d for d in derived}
    src = {r["source_id"]: r for r in csv.DictReader(open(HERE / "sources.csv", newline=""))}
    eng = []
    for r in rows:
        pub = {}
        for k, v in r.items():
            if v in ("", None):
                continue
            if k in UNITS and f(v) is not None:
                pub[k] = [f(v), UNITS[k]]
            else:
                pub[k] = v
        eng.append({"engine_id": r["engine_id"], "published": pub,
                    "derived": {k: v for k, v in by_id[r["engine_id"]].items()
                                if k != "engine_id" and v != ""},
                    "sources": [src[s] for s in r["source_id"].split(";")]})
    doc = {"schema": "occs.engine_datasheets/1",
           "note": "published = as stated in the document; derived = derive.py "
                   "with the assumptions named there (FUEL, RHO_FUEL, SFOC_ASSUMED)",
           "assumptions": {"fuel": FUEL, "rho_fuel_kg_L": RHO_FUEL,
                           "sfoc_assumed_g_kWh": SFOC_ASSUMED,
                           "intake_reference": "25 degC, 100 kPa (ISO 3046-1)"},
           "engines": eng}
    json.dump(doc, open(HERE / "engines_450-500kW.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
