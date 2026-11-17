"""Screening gas-separation membrane: Weller-Steiner complete mixing.

Gas-separation membranes share no transport equations with the solvent
absorber: there is no liquid phase, no chemical enhancement and no wetting.
Separation is driven by the partial-pressure ratio across the membrane, so the
compression duty is not a downstream detail -- it is the answer. A membrane
model that reports stage cut and purity without compression power is as
misleading as an absorber model without a reboiler duty.

This matters especially at marine conditions. With roughly 4 vol% CO2 at close
to atmospheric pressure the CO2 partial pressure is about 4 kPa, so the
achievable permeate purity in a single stage is modest and the compression
work per tonne is large. The honest screening result is expected to be
unflattering; that is a finding, not a bug.

References
----------
E30  Weller-Steiner complete-mixing model (Weller and Steiner, 1950). For a
     binary feed with CO2 as the fast component, selectivity
     alpha = Q_A / Q_B and pressure ratio r = p_h / p_l, the local flux ratio
     gives

         y / (1 - y) = alpha * (x - y/r) / ((1 - x) - (1 - y)/r)

     which rearranges to a quadratic in the permeate composition y:

         a y^2 + b y + c = 0
         a = (1 - alpha) / r
         b = (1 - x) + alpha x + (alpha - 1) / r
         c = -alpha x

     As r -> infinity this reduces to the familiar selectivity-limited result
         y = alpha x / ((1 - x) + alpha x)
     which is used as an analytic verification case (tests/test_membrane.py).
E31  Overall balance across the module, with stage cut theta = permeate/feed:
         x_F = theta y + (1 - theta) x
E32  CO2 recovery:  R = theta y / x_F.
E33  Membrane area from the CO2 permeation rate. Under complete mixing the
     feed-side composition is uniform at the residue value x, so

         A = theta F y / (Q_A (p_h x - p_l y))

     requiring a positive driving force p_h x > p_l y.
E34  Isentropic compression with an efficiency, valid for an ideal gas:

         W = (n R T / eta) * (g/(g-1)) * [ (P2/P1)^((g-1)/g) - 1 ]

E35  Binary reduction. CO2 is the fast component and everything else is lumped
     into a single slow component. This is the standard screening
     simplification, and it has one consequence that must not be forgotten:
     water is among the most permeable species in most polymeric membranes and
     marine exhaust leaving a quench is saturated, so in reality water will
     dominate the permeate and set the downstream drying duty. Release 0.2
     must go multicomponent. The neglected water is reported as a diagnostic.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from scipy.optimize import brentq

from ..constants import MW, R_GAS
from ..properties import gas
from ..streams import GasStream
from .base import CaptureResult, CaptureUnit

#: 1 GPU = 1e-6 cm3(STP) / (cm2 s cmHg), expressed in mol/(m2 s Pa).
GPU = 3.348e-10


@dataclass
class MembraneSpec:
    """Screening membrane module specification, all SI."""

    recovery: float = 0.60                # target CO2 recovery, R in E32
    permeance_co2: float = 2000.0 * GPU   # mol/(m2 s Pa)
    selectivity: float = 30.0             # CO2 over the lumped slow component
    feed_pressure: float = 3.0e5          # Pa, p_h after the feed compressor
    permeate_pressure: float = 0.2e5      # Pa, p_l maintained by a vacuum pump
    compressor_efficiency: float = 0.75
    vacuum_efficiency: float = 0.70
    gamma_feed: float = 1.38              # exhaust, mostly N2
    gamma_permeate: float = 1.28          # CO2-rich
    deliver_permeate_at: float = 1.013e5  # Pa, pressure the product is handed on at
    purity_required: float = 0.95         # for liquefaction; flagged if unmet
    packing_density: float = 500.0        # m2 membrane per m3 of module
    module_mass_per_area: float = 0.9     # kg/m2, PLACEHOLDER
    module_height: float = 2.5            # m

    def __post_init__(self) -> None:
        if not 0.0 < self.recovery < 1.0:
            raise ValueError("recovery must lie in (0, 1)")
        if self.selectivity <= 1.0:
            raise ValueError("selectivity must exceed 1")
        if self.permeate_pressure >= self.feed_pressure:
            raise ValueError("permeate pressure must be below the feed pressure")

    @property
    def pressure_ratio(self) -> float:
        """r = p_h / p_l."""
        return self.feed_pressure / self.permeate_pressure


def permeate_composition(x: float, alpha: float, r: float) -> float:
    """Solve E30 for the permeate CO2 mole fraction y."""
    if not 0.0 < x < 1.0:
        raise ValueError("residue composition must lie in (0, 1)")
    a = (1.0 - alpha) / r
    b = (1.0 - x) + alpha * x + (alpha - 1.0) / r
    c = -alpha * x

    if abs(a) < 1e-300:                      # exactly alpha = 1, no separation
        return -c / b

    disc = b * b - 4.0 * a * c
    if disc < 0.0:                           # pragma: no cover - not physical
        raise ValueError("Weller-Steiner quadratic has no real root")

    # Numerically stable roots. The naive formula (-b +/- sqrt(disc)) / 2a
    # suffers catastrophic cancellation as a -> 0, which happens whenever the
    # pressure ratio is large -- exactly the limit used as the analytic
    # verification case. With r = 1e12 the naive form loses six digits. The
    # factored form q = -(b + sign(b) sqrt(disc))/2, roots q/a and c/q, keeps
    # full precision in both limits.
    sq = math.sqrt(disc)
    q = -0.5 * (b + math.copysign(sq, b))
    roots = []
    if q != 0.0:
        roots.append(c / q)
    if a != 0.0:
        roots.append(q / a)

    valid = [
        y for y in roots
        if 0.0 < y < 1.0 and (x - y / r) > 0.0 and y > x
    ]
    if not valid:
        raise ValueError(
            f"no physical Weller-Steiner root for x = {x:.5g}: the pressure "
            f"ratio r = {r:.2f} is too low to sustain a driving force at this "
            f"residue composition"
        )
    return min(valid)


def compression_work(
    n: float, T: float, p_in: float, p_out: float, gamma: float, eta: float
) -> float:
    """Isentropic compression power, W. E34. Zero if p_out <= p_in."""
    if p_out <= p_in:
        return 0.0
    if not 0.0 < eta <= 1.0:
        raise ValueError("efficiency must lie in (0, 1]")
    k = (gamma - 1.0) / gamma
    return (n * R_GAS * T / eta) * (1.0 / k) * ((p_out / p_in) ** k - 1.0)


class ScreeningMembrane(CaptureUnit):
    """Single-stage gas-separation membrane, complete-mixing model."""

    kind = "gas-separation membrane (screening, Weller-Steiner)"

    def __init__(self, spec: MembraneSpec | None = None):
        self.spec = spec or MembraneSpec()

    def solve(self, exhaust: GasStream) -> CaptureResult:
        s = self.spec
        alpha, r = s.selectivity, s.pressure_ratio
        x_f = exhaust.y.get("CO2", 0.0)
        if x_f <= 0.0:
            raise ValueError("exhaust contains no CO2")

        # --- solve for the residue composition that meets the recovery ------
        def recovery_of(x: float) -> float:
            y = permeate_composition(x, alpha, r)
            theta = (x_f - x) / (y - x)                    # E31
            return theta * y / x_f                          # E32

        lo = 1e-6
        hi = x_f * (1.0 - 1e-9)
        r_hi = recovery_of(hi)
        r_lo = recovery_of(lo)
        if not (r_lo >= s.recovery >= r_hi):
            raise ValueError(
                f"recovery {s.recovery:.3f} is unreachable in a single stage "
                f"(bracket {r_hi:.4f} to {r_lo:.4f}) for x_F = {x_f:.4f}, "
                f"alpha = {alpha}, r = {r:.2f}"
            )
        x = float(
            brentq(lambda xx: recovery_of(xx) - s.recovery, lo, hi,
                   xtol=1e-14, rtol=1e-13)
        )
        y = permeate_composition(x, alpha, r)
        theta = (x_f - x) / (y - x)

        n_perm = theta * exhaust.n
        n_res = exhaust.n - n_perm
        n_co2_perm = n_perm * y
        m_co2_perm = n_co2_perm * MW["CO2"]

        # --- area (E33) -----------------------------------------------------
        driving = s.feed_pressure * x - s.permeate_pressure * y
        if driving <= 0.0:                    # pragma: no cover - guarded above
            raise ValueError("non-positive CO2 driving force")
        area = n_co2_perm / (s.permeance_co2 * driving)

        # --- compression duties (E34) ---------------------------------------
        w_feed = compression_work(
            exhaust.n, exhaust.T, exhaust.P, s.feed_pressure,
            s.gamma_feed, s.compressor_efficiency,
        )
        w_vac = compression_work(
            n_perm, exhaust.T, s.permeate_pressure, s.deliver_permeate_at,
            s.gamma_permeate, s.vacuum_efficiency,
        )
        w_total = w_feed + w_vac

        # --- streams ---------------------------------------------------------
        # Binary reduction (E35): CO2 is redistributed, the lumped slow
        # component fills the remainder in the same proportions it had.
        def redistribute(n_out: float, y_co2: float) -> dict[str, float]:
            others = {k: v for k, v in exhaust.y.items() if k != "CO2"}
            s_other = sum(others.values())
            if s_other <= 0.0:
                return {"CO2": 1.0}
            out = {k: (v / s_other) * (1.0 - y_co2) for k, v in others.items()}
            out["CO2"] = y_co2
            tot = sum(out.values())
            return {k: v / tot for k, v in out.items()}

        residue = GasStream(
            n=n_res, y=redistribute(n_res, x), T=exhaust.T,
            P=s.feed_pressure,
        )

        module_volume = area / s.packing_density

        res = CaptureResult(
            treated_gas=residue,
            co2_captured=m_co2_perm,
            co2_product_purity=y,
            co2_product_pressure=s.deliver_permeate_at,
            electrical_duty=w_total,
            thermal_duty=0.0,
            cooling_duty=w_total,      # compression heat must be rejected
            gas_side_dP=0.0,           # the feed is compressed, not throttled
            footprint=module_volume / max(s.module_height, 1e-6),
            height=s.module_height,
            dry_mass=area * s.module_mass_per_area,
            detail={
                "co2_in_mass": exhaust.species_molar_flow("CO2") * MW["CO2"],
                "x_feed": x_f,
                "x_residue": x,
                "y_permeate": y,
                "stage_cut": theta,
                "recovery": s.recovery,
                "selectivity": alpha,
                "pressure_ratio": r,
                "membrane_area": area,
                "specific_area": area / max(m_co2_perm, 1e-30),
                "driving_force": driving,
                "w_feed_compressor": w_feed,
                "w_vacuum_pump": w_vac,
                "specific_energy_J_per_kg": w_total / max(m_co2_perm, 1e-30),
                "specific_energy_kWh_per_t": (
                    w_total / max(m_co2_perm, 1e-30) / 3.6e6 * 1000.0
                ),
                "module_volume": module_volume,
                "y_h2o_feed": exhaust.y.get("H2O", 0.0),
            },
            provisional=[
                "Binary reduction (E35): CO2 versus one lumped slow component. "
                "Water is NOT tracked separately, yet it is highly permeable "
                "and the quenched feed is saturated, so the real permeate will "
                "be much wetter than this model shows and the drying duty is "
                "understated; the compressed feed is not knocked out either. "
                "Use the multicomponent cascade (membrane_cascade) for "
                "anything quantitative; this model is an analytic reference.",
                "Complete mixing (E30) is the most conservative of the module "
                "flow patterns; counter-current flow performs better. Treat "
                "this as a lower bound on separation performance.",
                "Single stage only. Purity for liquefaction generally needs a "
                "cascade with recycle, which release 0.2 adds.",
                "Membrane ageing and CO2-induced plasticisation are not "
                "modelled: permeance is constant.",
                "Module mass uses a placeholder mass-per-area allowance.",
            ],
        )

        if y < s.purity_required:
            res.warn(
                f"single-stage permeate purity {100 * y:.1f} % CO2 is below "
                f"the {100 * s.purity_required:.0f} % required for "
                f"liquefaction: a multi-stage cascade with recycle is needed, "
                f"and its extra compression will raise the specific energy "
                f"above the {res.detail['specific_energy_kWh_per_t']:.0f} "
                f"kWh/t reported here"
            )
        if res.detail["y_h2o_feed"] > 0.02:
            res.warn(
                f"feed contains {100 * res.detail['y_h2o_feed']:.1f} mole per "
                f"cent water, which the binary model ignores (E35)"
            )
        return res
