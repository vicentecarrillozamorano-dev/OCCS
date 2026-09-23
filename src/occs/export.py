"""Load maps for the Simulink ship model (Lib_NHB_v1). [0.6]

The NHB library is an average-value DC-microgrid blockset with integral nodal
causality. The capture plant enters it as a load on the DC bus: a current sink
i = P_el / V_bus, which depends on a state (the node voltage) and therefore
creates no algebraic loop. This module produces the tables such a masked
subsystem reads with 1-D Lookup Table blocks.

References
----------
E115 Map: for engine loads l_1 .. l_n on a grid, the fixed design column of
     E110 is operated per E111 and the plant's electrical demand, reboiler and
     waste-heat duties and CO2 flows are tabulated against load. For the
     membrane routes there is no fixed geometry in 0.6: each load is sized on
     its own (the map is then an envelope, flagged in the file).
     Between grid points the block interpolates linearly, which is the same
     rule the engine map itself obeys; outside the grid it must clip.

File contents (``.mat`` or ``.csv``): ``load`` (fraction of MCR),
``P_shaft_W``, ``P_el_W``, ``Q_reb_W``, ``Q_wasteheat_W``, ``Q_boiler_W``,
``mdot_CO2_engine_kg_s``, ``mdot_CO2_captured_kg_s``,
``mdot_CO2_parasitic_kg_s``, ``capture``, ``net_reduction``,
``solvent_kg_s``, ``mode`` (0 normal, 1 minimum solvent, 2 shut down) and, in
the .mat, a ``meta`` struct with the design and provenance.
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np

MODES = {"normal": 0, "min_solvent": 1, "shutdown": 2}


def mea_map(case, loads=None, design=None) -> dict:
    """E115 for the MEA route over the fixed design column."""
    from .profile import OperatingProfile, ProfileBin, ProfileEvaluator

    em = case.engine_map
    if em is None or case.off_design is None:
        raise ValueError("a map needs 'engine_map' and 'off_design' sections")
    lo, hi = em.load_range
    loads = list(np.linspace(lo, hi, 16) if loads is None else loads)
    grid = OperatingProfile(bins=[ProfileBin(load=float(x), hours=1.0)
                                  for x in loads])
    ev = ProfileEvaluator(case, em, grid, case.off_design)
    design = design or ev.design()
    res = ev.run(design)
    P = res.points
    return {
        "load": np.array([p.load for p in P]),
        "P_shaft_W": np.array([p.shaft_power for p in P]),
        "P_el_W": np.array([p.electrical_duty for p in P]),
        "Q_reb_W": np.array([p.reboiler_duty for p in P]),
        "Q_wasteheat_W": np.array([p.thermal_from_waste_heat for p in P]),
        "Q_boiler_W": np.array([p.reboiler_duty - p.thermal_from_waste_heat
                                for p in P]),
        "mdot_CO2_engine_kg_s": np.array([p.co2_engine for p in P]),
        "mdot_CO2_captured_kg_s": np.array([p.co2_captured for p in P]),
        "mdot_CO2_parasitic_kg_s": np.array([p.co2_parasitic for p in P]),
        "capture": np.array([p.capture_of_engine for p in P]),
        "net_reduction": np.array([p.net_reduction for p in P]),
        "solvent_kg_s": np.array([p.solvent_flow for p in P]),
        "mode": np.array([MODES[p.mode] for p in P], dtype=float),
        "meta": {
            "technology": "MEA absorber, fixed design column (E110-E111)",
            "design_load": design.design_load,
            "diameter_m": design.diameter,
            "packed_height_m": design.packed_height,
            "solvent_design_kg_s": design.solvent_design,
            "case": case.name,
            "fixed_geometry": 1.0,
        },
    }


def membrane_map(case, technology: str = "cascade", loads=None) -> dict:
    """E115 for a membrane route; each load sized on its own (envelope)."""
    from dataclasses import replace

    from .capture.membrane_cascade import ScreeningMembraneCascade
    from .capture.membrane_ws import ScreeningMembrane
    from .chain import run_operating_point

    em = case.engine_map
    if em is None:
        raise ValueError("a map needs an 'engine_map' section")
    unit = (ScreeningMembraneCascade(case.cascade) if technology == "cascade"
            else ScreeningMembrane(case.membrane))
    lo, hi = em.load_range
    loads = list(np.linspace(lo, hi, 16) if loads is None else loads)
    rows = []
    c = replace(case, engine=None)
    for ld in loads:
        op = em.operating_point(float(ld))
        r = run_operating_point(c, unit, unit.kind, op)
        rows.append((ld, op, r))
    return {
        "load": np.array([x[0] for x in rows], dtype=float),
        "P_shaft_W": np.array([x[1].shaft_power for x in rows]),
        "P_el_W": np.array([x[2].energy.electrical_duty for x in rows]),
        "Q_reb_W": np.zeros(len(rows)),
        "Q_wasteheat_W": np.zeros(len(rows)),
        "Q_boiler_W": np.zeros(len(rows)),
        "mdot_CO2_engine_kg_s": np.array([x[1].co2_stoichiometric for x in rows]),
        "mdot_CO2_captured_kg_s": np.array([x[2].energy.co2_captured
                                            for x in rows]),
        "mdot_CO2_parasitic_kg_s": np.array([x[2].energy.co2_parasitic
                                             for x in rows]),
        "capture": np.array([x[2].energy.co2_captured / x[1].co2_stoichiometric
                             for x in rows]),
        "net_reduction": np.array([x[2].energy.net_reduction for x in rows]),
        "solvent_kg_s": np.zeros(len(rows)),
        "mode": np.zeros(len(rows)),
        "meta": {
            "technology": unit.kind + " -- each load sized on its own "
                          "(ENVELOPE, not a fixed plant)",
            "case": case.name,
            "fixed_geometry": 0.0,
        },
    }


def write_map(m: dict, path: str | Path) -> Path:
    """Write a map as .mat (MATLAB) or .csv, chosen by the suffix."""
    path = Path(path)
    if path.suffix.lower() == ".mat":
        from scipy.io import savemat

        savemat(path, m, do_compression=True)
    elif path.suffix.lower() == ".csv":
        keys = [k for k in m if k != "meta"]
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(keys)
            for i in range(len(m["load"])):
                w.writerow([f"{m[k][i]:.8g}" for k in keys])
    else:
        raise ValueError("map file must end in .mat or .csv")
    return path
