# Estado — Frente 3: Proyecto MCFT (IIQ3003)

*Actualizado: 7 dic 2026 — **frente cerrado**. Informe final y notebook entregados el 27 nov (Canvas).*

## Changelog
- **27–28 nov 2026 — entrega final.** Informe en LaTeX (`informe/`) y notebook único
  (`MCFT_notebook_completo.ipynb`) entregados junto con el paper de Luo et al. (2015). Plazo movido a las
  21:00; entregado a tiempo. Commit `29112ca` en `proyecto-MCFT` ("[MCFT] Informe final + notebook completo").
- **19 nov 2026 — presentación final (sección 3)** con las láminas v2 (22 láminas; foco en modelación y
  reproducción del artículo, validación externa como extra). Figuras P1–P9 de `scripts/figuras_presentacion.py`.
- **18 nov 2026 — sesión 1:** modelo 2D, solver, verificación, validación y primeras láminas.

## Fechas
- Presentación final: 19 nov — **hecha**.
- Informe final + respaldos: 27 nov — **entregado**. Nota: pendiente.

## Entregables finales (todos en `proyecto_mcft/`)
| Archivo | Qué es |
|---|---|
| `informe/main.tex`, `informe/refs.bib`, `informe/figs/` | Informe final (LaTeX, biblatex-apa + biber). `main.pdf` se genera al compilar (no se versiona por `.gitignore`) |
| `informe/informe_overleaf.zip` | Versión inicial para Overleaf (obsoleta: el informe final se editó en VS Code + MiKTeX) |
| `MCFT_notebook_completo.ipynb` | **Código entregado**: todo el proyecto en un solo notebook (datos embebidos, modelo, solver, verificación, validación, extensiones y figuras). Ejecuta en ~5 min; resultados idénticos a los scripts; salidas en `resultados_nb/` |
| `mcft/`, `scripts/`, `MCFT_resultados.ipynb` | Paquete y scripts originales (referencia; no se entregaron) |
| `resultados/` | CSV y figuras de los scripts (fig_V*, fig_D*, fig_R*, fig_X*, fig_P*) |
| `MODELO_MCFT.md` | Ecuaciones M01–M90, supuestos, decisiones y mapa ecuación → código |
| `entregables/` | Guiones de la presentación (`guion_detallado.md` con anexo de preguntas) |

Láminas finales: https://claude.ai/artifact/Ra2mQF97gNcY1wgs37oNYz

## Estructura y decisiones del informe final
- Secciones: resumen ejecutivo · 1 Introducción (relevancia; ecuaciones: fenómeno, supuestos S1–S9 con su
  implicación matemática, derivación desde BSL, velocidad, cinética, CB/CI, salidas, tabla de ecuaciones
  auxiliares, fórmulas cerradas) · 2 Modelación computacional (método, malla exponencial, balance por celda,
  interfase, integración; **2.2 síntesis del sistema que resuelve el solver**; configuración; resultados;
  comparación con el artículo; extensiones) · 3 Conclusiones · Código · Referencias · Declaración de uso de IA.
- Lenguaje simplificado por Vicente en las secciones numéricas (menos tecnicismo, mismos resultados).
- Sin referencias al repositorio ni autocita: el código se menciona como "cuaderno de Jupyter adjunto".
- Figura nueva: esquema del sistema físico (`informe/figs/fig_esquema_pelicula.png`, extraída de la lámina 5).
- Citas agregadas: Anderson (1995) y Thompson et al. (1985) para la malla exponencial; Ganesan et al. (2026)
  para la vigencia del artículo (rúbrica 2.1).

## Resultados clave (para la tesis y futuras consultas)
- Verificación: Higbie 3e-5; Danckwerts ≤ 8e-4; E∞ 1,5e-4; Sh∞ 3,414; balance ≤ 1e-10; orden 2,00;
  N = 120 celdas → error < 0,1 %.
- **Agotamiento de MEA en la interfase:** queda 16–98 % de B_b en los 72 experimentos de Luo (Luo supone < 10 %).
- Luo 5 M: pseudo-1.er orden + k₂ de Luo AAD 8,6 % (reproducción); EDP + k₂ de Luo 18,1 % (sesgo −15 %);
  **EDP + k₂ × 1,63 (IC95 1,43–1,86): 13,2 %, sesgo 0**.
- Fig. 16 de Luo: la EDP se satura en el máximo de reacción instantánea (≈ 0,056 mol m⁻² s⁻¹); la curva de Luo lo
  supera con el τ de su WWC ⇒ parámetros no reportados. Perfiles Figs. 10–13: misma inconsistencia (con τ/20 se
  acercan).
- Validación independiente: Aboudheir (α ≤ 0,3) AAD 9,3 %, sesgo +2,1 %; Dugas 40–60 °C 14 %; 80–100 °C −35 %;
  α ≈ 0,5 falla (bicarbonato).
- DeCoursey con E∞ de película: hasta −29 %; con E∞ de penetración: ≤ 5 %.
- Remolcador (fondo de la columna): pseudo-1.er orden +30 %; DeCoursey +1/+8 %.
- ΔT de interfase ≤ 1,8 K (Luo) ⇒ ≈ 3 % en el flujo; ≤ 0,27 K en el remolcador.

## Para el Magíster (contrato de integración)
- Recomendación para `transport/enhancement.py`: **k₂ intrínseco (× 1,63) + DeCoursey con E∞ de penetración**
  (M75), en lugar de E∞ de película. En el fondo rico del remolcador, pseudo-1.er orden sobrestima el flujo en 30 %
  y subdimensionaría la columna.
- Pendiente de integración (no hecho en el curso): tabla de corrección E_2D/E_DeCoursey (caso V4) y
  `enhancement_2d()`; registrar E-tag en occs. No se tocó `src/occs`.

## Trabajo futuro (no se hará en el curso)
- Ecuación de energía acoplada en (y, z) para confirmar M90.
- Especiación con bicarbonato (α > 0,42).
- Validación con Dang & Rochelle (2003), Puxty et al. (2010) y Ganesan et al. (2026).
- Jacobiano analítico; altura de la WWC de Luo (h = 0,10 m es supuesto, sensibilidad nula).

## Bitácora numérica
1. LMPCO2 de Luo = fuerza impulsora (P − P*), no la presión del gas → P_b = LMPCO2 + LMP*.
2. Suplemento 1 M: 35/55 filas inconsistentes (error del .doc) → filtro D5.
3. Cinética termolecular de Luo subestima k_obs 5 M cargado × 2–3 → caso base: cinética "soft".
4. Rigidez extrema (k ≥ 1e6): avisos del Jacobiano numérico, sin efecto en la solución.
5. Singularidad en z = 0: primer paso 1e-10 h y flujo medio integrado como EDO adicional.
6. Notebook único: corridas en serie (ProcessPoolExecutor falla en Jupyter/Windows); resultados idénticos.

## Notas operativas
- Compilar el informe: `pdflatex main` → `biber main` → `pdflatex main` ×2 (en `informe/`). En VS Code,
  LaTeX Workshop está configurado sin autocompilación.
- Al editar archivos desde Cowork, cerrar VS Code por completo antes: dos veces sobrescribió la versión
  escrita por Claude con un búfer antiguo.
