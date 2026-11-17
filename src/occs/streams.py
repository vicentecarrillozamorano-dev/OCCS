"""Stream objects and the global enthalpy reference.

The enthalpy reference is fixed ONCE, here, for the whole package
(docs/theory.md E5). Getting this wrong -- in particular including water's
latent heat inconsistently between phases -- shifts a predicted absorber
temperature bulge by several kelvin, so it is defined in one place and tested.

Reference state: every species as an ideal gas at T_REF = 298.15 K.
Liquid water therefore carries -DHVAP_H2O(T_REF).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .constants import MW, R_GAS


@dataclass
class GasStream:
    """An ideal-gas stream on a molar basis. All quantities SI.

    Attributes
    ----------
    n : total molar flow, mol/s
    y : mole fractions, keyed by species; must sum to 1
    T : temperature, K
    P : absolute pressure, Pa
    """

    n: float
    y: dict[str, float]
    T: float
    P: float

    def __post_init__(self) -> None:
        total = sum(self.y.values())
        if not (0.999 <= total <= 1.001):
            raise ValueError(f"gas mole fractions sum to {total:.6f}, not 1")
        if self.n < 0:
            raise ValueError("molar flow must be non-negative")

    # --- derived quantities ------------------------------------------------
    @property
    def molar_mass(self) -> float:
        """Mixture molar mass, kg/mol."""
        return sum(self.y[s] * MW[s] for s in self.y)

    @property
    def mass_flow(self) -> float:
        """kg/s."""
        return self.n * self.molar_mass

    @property
    def density(self) -> float:
        """Ideal-gas mass density, kg/m3 (E6)."""
        return self.P * self.molar_mass / (R_GAS * self.T)

    @property
    def volumetric_flow(self) -> float:
        """Actual m3/s at stream T, P."""
        return self.n * R_GAS * self.T / self.P

    def partial_pressure(self, species: str) -> float:
        """Pa."""
        return self.y.get(species, 0.0) * self.P

    def species_molar_flow(self, species: str) -> float:
        """mol/s."""
        return self.n * self.y.get(species, 0.0)

    def with_(self, **kw) -> "GasStream":
        """Return a copy with fields replaced."""
        return GasStream(
            n=kw.get("n", self.n),
            y=kw.get("y", dict(self.y)),
            T=kw.get("T", self.T),
            P=kw.get("P", self.P),
        )


@dataclass
class SolventStream:
    """Aqueous MEA stream, described on the basis the amine literature uses.

    CO2 content is carried as a *loading*, mol CO2 per mol MEA, because that
    is the variable every MEA correlation and every pilot dataset reports.

    Attributes
    ----------
    n_mea : MEA molar flow, mol/s (amine is conserved through the loop)
    n_h2o : water molar flow, mol/s
    loading : alpha, mol CO2 / mol MEA
    T : K
    P : Pa
    """

    n_mea: float
    n_h2o: float
    loading: float
    T: float
    P: float

    @property
    def n_co2(self) -> float:
        """mol/s of CO2 held in the liquid, chemically bound plus free."""
        return self.n_mea * self.loading

    @property
    def n_total(self) -> float:
        """Total apparent molar flow, mol/s."""
        return self.n_mea + self.n_h2o + self.n_co2

    @property
    def mass_flow(self) -> float:
        """kg/s."""
        return (
            self.n_mea * MW["MEA"]
            + self.n_h2o * MW["H2O"]
            + self.n_co2 * MW["CO2"]
        )

    @property
    def mea_mass_fraction(self) -> float:
        """MEA mass fraction on a CO2-free basis, the convention used when a
        solvent is described as '30 wt% MEA'."""
        m_mea = self.n_mea * MW["MEA"]
        m_h2o = self.n_h2o * MW["H2O"]
        return m_mea / (m_mea + m_h2o)

    @property
    def x_co2(self) -> float:
        """Apparent CO2 mole fraction in the liquid.

        Needed because the Kremser/Colburn algebra (E12) is written in mole
        fractions, not loadings.
        """
        return self.n_co2 / self.n_total

    @property
    def x_mea_free_basis(self) -> float:
        """Apparent MEA mole fraction (all amine, reacted or not)."""
        return self.n_mea / self.n_total

    def with_(self, **kw) -> "SolventStream":
        return SolventStream(
            n_mea=kw.get("n_mea", self.n_mea),
            n_h2o=kw.get("n_h2o", self.n_h2o),
            loading=kw.get("loading", self.loading),
            T=kw.get("T", self.T),
            P=kw.get("P", self.P),
        )


def solvent_from_spec(
    mass_flow: float, mea_mass_fraction: float, loading: float, T: float, P: float
) -> SolventStream:
    """Build a :class:`SolventStream` from the way solvents are specified in
    practice: total mass flow, wt% MEA on a CO2-free basis, and loading.

    docs/theory.md E10.
    """
    if not 0.0 < mea_mass_fraction < 1.0:
        raise ValueError("mea_mass_fraction must lie in (0, 1)")
    if loading < 0.0:
        raise ValueError("loading must be non-negative")
    # Per mol of MEA: MW_MEA kg amine, and water such that the CO2-free mass
    # fraction is met, plus loading*MW_CO2 kg of absorbed CO2.
    w = mea_mass_fraction
    m_h2o_per_mea = MW["MEA"] * (1.0 - w) / w             # kg water per mol MEA
    m_per_mea = MW["MEA"] + m_h2o_per_mea + loading * MW["CO2"]
    n_mea = mass_flow / m_per_mea
    n_h2o = n_mea * m_h2o_per_mea / MW["H2O"]
    return SolventStream(n_mea=n_mea, n_h2o=n_h2o, loading=loading, T=T, P=P)
