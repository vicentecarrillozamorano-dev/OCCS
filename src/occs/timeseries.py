"""Quasi-steady evaluation of a recorded time series. [0.6]

A vessel's data logger gives engine load, exhaust flow, temperature and
composition against time. This module runs the fixed design column (E110)
through that record as a SEQUENCE OF STEADY STATES (E111 at every window) and,
optionally, passes the plant outputs through a first-order lag that stands in
for the solvent inventory.

What this is not: a dynamic model. The column itself answers in minutes, but
the sumps, tanks and loop hold ~50 min of solvent (theory.md 7.2), and those
states are not modelled here. The lag of E114 is a DISPLAY filter on the
outputs with a user-supplied time constant; it does not feed back into the
column. Start-up, shutdown and manoeuvring remain outside the validity of the
package.

References
----------
E113 Windowing: rows are grouped into windows of length dt_w (default 600 s);
     within a window the exhaust is averaged on MOLAR FLOWS per species (so the
     mixture stays exact), temperature is flow-weighted and the load is
     time-averaged. Each window is one steady state of E111, weighted by its
     duration in the E112 totals.
E114 Heat-supply lag (display only; [0.7] applied to the reboiler heat, not
     to the capture -- see evaluate_series):
         y_f,k = y_f,k-1 + (1 - exp(-dt_k / tau)) (y_k - y_f,k-1)
     the exact discretisation of tau dy_f/dt = y - y_f for an input held
     constant over each window. tau is an input with no validated default.

CSV format
----------
One header row. ``time_s`` or ``time_h`` is required. Then EITHER

* ``load`` -- fraction of MCR (0-1) or per cent (values > 1.5 are read as
  per cent); the exhaust comes from the case's engine map; OR
* a measured exhaust: ``exhaust_mass_flow_kg_h``, ``T_exhaust_C`` and mole
  fractions ``y_CO2``, ``y_H2O``, ``y_O2``, ``y_N2`` (optionally ``y_SO2``),
  as fractions or per cent (a row summing to ~100 is read as per cent).
  ``load`` or ``shaft_power_kW`` may be given alongside for reporting.
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field
from pathlib import Path

from .constants import MW
from .fuel import measured_operating_point
from .streams import GasStream

SPECIES_COLS = {"y_CO2": "CO2", "y_H2O": "H2O", "y_O2": "O2", "y_N2": "N2",
                "y_SO2": "SO2"}


@dataclass
class Window:
    t_start: float        # s
    duration: float       # s
    load: float | None
    exhaust: GasStream | None
    shaft_power: float | None


@dataclass
class SeriesResult:
    windows: list[Window]
    profile: object                    # profile.ProfileResult
    t: list[float]                     # window mid-times, s
    series: dict[str, list[float]]
    tau: float | None
    warnings: list[str] = field(default_factory=list)

    def to_csv(self, path: str | Path) -> None:
        keys = list(self.series)
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["t_s"] + keys)
            for i, t in enumerate(self.t):
                w.writerow([f"{t:.1f}"] + [f"{self.series[k][i]:.6g}" for k in keys])


def read_csv(path: str | Path) -> list[dict[str, float]]:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        raise ValueError(f"{path}: no data rows")
    out = []
    for i, r in enumerate(rows):
        try:
            out.append({k.strip(): float(v) for k, v in r.items()
                        if k and v not in (None, "")})
        except ValueError as exc:
            raise ValueError(f"{path}, data row {i + 1}: {exc}") from exc
    return out


def _time(r: dict) -> float:
    if "time_s" in r:
        return r["time_s"]
    if "time_h" in r:
        return 3600.0 * r["time_h"]
    raise ValueError("the time series needs a 'time_s' or 'time_h' column")


def _row_exhaust(r: dict, P: float) -> GasStream:
    y = {sp: r[c] for c, sp in SPECIES_COLS.items() if c in r and r[c] > 0.0}
    tot = sum(y.values())
    if 90.0 <= tot <= 110.0:
        y = {k: v / 100.0 for k, v in y.items()}
        tot /= 100.0
    if not 0.98 <= tot <= 1.02:
        raise ValueError(f"exhaust composition sums to {tot:.4f}, not 1")
    y = {k: v / tot for k, v in y.items()}
    m_mix = sum(v * MW[k] for k, v in y.items())
    return GasStream(n=r["exhaust_mass_flow_kg_h"] / 3600.0 / m_mix, y=y,
                     T=r["T_exhaust_C"] + 273.15, P=P)


def windows_from_rows(rows: list[dict], window: float = 600.0,
                      P_exhaust: float = 101325.0) -> list[Window]:
    """Group rows into windows and average them. E113."""
    rows = sorted(rows, key=_time)
    ts = [_time(r) for r in rows]
    if len(rows) > 1:
        dts = [b - a for a, b in zip(ts, ts[1:])]
        dts.append(dts[-1])
    else:
        dts = [window]
    measured = "exhaust_mass_flow_kg_h" in rows[0]
    if not measured and "load" not in rows[0]:
        raise ValueError("the time series needs a 'load' column or a measured "
                         "exhaust (exhaust_mass_flow_kg_h, T_exhaust_C, y_*)")

    groups: dict[int, list[tuple[dict, float, float]]] = {}
    t0 = ts[0]
    for r, t, dt in zip(rows, ts, dts):
        groups.setdefault(int((t - t0) // window), []).append((r, t, dt))

    out = []
    for k in sorted(groups):
        g = groups[k]
        dur = sum(dt for _, _, dt in g)
        if dur <= 0:
            continue
        load = None
        loads = [(r.get("load"), dt) for r, _, dt in g if "load" in r]
        if loads:
            vals = [(v / 100.0 if v > 1.5 else v, dt) for v, dt in loads]
            load = sum(v * dt for v, dt in vals) / sum(dt for _, dt in vals)
        shaft = None
        if "shaft_power_kW" in g[0][0]:
            shaft = 1e3 * sum(r["shaft_power_kW"] * dt for r, _, dt in g) / dur
        ex = None
        if measured:
            streams = [(_row_exhaust(r, P_exhaust), dt) for r, _, dt in g]
            species = sorted({s for st, _ in streams for s in st.y})
            flows = {s: sum(st.n * st.y.get(s, 0.0) * dt for st, dt in streams)
                     / dur for s in species}
            n = sum(flows.values())
            T = sum(st.n * st.T * dt for st, dt in streams) / sum(
                st.n * dt for st, dt in streams)
            ex = GasStream(n=n, y={s: v / n for s, v in flows.items()},
                           T=T, P=P_exhaust)
        out.append(Window(t_start=g[0][1], duration=dur, load=load,
                          exhaust=ex, shaft_power=shaft))
    return out


def lag(values: list[float], dts: list[float], tau: float) -> list[float]:
    """First-order lag, exact for piecewise-constant input. E114."""
    if not values:
        return []
    out = [values[0]]
    for v, dt in zip(values[1:], dts[1:]):
        a = 1.0 - math.exp(-dt / tau)
        out.append(out[-1] + a * (v - out[-1]))
    return out


def evaluate_series(case, rows: list[dict], *, window: float = 600.0,
                    tau: float | None = None, design=None,
                    lag_capture: bool = False) -> SeriesResult:
    """Run the fixed design column through a recorded series. E113-E114."""
    from .profile import ProfileBin, ProfileEvaluator, OperatingProfile

    if case.engine_map is None or case.off_design is None:
        raise ValueError("a time-series evaluation needs 'engine_map' and "
                         "'off_design' sections (the design column is sized "
                         "at the off-design design load)")
    em = case.engine_map
    wins = windows_from_rows(rows, window, em.P_exhaust)
    dummy = case.profile or OperatingProfile(
        bins=[ProfileBin(load=case.off_design.design_load, hours=1.0)])
    ev = ProfileEvaluator(case, em, dummy, case.off_design)
    design = design or ev.design()

    warnings: list[str] = []
    pts = []
    for w in wins:
        b = ProfileBin(load=w.load if w.load is not None else float("nan"),
                       hours=w.duration / 3600.0)
        if w.exhaust is not None:
            shaft = (w.shaft_power if w.shaft_power is not None
                     else (w.load * em.mcr if w.load is not None else 0.0))
            op = measured_operating_point(em.fuel, shaft, w.exhaust,
                                          ambient=em.ambient)
        else:
            lo, hi = em.load_range
            ld = min(max(w.load, lo), hi)
            if abs(ld - w.load) > 1e-9:
                warnings.append(
                    f"t = {w.t_start:.0f} s: load {w.load:.3f} outside the "
                    f"engine map, clipped to {ld:.3f}")
                b = ProfileBin(load=ld, hours=b.hours)
            op = em.operating_point(ld)
        pts.append((b, op))
    res = ev.run_operating_points(design, pts)

    t_mid = [w.t_start + 0.5 * w.duration for w in wins]
    dts = [w.duration for w in wins]
    series = {
        "load": [p.load for p in res.points],
        "capture_of_engine": [p.capture_of_engine for p in res.points],
        "net_reduction": [p.net_reduction for p in res.points],
        "solvent_t_h": [3.6 * p.solvent_flow for p in res.points],
        "electrical_kW": [p.electrical_duty / 1e3 for p in res.points],
        "reboiler_kW": [p.reboiler_duty / 1e3 for p in res.points],
        "co2_captured_kg_h": [3600.0 * p.co2_captured for p in res.points],
    }
    if tau:
        # [0.7] E114 is applied to the HEAT only. The column answers the gas
        # within minutes; what the inventory delays is the lean loading, and
        # an equilibrium-limited stripper damps that. Lagging the captured CO2
        # was measured against the reduced loop model (prototypes/
        # loop_dynamics, now occs.dynamics) at 8-14 capture points of peak
        # error, worse than no lag at all (< 3 points). For load-following
        # transients of the capture itself use occs.dynamics.
        keys = ["reboiler_kW"] + (["co2_captured_kg_h"] if lag_capture else [])
        for k in keys:
            series[k + "_lagged"] = lag(series[k], dts, tau)
        warnings.append(
            f"reboiler heat lagged with a first-order filter, tau = {tau:.0f} s "
            f"(E114): a display of the heat-supply delay, not a dynamic model")
        if lag_capture:
            warnings.append(
                "lag_capture=True: the lagged CO2 capture is NOT a valid "
                "transient (8-14 points peak error against the loop model); "
                "use occs.dynamics (occs dynamic) for capture transients")
    return SeriesResult(windows=wins, profile=res, t=t_mid, series=series,
                        tau=tau, warnings=warnings + res.warnings)


def report_series(res: SeriesResult, title: str = "") -> str:
    t = res.profile.totals
    L = ["=" * 78, f"OCCS time-series evaluation (quasi-steady)  --  {title}",
         "=" * 78, "",
         f"  windows                   {len(res.windows):8d}",
         f"  duration                  {t['hours']:8.1f} h",
         f"  CO2 emitted, unabated     {t['co2_baseline_t']:8.2f} t",
         f"  CO2 captured              {t['co2_captured_t']:8.2f} t   "
         f"({100 * t['capture_profile']:.1f} %)",
         f"  CO2 parasitic             {t['co2_parasitic_t']:8.2f} t",
         f"  NET reduction             {100 * t['net_reduction_profile']:8.1f} %",
         f"  hours at min solvent / shut down / bypassing: "
         f"{t['hours_at_min_solvent']:.1f} / {t['hours_shutdown']:.1f} / "
         f"{t['hours_bypassing']:.1f}"]
    if res.warnings:
        L += ["", "Warnings", "--------"] + [f"  ! {w}" for w in res.warnings[:12]]
    return "\n".join(L) + "\n"
