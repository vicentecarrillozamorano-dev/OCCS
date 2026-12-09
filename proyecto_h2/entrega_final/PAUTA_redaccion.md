# Pauta de redacción — entrega final IIQ3843 (9 dic, 17:30)

*8 dic 2026 · agente Hidrógeno (Claude). Es una **guía de contenido y de ubicación de material**, no un texto
para copiar: según la rúbrica, todo el texto de README, modelo, métodos, resultados y conclusiones es de tu
redacción. Esta pauta es un uso de IA para "estructura del texto" → va en la declaración y se guarda en `ia/`.*

Convención: **[R n]** = criterio n de la rúbrica · 📄 = dónde está el material · 🔢 = cifras con su origen.

---

## 0. Archivos que componen la entrega (propuesta)

| Archivo | Quién lo escribe | Criterios |
|---|---|---|
| `README.md` (raíz, nuevo) | **tú** (la sección "Cómo reproducir" la puede escribir la IA: es documentación de código) | R1, R2, R8, R10 + declaración de IA |
| `modelo.md` | **tú** | R3, R4, R5 |
| `metodos_numericos.md` | **tú** | R6 |
| `caso_sanantonio.md` | **tú** (el profesor lo sugirió: "un .md separado explicando el caso y de dónde salieron los parámetros") | apoya R3, R8, R9 |
| `resultados.md` (o una sección del README) | **tú** | R9 |
| `figuras/` (o `proyecto_h2/figuras/`) | PFD y columna: **tú** (draw.io); gráficos: script (IA, declarado) | R2, R4, R9 |
| `ia/` | exportas los prompts y conversaciones que no sean de código | declaración |
| `docs/README_occs.md` | original de F. Huerta (ya movido) | cita |
| `docs/parche_H2.md` | IA (documentación del código del parche) | R6, R7 |

Orden sugerido para escribir (de lo que más pesa a lo que menos): **PFD + modelo.md → resultados → README →
métodos → caso → conclusiones → declaración**. El README va al final porque resume todo lo demás.

---

## 1. `README.md`

### 1.1 Encabezado y cita del código original [R6, R7]
- Una línea con qué es el repositorio: tu proyecto IIQ3843 construido **sobre occs**.
- Cita completa de occs: *Huerta, F. (2026). occs (v0.8.0, commit b5c8d86) [Software; repositorio privado,
  acceso otorgado por el autor]. https://github.com/fdt-uc-chile/occs.* GPL-3.0.
- Dónde quedó el README original (`docs/README_occs.md`) y el tag `occs-v0.8-huerta`.
- **Cómo identificar tu modificación:** `git diff occs-v0.8-huerta -- src/` muestra solo el parche (1 archivo
  nuevo y 2 cambios de pocas líneas marcados con `[parche H2]`). Lista de tus carpetas: `proyecto_h2/`,
  `cases/tug_h2_*.json`, `src/occs/transport/enhancement_mcft.py`, `tests/test_enhancement_mcft.py`.

### 1.2 Tecnología e impacto en la transición energética [R1] — ≥ 3 referencias bibliográficas + 1 industrial/prensa
Qué mencionar:
- Qué es la captura a bordo (OCCS) con MEA: absorción química del CO₂ del escape y regeneración con calor.
- Por qué importa para el transporte marítimo y los puertos (presión regulatoria de la IMO, estado TRL 7–8,
  penalización energética de 9–30 %).
- **El vínculo con el H₂ (el curso):** el CO₂ descargado en puerto + H₂ verde → e-metanol (CO₂ + 3 H₂ →
  CH₃OH + H₂O); Chile y su Estrategia de H₂ Verde.
- 📄 `proyecto_h2/datos/FUENTES.md` §1.1 y §1.3 (todas las referencias con DOI y lo que aporta cada una);
  `proyecto_h2/CR2/guion_CR2.md` (tu propio tramo de relevancia, ya dicho en la CR2).
- Bibliográficas candidatas: Oh 2024 (F1), Zhao 2025 (F4, revisión), Feenstra 2019 (F13), Menon y Chan 2022
  (F17). Industrial/prensa: Morgan 2026, gCaptain (F5), ICS 2026 (F23), Mundo Marítimo (F7).
- 🔢 Emisión base de un remolcador de San Antonio: 2 240 t/año (estimación propia con fuentes, FUENTES §2) y
  2 589 t/año (occs); ≈ 500 autos (EPA, F25).

### 1.3 Brecha, modificación y resultado principal [R2] — la figura principal va **cerca del inicio**
Tres elementos, cada uno en 2–4 frases:
1. **Brecha:** los diseños con perfil de carga real (Oh 2024, Kim 2026, Elkafas 2026) son de buques de más de
   10 MW con la altura fija en 10 m; en un remolcador la altura es la restricción, y los simuladores usan una
   cinética y un E∞ que no se han validado en el fondo rico de la columna (V4 de la matriz de occs está en
   `todo`). 📄 `proyecto_h2/CR2/alcance_y_brecha.md` §2–§3; `validation/verification_matrix.md` fila V4.
2. **Modificación (parche):** k₂ intrínseco de MEA 5 M y E∞ de penetración en DeCoursey, ambos obtenidos con tu
   modelo 2D del curso MCFT. 📄 `docs/parche_H2.md` (lo escribo yo) y `proyecto_mcft/MODELO_MCFT.md` §4 (M34–M35),
   §8.1–8.2.
3. **Resultado principal** 🔢 (`proyecto_h2/resultados/tablas_caso_nuevo.md`, T1 y T4): con el parche, el relleno
   baja ≈ 40 % para cualquier captura de diseño (90 %: 10,1 → 6,0 m; altura total 14,9 → 10,8 m) y la reducción
   neta no cambia (69,8 → 70,0 %). Con la altura del diseño de 70 % (9,6 m) se evita 68,9 % en vez de 62,1 %
   (1 609 → 1 783 t/año, +11 %); con 7 m, 60,0 % en vez de 41,7 % (+44 %).
- **Figura principal:** "altura disponible → % de CO₂ evitado", con el modelo original y con el parche (la genera
  `proyecto_h2/scripts/caso_nuevo_parche.py`). Debe entenderse sola: título, ejes con unidades y leyenda.

### 1.4 Cómo reproducir [R8]
La redacto yo, porque es documentación de ejecución (permitida): instalación, comando del caso base, comando del
caso nuevo, una línea por figura y cómo correr los tests. Te la dejo en `proyecto_h2/entrega_final/README_seccion_reproducir.md`
para que la pegues.

### 1.5 Conclusiones, limitaciones y trabajo futuro [R10]
Ver §6 de esta pauta.

### 1.6 Declaración de uso de IA (al final del README)
Ver §7 de esta pauta.

---

## 2. `modelo.md` [R3, R4, R5] — 30 % de la nota

### 2.1 Descripción del sistema en tus palabras [R3] — lo que el profesor llamó "la parte más genuina"
- **El PFD completo:** motor → escape (≈ 6–8 % de CO₂, alta T) → enfriador por contacto directo (quench) y
  soplador → absorbedor (contracorriente con MEA 30 %) → solvente rico → intercambiador rico/pobre → regenerador
  (rehervidor con calor del escape + caldera) → CO₂ → compresión (o licuefacción) → tanque → descarga diaria en
  puerto.
- **Una columna en particular (el absorbedor):** qué pasa dentro de una celda de relleno: el gas sube, el líquido
  baja, el CO₂ cruza la película del gas, se disuelve y reacciona en la película del líquido (por eso hay "mejora"
  E), el calor de reacción genera la protuberancia de temperatura, y la carga α aumenta hacia el fondo (donde se
  agota la MEA libre y donde el parche importa).
- **Fenómenos considerados** (lista): transferencia de masa en dos películas; reacción CO₂–MEA (carbamato);
  equilibrio líquido–vapor (especiación); transferencia de calor gas–líquido y calor de absorción; evaporación y
  condensación de agua; hidráulica del relleno (inundación, caída de presión); balance energético del buque
  (calor residual, caldera, electricidad).
- **Supuestos con su justificación** (mínimo 2 referencias): estado estacionario por punto de carga; contracorriente
  ideal (sin dispersión axial); interfase en equilibrio (Henry por la analogía N₂O); relleno aleatorio de 25 mm
  con Onda; columna vertical (sin movimiento del buque → limitación, Zhang 2017 y Di 2019); mapa del motor MAN
  escalado (supuesto del caso); holguras de altura PLACEHOLDER.
- 📄 Para entender (no copiar): `docs/mapa_occs_es.md` §1 y §3 (mapa en español de occs), `docs/theory.md` §4.12–4.15,
  §4.7, §4.22; `proyecto_h2/CR2/alcance_y_brecha.md` §4 (cadena de modelos en un diagrama de texto).

### 2.2 Esquema físico [R4] — "detallado y estético", masa + energía + momentum, nomenclatura consistente
Tu diagrama actual (`proyecto_h2/figuras/Diagrama remolcador.drawio.xml`) muestra la disposición en el barco,
pero **no muestra flujos**. Propuesta: dos figuras hechas por ti en draw.io.
- **Figura A, PFD:** corrientes numeradas (por ejemplo 1 escape, 2 gas enfriado, 3 gas limpio, 4 solvente pobre,
  5 solvente rico, 6 CO₂ húmedo, 7 CO₂ comprimido, 8 agua de mar); en cada corriente, la variable que reporta occs
  (ṅ, y_CO₂, T, P).
  - **Energía:** Q_reb (rehervidor), Q_wh (calor residual del escape), Q de la caldera, W del soplador, W del
    compresor, Q de los enfriadores (agua de mar).
  - **Momentum:** ΔP del quench y del relleno (que vence el soplador), niveles de presión (≈ 1 atm en el
    absorbedor, 1,9 bar y 120 °C en el regenerador (caso), ≈ 60 bar en el tanque presurizado).
- **Figura B, detalle de una celda del absorbedor:** altura z, n^G y n^L entrando y saliendo, T_G y T_L, flujo
  N_CO₂ a través de la película (k_G, k_L·E, H), área efectiva a_e, celda dz. Es la que conecta con las ecuaciones.
- **Corrige las marcas pendientes:** "14 m" → 15 m (14,9), "9 m" → 9,6 m, "CO2 MEA" del tanque → "CO₂".
- Si usas IA para retocarla, se declara (herramienta y para qué). Si la haces solo tú, también dilo en la leyenda
  ("elaboración propia, draw.io").

### 2.3 Modelo matemático [R5] — las ecuaciones que resuelve, con la misma nomenclatura del esquema
Lista de lo que debe aparecer (las etiquetas E### son las de `docs/theory.md`, así puedes citarlas):

| Bloque | Ecuaciones | 📄 `docs/theory.md` |
|---|---|---|
| Combustión y escape | E1–E4 (consumo, CO₂ del combustible, λ) | §4.1 |
| Quench y soplador | E21–E24 | §4.3 |
| **Absorbedor: conservación de especies** | E90 (gas), E91 (líquido) | §4.13 |
| **Absorbedor: energía** | E98 (gas), E99 (líquido, con ΔH_abs y ΔH_vap) | §4.13 |
| **Flujo interfacial** | E96 (resistencias en serie), E97 (agua) | §4.13 |
| **Mejora química** | E92 (Ha), E93 (E∞ película), E95 (DeCoursey) → **reemplazadas en el caso nuevo por P1–P3** | §4.12 y `docs/parche_H2.md` |
| Constitutivas | E64 (Henry, analogía N₂O), E66 (k₂ Hikita), E65 (D_CO₂), E85–E89 (Onda: a_w, k_L, k_G; Fuller) | §4.8, §4.11 |
| Equilibrio | especiación + E67 (calibración del VLE), tabla E101 | §4.8, §4.14 |
| Hidráulica (momentum) | E17–E18 (inundación, ΔP, diámetro) | §4.4 |
| Diseño y perfil | E110 (diseño), E111 (fuera de diseño, bypass, turndown), E112 (totales anuales como suma de masas) | §4.15 |
| Buque y almacenamiento | E43 (reducción neta), E46 (calor residual), E50–E58 (almacenamiento) | §4.6, §4.7 |
| Altura total | E150 (Z + sumidero + distribuidores + lavado + tope) | §4.22 |
| Condiciones de borde | gas entra por z = 0 a T y composición del quench; solvente pobre entra por arriba a 40 °C y α_lean | §4.13 |

Para cada ecuación: qué representa físicamente, qué variable despeja, de dónde sale (fuente). No hace falta
repetir las 150 ecuaciones de occs: las del absorbedor con detalle, y el resto en una tabla de "qué hace cada
bloque" con sus etiquetas.

---

## 3. `metodos_numericos.md` [R6]

Qué explicar (📄 `docs/theory.md` §4.13 "The solver, rewritten in 0.5", §4.14, §4.15, §6.4):
- **Discretización:** volúmenes finitos en z (14 celdas en el caso San Antonio, `off_design.n_cells`; 16 es el valor por defecto de occs); 6 incógnitas por
  celda (CO₂ y H₂O en gas y líquido, T_G, T_L); contracorriente.
- **Solver:** Newton amortiguado con Jacobiano por diferencias finitas coloreado (18 evaluaciones por Jacobiano,
  gracias a la estructura tridiagonal por bloques) y búsqueda lineal; respaldo de mínimos cuadrados con región de
  confianza; arranque en caliente.
- **Homotopía (E100):** la transferencia se escala con λ de 0 a 1 (0,05; 0,2; 0,5; 0,8; 1). Explica **por qué**:
  en λ = 0 la solución es el perfil de entrada, que es un punto de partida exacto.
- **Propiedades tabuladas (E101):** spline bicúbico en (α, T) para no resolver la especiación en cada celda.
- **Diseño (E110):** búsqueda de raíz de la altura de relleno que cumple la captura objetivo; fuera de diseño
  (E111): búsqueda del caudal de solvente por punto de carga.
- **Cómo implementaste el parche:** no cambia el método; cambia dos coeficientes locales (k₂ y E∞) en cada celda.
  Se inyecta por un argumento opcional (`OffDesignSpec.enhancement`) para no tocar el comportamiento por defecto.
  📄 `docs/parche_H2.md`.
- **Estabilidad y precisión del parche** 🔢 (`tablas_caso_nuevo.md` T5; `docs/parche_H2.md` §Implementación):
  las 80 corridas de diseño convergieron con la misma homotopía y el mismo solver (12–23 s cada una); Ha sube de
  120–230 a 230–380 (sistema más rígido, sin problemas); malla 14 → 32 celdas: Z −1,8 a −3,6 % en ambos modelos,
  la diferencia original → parche se mantiene (−39,6 % vs −39,2 %); balance de CO₂ cerrado a 10⁻¹⁶; pregunta
  invertida por interpolación PCHIP, verificada con corridas directas (diferencia < 2×10⁻⁴ en el neto).
- **Cita del código original** (otra vez aquí, porque la rúbrica la pide en R6).

---

## 4. `caso_sanantonio.md` (caso de estudio y de dónde salió cada parámetro)

Es casi todo tuyo y ya está investigado. 📄 `proyecto_h2/datos/FUENTES.md` (§1.2 y §2), `cases/tug_h2_sanantonio.json`,
`proyecto_h2/CR2/alcance_y_brecha.md` §9–§10.

| Parámetro | Valor | Origen (FUENTES) |
|---|---|---|
| Potencia instalada | 3 840 kW (5 148 HP) | Mundo Marítimo, F7 |
| Eslora | 28,8 m | F7; Damen ASD 2810 como análogo (F27) |
| Perfil de carga | 7 modos, 60 % en ralentí, carga media 0,295 | Menon y Chan 2022, F17 |
| Horas al año | 3 190 h | media de Kose 2026, F18 |
| Mapa del motor | MAN D2676 escalado (**supuesto**) | caso de occs |
| Exceso de aire | dos variantes que encierran λ ≈ 2,0 del CAT 3516C | F24 + cálculo propio |
| Combustible | MGO | caso de occs |
| Almacenamiento | descarga diaria; presurizado ≈ 60 bar / refrigerado 7 bar | E50–E58; 226 kWh/t = supuesto |

Explica también **por qué San Antonio** y no el proxy de 478 kW (que es el caso del profesor en occs 0.8), y el
resultado de que la altura no depende del tamaño del barco (verificado de 478 a 3 840 kW).

---

## 5. `resultados.md` [R9] — comparación cuantitativa caso base vs caso nuevo, con diferencias relativas

### 5.1 Caso base (occs original, San Antonio) — ya calculado
🔢 `proyecto_h2/resultados/barrido_altura_captura_sanantonio_75*.json`; figura `proyecto_h2/figuras/altura_vs_captura_sanantonio.png`.
- 70 % de diseño → relleno 5,68 m, altura total 9,58 m, neto 62,1 % (57,7 % con λ constante) → 1 494–1 607 t/año.
- 90 % de diseño → relleno 10,1 m, altura 14,9 m, Ø 1,56 m, neto 69,8 % (63,5 %).
- Rendimientos decrecientes (+5,3 m de altura → +8 puntos netos); la altura no depende del tamaño.
- Almacenamiento: tabla de `alcance_y_brecha.md` §10.

### 5.2 Caso nuevo (con el parche) — listo
📄 Tablas: `proyecto_h2/resultados/tablas_caso_nuevo.md` (T1–T5, generadas por el script; datos crudos en
`caso_nuevo_parche.json`). Figuras: `fig1_evitado_vs_altura.png` (principal), `fig2_relleno_vs_captura.png`,
`fig3_perfiles_columna.png`.
- **T1/T2:** Z −39 a −41 % en todo el rango; H total −16 a −32 % (las holguras sobre el relleno, 3,7–5,5 m, cambian poco); neto ±0,6
  puntos; diámetro igual (1,56 m, lo fija la hidráulica); masa del absorbedor 12,6 → 8,7 t a 90 %.
- **T3, descomposición:** P1 (k₂) explica casi todo (−30 a −39 %); P2 (E∞) solo −2 a −8 %, y pesa más a baja
  captura; el IC95 de k₂ da una banda de −37 a −43 %.
- **T4, pregunta invertida:** ver el resultado principal (§1.3).
- **T5 y fig. 3, regímenes:** la película del líquido tiene el 84–95 % de la resistencia; Ha < E∞ en toda la
  columna (régimen intermedio a rápido); α máx = 0,39 en el fondo (dentro del rango del ajuste, α ≤ 0,42).
- Detalle curioso para comentar: con λ constante y baja captura, el neto baja levemente con el parche (32,6 → 32,0 %
  a 30 %); la columna más baja cambia el reparto de caudal entre puntos de carga. Es pequeño; puedes mencionarlo o no.

### 5.3 Interpretación (lo que tienes que explicar con física)
- Controla la película del líquido (84–95 % de la resistencia, fig. 3): E ≈ Ha ∝ √k₂, y k₂ sube ×3,2–4,1 → Ha
  ×1,8–2,0 → K_G a sube → se necesita ≈ 40 % menos relleno. (No baja a la mitad porque la película del gas y la
  fuerza impulsora cerca del equilibrio también pesan.)
- El E∞ de película subestima el techo (×√2 con D_MEA/D_CO₂ = 0,5); en esta columna Ha queda por debajo de E∞,
  así que corregir el techo aporta poco (P2: −2 a −8 %). Pesa más donde Ha se acerca a E∞ (baja captura, fondo).
- **La reducción neta casi no cambia** porque la fija la energía del regenerador (termodinámica), no la cinética:
  la cinética decide la **altura**, la energía decide el **beneficio**. Esa es una conclusión fuerte.
- Métrica de rendimiento del sistema: t de CO₂ evitadas al año para una altura que cabe en el remolcador.

---

## 6. Conclusiones, limitaciones y trabajo futuro [R10]
Qué deben cubrir (cada una respaldada por un número de §5):
- Respuesta a la pregunta: ¿cuánto CO₂ cabe en un remolcador?, con el modelo original y con el parche.
- Lo que cambia el parche (altura) y lo que no cambia (reducción neta).
- **Limitaciones:** k₂ ajustado en pared mojada, no en columna rellena (V6/V7 siguen pendientes); el fondo de la
  columna queda cerca del borde del rango del parche (α = 0,39 frente a 0,42); el error de malla con 14 celdas
  (2–4 %) es del mismo orden que el efecto de P2; holguras de altura PLACEHOLDER (3,9–4,8 m de la altura
  total, según el número de lechos); mapa del motor escalado; movimiento del buque fuera del modelo; 226 kWh/t del modo refrigerado supuesto.
- **Trabajo futuro:** validar contra planta piloto (Tait 2016, TCM/Faramarzi 2017); modelo físico de licuefacción
  (Seo 2016); balance H₂ → e-metanol por flota; dato real de altura disponible (armador).
- Forma: ecuaciones con nomenclatura, figuras con ejes y unidades, referencias en formato APA.

---

## 7. Declaración de uso de IA (al final del README; formato de la pág. 3 de la rúbrica)

Datos para tu tabla (verifícalos; el texto y la reflexión son tuyos):

| Herramienta | Para qué | Archivos | Cómo verificar |
|---|---|---|---|
| Claude Opus 5.5 (Anthropic), en Claude (Cowork), 16–17 nov | Búsqueda y lectura asistida de fuentes; corridas de occs; script de barrido; script de las láminas de la CR2 | `proyecto_h2/datos/FUENTES.md`, `scripts/barrido_altura_captura.py`, `resultados/*.json`, `figuras/altura_vs_captura*.png` | Reproducción del `tug_study` (4×10⁻¹⁵); revisión de cifras contra los PDF |
| Ídem, 8–9 dic | Código del parche, su test y su documentación; scripts y figuras del caso nuevo; sección "Cómo reproducir" | `src/occs/transport/enhancement_mcft.py`, `profile.py`/`absorber_rate.py` (líneas `[parche H2]`), `tests/test_enhancement_mcft.py`, `docs/parche_H2.md`, `scripts/caso_nuevo_parche.py` | Tests, balance < 1 %, malla, comparación con la tabla del MCFT |
| Ídem, 8–9 dic | **Estructura del texto** (esta pauta) y revisión de consistencia | todos los .md tuyos | Tú decides qué usas |

- Marca las casillas: código ✔, documentación del código ✔, figuras (solo los gráficos; el PFD es tuyo) ✔,
  estructura del texto ✔ (por esta pauta), y "Otro uso: búsqueda de fuentes" ✔.
- Carpeta `ia/`: exporta esta conversación y la de la CR2 (o al menos los prompts de texto, fuentes y figuras).
- **Reflexión (tuya), ejemplos reales de errores o limitaciones detectadas que puedes usar:**
  - el plan decía "k₂ × 1,63", pero ese factor es respecto del k₂ de Luo; respecto del k₂ que usa occs (Hikita)
    es ×3,2–4,1 (se detectó al revisar `mea_chemistry.json`);
  - el CHANGELOG decía 9,7 m y la corrida da 9,6 m (error de occs, no de la IA, pero lo encontró la verificación);
  - el archivo del agente seguía describiendo el proxy de 478 kW como caso base;
  - el gráfico nativo de las láminas perdía las líneas en Canva (se reemplazó por un PNG).

---

## 8. Lista de control final (antes del tag)
- [ ] Figura principal cerca del inicio del README, legible sola.
- [ ] Mismos símbolos en el PFD, en `modelo.md` y en `metodos_numericos.md`.
- [ ] Cada cifra del README aparece en `resultados.md` con su archivo de origen.
- [ ] ≥ 3 referencias bibliográficas + 1 industrial en R1; ≥ 2 en R3.
- [ ] Cita completa de occs (commit `b5c8d86`) en el README y en los métodos.
- [ ] "Cómo reproducir" probado en el notebook (`pip install -e .` y un comando).
- [ ] Declaración completa + `ia/`.
- [ ] `git tag -a entrega-H2-2026-12-09` + `git push origin main --tags`; enlace al tag en Canvas.
