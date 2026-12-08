"""
Validación contra datos experimentales (MODELO_MCFT.md §7).

Pasos
  1. Luo 2015 (WWC, 5 M y 1 M): reproducir el resultado del artículo (fórmula pseudo-1.er orden +
     cinética "soft"), correr la EDP 2D con la misma cinética y re-ajustar k2 con la EDP 2D (M35).
  2. Aboudheir 2002 (chorro laminar, 5 M): validación independiente (otro aparato, otro laboratorio).
  3. Dugas & Rochelle 2011 (WWC, 7 m): validación independiente y extrapolación a 80–100 °C.
Salidas en proyecto_mcft/resultados/: CSV por conjunto, tabla_resumen.csv, ajuste_cinetica.json y
figuras fig_D1…fig_D4.
Uso:  python scripts/validacion.py      (≈ 3 min en 2 núcleos)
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
from mcft import plotstyle as ps  # noqa: E402
from mcft import validate as val  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "resultados")
os.makedirs(OUT, exist_ok=True)
ps.apply()
summary = []


def add(dataset, method, pred, exp, note=""):
    m = np.isfinite(pred)
    summary.append(dict(conjunto=dataset, metodo=method, n=int(m.sum()),
                        AAD_pct=round(val.aad(pred[m], exp[m]), 1), sesgo_pct=round(val.bias(pred[m], exp[m]), 1),
                        nota=note))


# ============================================================ 1. Luo 2015
luo = {}
for conc in ["5M", "1M"]:
    d = dat.load_luo(conc)
    cs = [dat.luo_case(r) for r in d.itertuples()]
    cf = pd.DataFrame([val.closed_forms(c, kl=r.kl_m_s) for c, r in zip(cs, d.itertuples())])
    d = pd.concat([d, cf], axis=1)
    out = val.run_cases(cs); d["N_2D_luo"] = out[:, 0]; d["balance"] = out[:, 1] / out[:, 0] - 1
    outp = val.run_cases([replace(c, hydro="plug") for c in cs]); d["N_pen_luo"] = outp[:, 0]
    exp = d.N_CO2_mol_m2_s.values
    add(f"Luo 2015 WWC {conc}", "Fórmula pseudo-1.er orden (Luo ec. 9) + k2 soft", d.N_P1O.values, exp,
        "reproducción del artículo")
    add(f"Luo 2015 WWC {conc}", "EDP 2D (Nusselt) + k2 soft", d.N_2D_luo.values, exp)
    add(f"Luo 2015 WWC {conc}", "Penetración (flujo pistón) + k2 soft", d.N_pen_luo.values, exp, "modelo de Luo §5")
    add(f"Luo 2015 WWC {conc}", "DeCoursey (E∞ película) + k2 soft", d.N_DeCoursey.values, exp)
    luo[conc] = (d, cs)

# re-ajuste con la EDP 2D sobre 5 M (72 puntos)
d5, cs5 = luo["5M"]
p, sd, _ = val.fit_kinetics(cs5, d5.N_CO2_mol_m2_s.values, n_par=1, verbose=False)
F = float(np.exp(p[0]))
fit = dict(parametro="ln f (k2 = f * k2_soft,5M)", valor=float(p[0]), desv_est=float(sd[0]), factor=F,
           factor_IC95=[float(np.exp(p[0] - 1.96 * sd[0])), float(np.exp(p[0] + 1.96 * sd[0]))],
           datos="Luo 2015 WWC 5 M (72 puntos)", modelo="EDP 2D Nusselt, h = 0,10 m")
json.dump(fit, open(os.path.join(OUT, "ajuste_cinetica.json"), "w"), indent=2, ensure_ascii=False)
print("factor de re-ajuste k2 =", round(F, 3), "±", round(sd[0], 3), "(en ln)")
for conc in ["5M", "1M"]:
    d, cs = luo[conc]
    csF = [replace(c, k_mult=F) for c in cs]
    d["N_2D_fit"] = val.run_cases(csF)[:, 0]
    cfF = pd.DataFrame([val.closed_forms(c, kl=r.kl_m_s) for c, r in zip(csF, d.itertuples())])
    d["N_DC_fit"] = cfF.N_DeCoursey.values; d["N_DCpen_fit"] = cfF.N_DeCoursey_pen.values
    d["Ha_fit"] = cfF.Ha.values; d["Einf_fit"] = cfF.E_inf.values; d["Einfpen_fit"] = cfF.E_inf_pen.values
    exp = d.N_CO2_mol_m2_s.values
    add(f"Luo 2015 WWC {conc}", "EDP 2D (Nusselt) + k2 re-ajustado", d.N_2D_fit.values, exp,
        "ajuste" if conc == "5M" else "predicción (k2 de 5 M no aplica a 1 M)")
    d.to_csv(os.path.join(OUT, f"val_luo2015_{conc}.csv"), index=False)

# sensibilidad a la altura supuesta de la WWC de Luo (h = 0,05 / 0,10 / 0,20 m)
sens = []
for h in [0.05, 0.10, 0.20]:
    cs_h = [replace(dat.luo_case(r, h=h), k_mult=F) for r in d5.itertuples()]
    Nh = val.run_cases(cs_h)[:, 0]
    sens.append(dict(h_m=h, AAD_pct=val.aad(Nh, d5.N_CO2_mol_m2_s), delta_um_med=np.median([c.delta for c in cs_h]) * 1e6))
pd.DataFrame(sens).to_csv(os.path.join(OUT, "sensibilidad_h_wwc.csv"), index=False)
print(pd.DataFrame(sens))

# ============================================================ 2. Aboudheir (chorro laminar)
ja = dat.load_aboudheir()
for tag, f in [("luo", 1.0), ("fit", F)]:
    cs = [replace(dat.aboudheir_case(r), k_mult=f) for r in ja.itertuples()]
    out = val.run_cases(cs); ja[f"N_2D_{tag}"] = out[:, 0]
    cf = pd.DataFrame([val.closed_forms(c) for c in cs])
    ja[f"N_P1O_{tag}"] = cf.N_P1O.values; ja[f"N_DC_{tag}"] = cf.N_DeCoursey.values
    ja[f"N_DCpen_{tag}"] = cf.N_DeCoursey_pen.values; ja[f"Ha_{tag}"] = cf.Ha.values; ja[f"Einf_{tag}"] = cf.E_inf.values; ja[f"Einfpen_{tag}"] = cf.E_inf_pen.values
ja.to_csv(os.path.join(OUT, "val_aboudheir2002.csv"), index=False)
exp = ja.N_exp.values
for sub, m in [("α ≤ 0,30", ja.alpha.values <= 0.31), ("todos", np.ones(len(ja), bool))]:
    for tag, lab in [("luo", "k2 soft (Luo)"), ("fit", "k2 re-ajustado")]:
        add(f"Aboudheir 2002 chorro, {sub}", f"EDP 2D + {lab}", ja[f"N_2D_{tag}"].values[m], exp[m], "independiente")
        add(f"Aboudheir 2002 chorro, {sub}", f"Pseudo-1.er orden + {lab}", ja[f"N_P1O_{tag}"].values[m], exp[m])
        add(f"Aboudheir 2002 chorro, {sub}", f"DeCoursey (E∞ película) + {lab}", ja[f"N_DC_{tag}"].values[m], exp[m])
        add(f"Aboudheir 2002 chorro, {sub}", f"DeCoursey (E∞ penetración) + {lab}", ja[f"N_DCpen_{tag}"].values[m], exp[m])

# ============================================================ 3. Dugas & Rochelle (WWC 7 m)
dg = dat.load_dugas(7)
for tag, f in [("luo", 1.0), ("fit", F)]:
    cs = [replace(dat.dugas_case(r), k_mult=f) for r in dg.itertuples()]
    out = val.run_cases(cs)
    dP = np.array([c.P_b - c.A_b * c.H for c in cs])
    dg[f"kg_2D_{tag}"] = out[:, 0] / dP
    cf = pd.DataFrame([val.closed_forms(c, kl=r.kl0_m_s) for c, r in zip(cs, dg.itertuples())])
    dg[f"kg_P1O_{tag}"] = cf.N_P1O.values / dP
    dg[f"Ha_{tag}"] = cf.Ha.values; dg[f"Einf_{tag}"] = cf.E_inf_pen.values
    dg[f"B_b"] = [c.B_b for c in cs]
dg.to_csv(os.path.join(OUT, "val_dugas2011_7m.csv"), index=False)
exp = dg.kg_prime_mol_s_Pa_m2.values
for sub, m in [("40–60 °C, α < 0,45", (dg.T_C <= 60).values & (dg.alpha < 0.45).values),
               ("80–100 °C (extrapolación)", (dg.T_C >= 80).values),
               ("α ≈ 0,50", (dg.alpha > 0.45).values)]:
    for tag, lab in [("luo", "k2 soft (Luo)"), ("fit", "k2 re-ajustado")]:
        add(f"Dugas 2011 WWC 7 m, {sub}", f"EDP 2D + {lab}", dg[f"kg_2D_{tag}"].values[m], exp[m], "independiente")
        add(f"Dugas 2011 WWC 7 m, {sub}", f"Pseudo-1.er orden + {lab}", dg[f"kg_P1O_{tag}"].values[m], exp[m])

S = pd.DataFrame(summary)
S.to_csv(os.path.join(OUT, "tabla_resumen.csv"), index=False)
print(S.to_string())

# ============================================================ FIGURAS
d5 = luo["5M"][0]
groups = [(0.0, "α = 0"), (0.1, "α ≈ 0,1"), (0.3, "α ≈ 0,3"), (0.4, "α ≈ 0,4")]


def scatter_groups(ax, x, y, alpha_vals):
    for i, (a, lab) in enumerate(groups):
        m = np.abs(alpha_vals - a) < 0.06
        ax.plot(x[m] * 1e3, y[m] * 1e3, "o", color=ps.SERIES[i], ms=6, mfc="white", mew=1.8, label=lab)


fig, axs = plt.subplots(1, 3, figsize=(14, 4.4), sharey=True)
titles = ["(a) Artículo: pseudo-1.er orden + k2 de Luo",
          "(b) EDP 2D + k2 de Luo (sin re-ajuste)",
          f"(c) EDP 2D + k2 re-ajustado (×{F:.2f})"]
cols = ["N_P1O", "N_2D_luo", "N_2D_fit"]
exp5 = d5.N_CO2_mol_m2_s.values
for ax, t, ccol in zip(axs, titles, cols):
    ps.parity(ax, 0.3, 40)
    scatter_groups(ax, exp5, d5[ccol].values, d5.alpha.values)
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(0.3, 40); ax.set_ylim(0.3, 40); ps.logfmt(ax)
    ax.set_title(t, fontsize=11)
    ax.text(0.97, 0.04, f"AAD = {val.aad(d5[ccol], exp5):.1f} %\nsesgo = {val.bias(d5[ccol], exp5):+.1f} %",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=10, color=ps.C["ink"])
    ax.set_xlabel("N experimental [mmol m⁻² s⁻¹]")
axs[0].set_ylabel("N calculado [mmol m⁻² s⁻¹]")
axs[0].legend(loc="upper left", title="Luo 2015, WWC 5 M", title_fontsize=10)
ps.foot(fig)
fig.savefig(os.path.join(OUT, "fig_D1_paridad_luo5M.png")); plt.close(fig)

# D2: chorro laminar — N vs tiempo de contacto por serie (T, α) y paridad
fig, axs = plt.subplots(1, 2, figsize=(12, 4.4))
ja["T_r"] = (ja.T_K - 273.15).round(0)
sel = [(20, 0.0139), (30, 0.0996), (30, 0.3015), (30, 0.4725), (60, 0.0126)]
for i, (T, a) in enumerate(sel):
    g = ja[(ja.table == "F.1") & (ja.T_r == T) & (np.abs(ja.alpha - a) < 1e-3)].sort_values("tau")
    col = ps.SERIES[i]
    axs[0].plot(g.tau * 1e3, g.N_exp * 1e3, "o", color=col, ms=7, mfc="white", mew=2)
    axs[0].plot(g.tau * 1e3, g.N_2D_fit * 1e3, "-", color=col, lw=1.6, label=f"{T:.0f} °C, α = {a:.2f}")
axs[0].set_xlabel("Tiempo de contacto τ [ms]"); axs[0].set_ylabel("N̄ [mmol m⁻² s⁻¹]")
axs[0].set_title("Aboudheir (2002): puntos = datos, líneas = EDP 2D", fontsize=11)
axs[0].legend(fontsize=9, loc="center right"); axs[0].set_ylim(0, 420)
ps.parity(axs[1], 15, 450)
for j, (ccol, lab, mk) in enumerate([("N_2D_fit", "EDP 2D", "o"), ("N_DC_fit", "DeCoursey (E∞ película)", "s"),
                                     ("N_P1O_fit", "Pseudo-1.er orden", "^")]):
    axs[1].plot(ja.N_exp * 1e3, ja[ccol] * 1e3, mk, color=ps.SERIES[j], ms=6, mfc="white", mew=1.6, label=lab)
hi = ja.alpha > 0.45
axs[1].plot(ja.N_exp[hi] * 1e3, ja.N_2D_fit[hi] * 1e3, "o", color=ps.C["ink2"], ms=11, mfc="none", mew=1.0,
            label="α ≈ 0,47 (fuera de rango)")
axs[1].set_xscale("log"); axs[1].set_yscale("log"); axs[1].set_xlim(15, 450); axs[1].set_ylim(15, 450)
ps.logfmt(axs[1])
axs[1].set_xlabel("N̄ experimental [mmol m⁻² s⁻¹]"); axs[1].set_ylabel("N̄ calculado")
axs[1].set_title("Paridad (k2 re-ajustado; validación independiente)", fontsize=11)
axs[1].legend(fontsize=9, loc="upper left")
ps.foot(fig)
fig.savefig(os.path.join(OUT, "fig_D2_chorro_aboudheir.png")); plt.close(fig)

# D3: cociente predicho/medido vs carga (tres conjuntos, EDP 2D re-ajustada)
fig, ax = plt.subplots(figsize=(7.2, 4.4))
ax.axhspan(0.8, 1.2, color=ps.C["grid"], alpha=0.6, lw=0)
ax.axhline(1.0, color=ps.C["ink2"], lw=1.0)
ax.plot(d5.alpha, d5.N_2D_fit / d5.N_CO2_mol_m2_s, "o", color=ps.SERIES[0], ms=6, mfc="white", mew=1.8,
        label="Luo 2015, WWC 5 M (ajuste)")
ax.plot(ja.alpha, ja.N_2D_fit / ja.N_exp, "s", color=ps.SERIES[1], ms=6, mfc="white", mew=1.8,
        label="Aboudheir 2002, chorro 5 M")
ax.plot(dg.alpha, dg.kg_2D_fit / dg.kg_prime_mol_s_Pa_m2, "^", color=ps.SERIES[2], ms=7, mfc="white", mew=1.8,
        label="Dugas 2011, WWC 7 m (k_g')")
ax.axvline(0.42, color=ps.C["ink2"], ls=":", lw=1.2)
ax.text(0.425, 1.75, "límite de la especiación\nagrupada (bicarbonato)", fontsize=9, color=ps.C["ink2"])
ax.set_xlabel("Carga α [mol CO₂/mol MEA]"); ax.set_ylabel("Calculado / medido")
ax.set_ylim(0, 2.0); ax.legend(loc="lower left", fontsize=9)
ax.set_title("EDP 2D con k2 re-ajustado: desempeño por carga", fontsize=11)
ps.foot(fig)
fig.savefig(os.path.join(OUT, "fig_D3_ratio_vs_carga.png")); plt.close(fig)

# D4: Dugas, k_g' vs carga por temperatura
fig, ax = plt.subplots(figsize=(7.2, 4.4))
for i, T in enumerate([40, 60, 80, 100]):
    g = dg[dg.T_C == T].sort_values("alpha"); col = ps.SERIES[i]
    ax.semilogy(g.alpha, g.kg_prime_mol_s_Pa_m2 * 1e6, "o", color=col, ms=7, mfc="white", mew=2)
    ax.semilogy(g.alpha, g.kg_2D_fit * 1e6, "-", color=col, lw=1.6, label=f"{T} °C")
ax.set_xlabel("Carga α [mol CO₂/mol MEA]"); ax.set_ylabel("k_g' [10⁻⁶ mol Pa⁻¹ m⁻² s⁻¹]")
ax.set_title("Dugas & Rochelle (2011), 7 m MEA: puntos = datos, líneas = EDP 2D", fontsize=11)
ax.legend(title="T", loc="lower left")
ps.foot(fig)
fig.savefig(os.path.join(OUT, "fig_D4_dugas.png")); plt.close(fig)
print("listo")
