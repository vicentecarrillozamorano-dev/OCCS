"""
mcft.data — Carga de datos experimentales y construcción de casos de simulación.

Conjuntos (detalle en mcft/data/FUENTES.md):
  * Luo et al. (2015), material suplementario, Tablas 1–2: pared mojada (WWC), MEA 1 M y 5 M.
  * Aboudheir (2002), tesis doctoral, Apéndice F (Tablas F.1–F.2): chorro laminar, MEA ~5 M.
  * Dugas & Rochelle (2011), Tabla 1: pared mojada, MEA 7 m (~30 % en peso), 40–100 °C.

Decisiones de interpretación (MODELO_MCFT.md §5):
  D1  Luo: la columna "LMPCO2" es la fuerza impulsora media logarítmica (P - P*), no la presión
      parcial del gas (comprobado: N = K_G * LMPCO2 en las 72 filas 5 M). La presión del gas usada
      como condición de borde es P_b = LMPCO2 + LMP*CO2.
  D2  Luo: k_g [m/s] -> k_g' = k_g/(R T) [mol/(m2 s Pa)].
  D3  Tiempo de contacto de la WWC a partir del k_l físico tabulado: tau = 4 D/(pi k_l^2) (M70b).
  D4  Altura de la WWC de Luo: h = 0,10 m (supuesto; Luo et al. 2012 [verificar]). Con h y tau se
      obtienen u_s = h/tau y delta = sqrt(2 mu u_s/(rho g)) (Nusselt). Para reacción rápida el flujo
      depende solo de tau; la sensibilidad a h se reporta en scripts/fig_sensibilidad_h.py.
  D5  Filtro de consistencia interna (Luo): se excluyen filas donde (i) el K_G tabulado difiere > 20 %
      del recalculado con sus propios k_g, k_obs, D y H, o (ii) N != K_G * LMPCO2 en más de 20 %.
      Afecta solo a la Tabla 1 (1 M cargada: 35 de 55 filas, la columna LMPCO2 parece desplazada
      en el propio archivo .doc del suplemento). La Tabla 2 (5 M) pasa completa (72/72).
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

from . import limits as lim
from . import model as mdl
from .solver import Case

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
H_WWC_LUO = 0.10      # m, supuesto D4
H_WWC_DUGAS = 0.091   # m, Dugas & Rochelle (2011): tubo de 9,1 cm


def _nusselt_from_tau(T, alpha, conc, h, tau):
    """u_s y delta de una película de Nusselt con largo h y tiempo de contacto tau (M04–M05)."""
    us = h / tau
    mu = float(mdl.viscosity(T, alpha, conc)); rho = float(mdl.density(T, alpha, conc))
    delta = np.sqrt(2.0 * mu * us / (rho * mdl.G_ACC))
    return us, delta


# ------------------------------------------------------------------------------- Luo 2015
def load_luo(conc="5M", filter_consistency=True):
    f = os.path.join(DATA_DIR, f"luo2015_wwc_{conc}.csv")
    d = pd.read_csv(f)
    T = d.T_C + 273.15
    kgp = d.kg_m_s / (8.314462618e-3 * T)                      # mol/(m2 s kPa)
    klp = np.sqrt(d.kobs_1_s * d.D_CO2_m2_s) / d.H_kPa_m3_mol
    KG = 1.0 / (1.0 / kgp + 1.0 / klp)
    d["KG_check"] = KG / d.KG_mol_m2_kPa_s
    d["N_check"] = d.N_CO2_mol_m2_s / (d.KG_mol_m2_kPa_s * d.LMP_CO2_kPa)
    d["consistent"] = ((d.KG_check - 1.0).abs() < 0.20) & ((d.N_check - 1.0).abs() < 0.20)
    if filter_consistency:
        d = d[d.consistent].reset_index(drop=True)
    d["conc"] = conc
    return d


def luo_case(row, hydro="nusselt", kinetics="soft", h=H_WWC_LUO) -> Case:
    conc = row.conc
    T = row.T_C + 273.15; a = row.alpha
    mea0 = 1000.0 if conc == "1M" else 5000.0
    H = row.H_kPa_m3_mol * 1000.0
    D_A = row.D_CO2_m2_s
    # D_MEA coherente con el D_CO2 tabulado (M25b + M26)
    ratio = mdl.diff_ratio_from_dco2(T, D_A)
    D_B = np.exp(-13.275 - 2198.3 / T - 0.07814 * mea0 / 1000.0) * ratio ** 0.6
    P_star = row.LMP_star_kPa * 1000.0
    A_b, B_b, C_b = mdl.bulk_state(mea0, a, P_star, H)
    K = mdl.k_eq_from_bulk(A_b, B_b, C_b)
    tau = lim.tau_from_kl(D_A, row.kl_m_s)
    us, delta = _nusselt_from_tau(T, a, conc, h, tau)
    c = Case(T=T, H=H, D_A=D_A, D_B=D_B, D_C=D_B, A_b=A_b, B_b=B_b, C_b=C_b,
             P_b=(row.LMP_CO2_kPa + row.LMP_star_kPa) * 1000.0, h=h, u_s=us, hydro=hydro,
             delta=delta, k_gas=row.kg_m_s / (mdl.R_GAS * T), K=K,
             water=float(mdl.water_conc(T, a, mea0, conc)), kinetics=kinetics, conc=conc)
    return c


# ------------------------------------------------------------------------------- Aboudheir 2002
def load_aboudheir():
    d = pd.read_csv(os.path.join(DATA_DIR, "aboudheir2002_jet_5M.csv"))
    d["h"] = d.h_cm / 100.0; d["d"] = d.d_cm / 100.0; d["L"] = d.L_cm3_s * 1e-6
    d["area"] = np.pi * d.d * d.h                                   # m2
    d["tau"] = np.pi * d.d**2 * d.h / (4.0 * d.L)                   # s  (M06)
    d["N_exp"] = d.R_mol_s / d.area                                 # mol/(m2 s)
    return d


def aboudheir_case(row, kinetics="soft") -> Case:
    T = row.T_K; a = row.alpha; mea0 = row.MEA_M * 1000.0
    H = float(mdl.henry(T, a, "5M")); D_A = float(mdl.diff_co2(T, a, "5M"))
    D_B = float(mdl.diff_mea(T, a, mea0, "5M"))
    P_star = float(mdl.p_star_soft(T, a, "5M"))
    A_b, B_b, C_b = mdl.bulk_state(mea0, a, P_star, H)
    K = mdl.k_eq_from_bulk(A_b, B_b, C_b)
    us = row.L / (np.pi * row.d**2 / 4.0)                           # velocidad del chorro (flujo pistón)
    return Case(T=T, H=H, D_A=D_A, D_B=D_B, D_C=D_B, A_b=A_b, B_b=B_b, C_b=C_b,
                P_b=row.P_CO2_kPa * 1000.0, h=row.h, u_s=us, hydro="plug", k_gas=np.inf, K=K,
                water=float(mdl.water_conc(T, a, mea0, "5M")), kinetics=kinetics, conc="5M")


# ------------------------------------------------------------------------------- Dugas 2011
def load_dugas(molal=7):
    d = pd.read_csv(os.path.join(DATA_DIR, "dugas2011_wwc_mea.csv"))
    d = d[(d.MEA_molal == molal) & d.kg_prime_mol_s_Pa_m2.notna()].reset_index(drop=True)
    return d


def molal_to_molar(molal, T=313.15, alpha=0.0):
    """MEA mol/kg agua -> mol/m3 con la densidad 5 M de Luo (M20); 7 m ~ 30 % en peso."""
    w_mea = molal * mdl.M_MEA / (1.0 + molal * mdl.M_MEA)            # fracción másica sin CO2
    rho = float(mdl.density(T, alpha, "5M"))
    m_co2 = alpha * w_mea / mdl.M_MEA * mdl.M_CO2                   # kg CO2 por kg de solución sin cargar
    return w_mea / mdl.M_MEA * rho / (1.0 + m_co2)


def dugas_case(row, hydro="nusselt", kinetics="soft", dP_frac=1.0) -> Case:
    """Caso para calcular k_g' = N/(P_i - P*) con P_i = P* (1 + dP_frac) en la interfase (Dirichlet:
    k_g' de Dugas es solo del lado líquido)."""
    T = row.T_C + 273.15; a = row.alpha
    mea0 = molal_to_molar(row.MEA_molal, T, a)
    H = float(mdl.henry(T, a, "5M")); D_A = float(mdl.diff_co2(T, a, "5M"))
    D_B = float(mdl.diff_mea(T, a, mea0, "5M"))
    P_star = row.Pstar_Pa
    A_b, B_b, C_b = mdl.bulk_state(mea0, a, P_star, H)
    K = mdl.k_eq_from_bulk(A_b, B_b, C_b)
    tau = lim.tau_from_kl(D_A, row.kl0_m_s)
    us, delta = _nusselt_from_tau(T, a, "5M", H_WWC_DUGAS, tau)
    return Case(T=T, H=H, D_A=D_A, D_B=D_B, D_C=D_B, A_b=A_b, B_b=B_b, C_b=C_b,
                P_b=P_star * (1.0 + dP_frac), h=H_WWC_DUGAS, u_s=us, hydro=hydro, delta=delta,
                k_gas=np.inf, K=K, water=float(mdl.water_conc(T, a, mea0, "5M")),
                kinetics=kinetics, conc="5M")
