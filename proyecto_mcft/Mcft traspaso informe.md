# MCFT — Traspaso para redactar el informe final (LaTeX)

*Escrito el 27 nov 2026 por la sesión del agente de modelación (Cowork). Entrega: **viernes 27 nov, 18:00, Canvas** (informe + respaldos digitales).*

## Dónde está todo (repo occs, rama `proyecto-MCFT`, carpeta `proyecto_mcft/`)
- `MODELO_MCFT.md` (v1.1): ecuaciones M01–M90 con fuente y validez, supuestos S1–S9, decisiones D1–D5, verificación, validación, extensiones, §10 tabla de seguimiento (qué ecuación se usa y dónde), referencias APA. **Fuente principal del informe.**
- `ESTADO.md`: estado al 18 nov (falta registrar lo de esta nota).
- `mcft/`: código (`model.py`, `solver.py`, `limits.py`, `data.py`, `validate.py`, `plotstyle.py`) + `data/` (CSV + `FUENTES.md`).
- `scripts/`: `verificacion.py`, `validacion.py`, `perfiles_y_extensiones.py`, `figuras_presentacion.py` (figuras P1–P9).
- `resultados/`: CSV y figuras (fig_V*, fig_D*, fig_R*, fig_X*, fig_P*). `tabla_resumen.csv` tiene todos los AAD/sesgos.
- `entregables/`: `guion_pauta.md`, `guion_detallado.md` (con anexo de 11 preguntas y respuestas), `guion_presentacion_final.md` (obsoleto).
- Láminas finales (22): https://claude.ai/artifact/Ra2mQF97gNcY1wgs37oNYz

## Avances de la sesión del 19 nov (no están en ESTADO.md)
1. Láminas reestructuradas v2: foco en modelación + reproducción del artículo; validación externa como extra; lámina de ecuaciones discretizadas.
2. Figuras nuevas P1–P9 (`scripts/figuras_presentacion.py`): malla, convergencia (Richardson), verificación con ejes explicados, campos 2D (CO₂ azul / MEA naranja), MEA a la salida para 0,7/4,3/9,3/14,3 kPa (94/68/43/30 % en la superficie), reproducción Fig. 16 de Luo, paridad, DeCoursey simplificado, ΔT solo Luo (máx 1,8 K).
3. **Hallazgo Fig. 16 (Luo, MEA 5 M sin carga, 25 °C):** la recta pseudo-1.er orden coincide; nuestra EDP se curva antes y se satura en el máximo físico de reacción instantánea (E∞·k_L·A_i ≈ 0,056 mol m⁻² s⁻¹); la curva de penetración de Luo supera ese máximo con el τ de su propia WWC (0,96 s) ⇒ usaron parámetros no reportados (CSV: `resultados/reproduccion_fig16_luo.csv`).
4. **Perfiles de Luo (Figs. 10–13) vs EDP:** Luo no mide concentraciones (solo flujo). Con τ de su WWC, nuestra MEA interfacial cae 6 % (Fig. 10), 12 % (Fig. 11), 61 % (Fig. 12, 5 M 15 kPa) y 85 % (Fig. 13, 1 M α 0,4 15 kPa); Luo reporta <5 %, <5 %, "pseudo-1.er orden" y ~40 %. Con τ/20 (~0,03–0,05 s) se acerca (1/2/18/32 %) ⇒ misma inconsistencia de parámetros. DeCoursey con su WWC también predice ~50 % a 15 kPa.
5. Respuestas preparadas: Richardson (N̄∞ ≈ N̄₂N + (N̄₂N − N̄N)/3), verificación ≠ validación, reajuste de k₂ (least_squares sobre Σ[ln(N_EDP/N_exp)]², 1 parámetro ln f = 0,489 ± 0,067, f = 1,63, IC95 1,43–1,86; corrección de activación −0,5 ± 0,45 kK no significativa), ΔT (Carslaw–Jaeger, cota superior).

## Números clave
δ ≈ 240 µm; zona de reacción 0,1–1 µm; Pe_z ~ 10⁷ · N = 120 celdas, 1.ª celda ~0,01 µm, orden 2,00, error < 0,1 % · Higbie 3e-5, Danckwerts ≤ 8e-4, E∞ 1,5e-4, Sh∞ 3,414, balance ≤ 1e-10 · Luo 5 M (72 pts): fórmula P1O 8,6 %; EDP + k₂ Luo 18,1 % (sesgo −15,2); EDP + k₂ ×1,63 13,2 % (sesgo 0) · Nusselt vs penetración ≤ 4,7e-4 · MEA interfacial 16–98 % · Aboudheir α ≤ 0,3: 9,3 % (+2,1); Dugas 40–60 °C 14 %; 80–100 °C −35 %; α ≈ 0,5 falla · DeCoursey E∞ película hasta −29 %, penetración ≤ 5 % · remolcador fondo: P1O +30 %, DeCoursey +1/+8 % · ΔT ≤ 1,8 K (Luo) ⇒ ≤ 3 % en flujo.

## Plan del informe (rúbrica IIQ3003 → secciones LaTeX)
Formato pedido: LaTeX tipo paper, formal y no demasiado complejo; carpeta sugerida `proyecto_mcft/informe/` (`main.tex`, `refs.bib`, figuras desde `../resultados/`).
1. Resumen ejecutivo (≤ 1 pág., cuantitativo).
2. Introducción: 2.1 relevancia (OCCS, columnas, Luo 2015 y trabajos que lo citan: Ganesan et al. 2026 [completar cita]); 2.2 ecuaciones: origen (BSL), EDP 2D, CB/CI, supuestos (S1–S9), ecuaciones auxiliares (M20–M43).
3. Modelación computacional: 3.1 método (MOL + FV + malla exponencial + BDF, ecuaciones discretas M50–M54); 3.2 configuración (N, β, Richardson, orden 2); 3.3 resultados (verificación, campos 2D, agotamiento) + problemas de ejecución (bitácora); 3.4 comparación con el artículo (Fig. 16, paridad Fig. 14, conciliación k₂ ×1,63, perfiles Figs. 10–13); 3.5 extensiones (fórmulas cerradas, remolcador, ΔT, validación externa Aboudheir/Dugas).
4. Conclusiones (+ trabajo futuro: no isotérmico, bicarbonato, validación ampliada).
5. Bibliografía APA (de `MODELO_MCFT.md` §11; resolver los [verificar]).
Anexos opcionales: tabla de seguimiento de ecuaciones; código (enlace al repo).