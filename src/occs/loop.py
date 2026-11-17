"""Solvent regeneration loop: stripper, reboiler, cross exchanger, condenser.

This is the release 0.2 change that matters most for the ship-level answer. In
release 0.1 the reboiler duty was an INPUT specific duty, so the net CO2 result
inherited whatever number the user supplied. Here it is PREDICTED from the
solvent circulation, the loadings and the equilibrium model, which also means
the lean loading can finally be checked for achievability instead of assumed.

Model
-----
A short-cut (not rate-based) regeneration model. The stripper is represented by
its two ends, which is where the energy actually goes:

* The **reboiler** sets the lean loading. At the bottom of the stripper the
  liquid is in equilibrium with the vapour, and the vapour is water plus CO2 at
  the stripper pressure, so

      p_H2O      = x_H2O p_sat,H2O(T_reb)      (Raoult, gamma = 1)
      p_CO2,reb  = P_strip - p_H2O                                      (E70)

  and the lean loading is the loading in equilibrium with that CO2 partial
  pressure at the reboiler temperature. This makes lean loading an OUTPUT of the
  reboiler temperature and stripper pressure -- not a free input.

  The water term is easy to get wrong. Using the PURE water vapour pressure
  makes a 120 degC reboiler impossible at 1.9 bar, because pure water boils at
  1.99 bar there. An aqueous MEA solution has x_H2O near 0.85, giving a water
  partial pressure of about 1.74 bar and leaving room for CO2. Since x_H2O
  itself comes from the speciation at the lean loading, E70 is a damped
  fixed-point iteration rather than a closed form.

* The **overhead** sets the stripping-steam demand. At the TOP OF THE PACKING
  the vapour is in equilibrium with the entering rich solvent, so

      n_H2O / n_CO2 = p_H2O(T_top) / p_CO2,top                           (E72)

  with p_H2O again from Raoult on the rich-solvent water mole fraction and
  T_top a few kelvin below the reboiler. That water must be boiled in the
  reboiler and condensed overhead. The CONDENSER temperature does not set this
  ratio -- it sets how much water is knocked out afterwards and returned as
  reflux. Using the condenser temperature here understates the stripping steam
  by more than an order of magnitude. At low lean loading this term dominates,
  which is what creates an optimum lean loading rather than a monotone
  improvement.

The reboiler duty is then the sum of four terms (E73):

    Q_reb = m_L cp dT_approach          sensible heat not recovered
          + n_CO2,stripped dH_abs       heat of desorption
          + n_H2O,overhead dH_vap       stripping steam
          + n_H2O,overhead cp_w (T_top - T_cond)    reflux reheating  [0.5]

The first term is small when the cross exchanger is good: with a counter-current
exchanger of hot-end approach dT, matched flows and similar heat capacities, the
rich stream arrives at T_reb - dT and the NET sensible duty reduces to
m_L cp dT (E71). That is the classic short-cut result and it keeps the model
transparent -- the exchanger area trade-off appears as a single number.

The same balanced exchanger returns the lean solvent at T_rich + dT, so the
**lean cooler** must reject m_L cp (T_rich + dT - T_lean,in) before the solvent
re-enters the absorber (E76) [0.5]. Through 0.4 this duty was omitted and
``T_rich`` was accepted and ignored; the heat of absorption instead appeared as
an absorber "cooling duty" that did not correspond to any piece of equipment.

References
----------
E70  Reboiler equilibrium:  p_CO2,reb = P_strip - p_H2O(T_reb); lean loading is
     the equilibrium loading at that partial pressure and temperature.
E71  Cross exchanger: net sensible duty = m_L cp dT_approach.
E72  Overhead water-to-CO2 ratio from the partial pressures at the stripper top.
E73  Reboiler duty as the sum of sensible, desorption, stripping-steam and
     reflux-reheating terms. The heat of desorption is the calorimetric E68
     by default from 0.7, or the Gibbs-Helmholtz E63 prediction on request
     (``StripperSpec.dh_desorption``).
E74  Specific reboiler duty, q = Q_reb / m_CO2 -- the number the literature
     quotes in GJ per tonne, and now a prediction.
E75  Condenser duty: latent heat of the overhead water plus the sensible heat
     of the overhead vapour cooled from T_top to T_cond.
E76  Lean-cooler duty: m_L cp (T_rich + dT_approach - T_lean,in).

Caveat that matters
-------------------
Since release 0.4 the equilibrium model is fitted over 313-393 K, so reboiler
conditions are inside the fitted range (7 % rms against the target on the
stripper side). The remaining caveat is that the target is itself a model --
the IDAES MEA property package -- not measurement; see
``validation/datasets.md``. Through 0.3 this docstring warned that the stripper
side was an extrapolation over-predicting p*_CO2 by 2-3x; the 0.4 comparison
showed the real factor had been 23, and the recalibration removed it.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .conditioning import dhvap_h2o
from .constants import MW
from .properties import gas, mea_calorimetry, mea_speciation, vle

#: Where the heat of desorption in E73 comes from [0.7]
DH_DESORPTION_SOURCES = ("calorimetric", "gibbs_helmholtz")

#: How far above the calorimetric data E68 may be used, with a warning, K.
#: At 5 K the quadratic adds ~1.8 kJ/mol, half the fit's residual error.
E68_T_MARGIN = 5.0

#: Liquid water heat capacity near 60-100 degC, J/(mol K). NIST WebBook
#: (75.3 at 298 K, 75.9 at 373 K); the mean is used for reflux reheating.
_CP_WATER_LIQ = 75.6


@dataclass
class StripperSpec:
    """Regeneration conditions, all SI."""

    pressure: float = 1.9e5              # Pa, stripper operating pressure
    T_reboiler: float = 393.15           # K, 120 degC
    T_condenser: float = 313.15          # K, overhead condenser
    T_top_approach: float = 15.0         # K below reboiler at packing top
    cross_exchanger_approach: float = 10.0   # K, hot-end approach (E71)
    cp_solvent: float = 3700.0           # J/(kg K)
    mea_mass_fraction: float = 0.30
    reboiler_efficiency: float = 1.0     # heat actually delivered to the liquid
    vle_model: str | None = None
    T_lean_in: float = 313.15            # K, solvent temperature into the absorber
    #: heat of desorption in E73: "calorimetric" (E68, Kim & Svendsen 2007) or
    #: "gibbs_helmholtz" (E63, predicted by the VLE; the behaviour through 0.6)
    dh_desorption: str = "calorimetric"

    def __post_init__(self) -> None:
        if self.T_reboiler <= self.T_condenser:
            raise ValueError("reboiler must be hotter than the condenser")
        if self.dh_desorption not in DH_DESORPTION_SOURCES:
            raise ValueError(
                f"dh_desorption = {self.dh_desorption!r}; use one of "
                f"{', '.join(DH_DESORPTION_SOURCES)}"
            )
        if self.cross_exchanger_approach <= 0.0:
            raise ValueError("cross-exchanger approach must be positive")


@dataclass
class LoopResult:
    lean_loading: float               # PREDICTED (E70)
    p_co2_reboiler: float             # Pa
    reboiler_duty: float              # W
    specific_duty: float              # J/kg CO2  (E74)
    condenser_duty: float             # W
    sensible_duty: float              # W
    desorption_duty: float            # W
    stripping_steam_duty: float       # W
    reflux_duty: float                # W, reheating the returned condensate
    lean_cooler_duty: float           # W (E76)
    overhead_water_ratio: float       # mol H2O per mol CO2 (E72)
    steam_rate: float                 # kg/s of stripping steam raised
    dh_absorption: float              # J/mol, at the stripper mean loading
    warnings: list[str] = field(default_factory=list)
    dh_source: str = "calorimetric"   # which heat E73 used [0.7]

    @property
    def specific_duty_gj_per_t(self) -> float:
        return self.specific_duty / 1e9 * 1000.0


def water_partial_pressure(
    T: float, loading: float, spec: "StripperSpec"
) -> float:
    """Water partial pressure over the solvent by Raoult's law, Pa. E70.

    x_H2O comes from the speciation, so it accounts for the amine and the ionic
    species that dilute the water. Ideal activity for water (gamma = 1), the
    same simplification the equilibrium model makes elsewhere.
    """
    sp = mea_speciation.speciate(
        T, spec.mea_mass_fraction, max(loading, 1e-3), strict=False
    )
    return sp.x_h2o * gas.psat_h2o(T, strict=False)


def achievable_lean_loading(spec: "StripperSpec") -> tuple[float, float]:
    """Lean loading the reboiler can actually deliver. E70.

    Solves the fixed point between the lean loading and the water partial
    pressure, since x_H2O depends on the loading. Returns
    ``(loading, p_co2_reboiler)``.
    """
    lean, p_co2 = 0.25, 0.0
    for _ in range(200):  # noqa: B007
        p_h2o = water_partial_pressure(spec.T_reboiler, lean, spec)
        p_co2 = spec.pressure - p_h2o
        if p_co2 <= 0.0:
            raise ValueError(
                f"at {spec.T_reboiler - 273.15:.1f} degC the water partial "
                f"pressure over the solvent ({p_h2o / 1e5:.2f} bar) already "
                f"exceeds the stripper pressure ({spec.pressure / 1e5:.2f} "
                f"bar): the reboiler would raise only steam. Raise the "
                f"stripper pressure or lower the reboiler temperature."
            )
        new_lean = vle.loading_equilibrium(
            p_co2, spec.T_reboiler, spec.mea_mass_fraction,
            model=spec.vle_model, strict=False,
        )
        if abs(new_lean - lean) < 1e-10:
            lean = new_lean
            break
        lean = 0.5 * (lean + new_lean)      # damped: the map can be stiff
    else:
        # Through 0.4 the last iterate was returned silently.
        raise RuntimeError(
            f"lean-loading fixed point did not converge at "
            f"{spec.T_reboiler - 273.15:.1f} degC / {spec.pressure / 1e5:.2f} "
            f"bar (last step {abs(new_lean - lean):.2e})"
        )
    return lean, p_co2


def solve_loop(
    spec: StripperSpec,
    *,
    solvent_mass_flow: float,
    n_mea: float,
    rich_loading: float,
    T_rich: float,
    lean_loading: float | None = None,
) -> LoopResult:
    """Predict the regeneration duty for one absorber operating point.

    ``lean_loading`` is normally left as None so that it is predicted (E70). If
    a value is supplied it is used, but checked against the achievable one and
    a warning is issued when it is not reachable -- which is exactly the failure
    mode release 0.1 could not detect.
    """
    achievable, p_co2_reb = achievable_lean_loading(spec)
    warnings: list[str] = []

    if lean_loading is None:
        lean = achievable
    else:
        lean = lean_loading
        if lean < achievable * 0.999:
            warnings.append(
                f"requested lean loading {lean:.3f} is below the "
                f"{achievable:.3f} achievable at {spec.T_reboiler - 273.15:.0f} "
                f"degC and {spec.pressure / 1e5:.2f} bar. The absorber result "
                f"assumes a solvent the stripper cannot produce; raise the "
                f"reboiler temperature, lower the stripper pressure, or accept "
                f"the higher lean loading."
            )

    if rich_loading <= lean:
        raise ValueError(
            f"rich loading {rich_loading:.3f} is not above the lean loading "
            f"{lean:.3f}: nothing to strip"
        )

    n_co2 = n_mea * (rich_loading - lean)          # mol/s stripped
    m_co2 = n_co2 * MW["CO2"]

    # --- heat of desorption at the stripper mean loading -------------------
    alpha_mean = 0.5 * (rich_loading + lean)
    if spec.dh_desorption == "calorimetric":
        # E68: measured. Through 0.6 the E63 prediction was used here, which
        # is ~14 kJ/mol low at 120 degC (docs/theory.md 6.9)
        t_hi = mea_calorimetry.validity()["T_K"][1]
        if t_hi < spec.T_reboiler <= t_hi + E68_T_MARGIN:
            # real reboilers run at 120-125 degC and the data end at 120; a
            # few kelvin of the quadratic is allowed, and said so
            dh_abs = mea_calorimetry.dh_absorption(
                alpha_mean, spec.T_reboiler, spec.mea_mass_fraction, strict=False
            )
            warnings.append(
                f"heat of desorption (E68) extrapolated "
                f"{spec.T_reboiler - t_hi:.1f} K above the calorimetric data "
                f"(Kim & Svendsen 2007 end at {t_hi - 273.15:.0f} degC)"
            )
        else:
            dh_abs = mea_calorimetry.dh_absorption(
                alpha_mean, spec.T_reboiler, spec.mea_mass_fraction
            )
    else:
        dh_abs = vle.dh_absorption(
            alpha_mean, spec.T_reboiler, spec.mea_mass_fraction,
            model=spec.vle_model,
        )

    # --- the three duty terms (E73) ----------------------------------------
    sensible = solvent_mass_flow * spec.cp_solvent * spec.cross_exchanger_approach
    desorption = n_co2 * dh_abs

    # overhead: water carried with the CO2 at the TOP OF THE PACKING (E72),
    # in equilibrium with the entering rich solvent.
    T_top = spec.T_reboiler - spec.T_top_approach
    p_h2o_top = water_partial_pressure(T_top, rich_loading, spec)
    p_co2_top = max(spec.pressure - p_h2o_top, 1.0)
    ratio = p_h2o_top / p_co2_top
    n_h2o = ratio * n_co2
    steam = n_h2o * dhvap_h2o(spec.T_reboiler)
    # the condensate is refluxed at T_cond and must be reheated to T_top
    reflux = n_h2o * _CP_WATER_LIQ * max(T_top - spec.T_condenser, 0.0)

    q_reb = (sensible + desorption + steam + reflux) / spec.reboiler_efficiency

    # E75: condense the water and cool the overhead vapour to T_cond
    q_cond = n_h2o * dhvap_h2o(spec.T_condenser) + (
        n_co2 * gas.cp_mol("CO2", 0.5 * (T_top + spec.T_condenser))
        + n_h2o * gas.cp_mol("H2O", 0.5 * (T_top + spec.T_condenser))
    ) * max(T_top - spec.T_condenser, 0.0)

    # E76: the balanced cross exchanger returns lean solvent at T_rich + dT
    lean_cooler = solvent_mass_flow * spec.cp_solvent * max(
        T_rich + spec.cross_exchanger_approach - spec.T_lean_in, 0.0
    )

    res = LoopResult(
        lean_loading=lean,
        p_co2_reboiler=p_co2_reb,
        reboiler_duty=q_reb,
        specific_duty=q_reb / m_co2,
        condenser_duty=q_cond,
        sensible_duty=sensible,
        desorption_duty=desorption,
        stripping_steam_duty=steam,
        reflux_duty=reflux,
        lean_cooler_duty=lean_cooler,
        overhead_water_ratio=ratio,
        steam_rate=n_h2o * MW["H2O"],
        dh_absorption=dh_abs,
        warnings=warnings,
        dh_source=spec.dh_desorption,
    )

    q = res.specific_duty_gj_per_t
    if not 2.5 <= q <= 6.0:
        res.warnings.append(
            f"predicted specific reboiler duty {q:.2f} GJ/t CO2 lies outside "
            f"the 2.5-6.0 GJ/t range reported for 30 wt% MEA. Check the "
            f"stripper pressure, the reboiler temperature and the "
            f"cross-exchanger approach before using this number."
        )
    return res
