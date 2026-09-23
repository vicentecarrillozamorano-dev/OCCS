"""Exhaust conditioning: quench / direct-contact cooler, and the blower.

Marine exhaust leaves the turbocharger at roughly 340 degC, far too hot for
an amine absorber and carrying more water than the solvent water balance can
tolerate. A quench is therefore not an optional downstream refinement -- it
sets the absorber inlet condition, and its water balance is inseparable from
the absorber's. It is inside the system boundary from release 0.1.

References
----------
E21  Quench mass balance. The gas leaves saturated at the quench outlet
     temperature, so the water transferred is
         n_transfer = n_dry * (y_w,in / (1 - y_w,in) - y_w,sat / (1 - y_w,sat))
     written on a dry basis so that the changing total flow does not have to be
     iterated. A POSITIVE value is condensation, a NEGATIVE value is
     evaporation.

     The sign matters more for marine exhaust than the coal-flue-gas
     literature suggests. A large turbocharged marine engine runs at high
     excess air (lambda of order 4), which dilutes the combustion water to
     only a few mole per cent and puts the exhaust dew point near 20-25 degC --
     BELOW a typical quench outlet temperature. A seawater direct-contact
     cooler therefore ADDS water to the gas rather than removing it, reversing
     the sign of the water balance relative to a coal plant, where the flue gas
     arrives saturated and the quench is a condenser. The evaporating water
     also does much of the cooling. This is reported explicitly as ``mode``.
E22  Quench energy balance, with the enthalpy reference of E5:
         Q = H_gas,in(T_in) - H_gas,out(T_out) - n_transfer * h_liq(T_out)
     where h_liq = h_vap - dHvap. With n_transfer negative (evaporation) the
     last term becomes a heat demand met by the contact water, which is why an
     evaporative quench needs less external cooling than the sensible duty
     alone would suggest.
E23  Watson correlation for the enthalpy of vaporisation of water:
         dHvap(T) = dHvap(T1) * ((Tc - T) / (Tc - T1))**0.38
     with Tc = 647.096 K (IAPWS critical temperature) and dHvap(298.15 K)
     = 43.99 kJ/mol (NIST).
E24  Fan/blower shaft power for a small pressure rise:
         W = V_dot * dP / eta
     valid while dP << P, which holds for the tens of millibar available in a
     marine exhaust train.
"""

from __future__ import annotations

from dataclasses import dataclass

from .constants import DHVAP_H2O_298, MW
from .properties import gas
from .streams import GasStream

_TC_H2O = 647.096       # K, IAPWS critical temperature
_WATSON_N = 0.38


def dhvap_h2o(T: float) -> float:
    """Enthalpy of vaporisation of water, J/mol. E23."""
    if T >= _TC_H2O:
        return 0.0
    return DHVAP_H2O_298 * (
        (_TC_H2O - T) / (_TC_H2O - 298.15)
    ) ** _WATSON_N


@dataclass
class QuenchResult:
    gas_out: GasStream
    n_water_transferred: float     # mol/s, >0 condensed, <0 evaporated
    cooling_duty: float            # W, positive = heat removed
    dP: float                      # Pa
    water_transferred_mass: float  # kg/s, signed as above
    mode: str                      # "condensing" or "evaporative"
    dew_point_in: float            # K

    @property
    def n_water_condensed(self) -> float:
        """Condensate only; zero in evaporative mode."""
        return max(self.n_water_transferred, 0.0)

    @property
    def water_condensed_mass(self) -> float:
        return max(self.water_transferred_mass, 0.0)

    @property
    def water_makeup_mass(self) -> float:
        """Water the contact loop must supply, kg/s; zero when condensing."""
        return max(-self.water_transferred_mass, 0.0)

    @property
    def relative_humidity_out(self) -> float:
        p_sat = gas.psat_h2o(self.gas_out.T, strict=False)
        return self.gas_out.partial_pressure("H2O") / p_sat if p_sat else 0.0


def quench(
    stream: GasStream,
    T_out: float,
    *,
    dP: float = 0.0,
    strict: bool = True,
) -> QuenchResult:
    """Cool and dehumidify the exhaust to ``T_out``, saturated. E21-E22."""
    if T_out >= stream.T:
        raise ValueError("quench outlet temperature must be below the inlet")

    P_out = stream.P - dP
    if P_out <= 0.0:
        raise ValueError("quench pressure drop exceeds the inlet pressure")

    y_w_in = stream.y.get("H2O", 0.0)
    n_dry = stream.n * (1.0 - y_w_in)
    y_w_sat = gas.saturation_mole_fraction(T_out, P_out, strict=strict)

    # Dry-basis molar ratios (E21). The gas leaves saturated in either
    # direction: a seawater direct-contact cooler has ample liquid to
    # evaporate as well as to condense into.
    r_in = y_w_in / (1.0 - y_w_in)
    r_out = y_w_sat / (1.0 - y_w_sat)
    n_transfer = n_dry * (r_in - r_out)
    mode = "condensing" if n_transfer > 0.0 else "evaporative"

    n_out = n_dry * (1.0 + r_out)
    n_cond = n_transfer
    y_out = {}
    for s, yi in stream.y.items():
        if s == "H2O":
            continue
        y_out[s] = yi * stream.n / n_out
    y_out["H2O"] = n_dry * r_out / n_out
    # renormalise against float noise
    tot = sum(y_out.values())
    y_out = {s: v / tot for s, v in y_out.items()}

    gas_out = GasStream(n=n_out, y=y_out, T=T_out, P=P_out)

    # Energy balance (E22): sensible cooling of everything that leaves as gas,
    # plus sensible cooling and condensation of the water that leaves as liquid.
    h_in = sum(
        stream.species_molar_flow(s)
        * gas.enthalpy_mol(s, stream.T, strict=strict)
        for s in stream.y
    )
    h_out = sum(
        gas_out.species_molar_flow(s)
        * gas.enthalpy_mol(s, T_out, strict=strict)
        for s in gas_out.y
    )
    h_cond = n_cond * (
        gas.enthalpy_mol("H2O", T_out, strict=strict) - dhvap_h2o(T_out)
    )
    duty = h_in - h_out - h_cond

    return QuenchResult(
        gas_out=gas_out,
        n_water_transferred=n_cond,
        cooling_duty=duty,
        dP=dP,
        water_transferred_mass=n_cond * MW["H2O"],
        mode=mode,
        dew_point_in=dew_point(y_w_in, stream.P),
    )


def dew_point(y_h2o: float, P: float) -> float:
    """Water dew point of a gas, K. Inverse of E8 by bisection.

    Reported because for marine exhaust it is the number that decides whether
    the quench condenses or evaporates, and it is well below what coal-flue-gas
    intuition suggests.
    """
    if y_h2o <= 0.0:
        return 0.0
    target = y_h2o * P
    lo, hi = 255.9, 372.9
    if gas.psat_h2o(lo, strict=False) >= target:
        return lo
    if gas.psat_h2o(hi, strict=False) <= target:
        return hi
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if gas.psat_h2o(mid, strict=False) < target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def blower_power(stream: GasStream, dP: float, efficiency: float) -> float:
    """Shaft power to raise ``stream`` by ``dP``, W. E24."""
    if not 0.0 < efficiency <= 1.0:
        raise ValueError("efficiency must lie in (0, 1]")
    return stream.volumetric_flow * dP / efficiency
