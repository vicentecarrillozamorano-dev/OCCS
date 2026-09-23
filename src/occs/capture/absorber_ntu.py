"""Screening solvent absorber: transfer-unit sizing with a pinch check.

Level 1 of the model hierarchy. This is NOT a rate-based model -- it lumps all
transfer resistance into a single overall coefficient K_G*a and assumes a
straight equilibrium line between the lean and rich states. Its job is to give
defensible first-pass dimensions, to expose the marine pressure-drop conflict,
and to provide an independent reference against which the rate-based model of
release 0.3 is checked.

Why transfer units rather than an 'empirical capture-height relationship': no
general empirical height correlation exists, whereas HTU-NTU is dimensionally
sound, has an exact analytic solution in this limit (which makes it a
verification case for the rate-based model), and degrades gracefully.

References
----------
E10  Solvent specification from mass flow, wt% MEA and loading
     (streams.solvent_from_spec).
E11  Minimum solvent circulation from the equilibrium pinch. The richest
     loading attainable is the one in equilibrium with the inlet CO2 partial
     pressure at the liquid outlet temperature:
         alpha_pinch = alpha_eq(p_CO2,in, T_L,out)
         alpha_rich  = alpha_lean + f_approach * (alpha_pinch - alpha_lean)
     and then, from the CO2 balance over the column,
         n_MEA = n_CO2,captured / (alpha_rich - alpha_lean)
     The plain n_MEA formula without this check can return a circulation rate
     below the thermodynamic minimum, which then fails as an apparently
     numerical problem in the rate-based model.
E12  Number of overall gas-phase transfer units, from the log-mean driving
     force. With straight operating and equilibrium lines,

         dy_1     = y_in  - y*(alpha_rich, T_L,out)      (column bottom)
         dy_2     = y_out - y*(alpha_lean, T_L,in)        (column top)
         dy_lm    = (dy_1 - dy_2) / ln(dy_1 / dy_2)
         N_OG     = (y_in - y_out) / dy_lm

     This is the general form and is what the code uses. The more familiar
     Colburn expression,

         A     = L / (m G)
         N_OG  = 1/(1 - 1/A) * ln[ ((y_in - m x_in)/(y_out - m x_in))
                                   (1 - 1/A) + 1/A ]

     is algebraically identical ONLY when the equilibrium line passes through
     the origin, y* = m x. For CO2 over loaded MEA it does not: the lean
     solvent already exerts a finite back-pressure, so the secant between the
     lean and rich states is affine, y* = m x + b, and using the Colburn form
     with that secant's slope wrongly reports a thermodynamic pinch. The
     equivalence in the y* = m x limit is asserted in
     tests/test_absorber.py::test_logmean_matches_colburn_for_linear_equilibrium,
     which is the analytic verification case for this module.
     References: Colburn (1939); the equivalent stage form is Kremser (1930).
     A = L/(m G) is still computed and reported as a diagnostic, because
     A <= 1 means no finite height can reach the target.
E12c [0.6] Integrated N_OG for CURVED operating and equilibrium lines. The
     log-mean form E12 is exact only when both lines are straight; over MEA
     neither is (the equilibrium is strongly curved in loading and the liquid
     heats up along the column). On a solute-free basis, with G' the inert gas
     flow and Y = y/(1-y), the CO2 balance on a slice gives exactly
         G' dY = K_G a P (y - y*) A_c dz
     so that
         Z = H'_OG N'_OG,  H'_OG = G'_m/(K_G a P),
         N'_OG = integral_{y_out}^{y_in} dy / [(1-y)^2 (y - y*(alpha(y), T(alpha)))]
     with the operating line from the CO2 balance between the top and any
     section,  alpha(y) = alpha_lean + (G'/n_MEA)(Y - Y_out),  and the liquid
     temperature linear in the absorbed CO2 (the adiabatic E15 profile),
         T(alpha) = T_L,in + (T_L,out - T_L,in)(alpha - alpha_lean)/(alpha_rich - alpha_lean).
     It reduces to E12 in the dilute, straight-line limit (asserted in a
     test) and, unlike E12, detects an INTERNAL pinch -- a curved equilibrium
     line can touch the operating line between two positive ends. Selected by
     AbsorberSpec.ntu_method = "integral" (default from 0.6) or "logmean".
E12b Absorption factor, reported as a diagnostic: A = L / (m G) with m the
     secant slope of the equilibrium line between the lean and rich states.
     A > 1 is the Kremser feasibility criterion and applies only to an
     equilibrium line through the origin, so it is NOT enforced here; see the
     comment at the call site.
E13  Height of an overall gas-phase transfer unit:
         H_OG = G_m / (K_G a P)
     with G_m the superficial molar gas flux, mol/(m2 s), K_G a a volumetric
     overall coefficient, mol/(m3 s Pa), and P the total pressure.
E14  Packed height:  Z = H_OG * N_OG.
E15  Adiabatic liquid temperature rise, a screening estimate of the bulge
     magnitude only -- it predicts no axial position:
         dT_L = n_CO2,absorbed * dH_abs / (m_L * cp_L)
E16  Irrigated packing pressure drop, as a power law in the F-factor:
         dP/Z = c1 * F**c2,   F = u_s sqrt(rho_G)
     c1 and c2 are packing data supplied per case. Shipping only user-supplied
     or literature-published geometric parameters avoids redistributing vendor
     packing data.
E17  Approach to flood:  flood_fraction = F / F_max.
E18  Column diameter is set by whichever of TWO constraints binds, and the
     model reports which one it was:

       (a) the pressure-drop budget -- solve  c1 * F(D)**c2 * Z(D) = dP_allow.
           Because F and G_m both scale as 1/D**2, the left-hand side falls
           monotonically as D**(-2(c2+1)), so the root is unique.
       (b) the hydraulic capacity limit -- F(D) <= f_design, with f_design a
           specified fraction of the flood F-factor, giving directly
               A_c >= V_dot sqrt(rho_G) / f_design.

     D = max(D_a, D_b). Both are needed: a short column can satisfy a tight dP
     budget while still running well above flood, because dP is the product of
     a per-metre gradient and a height, and the height shrinks as the diameter
     grows. Which constraint binds is a genuinely useful result -- it says
     whether the design is limited by the engine's backpressure allowance or by
     packing hydraulics, and those have different fixes.
E19  Stripper boundary condition (Decision 4): the reboiler duty is
         Q_reb = q_spec * m_CO2,captured
     with q_spec a specified specific duty. This is an INPUT, not a
     prediction, and release 0.2 replaces it with a modelled loop.
E20  Upper bound on vapour-phase MEA loss (properties.mea_vle).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from scipy.optimize import brentq

from ..constants import MW
from ..properties import gas, vle
from ..streams import GasStream, SolventStream, solvent_from_spec
from .base import CaptureResult, CaptureUnit


@dataclass
class PackingSpec:
    """Geometric and hydraulic data for one packing.

    Only user-supplied or literature-published values belong here. The
    defaults are representative of a modern structured packing and are
    explicitly a starting point, not a vendor datasheet.
    """

    name: str = "generic structured 250 m2/m3"
    dp_c1: float = 43.1          # Pa/m at F = 1 Pa^0.5   (E16)
    dp_c2: float = 1.8           # exponent               (E16)
    f_max: float = 2.8           # F-factor at flood, Pa^0.5 (E17)
    area_density: float = 250.0  # m2/m3, reported only in 0.1
    void_fraction: float = 0.97

    def dp_per_metre(self, f_factor: float) -> float:
        """Irrigated pressure drop per unit packed height, Pa/m. E16."""
        return self.dp_c1 * f_factor ** self.dp_c2


@dataclass
class AbsorberSpec:
    """Everything the screening absorber needs, all SI."""

    capture_fraction: float = 0.60
    lean_loading: float = 0.20
    mea_mass_fraction: float = 0.30
    T_solvent_in: float = 313.15
    approach_to_pinch: float = 0.75       # f_approach in E11
    kga: float = 5.0e-4                   # mol/(m3 s Pa), lumped (E13)
    cp_solvent: float = 3700.0            # J/(kg K), 30 wt% MEA
    dP_allowable: float = 1500.0          # Pa available to the absorber (E18)
    design_flood_fraction: float = 0.75   # F/F_max the design targets (E18)
    max_height: float = 25.0              # m, packed height limit
    freeboard: float = 4.0                # m added for distributor and sump
    footprint_margin: float = 1.6         # -, plan area / shell area
    q_reboiler_specific: float | None = 3.6e6   # J/kg CO2 (E19); None -> loop
    vle_model: str | None = None           # None -> properties.vle.DEFAULT
    shell_mass_per_volume: float = 120.0  # kg/m3 of vessel, PLACEHOLDER
    packing: PackingSpec = None
    ntu_method: str = "integral"          # E12c [0.6]; "logmean" = E12

    def __post_init__(self) -> None:
        if self.packing is None:
            self.packing = PackingSpec()
        if self.ntu_method not in ("integral", "logmean"):
            raise ValueError("ntu_method must be 'integral' or 'logmean'")
        if not 0.0 < self.capture_fraction < 1.0:
            raise ValueError("capture_fraction must lie in (0, 1)")
        if not 0.0 < self.approach_to_pinch <= 1.0:
            raise ValueError("approach_to_pinch must lie in (0, 1]")
        if not 0.0 < self.design_flood_fraction <= 1.0:
            raise ValueError("design_flood_fraction must lie in (0, 1]")


class ScreeningAbsorber(CaptureUnit):
    """Aqueous-MEA packed absorber, transfer-unit sizing."""

    kind = "solvent absorber (screening, HTU-NTU)"

    def __init__(self, spec: AbsorberSpec | None = None):
        self.spec = spec or AbsorberSpec()

    # --- internals ---------------------------------------------------------
    def _rich_loading_and_solvent(
        self, exhaust: GasStream, n_co2_cap: float
    ) -> tuple[float, SolventStream, dict]:
        """Resolve the rich loading, solvent flow and liquid outlet
        temperature together, since each depends on the others (E11, E15)."""
        s = self.spec
        p_co2_in = exhaust.partial_pressure("CO2")

        T_out = s.T_solvent_in          # first guess: no temperature rise
        info: dict = {}
        for _ in range(50):
            alpha_pinch = vle.loading_equilibrium(
                p_co2_in, T_out, s.mea_mass_fraction,
                model=s.vle_model, strict=False,
            )
            if alpha_pinch <= s.lean_loading:
                raise ValueError(
                    f"no driving force: the lean loading {s.lean_loading} is "
                    f"already at or above the loading in equilibrium with the "
                    f"inlet CO2 partial pressure ({p_co2_in:.0f} Pa at "
                    f"{T_out - 273.15:.1f} degC gives alpha_pinch = "
                    f"{alpha_pinch:.3f}). Lower the lean loading or cool the "
                    f"solvent."
                )
            alpha_rich = s.lean_loading + s.approach_to_pinch * (
                alpha_pinch - s.lean_loading
            )
            n_mea = n_co2_cap / (alpha_rich - s.lean_loading)     # E11

            # solvent mass flow of the LEAN stream entering the column
            m_h2o_per_mea = MW["MEA"] * (1.0 - s.mea_mass_fraction) / (
                s.mea_mass_fraction
            )
            m_lean = n_mea * (
                MW["MEA"] + m_h2o_per_mea + s.lean_loading * MW["CO2"]
            )
            # dH_abs is loading-dependent under the speciation model, so the
            # column-mean loading is used rather than a single constant. Under
            # the release 0.1 screening model this reduces to the old constant.
            alpha_mean = 0.5 * (s.lean_loading + alpha_rich)
            dh_abs = vle.dh_absorption(
                alpha_mean, T_out, s.mea_mass_fraction, model=s.vle_model
            )
            dT = n_co2_cap * dh_abs / (m_lean * s.cp_solvent)      # E15
            T_new = s.T_solvent_in + dT
            converged = abs(T_new - T_out) < 1e-6
            T_out = T_new
            info = {
                "alpha_pinch": alpha_pinch,
                "alpha_rich": alpha_rich,
                "n_mea": n_mea,
                "m_solvent_lean": m_lean,
                "dT_liquid": dT,
                "T_liquid_out": T_out,
                "dh_absorption": dh_abs,
                "alpha_mean": alpha_mean,
            }
            if converged:
                break
        else:  # pragma: no cover - the map is a strong contraction
            raise RuntimeError("rich-loading iteration failed to converge")

        lean = solvent_from_spec(
            info["m_solvent_lean"], s.mea_mass_fraction, s.lean_loading,
            s.T_solvent_in, exhaust.P,
        )
        return info["alpha_rich"], lean, info

    @staticmethod
    def n_og_logmean(
        y_in: float, y_out: float, y_star_bottom: float, y_star_top: float
    ) -> float:
        """N_OG from the log-mean driving force. E12.

        Raises with an explicit diagnosis of WHICH end of the column has
        pinched, because the two causes call for opposite fixes.
        """
        dy1 = y_in - y_star_bottom
        dy2 = y_out - y_star_top
        if dy1 <= 0.0:
            raise ValueError(
                f"pinch at the column BOTTOM: the rich solvent (y* = "
                f"{y_star_bottom:.5f}) is already in equilibrium with the "
                f"inlet gas (y = {y_in:.5f}). The rich loading is too close to "
                f"the pinch -- reduce approach_to_pinch to circulate more "
                f"solvent."
            )
        if dy2 <= 0.0:
            raise ValueError(
                f"pinch at the column TOP: the entering lean solvent exerts "
                f"y* = {y_star_top:.5f}, at or above the target outlet gas "
                f"composition y = {y_out:.5f}. No column height can reach this "
                f"capture fraction -- lower the lean loading, cool the "
                f"solvent, or reduce the capture target."
            )
        if abs(dy1 - dy2) < 1e-12 * max(dy1, dy2):
            dy_lm = 0.5 * (dy1 + dy2)
        else:
            dy_lm = (dy1 - dy2) / math.log(dy1 / dy2)
        return (y_in - y_out) / dy_lm

    @staticmethod
    def n_og_integral(y_in: float, y_out: float, y_star, n_grid: int = 400):
        """N'_OG by quadrature on a solute-free basis, E12c [0.6].

        ``y_star(y)`` returns the equilibrium gas mole fraction over the liquid
        that the operating line puts opposite gas of composition ``y``. Returns
        ``(N'_OG, min_driving_force, y_at_min)``; raises on a pinch anywhere
        in the column, naming where.
        """
        import numpy as np
        from scipy.integrate import quad

        ys = np.linspace(y_out, y_in, n_grid)
        dfs = np.array([y - y_star(y) for y in ys])
        i_min = int(np.argmin(dfs))
        if dfs[i_min] <= 0.0:
            where = ("TOP" if i_min == 0 else "BOTTOM" if i_min == n_grid - 1
                     else f"INTERIOR (y = {ys[i_min]:.5f})")
            raise ValueError(
                f"pinch at the column {where}: the equilibrium line touches the "
                f"operating line (y - y* = {dfs[i_min]:.2e}). Circulate more "
                f"solvent, lower the lean loading or reduce the capture target."
            )

        def f(y: float) -> float:
            return 1.0 / ((1.0 - y) ** 2 * (y - y_star(y)))

        val, _ = quad(f, y_out, y_in, limit=200, epsabs=0.0, epsrel=1e-8)
        return val, float(dfs[i_min]), float(ys[i_min])

    @staticmethod
    def n_og_colburn(
        y_in: float, y_out: float, x_in: float, m: float, L: float, G: float
    ) -> float:
        """Colburn N_OG, valid ONLY for y* = m x. Verification use only. E12."""
        if m <= 0.0:
            return math.log(y_in / y_out)
        A = L / (m * G)
        num, den = y_in - m * x_in, y_out - m * x_in
        if den <= 0.0:
            raise ValueError("Colburn form: pinched at the top")
        if abs(A - 1.0) < 1e-9:
            return (y_in - y_out) / den
        inv = 1.0 / A
        return (1.0 / (1.0 - inv)) * math.log((num / den) * (1.0 - inv) + inv)

    # --- the interface -----------------------------------------------------
    def solve(self, exhaust: GasStream) -> CaptureResult:
        s = self.spec
        P = exhaust.P

        # --- CO2 balance over the column ----------------------------------
        n_co2_in = exhaust.species_molar_flow("CO2")
        if n_co2_in <= 0.0:
            raise ValueError("exhaust contains no CO2")
        n_co2_cap = s.capture_fraction * n_co2_in
        n_inert = exhaust.n - n_co2_in          # water treated as inert, see below
        n_co2_out = n_co2_in - n_co2_cap
        n_gas_out = n_inert + n_co2_out

        y_in = exhaust.y["CO2"]
        y_out = n_co2_out / n_gas_out

        # --- solvent, pinch, temperature rise ------------------------------
        alpha_rich, lean, info = self._rich_loading_and_solvent(
            exhaust, n_co2_cap
        )
        rich = lean.with_(loading=alpha_rich, T=info["T_liquid_out"])

        # minimum circulation, i.e. the pinch reached exactly
        n_mea_min = n_co2_cap / (info["alpha_pinch"] - s.lean_loading)

        # --- equilibrium line, secant slope between the two end states ------
        x_lean, x_rich = lean.x_co2, rich.x_co2
        y_star_lean = vle.p_co2_equilibrium(
            s.lean_loading, s.T_solvent_in, s.mea_mass_fraction,
            model=s.vle_model, strict=False) / P
        y_star_rich = vle.p_co2_equilibrium(
            alpha_rich, info["T_liquid_out"], s.mea_mass_fraction,
            model=s.vle_model, strict=False) / P
        m_slope = (y_star_rich - y_star_lean) / (x_rich - x_lean)

        L_avg = 0.5 * (lean.n_total + rich.n_total)
        G_avg = 0.5 * (exhaust.n + n_gas_out)
        n_og_lm = self.n_og_logmean(y_in, y_out, y_star_rich, y_star_lean)
        Y_out = y_out / (1.0 - y_out)
        n_mea = info["n_mea"]
        T_in_l, T_out_l = s.T_solvent_in, info["T_liquid_out"]
        a_lean = s.lean_loading

        def alpha_of_y(y: float) -> float:                      # E12c
            return a_lean + (n_inert / n_mea) * (y / (1.0 - y) - Y_out)

        def y_star_of_y(y: float) -> float:                     # E12c
            a = alpha_of_y(y)
            frac = (a - a_lean) / (alpha_rich - a_lean)
            T = T_in_l + (T_out_l - T_in_l) * frac
            return vle.p_co2_equilibrium(
                a, T, s.mea_mass_fraction, model=s.vle_model, strict=False
            ) / P

        if s.ntu_method == "integral":
            n_og, df_min, y_df_min = self.n_og_integral(
                y_in, y_out, y_star_of_y)
            g_flow = n_inert                  # solute-free basis, E12c
        else:
            n_og, df_min, y_df_min = n_og_lm, float("nan"), float("nan")
            g_flow = None

        # Absorption-factor diagnostic (E12b). A = L/(mG) < 1 means the
        # operating line is less steep than the equilibrium secant, so the
        # driving force narrows towards the bottom of the column. That is NOT
        # by itself infeasible: with straight operating and equilibrium lines
        # the driving force is linear in x, so positivity at both ends -- which
        # n_og_logmean has already checked -- guarantees positivity throughout.
        # A > 1 is the Kremser criterion, and it applies only when the
        # equilibrium line passes through the origin. Over loaded MEA it does
        # not, because the lean solvent exerts a finite CO2 back-pressure. So A
        # is reported and warned on, not enforced.
        A_factor = (
            L_avg / (m_slope * G_avg) if m_slope > 0.0 else math.inf
        )

        # --- diameter from the pressure-drop budget (E18) -------------------
        rho_g = exhaust.density
        v_dot = exhaust.volumetric_flow

        G_hog = G_avg if g_flow is None else g_flow

        def dp_of_diameter(D: float) -> float:
            area = math.pi * D * D / 4.0
            g_m = G_hog / area                       # mol/(m2 s)
            h_og = g_m / (s.kga * P)                 # E13
            Z = h_og * n_og                          # E14
            f = gas.f_factor(v_dot / area, rho_g)
            return s.packing.dp_per_metre(f) * Z

        lo, hi = 0.15, 40.0
        if dp_of_diameter(hi) > s.dP_allowable:
            raise ValueError(
                "even a 40 m diameter column exceeds the allowable pressure "
                "drop; the budget or the capture target is infeasible"
            )
        if dp_of_diameter(lo) < s.dP_allowable:
            D_dp = lo
        else:
            D_dp = float(
                brentq(
                    lambda d: dp_of_diameter(d) - s.dP_allowable,
                    lo, hi, xtol=1e-8, rtol=1e-12,
                )
            )

        # (b) hydraulic capacity: F <= f_design  =>  A_c >= V_dot sqrt(rho)/F
        f_design = s.design_flood_fraction * s.packing.f_max
        area_flood = v_dot * math.sqrt(rho_g) / f_design
        D_flood = math.sqrt(4.0 * area_flood / math.pi)

        D = max(D_dp, D_flood)
        binding = "pressure drop" if D_dp >= D_flood else "hydraulic capacity"

        area = math.pi * D * D / 4.0
        u_s = v_dot / area
        f_factor = gas.f_factor(u_s, rho_g)
        g_m = G_hog / area
        h_og = g_m / (s.kga * P)
        Z = h_og * n_og
        dP = s.packing.dp_per_metre(f_factor) * Z
        flood = f_factor / s.packing.f_max

        # --- losses and duties ---------------------------------------------
        # Counter-current: the gas leaves at the TOP, where it last contacts
        # the entering LEAN solvent, so it leaves near T_solvent_in and the
        # amine it carries is set by the lean solvent. Through 0.4 this used
        # the rich-outlet temperature and composition -- the conditions at the
        # opposite end of the column -- which put the MEA-loss bound at about
        # 2.6x its top-of-column value. The rate-based model (0.3) resolves
        # the top-end gas temperature properly; this screening model takes the
        # lean inlet temperature as the estimate.
        T_gas_out = s.T_solvent_in
        y_mea_out = vle.p_mea_equilibrium(
            lean.x_mea_free_basis, T_gas_out
        ) / P
        mea_loss = n_gas_out * y_mea_out * MW["MEA"]

        m_co2_cap = n_co2_cap * MW["CO2"]
        q_reb = (
            0.0 if s.q_reboiler_specific is None
            else s.q_reboiler_specific * m_co2_cap
        )                                                          # E19
        # The column is adiabatic: the heat of absorption leaves in the rich
        # solvent. With a regeneration loop it is rejected by the loop's lean
        # cooler (E76), which chain.py books, so the absorber reports none.
        # In fixed-duty mode there is no loop model, so the equivalent heat is
        # reported here as the cooling the solvent circuit needs.
        q_cool = (
            0.0 if s.q_reboiler_specific is None
            else n_co2_cap * info["dh_absorption"]
        )

        vessel_volume = area * (Z + s.freeboard)

        treated = GasStream(
            n=n_gas_out,
            y={
                **{k: v * exhaust.n / n_gas_out
                   for k, v in exhaust.y.items() if k != "CO2"},
                "CO2": y_out,
            },
            T=T_gas_out,
            P=P - dP,
        )
        # renormalise
        tot = sum(treated.y.values())
        treated = GasStream(
            n=n_gas_out, y={k: v / tot for k, v in treated.y.items()},
            T=T_gas_out, P=P - dP,
        )

        res = CaptureResult(
            treated_gas=treated,
            co2_captured=m_co2_cap,
            co2_product_purity=float("nan"),   # set by the stripper, not here
            co2_product_pressure=float("nan"),
            electrical_duty=0.0,               # blower is accounted upstream
            thermal_duty=q_reb,
            cooling_duty=q_cool,
            gas_side_dP=dP,
            footprint=area * s.footprint_margin,
            height=Z + s.freeboard,
            dry_mass=vessel_volume * s.shell_mass_per_volume,
            detail={
                "co2_in_mass": n_co2_in * MW["CO2"],
                "y_co2_in": y_in,
                "y_co2_out": y_out,
                "alpha_lean": s.lean_loading,
                "alpha_rich": alpha_rich,
                "alpha_pinch": info["alpha_pinch"],
                "n_mea": info["n_mea"],
                "n_mea_min": n_mea_min,
                "solvent_mass_flow": info["m_solvent_lean"],
                "L_over_G_mass": info["m_solvent_lean"] / exhaust.mass_flow,
                "absorption_factor_A": A_factor,
                "equilibrium_slope_m": m_slope,
                "N_OG": n_og,
                "N_OG_logmean": n_og_lm,
                "ntu_method": s.ntu_method,
                "min_driving_force": df_min,
                "y_at_min_driving_force": y_df_min,
                "H_OG": h_og,
                "packed_height": Z,
                "diameter": D,
                "diameter_dP_limited": D_dp,
                "diameter_flood_limited": D_flood,
                "binding_constraint": binding,
                "dP_available": s.dP_allowable,
                "cross_section": area,
                "superficial_velocity": u_s,
                "F_factor": f_factor,
                "flood_fraction": flood,
                "dT_liquid": info["dT_liquid"],
                "T_liquid_out": info["T_liquid_out"],
                "dh_absorption": info["dh_absorption"],
                "alpha_mean": info["alpha_mean"],
                "mea_loss_mass": mea_loss,
                "mea_in_treated_gas_ppm": y_mea_out * 1e6,
                "q_reboiler_specific": s.q_reboiler_specific,
                "reboiler_from_loop": s.q_reboiler_specific is None,
                "vessel_volume": vessel_volume,
                # diagnostic for the water balance this level does NOT close:
                "y_h2o_in": exhaust.y.get("H2O", 0.0),
                "y_h2o_sat_at_T_out": gas.saturation_mole_fraction(
                    T_gas_out, P, strict=False
                ),
            },
            provisional=[
                f"VLE model: {vle.model_info(s.vle_model)['model']}. "
                "Calibrated against a MODEL (the IDAES MEA property package), "
                "not experimental data -- see validation/datasets.md D1. "
                "Cross-checked against the IDAES rate-based column in "
                "docs/theory.md 6.5; absolute performance is not validated "
                "against measurement.",
                "Water is treated as inert in the absorber mass balance. The "
                "detail keys y_h2o_in and y_h2o_sat_at_T_out show the size of "
                "the neglected net water transfer.",
                (
                    "Reboiler duty is an INPUT specific duty (E19)."
                    if s.q_reboiler_specific is not None else
                    "Reboiler duty is delegated to the solvent loop model "
                    "(occs.loop), which predicts it (E70-E76)."
                ),
                "Vessel mass uses a placeholder mass-per-volume allowance.",
                f"K_G*a is a single lumped value ({s.kga:.2e} mol/m3/s/Pa), "
                "not a packing correlation; the rate-based absorber "
                "(capture/absorber_rate.py) resolves it with packing "
                "correlations and is what the load-profile evaluation uses.",
            ],
        )

        if flood > 0.85:
            res.warn(
                f"operating at {100 * flood:.0f} % of flood, above the 85 % "
                f"normally taken as a design limit"
            )
        if binding == "hydraulic capacity" and dP < 0.5 * s.dP_allowable:
            res.warn(
                f"the diameter is set by packing hydraulics, not by the "
                f"pressure-drop budget: only {dP:.0f} Pa of the "
                f"{s.dP_allowable:.0f} Pa allowance is used. A higher-capacity "
                f"packing would shrink the column before backpressure became "
                f"the limit."
            )
        if Z > s.max_height:
            res.warn(
                f"packed height {Z:.1f} m exceeds the stated limit "
                f"{s.max_height:.1f} m"
            )
        if A_factor < 1.05:
            res.warn(
                f"absorption factor A = {A_factor:.3f}: the operating line is "
                f"barely steeper than the equilibrium secant, so the driving "
                f"force narrows towards the column bottom and the height is "
                f"very sensitive to the VLE. Expect the rate-based model of "
                f"release 0.3 to disagree noticeably here."
            )
        if info["n_mea"] < 1.05 * n_mea_min:
            res.warn(
                "solvent circulation is within 5 % of the thermodynamic "
                "minimum; the column height is very sensitive here"
            )
        if abs(
            res.detail["y_h2o_sat_at_T_out"] - res.detail["y_h2o_in"]
        ) > 0.02:
            res.warn(
                "the neglected net water transfer exceeds 2 mole per cent; at "
                "this level the screening water balance is a real error source"
            )
        return res
