"""Compare the occs rate-based absorber against the IDAES rate-based oracle.

This is the external-validation harness of release 0.4. It runs the SAME
absorber duty through two independent codes -- occs and the IDAES
``MEAColumn`` -- and reports the four numbers an absorber is judged on:
capture fraction, rich loading, and the magnitude and axial position of the
temperature bulge.

The bulge position is included deliberately. Capture fraction alone is a weak
test, because two models can agree on it for opposite reasons; the bulge
position is set by where the heat release balances the liquid and gas heat
capacities, so it probes the energy balance and the mass transfer together.
It also caught a real bug: the oracle's axial coordinate runs from the vapour
inlet, and an early version of this script negated it, which mirrors the
bulge position (on the marine case, the oracle's 80 % would read as 20 %).
The convention is now asserted rather than assumed -- see
``_check_axial_convention``.

Usage
-----
    python validation/oracle_comparison.py            # marine case
    python validation/oracle_comparison.py --all      # + the IDAES test case

IDAES is an optional dependency. Without it this script exits with a clear
message and the committed results in ``validation/results/`` still stand as
the record of the last run.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent / "reference"))

from occs.capture.absorber_rate import (  # noqa: E402
    RateAbsorberSpec,
    RateBasedAbsorber,
)
from occs.packing.base import PackingGeometry  # noqa: E402
from occs.packing.lumped import LumpedPacking  # noqa: E402
from occs.packing.onda import OndaPacking  # noqa: E402
from occs.streams import GasStream  # noqa: E402

RESULTS = ROOT / "validation" / "results" / "oracle_comparison.json"


def _check_axial_convention(profile) -> str:
    """Return 'x_is_height' or 'x_is_depth', by inspecting the solved profile.

    In a counter-current absorber the liquid enters cold at the top and the
    vapour enters hot-ish at the bottom, and the liquid always leaves hotter
    than it entered. The end of the domain at which the liquid is coldest is
    therefore the liquid inlet, which is the TOP.
    """
    x0, t_liq_0, _ = profile[0]
    x1, t_liq_1, _ = profile[-1]
    del x0, x1
    return "x_is_height" if t_liq_0 > t_liq_1 else "x_is_depth"


def occs_run(case, packing, label: str) -> dict:
    """Run occs at the oracle's operating point."""
    from occs.constants import MW

    # the oracle states the liquid as mole fractions and a molar flow; occs
    # wants a mass flow and a lean loading, so convert rather than restate
    x_h2o = case.x_h2o
    m_liq = case.liquid_flow * (
        case.x_mea * MW["MEA"] + case.x_co2 * MW["CO2"] + x_h2o * MW["H2O"]
    )
    w_mea = case.liquid_flow * case.x_mea * MW["MEA"] / (
        case.liquid_flow * (case.x_mea * MW["MEA"] + x_h2o * MW["H2O"])
    )

    exhaust = GasStream(
        n=case.gas_flow,
        y={"CO2": case.y_co2, "H2O": case.y_h2o,
           "O2": case.y_o2, "N2": case.y_n2},
        T=case.gas_T,
        P=case.gas_P,
    )
    spec = RateAbsorberSpec(
        packed_height=case.length,
        diameter=case.diameter,
        n_cells=30,
        lean_loading=case.lean_loading,
        mea_mass_fraction=w_mea,
        solvent_mass_flow=m_liq,
        T_solvent_in=case.liquid_T,
        packing=packing,
    )
    res = RateBasedAbsorber(spec).solve(exhaust)
    d = res.detail
    captured = res.co2_captured / d["co2_in_mass"]
    return {
        "label": label,
        "capture_fraction": captured,
        "rich_loading": d["alpha_rich"],
        "lean_loading": d["alpha_lean"],
        "bulge_temperature": d["bulge_temperature"],
        "bulge_position_fraction": d["bulge_position_fraction"],
        "liquid_T_out": d["T_liquid_out"],
        "mea_mass_fraction": w_mea,
        "solvent_mass_flow": m_liq,
        "warnings": list(res.warnings),
    }


def compare(case, name: str) -> dict:
    import idaes_oracle

    oracle = idaes_oracle.run(case)
    convention = _check_axial_convention(oracle.profile)
    if convention != "x_is_height":
        raise AssertionError(
            "the oracle's axial coordinate is not height-from-bottom; the "
            "bulge position reported below would be mirrored"
        )

    runs = [
        occs_run(case, LumpedPacking(), "occs lumped"),
        occs_run(
            case,
            OndaPacking(PackingGeometry(
                name="generic random packing, 25 mm ceramic, 250 m2/m3",
                area_density=250.0, void_fraction=0.95,
                nominal_size=0.025, critical_surface_tension=0.061,
            )),
            "occs Onda 25 mm",
        ),
    ]
    return {
        "case": name,
        "case_spec": asdict(case),
        "axial_convention": convention,
        "oracle": {
            "label": "IDAES MEAColumn",
            "capture_fraction": oracle.capture_fraction,
            "rich_loading": oracle.rich_loading,
            "lean_loading": oracle.lean_loading,
            "bulge_temperature": oracle.bulge_temperature,
            "bulge_position_fraction": oracle.bulge_position_fraction,
            "liquid_T_out": oracle.liquid_T_out,
        },
        "occs": runs,
    }


def table(block: dict) -> str:
    rows = [block["oracle"]] + block["occs"]
    w = max(len(r["label"]) for r in rows) + 2
    out = [
        f"\n=== {block['case']} ===",
        f"{'model':<{w}}{'capture':>9}{'rich':>8}{'bulge C':>10}{'bulge %':>9}",
    ]
    for r in rows:
        out.append(
            f"{r['label']:<{w}}{r['capture_fraction']:>9.3f}"
            f"{r['rich_loading']:>8.3f}"
            f"{r['bulge_temperature'] - 273.15:>10.1f}"
            f"{100 * r['bulge_position_fraction']:>9.0f}"
        )
    ref = block["oracle"]
    out.append("")
    for r in block["occs"]:
        out.append(
            f"  {r['label']}: capture error "
            f"{100 * (r['capture_fraction'] - ref['capture_fraction']):+.1f} "
            f"points, rich loading error "
            f"{r['rich_loading'] - ref['rich_loading']:+.3f}, bulge "
            f"{r['bulge_temperature'] - ref['bulge_temperature']:+.1f} K at "
            f"{100 * (r['bulge_position_fraction'] - ref['bulge_position_fraction']):+.0f} points"
        )
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--all", action="store_true",
                    help="also run the 18 m coal case from the IDAES test suite")
    args = ap.parse_args()

    try:
        import idaes_oracle
    except ImportError as exc:  # noqa: BLE001
        print(f"IDAES not available ({exc}); nothing to compare against.\n"
              f"Install with: pip install idaes-pse && idaes get-extensions",
              file=sys.stderr)
        return 2

    cases = [(idaes_oracle.MARINE_CASE, "marine, 3.3 m x 8 m")]
    if args.all:
        cases.append((idaes_oracle.IDAES_REFERENCE_CASE,
                      "IDAES reference, 18 m x 21.6 m"))

    blocks = []
    for case, name in cases:
        block = compare(case, name)
        blocks.append(block)
        print(table(block))

    from occs.properties import mea_speciation

    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    RESULTS.write_text(
        json.dumps(
            {"vle": mea_speciation.model_info(), "comparisons": blocks},
            indent=1,
        ),
        encoding="utf-8",
    )
    print(f"\nwritten to {RESULTS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
