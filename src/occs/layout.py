"""Plant layout: volume, mass, plan area and height of the MEA plant.  [0.8]

The question a small-vessel owner asks first is not "how much CO2?" but "where
does it go, and what does it weigh?". This module turns the design column, the
regeneration loop and the storage of one design point into an equipment list
with, for every item, its envelope (diameter or plan dimensions and height),
its plan area, its volume and its dry and operating mass, and checks the
totals against what the vessel can offer (the optional ``vessel`` section of a
case: free height, free deck area, free volume, admissible mass).

Every allowance below is a PLACEHOLDER of the right order for a small packed
plant; they are inputs (``layout`` section of the case) and are listed in the
report. They are meant to be replaced by vendor data, not tuned.

References
----------
E150 Column height: packed height plus sump, distributors, redistributors,
     wash section and top allowance,
        H = Z + h_sump + n_beds h_dist + h_wash + h_top,
        n_beds = ceil(Z / Z_bed,max),  h_sump = max(h_min, L t_res / (rho_L A)).
     Bed length limit and allowances: usual practice for random packing
     (e.g. Kister, Distillation Design, 1992, ch. 8; Seider et al., 2017).
E151 Shell mass of a cylindrical vessel with two heads,
        m = rho_s t (pi D H + 2 * 1.1 * pi D^2/4) (1 + f_int),
     with the wall at its minimum fabrication thickness (low-pressure columns),
     f_int the internals allowance.
E152 Stripper diameter from the vapour load at its bottom: F = u sqrt(rho_V)
     at the same fraction of the packing's maximum F-factor as the absorber;
     vapour = stripping steam + CO2, ideal gas at (P_strip, T_reb).
E153 Heat-exchanger area A = Q / (U dT_lm); volume A / a_v and mass A m_A
     with a compactness a_v and a mass per area per exchanger type.
E154 Solvent inventory and its tanks: M = L_design tau_inv (as E141),
     V = M / rho_L / f_fill; vertical tank with H/D = h_ratio.
E155 Totals: plan area = access factor x sum of item plan areas; volume =
     access factor x sum of (item plan area x item height), the space the
     items take with access around them; envelope height = tallest item (it
     decides WHERE the plant can go). Fit check against the vessel limits.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import storage as storage_mod

R_GAS = 8.314462618
M_CO2, M_H2O = 0.04401, 0.018015


@dataclass
class LayoutSpec:
    """Allowances. All PLACEHOLDER unless a vendor value is given."""

    # E150 column allowances
    bed_max: float = 6.0            # m of random packing per bed
    h_distributor: float = 0.6      # m per bed (distributor + support)
    h_wash: float = 1.5             # m, water-wash section on the absorber
    h_top: float = 0.8              # m, demister and top head
    h_sump_min: float = 0.8         # m, sump and gas inlet
    sump_residence: float = 180.0   # s of solvent in the sump
    # E151 shells
    rho_steel: float = 7850.0       # kg/m3
    wall_thickness: float = 0.006   # m, minimum fabrication thickness
    internals_fraction: float = 0.25   # of the shell mass
    packing_bulk_density: float = 300.0  # kg/m3, 25 mm metal random packing
    liquid_holdup: float = 0.05     # m3 liquid per m3 packing
    rho_solvent: float = 1050.0     # kg/m3
    # direct-contact cooler (quench) as its own column of the absorber diameter
    quench_height: float = 3.0      # m
    # stripper
    stripper_packed_height: float = 4.0   # m
    stripper_extra_height: float = 2.5    # m, sump, distributor, reflux, top
    # E153 exchangers: U W/(m2 K), compactness m2/m3, mass kg/m2
    U_reboiler: float = 800.0
    U_plate: float = 1500.0         # cross exchanger and coolers
    U_exhaust: float = 40.0         # exhaust-gas boiler, gas side
    dT_reboiler: float = 20.0       # K, heating medium above the reboiler
    a_v_plate: float = 60.0
    a_v_shell: float = 25.0
    a_v_exhaust: float = 150.0
    m_a_plate: float = 25.0
    m_a_shell: float = 60.0
    m_a_exhaust: float = 30.0
    T_seawater: float = 288.15      # K
    dT_seawater: float = 10.0       # K rise
    # E154 inventory
    tau_inventory: float = 3000.0   # s, as dynamics.LoopDynamicsSpec
    tank_fill: float = 0.8
    tank_h_ratio: float = 1.5
    tank_mass_per_volume: float = 120.0   # kg/m3, atmospheric tank
    # rotating machines: blower, pumps, CO2 compressor (skids)
    skid_area_per_kW: float = 0.02  # m2/kW
    skid_area_min: float = 0.5      # m2 per skid
    skid_height: float = 1.5        # m
    skid_mass_per_kW: float = 15.0  # kg/kW
    # E155
    access_factor: float = 1.6      # plan area with access / equipment area


@dataclass
class VesselLimits:
    """What the vessel offers the plant. Any field left None is not checked."""

    free_height: float | None = None      # m
    free_area: float | None = None        # m2
    free_volume: float | None = None      # m3
    admissible_mass: float | None = None  # kg (operating)
    enclosed_volume: float | None = None  # m3, for the volume share
    max_volume_share: float = 0.02        # of the enclosed volume (THEMS: 1-2 %)
    location: str = ""                    # where the plant is meant to go


@dataclass
class Item:
    name: str
    kind: str                 # column | exchanger | tank | skid
    diameter: float           # m (0 for rectangular items)
    height: float             # m
    plan_area: float          # m2
    volume: float             # m3, envelope
    dry_mass: float           # kg
    operating_mass: float     # kg
    note: str = ""


@dataclass
class LayoutResult:
    items: list[Item]
    plan_area: float          # m2 incl. access
    envelope_height: float    # m
    volume: float             # m3 on board
    dry_mass: float           # kg
    operating_mass: float     # kg (incl. solvent and stored CO2 at full tank)
    checks: dict = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    spec: LayoutSpec | None = None


# --------------------------------------------------------------------------
def column_height(Z: float, D: float, L: float, s: LayoutSpec, *,
                  wash: bool) -> tuple[float, int, float]:
    """(total height, number of beds, sump height). E150."""
    A = math.pi * D * D / 4.0
    n_beds = max(1, math.ceil(Z / s.bed_max - 1e-9))
    h_sump = max(s.h_sump_min, L / s.rho_solvent * s.sump_residence / A)
    H = Z + h_sump + n_beds * s.h_distributor + (s.h_wash if wash else 0.0) + s.h_top
    return H, n_beds, h_sump


def shell_mass(D: float, H: float, s: LayoutSpec) -> float:
    """Shell plus heads plus internals allowance, kg. E151."""
    area = math.pi * D * H + 2 * 1.1 * math.pi * D * D / 4.0
    return s.rho_steel * s.wall_thickness * area * (1.0 + s.internals_fraction)


def stripper_diameter(steam_rate: float, co2_rate: float, *, P: float, T: float,
                      f_design: float) -> float:
    """Packed-stripper diameter from the bottom vapour load, m. E152."""
    n = steam_rate / M_H2O + co2_rate / M_CO2
    m = steam_rate + co2_rate
    if n <= 0.0:
        return 0.0
    rho_v = P * (m / n) / (R_GAS * T)
    u = f_design / math.sqrt(rho_v)
    A = (n * R_GAS * T / P) / u
    return math.sqrt(4.0 * A / math.pi)


def lmtd(dt1: float, dt2: float) -> float:
    if dt1 <= 0.0 or dt2 <= 0.0:
        raise ValueError("temperature cross in an exchanger")
    return dt1 if abs(dt1 - dt2) < 1e-9 else (dt1 - dt2) / math.log(dt1 / dt2)


def exchanger(name: str, Q: float, U: float, dT_lm: float, a_v: float,
              m_a: float, *, h_max: float = 1.8, note: str = "") -> Item:
    """A = Q/(U dT_lm), envelope and mass from compactness. E153."""
    A = Q / (U * dT_lm) if Q > 0.0 else 0.0
    V = A / a_v
    h = min(h_max, max(0.5, V ** (1.0 / 3.0)))
    plan = V / h
    m = A * m_a
    return Item(name, "exchanger", 0.0, h, plan, V, m, m * 1.15,
                note or f"A = {A:.1f} m2, U = {U:.0f} W/(m2 K), dT_lm = {dT_lm:.1f} K")


def tank(name: str, V_liquid: float, s: LayoutSpec, *, contents: float,
         mass_per_volume: float | None = None, note: str = "") -> Item:
    """Vertical tank, H/D = h_ratio. E154 (also used for the CO2 tank)."""
    V = V_liquid
    D = (4.0 * V / (math.pi * s.tank_h_ratio)) ** (1.0 / 3.0) if V > 0 else 0.0
    H = s.tank_h_ratio * D
    mpv = s.tank_mass_per_volume if mass_per_volume is None else mass_per_volume
    dry = V * mpv
    return Item(name, "tank", D, H, D * D, V, dry, dry + contents, note)


def skid(name: str, power: float, s: LayoutSpec, note: str = "") -> Item:
    kW = power / 1e3
    plan = max(s.skid_area_min, s.skid_area_per_kW * kW)
    m = s.skid_mass_per_kW * kW
    return Item(name, "skid", 0.0, s.skid_height, plan, plan * s.skid_height,
                m, m, note or f"{kW:.1f} kW")


# --------------------------------------------------------------------------
def size_plant(case, *, D: float, Z: float, solvent_flow: float, loop,
               co2_captured: float, T_rich: float, waste_heat_used: float,
               exhaust_T: float, blower_power: float, pump_power: float,
               storage_result, spec: LayoutSpec | None = None,
               vessel: VesselLimits | None = None) -> LayoutResult:
    """Equipment list and totals for one design point. E150-E155."""
    s = spec or LayoutSpec()
    st, ab = case.stripper, case.absorber
    items: list[Item] = []
    warnings: list[str] = []
    A_abs = math.pi * D * D / 4.0

    # absorber (E150-E151)
    H, nb, hs = column_height(Z, D, solvent_flow, s, wash=True)
    dry = shell_mass(D, H, s) + s.packing_bulk_density * A_abs * Z
    liq = (s.liquid_holdup * A_abs * Z + A_abs * hs * 0.5) * s.rho_solvent
    items.append(Item("Absorber", "column", D, H, D * D, A_abs * H, dry,
                      dry + liq, f"Z = {Z:.2f} m in {nb} bed(s), wash section, "
                      f"sump {hs:.2f} m"))
    # quench (direct-contact cooler)
    Hq = s.quench_height
    dry_q = shell_mass(D, Hq, s) + s.packing_bulk_density * A_abs * 1.0
    items.append(Item("Quench (DCC)", "column", D, Hq, D * D, A_abs * Hq,
                      dry_q, dry_q + 0.3 * A_abs * 1025.0,
                      "PLACEHOLDER height; may sit under the absorber"))
    # stripper (E152)
    f_design = ab.design_flood_fraction * ab.packing.f_max
    Ds = stripper_diameter(loop.steam_rate, co2_captured, P=st.pressure,
                           T=st.T_reboiler, f_design=f_design)
    Ds = max(Ds, 0.15)
    Hs = s.stripper_packed_height + s.stripper_extra_height
    As = math.pi * Ds * Ds / 4.0
    dry_s = shell_mass(Ds, Hs, s) + s.packing_bulk_density * As * s.stripper_packed_height
    items.append(Item("Stripper", "column", Ds, Hs, Ds * Ds, As * Hs, dry_s,
                      dry_s + s.liquid_holdup * As * s.stripper_packed_height
                      * s.rho_solvent,
                      f"Z = {s.stripper_packed_height:.1f} m PLACEHOLDER"))

    # exchangers (E153)
    T_reb, T_lean_in = st.T_reboiler, st.T_lean_in
    items.append(exchanger("Reboiler", loop.reboiler_duty, s.U_reboiler,
                           s.dT_reboiler, s.a_v_shell, s.m_a_shell))
    dT_x = st.cross_exchanger_approach
    T_rich_out = T_reb - dT_x
    Q_cross = solvent_flow * st.cp_solvent * max(T_rich_out - T_rich, 0.0)
    items.append(exchanger("Lean/rich exchanger", Q_cross, s.U_plate, dT_x,
                           s.a_v_plate, s.m_a_plate))
    sw_in, sw_out = s.T_seawater, s.T_seawater + s.dT_seawater
    T_lean_hot = T_rich + dT_x
    if loop.lean_cooler_duty > 0.0:
        items.append(exchanger(
            "Lean cooler", loop.lean_cooler_duty, s.U_plate,
            lmtd(T_lean_hot - sw_out, T_lean_in - sw_in), s.a_v_plate, s.m_a_plate))
    T_top = T_reb - st.T_top_approach
    items.append(exchanger(
        "Condenser", loop.condenser_duty, s.U_plate * 0.6,
        lmtd(T_top - sw_out, st.T_condenser - sw_in), s.a_v_plate, s.m_a_plate))
    if waste_heat_used > 0.0:
        T_eg_out = case.utilities.economizer_T_out_min
        hot = max(exhaust_T, T_eg_out + 1.0)
        dT = lmtd(hot - (T_reb + s.dT_reboiler), T_eg_out - T_reb)
        items.append(exchanger("Exhaust-gas boiler", waste_heat_used,
                               s.U_exhaust, dT, s.a_v_exhaust, s.m_a_exhaust,
                               h_max=1.5))

    # inventory tanks (E154)
    M_inv = solvent_flow * s.tau_inventory
    V_inv = M_inv / s.rho_solvent / s.tank_fill
    for nm in ("Rich solvent tank", "Lean solvent tank"):
        items.append(tank(nm, V_inv / 2.0, s, contents=M_inv / 2.0,
                          note=f"{s.tau_inventory / 60:.0f} min of design flow, total"))

    # machines
    items.append(skid("Blower", blower_power, s))
    items.append(skid("Pumps", pump_power, s))
    sr = storage_result
    if sr.liquefaction_power > 0.0:
        items.append(skid("CO2 compression / liquefaction", sr.liquefaction_power, s,
                          note=f"{sr.mode}, {sr.liquefaction_power / 1e3:.1f} kW"))
    # CO2 tank
    mpv = (sr.tank_mass_empty / sr.tank_volume) if sr.tank_volume > 0 else 0.0
    items.append(tank("CO2 tank", sr.tank_volume, s, contents=sr.co2_per_voyage,
                      mass_per_volume=mpv,
                      note=f"{sr.mode}, {sr.storage_P / 1e5:.0f} bar, "
                           f"{sr.co2_per_voyage / 1e3:.2f} t per offload"))

    # totals (E155)
    plan = sum(i.plan_area for i in items) * s.access_factor
    Hmax = max(i.height for i in items)
    vol = s.access_factor * sum(i.plan_area * i.height for i in items)
    dry_t = sum(i.dry_mass for i in items)
    op_t = sum(i.operating_mass for i in items)
    checks: dict = {}
    if vessel is not None:
        def chk(key, value, limit):
            if limit is not None:
                checks[key] = (float(value), float(limit), bool(value <= limit))
        tallest = max((i for i in items), key=lambda i: i.height)
        chk("height_m", tallest.height, vessel.free_height)
        chk("plan_area_m2", plan, vessel.free_area)
        chk("volume_m3", vol, vessel.free_volume)
        chk("operating_mass_kg", op_t, vessel.admissible_mass)
        if vessel.enclosed_volume:
            share = float(vol / vessel.enclosed_volume)
            checks["volume_share"] = (share, vessel.max_volume_share,
                                      bool(share <= vessel.max_volume_share))
        for k, (v, lim, ok) in checks.items():
            if not ok:
                warnings.append(f"{k}: {v:.3g} exceeds the vessel limit {lim:.3g}")
    if D / 0.025 < 10:
        warnings.append(f"D/d_packing = {D / 0.025:.0f} < 10: wall flow; use "
                        f"smaller packing or structured packing")
    return LayoutResult(items, plan, Hmax, vol, dry_t, op_t, checks, warnings, s)


# --------------------------------------------------------------------------
def evaluate(case, *, design=None, profile_result=None,
             spec: LayoutSpec | None = None,
             vessel: VesselLimits | None = None) -> LayoutResult:
    """Design the column (E110) unless given, solve it and the loop at the
    design load, size the storage for the offload interval and lay the plant
    out. With a ``profile_result`` the storage uses the profile's mean capture
    rate; without one, the design-point rate (conservative)."""
    from . import conditioning, loop as loop_mod, profile as pf
    from .auxiliaries import auxiliary_power

    spec = spec or getattr(case, "layout", None) or LayoutSpec()
    vessel = vessel or getattr(case, "vessel", None)
    ev = pf.ProfileEvaluator(case, case.engine_map, case.profile, case.off_design)
    design = design or (profile_result.design if profile_result else ev.design())
    op, q = ev.quenched_gas(design.design_load)
    treated = min(q.gas_out.n, design.gas_design)
    gas = pf._scale_gas(q.gas_out, treated)
    _, res = ev.solve_column(ev.rate_spec(design), gas)
    d = res.detail
    L = design.solvent_design
    lp = loop_mod.solve_loop(case.stripper, solvent_mass_flow=L, n_mea=d["n_mea"],
                             rich_loading=d["alpha_rich"], T_rich=d["T_liquid_out"],
                             lean_loading=design.lean_loading)
    from . import energy
    q_exh = energy.exhaust_waste_heat(op.exhaust,
                                      case.utilities.economizer_T_out_min)
    used = min(q_exh, lp.reboiler_duty) if case.utilities.waste_heat_credit else 0.0
    dP = case.conditioning.dP_fixed + res.gas_side_dP
    w_blower = conditioning.blower_power(gas, dP, case.conditioning.blower_efficiency)
    aux = auxiliary_power(
        case.auxiliaries,
        cooling_duty=lp.condenser_duty + lp.lean_cooler_duty + q.cooling_duty,
        solvent_mass_flow=L,
        absorber_height=design.packed_height + case.absorber.freeboard,
        P_absorber=gas.P, P_stripper=case.stripper.pressure)
    if profile_result is not None:
        t = profile_result.totals
        rate = t["co2_captured_t"] * 1e3 / (t["hours"] * 3600.0)
    else:
        rate = res.co2_captured
    sr = storage_mod.size_storage(case.storage, rate)
    sr.liquefaction_power = case.storage.resolved()["specific_power"] * res.co2_captured
    return size_plant(case, D=design.diameter, Z=design.packed_height,
                      solvent_flow=L, loop=lp, co2_captured=res.co2_captured,
                      T_rich=d["T_liquid_out"], waste_heat_used=used,
                      exhaust_T=op.exhaust.T, blower_power=w_blower,
                      pump_power=aux.total, storage_result=sr, spec=spec,
                      vessel=vessel)


def report(res: LayoutResult, title: str = "") -> str:
    L = ["=" * 78, f"PLANT LAYOUT  {title}".rstrip(), "=" * 78,
         f"  {'item':30s}{'D m':>6s}{'H m':>7s}{'plan m2':>9s}{'vol m3':>8s}"
         f"{'dry t':>8s}{'oper t':>8s}"]
    for i in res.items:
        L.append(f"  {i.name:30s}{(f'{i.diameter:.2f}' if i.diameter else '-'):>6s}"
                 f"{i.height:7.2f}{i.plan_area:9.2f}{i.volume:8.2f}"
                 f"{i.dry_mass / 1e3:8.2f}{i.operating_mass / 1e3:8.2f}")
    L.append("-" * 78)
    L.append(f"  plan area with access   {res.plan_area:8.1f} m2 "
             f"(x{res.spec.access_factor:g})")
    L.append(f"  envelope height         {res.envelope_height:8.1f} m (tallest item)")
    L.append(f"  volume on board         {res.volume:8.1f} m3")
    L.append(f"  dry / operating mass    {res.dry_mass / 1e3:8.1f} / "
             f"{res.operating_mass / 1e3:.1f} t")
    for k, (v, lim, ok) in res.checks.items():
        L.append(f"  check {k:22s} {v:10.3g} vs {lim:10.3g}  {'OK' if ok else 'EXCEEDS'}")
    for w in res.warnings:
        L.append(f"  WARNING: {w}")
    L.append("  All allowances are PLACEHOLDERS (docs/theory.md 4.22).")
    return "\n".join(L)
