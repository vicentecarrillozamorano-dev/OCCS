"""CHANGELOG
- 8 dic 2026: creado (entrega final IIQ3843). Caso base vs caso nuevo (parche H2).

Caso base vs caso nuevo sobre el remolcador de San Antonio (cases/tug_h2_sanantonio.json).

* Caso BASE  : occs original (k2 de Hikita E66, E_inf de película E93, DeCoursey E95).
* Caso NUEVO : parche H2 (src/occs/transport/enhancement_mcft.py): k2 intrínseco P1 y
               E_inf de penetración P2, ambos del modelo 2D del proyecto MCFT.

Para separar efectos corre también "solo P2" (E_inf de penetración con k2 de Hikita),
"solo P1" (k2 intrínseco con E_inf de película) y la sensibilidad al IC95 de k2.

Salidas
-------
proyecto_h2/resultados/caso_nuevo_parche.json        todas las cifras
proyecto_h2/figuras/fig1_evitado_vs_altura.png        figura principal (pregunta invertida)
proyecto_h2/figuras/fig2_relleno_vs_captura.png       altura de relleno, descomposición del parche
proyecto_h2/figuras/fig3_perfiles_columna.png         Ha, E, E_inf y carga a lo largo de la columna (90 %)

Uso
---
    python proyecto_h2/scripts/caso_nuevo_parche.py            # corre todo (~15 min) y grafica
    python proyecto_h2/scripts/caso_nuevo_parche.py --solo-figuras   # regrafica desde el JSON

Método de la pregunta invertida: para cada variante se barre la captura de diseño
(0,30-0,95) y se obtiene la altura TOTAL del absorbedor (E150) y la reducción neta
anual (E112). La captura y el CO2 evitado para una altura disponible H se obtienen por
interpolación monótona (PCHIP) de esa curva, que es creciente en H. Se verifica con
corridas directas en dos alturas (diferencia reportada en el JSON).
"""
from __future__ import annotations

import argparse
import json
import math
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

from occs import Case, layout, profile as pf
from occs.transport.enhancement_mcft import (
    K2_FACTOR_MCFT, K2_FACTOR_MCFT_CI95, MCFTEnhancement,
)

ROOT = Path(__file__).resolve().parents[2]
CASE_FILES = {
    "lambda_variable": ROOT / "cases" / "tug_h2_sanantonio.json",
    "lambda_const": ROOT / "cases" / "tug_h2_sanantonio_lambda_const.json",
}
OUT_JSON = ROOT / "proyecto_h2" / "resultados" / "caso_nuevo_parche.json"
FIG_DIR = ROOT / "proyecto_h2" / "figuras"

DESIGN_LOAD = 0.75
TARGETS = [0.30, 0.40, 0.50, 0.60, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95]
H_AVAILABLE = [6.0, 7.0, 8.0, 9.0, 9.6, 10.0, 11.0, 12.0, 13.0, 14.0, 14.9]


def variants() -> dict:
    """Modelos de mejora comparados. None = occs original."""
    lo, hi = K2_FACTOR_MCFT_CI95
    return {
        "base": None,
        "solo_P2_Einf_penetracion": MCFTEnhancement(k2_source="hikita"),
        "solo_P1_k2_intrinseco": MCFTEnhancement(e_inf_theory="film"),
        "parche": MCFTEnhancement(),
        "parche_k2_IC95_bajo": MCFTEnhancement(k2_factor=lo),
        "parche_k2_IC95_alto": MCFTEnhancement(k2_factor=hi),
    }


# ------------------------------------------------------------------ una corrida
def run_point(case, target: float, enh, n_cells: int | None = None) -> dict:
    spec = replace(case.off_design, design_load=DESIGN_LOAD,
                   target_capture=target, max_height=25.0, enhancement=enh)
    if n_cells is not None:
        spec = replace(spec, n_cells=n_cells)
    t0 = time.time()
    res = pf.evaluate(case, case.engine_map, case.profile, spec)
    lay = layout.evaluate(replace(case, off_design=spec), design=res.design,
                          profile_result=res)
    absorber = next(i for i in lay.items if i.name == "Absorber")
    t = res.totals
    return {
        "target_capture": target,
        "diameter_m": res.design.diameter,
        "packed_height_m": res.design.packed_height,
        "absorber_total_height_m": absorber.height,
        "capture_profile": t["capture_profile"],
        "net_reduction_profile": t["net_reduction_profile"],
        "co2_baseline_t": t["co2_baseline_t"],
        "co2_captured_t": t["co2_captured_t"],
        "co2_avoided_t": t["net_reduction_profile"] * t["co2_baseline_t"],
        "absorber_operating_t": absorber.operating_mass / 1e3,
        "seconds": time.time() - t0,
        "_spec": spec, "_design": res.design,
    }


def column_diagnostics(case, spec, design) -> dict:
    """Perfil axial de la columna de diseño a la carga de diseño, y cierre del
    balance de CO2 (verificación R8)."""
    ev = pf.ProfileEvaluator(case, case.engine_map, case.profile, spec)
    _, q = ev.quenched_gas(design.design_load)
    gas = replace(q.gas_out, n=min(q.gas_out.n, design.gas_design))
    rs = ev.rate_spec(design)
    cap, res = ev.solve_column(rs, gas)
    nodes = res.detail["nodes"]
    from occs.constants import MW
    n_in = res.detail["co2_in_mass"] / MW["CO2"]
    n_out = res.treated_gas.species_molar_flow("CO2")
    n_cap = res.co2_captured / MW["CO2"]
    gained = res.detail["n_mea"] * (res.detail["alpha_rich"] - res.detail["alpha_lean"])
    liq_share = [1.0 - nd.kg_overall / nd.k_g for nd in nodes]   # fracción de la resistencia en el líquido
    return {
        "capture_design_point": cap,
        "balance_gas_rel_error": (n_in - n_out - n_cap) / n_in,
        "balance_liquid_vs_gas_rel_error": (gained - n_cap) / n_cap,
        "z_m": [nd.z for nd in nodes],
        "loading": [nd.loading for nd in nodes],
        "T_liquid_C": [nd.T_l - 273.15 for nd in nodes],
        "hatta": [nd.hatta for nd in nodes],
        "enhancement": [nd.enhancement for nd in nodes],
        "e_infinity": [nd.e_infinity for nd in nodes],
        "liquid_resistance_share": liq_share,
        "co2_flux": [nd.n_co2_flux for nd in nodes],
        "regime": [nd.regime for nd in nodes],
        "solver": {k: res.detail.get(k) for k in ("method", "iterations", "nfev", "converged")
                   if k in res.detail},
    }


def _clean(row: dict) -> dict:
    return {k: v for k, v in row.items() if not k.startswith("_")}


def invert(rows: list[dict], h_avail: list[float]) -> list[dict]:
    """Pregunta invertida por interpolación monótona (PCHIP) en la altura total."""
    from scipy.interpolate import PchipInterpolator
    ok = sorted((r for r in rows if "error" not in r),
                key=lambda r: r["absorber_total_height_m"])
    H = np.array([r["absorber_total_height_m"] for r in ok])
    keep = np.concatenate(([True], np.diff(H) > 1e-6))      # PCHIP exige H estrictamente creciente
    H = H[keep]
    out = []
    cols = ("target_capture", "capture_profile", "net_reduction_profile", "co2_avoided_t")
    f = {c: PchipInterpolator(H, np.array([r[c] for r in ok])[keep]) for c in cols}
    for h in h_avail:
        if h < H[0] or h > H[-1]:
            out.append({"H_available_m": h, "fuera_de_rango": True})
            continue
        out.append({"H_available_m": h, **{c: float(f[c](h)) for c in cols}})
    return out


# ------------------------------------------------------------------ corrida completa
def run_all() -> dict:
    data = {"note": "Remolcador de San Antonio, 3 840 kW, perfil Menon y Chan 2022, 3 190 h/año; "
                    "diseño al 75 % de carga; occs 0.8 + parche H2",
            "design_load": DESIGN_LOAD, "k2_factor": K2_FACTOR_MCFT,
            "k2_factor_ci95": K2_FACTOR_MCFT_CI95, "sweeps": {}, "inverse": {},
            "diagnostics": {}, "grid": {}, "inverse_check": {}}
    for case_key, path in CASE_FILES.items():
        case = Case.from_json(path)
        vs = variants() if case_key == "lambda_variable" else \
            {k: v for k, v in variants().items() if k in ("base", "parche")}
        for vname, enh in vs.items():
            key = f"{case_key}/{vname}"
            rows = []
            for tc in TARGETS:
                try:
                    r = run_point(case, tc, enh)
                except RuntimeError as exc:
                    rows.append({"target_capture": tc, "error": str(exc)})
                    print(f"{key} {tc:.2f}: ERROR {exc}", flush=True)
                    continue
                print(f"{key} {tc:.2f}: Z {r['packed_height_m']:.2f} m, H {r['absorber_total_height_m']:.2f} m, "
                      f"neto {100 * r['net_reduction_profile']:.1f} % ({r['seconds']:.0f} s)", flush=True)
                if case_key == "lambda_variable" and vname in ("base", "parche") and tc in (0.70, 0.90):
                    data["diagnostics"][f"{vname}/{tc:.2f}"] = column_diagnostics(case, r["_spec"], r["_design"])
                rows.append(r)
            data["sweeps"][key] = [_clean(r) for r in rows]
            if vname in ("base", "parche", "parche_k2_IC95_bajo", "parche_k2_IC95_alto"):
                data["inverse"][key] = invert(rows, H_AVAILABLE)

    # independencia de malla: 14 celdas (las del caso, off_design.n_cells) vs 32
    case = Case.from_json(CASE_FILES["lambda_variable"])
    for vname in ("base", "parche"):
        enh = variants()[vname]
        for tc in (0.70, 0.90):
            r14 = next(r for r in data["sweeps"][f"lambda_variable/{vname}"] if r["target_capture"] == tc)
            r32 = run_point(case, tc, enh, n_cells=32)
            data["grid"][f"{vname}/{tc:.2f}"] = {
                "Z_14": r14["packed_height_m"], "Z_32": r32["packed_height_m"],
                "rel_diff_Z": r32["packed_height_m"] / r14["packed_height_m"] - 1.0,
                "net_14": r14["net_reduction_profile"], "net_32": r32["net_reduction_profile"]}
            print(f"malla {vname} {tc}: Z14 {r14['packed_height_m']:.3f}, Z32 {r32['packed_height_m']:.3f}", flush=True)

    # verificación de la interpolación inversa con corridas directas
    for vname in ("base", "parche"):
        inv = {round(x["H_available_m"], 2): x for x in data["inverse"][f"lambda_variable/{vname}"]}
        for h in (9.6, 12.0):
            x = inv.get(h)
            if not x or x.get("fuera_de_rango"):
                continue
            r = run_point(case, round(x["target_capture"], 4), variants()[vname])
            data["inverse_check"][f"{vname}/{h}"] = {
                "H_pedida": h, "H_obtenida": r["absorber_total_height_m"],
                "neto_interpolado": x["net_reduction_profile"],
                "neto_directo": r["net_reduction_profile"]}
    return data


# ------------------------------------------------------------------ figuras
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
INK, INK2 = "#191919", "#666666"


def _style(ax):
    ax.grid(True, color="#e6e6e6", linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bbbbbb")
    ax.tick_params(colors=INK2)


def figures(data: dict) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    def sweep(key):
        return [r for r in data["sweeps"][key] if "error" not in r]

    # ---- Fig. 1: CO2 evitado vs altura disponible (figura principal) -------------
    fig, ax = plt.subplots(figsize=(7.2, 4.6), dpi=200)
    for vname, color, label in (("base", BLUE, "occs original (k₂ Hikita, E∞ película)"),
                                ("parche", ORANGE, "con parche (k₂ intrínseco, E∞ penetración)")):
        rows = sweep(f"lambda_variable/{vname}")
        H = [r["absorber_total_height_m"] for r in rows]
        y = [100 * r["net_reduction_profile"] for r in rows]
        ax.plot(H, y, color=color, lw=2, marker="o", ms=5, label=label, zorder=3)
        rows_c = sweep(f"lambda_const/{vname}")
        Hc = [r["absorber_total_height_m"] for r in rows_c]
        yc = [100 * r["net_reduction_profile"] for r in rows_c]
        ax.plot(Hc, yc, color=color, lw=1.2, ls="--", zorder=2)
    if "lambda_variable/parche_k2_IC95_bajo" in data["sweeps"]:
        lo = sweep("lambda_variable/parche_k2_IC95_bajo")
        hi = sweep("lambda_variable/parche_k2_IC95_alto")
        ax.plot([r["absorber_total_height_m"] for r in lo], [100 * r["net_reduction_profile"] for r in lo],
                color=ORANGE, lw=0.8, alpha=0.6)
        ax.plot([r["absorber_total_height_m"] for r in hi], [100 * r["net_reduction_profile"] for r in hi],
                color=ORANGE, lw=0.8, alpha=0.6)
    for h, txt in ((9.6, "9,6 m: 70 % de diseño, original"), (14.9, "14,9 m: 90 % de diseño, original")):
        ax.axvline(h, color="#999999", lw=0.8, ls=":")
        ax.text(h + 0.12, 31, txt, color=INK2, fontsize=7, rotation=90, va="bottom")
    ax.set_xlabel("Altura total del absorbedor disponible a bordo, H (m)", color=INK)
    ax.set_ylabel("Reducción neta anual de CO₂ (%)", color=INK)
    ax.set_title("¿Cuánto CO₂ se evita con la altura que cabe en el remolcador?",
                 color=INK, fontsize=11, loc="left")
    ax.text(0.0, -0.27, "Remolcador de San Antonio (3 840 kW). Línea continua: λ variable; discontinua: λ constante "
            "(las dos variantes encierran\nel λ ≈ 2 del CAT 3516C). Líneas finas: k₂ con los extremos del IC95 del ajuste MCFT. "
            "Cada punto es un diseño (captura de diseño 30–95 %).",
            transform=ax.transAxes, fontsize=7, color=INK2, va="top")
    _style(ax)
    ax.legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(0.0, -0.16), ncol=2)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig1_evitado_vs_altura.png", bbox_inches="tight")
    plt.close(fig)

    # ---- Fig. 2: relleno vs captura de diseño, descomposición ---------------------
    fig, ax = plt.subplots(figsize=(7.2, 4.4), dpi=200)
    for vname, color, label in (("base", BLUE, "original"),
                                ("solo_P2_Einf_penetracion", AQUA, "solo E∞ de penetración (P2)"),
                                ("solo_P1_k2_intrinseco", YELLOW, "solo k₂ intrínseco (P1)"),
                                ("parche", ORANGE, "parche completo (P1 + P2)")):
        rows = sweep(f"lambda_variable/{vname}")
        ax.plot([100 * r["target_capture"] for r in rows], [r["packed_height_m"] for r in rows],
                color=color, lw=2, marker="o", ms=5, label=label)
    ax.set_xlabel("Captura de diseño (%)", color=INK)
    ax.set_ylabel("Altura de relleno, Z (m)", color=INK)
    ax.set_title("Altura de relleno necesaria según el modelo de mejora química",
                 color=INK, fontsize=11, loc="left")
    _style(ax)
    ax.legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(0.0, -0.16), ncol=2)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig2_relleno_vs_captura.png", bbox_inches="tight")
    plt.close(fig)

    # ---- Fig. 3: perfiles axiales a 90 % ------------------------------------------
    d = data["diagnostics"]
    if "base/0.90" in d and "parche/0.90" in d:
        fig, axs = plt.subplots(1, 3, figsize=(10, 4.4), dpi=200, sharey=False)
        for vname, color, label in (("base", BLUE, "original"), ("parche", ORANGE, "parche")):
            p = d[f"{vname}/0.90"]
            z = p["z_m"]
            axs[0].semilogx(p["hatta"], z, color=color, lw=2, label=f"Ha, {label}")
            axs[0].semilogx(p["e_infinity"], z, color=color, lw=1.2, ls="--", label=f"E∞, {label}")
            axs[1].plot([100 * s for s in p["liquid_resistance_share"]], z, color=color, lw=2, label=label)
            axs[2].plot(p["loading"], z, color=color, lw=2, label=label)
        axs[0].set_xlabel("Ha y E∞ (–)")
        axs[1].set_xlabel("Resistencia en la película del líquido (%)")
        axs[2].set_xlabel("Carga del solvente, α (mol CO₂/mol MEA)")
        axs[0].set_ylabel("Altura desde el fondo del relleno, z (m)")
        axs[2].axvline(0.42, color="#999999", lw=0.8, ls=":")
        axs[2].text(0.421, 0.2, "límite del\najuste MCFT", fontsize=7, color=INK2)
        for a in axs:
            _style(a)
        axs[0].legend(frameon=False, fontsize=7)
        axs[1].legend(frameon=False, fontsize=7)
        fig.suptitle("Columna de diseño con 90 % de captura, a la carga de diseño (75 %)",
                     x=0.01, ha="left", fontsize=11, color=INK)
        fig.tight_layout()
        fig.savefig(FIG_DIR / "fig3_perfiles_columna.png", bbox_inches="tight")
        plt.close(fig)


def tables(data: dict) -> str:
    """Tablas de resultados en Markdown (solo cifras, con su origen), para resultados.md."""
    S = data["sweeps"]

    def row(k, tc):
        return next(r for r in S[k] if r.get("target_capture") == tc and "error" not in r)

    def pct(a, b):
        return f"{100 * (a / b - 1):+.1f} %".replace(".", ",")

    def n(x, d=2):
        return f"{x:.{d}f}".replace(".", ",")

    L = ["# Tablas de resultados: caso base vs caso nuevo (generadas por `caso_nuevo_parche.py`)", "",
         "*Origen: `proyecto_h2/resultados/caso_nuevo_parche.json`. Remolcador de San Antonio, 3 840 kW, diseño al 75 % "
         "de carga, 3 190 h/año. Archivo generado automáticamente: no editar a mano.*", ""]
    for case_key, title in (("lambda_variable", "λ variable (caso `tug_h2_sanantonio.json`)"),
                            ("lambda_const", "λ constante (caso `tug_h2_sanantonio_lambda_const.json`)")):
        L += [f"## T{1 if case_key == 'lambda_variable' else 2}. Original vs parche, {title}", "",
              "| Captura de diseño | Z original (m) | Z parche (m) | ΔZ | H original (m) | H parche (m) | ΔH | "
              "Neto original | Neto parche | Evitado original (t/año) | Evitado parche (t/año) | Masa absorbedor original → parche (t) |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for tc in TARGETS:
            try:
                b, p = row(f"{case_key}/base", tc), row(f"{case_key}/parche", tc)
            except StopIteration:
                continue
            L.append(f"| {int(round(100 * tc))} % | {n(b['packed_height_m'])} | {n(p['packed_height_m'])} | "
                     f"{pct(p['packed_height_m'], b['packed_height_m'])} | {n(b['absorber_total_height_m'])} | "
                     f"{n(p['absorber_total_height_m'])} | {pct(p['absorber_total_height_m'], b['absorber_total_height_m'])} | "
                     f"{n(100 * b['net_reduction_profile'], 1)} % | {n(100 * p['net_reduction_profile'], 1)} % | "
                     f"{b['co2_avoided_t']:.0f} | {p['co2_avoided_t']:.0f} | "
                     f"{n(b['absorber_operating_t'], 1)} → {n(p['absorber_operating_t'], 1)} |")
        L.append("")
    L += ["## T3. Descomposición del parche: altura de relleno Z (m) y cambio respecto del original (λ variable)", "",
          "| Captura de diseño | Original | Solo P2 (E∞ penetración) | Solo P1 (k₂ intrínseco) | P1 + P2 | "
          "P1 + P2, k₂ IC95 bajo (×1,43) | P1 + P2, k₂ IC95 alto (×1,86) |", "|---|---|---|---|---|---|---|"]
    for tc in TARGETS:
        b = row("lambda_variable/base", tc)
        cells = [f"{n(b['packed_height_m'])}"]
        for v in ("solo_P2_Einf_penetracion", "solo_P1_k2_intrinseco", "parche",
                  "parche_k2_IC95_bajo", "parche_k2_IC95_alto"):
            r = row(f"lambda_variable/{v}", tc)
            cells.append(f"{n(r['packed_height_m'])} ({pct(r['packed_height_m'], b['packed_height_m'])})")
        L.append(f"| {int(round(100 * tc))} % | " + " | ".join(cells) + " |")
    L += ["", "## T4. Pregunta invertida: con la altura disponible H, cuánto se evita (λ variable; entre paréntesis, λ constante)", "",
          "| H disponible (m) | Captura de diseño, original | Neto original | Evitado original (t/año) | "
          "Captura de diseño, parche | Neto parche | Evitado parche (t/año) |", "|---|---|---|---|---|---|---|"]
    inv = {k: {round(x["H_available_m"], 2): x for x in v} for k, v in data["inverse"].items()}
    for h in H_AVAILABLE:
        cells = []
        for v in ("base", "parche"):
            x, xc = inv[f"lambda_variable/{v}"][round(h, 2)], inv[f"lambda_const/{v}"][round(h, 2)]
            if x.get("fuera_de_rango"):
                cells += ["fuera del barrido"] * 3
                continue
            cells += [f"{n(100 * x['target_capture'], 0)} %",
                      f"{n(100 * x['net_reduction_profile'], 1)} % ({n(100 * xc['net_reduction_profile'], 1)} %)"
                      if not xc.get("fuera_de_rango") else f"{n(100 * x['net_reduction_profile'], 1)} %",
                      f"{x['co2_avoided_t']:.0f} ({xc['co2_avoided_t']:.0f})" if not xc.get("fuera_de_rango")
                      else f"{x['co2_avoided_t']:.0f}"]
        L.append(f"| {n(h, 1)} | " + " | ".join(cells) + " |")
    L += ["", "*Fuera del barrido:* la altura pedida es menor que la del diseño con 30 % de captura o mayor que la del "
          "diseño con 95 %.", "", "## T5. Verificación", "",
          "| Verificación | Original | Parche |", "|---|---|---|"]
    d = data["diagnostics"]
    for tc in ("0.70", "0.90"):
        L.append(f"| Balance de CO₂ del gas, columna de diseño {tc[2:]} % (error relativo) | "
                 f"{d['base/' + tc]['balance_gas_rel_error']:.1e} | {d['parche/' + tc]['balance_gas_rel_error']:.1e} |")
        L.append(f"| Líquido que gana vs gas que pierde, {tc[2:]} % (error relativo) | "
                 f"{d['base/' + tc]['balance_liquid_vs_gas_rel_error']:.1e} | {d['parche/' + tc]['balance_liquid_vs_gas_rel_error']:.1e} |")
    for tc in ("0.70", "0.90"):
        g_b, g_p = data["grid"][f"base/{tc}"], data["grid"][f"parche/{tc}"]
        L.append(f"| Malla 14 → 32 celdas, Z a {tc[2:]} % | {n(g_b['Z_14'])} → {n(g_b['Z_32'])} m "
                 f"({pct(g_b['Z_32'], g_b['Z_14'])}) | {n(g_p['Z_14'])} → {n(g_p['Z_32'])} m ({pct(g_p['Z_32'], g_p['Z_14'])}) |")
    for tc in ("0.70", "0.90"):
        pb, pp = d[f"base/{tc}"], d[f"parche/{tc}"]
        L.append(f"| Columna de diseño {tc[2:]} %: Ha (mín–máx) / E∞ mín / α máx / resistencia del líquido | "
                 f"{min(pb['hatta']):.0f}–{max(pb['hatta']):.0f} / {min(pb['e_infinity']):.0f} / {n(max(pb['loading']), 3)} / "
                 f"{100 * min(pb['liquid_resistance_share']):.0f}–{100 * max(pb['liquid_resistance_share']):.0f} % | "
                 f"{min(pp['hatta']):.0f}–{max(pp['hatta']):.0f} / {min(pp['e_infinity']):.0f} / {n(max(pp['loading']), 3)} / "
                 f"{100 * min(pp['liquid_resistance_share']):.0f}–{100 * max(pp['liquid_resistance_share']):.0f} % |")
    for k, c in data["inverse_check"].items():
        L.append(f"| Pregunta invertida, {k.replace('/', ', H = ').replace('.', ',')} m: altura obtenida / neto interpolado vs directo | "
                 + (f"{n(c['H_obtenida'])} m / {n(100 * c['neto_interpolado'], 2)} vs {n(100 * c['neto_directo'], 2)} % | — |"
                    if k.startswith("base") else
                    f"— | {n(c['H_obtenida'])} m / {n(100 * c['neto_interpolado'], 2)} vs {n(100 * c['neto_directo'], 2)} % |"))
    L.append("")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--solo-figuras", action="store_true")
    a = ap.parse_args()
    if a.solo_figuras:
        data = json.loads(OUT_JSON.read_text(encoding="utf-8"))
    else:
        data = run_all()
        OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
        OUT_JSON.write_text(json.dumps(data, indent=1, default=float), encoding="utf-8")
        print(f"escrito {OUT_JSON}")
    figures(data)
    print(f"figuras en {FIG_DIR}")
    md = OUT_JSON.with_name("tablas_caso_nuevo.md")
    md.write_text(tables(data), encoding="utf-8")
    print(f"tablas en {md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
