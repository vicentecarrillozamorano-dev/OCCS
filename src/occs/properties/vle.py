"""Selectable vapour-liquid equilibrium front end.

Two models are available and they are deliberately kept side by side:

``speciation`` (default, release 0.2)
    The reaction-network model in :mod:`occs.properties.mea_speciation`. The
    heat of absorption is a prediction rather than an input, and free amine is
    available for the kinetics of release 0.3.

``screening`` (release 0.1)
    The anchor-fitted empirical correlation in
    :mod:`occs.properties.mea_vle_screening`. Faster, no speciation solve, and
    retained so that the two can be compared -- a disagreement between them is
    informative, and silently deleting the old model would have thrown that
    away.

Selection is explicit and passed down through the models, never held in global
mutable state, because a property package quietly switched by an environment
variable is a reproducibility trap.
"""

from __future__ import annotations

from typing import Literal

from . import mea_speciation, mea_vle_screening

Model = Literal["speciation", "screening"]
DEFAULT: Model = "speciation"


def _resolve(model: Model | None) -> Model:
    m = DEFAULT if model is None else model
    if m not in ("speciation", "screening"):
        raise ValueError(f"unknown VLE model {m!r}; use 'speciation' or 'screening'")
    return m


def _screening_solvent(mea_mass_fraction: float) -> None:
    """The screening correlation is fitted to ONE solvent strength.

    Through 0.4 it silently ignored ``mea_mass_fraction``, so a 20 wt% and a
    40 wt% run returned identical partial pressures. A different amine
    strength is a different solvent, not an extrapolation, so this raises
    whatever ``strict`` says.
    """
    w_fit = mea_vle_screening.anchor_fit_info()["w_mea"]
    if abs(mea_mass_fraction - w_fit) > 1e-6:
        raise ValueError(
            f"the screening VLE is fitted at {w_fit:.2f} mass fraction MEA "
            f"only; {mea_mass_fraction:.3f} needs model='speciation'"
        )


def p_co2_equilibrium(
    loading: float,
    T: float,
    mea_mass_fraction: float = 0.30,
    *,
    model: Model | None = None,
    strict: bool = True,
) -> float:
    """Equilibrium CO2 partial pressure over loaded MEA, Pa."""
    m = _resolve(model)
    if m == "speciation":
        return mea_speciation.p_co2_equilibrium(
            loading, T, mea_mass_fraction, strict=strict
        )
    _screening_solvent(mea_mass_fraction)
    return mea_vle_screening.p_co2_equilibrium(loading, T, strict=strict)


def loading_equilibrium(
    p_co2: float,
    T: float,
    mea_mass_fraction: float = 0.30,
    *,
    model: Model | None = None,
    strict: bool = True,
) -> float:
    """Loading in equilibrium with a given CO2 partial pressure."""
    m = _resolve(model)
    if m == "speciation":
        return mea_speciation.loading_equilibrium(
            p_co2, T, mea_mass_fraction, strict=strict
        )
    _screening_solvent(mea_mass_fraction)
    return mea_vle_screening.loading_equilibrium(p_co2, T, strict=strict)


def dh_absorption(
    loading: float = 0.30,
    T: float = 313.15,
    mea_mass_fraction: float = 0.30,
    *,
    model: Model | None = None,
) -> float:
    """Differential heat of CO2 absorption, J/mol CO2.

    Under ``speciation`` this is a PREDICTION from the reaction network; under
    ``screening`` it is the constant that was fed in. That difference is the
    main reason release 0.2 exists.
    """
    m = _resolve(model)
    if m == "speciation":
        return mea_speciation.dh_absorption(loading, T, mea_mass_fraction)
    _screening_solvent(mea_mass_fraction)
    return mea_vle_screening.dh_absorption(loading, T)


def p_mea_equilibrium(x_mea: float, T: float) -> float:
    """Upper bound on MEA partial pressure. Unchanged from release 0.1 (E20)."""
    return mea_vle_screening.p_mea_equilibrium(x_mea, T)


def model_info(model: Model | None = None) -> dict:
    """Describe the active model, for run headers and reports."""
    m = _resolve(model)
    if m == "speciation":
        return mea_speciation.model_info()
    info = mea_vle_screening.anchor_fit_info()
    return {
        "model": "screening (anchor-fitted empirical correlation, release 0.1; "
                 "anchors re-taken from dataset D1 in 0.4)",
        "a0": info["a0"], "a1": info["a1"], "a2": info["a2"],
        "worst_anchor_residual": info["residual_rel"],
        "dh_abs_is_an_input": True,
    }
