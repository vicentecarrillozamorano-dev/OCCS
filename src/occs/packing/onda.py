"""Onda, Takeuchi & Okumoto (1968) mass-transfer correlations.

Source: Onda, Takeuchi and Okumoto, "Mass transfer coefficients between gas and
liquid phases in packed columns", *Journal of Chemical Engineering of Japan*
**1**(1), 56-62 (1968).

References
----------
E85  Wetted (effective) area:

         a_w / a_t = 1 - exp[ -1.45 (sigma_c/sigma_L)^0.75 Re_L^0.1
                              Fr_L^-0.05 We_L^0.2 ]

     with  Re_L = rho_L u_L / (a_t mu_L),  Fr_L = a_t u_L^2 / g,
           We_L = rho_L u_L^2 / (a_t sigma_L)

     and sigma_c the critical surface tension of the packing MATERIAL, not of
     the liquid -- a distinction that is easy to lose and changes the answer.

E86  Liquid film:

         k_L (rho_L / (mu_L g))^(1/3)
             = 0.0051 (rho_L u_L / (a_w mu_L))^(2/3) Sc_L^(-1/2) (a_t d_p)^0.4

     Note the liquid Reynolds number here uses the WETTED area a_w from E85,
     not the total area a_t. Using a_t is a common slip and inflates k_L.
     Stated accuracy about +/-20 %.

E87  Gas film:

         k_G R T / (a_t D_G)
             = C (rho_G u_G / (a_t mu_G))^0.7 Sc_G^(1/3) (a_t d_p)^(-2.0)

     with C = 5.23 for nominal packing size at or above 15 mm and C = 2.0 below
     it. Written this way k_G comes out directly in mol/(m2 s Pa). Stated
     accuracy about +/-30 %.

E88  Heat transfer by the Chilton-Colburn analogy from the gas film:

         h_T = k_G R T rho_G cp_G (Sc_G / Pr_G)^(2/3)

Validity
--------
These are RANDOM packing correlations. Applying them to structured packing is
an extrapolation and the model says so: :meth:`OndaPacking.transfer` records a
warning in its diagnostics whenever the geometry is flagged as structured, and
the Reynolds numbers are reported so the caller can check them.
"""

from __future__ import annotations

import math

from ..constants import R_GAS
from .base import Packing, PackingGeometry, PackingTransfer

_G = 9.80665

#: Critical surface tensions of common packing materials, N/m.
#: Source: the values tabulated with the Onda correlation.
CRITICAL_SURFACE_TENSION = {
    "ceramic": 0.061,
    "steel": 0.075,
    "carbon": 0.056,
    "glass": 0.073,
    "polyethylene": 0.033,
    "pvc": 0.040,
    "polypropylene": 0.033,
}


class OndaPacking(Packing):
    """Onda et al. (1968) correlations for random packing."""

    kind = "Onda et al. (1968), random packing"

    def __init__(
        self,
        geometry: PackingGeometry | None = None,
        *,
        structured: bool = False,
    ):
        super().__init__(geometry)
        self.structured = structured

    def transfer(self, *, u_g, u_l, rho_g, rho_l, mu_g, mu_l, d_g, d_l,
                 sigma_l, cp_g_mass, lambda_g, T) -> PackingTransfer:
        g = self.geometry
        a_t, d_p = g.area_density, g.nominal_size
        sigma_c = g.critical_surface_tension

        # --- E85: wetted area ------------------------------------------------
        re_l = rho_l * u_l / (a_t * mu_l)
        fr_l = a_t * u_l ** 2 / _G
        we_l = rho_l * u_l ** 2 / (a_t * sigma_l)
        if re_l <= 0.0 or fr_l <= 0.0 or we_l <= 0.0:
            raise ValueError("Onda correlation needs a positive liquid load")
        exponent = (
            -1.45
            * (sigma_c / sigma_l) ** 0.75
            * re_l ** 0.10
            * fr_l ** -0.05
            * we_l ** 0.20
        )
        a_w = a_t * (1.0 - math.exp(exponent))

        # --- E86: liquid film ------------------------------------------------
        sc_l = mu_l / (rho_l * d_l)
        re_lw = rho_l * u_l / (a_w * mu_l)          # NOTE: wetted area
        k_l = (
            0.0051
            * (mu_l * _G / rho_l) ** (1.0 / 3.0)
            * re_lw ** (2.0 / 3.0)
            * sc_l ** -0.5
            * (a_t * d_p) ** 0.4
        )

        # --- E87: gas film ---------------------------------------------------
        c_gas = 5.23 if d_p >= 0.015 else 2.0
        re_g = rho_g * u_g / (a_t * mu_g)
        sc_g = mu_g / (rho_g * d_g)
        k_g = (
            c_gas
            * (a_t * d_g / (R_GAS * T))
            * re_g ** 0.7
            * sc_g ** (1.0 / 3.0)
            * (a_t * d_p) ** -2.0
        )

        # --- E88: heat transfer, Chilton-Colburn ------------------------------
        pr_g = cp_g_mass * mu_g / lambda_g
        h_t = k_g * R_GAS * T * rho_g * cp_g_mass * (sc_g / pr_g) ** (2.0 / 3.0)

        f = self.f_factor(u_g, rho_g)
        diag = {
            "Re_L": re_l, "Re_L_wetted": re_lw, "Fr_L": fr_l, "We_L": we_l,
            "Re_G": re_g, "Sc_L": sc_l, "Sc_G": sc_g, "Pr_G": pr_g,
            "a_w_over_a_t": a_w / a_t,
            "C_gas": c_gas,
            "F_factor": f,
            "flood_fraction": f / g.f_max,
            "source": "Onda et al. (1968)",
        }
        if self.structured:
            diag["warning"] = (
                "Onda is a RANDOM packing correlation; this geometry is flagged "
                "structured, so a_w and k_L are extrapolations"
            )
        return PackingTransfer(
            a_e=a_w, k_g=k_g, k_l=k_l, h_t=h_t,
            dp_dz=g.dp_c1 * f ** g.dp_c2,
            diagnostics=diag,
        )
