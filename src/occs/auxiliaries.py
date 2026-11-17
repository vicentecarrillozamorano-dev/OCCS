"""Pump power for the solvent loop and the cooling-water circuit. [0.6]

Through 0.5 only the exhaust blower was charged. On a 500 kW vessel the
solvent and cooling-water pumps are a visible share of an electrical margin of
tens of kW, so release 0.6 charges them.

References
----------
E47  Solvent pumps, incompressible liquid:
         W = (m_L / rho_L) dP / eta_pump
     rich pump (absorber sump -> stripper top):
         dP_rich = (P_strip - P_abs) + rho_L g H_lift + dP_line
     lean pump (stripper sump -> absorber top), credited with the stripper
     overpressure but never below the line losses:
         dP_lean = max(rho_L g H_abs + dP_line - (P_strip - P_abs), dP_line)
     H_lift defaults to the absorber height (the two columns of a compact skid
     are of similar height) and H_abs is the absorber's total height.
E48  Cooling water, sea water through a plate cooler:
         V_cw = Q_cool / (rho_sw c_p,sw dT_cw),   W = V_cw dP_cw / eta_cw
     applied to every cooling duty the plant books (quench, lean cooler,
     condenser, membrane aftercoolers).

All inputs are case data with the defaults below. The defaults are
representative engineering values, NOT data for a named vessel, and are
reported among the defaults used.
"""

from __future__ import annotations

from dataclasses import dataclass

G_ACC = 9.80665


@dataclass
class AuxiliarySpec:
    charge_pumps: bool = True
    pump_efficiency: float = 0.65          # solvent pumps, wire-to-water
    line_losses: float = 1.0e5             # Pa, piping, valves, exchangers
    lift_height: float | None = None       # m, None -> absorber height
    rho_solvent: float = 1050.0            # kg/m3
    cw_temperature_rise: float = 10.0      # K
    cw_pressure_rise: float = 2.5e5        # Pa, sea-water pump head
    cw_pump_efficiency: float = 0.70
    rho_seawater: float = 1025.0           # kg/m3
    cp_seawater: float = 3990.0            # J/(kg K)


@dataclass
class AuxiliaryPower:
    rich_pump: float = 0.0     # W
    lean_pump: float = 0.0     # W
    cooling_water: float = 0.0  # W
    cw_flow: float = 0.0       # m3/s

    @property
    def total(self) -> float:
        return self.rich_pump + self.lean_pump + self.cooling_water


def solvent_pumps(spec: AuxiliarySpec, *, solvent_mass_flow: float,
                  absorber_height: float, P_absorber: float,
                  P_stripper: float) -> tuple[float, float]:
    """Rich- and lean-pump power, W. E47."""
    if not spec.charge_pumps or solvent_mass_flow <= 0.0:
        return 0.0, 0.0
    rho = spec.rho_solvent
    v = solvent_mass_flow / rho
    lift = absorber_height if spec.lift_height is None else spec.lift_height
    dp_over = max(P_stripper - P_absorber, 0.0)
    dp_rich = dp_over + rho * G_ACC * lift + spec.line_losses
    dp_lean = max(rho * G_ACC * absorber_height + spec.line_losses - dp_over,
                  spec.line_losses)
    return (v * dp_rich / spec.pump_efficiency,
            v * dp_lean / spec.pump_efficiency)


def cooling_water(spec: AuxiliarySpec, cooling_duty: float) -> tuple[float, float]:
    """Sea-water pump power, W, and flow, m3/s. E48."""
    if not spec.charge_pumps or cooling_duty <= 0.0:
        return 0.0, 0.0
    v = cooling_duty / (spec.rho_seawater * spec.cp_seawater
                        * spec.cw_temperature_rise)
    return v * spec.cw_pressure_rise / spec.cw_pump_efficiency, v


def auxiliary_power(spec: AuxiliarySpec | None, *, cooling_duty: float,
                    solvent_mass_flow: float = 0.0,
                    absorber_height: float = 0.0,
                    P_absorber: float = 101325.0,
                    P_stripper: float = 101325.0) -> AuxiliaryPower:
    """All pump power the capture plant needs. E47-E48."""
    spec = spec or AuxiliarySpec()
    rich, lean = solvent_pumps(
        spec, solvent_mass_flow=solvent_mass_flow,
        absorber_height=absorber_height, P_absorber=P_absorber,
        P_stripper=P_stripper)
    w_cw, v_cw = cooling_water(spec, cooling_duty)
    return AuxiliaryPower(rich_pump=rich, lean_pump=lean,
                          cooling_water=w_cw, cw_flow=v_cw)
