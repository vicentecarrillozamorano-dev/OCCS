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
                       help="loop-inventory lag for display, s (E114)")
    p_ser.add_argument("--out", help="write the window series to this CSV")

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

    args = ap.parse_args(argv)
    if args.cmd == "profile":
        return _profile(args)
    if args.cmd in ("map", "series", "pfd", "econ", "lca", "diagnose"):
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
