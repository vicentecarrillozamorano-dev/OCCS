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
"""

from __future__ import annotations

from dataclasses import dataclass, field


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


@dataclass
class StorageResult:
    liquefaction_power: float    # W
    co2_per_voyage: float        # kg
    liquid_volume: float         # m3
    tank_volume: float           # m3
    tank_mass_empty: float       # kg
    total_added_mass: float      # kg, contents plus tank
    warnings: list[str] = field(default_factory=list)


def size_storage(
    spec: StorageSpec, co2_rate: float, *, system_dry_mass: float = 0.0
) -> StorageResult:
    """Liquefaction duty and tank sizing for one voyage. E50-E54."""
    p_liq = spec.specific_power * co2_rate                       # E50
    m_voyage = co2_rate * spec.voyage_duration * spec.availability  # E51
    v_liq = m_voyage / spec.rho_liquid                            # E52
    v_tank = v_liq / spec.fill_limit                              # E53
    m_tank = v_tank * spec.tank_mass_per_volume
    return StorageResult(
        liquefaction_power=p_liq,
        co2_per_voyage=m_voyage,
        liquid_volume=v_liq,
        tank_volume=v_tank,
        tank_mass_empty=m_tank,
        total_added_mass=m_voyage + m_tank + system_dry_mass,     # E54
    )
