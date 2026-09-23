"""Diagnostics that check one model against another. [0.6]

References
----------
E116 Effective overall volumetric coefficient of a rate-based column, the
     quantity the screening absorber lumps into one number (E13):
         (K_G a)_eff = sum_j N_CO2,j a_e,j dz / sum_j (p_CO2 - p*_CO2)_j dz
     i.e. the flux-weighted mean over the height -- the value that, used in
     E13-E14 with the same driving force, returns the same absorbed CO2 --
     together with the node-wise range of K_G a_e. The screening height that
     the rate-based column implies is Z_screen (K_G a)_lumped / (K_G a)_eff.
E102 Accuracy of Henry's law for CO2 at flue-gas partial pressures. Three
     corrections to the ideal-dilute form p = H x, evaluated where occs uses it:
       (a) gas non-ideality, from the second virial coefficient of the
           mixture (Tsonopoulos correlation, Prausnitz combining rules):
               ln phi_i = (2 sum_j y_j B_ij - B_mix) P / (R T)
       (b) the Poynting correction for pressure on the liquid,
               exp(v_inf (P - p_sat,w) / (R T)),  v_inf,CO2 ~ 3.3e-5 m3/mol
       (c) the departure of the ELECTROLYTE solution from pure water, which is
           not a Henry's-law error but the uncertainty in H itself: the
           ratio H_CO2,solution (E64, N2O analogy) / H_CO2,water.
     (a) and (b) are corrections to the law; (c) is what occs has to get right
     for the rate-based model, and is what the calibration of E67 absorbs for
     the equilibrium model.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .constants import R_GAS

# critical constants: Tc K, Pc Pa, omega, Vc m3/mol (Poling, Prausnitz &
# O'Connell, The Properties of Gases and Liquids, 5th ed., Appendix A)
CRIT = {
    "CO2": (304.12, 7.374e6, 0.225, 94.07e-6),
    "N2": (126.20, 3.398e6, 0.037, 89.21e-6),
    "O2": (154.58, 5.043e6, 0.022, 73.37e-6),
}
V_INF_CO2 = 3.3e-5     # m3/mol, partial molar volume of CO2 at infinite dilution in water


def _tsonopoulos(Tr: float, omega: float) -> float:
    f0 = 0.1445 - 0.330 / Tr - 0.1385 / Tr**2 - 0.0121 / Tr**3 - 0.000607 / Tr**8
    f1 = 0.0637 + 0.331 / Tr**2 - 0.423 / Tr**3 - 0.008 / Tr**8
    return f0 + omega * f1


def second_virial(i: str, j: str, T: float) -> float:
    """B_ij, m3/mol, Tsonopoulos with Prausnitz combining rules (k_ij = 0)."""
    Tci, Pci, wi, Vci = CRIT[i]
    Tcj, Pcj, wj, Vcj = CRIT[j]
    Tc = math.sqrt(Tci * Tcj)
    w = 0.5 * (wi + wj)
    Vc = ((Vci ** (1 / 3) + Vcj ** (1 / 3)) / 2.0) ** 3
    Zc = 0.5 * (Pci * Vci / (R_GAS * Tci) + Pcj * Vcj / (R_GAS * Tcj))
    Pc = Zc * R_GAS * Tc / Vc
    return _tsonopoulos(T / Tc, w) * R_GAS * Tc / Pc


def fugacity_coefficient_co2(y: dict[str, float], T: float, P: float) -> float:
    """phi_CO2 in a dry CO2/N2/O2 mixture from the virial equation. E102(a)."""
    sp = [k for k in y if k in CRIT and y[k] > 0.0]
    tot = sum(y[k] for k in sp)
    yy = {k: y[k] / tot for k in sp}
    B = {(a, b): second_virial(a, b, T) for a in sp for b in sp}
    B_mix = sum(yy[a] * yy[b] * B[(a, b)] for a in sp for b in sp)
    s = sum(yy[b] * B[("CO2", b)] for b in sp)
    return math.exp((2.0 * s - B_mix) * P / (R_GAS * T))


@dataclass
class HenryCheck:
    y_co2: float
    T: float
    P: float
    phi_co2: float
    poynting: float
    law_error: float                 # |phi * Poynting - 1|
    h_solution_over_water: float     # E64 ratio at the given MEA mass fraction
    x_co2_water: float               # physical solubility in water at p_CO2

    def summary(self) -> str:
        return (
            f"Henry's law at y_CO2 = {100 * self.y_co2:.1f} %, "
            f"{self.T - 273.15:.0f} degC, {self.P / 1e5:.2f} bar:\n"
            f"  gas fugacity coefficient phi_CO2   {self.phi_co2:.5f}\n"
            f"  Poynting factor                     {self.poynting:.5f}\n"
            f"  => error of p = H x itself          {100 * self.law_error:.2f} %\n"
            f"  dissolved x_CO2 in water            {self.x_co2_water:.2e}  "
            f"(infinitely dilute: the law's own regime)\n"
            f"  H(30 wt% MEA solution) / H(water)   "
            f"{self.h_solution_over_water:.3f}  <- the real uncertainty is H, "
            f"not the law"
        )


def henry_check(y: dict[str, float], T: float = 313.15, P: float = 101325.0,
                mea_mass_fraction: float = 0.30) -> HenryCheck:
    """E102: how accurate is Henry's law for CO2 at this gas composition?"""
    from .properties import gas, mea_speciation

    phi = fugacity_coefficient_co2(y, T, P)
    p_sat = gas.psat_h2o(T, strict=False)
    poy = math.exp(V_INF_CO2 * (P - p_sat) / (R_GAS * T))
    h_w = mea_speciation.henry_co2_solution(T)                     # Pa m3/mol
    h_s = mea_speciation.henry_co2_solution(T, mea_mass_fraction)
    # mole-fraction Henry constant of CO2 in water, Pa (Austgen/Freguia table)
    H_x = mea_speciation.henry_co2_water(T)
    p_co2 = y.get("CO2", 0.0) * P
    return HenryCheck(
        y_co2=y.get("CO2", 0.0), T=T, P=P, phi_co2=phi, poynting=poy,
        law_error=abs(phi * poy - 1.0),
        h_solution_over_water=h_s / h_w,
        x_co2_water=p_co2 / H_x,
    )


@dataclass
class KgaComparison:
    kga_lumped: float
    kga_effective: float
    kga_node_min: float
    kga_node_max: float
    height_screening: float
    height_rate: float
    height_screening_with_effective: float

    def summary(self) -> str:
        return (
            f"K_G a lumped (screening, E13)       {self.kga_lumped:.3e} mol/(m3 s Pa)\n"
            f"K_G a effective (rate-based, E116)  {self.kga_effective:.3e}  "
            f"(nodes {self.kga_node_min:.2e} - {self.kga_node_max:.2e})\n"
            f"ratio lumped / effective            {self.kga_lumped / self.kga_effective:.2f}\n"
            f"packed height, screening            {self.height_screening:.2f} m\n"
            f"packed height, rate-based           {self.height_rate:.2f} m\n"
            f"screening with the effective K_G a  "
            f"{self.height_screening_with_effective:.2f} m"
        )


def effective_kga(rate_result) -> tuple[float, float, float]:
    """E116 from a rate-based CaptureResult: (flux-weighted, min, max)."""
    nodes = rate_result.detail["nodes"]
    num = sum(n.n_co2_flux * n.a_e for n in nodes)
    den = sum(max(n.p_co2 - n.p_co2_eq, 1e-30) for n in nodes)
    local = [n.kg_overall * n.a_e for n in nodes]
    return num / den, min(local), max(local)


def compare_screening_rate(case, load: float | None = None) -> KgaComparison:
    """E116 on a case: the design column of E110 against the screening
    absorber at the same load, solvent and lean loading."""
    from dataclasses import replace

    from .capture.absorber_ntu import ScreeningAbsorber
    from .chain import _solve_absorber_with_loop
    from .profile import ProfileEvaluator, _scale_gas

    ev = ProfileEvaluator(case, case.engine_map, case.profile
                          or _one_bin(case), case.off_design)
    design = ev.design()
    load = design.design_load if load is None else load
    _, q = ev.quenched_gas(load)
    gas = _scale_gas(q.gas_out, min(q.gas_out.n, design.gas_design))
    _, res = ev.solve_column(ev.rate_spec(design), gas)
    k_eff, k_min, k_max = effective_kga(res)
    a = replace(case.absorber, capture_fraction=case.off_design.target_capture)
    scr, _, _ = _solve_absorber_with_loop(case, ScreeningAbsorber(a), gas)
    z_s = scr.detail["packed_height"]
    return KgaComparison(
        kga_lumped=a.kga, kga_effective=k_eff, kga_node_min=k_min,
        kga_node_max=k_max, height_screening=z_s,
        height_rate=design.packed_height,
        height_screening_with_effective=z_s * a.kga / k_eff,
    )


def _one_bin(case):
    from .profile import OperatingProfile, ProfileBin

    return OperatingProfile(bins=[ProfileBin(load=case.off_design.design_load,
                                             hours=1.0)])
