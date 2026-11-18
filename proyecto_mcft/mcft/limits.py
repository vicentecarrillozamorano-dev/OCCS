"""
mcft.limits — Soluciones analíticas y aproximaciones cerradas (MODELO_MCFT.md, M70–M79).

Se usan con dos fines distintos:
  1) VERIFICACIÓN del solver (el solver debe reproducirlas en su rango de validez exacta);
  2) COMPARACIÓN con el modelo 2D, como las aproximaciones que usan los simuladores de columnas
     (occs usa DeCoursey, E95, y Hatta, E92).
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import brentq
from scipy.special import erf, erfc


# ------------------------------------------------------------------ absorción física
def kl_higbie(D, tau):
    """M70 — k_L medio de penetración (Higbie 1935): k_L = 2 sqrt(D/(pi tau))."""
    return 2.0 * np.sqrt(D / (np.pi * tau))


def tau_from_kl(D, kl):
    """M70b — Inversión de M70: tiempo de contacto equivalente tau = 4 D/(pi k_L^2)."""
    return 4.0 * D / (np.pi * kl**2)


SH_FALLING_FILM_INF = 3.41
"""M71 — Sherwood asintótico (contacto largo) de absorción física en película de Nusselt con
pared impermeable, Sh = k_L delta / D basado en concentración de mezcla (Pigford 1941;
ver también Yih 1986) [verificar valor exacto: 3,41]."""


# ------------------------------------------------------------------ reacción de pseudo-1.er orden
def flux_penetration_first_order(A_i, D, k1, tau):
    """M72 — Flujo medio exacto en penetración con reacción irreversible de 1.er orden
    (Danckwerts 1950; Danckwerts 1970, ec. 5.3):
        N = A_i sqrt(D k1) [(1 + 1/(2 k1 tau)) erf(sqrt(k1 tau)) + exp(-k1 tau)/sqrt(pi k1 tau)]."""
    x = k1 * tau
    return A_i * np.sqrt(D * k1) * ((1 + 1 / (2 * x)) * erf(np.sqrt(x)) + np.exp(-x) / np.sqrt(np.pi * x))


def E_hatta(Ha):
    """M73 — Factor de mejora de película, pseudo-1.er orden (Hatta 1932): E = Ha / tanh(Ha)."""
    Ha = np.asarray(Ha, float)
    return Ha / np.tanh(Ha)


# ------------------------------------------------------------------ reacción instantánea
def E_inf_film(D_A, D_B, B_b, A_i, nu=2.0):
    """M74 — E_inf de película: 1 + D_B B_b / (nu D_A A_i)."""
    return 1.0 + D_B * B_b / (nu * D_A * A_i)


def E_inf_penetration_approx(D_A, D_B, B_b, A_i, nu=2.0):
    """M75 — E_inf de penetración aproximado (Danckwerts): sqrt(D_A/D_B) + (B_b/(nu A_i)) sqrt(D_B/D_A)."""
    return np.sqrt(D_A / D_B) + B_b / (nu * A_i) * np.sqrt(D_B / D_A)


def E_inf_penetration_exact(D_A, D_B, B_b, A_i, nu=2.0):
    """M76 — E_inf exacto de penetración para A + nu B instantánea (Danckwerts 1970, §5.3):
    frente de reacción en x = 2 beta sqrt(t); beta resuelve
        nu A_i sqrt(D_A) e^{-beta^2/D_A} / erf(beta/sqrt(D_A)) = B_b sqrt(D_B) e^{-beta^2/D_B} / erfc(beta/sqrt(D_B))
    y E_inf = 1 / erf(beta / sqrt(D_A))."""
    def f(b):
        lhs = nu * A_i * np.sqrt(D_A) * np.exp(-b**2 / D_A) / erf(b / np.sqrt(D_A))
        rhs = B_b * np.sqrt(D_B) * np.exp(-b**2 / D_B) / erfc(b / np.sqrt(D_B))
        return np.log(lhs) - np.log(rhs)
    s = np.sqrt(max(D_A, D_B))
    b = brentq(f, 1e-8 * s, 6.0 * s)
    return 1.0 / erf(b / np.sqrt(D_A))


# ------------------------------------------------------------------ régimen intermedio
def E_decoursey(Ha, E_inf):
    """M77 — DeCoursey (1974), aproximación de renovación superficial de Danckwerts para
    reacción de 2.º orden irreversible (E95 en occs):
        E = -Ha^2/(2(E_inf-1)) + sqrt(Ha^4/(4(E_inf-1)^2) + E_inf Ha^2/(E_inf-1) + 1)."""
    Ha = np.asarray(Ha, float); Ei = np.asarray(E_inf, float)
    a = Ha**2 / (Ei - 1.0)
    return -a / 2.0 + np.sqrt(a**2 / 4.0 + Ei * a + 1.0)


def flux_two_resistances(P_b, P_star, k_gas, H, kl, E):
    """M78 — Flujo con resistencias en serie (gas + líquido con mejora E), como en Luo (7)–(9)
    y en occs (E96):  N = (P_b - P*) / (1/k_g + H/(k_L E)).  k_gas en mol/(m2 s Pa)."""
    inv_g = 0.0 if np.isinf(k_gas) else 1.0 / k_gas
    return (P_b - P_star) / (inv_g + H / (kl * E))
