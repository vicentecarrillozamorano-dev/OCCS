"""Human-readable reports. No physics lives here."""

from __future__ import annotations

from .chain import ChainResult
from .properties import vle


def _h(title: str) -> str:
    return f"\n{title}\n{'-' * len(title)}\n"


def report(res: ChainResult, case_name: str = "",
           defaults_used: list[str] | None = None,
           vle_model: str | None = None) -> str:
    op, cap, en, st = res.engine, res.capture, res.energy, res.storage
    d = cap.detail
    L: list[str] = []

    L.append("=" * 72)
    L.append(f"OCCS screening result  --  {case_name}")
    L.append(f"technology: {res.technology}")
    L.append("=" * 72)

    L.append(_h("1. Engine and exhaust  (E1-E4)").rstrip())
    L.append(f"  shaft power              {op.shaft_power / 1e6:9.3f} MW")
    L.append(f"  fuel                    {op.fuel.name:>9s}  "
             f"C_F = {op.fuel.carbon_factor:.3f} kg CO2/kg")
    L.append(f"  fuel burned             {op.m_fuel * 3600:9.1f} kg/h")
    L.append(f"  excess-air ratio        {op.lam:9.3f}")
    L.append(f"  exhaust flow            {op.exhaust.mass_flow * 3600:9.0f} kg/h")
    L.append(f"  exhaust temperature     {op.exhaust.T - 273.15:9.1f} degC")
    L.append(f"  CO2 in exhaust          {100 * op.exhaust.y['CO2']:9.2f} vol%")
    L.append(f"  H2O in exhaust          {100 * op.exhaust.y['H2O']:9.2f} vol%")
    L.append(f"  O2 in exhaust           {100 * op.exhaust.y['O2']:9.2f} vol%")
    L.append(f"  CO2 rate (statutory)    {op.co2_statutory * 3600:9.0f} kg/h")
    L.append(f"  CO2 rate (stoichiom.)   {op.co2_stoichiometric * 3600:9.0f} kg/h")

    L.append(_h("2. Quench / direct-contact cooler  (E21-E23)").rstrip())
    L.append(f"  outlet temperature      {res.quench.gas_out.T - 273.15:9.1f} degC")
    L.append(f"  inlet water dew point   "
             f"{res.quench.dew_point_in - 273.15:9.1f} degC")
    L.append(f"  mode                    {res.quench.mode:>9s}")
    if res.quench.mode == "condensing":
        L.append(f"  water condensed         "
                 f"{res.quench.water_condensed_mass * 3600:9.0f} kg/h")
    else:
        L.append(f"  water evaporated        "
                 f"{res.quench.water_makeup_mass * 3600:9.0f} kg/h "
                 f"(make-up the contact loop must supply)")
    L.append(f"  cooling duty            {res.quench.cooling_duty / 1e3:9.0f} kW")
    L.append(f"  CO2 after quench        "
             f"{100 * res.quench.gas_out.y['CO2']:9.2f} vol%")

    L.append(_h("3. Capture unit").rstrip())
    L.append(f"  CO2 captured            {cap.co2_captured * 3600:9.0f} kg/h")
    L.append(f"  capture fraction        {100 * cap.capture_fraction:9.1f} %")
    if "diameter" in d:
        L.append(f"  column diameter         {d['diameter']:9.2f} m"
                 f"   (set by {d['binding_constraint']})")
        L.append(f"    dP-limited            {d['diameter_dP_limited']:9.2f} m")
        L.append(f"    flood-limited         "
                 f"{d['diameter_flood_limited']:9.2f} m")
        L.append(f"  packed height           {d['packed_height']:9.2f} m")
        L.append(f"  N_OG / H_OG             {d['N_OG']:9.2f} / "
                 f"{d['H_OG']:.3f} m")
        L.append(f"  absorption factor A     "
                 f"{d['absorption_factor_A']:9.2f}")
        L.append(f"  F-factor / % of flood   {d['F_factor']:9.2f} Pa^0.5 / "
                 f"{100 * d['flood_fraction']:.0f} %")
        L.append(f"  superficial velocity    "
                 f"{d['superficial_velocity']:9.2f} m/s")
        L.append(f"  lean / rich loading     {d['alpha_lean']:9.3f} / "
                 f"{d['alpha_rich']:.3f}  (pinch {d['alpha_pinch']:.3f})")
        L.append(f"  solvent circulation     "
                 f"{d['solvent_mass_flow'] * 3600 / 1000:9.1f} t/h")
        L.append(f"  L/G (mass)              {d['L_over_G_mass']:9.3f}")
        L.append(f"  circulation / minimum   "
                 f"{d['n_mea'] / d['n_mea_min']:9.2f}")
        L.append(f"  liquid temperature rise {d['dT_liquid']:9.2f} K")
        L.append(f"  dH_abs at mean loading  "
                 f"{d['dh_absorption'] / 1e3:9.1f} kJ/mol"
                 f"   (predicted, not specified)")
        L.append(f"  MEA in treated gas      "
                 f"{d['mea_in_treated_gas_ppm']:9.1f} ppm (upper bound)")
        L.append(f"  MEA loss                "
                 f"{d['mea_loss_mass'] * 3600:9.3f} kg/h (upper bound)")
    if "n_stages" in d:
        L.append(f"  stages                  {d['n_stages']:9d}")
        L.append(f"  stage cuts              "
                 f"{', '.join('%.3f' % c for c in d['stage_cuts']):>9s}")
        L.append(f"  stage areas m2          "
                 f"{', '.join('%.0f' % a for a in d['stage_areas']):>9s}")
        L.append(f"  total membrane area     {d['membrane_area']:9.0f} m2")
        L.append(f"  CO2 recovery            {100 * d['recovery']:9.1f} %")
        L.append(f"  product purity          {100 * d['purity_wet']:9.1f} % CO2"
                 f"   ({100 * d['purity_dry']:.1f} % dry)")
        p1 = d["stage1_permeate_composition"]
        L.append(f"  stage-1 permeate        "
                 f"CO2 {100 * p1.get('CO2', 0):.1f} %, "
                 f"H2O {100 * p1.get('H2O', 0):.1f} %")
        L.append(f"  interstage water out    "
                 f"{d['water_condensed_interstage'] * 18.015e-3 * 3600:9.0f} kg/h")
        L.append(f"  feed compressor         "
                 f"{d['w_feed_compressor'] / 1e3:9.0f} kW")
        L.append(f"  interstage compressors  "
                 f"{d['w_interstage_compressors'] / 1e3:9.0f} kW")
        L.append(f"  product vacuum/pump     {d['w_vacuum_pump'] / 1e3:9.0f} kW")
        L.append(f"  specific energy         "
                 f"{d['specific_energy_kWh_per_t']:9.0f} kWh/t CO2")
        L.append(f"  recycle iterations      {d['recycle_iterations']:9d}")
    elif "membrane_area" in d:
        L.append(f"  membrane area           {d['membrane_area']:9.0f} m2")
        L.append(f"  stage cut               {d['stage_cut']:9.4f}")
        L.append(f"  permeate CO2 purity     {100 * d['y_permeate']:9.1f} %")
        L.append(f"  residue CO2             {100 * d['x_residue']:9.3f} %")
        L.append(f"  pressure ratio          {d['pressure_ratio']:9.2f}")
        L.append(f"  feed compressor         "
                 f"{d['w_feed_compressor'] / 1e3:9.0f} kW")
        L.append(f"  permeate vacuum pump    {d['w_vacuum_pump'] / 1e3:9.0f} kW")
        L.append(f"  specific energy         "
                 f"{d['specific_energy_kWh_per_t']:9.0f} kWh/t CO2")
    L.append(f"  gas-side dP              {cap.gas_side_dP:9.0f} Pa")
    L.append(f"  footprint / height      {cap.footprint:9.1f} m2 / "
             f"{cap.height:.1f} m")

    L.append(_h("4. Exhaust pressure-drop budget  (E18)").rstrip())
    L.append(f"  capture unit            {cap.gas_side_dP:9.0f} Pa")
    L.append(f"  quench + ducting + wash "
             f"{res.dP_total - cap.gas_side_dP:9.0f} Pa")
    L.append(f"  TOTAL                   {res.dP_total:9.0f} Pa")
    L.append(f"  allowable               {res.dP_allowable:9.0f} Pa")
    L.append(f"  feasible                "
             f"{'yes' if res.dP_feasible else 'NO':>9s}")
    L.append(f"  blower power            {res.blower_power / 1e3:9.0f} kW")
    ax = getattr(res, "auxiliaries", None)
    if ax is not None and ax.total > 0.0:                          # [0.6]
        L.append(f"  solvent pumps           {(ax.rich_pump + ax.lean_pump) / 1e3:9.1f} kW   (E47)")
        L.append(f"  sea-water pumps         {ax.cooling_water / 1e3:9.1f} kW   "
                 f"({ax.cw_flow * 3600:.0f} m3/h, E48)")

    if res.loop is not None:
        lp = res.loop
        L.append(_h("4b. Solvent regeneration loop  (E70-E76)").rstrip())
        L.append(f"  lean loading            {lp.lean_loading:9.3f}"
                 f"   (PREDICTED, not specified)")
        L.append(f"  p_CO2 at reboiler       "
                 f"{lp.p_co2_reboiler / 1e5:9.3f} bar")
        L.append(f"  specific reboiler duty  "
                 f"{lp.specific_duty_gj_per_t:9.2f} GJ/t CO2")
        L.append(f"    sensible              "
                 f"{lp.sensible_duty / 1e3:9.0f} kW")
        L.append(f"    desorption            "
                 f"{lp.desorption_duty / 1e3:9.0f} kW")
        L.append(f"    stripping steam       "
                 f"{lp.stripping_steam_duty / 1e3:9.0f} kW")
        L.append(f"    reflux reheating      "
                 f"{lp.reflux_duty / 1e3:9.0f} kW")
        L.append(f"  overhead H2O / CO2      "
                 f"{lp.overhead_water_ratio:9.2f} mol/mol")
        L.append(f"  condenser duty          "
                 f"{lp.condenser_duty / 1e3:9.0f} kW")
        L.append(f"  lean cooler duty        "
                 f"{lp.lean_cooler_duty / 1e3:9.0f} kW")
        L.append(f"  dH_abs at mean loading  "
                 f"{lp.dh_absorption / 1e3:9.1f} kJ/mol   ("
                 + ("E68, calorimetry" if lp.dh_source == "calorimetric"
                    else "E63, Gibbs-Helmholtz") + ")")
        L.append(f"  coupling iterations     {res.loop_iterations:9d}")

    L.append(_h("5. Storage and voyage  (E50-E54)").rstrip())
    L.append(f"  liquefaction power      "
             f"{st.liquefaction_power / 1e3:9.0f} kW")
    L.append(f"  CO2 per voyage          {st.co2_per_voyage / 1000:9.1f} t")
    L.append(f"  liquid volume           {st.liquid_volume:9.1f} m3")
    L.append(f"  gross tank volume       {st.tank_volume:9.1f} m3")
    L.append(f"  added mass (total)      "
             f"{st.total_added_mass / 1000:9.1f} t")
    if res.storage_conditions:
        T_s, P_s = res.storage_conditions
        L.append(f"  storage condition       {T_s - 273.15:9.1f} degC, "
                 f"{P_s / 1e5:.1f} bar  (as specified; E50 uses the stated "
                 f"specific power)")

    L.append(_h("6. Ship energy and NET CO2  (E40-E46)").rstrip())
    L.append(f"  electrical demand       {en.electrical_duty / 1e3:9.0f} kW")
    L.append(f"  thermal demand          {en.thermal_duty / 1e6:9.2f} MW")
    L.append(f"    from exhaust heat     "
             f"{en.thermal_from_waste_heat / 1e6:9.2f} MW   (carbon-free, E46)")
    L.append(f"    from boiler fuel      {en.thermal_from_boiler / 1e6:9.2f} MW")
    if en.waste_heat_available == en.waste_heat_available:   # not NaN
        L.append(f"  exhaust heat above limit"
                 f"{en.waste_heat_available / 1e6:9.2f} MW")
    L.append(f"  steam required          {en.steam_required * 3600:9.0f} kg/h")
    L.append(f"  cooling duty            {en.cooling_duty / 1e6:9.2f} MW")
    L.append(f"  fuel for electricity    {en.fuel_electrical * 3600:9.1f} kg/h")
    L.append(f"  fuel for heat           {en.fuel_thermal * 3600:9.1f} kg/h")
    L.append(f"  fuel penalty            {100 * en.fuel_penalty:9.1f} %"
             f"   (energy basis)")
    L.append("")
    L.append(f"  CO2 captured            {en.co2_captured * 3600:9.0f} kg/h")
    L.append(f"  CO2 parasitic           {en.co2_parasitic * 3600:9.0f} kg/h")
    L.append(f"  CO2 baseline            {en.co2_baseline * 3600:9.0f} kg/h")
    L.append(f"  NET CO2 avoided         {en.net_co2_avoided * 3600:9.0f} kg/h")
    L.append(f"  NET reduction           {100 * en.net_reduction:9.1f} %")
    L.append(f"  (capture fraction was   "
             f"{100 * cap.capture_fraction:9.1f} %)")

    if res.warnings:
        L.append(_h("Warnings").rstrip())
        for w in res.warnings:
            L.append(f"  ! {w}")

    L.append(_h("Provisional model elements").rstrip())
    for p in res.provisional:
        L.append(f"  * {p}")
    if "diameter" in d:
        # the model the CASE uses, not the package default (fixed in 0.5)
        for k, v in vle.model_info(vle_model).items():
            if not k.startswith("_"):
                L.append(f"  * VLE {k}: {v}")
    if defaults_used:
        L.append(_h("Defaults used (inputs the case did not give)").rstrip())
        for item in defaults_used:
            L.append(f"  - {item}")
    L.append("")
    return "\n".join(L)


def compare(results: dict[str, ChainResult]) -> str:
    """One-line-per-technology comparison on the ship's terms."""
    if not results:
        return "no results\n"
    rows = [
        ("technology", "cap%", "net%", "el kW", "th MW", "dP Pa",
         "m2", "t added"),
    ]
    for key, r in results.items():
        rows.append((
            key,
            f"{100 * r.capture.capture_fraction:.1f}",
            f"{100 * r.energy.net_reduction:.1f}",
            f"{r.energy.electrical_duty / 1e3:.0f}",
            f"{r.energy.thermal_duty / 1e6:.2f}",
            f"{r.dP_total:.0f}",
            f"{r.capture.footprint:.0f}",
            f"{r.storage.total_added_mass / 1000:.0f}",
        ))
    w = [max(len(str(r[i])) for r in rows) for i in range(len(rows[0]))]
    out = []
    for i, r in enumerate(rows):
        out.append("  ".join(str(v).rjust(w[j]) for j, v in enumerate(r)))
        if i == 0:
            out.append("-" * len(out[-1]))
    return "\n".join(out) + "\n"
