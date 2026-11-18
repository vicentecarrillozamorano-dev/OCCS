"""
Verificación del solver 2D (MODELO_MCFT.md §6): límites analíticos, balance y convergencia.

Genera en proyecto_mcft/resultados/:
  verif_limites.csv, verif_convergencia.csv
  fig_V1_limites.png        (Higbie, Danckwerts 1.er orden, E_inf, Sh de Nusselt)
  fig_V2_E_vs_Ha.png        (2D exacto vs Hatta / DeCoursey para tres E_inf)
  fig_V3_convergencia.png   (error vs N y orden observado)
Uso:  python scripts/verificacion.py      (≈ 3–5 min en 2 núcleos)
"""
import os
import sys
import time
import warnings

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
warnings.filterwarnings("ignore")

from mcft import limits as lim  # noqa: E402
from mcft import plotstyle as ps  # noqa: E402
from mcft.solver import Case, solve, stretched_grid, cell_velocity  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "resultados")
os.makedirs(OUT, exist_ok=True)
ps.apply()

# Caso adimensional de referencia (propiedades típicas de MEA 30 % a 40 °C)
H = 3000.0; DA = 1.5e-9; DB = 0.75e-9; PB = 10e3; AI = PB / H; TAU = 0.5
BASE = dict(T=313.0, H=H, D_A=DA, D_B=DB, D_C=DB, A_b=0.0, C_b=0.0, P_b=PB, h=0.1, u_s=0.1 / TAU)
KL = lim.kl_higbie(DA, TAU)

rows = []

# ---------------------------------------------------------------- V1a: absorción física (Higbie)
r = solve(Case(**BASE, B_b=0.0, hydro="plug", kinetics="k1", k_const=0.0), N=160)
rows.append(dict(prueba="V1a física, flujo pistón vs Higbie (M70)", valor_2D=r.N_mean,
                 valor_exacto=KL * AI, err_rel=r.N_mean / (KL * AI) - 1,
                 balance=r.N_mean_balance / r.N_mean - 1))

# ---------------------------------------------------------------- V1b: 1.er orden (Danckwerts)
k1s = np.geomspace(0.1, 1e6, 15)
E1_num, E1_ex = [], []
for k1 in k1s:
    r = solve(Case(**BASE, B_b=0.0, hydro="plug", kinetics="k1", k_const=k1), N=160)
    ex = lim.flux_penetration_first_order(AI, DA, k1, TAU)
    E1_num.append(r.N_mean / (KL * AI)); E1_ex.append(ex / (KL * AI))
    rows.append(dict(prueba=f"V1b 1.er orden k1={k1:.3g} 1/s vs Danckwerts (M72)", valor_2D=r.N_mean,
                     valor_exacto=ex, err_rel=r.N_mean / ex - 1, balance=r.N_mean_balance / r.N_mean - 1))
Ha1 = np.sqrt(k1s * DA) / KL

# ---------------------------------------------------------------- V1c: instantánea (E_inf exacto)
Bb = 50.0
Einf_ex = lim.E_inf_penetration_exact(DA, DB, Bb, AI)
for k2 in [1e3, 1e5]:
    r = solve(Case(**BASE, B_b=Bb, hydro="plug", kinetics="k2", k_const=k2), N=200)
    E = r.N_mean / (KL * AI)
    rows.append(dict(prueba=f"V1c 2.º orden k2={k2:.0e}, B_b=50 vs E_inf exacto (M76)", valor_2D=E,
                     valor_exacto=Einf_ex, err_rel=E / Einf_ex - 1, balance=r.N_mean_balance / r.N_mean - 1))

# ---------------------------------------------------------------- V1d: Nusselt contacto largo, Sh -> 3.41
delta = 2e-4; us = 0.1
c = Case(**{**BASE, "h": us * 80, "u_s": us}, B_b=0.0, hydro="nusselt", delta=delta, kinetics="k1", k_const=0.0)
r = solve(c, N=200, dy0=delta / 2000, nz_out=120)
yf, yc, dy = stretched_grid(r.stats["L"], 200, r.stats["beta"]); u = cell_velocity(c, yf)
cup = (r.A * (u * dy)).sum(axis=1) / np.sum(u * dy)
Sh = r.N_local * delta / (DA * (AI - cup))
zeta = r.z * DA / (us * delta**2)          # Graetz inversa
rows.append(dict(prueba="V1d Sh local asintótico, película de Nusselt (M71)", valor_2D=Sh[-1],
                 valor_exacto=lim.SH_FALLING_FILM_INF, err_rel=Sh[-1] / lim.SH_FALLING_FILM_INF - 1,
                 balance=r.N_mean_balance / r.N_mean - 1))
# Higbie de contacto corto con Nusselt: Sh_local = delta / sqrt(pi D t), t = z/u_s
Sh_hig = delta / np.sqrt(np.pi * DA * np.maximum(r.z, 1e-30) / us)

pd.DataFrame(rows).to_csv(os.path.join(OUT, "verif_limites.csv"), index=False)
print(pd.DataFrame(rows)[["prueba", "err_rel", "balance"]].to_string())

# ---------------------------------------------------------------- figura V1
fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
ax[0].loglog(Ha1, E1_ex, color=ps.C["ink2"], lw=1.5, label="Exacta (Danckwerts, M72)")
ax[0].loglog(Ha1, E1_num, "o", color=ps.C["blue"], ms=7, mfc="white", mew=2, label="Solver 2D")
ax[0].set_xlabel("Ha = √(k₁ D_A) / k_L"); ax[0].set_ylabel("E = N / (k_L A_i)")
ax[0].set_title("Reacción de 1.er orden, flujo pistón"); ax[0].legend(loc="upper left")
m = r.z > 0
ax[1].loglog(zeta[m], Sh[m], color=ps.C["blue"], label="Solver 2D (Nusselt)")
ax[1].loglog(zeta[m], Sh_hig[m], "--", color=ps.C["orange"], lw=1.5, label="Higbie, contacto corto (M70)")
ax[1].axhline(lim.SH_FALLING_FILM_INF, color=ps.C["ink2"], lw=1.2, ls=":", label="Sh∞ = 3,41 (M71)")
ax[1].set_ylim(1, 300); ax[1].set_xlabel("z D_A / (u_s δ²)"); ax[1].set_ylabel("Sh local = k_L δ / D_A")
ax[1].set_title("Absorción física en película de Nusselt"); ax[1].legend(loc="upper right")
ps.foot(fig)
fig.savefig(os.path.join(OUT, "fig_V1_limites.png")); plt.close(fig)

# ---------------------------------------------------------------- V2: E vs Ha (2.º orden) vs aproximaciones
t0 = time.time()
fig, ax = plt.subplots(figsize=(6.6, 4.6))
recs = []
for i, Einf_target in enumerate([10, 100, 1000]):
    # B_b tal que E_inf de película (M74) = objetivo
    Bb = (Einf_target - 1) * 2 * DA * AI / DB
    Ei_pen = lim.E_inf_penetration_exact(DA, DB, Bb, AI)
    Has = np.geomspace(0.3, 30 * Einf_target, 11)
    E2d = []
    for Ha in Has:
        k2 = (Ha * KL) ** 2 / (DA * Bb)
        rr = solve(Case(**BASE, B_b=Bb, hydro="plug", kinetics="k2", k_const=k2), N=200)
        E2d.append(rr.N_mean / (KL * AI))
        recs.append(dict(E_inf_film=Einf_target, E_inf_pen=Ei_pen, Ha=Ha, E_2D=E2d[-1],
                         E_DeCoursey=float(lim.E_decoursey(Ha, Einf_target)),
                         E_DeCoursey_pen=float(lim.E_decoursey(Ha, Ei_pen)), E_Hatta=float(lim.E_hatta(Ha))))
    Hf = np.geomspace(0.3, 30 * Einf_target, 200)
    col = ps.SERIES[i]
    ax.loglog(Hf, lim.E_decoursey(Hf, Einf_target), "--", color=col, lw=1.4)
    ax.loglog(Hf, lim.E_decoursey(Hf, Ei_pen), ":", color=col, lw=1.4)
    ax.loglog(Has, E2d, "o", color=col, ms=7, mfc="white", mew=2, label=f"E∞,película = {Einf_target}")
Hf = np.geomspace(0.3, 3e4, 200)
ax.loglog(Hf, lim.E_hatta(Hf), color=ps.C["ink2"], lw=1.2, label="Hatta (pseudo-1.er orden)")
ax.set_ylim(0.8, 3000); ax.set_xlabel("Ha"); ax.set_ylabel("E")
ax.set_title("Puntos: EDP 2D · -- DeCoursey (E∞ película) · ··· DeCoursey (E∞ penetración)", fontsize=10)
ax.legend(loc="upper left")
ps.foot(fig)
fig.savefig(os.path.join(OUT, "fig_V2_E_vs_Ha.png")); plt.close(fig)
dfE = pd.DataFrame(recs)
dfE["err_DeCoursey_%"] = 100 * (dfE.E_DeCoursey / dfE.E_2D - 1)
dfE["err_DeCoursey_pen_%"] = 100 * (dfE.E_DeCoursey_pen / dfE.E_2D - 1)
dfE["err_Hatta_%"] = 100 * (dfE.E_Hatta / dfE.E_2D - 1)
dfE.to_csv(os.path.join(OUT, "verif_E_vs_Ha.csv"), index=False)
print("V2 %.0fs; error máx DeCoursey(película) %.1f %%, DeCoursey(penetración) %.1f %%" % (
    time.time() - t0, dfE["err_DeCoursey_%"].abs().max(), dfE["err_DeCoursey_pen_%"].abs().max()))

# ---------------------------------------------------------------- V3: convergencia de malla
conv = []
Bb = (100 - 1) * 2 * DA * AI / DB
k2 = (100 * KL) ** 2 / (DA * Bb)                      # Ha = 100 ~ E_inf (régimen más exigente)
cases = {"Flujo pistón, Ha = E∞ = 100": (Case(**BASE, B_b=Bb, hydro="plug", kinetics="k2", k_const=k2), None),
         "Nusselt (δ = 200 µm), Ha = E∞ = 100": (Case(**BASE, B_b=Bb, hydro="nusselt", delta=2e-4,
                                                      kinetics="k2", k_const=k2), None)}
Ns = [25, 50, 100, 200, 400, 800]
fig, ax = plt.subplots(figsize=(6.2, 4.4))
for i, (name, (c, _)) in enumerate(cases.items()):
    # beta fijo (el de N = 100) para refinar con el mismo mapeo
    r100 = solve(c, N=100)
    beta = r100.stats["beta"]
    vals = [solve(c, N=n, beta=beta, rtol=1e-10, atol_rel=1e-12).N_mean for n in Ns]
    ref = vals[-1] + (vals[-1] - vals[-2]) / 3.0      # Richardson con p = 2
    err = np.abs(np.array(vals) - ref) / ref
    p_obs = np.log2(err[:-2] / err[1:-1])
    for n, v, e in zip(Ns, vals, err):
        conv.append(dict(caso=name, N=n, N_mean=v, err_rel=e))
    print(name, "orden observado:", np.round(p_obs, 2))
    ax.loglog(Ns[:-1], err[:-1], "o-", color=ps.SERIES[i], ms=7, mfc="white", mew=2, label=name)
xx = np.array([25, 400]); ax.loglog(xx, 2e-2 * (xx / 25.0) ** -2, ":", color=ps.C["ink2"], lw=1.2, label="pendiente −2")
ax.set_xlabel("N (celdas en y)"); ax.set_ylabel("|N̄ − N̄_Richardson| / N̄")
ax.set_title("Convergencia de malla (β fijo)"); ax.legend(loc="lower left")
ps.foot(fig)
fig.savefig(os.path.join(OUT, "fig_V3_convergencia.png")); plt.close(fig)
pd.DataFrame(conv).to_csv(os.path.join(OUT, "verif_convergencia.csv"), index=False)
print("listo")
