"""Screening VLE for CO2 over aqueous MEA -- the release 0.1 correlation.

Kept as a fast analytic path and as an independent cross-check on the
speciation solve, NOT as the default. The default since release 0.2 is
:mod:`occs.properties.mea_speciation`, which replaces this empirical
correlation with a reaction network and turns the heat of absorption from an
input into a prediction. Select this model explicitly with
``model="screening"`` in :mod:`occs.properties.vle`.

Status
------
Since release 0.7 the anchors are the MEASURED p*_CO2 points at 313.15 K and
30 wt% of Aronu et al. (2011) and Jou et al. (1995) -- the same target as the
speciation model (datasets D4-D5 in ``validation/datasets.md``) -- so the two
agree within about 20 % at 40 degC. From 0.4 to 0.6 they were taken from the
IDAES model surface D1; through 0.3 they were order-of-magnitude placeholders,
high by a factor of about 25 at the lean end.

Two limits remain and are enforced rather than documented only:

* the correlation is for 30 wt% MEA only; :mod:`occs.properties.vle` refuses
  another strength (release 0.5 -- through 0.4 the argument was ignored);
* dH_abs is a CONSTANT (82.5 kJ/mol, regressed from D1), which costs about
  20 % rms in p*_CO2 away from 40 degC.

Model form (docs/theory.md E9)
-----------------------------
    ln p*_CO2 = g(alpha) + (dH_abs / R) * (1/T_a - 1/T)
    g(alpha)  = a0 + a1 * ln(alpha) + a2 * (-ln(1 - alpha/alpha_max))

Two properties of this form matter more than its accuracy:

1.  The temperature dependence is written so that the differential heat of
    absorption is an *explicit input*, not a by-product. Differentiating,
        d(ln p*) / d(1/T) = -dH_abs / R
    which is the Gibbs-Helmholtz relation. A model that instead fits p*(T)
    freely and then derives dH_abs almost always gets the heat of absorption
    badly wrong, and since dH_abs drives the absorber temperature bulge, that
    error propagates straight into the quantity the review flagged as risk #4.
    Here the relation is exact by construction and is asserted in the tests.

2.  Both alpha terms are monotone increasing, so with a1 > 0 and a2 > 0 the
    correlation is monotone in loading BY CONSTRUCTION, and the pole at
    alpha_max reproduces the steep rise near saturation that governs the
    minimum-solvent pinch (E11). Monotonicity is asserted at fit time, not
    hoped for: an earlier logit form fitted the anchors more closely but went
    non-monotone below alpha = 0.124, which silently broke the inversion in
    loading_equilibrium().
"""

from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from ..constants import P_ATM, R_GAS

_DATA = Path(__file__).resolve().parents[1] / "data" / "mea_vle_anchors.json"

# MEA volatility, used only for an upper bound on amine loss (E20).
# Normal boiling point and enthalpy of vaporisation of monoethanolamine.
_MEA_TB_K = 443.45          # 170.3 degC at 101.325 kPa
_MEA_DHVAP = 49.8e3         # J/mol, near the normal boiling point

IS_PROVISIONAL = True


@lru_cache(maxsize=1)
def _fit() -> dict:
    """Fit g(alpha) to the anchor table by linear least squares.

    Done once, at first use. Fitting here rather than hard-coding
    coefficients keeps the provisional input visible and auditable: the
    anchors are the data, the coefficients are derived.
    """
    with open(_DATA, "r", encoding="utf-8") as fh:
        spec = json.load(fh)

    a = np.array([row["loading"] for row in spec["anchors"]], dtype=float)
    p = np.array([row["p_co2_Pa"] for row in spec["anchors"]], dtype=float)
    a_max = float(spec["loading_asymptote"])

    # design matrix [1, ln(alpha), -ln(1 - alpha/alpha_max)]
    M = np.column_stack(
        [np.ones_like(a), np.log(a), -np.log(1.0 - a / a_max)]
    )
    coef, *_ = np.linalg.lstsq(M, np.log(p), rcond=None)
    a0, a1, a2 = (float(c) for c in coef)

    lo, hi = (float(v) for v in spec["loading_valid"])

    # Monotonicity guard. dg/dalpha = a1/alpha + a2/(alpha_max - alpha),
    # which is strictly positive for a1, a2 > 0. Check it anyway, because a
    # future edit to the anchor table could flip a sign, and a non-monotone
    # equilibrium curve fails silently rather than loudly.
    if a1 <= 0.0 or a2 <= 0.0:
        raise ValueError(
            f"MEA VLE fit is not structurally monotone (a1={a1:.4g}, "
            f"a2={a2:.4g}); both must be positive. Check the anchor table in "
            f"{_DATA}."
        )
    grid = np.linspace(lo, hi, 512)
    dg = a1 / grid + a2 / (a_max - grid)
    if dg.min() <= 0.0:
        raise ValueError(
            "MEA VLE fit is non-monotone inside the stated validity range"
        )

    return {
        "a0": a0,
        "a1": a1,
        "a2": a2,
        "a_max": a_max,
        "T_a": float(spec["T_anchor_K"]),
        "dh_abs": float(spec["dh_abs_J_per_mol"]),
        "w_mea": float(spec["mea_mass_fraction"]),
        "loading_valid": (lo, hi),
        "residual_rel": float(np.max(np.abs(np.exp(M @ coef) / p - 1.0))),
        "min_dg_dalpha": float(dg.min()),
    }


def anchor_fit_info() -> dict:
    """Expose the fitted coefficients and the worst anchor residual.

    Reported in every run header so a user never has to wonder which VLE was
    used (docs/theory.md section 8).
    """
    return dict(_fit())


def dh_absorption(loading: float = 0.0, T: float = 313.15) -> float:
    """Differential heat of CO2 absorption, J/mol CO2, positive = exothermic.

    Constant in release 0.1. E9.
    """
    return _fit()["dh_abs"]


def p_co2_equilibrium(loading: float, T: float, strict: bool = True) -> float:
    """Equilibrium CO2 partial pressure over loaded MEA, Pa. E9."""
    f = _fit()
    lo, hi = f["loading_valid"]
    if strict and not (lo <= loading <= hi):
        raise ValueError(
            f"loading {loading:.4f} outside provisional validity "
            f"[{lo}, {hi}]; pass strict=False to extrapolate deliberately"
        )
    a = min(max(loading, 1e-6), 0.999 * f["a_max"])
    g = (
        f["a0"]
        + f["a1"] * math.log(a)
        + f["a2"] * (-math.log(1.0 - a / f["a_max"]))
    )
    return math.exp(g + (f["dh_abs"] / R_GAS) * (1.0 / f["T_a"] - 1.0 / T))


def loading_equilibrium(p_co2: float, T: float, strict: bool = True) -> float:
    """Inverse of :func:`p_co2_equilibrium`: the loading in equilibrium with a
    given CO2 partial pressure. Used for the pinch check, E11.
    """
    if p_co2 <= 0.0:
        return _fit()["loading_valid"][0]
    lo, hi = _fit()["loading_valid"]

    def residual(a: float) -> float:
        return math.log(p_co2_equilibrium(a, T, strict=False)) - math.log(p_co2)

    f_lo, f_hi = residual(lo), residual(hi)
    if f_lo > 0.0:          # even the leanest solvent is above this pressure
        return lo
    if f_hi < 0.0:          # cannot reach this pressure within valid loadings
        if strict:
            raise ValueError(
                f"p_co2 = {p_co2:.1f} Pa needs a loading above the provisional "
                f"validity limit {hi}; the solvent cannot be loaded this far "
                f"in this model"
            )
        return hi
    return float(brentq(residual, lo, hi, xtol=1e-10, rtol=1e-12))


def p_mea_equilibrium(x_mea: float, T: float) -> float:
    """Upper bound on MEA partial pressure above the solvent, Pa. E20.

    Two-point Clausius-Clapeyron from the normal boiling point and enthalpy of
    vaporisation, combined with Raoult's law on the apparent amine mole
    fraction. Crude, and deliberately conservative: MEA-water mixtures show
    negative deviation from Raoult's law, and loading ties up free amine, so
    the true partial pressure is lower. This is an upper bound on vapour-phase
    amine loss only -- it says nothing about aerosol-mediated emissions, which
    are out of scope (docs/theory.md section 7).
    """
    p_pure = P_ATM * math.exp(
        -(_MEA_DHVAP / R_GAS) * (1.0 / T - 1.0 / _MEA_TB_K)
    )
    return x_mea * p_pure
