"""
Figuras de la presentación final (versión 2, 19 nov 2026). Requiere haber corrido verificacion.py,
validacion.py y perfiles_y_extensiones.py (lee sus CSV).

  fig_P1_malla.png          esquema de la malla exponencial y del avance en z
  fig_P2_convergencia.png   N̄ vs N y error vs N (orden 2)
  fig_P3_verificacion.png   límites exactos con ejes explicados
  fig_P4_campos2D.png       CO2 (azul) y MEA (naranja) en (y, z)
  fig_P5_perfiles_salida.png  MEA en la salida para 3 fuerzas impulsoras
  fig_P6_luo_fig16.png      reproducción de la Fig. 16 de Luo (flujo vs fuerza impulsora)
  fig_P7_paridad.png        paridad Luo 5 M con títulos explicativos
  fig_P8_decoursey.png      E vs Ha para un solo E∞ (EDP vs fórmulas cerradas)
  fig_P9_dT_luo.png         calentamiento interfacial, solo Luo
"""
import json
import os
import sys
import warnings
from dataclasses import replace

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
warnings.filterwarnings("ignore")

from mcft import data as dat  # noqa: E402
from mcft import limits as lim  # noqa: E402
from mcft import model as mdl  # noqa: E402
from mcft import plotstyle as ps  # noqa: E402
from mcft import validate as val  # noqa: E402
from mcft.solver import Case, solve, stretched_grid  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import colors  # noqa: E402

R = os.path.join(os.path.dirname(__file__), "..", "resultados")
ps.apply()
C = ps.C
F = json.load(open(os.path.join(R, "ajuste_cinetica.json")))["factor"]
BLUE_MAP = colors.LinearSegmentedColormap.from_list("co2", ["#ffffff", "#9cc3ee", "#2a78d6", "#0d3b73"])
ORANGE_MAP = colors.LinearSegmentedColormap.from_list("mea", ["#7a2e0e", "#eb6834", "#f7c3a6", "#ffffff"])


def save(fig, name):
    ps.foot(fig)
    fig.savefig(os.path.join(R, name)); plt.close(fig)
    print("ok", name)


# ------------------------------------------------------------------ P1: esquema de malla
fig, ax = plt.subplots(figsize=(10, 4.6))
ax.set_xlim(-1.2, 11.2); ax.set_ylim(-0.75, 5.95); ax.axis("off"); ax.grid(False)
x0, x1 = 1.5, 8.5
ax.add_patch(plt.Rectangle((x0, 0), x1 - x0, 5, color="#e6f1fb", lw=0))
ax.add_patch(plt.Rectangle((x1, 0), 0.35, 5, color="#cfcac0", lw=0))
ax.add_patch(plt.Rectangle((x0, 0), 0.25, 5, color=C["orange"], alpha=0.45, lw=0))
yf, _, _ = stretched_grid(x1 - x0, 16, 4.0)
for xx in yf[1:-1]:
    ax.plot([x0 + xx] * 2, [0, 5], color=C["ink2"], lw=0.6)
ax.plot([x0, x0], [0, 5], color=C["blue"], lw=2.5)
for zz in [4.2, 3.1, 1.6]:
    ax.plot([x0, x1], [zz, zz], color=C["yellow"], lw=1.2, ls="--")
ax.annotate("", xy=(x0 - 0.05, 3.6), xytext=(-1.0, 3.6), arrowprops=dict(arrowstyle="-|>", color=C["orange"], lw=2.2))
ax.text(-1.15, 3.85, "CO₂ desde el gas\n(condición de Robin)", fontsize=10, color=C["orange"], va="bottom")
ax.annotate("", xy=(0.9, 0.3), xytext=(0.9, 2.8), arrowprops=dict(arrowstyle="-|>", color=C["ink"], lw=1.4))
ax.text(0.7, 1.5, "z\n(el líquido\nbaja)", fontsize=10, color=C["ink"], ha="right", va="center")
ax.text(x0, 5.25, "superficie\n(y = 0)", fontsize=10, ha="center", va="bottom", color=C["blue"])
ax.text(x1 + 0.17, 5.25, "pared\n(y = δ)", fontsize=10, ha="center", va="bottom", color=C["ink2"])
ax.text((x0 + x1) / 2, -0.55, "y  →  celdas de ~0,01 µm junto a la superficie, de varios µm junto a la pared",
        fontsize=10.5, ha="center", color=C["ink"])
ax.text(9.2, 4.25, "paso de BDF\n(tamaño variable)", fontsize=10, color="#9a6b00", va="center")
ax.text(9.2, 1.0, "en cada celda:\n3 incógnitas\n(A, B, C)", fontsize=10, color=C["ink"], va="center")
ax.text(x0 + 0.12, 0.25, "zona de\nreacción", fontsize=9, color="#7a2e0e", ha="left", rotation=90, va="bottom")
save(fig, "fig_P1_malla.png")

# ------------------------------------------------------------------ P2: convergencia
cv = pd.read_csv(os.path.join(R, "verif_convergencia.csv"))
fig, ax = plt.subplots(1, 2, figsize=(12, 4.4))
for i, (name, g) in enumerate(cv.groupby("caso", sort=False)):
    g = g.sort_values("N")
    ref = g.N_mean.iloc[-1] + (g.N_mean.iloc[-1] - g.N_mean.iloc[-2]) / 3
    lab = "Pared mojada (Nusselt)" if "Nusselt" in name else "Chorro (flujo pistón)"
    ax[0].semilogx(g.N, 100 * (g.N_mean / ref - 1), "o-", color=ps.SERIES[i], mfc="white", mew=2, label=lab)
    ax[1].loglog(g.N[:-1], 100 * g.err_rel[:-1], "o-", color=ps.SERIES[i], mfc="white", mew=2, label=lab)
ax[0].axhline(0, color=C["ink2"], lw=1)
ax[0].axvline(120, color=C["ink2"], ls=":", lw=1.2); ax[0].text(125, ax[0].get_ylim()[0] * 0.5, "N = 120\n(usado)", fontsize=9, color=C["ink2"])
ps.logfmt(ax[0], "x"); ax[0].set_xlabel("N (celdas en y)"); ax[0].set_ylabel("N̄ respecto del valor convergido [%]")
ax[0].set_title("(a) El flujo deja de cambiar al refinar", fontsize=11); ax[0].legend(loc="lower right")
xx = np.array([25, 400]); ax[1].loglog(xx, 2.0 * (xx / 25.0) ** -2, ":", color=C["ink2"], lw=1.2, label="pendiente −2 (teórica)")
ax[1].axhline(0.1, color=C["orange"], lw=1, ls="--"); ax[1].text(27, 0.12, "0,1 %", color=C["orange"], fontsize=9)
ax[1].set_xlabel("N (celdas en y)"); ax[1].set_ylabel("Error del flujo medio [%]")
ax[1].set_title("(b) Duplicar N divide el error por 4", fontsize=11); ax[1].legend(loc="lower left", fontsize=9)
ps.logfmt(ax[1], "x")
save(fig, "fig_P2_convergencia.png")

# ------------------------------------------------------------------ P3: verificación (re-rotulada)
H = 3000.0; DA = 1.5e-9; DB = 0.75e-9; PB = 10e3; AI = PB / H; TAU = 0.5
BASE = dict(T=313.0, H=H, D_A=DA, D_B=DB, D_C=DB, A_b=0.0, C_b=0.0, P_b=PB, h=0.1, u_s=0.1 / TAU)
KL = lim.kl_higbie(DA, TAU)
k1s = np.geomspace(0.1, 1e6, 13)
E1 = [solve(Case(**BASE, B_b=0.0, hydro="plug", kinetics="k1", k_const=k), N=160).N_mean / (KL * AI) for k in k1s]
Ha1 = np.sqrt(k1s * DA) / KL
Hf = np.geomspace(Ha1[0], Ha1[-1], 200)
Ef = [lim.flux_penetration_first_order(AI, DA, (h * KL) ** 2 / DA, TAU) / (KL * AI) for h in Hf]
delta = 2e-4; us = 0.1
c = Case(**{**BASE, "h": us * 80, "u_s": us}, B_b=0.0, hydro="nusselt", delta=delta, kinetics="k1", k_const=0.0)
r = solve(c, N=200, dy0=delta / 2000, nz_out=120)
yf, yc, dy = stretched_grid(r.stats["L"], 200, r.stats["beta"])
from mcft.solver import cell_velocity  # noqa: E402
u = cell_velocity(c, yf)
cup = (r.A * (u * dy)).sum(axis=1) / np.sum(u * dy)
Sh = r.N_local * delta / (DA * (AI - cup)); zeta = r.z * DA / (us * delta**2)
fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
ax[0].loglog(Hf, Ef, color=C["ink2"], lw=1.6, label="Solución exacta (Danckwerts)")
ax[0].loglog(Ha1, E1, "o", color=C["blue"], ms=7, mfc="white", mew=2, label="Nuestro solver")
ax[0].set_xlabel("Ha  (rapidez de la reacción frente a la difusión)")
ax[0].set_ylabel("E = flujo con reacción / flujo sin reacción")
ax[0].set_title("(a) Con reacción: el solver reproduce la solución exacta", fontsize=11); ax[0].legend(loc="upper left")
ps.logfmt(ax[0])
m = r.z > 0
ax[1].loglog(zeta[m], Sh[m], color=C["blue"], label="Nuestro solver (película de Nusselt)")
ax[1].loglog(zeta[m], delta / np.sqrt(np.pi * DA * r.z[m] / us), "--", color=C["orange"], lw=1.5, label="Higbie (contacto corto)")
ax[1].axhline(3.41, color=C["ink2"], ls=":", lw=1.2, label="Valor clásico de contacto largo: 3,41")
ax[1].set_ylim(1, 300)
ax[1].set_xlabel("Distancia recorrida (adimensional)  z·D / (u_s δ²)")
ax[1].set_ylabel("Sh = k_L δ / D  (coef. de transferencia)")
ax[1].set_title("(b) Sin reacción: reproduce los dos límites conocidos", fontsize=11); ax[1].legend(loc="upper right", fontsize=9)
save(fig, "fig_P3_verificacion.png")

# ------------------------------------------------------------------ P4: campos 2D
d5 = dat.load_luo("5M")
row = d5.iloc[(np.abs(d5.alpha - 0.40) + np.abs(d5.LMP_CO2_kPa - 14) / 10 + np.abs(d5.T_C - 40) / 100).argmin()]
cw = replace(dat.luo_case(row), k_mult=F)
rw = solve(cw, N=200, nz_out=150)
Y, Z = np.meshgrid(rw.y * 1e6, rw.z / cw.h)
fig, axs = plt.subplots(1, 2, figsize=(12.5, 4.6), sharey=True)
cf = axs[0].contourf(Y, Z, rw.A / rw.A_i[-1], levels=np.linspace(0, 1, 21), cmap=BLUE_MAP)
fig.colorbar(cf, ax=axs[0], ticks=[0, 0.25, 0.5, 0.75, 1]).set_label("CO₂ libre, A / A_superficie")
cf2 = axs[1].contourf(Y, Z, rw.B / cw.B_b, levels=np.linspace(0, 1, 21), cmap=ORANGE_MAP)
fig.colorbar(cf2, ax=axs[1], ticks=[0, 0.25, 0.5, 0.75, 1]).set_label("MEA libre, B / B_seno  (1 = intacta)")
for a in axs:
    a.set_xscale("log"); a.set_xlim(rw.y[0] * 1e6, cw.delta * 1e6); a.set_xlabel("y, distancia a la superficie [µm]")
axs[0].set_ylabel("z / h  (0 = entrada arriba, 1 = salida)")
axs[0].set_title("CO₂: solo penetra ~1 µm", fontsize=11)
axs[1].set_title(f"MEA: junto a la superficie queda solo {100 * rw.B[-1, 0] / cw.B_b:.0f} % (naranja intenso)", fontsize=11)
axs[0].invert_yaxis()
fig.suptitle(f"Punto de Luo (2015): MEA 5 M, {row.T_C:.0f} °C, α = {row.alpha:.2f}, fuerza impulsora {row.LMP_CO2_kPa:.0f} kPa",
             fontsize=11, y=1.02)
save(fig, "fig_P4_campos2D.png")

# ------------------------------------------------------------------ P5: MEA a la salida (3 fuerzas impulsoras)
sel = d5[(np.abs(d5.alpha - 0.40) < 0.02) & (np.abs(d5.T_C - 42) < 4)].sort_values("LMP_CO2_kPa")
fig, ax = plt.subplots(figsize=(9, 4.8))
for i, rr in enumerate(sel.itertuples()):
    cc = replace(dat.luo_case(rr), k_mult=F); res = solve(cc, N=200, nz_out=10)
    ax.semilogx(res.y * 1e6, res.B[-1] / cc.B_b, color=ps.SERIES[i], lw=2.4,
                label=f"{rr.LMP_CO2_kPa:.1f} kPa  →  queda {100 * res.B[-1, 0] / cc.B_b:.0f} %")
ax.axhline(1.0, color=C["ink2"], lw=0.8, ls=":")
ax.set_xlim(1e-2, 300); ax.set_ylim(0, 1.08); ps.logfmt(ax, "x")
ax.set_xlabel("y, distancia a la superficie [µm]"); ax.set_ylabel("MEA libre a la salida, B / B_seno")
ax.set_title("Luo (2015), MEA 5 M, α = 0,40, ~42 °C: más CO₂ ⇒ más agotamiento de MEA", fontsize=11)
ax.legend(title="fuerza impulsora de CO₂", loc="lower right")
save(fig, "fig_P5_perfiles_salida.png")

# ------------------------------------------------------------------ P6: reproducción Fig. 16 de Luo
T = 298.15; M0 = 5000.0; H5 = 3.32e3; DA5 = 0.82e-9
ratio = mdl.diff_ratio_from_dco2(T, DA5); DB5 = np.exp(-13.275 - 2198.3 / T - 0.07814 * 5) * ratio**0.6
kl5 = 3.29e-5; tau5 = lim.tau_from_kl(DA5, kl5); k1 = float(mdl.k2_soft(T)) * M0
P = np.array([1, 2.5, 5, 10, 15, 20, 30, 40, 60, 80, 100.0])
N2D = [solve(Case(T=T, H=H5, D_A=DA5, D_B=DB5, D_C=DB5, A_b=0, B_b=M0, C_b=0, P_b=p * 1e3, h=0.1,
                  u_s=0.1 / tau5, hydro="plug"), N=160).N_mean for p in P]
Pf = np.linspace(0, 100, 101)
p1o = np.sqrt(k1 * DA5) * Pf * 1e3 / H5
Einf = [lim.E_inf_penetration_exact(DA5, DB5, M0, max(p, 1e-3) * 1e3 / H5) for p in Pf]
Nmax = np.array(Einf) * kl5 * Pf * 1e3 / H5
luo_red = np.array([[0, 0], [20, 0.046], [40, 0.081], [60, 0.107], [80, 0.127], [100, 0.143]])  # digitalizado a mano
fig, ax = plt.subplots(figsize=(8.2, 4.8))
ax.plot(Pf, p1o, color=C["blue"], label="Pseudo-1.er orden (Luo, línea azul; igual aquí)")
ax.plot(luo_red[:, 0], luo_red[:, 1], "s--", color=C["magenta"], ms=6, lw=1.4, label="Modelo de penetración de Luo (Fig. 16, digitalizado)")
ax.plot(P, N2D, "o-", color=C["orange"], ms=7, mfc="white", mew=2, label="Nuestra EDP (misma cinética de Luo)")
ax.plot(Pf[2:], Nmax[2:], ":", color=C["ink2"], lw=1.5, label="Máximo físico (reacción instantánea): lo limita la llegada de MEA")
ax.set_xlabel("Fuerza impulsora de CO₂ [kPa]"); ax.set_ylabel("Flujo de CO₂ [mol m⁻² s⁻¹]")
ax.set_xlim(0, 105); ax.set_ylim(0, 0.3)
ax.set_title("MEA 5 M sin carga, 25 °C (caso de la Fig. 16 de Luo)", fontsize=11)
ax.legend(loc="upper left", fontsize=9)
save(fig, "fig_P6_luo_fig16.png")
pd.DataFrame(dict(P_kPa=P, N_EDP=N2D, N_P1O=np.sqrt(k1 * DA5) * P * 1e3 / H5)).to_csv(os.path.join(R, "reproduccion_fig16_luo.csv"), index=False)

# ------------------------------------------------------------------ P7: paridad con títulos claros
v5 = pd.read_csv(os.path.join(R, "val_luo2015_5M.csv"))
exp5 = v5.N_CO2_mol_m2_s.values
groups = [(0.0, "α = 0"), (0.1, "α ≈ 0,1"), (0.3, "α ≈ 0,3"), (0.4, "α ≈ 0,4")]
fig, axs = plt.subplots(1, 3, figsize=(14, 4.6), sharey=True)
titles = ["(a) Fórmula simple de Luo\n(lo que hace el artículo)", "(b) Nuestra EDP 2D\ncon la k₂ publicada por Luo",
          f"(c) Nuestra EDP 2D\ncon k₂ corregida (×{F:.2f})"]
for ax, t, col in zip(axs, titles, ["N_P1O", "N_2D_luo", "N_2D_fit"]):
    ps.parity(ax, 0.3, 40)
    for i, (a, lab) in enumerate(groups):
        mm = np.abs(v5.alpha.values - a) < 0.06
        ax.plot(exp5[mm] * 1e3, v5[col].values[mm] * 1e3, "o", color=ps.SERIES[i], ms=6, mfc="white", mew=1.8, label=lab)
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(0.3, 40); ax.set_ylim(0.3, 40); ps.logfmt(ax)
    ax.set_title(t, fontsize=11); ax.set_xlabel("Flujo medido [mmol m⁻² s⁻¹]")
    ax.text(0.97, 0.04, f"error medio = {val.aad(v5[col], exp5):.1f} %\nsesgo = {val.bias(v5[col], exp5):+.1f} %",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=10)
axs[0].set_ylabel("Flujo calculado [mmol m⁻² s⁻¹]")
axs[0].legend(loc="upper left", title="carga de CO₂", title_fontsize=10)
save(fig, "fig_P7_paridad.png")

# ------------------------------------------------------------------ P8: DeCoursey simplificado
ev = pd.read_csv(os.path.join(R, "verif_E_vs_Ha.csv"))
g = ev[ev.E_inf_film == 100]
Ei_pen = g.E_inf_pen.iloc[0]
Hf = np.geomspace(0.3, 3000, 300)
fig, ax = plt.subplots(figsize=(8.2, 4.8))
ax.axvspan(0.3, 10, color="#eaf3de", alpha=0.6, lw=0); ax.axvspan(300, 3000, color="#fbe7dd", alpha=0.6, lw=0)
ax.text(0.45, 1500, "MEA abundante:\ntodas coinciden", fontsize=9.5, color="#3b6d11")
ax.text(330, 1.6, "MEA agotada en la\nsuperficie: techo E∞", fontsize=9.5, color="#993c1d")
ax.loglog(Hf, lim.E_hatta(Hf), color=C["ink2"], lw=1.2, label="Hatta (supone MEA infinita)")
ax.loglog(Hf, lim.E_decoursey(Hf, 100), "--", color=C["orange"], lw=1.8, label="DeCoursey con E∞ de película (occs)")
ax.loglog(Hf, lim.E_decoursey(Hf, Ei_pen), ":", color=C["green"], lw=2.0, label="DeCoursey con E∞ de penetración")
ax.loglog(g.Ha, g.E_2D, "o", color=C["blue"], ms=8, mfc="white", mew=2, label="EDP exacta (nuestro solver)")
ax.set_ylim(0.8, 3000); ax.set_xlim(0.3, 3000); ps.logfmt(ax)
ax.set_xlabel("Ha = rapidez de reacción / rapidez de difusión"); ax.set_ylabel("E = mejora del flujo por la reacción")
ax.set_title("Reacción de 2.º orden con E∞ = 100 (cantidad limitada de MEA)", fontsize=11)
ax.legend(loc="upper left", fontsize=9, bbox_to_anchor=(0.0, 0.88))
save(fig, "fig_P8_decoursey.png")

# ------------------------------------------------------------------ P9: ΔT solo Luo
DH = 85e3; EFF = np.sqrt(0.45 * 1030 * 3.6e3)
tau_l = lim.tau_from_kl(v5.D_CO2_m2_s, v5.kl_m_s)
dT = 2 * v5.N_CO2_mol_m2_s * DH * np.sqrt(tau_l / np.pi) / EFF
Ea = 3693.0
fig, ax = plt.subplots(figsize=(8, 4.6))
ax.axhspan(0, 1.0, color="#eaf3de", alpha=0.6, lw=0)
ax.plot(v5.N_CO2_mol_m2_s * 1e3, dT, "o", color=C["blue"], ms=7, mfc="white", mew=1.8, label="72 experimentos de Luo (cota superior)")
ax.set_xlabel("Flujo de CO₂ absorbido [mmol m⁻² s⁻¹]"); ax.set_ylabel("Calentamiento de la superficie ΔT [K]")
ax.set_xlim(0, None); ax.set_ylim(0, 2.2)
ax.text(20, 0.25, f"Zona < 1 K: cambio en el flujo < {50 * Ea / 313.15**2:.0f} %", fontsize=10, color="#3b6d11")
ax.set_title(f"Máximo ΔT = {dT.max():.1f} K  ⇒  efecto en el flujo ≤ {100 * (np.sqrt(np.exp(Ea * dT.max() / 313.15**2)) - 1):.0f} %", fontsize=11)
ax.legend(loc="upper left", fontsize=9)
save(fig, "fig_P9_dT_luo.png")
print("dT max Luo", dT.max())
