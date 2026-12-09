"""Rate-based packed absorber: finite volumes, film transfer, reaction enhancement.

This is the primary engineering model the whole architecture was built for. It
replaces the lumped overall coefficient of release 0.1 with local film
resistances in series, a reaction-enhanced liquid film bounded by the
instantaneous-reaction ceiling, a closed water balance, and two coupled energy
balances -- so it predicts the temperature bulge and, unlike release 0.1, WHERE
it is.

Discretisation
--------------
N finite volumes, cell-centred, z measured upward from the bottom. Gas flows up
and enters at cell 0; liquid flows down and enters at cell N-1. Fluxes are
evaluated from cell-centred values, which is fully implicit first-order upwind
and exact for the convection-plus-source structure of a counter-current column.

Unknowns per cell: gas CO2 and H2O molar flows, liquid CO2 and H2O molar flows,
gas temperature and liquid temperature -- six, so 6N in total. Nitrogen, oxygen
and the amine are conserved and carried as constants, which removes six trivial
equations and their scaling problems.

References
----------
E90  Gas-phase component balance for cell j, species i:

         n^G_i,j - n^G_i,j-1 + N_i,j a_e A_c dz = 0

     with n^G_i,-1 the inlet. Gas loses what transfers.
E91  Liquid-phase component balance for cell j:

         n^L_i,j - n^L_i,j+1 - N_i,j a_e A_c dz = 0

     with n^L_i,N the inlet at the top, and n^L defined as the flow LEAVING cell
     j downward. Liquid gains what transfers.

     The discrete invariant that follows is exact and is the strongest available
     structural test (see §6 of docs/theory.md):

         n^G_i,j - n^L_i,j+1 = constant across every internal face

     i.e. the net upward transport of each species is the same everywhere, which
     is just steady state stated locally. It catches sign errors, off-by-one
     indexing and boundary-condition mistakes in one assertion.
E96  Overall CO2 transfer with resistances in series:

         1/K_G = 1/k_G + H_CO2 / (E k_L)
         N_CO2 = K_G ( p_CO2 - p*_CO2(alpha, T_L) )

     with H_CO2 the physical solubility in the SOLUTION (E64, via the N2O
     analogy with the Jiru et al. 2012 mixing rule) in Pa m3/mol, so that
     H/(E k_L) carries the same units as 1/k_G. Through 0.4 the code used the
     water value here while this docstring claimed the solution value; the
     difference is about 4 % at 30 wt% and 40 degC.
E97  Water transfer, gas-film controlled, with Raoult on the liquid:

         N_H2O = k_G,H2O ( p_H2O - x_H2O p_sat,H2O(T_L) )

     with x_H2O the TRUE water mole fraction from the speciation, corrected to
     the LOCAL water content of the liquid [0.5] (the table is built at the
     inlet solvent strength, and a column that evaporates or condenses water
     shifts it). The liquid-side resistance to water is negligible because
     water is the solvent. Closing this balance is the main thing release 0.1 could not do:
     it is what puts the temperature bulge in the right place.
E98  Gas energy balance, sensible interphase heat only:

         G cp_G (T_G,j - T_G,j-1) + h_T a_e A_c dz (T_G,j - T_L,j) = 0

E99  Liquid energy balance, with the heats released where they are released:

         L cp_L (T_L,j - T_L,j+1)
             = a_e A_c dz [ h_T (T_G,j - T_L,j)
                            + N_CO2 dH_abs + N_H2O dH_vap ]

     Transferred species are taken to arrive at the gas temperature and release
     their heat of absorption or condensation into the liquid, which is where
     the bulge comes from. The enthalpy reference is the global one of E5.
E100 Homotopy continuation. The interphase transfer -- mass fluxes and the
     sensible heat exchange -- is scaled by a multiplier ramped from 0 to 1,
     and the released heats follow the fluxes. At 0 the solution is exactly
     the inlet profile, which is an exact initial guess; [0.5: through 0.4
     the heats were scaled by the multiplier twice and the sensible exchange
     not at all, so the 0 end was not the inlet profile when the two inlet
     temperatures differed. The converged answer at 1 was unaffected.] each subsequent step starts from
     the previous solution. Without this the cold Newton solve on a stiff
     counter-current problem usually fails, and when it does fail it looks like
     a modelling error rather than an initialisation one.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np
from scipy.optimize import least_squares

from ..constants import MW, R_GAS
from ..conditioning import dhvap_h2o
from ..packing import LumpedPacking, Packing
from ..properties import gas, mea_speciation, vle
from ..properties.table import PropertyTable
from ..transport import DeCourseyEnhancement, EnhancementModel
from ..streams import GasStream, SolventStream, solvent_from_spec
from .base import CaptureResult, CaptureUnit

#: unknowns per cell, in solver order
NVAR = 6
IG_CO2, IG_H2O, IL_CO2, IL_H2O, IT_G, IT_L = range(NVAR)


@dataclass
class LiquidProperties:
    """Bulk liquid properties, as constants.

    These are INPUTS, not correlations. Loaded-MEA density, viscosity and
    surface tension correlations (Weiland-type) belong in release 0.4; inventing
    coefficients here would be worse than requiring the user to state them. The
    defaults are representative of 30 wt% MEA near 40 degC and are flagged as
    such in every result.
    """

    density: float = 1050.0        # kg/m3
    viscosity: float = 2.5e-3      # Pa s
    surface_tension: float = 0.055  # N/m
    cp_mass: float = 3700.0        # J/(kg K)
    d_amine_over_d_co2: float = 0.5  # D_MEA / D_CO2 in the liquid


@dataclass
class RateAbsorberSpec:
    """Geometry, solvent and sub-model choices for the rate-based column."""

    packed_height: float = 8.0
    diameter: float = 3.3
    n_cells: int = 20
    lean_loading: float = 0.20
    mea_mass_fraction: float = 0.30
    solvent_mass_flow: float = 28.0       # kg/s
    T_solvent_in: float = 313.15
    liquid: LiquidProperties = None
    packing: Packing = None
    enhancement: EnhancementModel = None
    vle_model: str | None = None
    include_water_transfer: bool = True
    isothermal: bool = False              # for the analytic limit (E90 test)
    homotopy_steps: tuple[float, ...] = (0.05, 0.2, 0.5, 0.8, 1.0)
    q_reboiler_specific: float | None = None
    max_nfev: int = 4000
    verify_table: bool = True             # report the E101 interpolation error

    def __post_init__(self) -> None:
        if self.liquid is None:
            self.liquid = LiquidProperties()
        if self.packing is None:
            self.packing = LumpedPacking()
        if self.enhancement is None:
            self.enhancement = DeCourseyEnhancement()
        if self.n_cells < 2:
            raise ValueError("need at least two cells")

    @property
    def area(self) -> float:
        return math.pi * self.diameter ** 2 / 4.0

    @property
    def dz(self) -> float:
        return self.packed_height / self.n_cells


@dataclass
class NodeState:
    """Everything the model knows at one cell, for profiles and diagnostics."""

    z: float
    T_g: float
    T_l: float
    p_co2: float
    p_co2_eq: float
    loading: float
    y_co2: float
    y_h2o: float
    x_h2o: float
    n_co2_flux: float
    n_h2o_flux: float
    enhancement: float
    hatta: float
    e_infinity: float
    regime: str
    k_g: float
    k_l: float
    a_e: float
    kg_overall: float
    free_amine: float
    # raw flows, kept so that the discrete invariant of E91 can be checked
    n_g_co2: float = 0.0
    n_g_h2o: float = 0.0
    n_l_co2: float = 0.0
    n_l_h2o: float = 0.0


class RateBasedAbsorber(CaptureUnit):
    """Counter-current rate-based packed absorber for aqueous MEA."""

    kind = "solvent absorber (rate-based, finite volume)"

    def __init__(self, spec: RateAbsorberSpec | None = None):
        self.spec = spec or RateAbsorberSpec()

    # ------------------------------------------------------------------ setup
    def _inlets(self, exhaust: GasStream):
        s = self.spec
        lean = solvent_from_spec(
            s.solvent_mass_flow, s.mea_mass_fraction, s.lean_loading,
            s.T_solvent_in, exhaust.P,
        )
        n_inert = sum(
            exhaust.species_molar_flow(sp)
            for sp in exhaust.y if sp not in ("CO2", "H2O")
        )
        return lean, n_inert

    # ------------------------------------------------- local flux evaluation
    def _local(self, ug_co2, ug_h2o, ul_co2, ul_h2o, t_g, t_l,
               *, n_inert, n_mea, P, lam, table, inert_frac=None,
               x_h2o_app_ref=None):
        """Fluxes and diagnostics at one cell. E96-E97."""
        s = self.spec
        lq = s.liquid

        n_gas = n_inert + ug_co2 + ug_h2o
        y_co2 = max(ug_co2, 1e-30) / n_gas
        y_h2o = max(ug_h2o, 0.0) / n_gas
        p_co2 = y_co2 * P
        p_h2o = y_h2o * P

        loading = max(ul_co2 / n_mea, 1e-4)
        n_liq = n_mea + ul_h2o + ul_co2
        x_h2o = max(ul_h2o, 0.0) / n_liq

        # --- liquid chemistry, from the tabulated speciation (E101) ----------
        a_clip = min(max(loading, 0.02), 0.58)
        p_co2_eq = table.p_co2_equilibrium(a_clip, t_l)
        x_h2o_true = table.water_mole_fraction(a_clip, t_l)
        if x_h2o_app_ref is not None:
            # the table is at the inlet solvent strength; scale to the local
            # apparent water content (first order in the water gained/lost)
            n_app = n_mea + ul_h2o + ul_co2
            x_app_ref = x_h2o_app_ref(loading)
            if x_app_ref > 0.0:
                x_h2o_true *= (max(ul_h2o, 0.0) / n_app) / x_app_ref
        free_mea_x = table.free_amine(a_clip, t_l)

        # molar density of the liquid, mol/m3, from the apparent composition
        m_avg = (
            n_mea * MW["MEA"] + ul_h2o * MW["H2O"] + ul_co2 * MW["CO2"]
        ) / n_liq
        c_liq = lq.density / m_avg
        c_amine_free = free_mea_x * c_liq          # mol/m3

        # --- transport properties ---------------------------------------------
        h_co2 = mea_speciation.henry_co2_solution(
            t_l, s.mea_mass_fraction)                         # Pa m3/mol (E64)
        d_co2_l = mea_speciation.diffusivity_co2_solution(
            t_l, viscosity_ratio=8.9e-4 / lq.viscosity
        )
        d_amine_l = d_co2_l * lq.d_amine_over_d_co2
        # inert gas at its real composition (O2 was lumped into N2 through 0.4,
        # putting rho_G about 1.5 % low)
        y_inert = max(1.0 - y_co2 - y_h2o, 1e-12)
        frac = inert_frac or {"N2": 1.0}
        y_mix = {"CO2": y_co2, "H2O": y_h2o,
                 **{sp: y_inert * f for sp, f in frac.items()}}
        d_co2_g = gas.diffusivity_in_mixture("CO2", y_mix, t_g, P)
        d_h2o_g = gas.diffusivity_in_mixture("H2O", y_mix, t_g, P)
        mu_g = gas.viscosity_gas(t_g)
        m_g = sum(yi * MW[sp] for sp, yi in y_mix.items())
        rho_g = P * m_g / (R_GAS * t_g)
        cp_g_mass = gas.cp_mol_mix(y_mix, t_g, strict=False) / m_g
        lambda_g = gas.thermal_conductivity_gas(t_g)

        u_g = n_gas * R_GAS * t_g / P / s.area
        u_l = (n_liq * m_avg / lq.density) / s.area

        tr = s.packing.transfer(
            u_g=u_g, u_l=u_l, rho_g=rho_g, rho_l=lq.density,
            mu_g=mu_g, mu_l=lq.viscosity, d_g=d_co2_g, d_l=d_co2_l,
            sigma_l=lq.surface_tension, cp_g_mass=cp_g_mass,
            lambda_g=lambda_g, T=t_g,
        )

        # --- enhancement (E92-E95) --------------------------------------------
        k2 = mea_speciation.k2_mea(t_l) / 1000.0        # m3/kmol/s -> m3/mol/s
        # [parche H2, V. Carrillo, dic. 2026] un modelo de mejora puede traer su
        # propio k2(T) (P1, docs/parche_H2.md); si no, se usa E66 como siempre.
        k2_patch = getattr(s.enhancement, "k2_of_T", lambda _t: None)(t_l)
        if k2_patch is not None:
            k2 = k2_patch
        c_co2_i = max(p_co2 / h_co2, 1e-12)
        enh = s.enhancement.evaluate(
            k2=k2, c_amine_free=max(c_amine_free, 1e-9), d_co2=d_co2_l,
            d_amine=d_amine_l, k_l=tr.k_l, c_co2_interface=c_co2_i,
        )

        # --- CO2 flux, resistances in series (E96) ----------------------------
        inv_kg = 1.0 / tr.k_g + h_co2 / (enh.e * tr.k_l)
        kg_overall = 1.0 / inv_kg
        n_co2 = lam * kg_overall * (p_co2 - p_co2_eq)

        # --- water flux (E97) -------------------------------------------------
        if s.include_water_transfer:
            k_g_h2o = tr.k_g * (d_h2o_g / d_co2_g) ** (2.0 / 3.0)
            # Raoult on the TRUE water mole fraction from the speciation, not
            # the apparent one: ionisation ties up water-equivalent species.
            p_h2o_eq = x_h2o_true * gas.psat_h2o(t_l, strict=False)
            n_h2o = lam * k_g_h2o * (p_h2o - p_h2o_eq)
        else:
            n_h2o = 0.0
            p_h2o_eq = 0.0

        dh_abs = table.dh_absorption(a_clip, t_l)
        return {
            "n_co2": n_co2, "n_h2o": n_h2o, "a_e": tr.a_e, "h_t": tr.h_t,
            "k_g": tr.k_g, "k_l": tr.k_l, "kg_overall": kg_overall,
            "dh_abs": dh_abs, "dh_vap": dhvap_h2o(t_l),
            "p_co2": p_co2, "p_co2_eq": p_co2_eq, "p_h2o": p_h2o,
            "p_h2o_eq": p_h2o_eq, "loading": loading, "y_co2": y_co2,
            "y_h2o": y_h2o, "x_h2o": x_h2o, "x_h2o_true": x_h2o_true,
            "enh": enh,
            "cp_g_mol": gas.cp_mol_mix(y_mix, t_g, strict=False),
            "n_gas": n_gas, "free_amine": c_amine_free,
            "dp_dz": tr.dp_dz, "packing": tr.diagnostics,
        }

    # ------------------------------------------------------------- residuals
    def _residuals(self, u: np.ndarray, *, exhaust, lean, n_inert, lam, scale,
                   table, inert_frac=None, x_h2o_app_ref=None):
        s = self.spec
        n = s.n_cells
        dz, area = s.dz, s.area
        n_mea = lean.n_mea
        P = exhaust.P
        v = (u * scale).reshape(n, NVAR)

        g_co2_in = exhaust.species_molar_flow("CO2")
        g_h2o_in = exhaust.species_molar_flow("H2O")
        l_co2_in = lean.n_co2
        l_h2o_in = lean.n_h2o

        res = np.empty(n * NVAR)
        for j in range(n):
            gc, gh, lc, lh, tg, tl = v[j]
            loc = self._local(gc, gh, lc, lh, tg, tl,
                              n_inert=n_inert, n_mea=n_mea, P=P, lam=lam,
                              table=table, inert_frac=inert_frac,
                              x_h2o_app_ref=x_h2o_app_ref)
            src = loc["a_e"] * area * dz
            fc = loc["n_co2"] * src
            fh = loc["n_h2o"] * src

            gc_up = v[j - 1][IG_CO2] if j > 0 else g_co2_in
            gh_up = v[j - 1][IG_H2O] if j > 0 else g_h2o_in
            lc_dn = v[j + 1][IL_CO2] if j < n - 1 else l_co2_in
            lh_dn = v[j + 1][IL_H2O] if j < n - 1 else l_h2o_in
            tg_up = v[j - 1][IT_G] if j > 0 else exhaust.T
            tl_dn = v[j + 1][IT_L] if j < n - 1 else s.T_solvent_in

            k = j * NVAR
            res[k + IG_CO2] = (gc - gc_up + fc) / scale[k + IG_CO2]      # E90
            res[k + IG_H2O] = (gh - gh_up + fh) / scale[k + IG_H2O]      # E90
            res[k + IL_CO2] = (lc - lc_dn - fc) / scale[k + IL_CO2]      # E91
            res[k + IL_H2O] = (lh - lh_dn - fh) / scale[k + IL_H2O]      # E91

            if s.isothermal:
                res[k + IT_G] = (tg - exhaust.T) / scale[k + IT_G]
                res[k + IT_L] = (tl - s.T_solvent_in) / scale[k + IT_L]
                continue

            # E100: the fluxes fc, fh already carry lam; the sensible
            # exchange is ramped here so that lam = 0 is the inlet profile
            q_sens = lam * loc["h_t"] * src * (tg - tl)
            g_cp = loc["n_gas"] * loc["cp_g_mol"]
            res[k + IT_G] = (
                g_cp * (tg - tg_up) + q_sens
            ) / (g_cp * scale[k + IT_G])                                 # E98
            l_cp = lean.mass_flow * s.liquid.cp_mass
            heat = q_sens + fc * loc["dh_abs"] + fh * loc["dh_vap"]
            res[k + IT_L] = (
                l_cp * (tl - tl_dn) - heat
            ) / (l_cp * scale[k + IT_L])                                 # E99
        return res

    # ------------------------------------------------------------------ solve
    def table_for(self, exhaust_T: float) -> PropertyTable:
        """The property table this spec needs (E101)."""
        s = self.spec
        return PropertyTable.build(
            s.mea_mass_fraction,
            T_range=(min(300.0, s.T_solvent_in - 5.0),
                     max(365.0, exhaust_T + 25.0)),
            model=s.vle_model,
        )

    def solve(self, exhaust: GasStream, *,
              table: PropertyTable | None = None,
              warm_start: np.ndarray | None = None) -> CaptureResult:
        """Solve the column for one exhaust.

        ``table`` may be passed to reuse one property table across many solves
        of the same solvent (the load-profile evaluator does this); it is
        checked for compatibility rather than trusted.

        ``warm_start`` is the ``detail["solution"]`` array of a previous
        result on the same grid. It is tried at full transfer (lambda = 1)
        first, and the full homotopy of E100 is the fallback, so a bad warm
        start can cost time but never change the answer.
        """
        s = self.spec
        n = s.n_cells
        lean, n_inert = self._inlets(exhaust)

        # Tabulate the liquid properties once (E101). Built per solve unless
        # supplied, and a supplied table must match the solvent and model.
        if table is None:
            table = self.table_for(exhaust.T)
        elif (abs(table.mea_mass_fraction - s.mea_mass_fraction) > 1e-12
              or table.model != s.vle_model):
            raise ValueError("supplied property table is for another solvent "
                             "or VLE model")

        inert_frac = {
            sp: exhaust.species_molar_flow(sp) / n_inert
            for sp in exhaust.y if sp not in ("CO2", "H2O")
            and exhaust.y[sp] > 0.0
        }

        def x_h2o_app_ref(loading: float) -> float:
            """Apparent water mole fraction of the INLET-strength solvent."""
            a_tot, c_tot = mea_speciation.apparent_mole_fractions(
                s.mea_mass_fraction, max(loading, 1e-6))
            return 1.0 - a_tot - c_tot

        g_co2_in = exhaust.species_molar_flow("CO2")
        g_h2o_in = exhaust.species_molar_flow("H2O")
        if g_co2_in <= 0.0:
            raise ValueError("exhaust contains no CO2")

        # scaling: every unknown is O(1) after division (docs/theory.md §1.4)
        # liquid CO2 is scaled by the larger of what it carries in and what
        # it can pick up: with fresh solvent (lean loading 0) lean.n_co2 is
        # zero, and through 0.4 the 1e-12 floor made that column unsolvable
        cell_scale = np.array([
            max(g_co2_in, 1e-12), max(g_h2o_in, 1e-12),
            max(lean.n_co2, g_co2_in, 1e-12), max(lean.n_h2o, 1e-12),
            exhaust.T, s.T_solvent_in,
        ])
        scale = np.tile(cell_scale, n)

        # homotopy: lam = 0 gives exactly the inlet profile (E100)
        v = np.empty((n, NVAR))
        v[:, IG_CO2] = g_co2_in
        v[:, IG_H2O] = g_h2o_in
        v[:, IL_CO2] = lean.n_co2
        v[:, IL_H2O] = lean.n_h2o
        v[:, IT_G] = exhaust.T
        v[:, IT_L] = s.T_solvent_in
        u = v.reshape(-1) / scale

        sparsity = np.zeros((n * NVAR, n * NVAR))
        for j in range(n):
            for jj in (j - 1, j, j + 1):
                if 0 <= jj < n:
                    sparsity[
                        j * NVAR:(j + 1) * NVAR, jj * NVAR:(jj + 1) * NVAR
                    ] = 1.0

        kw = dict(exhaust=exhaust, lean=lean, n_inert=n_inert, scale=scale,
                  table=table, inert_frac=inert_frac,
                  x_h2o_app_ref=x_h2o_app_ref)

        def safe_residuals(uu, **k):
            """Residuals, or +inf where a trial state is unphysical.

            [0.8] A line-search trial can step to a temperature at which a
            property correlation is undefined (the Henry mixing rule takes a
            log); that must reject the step, not abort the solve. Found on
            the constant-excess-air tug case at 25 % load."""
            try:
                with np.errstate(invalid="ignore", over="ignore",
                                 divide="ignore"):
                    return self._residuals(uu, **k)
            except (ValueError, OverflowError, ZeroDivisionError, FloatingPointError):
                return np.full(uu.size, np.inf)

        def newton(lam, u_start, max_iter=40):
            """Damped Newton with a coloured finite-difference Jacobian.

            Release 0.5. The residual is block-tridiagonal in cells, so the
            columns of cells c, c+3, c+6, ... never share a row and can be
            perturbed together: 18 residual evaluations per Jacobian whatever
            the number of cells. On the tall near-pinch columns the load-
            profile evaluator produces, trust-region least squares needed
            200-700 iterations from a good warm start; Newton needs 3-6.
            """
            fkw = dict(kw, lam=lam)
            uu = u_start.copy()
            f = self._residuals(uu, **fkw)
            nev = 1
            m = uu.size
            groups = [
                [c * NVAR + k for c in range(n) if c % 3 == g]
                for g in range(3) for k in range(NVAR)
            ]
            for _ in range(max_iter):
                if not np.all(np.isfinite(f)):
                    return uu, f, nev, False
                if np.max(np.abs(f)) < 1e-10:
                    return uu, f, nev, True
                J = np.zeros((m, m))
                for cols in groups:
                    h = 1e-7 * np.maximum(1.0, np.abs(uu[cols]))
                    up = uu.copy()
                    up[cols] += h
                    df = self._residuals(up, **fkw) - f
                    nev += 1
                    for c, hc in zip(cols, h):
                        cell = c // NVAR
                        rows = slice(max(cell - 1, 0) * NVAR,
                                     min(cell + 2, n) * NVAR)
                        J[rows, c] = df[rows] / hc
                try:
                    du = np.linalg.solve(J, -f)
                except np.linalg.LinAlgError:
                    return uu, f, nev, False
                norm0 = np.linalg.norm(f)
                step = 1.0
                for _ls in range(25):
                    trial = uu + step * du
                    ft = safe_residuals(trial, **fkw)
                    nev += 1
                    if np.all(np.isfinite(ft)) and np.linalg.norm(ft) < norm0:
                        break
                    step *= 0.5
                else:
                    return uu, f, nev, False
                uu, f = trial, ft
            return uu, f, nev, np.max(np.abs(f)) < 1e-6

        def run(lams, u_start, allow_trf=True):
            steps = []
            uu = u_start
            for lam in lams:
                u_n, f_n, nev, ok = newton(lam, uu)
                method = "newton"
                if not ok and not allow_trf:
                    # [0.8] a failed warm start goes back to the cold
                    # homotopy (Newton, seconds) before the least-squares
                    # fallback (minutes on 64-cell columns)
                    steps.append({"lambda": lam, "residual": float("inf"),
                                  "nfev": nev, "method": "newton failed"})
                    return uu, steps
                if not ok:
                    # fallback: the trust-region least squares of 0.3-0.4
                    def finite_residuals(uu_, **k):
                        f_ = safe_residuals(uu_, **k)
                        return np.where(np.isfinite(f_), f_, 1e10)

                    sol = least_squares(
                        finite_residuals, uu, method="trf",
                        jac_sparsity=sparsity, x_scale="jac",
                        xtol=1e-10, ftol=1e-10, gtol=1e-10,
                        max_nfev=s.max_nfev, kwargs=dict(kw, lam=lam),
                    )
                    u_n, f_n, nev = sol.x, sol.fun, nev + int(sol.nfev)
                    method = "newton failed; trf"
                uu = u_n
                steps.append({"lambda": lam, "residual": float(
                    np.max(np.abs(f_n))), "nfev": nev, "method": method})
            return uu, steps

        info: list = []
        if warm_start is not None and warm_start.shape == u.shape:
            u_w, info = run((1.0,), warm_start / scale, allow_trf=False)
            if np.isfinite(info[-1]["residual"]) and info[-1]["residual"] <= 1e-6:
                u = u_w
            else:
                info = [dict(i, warm_start_rejected=True) for i in info]
                u, more = run(s.homotopy_steps, u)
                info += more
        else:
            u, info = run(s.homotopy_steps, u)
        worst = info[-1]["residual"]
        if not np.isfinite(worst) or worst > 1e-6:
            raise RuntimeError(
                f"rate-based absorber did not converge: worst scaled residual "
                f"{worst:.2e} after homotopy {s.homotopy_steps}. Try more "
                f"cells, more homotopy steps, or a lower capture duty."
            )

        x = u * scale
        vv = x.reshape(n, NVAR)
        for j in range(n):
            a_j = vv[j][IL_CO2] / lean.n_mea
            if not table.contains(min(max(a_j, 0.02), 0.58), vv[j][IT_L]):
                raise RuntimeError(
                    f"converged profile leaves the property table at cell {j} "
                    f"(T_L = {vv[j][IT_L]:.1f} K); the answer would rest on "
                    f"clamped properties. Widen the table's T range."
                )
        return self._assemble(x, exhaust, lean, n_inert, info, table,
                              inert_frac, x_h2o_app_ref)

    # --------------------------------------------------------------- assemble
    def _assemble(self, x, exhaust, lean, n_inert, info, table,
                  inert_frac=None, x_h2o_app_ref=None) -> CaptureResult:
        s = self.spec
        n = s.n_cells
        v = x.reshape(n, NVAR)
        P = exhaust.P
        nodes: list[NodeState] = []
        dp_total = 0.0
        for j in range(n):
            gc, gh, lc, lh, tg, tl = v[j]
            loc = self._local(gc, gh, lc, lh, tg, tl, n_inert=n_inert,
                              n_mea=lean.n_mea, P=P, lam=1.0, table=table,
                              inert_frac=inert_frac,
                              x_h2o_app_ref=x_h2o_app_ref)
            dp_total += loc["dp_dz"] * s.dz
            nodes.append(NodeState(
                z=(j + 0.5) * s.dz, T_g=tg, T_l=tl,
                p_co2=loc["p_co2"], p_co2_eq=loc["p_co2_eq"],
                loading=loc["loading"], y_co2=loc["y_co2"],
                y_h2o=loc["y_h2o"], x_h2o=loc["x_h2o"],
                n_co2_flux=loc["n_co2"], n_h2o_flux=loc["n_h2o"],
                enhancement=loc["enh"].e, hatta=loc["enh"].hatta,
                e_infinity=loc["enh"].e_infinity, regime=loc["enh"].regime,
                k_g=loc["k_g"], k_l=loc["k_l"], a_e=loc["a_e"],
                kg_overall=loc["kg_overall"], free_amine=loc["free_amine"],
                n_g_co2=gc, n_g_h2o=gh, n_l_co2=lc, n_l_h2o=lh,
            ))

        g_co2_in = exhaust.species_molar_flow("CO2")
        g_co2_out = v[-1][IG_CO2]
        g_h2o_out = v[-1][IG_H2O]
        n_cap = g_co2_in - g_co2_out
        rich_loading = v[0][IL_CO2] / lean.n_mea
        t_l_out = v[0][IT_L]

        n_gas_out = n_inert + g_co2_out + g_h2o_out
        y_out = {
            **{sp: exhaust.species_molar_flow(sp) / n_gas_out
               for sp in exhaust.y if sp not in ("CO2", "H2O")},
            "CO2": g_co2_out / n_gas_out,
            "H2O": g_h2o_out / n_gas_out,
        }
        tot = sum(y_out.values())
        treated = GasStream(
            n=n_gas_out, y={k: val / tot for k, val in y_out.items()},
            T=v[-1][IT_G], P=P - dp_total,
        )

        i_bulge = int(np.argmax([nd.T_l for nd in nodes]))
        bulge = nodes[i_bulge]
        m_cap = n_cap * MW["CO2"]
        q_reb = (
            0.0 if s.q_reboiler_specific is None
            else s.q_reboiler_specific * m_cap
        )
        # positive = water leaves the gas (condenses into the solvent)
        water_transfer = exhaust.species_molar_flow("H2O") - g_h2o_out
        dh_abs_mean = vle.dh_absorption(
            0.5 * (s.lean_loading + rich_loading), t_l_out,
            s.mea_mass_fraction, model=s.vle_model,
        )
        # Heat the solvent carries out of the (adiabatic) column. Through 0.4
        # the reported cooling duty was n_cap dH_abs + max(water, 0) dH_vap,
        # which dropped evaporative cooling and the heat the gas carries away
        # and came out 1.9x the solvent's actual gain. As in the screening
        # absorber, with a regeneration loop this heat is rejected by the
        # loop's lean cooler (E76), so the absorber itself books none.
        heat_to_solvent = (
            lean.mass_flow * s.liquid.cp_mass * (t_l_out - s.T_solvent_in)
        )
        q_cool = 0.0 if s.q_reboiler_specific is None else heat_to_solvent

        res = CaptureResult(
            treated_gas=treated,
            co2_captured=m_cap,
            co2_product_purity=float("nan"),
            co2_product_pressure=float("nan"),
            thermal_duty=q_reb,
            cooling_duty=q_cool,
            gas_side_dP=dp_total,
            footprint=s.area * 1.6,
            height=s.packed_height + 4.0,
            dry_mass=s.area * (s.packed_height + 4.0) * 120.0,
            detail={
                "co2_in_mass": g_co2_in * MW["CO2"],
                "n_cells": n,
                "packed_height": s.packed_height,
                "diameter": s.diameter,
                "alpha_lean": s.lean_loading,
                "alpha_rich": rich_loading,
                "T_liquid_out": t_l_out,
                "dT_liquid": t_l_out - s.T_solvent_in,
                "heat_to_solvent": heat_to_solvent,
                "bulge_cell": i_bulge,
                "bulge_temperature": bulge.T_l,
                "bulge_position": bulge.z,
                "bulge_position_fraction": bulge.z / s.packed_height,
                "water_transferred": water_transfer,
                "water_transferred_mass": water_transfer * MW["H2O"],
                "dh_absorption_mean": dh_abs_mean,
                "solvent_mass_flow": s.solvent_mass_flow,
                "n_mea": lean.n_mea,
                "enhancement_min": min(nd.enhancement for nd in nodes),
                "enhancement_max": max(nd.enhancement for nd in nodes),
                "hatta_min": min(nd.hatta for nd in nodes),
                "hatta_max": max(nd.hatta for nd in nodes),
                "e_infinity_min": min(nd.e_infinity for nd in nodes),
                "regimes": sorted({nd.regime for nd in nodes}),
                "kg_overall_mean": float(
                    np.mean([nd.kg_overall for nd in nodes])),
                "a_e_mean": float(np.mean([nd.a_e for nd in nodes])),
                "packing": s.packing.kind,
                "enhancement_model": s.enhancement.kind,
                "homotopy": info,
                "solution": x.copy(),
                "property_table": (table.verify(n=25) if s.verify_table
                                   else {"verified": False}),
                "inlet": {
                    "g_co2": exhaust.species_molar_flow("CO2"),
                    "g_h2o": exhaust.species_molar_flow("H2O"),
                    "l_co2": lean.n_co2,
                    "l_h2o": lean.n_h2o,
                },
                "nodes": nodes,
            },
            provisional=[
                f"Packing: {s.packing.kind}. "
                f"Enhancement: {s.enhancement.kind}.",
                "Liquid density, viscosity and surface tension are CONSTANT "
                "inputs, not correlations of temperature and loading "
                "(Weiland-type correlations are not yet implemented).",
                "The interfacial CO2 concentration used in E_infinity is "
                "approximated by p_CO2/H from the bulk gas, not solved "
                "simultaneously with the flux.",
                "Isothermal liquid heat capacity; no heat loss to surroundings; "
                "no axial dispersion; no liquid maldistribution.",
                f"VLE model: {vle.model_info(s.vle_model)['model']}, "
                f"calibrated against "
                f"{vle.model_info(s.vle_model).get('calibration_target', 'n/a')}"
                f" -- a MODEL, not experimental data. See "
                f"validation/datasets.md D1.",
            ],
        )
        if not any(nd.regime.startswith("fast pseudo") for nd in nodes):
            res.warn(
                "no cell is in the clean fast pseudo-first-order regime; the "
                f"regimes present are {res.detail['regimes']}. A "
                "pseudo-first-order enhancement model would misreport the flux "
                "here, which is why the E_infinity-bounded form is the default."
            )
        # tested on the cell index: with n_cells <= 10 the bottom cell's
        # centre is at 5 % or more, so a fraction test could never fire
        if i_bulge == 0:
            res.warn(
                "the temperature bulge sits in the bottom cell of the packing, "
                "which usually means the solvent circulation is high relative "
                "to the gas; check L/G"
            )
        return res
