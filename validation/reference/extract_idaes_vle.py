"""Extract the CO2 solubility surface p*_CO2(alpha, T, w_MEA) from the IDAES
MEA property package, for use as a calibration target for the occs speciation
VLE.

WHY THIS EXISTS
---------------
Through release 0.3 the two calibrated ln-K offsets in the occs speciation
model were fitted to five anchor points that were order-of-magnitude
placeholders invented in release 0.1, and the data file said so. The
IDAES-oracle comparison in release 0.4 showed that this was the dominant
error in the whole simulator: the occs absorber pinches at about 66 % capture
where the IDAES rate-based column reaches 98 %, and scaling both film
coefficients by ten moved occs only to 71 %, so the gap is thermodynamic and
not transport.

WHAT THE TARGET IS, AND WHAT IT IS NOT
--------------------------------------
This is a MODEL-TO-MODEL calibration target, not experimental data. The
source is the liquid-phase property package shipped with IDAES-PSE
(``idaes.models_extra.column_models.properties.MEA_solvent``), whose
equilibrium constants come from Morgan et al. (2015) regressed against the
Hilliard (2008) data set, and whose column model has been validated against
the NCCC pilot plant. Its provenance is therefore good but it inherits the
uncertainty of that regression, which the IDAES authors report as being
largest at low loading.

Two independent checks were applied before adopting it (see
``validation/datasets.md``), the sharpest being the Ma'mun et al. (2005)
measurement of 30 wt% MEA at 120 degC, where a CO2 partial pressure of
100 kPa corresponds to a loading of 0.40. The surface extracted here gives
0.374 at that point (log-interpolated), about 7 % low in loading. (Release
0.4 stated 0.385 and "under 4 %"; the 0.5 review recomputed it from the
committed surface.)

HOW THE NUMBERS ARE OBTAINED
----------------------------
A single liquid state block is built with the apparent-species state
definition (H2O, MEA, CO2). For each (w_MEA, alpha, T) the apparent mole
fractions are fixed and the two inherent reactions -- carbamate formation and
bicarbonate formation -- are solved to equilibrium with IPOPT. The CO2
partial pressure follows from Henry's law in the Kpc form used by that
package,

    p*_CO2 = H_CO2(T, x) * c_CO2,true

with H from the N2O analogy of Jiru et al. (2012) and c_CO2,true the molar
concentration of *molecular* CO2 in the true-species set.

Copyright note: IDAES-PSE is BSD-3 licensed, Copyright (c) 2018-2026 by the
software owners (The Regents of the University of California through LBNL,
NTESS, CMU, WVU Research Corporation, et al.). Only its public API is used
here; no IDAES source is copied into occs.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# molar masses, kg/mol -- kept local so this script does not import occs
MW = {"H2O": 0.01801528, "MEA": 0.06108, "CO2": 0.04401}

DEFAULT_OUT = Path(__file__).resolve().parents[1] / "data" / "idaes_mea_vle.json"

MASS_FRACTIONS = (0.20, 0.30, 0.40)
TEMPERATURES_K = (313.15, 323.15, 333.15, 343.15, 353.15,
                  363.15, 373.15, 383.15, 393.15)
# 0.05 is dropped: the IDAES solve is numerically degenerate there (it returns
# p* values that are non-monotone in temperature and, at 40 wt% / 40 degC,
# 1.8e-15 Pa). 0.55 is dropped: it is past the carbamate stoichiometric limit
# where the fitted extended model is least reliable, and outside the occs
# validity range in any case.
LOADINGS = (0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50)


def apparent_mole_fractions(w_mea: float, alpha: float) -> dict:
    """Apparent mole fractions from mass fraction MEA on a CO2-free basis."""
    n_mea = w_mea / MW["MEA"]
    n_h2o = (1.0 - w_mea) / MW["H2O"]
    n_co2 = alpha * n_mea
    tot = n_mea + n_h2o + n_co2
    return {"H2O": n_h2o / tot, "MEA": n_mea / tot, "CO2": n_co2 / tot}


def extract(verbose: bool = True) -> list[dict]:
    from pyomo.environ import ConcreteModel, value
    from idaes.core import FlowsheetBlock
    from idaes.core.solvers import get_solver
    from idaes.models.properties.modular_properties.base.generic_property import (
        GenericParameterBlock,
    )
    from idaes.models_extra.column_models.properties.MEA_solvent import (
        configuration as liquid_config,
    )
    import idaes.logger as idaeslog

    m = ConcreteModel()
    m.fs = FlowsheetBlock(dynamic=False)
    m.fs.props = GenericParameterBlock(**liquid_config)
    # build_state_block returns an unconstructed component: it is Pyomo's
    # assignment onto the flowsheet that constructs it. Calling it without
    # binding the result raises "The component has not been constructed",
    # which is what the first attempt at this script did.
    m.fs.sb = m.fs.props.build_state_block(m.fs.time, defined_state=True)
    sb = m.fs.sb[0]

    sb.flow_mol.fix(1.0)
    sb.pressure.fix(101325.0)
    sb.temperature.fix(313.15)
    for comp, x in apparent_mole_fractions(0.30, 0.25).items():
        sb.mole_frac_comp[comp].fix(x)

    # touch the build-on-demand properties so their constraints are created
    # before the block is initialised
    sb.henry
    sb.conc_mol_phase_comp_true
    sb.mole_frac_phase_comp_true

    solver = get_solver("ipopt")
    m.fs.sb.initialize(outlvl=idaeslog.ERROR)

    rows: list[dict] = []
    for w_mea in MASS_FRACTIONS:
        for T in TEMPERATURES_K:
            sb.temperature.fix(T)
            for alpha in LOADINGS:
                for comp, x in apparent_mole_fractions(w_mea, alpha).items():
                    sb.mole_frac_comp[comp].fix(x)
                try:
                    res = solver.solve(sb, tee=False)
                except Exception as exc:  # noqa: BLE001
                    print(f"  solve raised at w={w_mea} T={T} a={alpha}: {exc}",
                          file=sys.stderr)
                    continue
                if str(res.solver.termination_condition) != "optimal":
                    print(f"  not optimal at w={w_mea} T={T} a={alpha}",
                          file=sys.stderr)
                    continue
                henry = value(sb.henry["Liq", "CO2"])                    # Pa m3/mol
                c_co2 = value(sb.conc_mol_phase_comp_true["Liq", "CO2"])  # mol/m3
                rows.append({
                    "w_mea": w_mea,
                    "T_K": T,
                    "loading": alpha,
                    "p_co2_Pa": henry * c_co2,
                    "henry_Pa_m3_per_mol": henry,
                    "c_co2_true_mol_per_m3": c_co2,
                    "x_carbamate_true": value(
                        sb.mole_frac_phase_comp_true["Liq", "MEACOO_-"]),
                    "x_hco3_true": value(
                        sb.mole_frac_phase_comp_true["Liq", "HCO3_-"]),
                    "x_mea_free_true": value(
                        sb.mole_frac_phase_comp_true["Liq", "MEA"]),
                })
                if verbose:
                    print(f"w={w_mea:.2f} T={T - 273.15:6.1f}C a={alpha:4.2f}"
                          f"  p*={rows[-1]['p_co2_Pa']:12.4f} Pa")
    return rows


def sanity_check(rows: list[dict]) -> list[str]:
    """Cheap monotonicity checks; a failure means the extraction is suspect."""
    problems = []
    for w in MASS_FRACTIONS:
        for T in TEMPERATURES_K:
            s = sorted((r for r in rows if r["w_mea"] == w and r["T_K"] == T),
                       key=lambda r: r["loading"])
            for a, b in zip(s, s[1:]):
                if b["p_co2_Pa"] <= a["p_co2_Pa"]:
                    problems.append(
                        f"p* not increasing with loading at w={w} T={T}: "
                        f"{a['loading']}->{b['loading']}")
        for a_ in LOADINGS:
            s = sorted((r for r in rows if r["w_mea"] == w and r["loading"] == a_),
                       key=lambda r: r["T_K"])
            for x, y in zip(s, s[1:]):
                if y["p_co2_Pa"] <= x["p_co2_Pa"]:
                    problems.append(
                        f"p* not increasing with T at w={w} loading={a_}: "
                        f"{x['T_K']}->{y['T_K']}")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    rows = extract(verbose=not args.quiet)
    problems = sanity_check(rows)
    for p in problems:
        print(f"SANITY: {p}", file=sys.stderr)

    import idaes

    payload = {
        "_what": "p*_CO2 over aqueous MEA, extracted from the IDAES MEA_solvent "
                 "property package. MODEL output, not experimental data.",
        "_source": "IDAES-PSE idaes.models_extra.column_models.properties."
                   "MEA_solvent; equilibrium constants from Morgan et al. "
                   "(2015) regressed to Hilliard (2008); Henry's constant from "
                   "the N2O analogy of Jiru et al. (2012).",
        "_idaes_version": idaes.__version__,
        "_generated_by": "validation/reference/extract_idaes_vle.py",
        "_units": {"p_co2_Pa": "Pa", "T_K": "K",
                   "loading": "mol CO2 / mol MEA",
                   "w_mea": "kg MEA / kg CO2-free solution"},
        "_sanity_problems": problems,
        "points": rows,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    print(f"\n{len(rows)} points, {len(problems)} sanity problems -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
