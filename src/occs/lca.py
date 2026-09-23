"""Screening life-cycle hooks: net climate benefit per year. [0.6]

The WP6 starting point. The chain already closes the OPERATIONAL books on a
tank-to-wake basis (E40-E46). This module adds the upstream and embodied
terms that a preliminary LCA needs, with generic emission factors that are
PLACEHOLDERS to be replaced by inventory data (ecoinvent or equivalent) for
the named equipment, materials and fuels.

System boundary: the capture plant on board, from raw materials to the
delivery of liquid CO2 at the quay; the fate of the CO2 ashore is outside it
(taken as permanent storage). Climate change only (kg CO2e, GWP100).

References
----------
E130 Well-to-tank emissions of the fuel the plant burns:
         M_WTT = sum_f m_f,plant EF_WTT,f
E131 Solvent supply:  M_solv = m_MEA,makeup EF_MEA
E132 Embodied emissions, annualised over the plant life:
         M_emb = (m_steel EF_steel + A_mem EF_mem) / N_life
     with the steel mass taken from the chain's added dry mass (column
     shells, tank, skids) -- itself a placeholder allowance.
E133 Net climate benefit per year:
         B = M_captured - M_parasitic,TTW - M_WTT - M_solv - M_emb
     and a benefit ratio  B / M_baseline,TTW.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class LCASpec:
    # kg CO2e per kg fuel, well-to-tank. PLACEHOLDERS of the order of the
    # FuelEU Maritime default WtT factors (g CO2e/MJ x LHV); verify before use
    ef_wtt: dict = field(default_factory=lambda: {
        "HFO": 0.55, "LFO": 0.57, "MDO": 0.62, "MGO": 0.62, "LNG": 0.90})
    ef_mea: float = 3.0            # kg CO2e / kg MEA, PLACEHOLDER
    ef_steel: float = 2.0          # kg CO2e / kg steel, PLACEHOLDER
    ef_membrane: float = 5.0       # kg CO2e / m2 module, PLACEHOLDER
    solvent_makeup_kg_per_t: float = 1.5
    lifetime_years: float = 15.0
    operating_hours: float = 4000.0
    source_note: str = "PLACEHOLDER emission factors -- replace with inventory data"


@dataclass
class LCAResult:
    technology: str
    captured_t: float
    parasitic_ttw_t: float
    wtt_t: float
    solvent_t: float
    embodied_t: float
    benefit_t: float
    baseline_t: float
    warnings: list[str] = field(default_factory=list)

    @property
    def benefit_ratio(self) -> float:
        return self.benefit_t / self.baseline_t if self.baseline_t else float("nan")


def evaluate_chain(r, case, spec: LCASpec | None = None) -> LCAResult:
    """E130-E133 for one steady operating point run all year."""
    s = spec or LCASpec()
    en = r.energy
    sec = 3600.0 * s.operating_hours
    u = case.utilities
    cap_t = en.co2_captured * sec / 1e3
    wtt = (en.fuel_electrical * s.ef_wtt.get(u.aux_fuel, 0.6)
           + en.fuel_thermal * s.ef_wtt.get(u.boiler_fuel, 0.6)) * sec / 1e3
    d = r.capture.detail
    solv = (cap_t * s.solvent_makeup_kg_per_t * s.ef_mea / 1e3
            if "packed_height" in d else 0.0)
    steel = r.storage.total_added_mass - r.storage.co2_per_voyage
    emb = (max(steel, 0.0) * s.ef_steel
           + d.get("membrane_area", 0.0) * s.ef_membrane) / 1e3 / s.lifetime_years
    par = en.co2_parasitic * sec / 1e3
    base = en.co2_baseline * sec / 1e3
    B = cap_t - par - wtt - solv - emb
    return LCAResult(technology=r.technology, captured_t=cap_t,
                     parasitic_ttw_t=par, wtt_t=wtt, solvent_t=solv,
                     embodied_t=emb, benefit_t=B, baseline_t=base,
                     warnings=[s.source_note])


def report(x: LCAResult) -> str:
    L = [f"Screening LCA, climate change (E130-E133)  --  {x.technology}",
         "-" * 72,
         f"  CO2 captured                 {x.captured_t:10,.1f} t/y",
         f"  - parasitic, tank-to-wake    {x.parasitic_ttw_t:10,.1f}",
         f"  - fuel well-to-tank          {x.wtt_t:10,.1f}",
         f"  - solvent supply             {x.solvent_t:10,.1f}",
         f"  - embodied (annualised)      {x.embodied_t:10,.1f}",
         f"  = net climate benefit        {x.benefit_t:10,.1f} t CO2e/y   "
         f"({100 * x.benefit_ratio:.1f} % of the TTW baseline)"]
    for w in x.warnings:
        L.append(f"  ! {w}")
    return "\n".join(L) + "\n"


def read_lca(r, raw: dict) -> LCASpec:
    S = "lca"
    d = LCASpec()
    ef = dict(d.ef_wtt)
    ef.update({k: float(v) for k, v in raw.get("ef_wtt", {}).items()})
    return LCASpec(
        ef_wtt=ef,
        ef_mea=r.num(S, raw, "ef_mea", d.ef_mea),
        ef_steel=r.num(S, raw, "ef_steel", d.ef_steel),
        ef_membrane=r.num(S, raw, "ef_membrane", d.ef_membrane),
        solvent_makeup_kg_per_t=r.num(S, raw, "solvent_makeup_kg_per_t",
                                      d.solvent_makeup_kg_per_t),
        lifetime_years=r.num(S, raw, "lifetime_years", d.lifetime_years),
        operating_hours=r.num(S, raw, "operating_hours", d.operating_hours),
        source_note=raw.get("source_note", d.source_note),
    )
