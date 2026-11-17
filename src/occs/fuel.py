"""Engine fuel consumption and exhaust gas from shaft power.

This is the model's entry point: everything downstream is driven by the
exhaust stream computed here.

References
----------
E1  Fuel mass flow:            m_fuel = SFOC * P_shaft
E2  Statutory CO2 emission:    m_CO2  = C_F * m_fuel, with C_F the MARPOL
    Annex VI / EEDI-EEXI fuel carbon factor (constants.CF_FUEL). Using the
    statutory factor rather than a stoichiometric one keeps results directly
    comparable with CII and EEXI reporting.
E3  Air-fuel ratio:            AFR = lambda * AFR_stoich  (mass basis)
E4  Combustion stoichiometry, per kg of fuel, with w_C, w_H, w_S the fuel
    elemental mass fractions. Only these three elements are followed, so the
    mass balance closes on w_accounted = w_C + w_H + w_S rather than on 1 kg;
    see Fuel.w_accounted.

        n_C = w_C / M_C,  n_H = w_H / M_H,  n_S = w_S / M_S
        n_O2,stoich = n_C + n_H / 4 + n_S
        n_O2,supplied = lambda * n_O2,stoich
        n_N2 = n_O2,supplied * (x_N2 / x_O2)

        products:  CO2 = n_C
                   H2O = n_H / 2
                   SO2 = n_S
                   O2  = (lambda - 1) * n_O2,stoich
                   N2  = n_N2

    Argon is lumped into N2 (constants.AIR_N2); the resulting error on the
    exhaust CO2 mole fraction is below 0.1 % absolute.

    Combustion air is HUMID [0.5]. The water it carries,
        n_H2O,air = n_air,dry * y_w / (1 - y_w),   y_w = RH p_sat(T_amb) / P_amb,
    passes through to the exhaust. Through release 0.4 the air was dry, which
    understated exhaust water and so overstated the quench make-up water. The
    default ambient is the ISO 3046-1 / ISO 15550 standard reference condition
    for reciprocating engines: 298.15 K, 100 kPa, 30 % relative humidity,
    which is also the condition engine makers quote SFOC at.

Validation
----------
tests/test_fuel.py reproduces the published MARAD/META reference vessel:
6.5 MW at 75 % load, 64 729 kg/h exhaust, giving 3.8 vol% CO2 and
~3 650 kg/h CO2 -- both matching the published figures. The excess-air ratio
is not published, so it is back-calculated from the published exhaust mass
flow by :func:`lambda_from_exhaust_flow`, which is itself a documented step
rather than a tuned constant.
"""

from __future__ import annotations

from dataclasses import dataclass

from .constants import AIR_N2, AIR_O2, CF_FUEL, FUEL_COMPOSITION, LHV_FUEL, MW
from .streams import GasStream


@dataclass(frozen=True)
class Ambient:
    """Engine-room intake air. Defaults: ISO 3046-1 standard reference."""

    T: float = 298.15              # K
    P: float = 100000.0            # Pa
    relative_humidity: float = 0.30

    def __post_init__(self) -> None:
        if not 0.0 <= self.relative_humidity <= 1.0:
            raise ValueError("relative_humidity must lie in [0, 1]")

    @property
    def y_h2o(self) -> float:
        """Water mole fraction of the intake air (wet basis)."""
        from .properties.gas import psat_h2o

        return self.relative_humidity * psat_h2o(self.T, strict=False) / self.P

    @property
    def water_per_dry_air(self) -> float:
        """mol H2O per mol of dry air."""
        y = self.y_h2o
        return y / (1.0 - y)

    @property
    def humidity_ratio(self) -> float:
        """kg H2O per kg of dry air."""
        m_dry = AIR_O2 * MW["O2"] + AIR_N2 * MW["N2"]
        return self.water_per_dry_air * MW["H2O"] / m_dry


#: Dry air -- only for analytic tests and for reproducing dry-basis sources.
DRY_AIR = Ambient(relative_humidity=0.0)


@dataclass(frozen=True)
class Fuel:
    """A bunker specification."""

    name: str
    w_c: float
    w_h: float
    w_s: float
    carbon_factor: float      # kg CO2 / kg fuel, statutory C_F
    lhv: float                # J/kg

    @classmethod
    def standard(cls, kind: str) -> "Fuel":
        """A representative fuel from the tables in :mod:`occs.constants`.

        A project doing real work should override these with a bunker
        delivery note analysis. An unknown fuel name raises; through release
        0.4 an unknown name silently fell back to the MGO composition, which
        is how LNG came to be burned as diesel.
        """
        key = kind.upper()
        if key == "LFO":
            comp_key = "HFO"
        else:
            comp_key = key
        if comp_key not in FUEL_COMPOSITION or key not in CF_FUEL:
            known = sorted(set(FUEL_COMPOSITION) & set(CF_FUEL) | {"LFO"})
            raise ValueError(
                f"unknown fuel {kind!r}; known: {known}. For another fuel, "
                f"give 'fuel_overrides' with w_C, w_H, w_S, carbon_factor "
                f"and lhv in the case file."
            )
        comp = FUEL_COMPOSITION[comp_key]
        return cls(
            name=key,
            w_c=comp["C"],
            w_h=comp["H"],
            w_s=comp["S"],
            carbon_factor=CF_FUEL[key],
            lhv=LHV_FUEL[key],
        )

    # --- stoichiometry -----------------------------------------------------
    @property
    def n_c(self) -> float:
        """mol C per kg fuel."""
        return self.w_c / MW["C"]

    @property
    def n_h(self) -> float:
        """mol H per kg fuel."""
        return self.w_h / MW["H"]

    @property
    def n_s(self) -> float:
        """mol S per kg fuel."""
        return self.w_s / MW["S"]

    @property
    def n_o2_stoich(self) -> float:
        """mol O2 required per kg fuel for complete combustion. E4."""
        return self.n_c + self.n_h / 4.0 + self.n_s

    @property
    def afr_stoich(self) -> float:
        """Stoichiometric air-fuel ratio, kg air / kg fuel. E3."""
        n_o2 = self.n_o2_stoich
        n_n2 = n_o2 * AIR_N2 / AIR_O2
        return n_o2 * MW["O2"] + n_n2 * MW["N2"]

    @property
    def w_accounted(self) -> float:
        """Mass fraction of the fuel that this model tracks.

        Marine residual fuel also contains ash, oxygen, nitrogen and water,
        which are not followed. For HFO the unaccounted remainder is about 1 %
        of the fuel mass, i.e. roughly 0.02 % of the exhaust mass at lambda = 4,
        so the exhaust mass balance closes on the ACCOUNTED elements and the
        predicted exhaust mass is short of the measured value by
        (1 - w_accounted) * m_fuel. This is reported rather than hidden.
        """
        return self.w_c + self.w_h + self.w_s

    @property
    def stoichiometric_carbon_factor(self) -> float:
        """kg CO2 / kg fuel from the elemental analysis.

        Reported alongside the statutory C_F so any inconsistency between the
        assumed composition and the regulatory factor is visible rather than
        silent.
        """
        return self.n_c * MW["CO2"]


def _exhaust_moles(fuel: Fuel, lam: float, ambient: Ambient) -> dict[str, float]:
    """mol of each exhaust species per kg of fuel burned. E4."""
    if lam <= 1.0:
        raise ValueError("excess-air ratio must exceed 1 for lean combustion")
    n_o2_st = fuel.n_o2_stoich
    n_o2_air = lam * n_o2_st
    n_air_dry = n_o2_air / AIR_O2
    return {
        "CO2": fuel.n_c,
        "H2O": fuel.n_h / 2.0 + n_air_dry * ambient.water_per_dry_air,
        "SO2": fuel.n_s,
        "O2": (lam - 1.0) * n_o2_st,
        "N2": n_o2_air * AIR_N2 / AIR_O2,
    }


def exhaust_composition(
    fuel: Fuel, lam: float, ambient: Ambient | None = None
) -> dict[str, float]:
    """Wet exhaust mole fractions for excess-air ratio ``lam``. E4."""
    n = _exhaust_moles(fuel, lam, ambient or Ambient())
    total = sum(n.values())
    return {s: v / total for s, v in n.items()}


def exhaust_moles_per_kg_fuel(
    fuel: Fuel, lam: float, ambient: Ambient | None = None
) -> float:
    """Total mol of wet exhaust per kg of fuel burned. E4."""
    return sum(_exhaust_moles(fuel, lam, ambient or Ambient()).values())


def lambda_from_exhaust_flow(
    fuel: Fuel, m_exhaust: float, m_fuel: float,
    ambient: Ambient | None = None,
) -> float:
    """Back out the excess-air ratio from a measured exhaust mass flow. E3.

    Engine makers publish exhaust mass flow far more often than excess-air
    ratio, so this is usually how lambda is obtained. Mass balance on WET air:
        m_exhaust = m_fuel + m_air,dry (1 + omega)
    with omega the intake humidity ratio.
    """
    if m_exhaust <= m_fuel:
        raise ValueError("exhaust mass flow must exceed fuel mass flow")
    omega = (ambient or Ambient()).humidity_ratio
    afr_dry = (m_exhaust - m_fuel) / m_fuel / (1.0 + omega)
    return afr_dry / fuel.afr_stoich


@dataclass
class EngineOperatingPoint:
    """One engine load condition and the exhaust it produces."""

    shaft_power: float          # W
    m_fuel: float               # kg/s
    lam: float                  # excess-air ratio, -
    exhaust: GasStream
    fuel: Fuel
    ambient: Ambient = Ambient()

    @property
    def co2_statutory(self) -> float:
        """kg CO2/s by the statutory carbon factor. E2."""
        return self.fuel.carbon_factor * self.m_fuel

    @property
    def co2_stoichiometric(self) -> float:
        """kg CO2/s from the exhaust stream itself."""
        return self.exhaust.species_molar_flow("CO2") * MW["CO2"]


def engine_exhaust(
    fuel: Fuel,
    shaft_power: float,
    sfoc: float,
    *,
    lam: float | None = None,
    m_exhaust: float | None = None,
    T_exhaust: float,
    P_exhaust: float,
    ambient: Ambient | None = None,
) -> EngineOperatingPoint:
    """Build the exhaust stream for one engine operating point. E1-E4.

    Parameters
    ----------
    shaft_power : W
    sfoc : specific fuel oil consumption, kg/J (use units.to_si on 'g/kWh')
    lam : excess-air ratio; give this OR ``m_exhaust``
    m_exhaust : exhaust mass flow, kg/s; if given, lambda is derived (E3)
    T_exhaust, P_exhaust : K, Pa
    ambient : intake air; ISO 3046-1 reference conditions if omitted
    """
    if (lam is None) == (m_exhaust is None):
        raise ValueError("give exactly one of lam or m_exhaust")

    amb = ambient or Ambient()
    m_fuel = sfoc * shaft_power                                    # E1
    if lam is None:
        lam = lambda_from_exhaust_flow(fuel, m_exhaust, m_fuel, amb)  # E3

    y = exhaust_composition(fuel, lam, amb)                        # E4
    n_total = m_fuel * exhaust_moles_per_kg_fuel(fuel, lam, amb)

    return EngineOperatingPoint(
        shaft_power=shaft_power,
        m_fuel=m_fuel,
        lam=lam,
        exhaust=GasStream(n=n_total, y=y, T=T_exhaust, P=P_exhaust),
        fuel=fuel,
        ambient=amb,
    )


def measured_operating_point(
    fuel: Fuel,
    shaft_power: float,
    exhaust: GasStream,
    *,
    sfoc: float | None = None,
    ambient: Ambient | None = None,
) -> EngineOperatingPoint:
    """An operating point from a MEASURED exhaust analysis. E4b [0.6].

    The exhaust is taken as given. The fuel flow is ``sfoc * shaft_power``
    when an SFOC is known, and otherwise inferred from the exhaust CO2 and the
    fuel's carbon content, ``m_fuel = n_CO2 / n_C``; the excess-air ratio is
    then backed out of the exhaust O2, ``lambda = 1 + n_O2 / n_O2,st``.
    Shared by the engine map (0.5), the single-point ``engine`` section and
    the time-series evaluation (0.6).
    """
    if sfoc is not None:
        m_fuel = sfoc * shaft_power
    else:
        m_fuel = exhaust.species_molar_flow("CO2") / fuel.n_c
    n_o2_st = fuel.n_o2_stoich * m_fuel
    lam = 1.0 + exhaust.species_molar_flow("O2") / max(n_o2_st, 1e-30)
    return EngineOperatingPoint(
        shaft_power=shaft_power, m_fuel=m_fuel, lam=lam, exhaust=exhaust,
        fuel=fuel, ambient=ambient or Ambient(),
    )
