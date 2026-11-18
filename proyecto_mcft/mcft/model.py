"""
mcft.model — Propiedades físicas, cinética y equilibrio del sistema CO2–MEA–H2O.

Cada función lleva la etiqueta de su ecuación en ``proyecto_mcft/MODELO_MCFT.md`` (M##).
Unidades SI en toda la interfaz pública: T [K], concentraciones [mol/m3], presiones [Pa],
difusividades [m2/s], viscosidad [Pa s], densidad [kg/m3].

Fuente principal de correlaciones: Luo, Hartono, Hussain & Svendsen (2015),
Chem. Eng. Sci. 123, 57–69 (en adelante "Luo 2015"), ecuaciones citadas como "Luo (n)".
Las correlaciones de Luo están ajustadas para soluciones 1 M y 5 M de MEA, 298–343 K,
carga 0–0,4 mol CO2/mol MEA. Fuera de ese rango se usan como extrapolación (se avisa).
"""
from __future__ import annotations

import numpy as np

# --------------------------------------------------------------------------------------
# Constantes
# --------------------------------------------------------------------------------------
R_GAS = 8.314462618        # J/(mol K)
G_ACC = 9.80665            # m/s2
M_MEA = 61.08e-3           # kg/mol
M_CO2 = 44.01e-3           # kg/mol
M_H2O = 18.015e-3          # kg/mol
NU = 2.0                   # mol MEA consumidos por mol CO2 (CO2 + 2 MEA -> MEACOO- + MEAH+)


# --------------------------------------------------------------------------------------
# M20–M22  Densidad, viscosidad y solubilidad (Luo 2015, ecs. 15–20)
# --------------------------------------------------------------------------------------
def density(T, alpha, conc="5M"):
    """M20 — Densidad de MEA acuosa cargada [kg/m3]. Luo (15) 1 M y (16) 5 M."""
    T = np.asarray(T, float); a = np.asarray(alpha, float)
    if conc == "1M":
        return (1 + 51.42446 * a / T + 269006.2 / T**2) * np.exp(-415.28653 / T + 0.01387 * np.sqrt(a / T)) * 1000.0
    return (1 + 222.25267 * a / T + 249573.0 / T**2) * np.exp(-394.9888 / T + 0.04254 * np.sqrt(a / T)) * 1000.0


def viscosity(T, alpha, conc="5M"):
    """M21 — Viscosidad dinámica [Pa s]. Luo (17) 1 M y (18) 5 M."""
    T = np.asarray(T, float); a = np.asarray(alpha, float)
    if conc == "1M":
        pre = (1 + 67.1354 * a / T + 363188.0 * (a / T) ** 2)
        return pre * np.exp(-2060.04 / T + 621479.0 / T**2 - 8143970.0 * a / T**3) * 1e-3
    pre = (1 + 430.952 * a / T + 157492.0 * (a / T) ** 2)
    return pre * np.exp(-2128.24 / T + 714174.0 / T**2 - 194757.0 * a / T**3) * 1e-3


def henry(T, alpha, conc="5M"):
    """M22 — Constante de Henry del CO2 en MEA cargada, H = p/[CO2] [Pa m3/mol].
    Luo (19) 1 M y (20) 5 M (analogía N2O, Hartono et al. 2014)."""
    T = np.asarray(T, float); a = np.asarray(alpha, float)
    if conc == "1M":
        return (1054.83 + 121659.0 * a / T) * np.exp(-0.17932 * a**2 - 1733.9936 / T - 128338.0 * a / T**2) * 1000.0
    return (496.563 + 341697.0 * a / T) * np.exp(1.69131 * a**2 - 1472.25 / T - 128338.0 * a / T**2) * 1000.0


def viscosity_water(T):
    """M23 — Viscosidad del agua [Pa s] (ecuación de Vogel; Viswanath & Natarajan 1989) [verificar].
    Solo se usa en la corrección tipo Stokes–Einstein de las difusividades."""
    T = np.asarray(T, float)
    return 1e-3 * np.exp(-3.7188 + 578.919 / (T - 137.546))


# --------------------------------------------------------------------------------------
# M24–M26  Difusividades
# --------------------------------------------------------------------------------------
def diff_co2_water(T):
    """M24 — D_CO2 en agua [m2/s]. Versteeg et al. (1996), Luo (21)."""
    return 2.35e-6 * np.exp(-2119.0 / np.asarray(T, float))


def diff_co2(T, alpha, conc="5M"):
    """M25 — D_CO2 en MEA cargada [m2/s]: Stokes–Einstein modificado
    D = D_w (mu_w/mu)^0.8. Versteeg & van Swaaij (1988), Luo (22)."""
    return diff_co2_water(T) * (viscosity_water(T) / viscosity(T, alpha, conc)) ** 0.8


def diff_mea(T, alpha, mea0, conc="5M"):
    """M26 — D_MEA [m2/s]. Snijder et al. (1993) con corrección de viscosidad exp. 0.6,
    Luo (23)–(24). mea0 en mol/m3 (la correlación usa kmol/m3)."""
    T = np.asarray(T, float)
    d_w = np.exp(-13.275 - 2198.3 / T - 0.07814 * mea0 / 1000.0)
    return d_w * (viscosity_water(T) / viscosity(T, alpha, conc)) ** 0.6


def diff_ratio_from_dco2(T, d_co2):
    """M25b — Si se conoce D_CO2 (p.ej. tabulado por Luo), recupera mu_w/mu invirtiendo M25:
    (mu_w/mu) = (D_CO2/D_CO2,w)^(1/0.8). Así D_MEA queda coherente con los datos de cada punto."""
    return (np.asarray(d_co2, float) / diff_co2_water(T)) ** (1.0 / 0.8)


# --------------------------------------------------------------------------------------
# M30–M32  Cinética (Luo 2015, modelo de concentraciones, mecanismo termolecular)
# --------------------------------------------------------------------------------------
def k_mea(T):
    """M30 — k_MEA^T [m6 kmol-2 s-1], Luo (32)."""
    return 2.003e10 * np.exp(-4742.0 / np.asarray(T, float))


def k_h2o(T):
    """M31 — k_H2O^T [m6 kmol-2 s-1], Luo (33). Se multiplica por [H2O] en kmol/m3
    (comprobado contra k_obs tabulado por Luo para 1 M y 5 M sin carga: error < 15 %)."""
    return 4.147e6 * np.exp(-3110.0 / np.asarray(T, float))


def k_app(T, mea_free, water):
    """M32 — Constante aparente de pseudo-primer orden [1/s]:
    k_app = (k_MEA [MEA] + k_H2O [H2O]) [MEA], concentraciones en kmol/m3 (Luo 30).
    mea_free, water en mol/m3."""
    b = np.asarray(mea_free, float) / 1000.0
    w = np.asarray(water, float) / 1000.0
    return (k_mea(T) * b + k_h2o(T) * w) * b


def water_conc(T, alpha, mea0, conc="5M"):
    """M33 — [H2O] [mol/m3] por balance de masa con la densidad M20:
    rho = mea0 M_MEA + alpha mea0 M_CO2 + [H2O] M_H2O."""
    rho = density(T, alpha, conc)
    return (rho - mea0 * M_MEA - alpha * mea0 * M_CO2) / M_H2O


# --------------------------------------------------------------------------------------
# M40–M42  Equilibrio: modelo "soft" de Luo y especiación agrupada
# --------------------------------------------------------------------------------------
def p_star_soft(T, alpha, conc="5M"):
    """M40 — Presión parcial de equilibrio de CO2 [Pa], modelo "soft" de Luo (25)/(26),
    ajustado a VLE de Aronu et al. (2011). Lectura de la ecuación: el factor
    exp(b T^-1 + c) multiplica a alpha^(...) (verificado: 5 M, 313 K, alpha 0,25 -> 15 Pa,
    coherente con Dugas & Rochelle 2011: 15,7 Pa a 0,252)."""
    T = np.asarray(T, float); a = np.clip(np.asarray(alpha, float), 1e-12, None)
    if conc == "1M":
        frac = 10.0 / (1 + np.exp(-1520.63 / T + 5.15) * a ** (-252.03 / T - 0.63))
        return np.exp(1.8 * np.log(a) - 9710.48 / T + 28.62 + frac) * 1000.0
    frac = 10.0 / (1 + np.exp(-4177.13 / T + 9.59) * a ** (-4516.98 / T + 8.69))
    return np.exp(1.8 * np.log(a) - 10337.51 / T + 31.16 + frac) * 1000.0


def bulk_state(mea0, alpha, p_star, H):
    """M41 — Especiación agrupada del seno (Luo 29): CO2 + 2 MEA <-> MEACOO- + MEAH+.
    Devuelve (A_b, B_b, C_b) [mol/m3]: CO2 libre, MEA libre, carbamato (= MEAH+).
    Supuesto: el bicarbonato es despreciable (razonable para alpha < 0,45)."""
    A_b = p_star / H
    B_b = mea0 * (1.0 - 2.0 * alpha)
    C_b = mea0 * alpha
    return A_b, B_b, C_b


def k_eq_from_bulk(A_b, B_b, C_b):
    """M42 — Constante de equilibrio aparente K = C^2/(A B^2) [m3/mol] calibrada en el seno,
    de modo que la velocidad neta de reacción sea nula en el seno (consistencia termodinámica).
    Si A_b = 0 (solución sin carga) la reacción se trata como irreversible (K = inf)."""
    if A_b <= 0 or C_b <= 0:
        return np.inf
    return C_b**2 / (A_b * B_b**2)


# --------------------------------------------------------------------------------------
# M34  Cinética "soft" de Luo (2.º orden en MEA libre), usada por defecto
# --------------------------------------------------------------------------------------
def k2_soft(T, conc="5M"):
    """M34 — Constante de 2.º orden del modelo "soft" de Luo [m3/(mol s)]:
    r = k2 [MEA] [CO2]. Luo (27) 1 M y (28) 5 M (ajustadas a sus datos WWC+SDC).
    Comprobación contra k_obs tabulado (WWC, mediana del cociente por grupo de carga):
    1 M: 0,89–1,06; 5 M: 0,87–0,94 en alpha = 0–0,4 (ver scripts/check_properties.py).
    Nota: el modelo termolecular de concentraciones (M32) subestima k_obs 5 M a alpha >= 0,3
    por un factor 2–3 (Luo lo reconoce en su §4.5); por eso no es el caso base."""
    T = np.asarray(T, float)
    if conc == "1M":
        return 8.87e5 * np.exp(-3458.0 / T)
    return 4.396e6 * np.exp(-3693.0 / T)


# --------------------------------------------------------------------------------------
# M43  Velocidad de reacción local
# --------------------------------------------------------------------------------------
def rate(A, B, C, T, water, K, kind="soft", conc="5M", k_const=None, b_floor=1e-6, k_mult=1.0):
    """M43 — Velocidad neta de consumo de CO2, r [mol/(m3 s)] (> 0 = absorción química).

    kind = 'soft' : r = k2_soft B [A - C^2/(K B^2)]            (caso base; M34 + M42)
    kind = 'termo': r = k_app(B) [A - C^2/(K B^2)]             (termolecular; M32 + M42)
    kind = 'k2'   : r = k2 A B                                  (2.º orden irreversible, verificación)
    kind = 'k1'   : r = k1 A                                    (pseudo-1.er orden, verificación)
    En 'soft' y 'termo' el término inverso hace r = 0 en el seno (M42). k_mult escala la
    constante directa (re-ajuste de cinética con el modelo riguroso, M35).
    """
    if kind == "k1":
        return k_const * A
    if kind == "k2":
        return k_const * A * np.maximum(B, 0.0)
    Bp = np.maximum(B, b_floor)
    if kind == "soft":
        kf = k_mult * k2_soft(T, conc) * Bp
    elif kind == "termo":
        kf = k_mult * k_app(T, Bp, water)
    else:
        raise ValueError(kind)
    if np.isinf(K):
        return kf * A
    return kf * (A - C**2 / (K * Bp**2))
