"""Ideal-gas and water-vapour properties for the screening model.

References
----------
E6  Ideal gas law, rho = P M / (R T).
E7  cp(T) = a + b T + c T^2 + d T^3, coefficients in constants.CP_GAS_POLY
    (Kobe, as tabulated in Cengel & Boles Table A-2c), valid 273-1800 K to
    about 1 %. Release 0.5 restored the d term, which had been dropped.
E89 Binary gas diffusivity by the Fuller-Schettler-Giddings method:

        D_AB = 1.43e-7 T**1.75 / ( P_bar * M_AB**0.5 * (V_A**(1/3)+V_B**(1/3))**2 )

    in m2/s, with M_AB = 2/(1/M_A + 1/M_B) in g/mol and V the atomic diffusion
    volumes. Verified: CO2 in air at 298.15 K and 1 bar gives 1.64e-5 m2/s,
    which is the accepted value.
E8  Water saturation vapour pressure: the Wagner-Pruss (IAPWS-95) saturation
    line,

        ln(p/p_c) = (T_c/T) * sum_i a_i tau**n_i,      tau = 1 - T/T_c

    with T_c = 647.096 K, p_c = 22.064 MPa and the standard six-term
    coefficient set. Accurate to better than about 0.1 % over 273-647 K.

    An Antoine fit was used first and replaced: the NIST coefficient set for
    water returns 99.75 kPa at 373.15 K, 1.6 % low, and 7.48 kPa at 313.15 K,
    1.4 % high. A 1.5 % error in the saturation pressure propagates directly
    into the quench water balance, and for marine exhaust that balance decides
    whether the quench condenses or evaporates (E21), so it is worth getting
    right rather than approximating.
"""

from __future__ import annotations

import math

from ..constants import CP_GAS_POLY, CP_GAS_VALID_K, MW, R_GAS

# Wagner-Pruss (IAPWS-95) saturation line for water.
_TC_H2O = 647.096          # K
_PC_H2O = 22.064e6         # Pa
_WP_A = (
    -7.85951783, 1.84408259, -11.7866497,
    22.6807411, -15.9618719, 1.80122502,
)
_WP_N = (1.0, 1.5, 3.0, 3.5, 4.0, 7.5)
_PSAT_H2O_VALID_K = (273.16, 647.096)


class RangeWarningError(ValueError):
    """Raised when a correlation is evaluated outside its stated validity.

    The review recommended escalating extrapolation from a warning to an
    error, because an optimiser will otherwise find and exploit the region
    where a correlation is unconstrained. Callers that genuinely want an
    extrapolated value pass ``strict=False``.
    """


def _check_range(T: float, lo: float, hi: float, what: str, strict: bool) -> None:
    if strict and not (lo <= T <= hi):
        raise RangeWarningError(
            f"{what}: T = {T:.2f} K is outside the validity range "
            f"[{lo:.1f}, {hi:.1f}] K. Pass strict=False to extrapolate "
            f"deliberately."
        )


def cp_mol(species: str, T: float, strict: bool = True) -> float:
    """Ideal-gas molar heat capacity, J/(mol K). E7."""
    try:
        a, b, c, d = CP_GAS_POLY[species]
    except KeyError as exc:
        raise KeyError(f"no cp data for {species!r}") from exc
    _check_range(T, *CP_GAS_VALID_K, f"cp_mol({species})", strict)
    return a + T * (b + T * (c + T * d))


def cp_mol_mix(y: dict[str, float], T: float, strict: bool = True) -> float:
    """Mole-fraction-averaged molar heat capacity, J/(mol K)."""
    return sum(yi * cp_mol(s, T, strict) for s, yi in y.items() if yi > 0.0)


def cp_mass_mix(y: dict[str, float], T: float, strict: bool = True) -> float:
    """Mass-basis heat capacity, J/(kg K)."""
    m = sum(y[s] * MW[s] for s in y)
    return cp_mol_mix(y, T, strict) / m


def enthalpy_mol(species: str, T: float, T_ref: float = 298.15,
                 strict: bool = True) -> float:
    """Ideal-gas molar enthalpy relative to T_ref, J/mol.

    Analytic integral of E7, so the energy balance is exactly consistent with
    the heat capacity used elsewhere -- no quadrature error to chase.
    """
    a, b, c, d = CP_GAS_POLY[species]
    _check_range(T, *CP_GAS_VALID_K, f"enthalpy_mol({species})", strict)
    return (
        a * (T - T_ref)
        + 0.5 * b * (T ** 2 - T_ref ** 2)
        + (c / 3.0) * (T ** 3 - T_ref ** 3)
        + 0.25 * d * (T ** 4 - T_ref ** 4)
    )


def density(y: dict[str, float], T: float, P: float) -> float:
    """Ideal-gas mass density, kg/m3. E6."""
    M = sum(y[s] * MW[s] for s in y)
    return P * M / (R_GAS * T)


def psat_h2o(T: float, strict: bool = True) -> float:
    """Saturation vapour pressure of water, Pa. E8."""
    _check_range(T, *_PSAT_H2O_VALID_K, "psat_h2o", strict)
    T = min(max(T, 200.0), _TC_H2O)
    tau = 1.0 - T / _TC_H2O
    acc = sum(a * tau ** n for a, n in zip(_WP_A, _WP_N))
    return _PC_H2O * math.exp((_TC_H2O / T) * acc)


def saturation_mole_fraction(T: float, P: float, strict: bool = True) -> float:
    """Water mole fraction in a gas saturated at T, P. Capped at 1."""
    return min(1.0, psat_h2o(T, strict) / P)


#: Fuller atomic diffusion volumes, cm3/mol (E89).
DIFFUSION_VOLUME = {
    "CO2": 26.9, "H2O": 12.7, "N2": 18.5, "O2": 16.3, "SO2": 41.8,
    "air": 19.7,
}
#: Molar masses in g/mol for the FSG group (E89 uses g/mol, not kg/mol).
_M_G_PER_MOL = {
    "CO2": 44.0095, "H2O": 18.01528, "N2": 28.0134, "O2": 31.9988,
    "SO2": 64.064, "air": 28.96,
}


def diffusivity_binary(a: str, b: str, T: float, P: float) -> float:
    """Binary gas diffusivity, m2/s, by Fuller-Schettler-Giddings. E89."""
    try:
        va, vb = DIFFUSION_VOLUME[a], DIFFUSION_VOLUME[b]
        ma, mb = _M_G_PER_MOL[a], _M_G_PER_MOL[b]
    except KeyError as exc:
        raise KeyError(f"no diffusion volume for {exc.args[0]!r}") from exc
    m_ab = 2.0 / (1.0 / ma + 1.0 / mb)
    p_bar = P / 1e5
    return (
        1.43e-7 * T ** 1.75
        / (p_bar * m_ab ** 0.5 * (va ** (1.0 / 3.0) + vb ** (1.0 / 3.0)) ** 2)
    )


def diffusivity_in_mixture(
    species: str, y: dict[str, float], T: float, P: float
) -> float:
    """Diffusivity of ``species`` in the remaining mixture, m2/s.

    Wilke's rule: 1/D_im = sum_{j != i} (y_j / (1 - y_i)) / D_ij. For a dilute
    transferring species in a mostly-nitrogen exhaust the result is very close
    to the binary value against nitrogen, but the rule costs nothing and keeps
    the model honest if the composition changes.
    """
    others = {k: v for k, v in y.items() if k != species and v > 0.0}
    denom = sum(others.values())
    if denom <= 0.0:
        raise ValueError("cannot compute diffusivity in a pure gas")
    inv = 0.0
    for j, yj in others.items():
        if j in DIFFUSION_VOLUME:
            key = j
        elif yj / denom < 0.01:
            key = "air"          # a trace partner: its own value is immaterial
        else:
            raise KeyError(
                f"no diffusion volume for {j!r}, which is {100 * yj:.1f} mol% "
                f"of the gas -- too much to approximate as air"
            )
        inv += (yj / denom) / diffusivity_binary(species, key, T, P)
    return 1.0 / inv


def thermal_conductivity_gas(T: float) -> float:
    """Thermal conductivity of a nitrogen-rich exhaust, W/(m K).

    A linear fit in temperature for air over 250-600 K, used only to form the
    Prandtl number in the Chilton-Colburn analogy (E88), where a few per cent
    error is immaterial. Replace with a mixture rule if it ever matters.
    """
    return 0.0241 + 7.0e-5 * (T - 273.15)


def viscosity_gas(T: float) -> float:
    """Dynamic viscosity of a nitrogen-rich exhaust, Pa s.

    Sutherland's relation for air: mu = mu_0 (T/T_0)^1.5 (T_0 + S)/(T + S) with
    mu_0 = 1.716e-5 Pa s at T_0 = 273.15 K and S = 110.4 K.
    """
    t0, mu0, sconst = 273.15, 1.716e-5, 110.4
    return mu0 * (T / t0) ** 1.5 * (t0 + sconst) / (T + sconst)


def f_factor(u_s: float, rho_g: float) -> float:
    """Packed-column F-factor, F = u_s sqrt(rho_g), in Pa^0.5.

    The standard capacity parameter for packed columns; pressure drop and
    approach to flood are both correlated against it (E17).
    """
    return u_s * math.sqrt(rho_g)
