"""CO2 liquefaction and on-board storage, with voyage coupling.

Storage is what ties capture rate to voyage length, and it is where much of
the real on-board design trade-off lives: the tank is sized for the interval
between offloadings, not for an hourly rate, and fewer than ten ports
worldwide currently have CO2 reception facilities.

References
----------
E50  Liquefaction power:      P_liq = w_spec * m_CO2
E51  Captured inventory:      m_voyage = m_CO2 * t_voyage * availability
E52  Net liquid volume:       V_liq = m_voyage / rho_liq
E53  Gross tank volume:       V_tank = V_liq / fill_limit
     Liquid CO2 density is a strong function of the storage condition and is
     therefore an input. A published design case stores at about -49 degC and
     7 bar with a 95 % fill limit, giving roughly 615 m3 of liquid for 700 t.
E54  Deadweight penalty: the tank contents plus the system dry mass displace
     cargo at constant draught, so they are reported together.

Storage modes  [0.8, tug study]
-------------------------------
A small vessel may have no room for a refrigeration plant, and a tug or a
ferry is back in port every day. ``mode`` therefore selects how the CO2 is
held between offloadings:

* ``refrigerated`` (default, the behaviour through 0.7): liquid at about
  -49 degC and 7 bar; the specific liquefaction power and the density are
  inputs (E50, E52).
* ``pressurised``: liquid at ambient temperature. The product is compressed
  from the stripper pressure to the saturation pressure at the condensing
  temperature (sea water plus an approach) and condensed with sea water; no
  refrigeration. The tank is filled to a filling density (kg per m3 of tank)
  low enough that the vessel stays safe if it warms past the critical point.
* ``compressed_gas``: gas at ``storage_P`` and ambient temperature; no
  condensation.

E55  Saturation pressure and saturated-liquid density of CO2, tabulated from
     the reference equation of state (Span & Wagner 1996, as tabulated in the
     NIST Chemistry WebBook), interpolated linearly in T between -50 and
     30 degC; outside that range is an error.
E56  Compression work, n intercooled stages of equal pressure ratio
     r = (P_out/P_in)^(1/n) <= r_max, each from T_ic:
        w = n * k/(k-1) * R T_ic / M * (r^((k-1)/k) - 1) / eta_is
     Ideal gas with k = 1.28. Real CO2 needs less work in the last stage near
     the saturation line (Z < 1), so the estimate is conservative there.
E57  Pressure-vessel mass per unit volume, thin-walled cylinder with heads:
        m_tank/V = f_heads * rho_steel * 2 * P_design / S_allow
     (Barlow; hoop stress governs). Used for the pressurised and gas modes.
E58  Gas density at (T, P) by the Peng-Robinson equation of state for pure
     CO2 (Tc 304.13 K, Pc 7.3773 MPa, omega 0.22394).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

STORAGE_MODES = ("refrigerated", "pressurised", "compressed_gas")

# E55: saturated CO2 (Span & Wagner 1996, NIST Chemistry WebBook tables)
_T_SAT = np.array([-50.0, -40.0, -30.0, -20.0, -10.0, 0.0, 10.0, 20.0, 25.0,
                   30.0]) + 273.15                                   # K
_P_SAT = np.array([6.823, 10.045, 14.278, 19.696, 26.487, 34.851, 45.022,
                   57.291, 64.342, 72.137]) * 1e5                     # Pa
_RHO_L = np.array([1154.6, 1117.9, 1076.9, 1032.0, 983.0, 927.9, 861.1,
                   773.4, 710.5, 597.8])                              # kg/m3

M_CO2 = 0.04401          # kg/mol
R_GAS = 8.314462618
K_CO2 = 1.28             # cp/cv of CO2 near ambient, ideal gas (E56)
TC_CO2, PC_CO2, OMEGA_CO2 = 304.13, 7.3773e6, 0.22394


def co2_saturation(T: float) -> tuple[float, float]:
    """(P_sat in Pa, saturated-liquid density in kg/m3) at T. E55."""
    if not _T_SAT[0] - 1e-9 <= T <= _T_SAT[-1] + 1e-9:
        raise ValueError(
            f"T = {T - 273.15:.1f} degC is outside the tabulated saturation "
            f"range (-50 to 30 degC) of E55")
    return float(np.interp(T, _T_SAT, _P_SAT)), float(np.interp(T, _T_SAT, _RHO_L))


def compression_work(P_in: float, P_out: float, *, T_in: float,
                     eta_is: float = 0.75, r_max: float = 3.5
                     ) -> tuple[float, int]:
    """(specific work in J/kg CO2, number of stages). E56."""
    if P_out <= P_in:
        return 0.0, 0
    n = max(1, math.ceil(math.log(P_out / P_in) / math.log(r_max) - 1e-12))
    r = (P_out / P_in) ** (1.0 / n)
    e = (K_CO2 - 1.0) / K_CO2
    w = n * (R_GAS * T_in / M_CO2) / e * (r ** e - 1.0) / eta_is
    return w, n


def vessel_mass_per_volume(P_design: float, *, rho_steel: float = 7850.0,
                           S_allow: float = 138e6, f_heads: float = 1.25
                           ) -> float:
    """kg of steel per m3 of tank, thin-walled cylinder with heads. E57."""
    return f_heads * rho_steel * 2.0 * P_design / S_allow


def co2_gas_density(T: float, P: float) -> float:
    """Density of CO2 gas in kg/m3 by Peng-Robinson. E58."""
    kappa = 0.37464 + 1.54226 * OMEGA_CO2 - 0.26992 * OMEGA_CO2 ** 2
    alpha = (1.0 + kappa * (1.0 - math.sqrt(T / TC_CO2))) ** 2
    a = 0.45724 * R_GAS ** 2 * TC_CO2 ** 2 / PC_CO2 * alpha
    b = 0.07780 * R_GAS * TC_CO2 / PC_CO2
    A, B = a * P / (R_GAS * T) ** 2, b * P / (R_GAS * T)
    roots = np.roots([1.0, -(1.0 - B), A - 3 * B ** 2 - 2 * B,
                      -(A * B - B ** 2 - B ** 3)])
    Z = max(r.real for r in roots if abs(r.imag) < 1e-10 and r.real > B)
    return float(P * M_CO2 / (Z * R_GAS * T))


@dataclass
class StorageSpec:
    specific_power: float = 520e3 / (2.3 * 1000.0 / 3600.0)   # J/kg CO2
    rho_liquid: float = 1150.0        # kg/m3 at the storage condition
    fill_limit: float = 0.95
    voyage_duration: float = 12.0 * 86400.0      # s
    availability: float = 1.0                    # fraction of the voyage capturing
    tank_mass_per_volume: float = 400.0          # kg/m3 gross, PLACEHOLDER
    storage_T: float = 224.15                    # K, reported only
    storage_P: float = 7.0e5                     # Pa, reported only
    # [0.8] storage mode (module docstring); the fields below are used only by
    # the pressurised and compressed_gas modes
    mode: str = "refrigerated"
    P_product: float = 1.9e5                     # Pa, CO2 leaving the stripper
    T_condense: float = 298.15                   # K, sea water + approach
    filling_density: float = 667.0               # kg CO2 per m3 of tank, PLACEHOLDER
    T_design: float = 323.15                     # K, highest tank temperature
    compressor_efficiency: float = 0.75          # isentropic, per stage
    max_stage_ratio: float = 3.5
    S_allow: float = 138e6                       # Pa, allowable stress, PLACEHOLDER

    def __post_init__(self) -> None:
        if self.mode not in STORAGE_MODES:
            raise ValueError(f"storage mode {self.mode!r}; use one of "
                             f"{', '.join(STORAGE_MODES)}")

    def resolved(self) -> dict:
        """Specific power, storage density, tank steel per m3 and pressure for
        the selected mode. E55-E58."""
        if self.mode == "refrigerated":
            return dict(specific_power=self.specific_power,
                        rho=self.rho_liquid,
                        tank_mass_per_volume=self.tank_mass_per_volume,
                        P=self.storage_P, T=self.storage_T, stages=0)
        if self.mode == "pressurised":
            P_sat, _ = co2_saturation(self.T_condense)                 # E55
            P_out = P_sat * 1.05
            w, n = compression_work(self.P_product, P_out,             # E56
                                    T_in=self.T_condense,
                                    eta_is=self.compressor_efficiency,
                                    r_max=self.max_stage_ratio)
            # the tank must hold the saturation pressure at the highest
            # temperature it can reach; above the critical point, the
            # filling density bounds the pressure (taken at the critical value)
            P_design = co2_saturation(min(self.T_design, 303.15))[0]
            if self.T_design > 303.15:
                P_design = max(P_design, PC_CO2) * 1.5
            return dict(specific_power=w, rho=self.filling_density,
                        tank_mass_per_volume=vessel_mass_per_volume(       # E57
                            P_design, S_allow=self.S_allow),
                        P=P_out, T=self.T_condense, stages=n)
        # compressed gas
        w, n = compression_work(self.P_product, self.storage_P,
                                T_in=self.T_condense,
                                eta_is=self.compressor_efficiency,
                                r_max=self.max_stage_ratio)
        rho = co2_gas_density(self.T_condense, self.storage_P)          # E58
        return dict(specific_power=w, rho=rho,
                    tank_mass_per_volume=vessel_mass_per_volume(
                        1.1 * self.storage_P, S_allow=self.S_allow),
                    P=self.storage_P, T=self.T_condense, stages=n)


@dataclass
class StorageResult:
    liquefaction_power: float    # W
    co2_per_voyage: float        # kg
    liquid_volume: float         # m3
    tank_volume: float           # m3
    tank_mass_empty: float       # kg
    total_added_mass: float      # kg, contents plus tank
    warnings: list[str] = field(default_factory=list)
    mode: str = "refrigerated"   # [0.8]
    specific_power: float = float("nan")   # J/kg actually used
    storage_P: float = float("nan")        # Pa
    compressor_stages: int = 0


def size_storage(
    spec: StorageSpec, co2_rate: float, *, system_dry_mass: float = 0.0
) -> StorageResult:
    """Liquefaction duty and tank sizing for one voyage. E50-E54.

    For the pressurised and compressed-gas modes the specific power, density
    and tank steel come from E55-E58 (``StorageSpec.resolved``); ``v_liq`` is
    then the volume the CO2 occupies at its storage density and the fill
    limit is not applied again (the filling density already includes it)."""
    m = spec.resolved()
    p_liq = m["specific_power"] * co2_rate                       # E50
    m_voyage = co2_rate * spec.voyage_duration * spec.availability  # E51
    v_liq = m_voyage / m["rho"]                                   # E52
    fill = spec.fill_limit if spec.mode == "refrigerated" else 1.0
    v_tank = v_liq / fill                                         # E53
    m_tank = v_tank * m["tank_mass_per_volume"]
    return StorageResult(
        liquefaction_power=p_liq,
        co2_per_voyage=m_voyage,
        liquid_volume=v_liq,
        tank_volume=v_tank,
        tank_mass_empty=m_tank,
        total_added_mass=m_voyage + m_tank + system_dry_mass,     # E54
        mode=spec.mode,
        specific_power=m["specific_power"],
        storage_P=m["P"],
        compressor_stages=m["stages"],
    )
