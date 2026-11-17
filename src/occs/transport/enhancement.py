"""Reaction enhancement of liquid-film mass transfer, as swappable models.

The plan review was explicit that this must not be hidden behind one hard-coded
correlation, and that the model should report whether its assumed reaction
regime is actually valid. Three implementations ship, in increasing fidelity,
and all three return the same diagnostics so a regime can be checked at every
node of a column.

References
----------
E92  Hatta number:  Ha = sqrt(k2 C_MEA,free D_CO2) / k_L
E93  Infinite-enhancement (instantaneous-reaction) ceiling:

         E_inf = 1 + (D_MEA C_MEA,free) / (nu D_CO2 C_CO2,i)

     with nu = 2 for the carbamate route, CO2 + 2 MEA -> MEACOO- + MEAH+. This
     is the hard limit set by the rate at which free amine can DIFFUSE to the
     interface, and it is what a pseudo-first-order model ignores.
E94  Pseudo-first-order enhancement:  E = Ha / tanh(Ha), which tends to Ha for
     fast reaction and to 1 for slow. Valid only while E_inf >> Ha, i.e. while
     free amine is plentiful.
E95  DeCoursey (1974) enhancement, which interpolates between the
     pseudo-first-order and instantaneous limits:

         E = -Ha^2 / (2(E_inf - 1))
             + sqrt( Ha^4 / (4(E_inf - 1)^2)
                     + E_inf Ha^2 / (E_inf - 1) + 1 )

     Limits: E -> 1 as Ha -> 0; E -> Ha for large Ha at fixed large E_inf;
     E -> E_inf as Ha grows at fixed E_inf. All three are asserted in the tests.

Why the E_inf bound matters here specifically
---------------------------------------------
At marine CO2 concentrations the column runs with a high rich loading at the
bottom, where free amine is depleted -- exactly where pseudo-first-order stops
being valid. The review flagged this as the regime the model would actually
operate in, so the E_inf-bounded form is the DEFAULT, and the pseudo-first-order
model is retained for comparison rather than for use.
"""

from __future__ import annotations

import abc
import math
from dataclasses import dataclass, field


@dataclass
class EnhancementResult:
    """Enhancement factor and the diagnostics needed to judge the regime."""

    e: float                  # enhancement factor, -
    hatta: float              # Ha (E92)
    e_infinity: float         # E_inf (E93)
    regime: str               # human-readable
    pfo_valid: bool           # is pseudo-first-order defensible here?
    detail: dict = field(default_factory=dict)


def hatta(k2: float, c_amine_free: float, d_co2: float, k_l: float) -> float:
    """Hatta number. E92.

    ``k2`` in m3/(mol s), ``c_amine_free`` in mol/m3, ``d_co2`` in m2/s,
    ``k_l`` in m/s.
    """
    if k_l <= 0.0:
        raise ValueError("k_L must be positive")
    return math.sqrt(max(k2 * c_amine_free * d_co2, 0.0)) / k_l


def e_infinity(
    d_amine: float, c_amine_free: float, d_co2: float,
    c_co2_interface: float, nu: float = 2.0,
) -> float:
    """Instantaneous-reaction ceiling on enhancement. E93."""
    if c_co2_interface <= 0.0:
        return math.inf
    return 1.0 + (d_amine * c_amine_free) / (nu * d_co2 * c_co2_interface)


class EnhancementModel(abc.ABC):
    """A liquid-film enhancement model."""

    kind = "abstract"

    @abc.abstractmethod
    def evaluate(
        self, *, k2: float, c_amine_free: float, d_co2: float, d_amine: float,
        k_l: float, c_co2_interface: float, nu: float = 2.0,
    ) -> EnhancementResult: ...

    @staticmethod
    def _regime(ha: float, e_inf: float) -> tuple[str, bool]:
        if ha < 0.3:
            return "slow reaction (kinetics in the bulk)", False
        if ha > 3.0 and e_inf > 5.0 * ha:
            return "fast pseudo-first-order", True
        if e_inf < 2.0 * ha:
            return "amine-diffusion limited (approaching instantaneous)", False
        return "intermediate", False


class ConstantEnhancement(EnhancementModel):
    """A fixed enhancement factor. For debugging and for the analytic limit."""

    kind = "constant"

    def __init__(self, e: float = 1.0):
        if e < 1.0:
            raise ValueError("enhancement factor cannot be below 1")
        self.e = e

    def evaluate(self, *, k2, c_amine_free, d_co2, d_amine, k_l,
                 c_co2_interface, nu=2.0) -> EnhancementResult:
        ha = hatta(k2, c_amine_free, d_co2, k_l)
        e_inf = e_infinity(d_amine, c_amine_free, d_co2, c_co2_interface, nu)
        regime, ok = self._regime(ha, e_inf)
        return EnhancementResult(
            e=self.e, hatta=ha, e_infinity=e_inf,
            regime=f"constant E = {self.e:g} (imposed); actual {regime}",
            pfo_valid=ok,
        )


class PseudoFirstOrderEnhancement(EnhancementModel):
    """E = Ha / tanh(Ha). E94. Retained for comparison, not recommended."""

    kind = "pseudo-first-order"

    def evaluate(self, *, k2, c_amine_free, d_co2, d_amine, k_l,
                 c_co2_interface, nu=2.0) -> EnhancementResult:
        ha = hatta(k2, c_amine_free, d_co2, k_l)
        e_inf = e_infinity(d_amine, c_amine_free, d_co2, c_co2_interface, nu)
        e = ha / math.tanh(ha) if ha > 1e-8 else 1.0
        regime, ok = self._regime(ha, e_inf)
        detail = {}
        if e > e_inf:
            detail["violation"] = (
                f"E = {e:.2f} exceeds the instantaneous ceiling "
                f"E_inf = {e_inf:.2f}: pseudo-first-order is invalid here and "
                f"is overpredicting the flux"
            )
        return EnhancementResult(
            e=e, hatta=ha, e_infinity=e_inf, regime=regime, pfo_valid=ok,
            detail=detail,
        )


class DeCourseyEnhancement(EnhancementModel):
    """DeCoursey (1974), bounded by E_inf. E95. The default."""

    kind = "DeCoursey (1974), E_infinity-bounded"

    def evaluate(self, *, k2, c_amine_free, d_co2, d_amine, k_l,
                 c_co2_interface, nu=2.0) -> EnhancementResult:
        ha = hatta(k2, c_amine_free, d_co2, k_l)
        e_inf = e_infinity(d_amine, c_amine_free, d_co2, c_co2_interface, nu)
        if not math.isfinite(e_inf) or e_inf <= 1.0 + 1e-12:
            e = ha / math.tanh(ha) if ha > 1e-8 else 1.0
        else:
            m = e_inf - 1.0
            e = (
                -ha ** 2 / (2.0 * m)
                + math.sqrt(
                    ha ** 4 / (4.0 * m ** 2) + e_inf * ha ** 2 / m + 1.0
                )
            )
        e = max(e, 1.0)
        regime, ok = self._regime(ha, e_inf)
        return EnhancementResult(
            e=e, hatta=ha, e_infinity=e_inf, regime=regime, pfo_valid=ok,
            detail={"bounded_by_e_inf": e_inf < 1e12 and e > 0.9 * e_inf},
        )
