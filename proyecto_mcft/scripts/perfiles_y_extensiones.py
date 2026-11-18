"""
Perfiles 2D y extensiones (MODELO_MCFT.md §8).

  fig_R1_perfiles_wwc.png     campos A/A_i y B/B_b en (y, z) para un punto de Luo (5 M, alpha 0,4)
  fig_R2_perfiles_chorro.png  perfiles a la salida del chorro (Aboudheir, 30 °C, alpha 0,30)
  fig_X1_mapa_error.png       error de DeCoursey vs EDP 2D sobre (Ha, E_inf) + puntos de datos y remolcador
  fig_X2_dT_interfase.png     estimación del calentamiento interfacial (M90) en todos los puntos
  extension_remolcador.csv    tope / medio / fondo de la columna del caso occs 500 kW
Uso:  python scripts/perfiles_y_extensiones.py   (≈ 5 min; requiere haber corrido validacion.py)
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
from mcft.solver import Case, solve  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import colors  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "resultados")
ps.apply()
F = json.load(open(os.path.join(OUT, "ajuste_cinetica.json")))["factor"]

# ------------------------------------------------------------------ R1: campos 2D en la WWC de Luo
d5 = dat.load_luo("5M")
row = d5.iloc[(np.abs(d5.alpha - 0.40) + np.abs(d5.LMP_CO2_kPa - 14) / 10 + np.abs(d5.T_C - 40) / 100).argmin()]
c = replace(dat.luo_case(row), k_mult=F)
r = solve(c, N=200, nz_out=150)
Ai = r.A_i[-1]
fig, axs = plt.subplots(1, 2, figsize=(12, 4.3), sharey=True)
Y, Z = np.meshgrid(r.y * 1e6, r.z / c.h)
seq = colors.LinearSegmentedColormap.from_list("seq", ["#ffffff", "#bcd6f3", "#2a78d6", "#0d3b73"])
for ax, field, lab in [(axs[0], r.A / Ai, "A / A_i  (CO₂ libre)"), (axs[1], r.B / c.B_b, "B / B_b  (MEA libre)")]:
    m = Z > 0
    cf = ax.contourf(Y, Z, field, levels=20, cmap=seq if ax is axs[0] else seq.reversed())
    fig.colorbar(cf, ax=ax, label=lab, shrink=0.9)
    ax.set_xscale("log"); ax.set_xlim(r.y[0] * 1e6, c.delta * 1e6)
    ax.set_xlabel("y, distancia a la interfase [µm]  (escala log)")
    ax.axvline(c.delta * 1e6, color=ps.C["ink2"], lw=1)
axs[0].set_ylabel("z / h  (dirección del flujo)")
axs[0].set_title(f"WWC Luo 5 M: {row.T_C:.0f} °C, α = {row.alpha:.2f}, δ = {c.delta * 1e6:.0f} µm", fontsize=11)
axs[1].set_title(f"MEA en la interfase a la salida: {r.B[-1, 0] / c.B_b:.2f} B_b", fontsize=11)
ps.foot(fig)
fig.savefig(os.path.join(OUT, "fig_R1_perfiles_wwc.png")); plt.close(fig)

# ------------------------------------------------------------------ R2: perfiles a la salida del chorro
ja = dat.load_aboudheir()
rj = ja[(ja.table == "F.1") & (np.abs(ja.alpha - 0.3015) < 1e-3)].sort_values("tau").iloc[-1]
cj = replace(dat.aboudheir_case(rj), k_mult=F)
r2 = solve(cj, N=200, nz_out=20)
fig, ax = plt.subplots(figsize=(6.8, 4.3))
y = r2.y * 1e6
ax.plot(y, r2.A[-1] / r2.A_i[-1], color=ps.SERIES[0], label="CO₂ libre, A / A_i")
ax.plot(y, r2.B[-1] / cj.B_b, color=ps.SERIES[1], label="MEA libre, B / B_b")
ax.plot(y, r2.C[-1] / cj.C_b, color=ps.SERIES[2], label="Carbamato, C / C_b")
lr = np.sqrt(cj.D_A / (F * mdl.k2_soft(cj.T) * cj.B_b)) * 1e6
ax.axvline(lr, color=ps.C["ink2"], ls=":", lw=1.2); ax.text(lr * 1.1, 1.05, "√(D_A/k_app)", fontsize=9, color=ps.C["ink2"])
ax.set_xscale("log"); ax.set_xlim(0.01, y[-1]); ax.set_ylim(0, 1.5)
ax.set_xlabel("y [µm]"); ax.set_ylabel("Concentración relativa")
ax.set_title(f"Chorro laminar (Aboudheir): 30 °C, α = 0,30, {rj.P_CO2_kPa:.0f} kPa, τ = {rj.tau * 1e3:.0f} ms", fontsize=11)
ax.legend(loc="upper left", fontsize=9)
ps.foot(fig)
fig.savefig(os.path.join(OUT, "fig_R2_perfiles_chorro.png")); plt.close(fig)

# ------------------------------------------------------------------ X1: mapa de error DeCoursey vs EDP 2D
H = 3000.0; DA = 1.5e-9; DB = 0.75e-9; PB = 10e3; AI = PB / H; TAU = 0.5
KL = lim.kl_higbie(DA, TAU)
Has = np.geomspace(1, 1000, 13); Eis = np.geomspace(3, 3000, 11)
cases, meta = [], []
for Ei in Eis:
    Bb = (Ei - 1) * 2 * DA * AI / DB
    for Ha in Has:
        k2 = (Ha * KL) ** 2 / (DA * Bb)
        cases.append(Case(T=313.0, H=H, D_A=DA, D_B=DB, D_C=DB, A_b=0.0, B_b=Bb, C_b=0.0, P_b=PB, h=0.1,
                          u_s=0.1 / TAU, hydro="plug", kinetics="k2", k_const=k2))
        meta.append((Ei, Ha))
res = val.run_cases(cases)
M = pd.DataFrame(meta, columns=["E_inf_film", "Ha"]); M["E_2D"] = res[:, 0] / (KL * AI)
M["E_DC_film"] = lim.E_decoursey(M.Ha, M.E_inf_film)
M["E_DC_pen"] = [lim.E_decoursey(h, lim.E_inf_penetration_approx(DA, DB, (e - 1) * 2 * DA * AI / DB, AI)) for e, h in zip(M.E_inf_film, M.Ha)]
M["err_film"] = 100 * (M.E_DC_film / M.E_2D - 1); M["err_pen"] = 100 * (M.E_DC_pen / M.E_2D - 1)
M.to_csv(os.path.join(OUT, "mapa_error_decoursey.csv"), index=False)

# puntos de datos (Ha, E_inf de película) y remolcador
luo5 = pd.read_csv(os.path.join(OUT, "val_luo2015_5M.csv"))
jet = pd.read_csv(os.path.join(OUT, "val_aboudheir2002.csv"))
# remolcador (caso occs 500 kW; condiciones representativas = supuesto, ver MODELO_MCFT.md §8.2)
tug = pd.DataFrame([dict(zona="tope", T_C=40, alpha=0.22, P_CO2_kPa=0.5),
                    dict(zona="medio", T_C=50, alpha=0.33, P_CO2_kPa=2.5),
                    dict(zona="fondo", T_C=45, alpha=0.42, P_CO2_kPa=5.0)])
KL_TUG = 4e-5   # m/s, Onda en el caso de 500 kW (3–5e-5) [contexto_magister §3]
recs = []
for t in tug.itertuples():
    T = t.T_C + 273.15; a = t.alpha; mea0 = 5000.0
    Hh = float(mdl.henry(T, a)); D_A = float(mdl.diff_co2(T, a)); D_B = float(mdl.diff_mea(T, a, mea0))
    Ps = float(mdl.p_star_soft(T, a)); Ab, Bb, Cb = mdl.bulk_state(mea0, a, Ps, Hh)
    tau = lim.tau_from_kl(D_A, KL_TUG)
    ct = Case(T=T, H=Hh, D_A=D_A, D_B=D_B, D_C=D_B, A_b=Ab, B_b=Bb, C_b=Cb, P_b=t.P_CO2_kPa * 1000, h=0.01,
              u_s=0.01 / tau, hydro="plug", k_gas=np.inf, K=mdl.k_eq_from_bulk(Ab, Bb, Cb), k_mult=F,
              water=float(mdl.water_conc(T, a, mea0)))
    rr = solve(ct, N=200)
    cf = val.closed_forms(ct, kl=KL_TUG)
    Ein_film = lim.E_inf_film(D_A, D_B, Bb, ct.P_b / Hh - Ab)
    recs.append(dict(zona=t.zona, T_C=t.T_C, alpha=a, P_CO2_kPa=t.P_CO2_kPa, P_star_Pa=Ps, tau_s=tau,
                     Ha=cf["Ha"], E_inf_film=Ein_film, N_2D=rr.N_mean, N_P1O=cf["N_P1O"],
                     N_DC_film=cf["N_DeCoursey"], N_DC_pen=cf["N_DeCoursey_pen"],
                     err_P1O_pct=100 * (cf["N_P1O"] / rr.N_mean - 1),
                     err_DC_film_pct=100 * (cf["N_DeCoursey"] / rr.N_mean - 1),
                     err_DC_pen_pct=100 * (cf["N_DeCoursey_pen"] / rr.N_mean - 1)))
TUG = pd.DataFrame(recs)
TUG.to_csv(os.path.join(OUT, "extension_remolcador.csv"), index=False)
print(TUG.round(3).to_string())

div = colors.LinearSegmentedColormap.from_list("div", ["#2a78d6", "#f2f1ee", "#eb6834"])
fig, axs = plt.subplots(1, 2, figsize=(12.5, 4.6), sharey=True)
for ax, col, ttl in [(axs[0], "err_film", "DeCoursey con E∞ de película (como occs E95)"),
                     (axs[1], "err_pen", "DeCoursey con E∞ de penetración (M75)")]:
    Zm = M.pivot(index="E_inf_film", columns="Ha", values=col).values
    pc = ax.pcolormesh(Has, Eis, Zm, cmap=div, norm=colors.TwoSlopeNorm(0, -35, 35), shading="nearest")
    cs_ = ax.contour(Has, Eis, Zm, levels=[-20, -10, -5, 5], colors=ps.C["ink2"], linewidths=0.8)
    ax.clabel(cs_, fmt="%d %%", fontsize=8)
    ax.set_xscale("log"); ax.set_yscale("log"); ps.logfmt(ax)
    ax.plot(luo5.Ha_fit, (luo5.Einf_fit), ".", color=ps.C["ink"], ms=4, label="Luo WWC 5 M")
    ax.plot(jet.Ha_fit, jet.Einf_fit, "x", color=ps.C["ink"], ms=5, label="Aboudheir chorro")
    for t in TUG.itertuples():
        ax.plot(t.Ha, t.E_inf_film, "*", color=ps.C["yellow"], ms=15, mec=ps.C["ink"], mew=0.8)
        ax.annotate(t.zona, (t.Ha, t.E_inf_film), xytext=(6, 4), textcoords="offset points", fontsize=9)
    ax.set_xlim(1, 1000); ax.set_ylim(3, 3000)
    ax.set_xlabel("Ha"); ax.set_title(ttl, fontsize=11)
axs[0].set_ylabel("E∞ (película)")
axs[0].legend(loc="lower right", fontsize=8)
fig.colorbar(pc, ax=axs, label="Error de DeCoursey respecto de la EDP 2D [%]", shrink=0.9)
ps.foot(fig)
fig.savefig(os.path.join(OUT, "fig_X1_mapa_error.png")); plt.close(fig)

# ------------------------------------------------------------------ X2: calentamiento interfacial (M90)
DH = 85e3          # J/mol, calor de absorción (Kim & Svendsen 2007, ~85 kJ/mol a carga baja) [verificar]
K_TH = 0.45        # W/(m K), conductividad de MEA 30 % [supuesto, verificar]
RHO_CP = 1030 * 3.6e3  # J/(m3 K) [supuesto]
EFF = np.sqrt(K_TH * RHO_CP)


def dT_interface(N_mean, tau):
    """M90 — Superficie semi-infinita con flujo de calor constante q = N (-dH) liberado junto a la
    interfase (reacción rápida, zona de reacción << capa térmica, Le >> 1): dT_i(tau) = 2 q sqrt(tau/pi)/e,
    e = sqrt(k rho c_p) (Carslaw & Jaeger 1959, §2.9). Cota superior: todo el calor se queda en el líquido."""
    return 2 * N_mean * DH * np.sqrt(tau / np.pi) / EFF


luo5["tau"] = lim.tau_from_kl(luo5.D_CO2_m2_s, luo5.kl_m_s)
luo5["dT"] = dT_interface(luo5.N_CO2_mol_m2_s, luo5.tau)
jet["dT"] = dT_interface(jet.N_exp, jet.tau)
TUG["dT"] = dT_interface(TUG.N_2D, TUG.tau_s)
Ea = 3693.0     # K, energía de activación de k2_soft 5 M (M34)
for dfx in (luo5, jet):
    pass
fig, ax = plt.subplots(figsize=(7, 4.3))
ax.plot(luo5.T_C, luo5.dT, "o", color=ps.SERIES[0], ms=6, mfc="white", mew=1.8, label="Luo 2015 WWC 5 M")
ax.plot(jet.T_K - 273.15, jet.dT, "s", color=ps.SERIES[1], ms=6, mfc="white", mew=1.8, label="Aboudheir 2002 chorro")
ax.plot(TUG.T_C, TUG.dT, "*", color=ps.C["yellow"], ms=14, mec=ps.C["ink"], mew=0.8, label="Remolcador (tope/medio/fondo)")
ax.set_xlabel("T del líquido [°C]"); ax.set_ylabel("ΔT interfase (cota superior) [K]")
ax2_txt = f"ΔT = 1 K ⇒ Δk2/k2 ≈ {100 * Ea / 313.15**2:.1f} %, ΔN/N ≈ {50 * Ea / 313.15**2:.1f} %"
ax.set_title("Calentamiento interfacial estimado (M90)\n" + ax2_txt, fontsize=10)
ax.legend(fontsize=9, loc="upper left")
ps.foot(fig)
fig.savefig(os.path.join(OUT, "fig_X2_dT_interfase.png")); plt.close(fig)
pd.DataFrame(dict(conjunto=["Luo WWC 5M", "Aboudheir chorro", "Remolcador"],
                  dT_max_K=[luo5.dT.max(), jet.dT.max(), TUG.dT.max()],
                  dT_mediana_K=[luo5.dT.median(), jet.dT.median(), TUG.dT.median()])).to_csv(
    os.path.join(OUT, "dT_interfase_resumen.csv"), index=False)
print("dT max: Luo %.2f K, chorro %.2f K, remolcador %.3f K" % (luo5.dT.max(), jet.dT.max(), TUG.dT.max()))
print("listo")
