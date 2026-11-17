"""The packing interface."""

from __future__ import annotations

import abc
from dataclasses import dataclass, field


@dataclass
class PackingTransfer:
    """What a packing must return at one axial position.

    Attributes
    ----------
    a_e : effective interfacial area per unit packed volume, m2/m3
    k_g : gas-film coefficient, mol/(m2 s Pa)
    k_l : liquid-film coefficient, m/s
    h_t : gas-side heat-transfer coefficient, W/(m2 K)
    dp_dz : irrigated pressure gradient, Pa/m
    diagnostics : whatever the correlation wants to expose, e.g. Reynolds
        numbers, so that a validity check is possible at the call site
    """

    a_e: float
    k_g: float
    k_l: float
    h_t: float
    dp_dz: float
    diagnostics: dict = field(default_factory=dict)


@dataclass
class PackingGeometry:
    """Geometry every correlation needs. All SI.

    Only literature-published or user-supplied values belong here; vendor
    datasheet tables are not redistributed.
    """

    name: str = "generic random packing, 250 m2/m3"
    area_density: float = 250.0        # a_t, m2/m3
    void_fraction: float = 0.95
    nominal_size: float = 0.025        # d_p, m
    critical_surface_tension: float = 0.061   # sigma_c, N/m (ceramic ~0.061)
    dp_c1: float = 43.1                # Pa/m at F = 1 Pa^0.5   (E16)
    dp_c2: float = 1.8
    f_max: float = 2.8                 # F-factor at flood, Pa^0.5


class Packing(abc.ABC):
    """A packing's transfer and hydraulic behaviour."""

    kind: str = "abstract"

    def __init__(self, geometry: PackingGeometry | None = None):
        self.geometry = geometry or PackingGeometry()

    @abc.abstractmethod
    def transfer(
        self,
        *,
        u_g: float, u_l: float,
        rho_g: float, rho_l: float,
        mu_g: float, mu_l: float,
        d_g: float, d_l: float,
        sigma_l: float,
        cp_g_mass: float,
        lambda_g: float,
        T: float,
    ) -> PackingTransfer:
        """Return the transfer coefficients at the given local conditions.

        Parameters are local superficial velocities (m/s), phase densities
        (kg/m3), viscosities (Pa s), diffusivities of the transferring species
        in each phase (m2/s), liquid surface tension (N/m), gas mass heat
        capacity (J/kg/K), gas thermal conductivity (W/m/K) and temperature (K).
        """

    def f_factor(self, u_g: float, rho_g: float) -> float:
        """F = u_s sqrt(rho_g), Pa^0.5 (E17)."""
        return u_g * rho_g ** 0.5

    def flood_fraction(self, u_g: float, rho_g: float) -> float:
        return self.f_factor(u_g, rho_g) / self.geometry.f_max

    def __repr__(self) -> str:      # pragma: no cover - cosmetic
        return f"<{type(self).__name__} {self.geometry.name!r}>"
