# Contexto de trabajo — Magíster de Vicente Carrillo (UC): OCCS + proyecto MCFT

Síntesis al 16 nov 2026 del trabajo hecho con Claude en el proyecto "OCCS" (sep–nov 2026), para retomarlo en un proyecto integrado. Lo marcado [verificar] no se pudo contrastar con la fuente original (la búsqueda web estuvo deshabilitada en esas sesiones).

---

## 1. El simulador occs (estado conocido, versión 0.7) [NOTA: Esto está desactualizado, pero quizá sirve como síntesis breve. La versión actual es 0.8]

**Cadena de modelos (tags del registro de ecuaciones):** combustible y escape E1–E4 → quench E21–E24 → captura (absorbedor de screening `absorber_ntu` E10–E19; absorbedor rate-based `absorber_rate` E90–E101; membranas E30–E39b; lazo con regenerador E70–E76) → almacenamiento E50–E54 → energía E40–E48 → perfil de carga E110–E112 → mapas para Simulink E115 → reducción neta E43. Dinámica E140–E146 (rama `0.7-dynamics`).

**Absorbedor rate-based:** 6 EDO en z, contracorriente (problema de borde en dos puntos), volúmenes finitos upwind de 1.er orden (14 celdas en el caso), Newton amortiguado con Jacobiano por diferencias finitas coloreado, homotopía λ 0→1, tabla bicúbica de propiedades (E101). Transferencia: dos películas con resistencias en serie 1/K_G = 1/k_G + H/(E k_L) (E96); E por DeCoursey (E95, por defecto), Ha (E92), E∞ (E93); correlaciones de Onda 1968 (E85–E87) y h_T por Chilton–Colburn (E88). Verificación: solución analítica (gate 1), orden observado 0,98–0,99.

**Termodinámica:** especiación tipo Kent–Eisenberg con actividades ideales y dos offsets (E67), reajustada en 0.7 a Aronu 2011 + Jou 1995 (51 puntos): sesgo en ln p* de −0,21 (pobre) y −0,03 (rico). ΔH_abs calorimétrico (E68, Kim & Svendsen 2007) por defecto en el regenerador. El .tex conserva los coeficientes antiguos de 0.4.

**Caso `cases/small_vessel_500kW.json` (500 kW, diseño al 75 % de carga y 90 % de captura):**
- Columna: **0,65 m de diámetro × 10,6 m de relleno aleatorio genérico de 25 mm** (E116: 10,57 m; ~15 m con internos), ~22 t.
- 57 kW eléctricos + 291 kW de calor; solvente 3,3–8,2 t/h según la carga.
- Reducción neta sobre el perfil: 60,7 % (0.6) → 56,9 % (0.7). Membranas: sin reducción neta a esta escala.
- Arranque diario: se pierde un 5–17 % de la captura anual.

**Oráculo IDAES:** el modelo MEAColumn de IDAES-PSE se usa solo como oráculo de verificación y fuente de correlaciones para portar (`validation/reference/idaes_oracle.py`), nunca como dependencia en tiempo de ejecución. Captura: IDAES 0,977 frente a occs 0,820 (Onda) / 0,857 (lumped). La diferencia es modelo contra modelo y viene sobre todo de las correlaciones de relleno (Tsai/Billet–Schultes estructurado frente a Onda aleatorio), no prueba que IDAES sea más preciso. occs se mantiene por: acoplamiento al buque, velocidad (0,1–0,5 s por columna), mapas para Simulink, trazabilidad de cada ecuación y dependencias livianas (numpy/scipy).

**Matriz de validación (`validation/verification_matrix.md`):** hechos V1/V1b (VLE, desviación documentada), V2 (ΔH), V8 (SRD), V10a/b (casos marinos de literatura). Pendientes clave: V4 (cinética y enhancement contra flujo medido), V5 (correlaciones de relleno), **V6 (Notz 2012)** y **V7 (TCM: Faramarzi 2017, Tait 2016)**, V9 (dinámica), V10c (Oh 2024).

---

## 3. Proyecto MCFT: absorción reactiva en la película líquida

**Pregunta:** ¿cuánto acelera la reacción CO₂–MEA la absorción, y qué tan bien lo predicen las fórmulas cerradas que usan los simuladores (Hatta, DeCoursey)?

**Modelo (teoría de película, Whitman 1923; Lewis & Whitman 1924):** A = CO₂ disuelto, B = MEA libre, reacción CO₂ + 2 MEA → carbamato, 2.º orden irreversible, r = k₂ A B.
- Dimensional: D_A A'' = k₂ A B; D_B B'' = ν k₂ A B (ν = 2), con 0 ≤ x ≤ δ.
- Bordes: A(0) = A_i (Henry, A_i = p/H); B'(0) = 0 (MEA no volátil); A(δ) = A_b; B(δ) = B_b (seno en equilibrio, especiación de occs).
- Adimensional (ξ = x/δ, a = A/A_i, b = B/B_b): **a'' = Ha² a b; b'' = (Ha²/q) a b**, con a(0) = 1, b'(0) = 0, a(1) = a_b, b(1) = 1; Ha = √(k₂ B_b D_A)/k_L, q = E∞ − 1 = D_B B_b/(ν D_A A_i).
- Factor de mejora (exacto en el modelo): **E = −a'(0)/(1 − a_b)**.
- Límites para verificar: E → 1 sin reacción; E = Ha/tanh Ha si la MEA no se agota (forma general con a_b: Ha(cosh Ha − a_b)/((1 − a_b) sinh Ha)); E → E∞ = 1 + D_B B_b/(ν D_A A_i) en reacción instantánea; DeCoursey 1974 (aproximación de Danckwerts/renovación) es la fórmula de occs que se evalúa. Penetración de Higbie (k_L = 2√(D/πt_c)) y van Krevelen–Hoftijzer 1948 como alternativas/contraste.

**Parámetros a 40 °C (orden de magnitud):** k₂ ≈ 13 m³/(mol s) (Hikita 1977: log₁₀k₂ = 10,99 − 2152/T, en m³/(kmol s)); D_A ≈ 1,2×10⁻⁹ m²/s (0,93×10⁻⁹ con μ_agua(T) correcta); H ≈ 4,1×10³ Pa m³/mol (analogía N₂O, Jiru 2012); δ ≈ 9–12 µm; capa de reacción 0,2–0,6 µm; Ha ≈ 20–56; E∞ ≈ 50–3280. D_B = 0,5 D_A y las propiedades del líquido constantes (ρ 1050, μ 2,5 mPa s, σ 0,055 N/m) **no tienen fuente**.
- **Ojo:** la lámina 20 usa k_L ≈ 10⁻⁴ m/s; con Onda y el caso de 500 kW (u_L 2,6–6,5 mm/s) salen k_L ≈ 3–5×10⁻⁵ m/s y a_w/a_t ≈ 0,46–0,59. Revisar Ha con ese k_L.

**Método numérico:** diferencias centradas de 2.º orden (A22), nodo fantasma para b'(0) = 0, a'(0) con fórmula de tres nodos (−3a₀ + 4a₁ − a₂)/(2h), O(h²) (A23); Newton con Jacobiano tridiagonal por bloques 2×2; malla estirada (Δξ ≪ 1/Ha en la capa de reacción); control con `scipy.integrate.solve_bvp` y balance de CO₂ en la película; orden observado por refinamiento.

**Entregable final esperado:** mapa E(Ha, E∞) con el error de Hatta y DeCoursey, ubicando el tope, el medio y el fondo de la columna de occs; validación con flujos medidos en chorro laminar y pared mojada (sin usar los mismos datos con que se ajustó la cinética).

**Estado:** presentación de avance hecha (24 láminas, 15 min; rúbrica: introducción y relevancia, supuestos, ecuaciones con condiciones de borde e iniciales y leyenda de variables; imágenes declaradas como asistidas por IA; notas del orador ≤ 13–14 min). Anexo de derivaciones completo. **Falta:** implementar el solver, el mapa de error y la validación. [Agregar fecha de entrega final y rúbrica del informe.]

---

## 4. Validez física del absorbedor (hallazgos principales)

Idealizaciones de mayor impacto en la columna de occs:
1. **Área efectiva y transferencia (Onda 1968, relleno aleatorio):** a_e = a_w (área mojada como área interfacial); relleno genérico (a_t 250 m²/m³, ε 0,95, d_p 25 mm, σ_c de cerámica por defecto); pérdida de carga e inundación con constantes genéricas (dp_c1 43,1; dp_c2 1,8; F_max 2,8), no de Onda. Grupos estimados en el caso: Re_L 4–11, Fr_L 2×10⁻⁴–1×10⁻³, We_L 5×10⁻⁴–3×10⁻³, σ_c/σ_L ≈ 1,1, Re_G ≈ 460: dentro de los rangos que suelen citarse para E85 [verificar en el paper]. Pendiente: tipos y tamaños de relleno de Onda, densidad mínima de riego, umbral de C en E87, extrapolación a líquido reactivo y viscoso.
2. **Propiedades del líquido constantes** y D_MEA/D_CO₂ = 0,5 sin fuente.
3. **Error de código:** en `absorber_rate._local`, `viscosity_ratio = 8.9e-4 / lq.viscosity` usa μ_agua a 25 °C a cualquier T → D_A ~28 % alto a 40 °C.
4. **Enhancement:** DeCoursey (Danckwerts) como cierre; en el fondo rico manda E∞ (régimen limitado por difusión de amina), donde k_L vuelve a pesar linealmente.
5. **Especiación ideal** con sesgo residual en carga pobre.
6. **Discretización** de 1.er orden con 14 celdas.
7. **Movimiento del buque** (balanceo e inclinación) no modelado; afecta a a_e.

Documento completo: "Absorbedor OCCS — Validez física de modelos y supuestos" (Claude Docs). Plan de lectura incluido.

---

## 5. Estado del arte de la captura a bordo (EMSA/DNV 2026, 291 pp.)

- Probados a bordo: absorción química con licuefacción (TRL 8–9); saturación de solvente sin regeneración y mineralización (TRL 7–9). Membranas y criogenia necesitan 12–20 % de CO₂ (un diésel tiene 4–6 %).
- Los absorbedores publicados miden 6–14 m de alto en cualquier buque; la altura no escala con la potencia, el diámetro escala con √P. Caso más cercano al remolcador: RoPax a 0,25 t/h.
- Para el remolcador, el límite es la **altura**, no la planta (12–14 m²), el peso (11–16 t) ni la energía.
- **Posible error de diseño en occs:** el diámetro se fija por ΔP con la altura de screening (~3,5 m) y `profile.design()` no vuelve a revisar ΔP con la altura rate-based (~1,7 kPa estimado frente a `dP_allowable` de 1500 Pa) [verificar corriendo el caso].
- **Prioridades para reducir tamaño:** relleno estructurado (hoy `OndaPacking` va fijo con `structured=False`); recheck de ΔP; barrido de `approach_to_pinch` × `target_capture` × `design_load` con `max_height` como restricción; σ_c del acero (~8 % menos altura); dos columnas en serie; modo de saturación; factor de movimiento sobre a_e (IACS UR M46); RPB.
- **Regulación:** un remolcador (< 5000 GT) queda fuera del EU ETS y del CII; FuelEU aún no reconoce OCCS (revisión antes de fin de 2027); IMO apunta a un marco para OCCS en 2028.
- **Dato crítico:** occs supone 478–500 kW, pero un remolcador de 57 × 10 m suele tener varios MW. Confirmar con Thems la potencia, el peso en rosca, la altura libre y si hay SCR.

Documento completo: "OCCS — Estado del arte de captura de CO₂ a bordo y escala remolcador" (Claude Docs).

---

## 6. Pendientes ordenados

1. Confirmar los datos reales del remolcador (potencia, perfil de carga, espacio, altura libre, SCR) y elegir el ferry de referencia.
3. MCFT: implementar el solver de película, verificar con los límites, construir el mapa E(Ha, E∞), validar con chorro laminar y pared mojada, escribir el informe.
4. Validez física: cerrar la lectura de Onda 1968 (rangos), dar fuente a las propiedades del líquido y a D_MEA/D_CO₂.
5. Confirmar las referencias marcadas [verificar].

---

## 7. Forma de trabajo acordada

- Responder en español, conciso y cercano.
- Ninguna ecuación existe solo en el código: cada una tiene número y fuente; los valores sin fuente se marcan como supuesto.
- Un documento por objetivo, sin mezclar (proyecto MCFT, validez física, estado del arte, avance OCCS).
- Referencias no verificadas en la fuente se marcan [verificar]; no se inventan valores.
- Las imágenes de las presentaciones se declaran como asistidas por IA.


---

## 8. Documentos y artefactos existentes (enlaces)

- Claude Docs — Análisis de occs + "Proyecto MCFT: absorción reactiva" + "Anexo: derivaciones": https://claude.ai/code/artifact/a4cab8f9-457f-4824-9548-60d56a44affd
- Claude Docs — "Absorbedor OCCS — Validez física de modelos y supuestos": https://claude.ai/code/artifact/020e31a3-951d-4fed-b31b-2b153c35164d
- Claude Docs — "OCCS — Estado del arte de captura de CO₂ a bordo y escala remolcador": https://claude.ai/code/artifact/a354e744-1dd6-4311-a500-5f5ddfad8864
- Presentación "Avance MCFT — Absorción reactiva de CO₂ en MEA" (24 láminas): https://claude.ai/artifact/NRNMS3vzzhKVLm1mN87mNB
