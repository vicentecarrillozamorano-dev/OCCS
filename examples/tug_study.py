"""Proxy-tug study for the THEMS case (occs 0.8, 7 Oct 2026).

Runs the two proxy-tug cases (excess air varying with load, as the public
engine data suggest, and constant, as J. Perez indicated on 7 Oct) over the
PLACEHOLDER harbour-tug profile, for design loads of 50 and 75 %, then lays
the plant out and compares the three storage modes for a daily offload.

    python examples/tug_study.py            # writes examples/results/tug_study.json

Every input that is not published engine data is a PLACEHOLDER; the numbers
show direction and size, not a design.
"""

from __future__ import annotations

import json
import sys
import time
from dataclasses import replace
from pathlib import Path

from occs import Case, layout, profile as pf, storage

ROOT = Path(__file__).resolve().parents[1]
CASES = {
    "lambda_variable": ROOT / "cases" / "tug_man_d2676_478kW.json",
    "lambda_constant": ROOT / "cases" / "tug_man_d2676_478kW_afr_const.json",
}
DESIGN_LOADS = (0.5, 0.75)


def run_case(path: Path) -> dict:
    case = Case.from_json(path)
    out = {"name": case.name, "designs": {}}
    for dl in DESIGN_LOADS:
        t0 = time.time()
        spec = replace(case.off_design, design_load=dl)
        res = pf.evaluate(case, case.engine_map, case.profile, spec)
        lay = layout.evaluate(replace(case, off_design=spec), design=res.design,
                              profile_result=res)
        t = res.totals
        pts = [{
            "load": p.load, "hours": p.hours, "mode": p.mode,
            "co2_vol_pct": None,
            "capture_of_engine": p.capture_of_engine,
            "net_reduction": p.net_reduction,
            "reboiler_kW": p.reboiler_duty / 1e3,
            "waste_heat_kW": p.thermal_from_waste_heat / 1e3,
            "electrical_kW": p.electrical_duty / 1e3,
            "bypass": p.bypass_fraction,
        } for p in res.points]
        for p, b in zip(pts, res.points):
            op = case.engine_map.operating_point(b.load)
            p["co2_vol_pct"] = 100 * op.exhaust.y["CO2"]
        out["designs"][f"{dl:.2f}"] = {
            "diameter_m": res.design.diameter,
            "packed_height_m": res.design.packed_height,
            "solvent_t_h": 3.6 * res.design.solvent_design,
            "capture_profile": t["capture_profile"],
            "net_reduction_profile": t["net_reduction_profile"],
            "co2_baseline_t": t["co2_baseline_t"],
            "co2_captured_t": t["co2_captured_t"],
            "hours_shutdown": t["hours_shutdown"],
            "hours_at_min_solvent": t["hours_at_min_solvent"],
            "waste_heat_share": (t["waste_heat_used_GJ"] / t["reboiler_heat_GJ"]
                                 if t["reboiler_heat_GJ"] else float("nan")),
            "points": pts,
            "layout": {
                "items": [{"name": i.name, "D": i.diameter, "H": i.height,
                           "plan": i.plan_area, "volume": i.volume,
                           "dry_t": i.dry_mass / 1e3, "oper_t": i.operating_mass / 1e3}
                          for i in lay.items],
                "plan_area_m2": lay.plan_area,
                "volume_m3": lay.volume,
                "envelope_height_m": lay.envelope_height,
                "dry_t": lay.dry_mass / 1e3,
                "operating_t": lay.operating_mass / 1e3,
            },
            "seconds": time.time() - t0,
        }
        print(f"{path.name} design {dl}: D {res.design.diameter:.2f} m, "
              f"Z {res.design.packed_height:.2f} m, net {100 * t['net_reduction_profile']:.1f} %, "
              f"vol {lay.volume:.1f} m3, oper {lay.operating_mass / 1e3:.1f} t "
              f"({time.time() - t0:.0f} s)", flush=True)
    return out


def storage_modes(path: Path, co2_rate: float) -> dict:
    """Daily offload, the three modes, at a mean capture rate in kg/s."""
    case = Case.from_json(path)
    st = case.storage
    out = {}
    for mode, extra in (("refrigerated", dict(storage_P=7e5)),
                        ("pressurised", {}),
                        ("compressed_gas", dict(storage_P=50e5))):
        spec = replace(st, mode=mode, **extra)
        r = storage.size_storage(spec, co2_rate)
        out[mode] = {
            "specific_kWh_t": r.specific_power / 3.6e3,
            "power_kW_at_mean_rate": r.liquefaction_power / 1e3,
            "P_bar": r.storage_P / 1e5,
            "co2_per_day_t": r.co2_per_voyage / 1e3,
            "tank_m3": r.tank_volume,
            "tank_steel_t": r.tank_mass_empty / 1e3,
            "stages": r.compressor_stages,
        }
    return out


def main(argv=None) -> int:
    results = {"cases": {k: run_case(p) for k, p in CASES.items()}}
    d = results["cases"]["lambda_variable"]["designs"]["0.75"]
    rate = d["co2_captured_t"] * 1e3 / (2600 * 3600.0)
    results["storage_modes"] = storage_modes(CASES["lambda_variable"], rate)
    out = ROOT / "examples" / "results" / "tug_study.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(results, indent=1))
    print(f"written {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
