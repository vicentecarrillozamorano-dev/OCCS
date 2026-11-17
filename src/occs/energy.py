"""Ship-side energy accounting and the net CO2 result.

This module exists because capture fraction is not the answer. The
decision-relevant outputs of an OCCS study are NET CO2 reduction and fuel
penalty, and both are dominated by regeneration heat and compression work
rather than by the contactor. A published assessment of an amine system on a
6.5 MW main engine found a 60 % design capture rate delivered only about 29 %
net reduction once parasitic load was counted, with the binding constraints
being available waste heat and available electrical margin -- both of them
SHIP properties. So those are inputs here, and violating them is a reported
infeasibility rather than a silent assumption.

References
----------
E40  Fuel burned to raise electrical power:  m_fuel,e = SFOC_gen * P_el
E41  Fuel burned to raise process heat:      m_fuel,q = Q / (LHV * eta_boiler)
E42  Parasitic CO2:  m_CO2,par = C_F * (m_fuel,e + m_fuel,q)
E43  Net CO2 reduction, referred to the unabated ship:
         eta_net = (m_CO2,captured - m_CO2,parasitic) / m_CO2,baseline
     Reporting capture fraction without this overstates the benefit; in the
     case above, by roughly a factor of two.
E44  Steam mass flow equivalent of a heat duty:  m_steam = Q / dh_steam
E45  Fuel penalty, as the fractional increase in fuel ENERGY burned [0.5]:
         penalty = (m_fuel,e LHV_aux + m_fuel,q LHV_boiler) / (m_fuel,prop LHV_prop)
     Through 0.4 this was a ratio of masses, which divides kilograms of MGO by
     kilograms of HFO -- a 6 % error from the LHV difference alone.
E46  Waste-heat credit [0.5]. Steam the exhaust-gas economizer can raise for
     the OCCS is carbon-free, so only the remainder of the thermal duty is
     charged to the oil-fired boiler:
         Q_wh     = min(m_steam,spare dh_steam,  n_exh [h(T_exh) - h(T_econ,min)])
         Q_boiler = max(Q - Q_wh, 0),     m_fuel,q = Q_boiler / (LHV eta_boiler)
     The first bound is the ship's spare economizer capacity (an input); the
     second is what the exhaust can physically give before it reaches the
     minimum economizer outlet temperature, which is set by the acid dew
     point for sulphur-bearing fuels. The second bound is what makes the
     credit collapse at low engine load, where exhaust is cooler and smaller.

     Through 0.4, ``steam_capacity`` was read, used only to raise a warning --
     whose text said the boiler covered the SHORTFALL -- and the whole duty
     was charged to boiler fuel. That reproduces the MARAD/META published
     accounting, which also charges all heat to fuel, and that reproduction is
     kept available with ``waste_heat_credit=False``.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .constants import CF_FUEL, LHV_FUEL


@dataclass
class ShipUtilities:
    """What the ship can actually supply, and at what carbon cost."""

    sfoc_generator: float = 210e-3 / 3.6e6     # kg/J  (210 g/kWh)
    aux_fuel: str = "MGO"
    boiler_efficiency: float = 0.85
    boiler_fuel: str = "MGO"
    dh_steam: float = 2.10e6                   # J/kg, saturated steam at ~7 bar
    electrical_margin: float = 1.28e6          # W available for the OCCS
    steam_capacity: float = 1000.0 / 3600.0    # kg/s SPARE economizer steam for the OCCS
    extra_boiler_capacity: float = 18000.0 / 3600.0   # kg/s from the oil-fired boiler
    waste_heat_credit: bool = True             # E46; False reproduces MARAD/META
    economizer_T_out_min: float = 443.15       # K, acid-dew-point limit (170 degC)

    @property
    def cf_aux(self) -> float:
        return CF_FUEL[self.aux_fuel]

    @property
    def cf_boiler(self) -> float:
        return CF_FUEL[self.boiler_fuel]

    @property
    def lhv_boiler(self) -> float:
        return LHV_FUEL[self.boiler_fuel]


@dataclass
class EnergyResult:
    electrical_duty: float          # W
    thermal_duty: float             # W
    cooling_duty: float             # W
    fuel_electrical: float          # kg/s
    fuel_thermal: float             # kg/s
    co2_parasitic: float            # kg/s
    co2_captured: float             # kg/s
    co2_baseline: float             # kg/s
    steam_required: float           # kg/s
    thermal_from_waste_heat: float  # W, carbon-free (E46)
    thermal_from_boiler: float      # W, charged to boiler fuel
    waste_heat_available: float     # W, exhaust-limited bound (E46)
    net_co2_avoided: float          # kg/s
    net_reduction: float            # -
    fuel_penalty: float             # -
    warnings: list[str] = field(default_factory=list)

    @property
    def parasitic_fraction_of_baseline(self) -> float:
        return self.co2_parasitic / self.co2_baseline


def exhaust_waste_heat(exhaust, T_out_min: float) -> float:
    """Heat the exhaust can give an economizer before reaching T_out_min, W."""
    from .properties import gas

    if exhaust.T <= T_out_min:
        return 0.0
    dh = sum(
        yi * (gas.enthalpy_mol(sp, exhaust.T, strict=False)
              - gas.enthalpy_mol(sp, T_out_min, strict=False))
        for sp, yi in exhaust.y.items() if yi > 0.0
    )
    return exhaust.n * dh


def account(
    *,
    utilities: ShipUtilities,
    electrical_duty: float,
    thermal_duty: float,
    cooling_duty: float,
    co2_captured: float,
    co2_baseline: float,
    propulsion_fuel: float,
    propulsion_lhv: float | None = None,
    waste_heat_available: float | None = None,
) -> EnergyResult:
    """Close the ship-level energy and CO2 books. E40-E46.

    ``waste_heat_available`` is the exhaust-limited economizer bound of E46,
    in W; if omitted, only the ship's spare economizer capacity limits the
    credit. ``propulsion_lhv`` puts the fuel penalty on an energy basis (E45);
    if omitted the penalty is a mass ratio, as it was through 0.4.
    """
    u = utilities
    thermal_duty = max(thermal_duty, 0.0)

    fuel_e = u.sfoc_generator * electrical_duty                         # E40

    # E46: waste-heat credit
    if u.waste_heat_credit:
        q_wh = u.steam_capacity * u.dh_steam
        if waste_heat_available is not None:
            q_wh = min(q_wh, max(waste_heat_available, 0.0))
        q_wh = min(q_wh, thermal_duty)
    else:
        q_wh = 0.0
    q_boiler = thermal_duty - q_wh

    fuel_q = q_boiler / (u.lhv_boiler * u.boiler_efficiency)            # E41
    co2_par = u.cf_aux * fuel_e + u.cf_boiler * fuel_q                  # E42

    steam = thermal_duty / u.dh_steam                                   # E44
    net = co2_captured - co2_par
    if propulsion_fuel <= 0:
        penalty = float("nan")
    elif propulsion_lhv is None:
        penalty = (fuel_e + fuel_q) / propulsion_fuel
    else:
        from .constants import LHV_FUEL

        penalty = (
            fuel_e * LHV_FUEL[u.aux_fuel] + fuel_q * u.lhv_boiler
        ) / (propulsion_fuel * propulsion_lhv)                          # E45

    res = EnergyResult(
        electrical_duty=electrical_duty,
        thermal_duty=thermal_duty,
        cooling_duty=cooling_duty,
        fuel_electrical=fuel_e,
        fuel_thermal=fuel_q,
        co2_parasitic=co2_par,
        co2_captured=co2_captured,
        co2_baseline=co2_baseline,
        steam_required=steam,
        thermal_from_waste_heat=q_wh,
        thermal_from_boiler=q_boiler,
        waste_heat_available=(
            float("nan") if waste_heat_available is None
            else waste_heat_available
        ),
        net_co2_avoided=net,
        net_reduction=net / co2_baseline if co2_baseline > 0 else float("nan"),
        fuel_penalty=penalty,
    )

    if electrical_duty > u.electrical_margin:
        res.warnings.append(
            f"electrical demand {electrical_duty / 1e3:.0f} kW exceeds the "
            f"available margin {u.electrical_margin / 1e3:.0f} kW: another "
            f"generator or a shaft generator is required"
        )
    if steam > u.steam_capacity:
        extra = steam - u.steam_capacity
        msg = (
            f"steam demand {steam * 3600:.0f} kg/h exceeds the spare "
            f"economizer capacity {u.steam_capacity * 3600:.0f} kg/h by "
            f"{extra * 3600:.0f} kg/h"
        )
        if extra > u.extra_boiler_capacity:
            msg += " and also exceeds the auxiliary boiler capacity"
        else:
            msg += "; the oil-fired boiler must run, which is where most of "
            msg += "the parasitic CO2 comes from"
        res.warnings.append(msg)
    if (
        u.waste_heat_credit and waste_heat_available is not None
        and waste_heat_available < min(u.steam_capacity * u.dh_steam,
                                        thermal_duty)
    ):
        res.warnings.append(
            f"the exhaust can supply only {waste_heat_available / 1e3:.0f} kW "
            f"above {u.economizer_T_out_min - 273.15:.0f} degC, less than the "
            f"stated spare economizer capacity: the exhaust, not the "
            f"economizer, limits the waste-heat credit at this load"
        )
    if net <= 0.0:
        res.warnings.append(
            "net CO2 avoided is zero or negative: the system emits at least as "
            "much as it captures"
        )
    return res
