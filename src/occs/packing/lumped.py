"""Packing with directly specified coefficients.

No correlation and no invented data: the caller supplies k_G*a, k_L*a and the
effective area. Two reasons this exists rather than being a placeholder.

First, it lets the rate-based model of release 0.3 be compared against the
transfer-unit model of release 0.1 on equal terms -- the same lumped K_G*a, so
any difference is the axial resolution, the temperature bulge and the water
balance, not a change of correlation.

Second, it means the rate-based solver can be verified against its analytic
limit (E90) without a correlation in the way.
"""

from __future__ import annotations

from dataclasses import dataclass

from .base import Packing, PackingGeometry, PackingTransfer


@dataclass
class LumpedCoefficients:
    """Volumetric coefficients, as a correlation would have produced them.

    IMPORTANT: ``kga`` is the **gas-film** product k_G * a_e, NOT the overall
    K_G * a_e. The rate-based column combines it in series with the liquid film
    (E96), so the overall coefficient it ends up using is smaller -- often by a
    factor of two or more, because for CO2 in MEA the liquid film usually
    dominates. Mistaking one for the other is easy: it produced a wrong
    reference value in the analytic verification test before the test caught it.

    To make the gas film controlling on purpose -- which is what the analytic
    limit of E90 needs -- set ``kla`` very large so that H/(E k_L) vanishes.
    """

    kga: float = 5.0e-4        # mol/(m3 s Pa), GAS FILM
    kla: float = 0.05          # 1/s  (k_L * a_e, with k_L in m/s), LIQUID FILM
    a_e: float = 200.0         # m2/m3
    h_ta: float = 3.0e3        # W/(m3 K)


class LumpedPacking(Packing):
    """Constant, user-supplied transfer coefficients."""

    kind = "lumped (user-specified coefficients)"

    def __init__(
        self,
        coefficients: LumpedCoefficients | None = None,
        geometry: PackingGeometry | None = None,
    ):
        super().__init__(geometry)
        self.c = coefficients or LumpedCoefficients()

    def transfer(self, *, u_g, u_l, rho_g, rho_l, mu_g, mu_l, d_g, d_l,
                 sigma_l, cp_g_mass, lambda_g, T) -> PackingTransfer:
        c = self.c
        g = self.geometry
        f = self.f_factor(u_g, rho_g)
        return PackingTransfer(
            a_e=c.a_e,
            k_g=c.kga / c.a_e,
            k_l=c.kla / c.a_e,
            h_t=c.h_ta / c.a_e,
            dp_dz=g.dp_c1 * f ** g.dp_c2,
            diagnostics={"F_factor": f, "flood_fraction": f / g.f_max,
                         "source": "lumped, specified"},
        )
