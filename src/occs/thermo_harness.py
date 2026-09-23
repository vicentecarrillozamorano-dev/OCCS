"""Thermodynamic test harness: flash, bubble point, single adiabatic stage.

This is deliberately NOT a full equilibrium-stage column. The plan review argued
that a non-isothermal stage column with water equilibrium and a pressure profile
is several weeks of work with almost no reuse in the rate-based model, while its
only real purpose -- exercising and debugging the thermodynamics away from a
transport solver -- is served by a much smaller harness. This is that harness.

What it is for
--------------
Three things the property package should be asked in isolation, before any
column is involved:

* what total pressure does this solvent exert (E80)?
* at what temperature does it boil (E81)?
* if gas and liquid are brought to equilibrium adiabatically, where do they end
  up, and how hot do they get (E82)?

The third is the useful one: it gives the temperature rise from absorption
without any transport model at all, so it bounds what a rate-based column should
produce and is an independent check on the heat of absorption.

References
----------
E80  Total pressure over the solvent, by Raoult for water and MEA plus the
     speciation model for CO2:
         P = x_H2O p_sat,H2O(T) + p_MEA(x_MEA, T) + p*_CO2(alpha, T)
E81  Bubble point: the temperature at which the total pressure equals a
     specified pressure. Solved by bisection on E80, which is monotone in T.
E82  Single adiabatic equilibrium stage. A gas and a liquid are contacted; CO2
     transfers until the gas partial pressure equals the equilibrium pressure
     over the liquid, and the heat released raises both phases to a common
     temperature. Two unknowns -- the extent of transfer and the outlet
     temperature -- and two equations, equilibrium and the energy balance:
         xi dH_abs = m_L cp_L (T_out - T_L,in) + n_G cp_G (T_out - T_G,in)
     Water transfer is not modelled in this harness.

     Release 0.5: through 0.4 the energy balance left the gas out, so the
     outlet temperature ignored the gas inlet temperature entirely and the
     rise was overstated by the gas's share of the heat capacity (about a
     quarter at typical absorber L/G). dH_abs is now evaluated at the outlet
     state, as the result documents, rather than at the liquid inlet.
"""

from __future__ import annotations

from dataclasses import dataclass

from scipy.optimize import brentq

from .conditioning import dhvap_h2o
from .constants import MW
from .properties import gas, mea_speciation, vle
from .streams import GasStream, SolventStream


def total_pressure(
    loading: float,
    T: float,
    mea_mass_fraction: float = 0.30,
    *,
    model: str | None = None,
) -> dict[str, float]:
    """Partial pressures over a loaded MEA solution, Pa. E80.

    Returns the three contributions and the total, because which one dominates
    is itself informative: below about 100 degC the solvent is essentially water
    plus a little CO2, and MEA is negligible.
    """
    sp = mea_speciation.speciate(
        T, mea_mass_fraction, max(loading, 1e-4), strict=False
    )
    p_h2o = sp.x_h2o * gas.psat_h2o(T, strict=False)
    p_mea = vle.p_mea_equilibrium(sp.x["MEA"], T)
    # fresh (unloaded) solvent exerts no CO2 pressure; through 0.4 this
    # raised "loading must be positive" and broke bubble_point at loading 0
    p_co2 = 0.0 if loading <= 0.0 else vle.p_co2_equilibrium(
        loading, T, mea_mass_fraction, model=model, strict=False
    )
    return {
        "H2O": p_h2o,
        "MEA": p_mea,
        "CO2": p_co2,
        "total": p_h2o + p_mea + p_co2,
    }


def bubble_point(
    loading: float,
    pressure: float,
    mea_mass_fraction: float = 0.30,
    *,
    model: str | None = None,
) -> float:
    """Temperature at which the solvent's total pressure reaches ``pressure``. E81."""

    def f(T: float) -> float:
        return total_pressure(
            loading, T, mea_mass_fraction, model=model
        )["total"] - pressure

    lo, hi = 300.0, 460.0
    if f(lo) > 0.0:
        return lo
    if f(hi) < 0.0:
        raise ValueError(
            f"solvent does not reach {pressure / 1e5:.2f} bar below "
            f"{hi - 273.15:.0f} degC at loading {loading:.3f}"
        )
    return float(brentq(f, lo, hi, xtol=1e-8, rtol=1e-12))


@dataclass
class StageResult:
    T_out: float                  # K, common outlet temperature
    loading_out: float
    y_co2_out: float
    n_co2_transferred: float      # mol/s
    dT_liquid: float              # K
    dh_absorption: float          # J/mol, at the outlet state
    p_co2_gas_out: float          # Pa
    p_co2_equilibrium: float      # Pa -- must equal the above at convergence
    limited_by: str = "equilibrium"   # or "gas" (all CO2 absorbed) or
                                      # "loading cap" (VLE validity reached)


def adiabatic_equilibrium_stage(
    gas_in: GasStream,
    liquid_in: SolventStream,
    *,
    cp_solvent: float = 3700.0,
    model: str | None = None,
) -> StageResult:
    """One adiabatic equilibrium contact between a gas and a solvent. E82.

    Both phases leave at a common temperature and the gas leaves in equilibrium
    with the liquid. This is the cheapest possible check on the coupling between
    the heat of absorption and the equilibrium model: it produces a temperature
    rise with no transport model whatsoever, so it bounds what the rate-based
    column of release 0.3 should predict.
    """
    n_co2_gas = gas_in.species_molar_flow("CO2")
    n_inert = gas_in.n - n_co2_gas
    n_mea = liquid_in.n_mea
    m_liquid = liquid_in.mass_flow
    w = liquid_in.mea_mass_fraction
    c_liq = m_liquid * cp_solvent                                   # W/K
    c_gas = gas_in.n * gas.cp_mol_mix(gas_in.y, gas_in.T, strict=False)

    def outlet_T(xi: float, loading: float) -> tuple[float, float]:
        """Adiabatic common outlet temperature, and dH_abs used for it."""
        T = (c_liq * liquid_in.T + c_gas * gas_in.T) / (c_liq + c_gas)
        dh = 0.0
        for _ in range(3):         # dH_abs at the OUTLET state; converges fast
            dh = vle.dh_absorption(loading, T, w, model=model)
            T = (xi * dh + c_liq * liquid_in.T + c_gas * gas_in.T) / (
                c_liq + c_gas
            )
        return T, dh

    def residual(xi: float) -> float:
        """xi = mol/s of CO2 transferred from gas to liquid."""
        loading = liquid_in.loading + xi / n_mea
        n_gas = n_inert + (n_co2_gas - xi)
        p_co2 = (n_co2_gas - xi) / n_gas * gas_in.P
        T_out, _ = outlet_T(xi, loading)
        return p_co2 - vle.p_co2_equilibrium(
            loading, T_out, w, model=model, strict=False
        )

    lo = 1e-12 * n_co2_gas
    hi_gas = 0.999 * n_co2_gas
    hi_cap = n_mea * (0.55 - liquid_in.loading)      # stay inside VLE validity
    hi = min(hi_gas, hi_cap)
    if hi <= lo:
        raise ValueError("the entering solvent is already too rich to absorb")
    limited_by = "equilibrium"
    if residual(lo) <= 0.0:
        xi = lo                                   # already at equilibrium
    elif residual(hi) >= 0.0:
        xi = hi
        limited_by = "gas" if hi_gas <= hi_cap else "loading cap"
    else:
        xi = float(brentq(residual, lo, hi, xtol=1e-14, rtol=1e-13))

    loading = liquid_in.loading + xi / n_mea
    n_gas = n_inert + (n_co2_gas - xi)
    y = (n_co2_gas - xi) / n_gas
    T_out, dh = outlet_T(xi, loading)
    return StageResult(
        T_out=T_out,
        loading_out=loading,
        y_co2_out=y,
        n_co2_transferred=xi,
        dT_liquid=T_out - liquid_in.T,
        dh_absorption=dh,
        p_co2_gas_out=y * gas_in.P,
        p_co2_equilibrium=vle.p_co2_equilibrium(
            loading, T_out, w, model=model, strict=False,
        ),
        limited_by=limited_by,
    )
