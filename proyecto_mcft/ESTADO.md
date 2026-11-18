# Estado — Frente 3: Proyecto MCFT (IIQ3003)

*Actualizado: 18 nov 2026, sesión 1 (modelo, solver, validación y láminas finales).*

## Fechas
- **Presentación final (sección 3): jueves 19 nov, 15 min + 5 de preguntas.**
- **Informe final + respaldos digitales en Canvas: viernes 27 nov, 18:00.**

## Decisiones (18 nov)
- **Opción B:** película laminar reactiva 2D en (y, z), con Nusselt (WWC) o flujo pistón (chorro).
- **Artículo ancla:** Luo, Hartono, Hussain & Svendsen (2015), *Chem. Eng. Sci.* 123, 57–69 (WWC, MEA 5 M, suplemento
  con todas las variables por punto).
- **Validación independiente:** Aboudheir (2002, tesis, App. F; chorro laminar) y Dugas & Rochelle (2011; WWC 7 m).
- **Formatos:** documento en `MODELO_MCFT.md` (repo); código como paquete `.py` + 1 notebook en `proyecto_mcft/`;
  láminas como artefacto Slides nuevo con la estética del avance.
- Código en `proyecto_mcft/mcft/` (no en `mcft/` de la raíz, por instrucción del usuario). No toca `src/occs`.

## Hecho
- `MODELO_MCFT.md`: ecuaciones M01–M90 con fuente, rango y mapa ecuación → código; supuestos S1–S9; decisiones D1–D5.
- Datos transcritos en `mcft/data/` + `FUENTES.md` (Luo 1 M/5 M, Aboudheir 49 corridas 5 M, Dugas MEA).
- Solver (método de líneas, volúmenes finitos + BDF, Jacobiano disperso). Verificado: Higbie 3e-5, Danckwerts ≤ 8e-4,
  E∞ 1,5e-4, Sh∞ 3,414, balance ≤ 1e-10, **orden observado 2,00**.
- Resultados: reproducción del artículo (AAD 8,6 %); la EDP con la cinética de Luo da −15 % por agotamiento de MEA;
  **k₂ intrínseco = 1,63 × k₂,Luo** (IC95 1,43–1,86); chorro de Aboudheir (independiente, α ≤ 0,3): **AAD 9,3 %, sesgo
  +2 %**; Dugas 40–60 °C: AAD 14 %. DeCoursey con E∞ de película: error hasta −29 %; con E∞ de penetración ≤ 5 %.
  ΔT de interfase ≤ 2,4 K (observación 3).
- Láminas finales (19): https://claude.ai/artifact/Ra2mQF97gNcY1wgs37oNYz · guion en `entregables/guion_presentacion_final.md`.

## Pendiente (informe, 27 nov)
- [ ] Ecuación de energía acoplada en (y, z) (confirmar M90 numéricamente).
- [ ] Especiación con bicarbonato (α > 0,42): hoy falla 50–90 %.
- [ ] Jacobiano analítico (avisos de desborde con k ≥ 1e6 s⁻¹).
- [ ] Validar con Dang & Rochelle (2003) y Puxty et al. (2010).
- [ ] Verificar la altura de la WWC de Luo (Luo et al. 2012); hoy h = 0,10 m es un supuesto (sensibilidad nula).
- [ ] Completar referencias marcadas [verificar] (Ganesan 2026, Pigford 1941, Carslaw & Jaeger, título de la tesis de Aboudheir).
- [ ] Tabla de corrección E para occs (V4) → integración con el Magíster.

## Para el Magíster (contrato de integración)
- Recomendación para `transport/enhancement.py`: k₂ intrínseco + DeCoursey con E∞ de penetración (M75), en lugar del
  E∞ de película. En el fondo rico del remolcador, pseudo-1.er orden sobreestima el flujo en 30 %.

## Bitácora numérica
1. LMPCO2 de Luo = fuerza impulsora (P − P*), no la presión del gas → P_b = LMPCO2 + LMP*.
2. Suplemento 1 M: 35/55 filas inconsistentes (error del .doc) → filtro D5.
3. Cinética termolecular de Luo subestima k_obs 5 M cargado ×2–3 → caso base: cinética "soft".
4. Rigidez extrema (k ≥ 1e6): avisos del Jacobiano numérico, sin efecto en la solución.
5. Singularidad en z = 0: primer paso 1e-10 h y flujo medio integrado como EDO adicional.
