"""Command-line entry point:  occs run cases/reference_ship.json"""

from __future__ import annotations

import argparse
import sys

from .case import Case
from .chain import run
from .reporting import compare, report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="occs",
        description="Simulation of on-board carbon capture and storage",
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_run = sub.add_parser("run", help="run a case file")
    p_run.add_argument("case", help="path to a JSON case file")
    p_run.add_argument(
        "--only", choices=["absorber", "membrane", "cascade"],
        help="run just one technology",
    )

    p_prof = sub.add_parser(
        "profile",
        help="design at one engine load and evaluate over the operating "
             "profile (release 0.5, E110-E112)",
    )
    p_prof.add_argument("case", help="path to a JSON case file with "
                        "engine_map, operating_profile and off_design")
    p_prof.add_argument(
        "--sweep", nargs="+", type=float, metavar="LOAD",
        help="design loads to compare (fractions of MCR), e.g. 0.5 0.75 0.9",
    )

    # --- release 0.6 commands ---------------------------------------------
    p_map = sub.add_parser("map", help="export a load map for Simulink "
                           "(.mat or .csv), E115")
    p_map.add_argument("case")
    p_map.add_argument("out", help="output file, .mat or .csv")
    p_map.add_argument("--technology", default="mea",
                       choices=["mea", "cascade", "membrane"])
    p_map.add_argument("--loads", nargs="+", type=float, metavar="LOAD")

    p_ser = sub.add_parser("series", help="quasi-steady run of a recorded "
                           "time series (CSV), E113-E114")
    p_ser.add_argument("case")
    p_ser.add_argument("csv")
    p_ser.add_argument("--window", type=float, default=600.0,
                       help="averaging window, s (default 600)")
    p_ser.add_argument("--tau", type=float, default=None,
                       help="heat-supply lag on the reboiler duty, s (E114); for capture transients use 'occs dynamic'")
    p_ser.add_argument("--out", help="write the window series to this CSV")

    p_dyn = sub.add_parser("dynamic", help="loop dynamics along a load record "
                           "(CSV with time_s and load), E140-E146 [0.7]")
    p_dyn.add_argument("case")
    p_dyn.add_argument("csv")
    p_dyn.add_argument("--dt", type=float, default=20.0, help="step, s")
    p_dyn.add_argument("--tau-inventory", type=float, default=3000.0,
                       help="solvent residence time at design flow, s (PLACEHOLDER)")
    p_dyn.add_argument("--tau-heat", type=float, default=300.0,
                       help="heat-supply lag, s (PLACEHOLDER)")
    p_dyn.add_argument("--keep-hot", action="store_true",
                       help="hold the plant hot through engine stops (E146)")
    p_dyn.add_argument("--out", help="write the time series to this CSV")

    p_pfd = sub.add_parser("pfd", help="draw draft PFDs (SVG) from a run")
    p_pfd.add_argument("case")
    p_pfd.add_argument("out_dir")

    p_eco = sub.add_parser("econ", help="techno-economic screening, E120-E125")
    p_eco.add_argument("case")
    p_eco.add_argument("--sensitivity", action="store_true")

    p_lca = sub.add_parser("lca", help="screening LCA, E130-E133")
    p_lca.add_argument("case")

    p_dia = sub.add_parser("diagnose", help="screening vs rate-based K_G a "
                           "(E116) and Henry's-law check (E102)")
    p_dia.add_argument("case")

    p_lay = sub.add_parser("layout", help="equipment list, volume, mass, plan "
                           "area and height of the MEA plant, E150-E155 [0.8]")
    p_lay.add_argument("case")
    p_lay.add_argument("--design-load", type=float, default=None,
                       help="override off_design.design_load")
    p_lay.add_argument("--profile", action="store_true",
                       help="run the profile first and size the CO2 tank on "
                            "its mean capture rate (slower)")
    p_lay.add_argument("--storage", choices=["refrigerated", "pressurised",
                                             "compressed_gas"],
                       help="override storage.mode")

    args = ap.parse_args(argv)
    if args.cmd == "layout":
        return _layout(args)
    if args.cmd == "profile":
        return _profile(args)
    if args.cmd in ("map", "series", "pfd", "econ", "lca", "diagnose", "dynamic"):
        return _v06(args)
    if args.cmd != "run":                      # pragma: no cover
        ap.error("unknown command")

    case = Case.from_json(args.case)
    if args.only:
        # drop the other technologies BEFORE running rather than after
        from dataclasses import replace

        keep = {"absorber": "absorber", "membrane": "membrane",
                "cascade": "cascade"}[args.only]
        case = replace(
            case,
            absorber=case.absorber if keep == "absorber" else None,
            membrane=case.membrane if keep == "membrane" else None,
            cascade=case.cascade if keep == "cascade" else None,
        )
        if getattr(case, keep) is None:
            print(f"case defines no {args.only}", file=sys.stderr)
            return 2
    results = run(case)

    vle_model = case.absorber.vle_model if case.absorber else None
    dropped = {"absorber": ("absorber", "stripper"), "membrane": ("membrane.",),
               "cascade": ("membrane_cascade",)}
    defaults = case.defaults_used
    if args.only:
        drop = [pre for k, v in dropped.items() if k != args.only for pre in v]
        if args.only == "absorber":
            drop = [d for d in drop if not d.startswith("stripper")]
        defaults = [d for d in defaults
                    if not any(d.startswith(pre) for pre in drop)]
    for r in results.values():
        print(report(r, case.name, defaults, vle_model))
    if len(results) > 1:
        print("Comparison on the ship's terms")
        print("=" * 72)
        print(compare(results))
    if case.source:
        print(f"case source: {case.source}")
    return 0


def _layout(args) -> int:
    from dataclasses import replace

    from . import layout, profile as pf

    case = Case.from_json(args.case)
    if case.engine_map is None or case.off_design is None:
        print("a layout needs 'engine_map', 'operating_profile' and "
              "'off_design'", file=sys.stderr)
        return 2
    if args.design_load is not None:
        case = replace(case, off_design=replace(case.off_design,
                                                design_load=args.design_load))
    if args.storage:
        case = replace(case, storage=replace(case.storage, mode=args.storage))
    res = None
    if args.profile:
        res = pf.evaluate(case, case.engine_map, case.profile, case.off_design)
    lay = layout.evaluate(case, profile_result=res)
    print(layout.report(lay, case.name))
    if case.vessel is not None and case.vessel.location:
        print(f"  location: {case.vessel.location}")
    return 0


def _profile(args) -> int:
    from . import profile as pf

    case = Case.from_json(args.case)
    if case.engine_map is None or case.profile is None or case.off_design is None:
        print("a profile run needs 'engine_map', 'operating_profile' and "
              "'off_design' sections", file=sys.stderr)
        return 2
    if args.sweep:
        results = pf.sweep_design_load(case, case.engine_map, case.profile,
                                       case.off_design, args.sweep)
        for r in results:
            print(pf.report_profile(r, case.name))
        print(pf.report_sweep(results))
    else:
        r = pf.evaluate(case, case.engine_map, case.profile, case.off_design)
        print(pf.report_profile(r, case.name))
    if case.defaults_used:
        print("Defaults used (inputs the case did not give)")
        for d in case.defaults_used:
            print(f"  - {d}")
    if case.source:
        print(f"\ncase source: {case.source}")
    return 0


def _v06(args) -> int:
    case = Case.from_json(args.case)
    if args.cmd == "map":
        from .export import mea_map, membrane_map, write_map

        m = (mea_map(case, args.loads) if args.technology == "mea"
             else membrane_map(case, args.technology, args.loads))
        print(f"wrote {write_map(m, args.out)}  ({len(m['load'])} loads, "
              f"{m['meta']['technology']})")
        return 0
    if args.cmd == "series":
        from .timeseries import evaluate_series, read_csv, report_series

        res = evaluate_series(case, read_csv(args.csv), window=args.window,
                              tau=args.tau)
        print(report_series(res, case.name))
        if args.out:
            res.to_csv(args.out)
            print(f"wrote {args.out}")
        return 0
    if args.cmd == "dynamic":
        import csv as _csv

        from . import dynamics as D
        from .timeseries import read_csv

        rows = read_csv(args.csv)
        t = [r["time_s"] if "time_s" in r else 3600.0 * r["time_h"] for r in rows]
        if "load" in rows[0]:
            ld = [r["load"] / 100.0 if r["load"] > 1.5 else r["load"] for r in rows]
        elif "shaft_power_kW" in rows[0]:
            ld = [1e3 * r["shaft_power_kW"] / case.engine_map.mcr for r in rows]
        else:
            raise SystemExit("occs dynamic needs a 'load' or 'shaft_power_kW' column")
        spec = D.LoopDynamicsSpec(dt=args.dt, tau_inventory=args.tau_inventory,
                                  tau_heat=args.tau_heat, keep_hot=args.keep_hot)
        res = D.simulate(case, t, ld, spec=spec)
        print(D.report(res, case.name))
        if args.out:
            keys = list(res.series)
            with open(args.out, "w", newline="", encoding="utf-8") as fh:
                w = _csv.writer(fh)
                w.writerow(["t_s"] + keys)
                for i, ti in enumerate(res.t):
                    w.writerow([f"{ti:.0f}"] + [f"{float(res.series[k][i]):.6g}" for k in keys])
            print(f"wrote {args.out}")
        return 0
    if args.cmd == "pfd":
        from .pfd import write_pfds

        for p in write_pfds(case, args.out_dir):
            print(f"wrote {p}")
        return 0
    if args.cmd == "econ":
        from .economics import EconomicsSpec, evaluate_chain, report, sensitivity

        spec = case.economics or EconomicsSpec()
        for key, r in run(case).items():
            print(report(evaluate_chain(r, spec)))
            if args.sensitivity:
                print("  sensitivity of the cost per t avoided (E125), USD/t:")
                for k, lo, base, hi in sensitivity(r, spec):
                    print(f"    {k:20s} {lo:9,.0f} {base:9,.0f} {hi:9,.0f}")
                print()
        return 0
    if args.cmd == "lca":
        from .lca import LCASpec, evaluate_chain, report

        spec = case.lca or LCASpec()
        for key, r in run(case).items():
            print(report(evaluate_chain(r, case, spec)))
        return 0
    if args.cmd == "diagnose":
        from .diagnostics import compare_screening_rate, henry_check

        results = run(case)
        if "absorber" in results:
            q = results["absorber"].quench.gas_out
            y = {k: v for k, v in q.y.items() if k != "H2O"}
            print(henry_check(y, T=q.T, P=q.P).summary())
            print()
        if case.engine_map is not None and case.off_design is not None:
            print(compare_screening_rate(case).summary())
        return 0
    return 2                                  # pragma: no cover


if __name__ == "__main__":       # pragma: no cover
    raise SystemExit(main())
