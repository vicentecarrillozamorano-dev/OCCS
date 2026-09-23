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

    args = ap.parse_args(argv)
    if args.cmd == "profile":
        return _profile(args)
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


if __name__ == "__main__":       # pragma: no cover
    raise SystemExit(main())
