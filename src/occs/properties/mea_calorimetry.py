"""Heat of CO2 absorption in aqueous MEA from calorimetry.  [0.7]

The speciation model PREDICTS the heat of absorption by Gibbs-Helmholtz (E63),
and at 40 degC that prediction matches calorimetry to about 1 kJ/mol. At
stripper temperature it does not: against the reaction-calorimeter data of Kim
& Svendsen (2007) it is about 14 kJ/mol low at 120 degC -- 90 kJ/mol at a
typical stripper mean loading against ~108 measured (validation/datasets.md D6,
docs/theory.md 6.9). The loop takes its heat of desorption from that value
(E73), so the prediction makes the reboiler duty optimistic.

This module supplies the measured alternative, a polynomial fitted to the
calorimetry (E68):

    dH_abs(T) = c0 + c1 t + c2 t^2,     t = (T - 313.15 K) / 80 K

on the PLATEAU branch of each isotherm, where the heat is nearly independent of
loading. Past carbamate saturation the measured differential heat falls
steeply (to 10-50 kJ/mol); those points are excluded by a stated rule -- below
80 % of the isotherm median -- and the validity window stops at the highest
plateau loading measured at 120 degC. The data are for 30 mass % only; 28-32 wt% is admitted as a stated
ASSUMPTION so that the nominal-30 % solutions plants run (28.8-31 wt% in the
V8 plants) are not refused. A loading term was tried and rejected:
it lowered the residual standard error from 3.80 to 3.76 kJ/mol, well inside
the run-to-run scatter.

Which heat the loop uses is a case choice, ``stripper.dh_desorption``:
``"calorimetric"`` (this module, the default from 0.7) or
``"gibbs_helmholtz"`` (the E63 prediction, the 0.6 behaviour). The absorber
keeps the Gibbs-Helmholtz value: at absorber temperatures the two agree, and
there the heat must stay consistent with the temperature dependence of the VLE
that the column integrates.

References
----------
E68  dH_abs(T) fitted to Kim, I., Svendsen, H. F. (2007), Ind. Eng. Chem. Res.
     46(17), 5803-5809, Tables 1-3, 30 mass % MEA, 40/80/120 degC.
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np

from .mea_speciation import chemistry

_POINTS = (
    Path(__file__).resolve().parents[3]
    / "validation" / "data" / "measured_mea_dh_abs.csv"
)

#: Points below this fraction of their isotherm's median are on the
#: carbamate-saturation branch and are excluded from the fit.
PLATEAU_FRACTION = 0.8


def _params() -> dict:
    return chemistry()["dh_absorption_calorimetric"]


def validity() -> dict:
    """The measured range E68 holds over (T_K, loading, mea_mass_fraction)."""
    return _params()["validity"]


def dh_absorption(
    loading: float,
    T: float,
    mea_mass_fraction: float = 0.30,
    *,
    strict: bool = True,
) -> float:
    """Differential heat of CO2 absorption from calorimetry, J/mol. E68.

    Positive = exothermic, the same convention as
    :func:`occs.properties.vle.dh_absorption`. ``loading`` does not enter the
    correlation; it is checked against the plateau range where it holds.
    """
    p = _params()
    v = p["validity"]
    if strict:
        for name, x, (lo, hi) in (
            ("T", T, v["T_K"]),
            ("loading", loading, v["loading"]),
            ("MEA mass fraction", mea_mass_fraction, v["mea_mass_fraction"]),
        ):
            if not lo - 1e-9 <= x <= hi + 1e-9:
                raise ValueError(
                    f"calorimetric heat of absorption: {name} = {x:.4g} is "
                    f"outside the measured range [{lo}, {hi}] (Kim & Svendsen "
                    f"2007). Use stripper.dh_desorption = 'gibbs_helmholtz', "
                    f"or pass strict=False to extrapolate deliberately."
                )
    t = (T - p["T_ref_K"]) / p["T_scale_K"]
    c0, c1, c2 = p["coefficients_kJ_mol"]
    return 1e3 * (c0 + c1 * t + c2 * t * t)


def measured_points(*, plateau_only: bool = True) -> list[dict]:
    """The Kim & Svendsen points, optionally restricted to the plateau branch."""
    with open(_POINTS, newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh)
                if not r["note"].startswith("first point")]
    pts = [{"T_K": float(r["T_C"]) + 273.15, "loading": float(r["loading"]),
            "dh_kJ": float(r["dh_diff_kJ_mol"]), "run": r["run"]} for r in rows]
    if not plateau_only:
        return pts
    med = {}
    for T in {q["T_K"] for q in pts}:
        med[T] = float(np.median([q["dh_kJ"] for q in pts if q["T_K"] == T]))
    return [q for q in pts if q["dh_kJ"] >= PLATEAU_FRACTION * med[q["T_K"]]]


def fit() -> dict:
    """Refit E68 to the committed data. The stored coefficients must reproduce
    this (asserted in tests/test_measured_vle.py)."""
    p = _params()
    pts = measured_points()
    T = np.array([q["T_K"] for q in pts])
    y = np.array([q["dh_kJ"] for q in pts])
    t = (T - p["T_ref_K"]) / p["T_scale_K"]
    X = np.c_[np.ones_like(t), t, t * t]
    c, *_ = np.linalg.lstsq(X, y, rcond=None)
    r = y - X @ c
    return {
        "coefficients_kJ_mol": [float(x) for x in c],
        "n_points": int(len(y)),
        "residual_std_kJ_mol": float(np.sqrt(r @ r / (len(y) - 3))),
        "max_plateau_loading_by_T": {
            f"{Tk - 273.15:.0f} C": float(max(q["loading"] for q in pts if q["T_K"] == Tk))
            for Tk in sorted(set(T))
        },
    }
