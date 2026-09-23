"""Techno-economic screening layer: CAPEX, OPEX and cost per tonne. [0.6]

This is the WP5 starting point. It turns the sizes and duties the chain
already computes into costs by capacity scaling. It is a SCREENING estimate
(class 5 in AACE terms, -30/+50 % at best) and every reference cost shipped
here is a PLACEHOLDER of the right order of magnitude, not a quotation: a
study must replace them with vendor quotes or a costing tool (Oh et al. 2024
used Aspen Process Economic Analyzer) before quoting a number.

References
----------
E120 Purchased cost by capacity scaling (the "six-tenths rule", Williams 1947):
         C_p = C_ref (S / S_ref)^n  x  (CEPCI / CEPCI_ref)
E121 Installed CAPEX:  CAPEX = (1 + contingency) f_inst sum_i C_p,i,
     with f_inst an installation factor in the spirit of Lang (1948); a ship
     retrofit is typically costlier to install than a land plant.
E122 Annualised CAPEX with the capital recovery factor
         CRF = i (1+i)^N / ((1+i)^N - 1)
E123 OPEX per year: fuel burned for the plant (electricity and boiler heat,
     E40-E41) at the fuel price, solvent make-up per tonne captured, membrane
     replacement over its life, maintenance as a fraction of CAPEX, CO2
     offloading, minus the carbon charge avoided on the net CO2 avoided.
E124 Cost per tonne:
         c_captured = (CRF CAPEX + OPEX_gross) / M_captured
         c_avoided  = (CRF CAPEX + OPEX_gross) / M_net_avoided
     with M the annual masses; OPEX_gross excludes the carbon credit, and a
     break-even carbon price is c_avoided.
E125 One-at-a-time sensitivity: each input moved by +/- its range, all others
     at base, reported as the swing in c_avoided (a tornado table).
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

# name -> (C_ref USD, S_ref, exponent n, capacity unit) -- ALL PLACEHOLDERS
DEFAULT_ITEMS: dict[str, tuple[float, float, float, str]] = {
    "absorber":        (250e3, 10.0, 0.60, "m3 packed volume"),
    "stripper_package": (400e3, 1000.0, 0.60, "kW reboiler duty"),
    "heat_exchangers": (100e3, 1000.0, 0.65, "kW exchanged"),
    "pumps":           (20e3, 10.0, 0.50, "kW"),
    "blower":          (50e3, 50.0, 0.60, "kW"),
    "liquefaction":    (800e3, 50.0, 0.60, "t CO2/d"),
    "storage_tank":    (300e3, 100.0, 0.65, "m3"),
    "compressors":     (500e3, 1000.0, 0.60, "kW"),
    "waste_heat_unit": (150e3, 500.0, 0.60, "kW recovered"),
}


@dataclass
class EconomicsSpec:
    items: dict = field(default_factory=lambda: dict(DEFAULT_ITEMS))
    membrane_cost_per_m2: float = 50.0        # USD/m2, PLACEHOLDER
    membrane_life_years: float = 5.0
    cepci_ratio: float = 1.0                  # CEPCI_now / CEPCI_ref
    installation_factor: float = 2.0          # E121, retrofit, PLACEHOLDER
    contingency: float = 0.20
    discount_rate: float = 0.08
    lifetime_years: float = 15.0
    operating_hours: float = 4000.0           # h/year, small craft
    fuel_price_aux: float = 750.0             # USD/t
    fuel_price_boiler: float = 750.0          # USD/t
    solvent_price: float = 2000.0             # USD/t MEA
    solvent_makeup_kg_per_t: float = 1.5      # kg MEA per t CO2, PLACEHOLDER
    maintenance_fraction: float = 0.04        # of CAPEX per year
    offloading_cost: float = 0.0              # USD/t CO2 delivered ashore
    carbon_price: float = 0.0                 # USD/t CO2, credit on net avoided
    source_note: str = "PLACEHOLDER reference costs -- replace before quoting"


@dataclass
class CostResult:
    technology: str
    purchased: dict[str, float]
    capex: float
    crf: float
    annual_capex: float
    opex: dict[str, float]
    opex_gross: float
    carbon_credit: float
    annual_captured_t: float
    annual_net_avoided_t: float
    cost_per_t_captured: float
    cost_per_t_avoided: float
    sizes: dict[str, float]
    warnings: list[str] = field(default_factory=list)


def scaled_cost(item: tuple, S: float, cepci_ratio: float = 1.0) -> float:
    """E120."""
    c_ref, s_ref, n, _ = item
    if S <= 0.0:
        return 0.0
    return c_ref * (S / s_ref) ** n * cepci_ratio


def crf(i: float, N: float) -> float:
    """E122."""
    if i <= 0.0:
        return 1.0 / N
    return i * (1.0 + i) ** N / ((1.0 + i) ** N - 1.0)


def sizes_from_chain(r) -> dict[str, float]:
    """Capacity attributes of each costed item, from a ChainResult."""
    d = r.capture.detail
    aux = r.auxiliaries
    s: dict[str, float] = {}
    if "packed_height" in d and "cross_section" in d:
        s["absorber"] = d["cross_section"] * d["packed_height"]
    if r.loop is not None:
        s["stripper_package"] = r.loop.reboiler_duty / 1e3
        s["heat_exchangers"] = (r.loop.lean_cooler_duty
                                + r.loop.condenser_duty) / 1e3
    if aux is not None:
        s["pumps"] = aux.total / 1e3
    s["blower"] = r.blower_power / 1e3
    s["liquefaction"] = r.capture.co2_captured * 86.4
    s["storage_tank"] = r.storage.tank_volume
    if "w_feed_compressor" in d:
        s["compressors"] = (d.get("w_feed_compressor", 0.0)
                            + d.get("w_interstage_compressors", 0.0)
                            + d.get("w_vacuum_pump", 0.0)) / 1e3
    if r.energy.thermal_from_waste_heat > 0.0:
        s["waste_heat_unit"] = r.energy.thermal_from_waste_heat / 1e3
    if "membrane_area" in d:
        s["membrane_area_m2"] = d["membrane_area"]
    return s


def evaluate(technology: str, sizes: dict[str, float], *, fuel_aux_kg_s: float,
             fuel_boiler_kg_s: float, captured_kg_s: float,
             net_avoided_kg_s: float, spec: EconomicsSpec | None = None,
             hours: float | None = None) -> CostResult:
    """E120-E124 from sizes and steady rates, for one operating year."""
    e = spec or EconomicsSpec()
    h = e.operating_hours if hours is None else hours
    purchased = {k: scaled_cost(e.items[k], v, e.cepci_ratio)
                 for k, v in sizes.items() if k in e.items}
    membranes = sizes.get("membrane_area_m2", 0.0) * e.membrane_cost_per_m2
    if membranes:
        purchased["membranes"] = membranes
    capex = (1.0 + e.contingency) * e.installation_factor * sum(
        purchased.values())                                           # E121
    f = crf(e.discount_rate, e.lifetime_years)                        # E122
    sec = 3600.0 * h
    m_cap_t = captured_kg_s * sec / 1e3
    m_net_t = net_avoided_kg_s * sec / 1e3
    opex = {                                                          # E123
        "fuel_electrical": fuel_aux_kg_s * sec / 1e3 * e.fuel_price_aux,
        "fuel_boiler": fuel_boiler_kg_s * sec / 1e3 * e.fuel_price_boiler,
        "solvent_makeup": (m_cap_t * e.solvent_makeup_kg_per_t / 1e3
                           * e.solvent_price if "absorber" in sizes else 0.0),
        "membrane_replacement": (membranes / e.membrane_life_years
                                 if membranes else 0.0),
        "maintenance": e.maintenance_fraction * capex,
        "offloading": m_cap_t * e.offloading_cost,
    }
    gross = sum(opex.values())
    credit = e.carbon_price * max(m_net_t, 0.0)
    total = f * capex + gross
    warnings = [e.source_note]
    c_av = total / m_net_t if m_net_t > 0 else float("inf")
    if m_net_t <= 0:
        warnings.append("net CO2 avoided is not positive: the cost per tonne "
                        "avoided is unbounded")
    return CostResult(
        technology=technology, purchased=purchased, capex=capex, crf=f,
        annual_capex=f * capex, opex=opex, opex_gross=gross,
        carbon_credit=credit, annual_captured_t=m_cap_t,
        annual_net_avoided_t=m_net_t,
        cost_per_t_captured=total / m_cap_t if m_cap_t > 0 else float("inf"),
        cost_per_t_avoided=c_av, sizes=sizes, warnings=warnings,
    )


def evaluate_chain(r, spec: EconomicsSpec | None = None) -> CostResult:
    """E120-E124 for one steady operating point run all year."""
    en = r.energy
    return evaluate(
        r.technology, sizes_from_chain(r), fuel_aux_kg_s=en.fuel_electrical,
        fuel_boiler_kg_s=en.fuel_thermal, captured_kg_s=en.co2_captured,
        net_avoided_kg_s=en.net_co2_avoided, spec=spec)


def evaluate_profile(pr, case, spec: EconomicsSpec | None = None) -> CostResult:
    """E120-E124 for the MEA plant over a load profile (sizes from the
    design column and the worst load point; masses scaled from the profile
    hours to the operating hours per year)."""
    e = spec or EconomicsSpec()
    d = pr.design
    import math

    t = pr.totals
    scale = e.operating_hours / t["hours"]
    sec = 3600.0 * t["hours"]
    q_reb = max(p.reboiler_duty for p in pr.points)
    sizes = {
        "absorber": math.pi * d.diameter ** 2 / 4.0 * d.packed_height,
        "stripper_package": q_reb / 1e3,
        "heat_exchangers": 1.6 * q_reb / 1e3,    # condenser + lean cooler ~
        "pumps": 0.0,
        "blower": 0.0,
        "liquefaction": max(p.co2_captured for p in pr.points) * 86.4,
        "storage_tank": pr.storage.tank_volume,
        "waste_heat_unit": max(p.thermal_from_waste_heat
                               for p in pr.points) / 1e3,
    }
    u = case.utilities
    from .constants import LHV_FUEL

    fuel_e = sum(p.electrical_duty * u.sfoc_generator * p.hours for p in pr.points)
    fuel_q = sum(max(p.reboiler_duty - p.thermal_from_waste_heat, 0.0) * p.hours
                 / (LHV_FUEL[u.boiler_fuel] * u.boiler_efficiency)
                 for p in pr.points)
    hrs = t["hours"]
    res = evaluate(
        "MEA absorber over the load profile", sizes,
        fuel_aux_kg_s=fuel_e / hrs, fuel_boiler_kg_s=fuel_q / hrs,
        captured_kg_s=t["co2_captured_t"] * 1e3 / sec,
        net_avoided_kg_s=t["net_avoided_t"] * 1e3 / sec, spec=e)
    res.warnings.append(
        f"profile of {hrs:.0f} h scaled to {e.operating_hours:.0f} h/year "
        f"(factor {scale:.2f}); pumps and blower costed at zero here -- "
        f"use evaluate_chain for them")
    return res


SENSITIVITY = {
    "capex_multiplier": (0.7, 1.5),
    "fuel_price_aux": (0.5, 1.5),
    "fuel_price_boiler": (0.5, 1.5),
    "operating_hours": (0.5, 1.5),
    "discount_rate": (0.5, 1.5),
    "solvent_price": (0.5, 2.0),
}


def sensitivity(r, spec: EconomicsSpec | None = None,
                ranges: dict | None = None) -> list[tuple[str, float, float, float]]:
    """E125 tornado for a ChainResult: (input, low c_av, base c_av, high c_av)."""
    e = spec or EconomicsSpec()
    ranges = ranges or SENSITIVITY
    base = evaluate_chain(r, e).cost_per_t_avoided
    out = []
    for k, (lo, hi) in ranges.items():
        vals = []
        for f in (lo, hi):
            if k == "capex_multiplier":
                s = replace(e, installation_factor=e.installation_factor * f)
            else:
                s = replace(e, **{k: getattr(e, k) * f})
            vals.append(evaluate_chain(r, s).cost_per_t_avoided)
        out.append((k, vals[0], base, vals[1]))
    out.sort(key=lambda x: -abs(x[3] - x[1]))
    return out


def report(c: CostResult) -> str:
    L = [f"Techno-economic screening (E120-E125)  --  {c.technology}",
         "-" * 72,
         "  purchased equipment (USD):"]
    for k, v in sorted(c.purchased.items(), key=lambda x: -x[1]):
        L.append(f"    {k:22s} {v:12,.0f}")
    L += [f"  installed CAPEX            {c.capex:12,.0f} USD",
          f"  CRF / annualised CAPEX     {c.crf:12.4f} / {c.annual_capex:,.0f} USD/y",
          "  OPEX (USD/y):"]
    for k, v in c.opex.items():
        L.append(f"    {k:22s} {v:12,.0f}")
    L += [f"  CO2 captured / net avoided {c.annual_captured_t:12,.0f} / "
          f"{c.annual_net_avoided_t:,.0f} t/y",
          f"  cost per t captured        {c.cost_per_t_captured:12,.0f} USD/t",
          f"  cost per t avoided         {c.cost_per_t_avoided:12,.0f} USD/t"
          f"   (= break-even carbon price)"]
    for w in c.warnings:
        L.append(f"  ! {w}")
    return "\n".join(L) + "\n"


def read_economics(r, raw: dict) -> EconomicsSpec:
    """Parse a case file's 'economics' section (prices in USD, masses in t)."""
    S = "economics"
    items = dict(DEFAULT_ITEMS)
    for k, v in raw.get("items", {}).items():
        base = items.get(k, (0.0, 1.0, 0.6, ""))
        items[k] = (float(v.get("C_ref_USD", base[0])),
                    float(v.get("S_ref", base[1])),
                    float(v.get("exponent", base[2])),
                    v.get("unit", base[3]))
    d = EconomicsSpec()
    kw = {}
    for name in ("membrane_cost_per_m2", "membrane_life_years", "cepci_ratio",
                 "installation_factor", "contingency", "discount_rate",
                 "lifetime_years", "operating_hours", "fuel_price_aux",
                 "fuel_price_boiler", "solvent_price", "solvent_makeup_kg_per_t",
                 "maintenance_fraction", "offloading_cost", "carbon_price"):
        kw[name] = r.num(S, raw, name, getattr(d, name))
    return EconomicsSpec(items=items, source_note=raw.get(
        "source_note", d.source_note), **kw)
