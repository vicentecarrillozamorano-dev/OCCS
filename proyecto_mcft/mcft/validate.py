"""
mcft.validate — Corridas contra datos, aproximaciones cerradas, métricas y re-ajuste cinético.

Métricas (M80–M81):
  AAD  = (100/n) sum |pred - exp| / exp
  sesgo = (100/n) sum (pred - exp) / exp
"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

from . import data as dat
from . import limits as lim
from . import model as mdl
from .solver import solve

N_CELLS = 120


def aad(pred, exp):
    pred = np.asarray(pred, float); exp = np.asarray(exp, float)
    return 100.0 * np.mean(np.abs(pred - exp) / np.abs(exp))


def bias(pred, exp):
    pred = np.asarray(pred, float); exp = np.asarray(exp, float)
    return 100.0 * np.mean((pred - exp) / np.abs(exp))


def _run(case):
    try:
        r = solve(case, N=N_CELLS, nz_out=4)
        return r.N_mean, r.N_mean_balance, r.stats["nfev"]
    except Exception as e:  # se registra y sigue (bitácora numérica)
        return np.nan, np.nan, -1


def run_cases(cases, workers=2):
    with ProcessPoolExecutor(max_workers=workers) as ex:
        out = list(ex.map(_run, cases, chunksize=4))
    return np.array(out)


# ------------------------------------------------------------------ aproximaciones (por caso)
def closed_forms(case, kl=None):
    """Flujos de las aproximaciones cerradas con la misma información que el caso 2D (M78):
    pseudo-1.er orden de Luo (E = Ha), Hatta (film), penetración exacta 1.er orden (Danckwerts),
    y DeCoursey con E_inf de película evaluado en la concentración interfacial que resulta."""
    D_A, H = case.D_A, case.H
    if kl is None:
        kl = lim.kl_higbie(D_A, case.tau)
    if case.kinetics == "soft":
        k1 = case.k_mult * float(mdl.k2_soft(case.T, case.conc)) * case.B_b
    else:
        k1 = float(mdl.k_app(case.T, case.B_b, case.water)) * case.k_mult
    Ha = np.sqrt(k1 * D_A) / kl
    P_star = case.A_b * H
    E_pen = lim.flux_penetration_first_order(1.0, D_A, k1, case.tau) / lim.kl_higbie(D_A, case.tau)
    out = {"Ha": Ha,
           "N_P1O": lim.flux_two_resistances(case.P_b, P_star, case.k_gas, H, kl, Ha),
           "N_Hatta": lim.flux_two_resistances(case.P_b, P_star, case.k_gas, H, kl, lim.E_hatta(Ha)),
           "N_pen1": lim.flux_two_resistances(case.P_b, P_star, case.k_gas, H, kl, E_pen)}
    # DeCoursey: E_inf depende de A_i -> iteración de punto fijo con la resistencia del gas
    for tag, Efun in (("", lim.E_inf_film), ("_pen", lim.E_inf_penetration_approx)):
        N = out["N_P1O"]
        for _ in range(100):
            P_i = case.P_b - (0.0 if np.isinf(case.k_gas) else N / case.k_gas)
            dA = max(P_i / H - case.A_b, 1e-12)
            Ei = float(Efun(D_A, case.D_B, case.B_b, dA))
            E_dc = float(lim.E_decoursey(Ha, Ei))
            N_new = lim.flux_two_resistances(case.P_b, P_star, case.k_gas, H, kl, E_dc)
            if abs(N_new - N) < 1e-10 * abs(N):
                break
            N = 0.5 * (N + N_new)
        out.update({"E_inf" + tag: Ei, "E_DeCoursey" + tag: E_dc, "N_DeCoursey" + tag: N_new})
    return out


# ------------------------------------------------------------------ re-ajuste cinético (M35)
T_REF = 313.15


def k_mult_arrhenius(T, p):
    """M35 — Corrección de la cinética: k2 = k2_soft(T) * exp(p0) * exp(-p1 * 1000 (1/T - 1/T_ref))."""
    return np.exp(p[0] - p[1] * 1000.0 * (1.0 / T - 1.0 / T_REF))


def fit_kinetics(cases, N_exp, p0=(0.0, 0.0), workers=2, verbose=True, n_par=2):
    """Ajusta (p0, p1) de M35 minimizando sum [ln(N_2D / N_exp)]^2 con el modelo 2D completo.
    n_par = 1 fija p1 = 0 (solo factor multiplicativo de k2)."""
    N_exp = np.asarray(N_exp, float)
    hist = []

    def resid(p):
        pp = np.array([p[0], 0.0]) if n_par == 1 else p
        cs = [replace(c, k_mult=float(k_mult_arrhenius(c.T, pp))) for c in cases]
        Nm = run_cases(cs, workers)[:, 0]
        r = np.log(Nm / N_exp)
        hist.append((p.copy(), aad(Nm, N_exp)))
        if verbose:
            print(f"  p = {p}, AAD = {hist[-1][1]:.2f} %", flush=True)
        return r

    x0 = np.array(p0[:n_par], float)
    sol = least_squares(resid, x0, diff_step=1e-3, x_scale=[0.3, 1.0][:n_par], max_nfev=30)
    J = sol.jac
    cov = np.linalg.inv(J.T @ J) * np.sum(sol.fun**2) / max(len(N_exp) - n_par, 1)
    return sol.x, np.sqrt(np.diag(cov)), hist
