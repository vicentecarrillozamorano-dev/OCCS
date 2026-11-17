"""Reduced dynamics of the solvent loop around the quasi-steady column. [0.7]

The column answers the gas in minutes; the slow states of an amine plant are
the solvent inventories (sumps, tanks, lines: ~50 min, theory.md 7.2) and the
heat supply. This module keeps the column algebraic -- the E110 design column,
solved rate-based on a grid of engine load x lean loading and interpolated --
and integrates the inventories and the heat supply around it. It is the
structure theory.md 7.2 asks for (ODEs around an algebraic column) and the
one a Simulink block can carry (two tables and three integrators).

What it is not: a validated dynamic model. The inventory masses, their split
and the heat-supply time constant are inputs with PLACEHOLDER defaults; the
column hold-up (1-2 min), wall and exchanger thermal mass, controllers and
the water balance are left out. Start-up uses an energy balance, not a
temperature profile. Validation against a pilot transient is case V9.

References
----------
E140 Rich inventory, perfectly mixed, mass M_R:
         M_R d(alpha_R)/dt = L (alpha_rich,col - alpha_R)
E141 Lean inventory, perfectly mixed, mass M_L:
         M_L d(alpha_L)/dt = L (alpha_lean,str - alpha_L)
     with M_R + M_L = L_design tau_inv and M_R = f_R (M_R + M_L).
E142 Equilibrium-limited stripper, quasi-steady: the lean loading is the
     achievable one alpha* of E70 while the heat suffices, and rises along the
     duty line of the loop model when it does not:
         alpha_lean,str = alpha*                       if Q_av >= Q_req(alpha*)
         Q_req(alpha_R, T_R, alpha_lean,str) = Q_av     otherwise
     Q_req per kg/s of solvent is tabulated from occs.loop.solve_loop on a grid
     of (alpha_R, T_R) as a value at alpha* and a slope in alpha_lean (the
     duty is linear in alpha_lean to < 3 % over the range used).
E143 Heat supply follows the quasi-steady demand with a first-order lag:
         tau_Q dQ_av/dt = Q_ss(load) - Q_av
E144 Column: capture of the treated gas = table(load, alpha_L), the rate-based
     E110 column at the load's solvent flow (E111 solvent schedule), bilinear
     interpolation. The rich loading and rich temperature come from the same
     table.
E145 Cold start: after an engine stop of length t_off the hot inventory has
     cooled by dT = (T_reb - T_amb)(1 - exp(-t_off / tau_cool)); restarting
     needs E_wu = f_hot (M_R + M_L) c_p dT, supplied at the heat capacity
     Q_max. No CO2 is captured until it has been supplied.
E146 Standby: with keep_hot the plant is held at temperature through stops at
     a standby heat Q_sb (PLACEHOLDER fraction of the design duty) and needs no
     warm-up.

Every linear update is the exact solution over a step with its inputs held
(exponential integrator), so the step only limits how often the column table
and the stripper are re-evaluated.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy.interpolate import RegularGridInterpolator


@dataclass
class LoopDynamicsSpec:
    tau_inventory: float = 3000.0      # s, total solvent residence time at the design flow (PLACEHOLDER, theory 7.2)
    rich_fraction: float = 0.5         # share of the inventory on the rich side (PLACEHOLDER)
    tau_heat: float = 300.0            # s, heat-supply lag E143 (PLACEHOLDER)
    dt: float = 20.0                   # s, re-evaluation step
    load_off: float = 0.05             # engine regarded as stopped below this load
    hot_fraction: float = 0.4          # share of the inventory that must reach T_reb at start-up (PLACEHOLDER)
    tau_cool: float = 8.0 * 3600.0     # s, cool-down time constant of the hot inventory (PLACEHOLDER)
    T_ambient: float = 298.15          # K
    keep_hot: bool = False             # E146
    standby_fraction: float = 0.05     # Q_sb / Q_design (PLACEHOLDER)
    heat_capacity_factor: float = 1.0  # Q_max / Q_design for the warm-up
    lean_offsets: tuple = (0.0, 0.01, 0.02, 0.035, 0.05, 0.07, 0.09, 0.12)
    n_loads: int = 16


@dataclass
class ColumnTable:
    """E144 table and E142 stripper table for one design column."""
    loads: np.ndarray
    alphas: np.ndarray
    capture: np.ndarray            # capture of the treated gas, [load, alpha]
    alpha_rich: np.ndarray
    T_rich: np.ndarray
    solvent: np.ndarray            # kg/s per load (E111 schedule)
    co2_in: np.ndarray             # kg/s CO2 into the column per load
    co2_engine: np.ndarray         # kg/s CO2 from the engine per load
    co2_captured_qs: np.ndarray    # kg/s, quasi-steady (E111)
    reboiler_qs: np.ndarray        # W, quasi-steady (E111)
    electrical_qs: np.ndarray      # W
    alpha_lean: float              # achievable lean loading alpha* (E70)
    n_mea_per_kg: float            # mol MEA per kg solvent
    q0: object = None              # interpolator: W per kg/s at alpha*, (alpha_R, T_R)
    slope: object = None           # interpolator: d(W per kg/s)/d(alpha_lean)
    design: object = None

    def _i2(self, Z, load, alpha):
        return float(RegularGridInterpolator(
            (self.loads, self.alphas), Z, bounds_error=False, fill_value=None)(
            [[load, alpha]])[0])

    def column(self, load: float, alpha: float) -> tuple[float, float, float]:
        a = min(max(alpha, self.alphas[0]), self.alphas[-1])
        return (self._i2(self.capture, load, a), self._i2(self.alpha_rich, load, a),
                self._i2(self.T_rich, load, a))

    def per_load(self, arr: np.ndarray, load: float) -> float:
        return float(np.interp(load, self.loads, arr))

    def q_req(self, L: float, aR: float, TR: float, alean: float) -> float:
        p = [[aR, TR]]
        return L * (float(self.q0(p)[0]) + float(self.slope(p)[0]) * (alean - self.alpha_lean))

    def q_ss(self, load: float) -> float:
        _, aR, TR = self.column(load, self.alpha_lean)
        return self.q_req(self.per_load(self.solvent, load), aR, TR, self.alpha_lean)


def build_table(case, spec: LoopDynamicsSpec | None = None, design=None) -> ColumnTable:
    """Tabulate the design column (E144) and the stripper duty (E142)."""
    from dataclasses import replace

    from . import loop
    from .profile import OperatingProfile, ProfileBin, ProfileEvaluator, _scale_gas

    s = spec or LoopDynamicsSpec()
    em, od = case.engine_map, case.off_design
    if em is None or od is None:
        raise ValueError("loop dynamics need 'engine_map' and 'off_design' sections")
    lo, hi = em.load_range
    loads = np.linspace(lo, hi, s.n_loads)
    grid = OperatingProfile(bins=[ProfileBin(load=float(x), hours=1.0) for x in loads])
    ev = ProfileEvaluator(case, em, grid, od)
    design = design or ev.design()
    pts = ev.run(design).points
    a0 = design.lean_loading
    alphas = a0 + np.array(s.lean_offsets)
    cap = np.zeros((len(loads), len(alphas)))
    ar, tr = np.zeros_like(cap), np.zeros_like(cap)
    co2_in, nmea = np.zeros(len(loads)), np.zeros(len(loads))
    for i, (x, p) in enumerate(zip(loads, pts)):
        _, q = ev.quenched_gas(float(x))
        gas = _scale_gas(q.gas_out, min(q.gas_out.n, design.gas_design))
        for j, a in enumerate(alphas):
            c, res = ev.solve_column(replace(ev.rate_spec(design, p.solvent_flow),
                                             lean_loading=float(a)), gas)
            cap[i, j] = c
            ar[i, j] = res.detail["alpha_rich"]
            tr[i, j] = res.detail["T_liquid_out"]
            co2_in[i] = res.detail["co2_in_mass"]
            nmea[i] = res.detail["n_mea"] / p.solvent_flow
    k = float(np.median(nmea))
    aRs = np.linspace(ar.min() - 0.01, ar.max() + 0.03, 9)
    Trs = np.linspace(tr.min() - 2.0, tr.max() + 2.0, 3)
    q0, sl = np.zeros((len(aRs), len(Trs))), np.zeros((len(aRs), len(Trs)))
    for i, aR in enumerate(aRs):
        a1 = min(a0 + 0.06, aR - 0.02)
        for m, T in enumerate(Trs):
            d0 = loop.solve_loop(case.stripper, solvent_mass_flow=1.0, n_mea=k,
                                 rich_loading=float(aR), T_rich=float(T),
                                 lean_loading=a0).reboiler_duty
            d1 = loop.solve_loop(case.stripper, solvent_mass_flow=1.0, n_mea=k,
                                 rich_loading=float(aR), T_rich=float(T),
                                 lean_loading=float(a1)).reboiler_duty
            q0[i, m], sl[i, m] = d0, (d1 - d0) / (a1 - a0)
    mk = lambda Z: RegularGridInterpolator((aRs, Trs), Z, bounds_error=False, fill_value=None)
    return ColumnTable(
        loads=loads, alphas=alphas, capture=cap, alpha_rich=ar, T_rich=tr,
        solvent=np.array([p.solvent_flow for p in pts]), co2_in=co2_in,
        co2_engine=np.array([p.co2_engine for p in pts]),
        co2_captured_qs=np.array([p.co2_captured for p in pts]),
        reboiler_qs=np.array([p.reboiler_duty for p in pts]),
        electrical_qs=np.array([p.electrical_duty for p in pts]),
        alpha_lean=a0, n_mea_per_kg=k, q0=mk(q0), slope=mk(sl), design=design)


@dataclass
class DynamicResult:
    t: np.ndarray
    series: dict
    totals: dict
    spec: LoopDynamicsSpec
    warnings: list[str] = field(default_factory=list)


def simulate(case, t, load, *, spec: LoopDynamicsSpec | None = None,
             table: ColumnTable | None = None) -> DynamicResult:
    """Integrate E140-E146 along a load record (t in s, load as a fraction)."""
    s = spec or LoopDynamicsSpec()
    tb = table or build_table(case, s)
    t = np.asarray(t, float)
    load = np.asarray(load, float)
    tt = np.arange(t[0], t[-1] + 1e-9, s.dt)
    ld = np.interp(tt, t, load)
    lo, hi = tb.loads[0], tb.loads[-1]
    Ld = tb.design.solvent_design
    M = Ld * s.tau_inventory
    M_R, M_L = s.rich_fraction * M, (1.0 - s.rich_fraction) * M
    cp = case.absorber.cp_solvent
    T_reb = case.stripper.T_reboiler
    Q_design = tb.q_ss(tb.design.design_load)
    Q_max = s.heat_capacity_factor * Q_design
    a0, k = tb.alpha_lean, tb.n_mea_per_kg
    MW = 0.04401

    on0 = ld[0] >= s.load_off
    x0 = min(max(ld[0], lo), hi)
    aL = a0
    aR = tb.column(x0, a0)[1]
    Qav = tb.q_ss(x0) if on0 else 0.0
    warm_need = 0.0                     # J still to supply before capture
    t_off = 0.0
    keys = ("load", "running", "capture_dyn", "capture_qs", "co2_engine",
            "co2_captured", "co2_captured_qs", "alpha_lean", "alpha_rich",
            "Q_available", "Q_ss", "warming")
    out = {k_: [] for k_ in keys}
    E = dict(heat=0.0, warmup=0.0, standby=0.0, lost_warmup=0.0, starts=0,
             absorbed=0.0, desorbed=0.0)
    inv0 = k * (M_R * aR + M_L * aL)
    was_on = on0
    for ti, x in zip(tt, ld):
        on = x >= s.load_off
        if on and not was_on:                              # restart
            E["starts"] += 1
            if not s.keep_hot:
                dT = (T_reb - s.T_ambient) * (1.0 - math.exp(-t_off / s.tau_cool))
                warm_need = s.hot_fraction * M * cp * dT   # E145
                E["warmup"] += warm_need
            t_off = 0.0
        if not on:
            t_off += s.dt
            q_sb = s.standby_fraction * Q_design if s.keep_hot else 0.0
            E["standby"] += q_sb * s.dt                     # E146
            for k_, v in zip(keys, (x, 0, 0.0, 0.0, 0.0, 0.0, 0.0, aL, aR, q_sb, 0.0, 0)):
                out[k_].append(v)
            Qav = 0.0
            was_on = on
            continue
        xc = min(max(x, lo), hi)
        L = tb.per_load(tb.solvent, xc)
        co2_eng = tb.per_load(tb.co2_engine, xc)
        warming = warm_need > 0.0
        if warming:                                         # E145: heat goes to the inventory
            q = min(Q_max * s.dt, warm_need)
            warm_need -= q
            E["heat"] += q
            E["lost_warmup"] += co2_eng * s.dt
            Qav = tb.q_ss(xc) if warm_need <= 0.0 else 0.0
            vals = (x, 1, 0.0, tb.per_load(tb.co2_captured_qs, xc) / co2_eng,
                    co2_eng, 0.0, tb.per_load(tb.co2_captured_qs, xc), aL, aR,
                    q / s.dt, tb.q_ss(xc), 1)
            for k_, v in zip(keys, vals):
                out[k_].append(v)
            was_on = on
            continue
        ct, ar_col, Tr = tb.column(xc, aL)                  # E144
        m_cap = ct * tb.per_load(tb.co2_in, xc)
        Qss = tb.q_ss(xc)
        # E142: equilibrium-limited stripper on the rich inventory
        q_need = tb.q_req(L, aR, Tr, a0)
        if Qav >= q_need:
            a_out = a0
        else:
            slope = tb.slope([[aR, Tr]])[0]
            a_out = a0 + (Qav / L - tb.q0([[aR, Tr]])[0]) / slope
            a_out = float(min(max(a_out, a0), aR - 1e-3))
        E["heat"] += Qav * s.dt
        E["absorbed"] += m_cap * s.dt
        E["desorbed"] += L * k * (aR - a_out) * MW * s.dt
        vals = (x, 1, m_cap / co2_eng, tb.per_load(tb.co2_captured_qs, xc) / co2_eng,
                co2_eng, m_cap, tb.per_load(tb.co2_captured_qs, xc), aL, aR, Qav, Qss, 0)
        for k_, v in zip(keys, vals):
            out[k_].append(v)
        # exact updates over the step, inputs held (E140, E141, E143)
        aR = ar_col + (aR - ar_col) * math.exp(-L * s.dt / M_R)
        aL = a_out + (aL - a_out) * math.exp(-L * s.dt / M_L)
        Qav = Qss + (Qav - Qss) * math.exp(-s.dt / s.tau_heat) if s.tau_heat > 0 else Qss
        was_on = on
    ser = {k_: np.array(v) for k_, v in out.items()}
    inv1 = k * (M_R * aR + M_L * aL)
    cap_t = ser["co2_captured"].sum() * s.dt / 1e3
    qs_t = ser["co2_captured_qs"].sum() * s.dt / 1e3
    tot = dict(
        hours=(tt[-1] - tt[0]) / 3600.0,
        co2_engine_t=ser["co2_engine"].sum() * s.dt / 1e3,
        co2_captured_t=cap_t, co2_captured_qs_t=qs_t,
        error_qs_vs_dynamic=(qs_t - cap_t) / cap_t if cap_t else float("nan"),
        peak_capture_difference=float(np.max(np.abs(ser["capture_qs"] - ser["capture_dyn"]))),
        heat_GJ=E["heat"] / 1e9, warmup_GJ=E["warmup"] / 1e9,
        standby_GJ=E["standby"] / 1e9, starts=E["starts"],
        co2_lost_warmup_t=E["lost_warmup"] / 1e3,
        inventory_change_t=(inv1 - inv0) * MW / 1e3,
        absorbed_t=E["absorbed"] / 1e3, desorbed_t=E["desorbed"] / 1e3)
    warns = ["loop dynamics E140-E146: inventory, heat lag and cool-down are "
             "PLACEHOLDER inputs; not validated against a transient (V9)"]
    if np.any((ld >= s.load_off) & ((ld < lo) | (ld > hi))):
        warns.append("loads outside the engine map were clipped to its range")
    return DynamicResult(t=tt, series=ser, totals=tot, spec=s, warnings=warns)


def report(res: DynamicResult, title: str = "") -> str:
    t = res.totals
    L = ["=" * 78, f"OCCS loop dynamics (E140-E146)  --  {title}", "=" * 78, "",
         f"  duration                     {t['hours']:9.2f} h",
         f"  CO2 from the engine          {t['co2_engine_t']:9.3f} t",
         f"  CO2 captured, dynamic        {t['co2_captured_t']:9.3f} t",
         f"  CO2 captured, quasi-steady   {t['co2_captured_qs_t']:9.3f} t   "
         f"(QS - dynamic: {100 * t['error_qs_vs_dynamic']:+.2f} %)",
         f"  peak capture difference      {100 * t['peak_capture_difference']:9.2f} points",
         f"  reboiler heat                {t['heat_GJ']:9.3f} GJ",
         f"  plant starts                 {t['starts']:9d}",
         f"  warm-up heat                 {t['warmup_GJ']:9.3f} GJ",
         f"  CO2 not captured in warm-up  {t['co2_lost_warmup_t']:9.3f} t",
         f"  standby heat (keep_hot)      {t['standby_GJ']:9.3f} GJ"]
    L += ["", "Warnings", "--------"] + [f"  ! {w}" for w in res.warnings]
    return "\n".join(L) + "\n"
