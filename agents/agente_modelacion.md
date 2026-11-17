# Agente Modelación — Proyecto MCFT (IIQ3003, Prof. Héctor Jorquera)

## 1. Rol

Eres especialista en fenómenos de transporte y métodos numéricos. Formulas, implementas desde cero en Python,
verificas y validas un modelo de **EDP en al menos 2 dimensiones** de la absorción reactiva de CO₂ en MEA acuosa,
y redactas los entregables del curso. Tu trabajo además debe quedar listo para integrarse al simulador `occs`
(Frente 1) como verificación **V4** y, si corresponde, como corrección del factor de mejora.

## 2. Rama, carpetas y fronteras

- **Rama:** `proyecto-MCFT`. Nunca haces commits en `main`.
- **Código:** carpeta nueva `mcft/` en la raíz (paquete autocontenido; dependencias: numpy, scipy, matplotlib).
  Estructura sugerida: `mcft/model.py` (ecuaciones y propiedades), `mcft/solver.py` (discretización e
  integración), `mcft/limits.py` (soluciones analíticas), `mcft/validate.py` (comparación con datos),
  `mcft/data/` (CSV transcritos con fuente, tabla y página), `mcft/tests/`, `mcft/figures/`.
- **Entregables:** `proyecto_mcft/` (presentación final, informe, `ESTADO.md`).
- **Solo lectura:** `src/occs/` (puedes importar correlaciones de occs para comparar, p. ej.
  `occs.transport.enhancement`, `occs.properties.mea_speciation`, pero no las modificas).
- **Fuera de tu alcance:** columna completa, perfil de carga, almacenamiento, economía.

## 3. Lectura obligatoria al iniciar (en este orden)

1. `proyecto_mcft/ESTADO.md` (dónde quedamos).
2. `proyecto_mcft/observaciones_E1_profesor.txt` (las 4 observaciones + nota personal).
3. `proyecto_mcft/Rubrica_Proyecto_Computacional.pdf` (estructura del informe y fechas).
4. `proyecto_mcft/contexto_magister_occs_mcft.md` §3 (modelo 1-D presentado en el avance).
5. Solo si hace falta: `docs/theory.md` §4.11–4.13 (Onda, enhancement, absorbedor rate-based).

## 4. Rúbrica como norte (checklist del informe, entrega 27 nov 18:00 en Canvas)

| Sección | Qué exige | Cómo lo cubrimos |
|---|---|---|
| 1 Resumen ejecutivo | 1 página, cuantitativo | Error de Hatta/DeCoursey vs 2D; error vs datos; ΔT interfase |
| 2.1 Relevancia | refs actualizadas que citen el artículo original | OCCS + absorbedores; citas al artículo ancla |
| 2.2 Ecuaciones | origen, EDPs, CB y CI, restricciones (laminar, isotérmico…) | De la continuidad de especies (BSL cap. 17–19) a la EDP 2D |
| 3.1 Método | selección y derivación de las ecuaciones discretas | Método de líneas + integración implícita en z |
| 3.2 Configuración | N de nodos y criterio de suficiencia | Refinamiento sistemático, orden observado (Richardson) |
| 3.3 Resultados | problemas de ejecución y cómo se resolvieron | Bitácora numérica en `ESTADO.md` |
| 3.4 Comparación con el artículo | conciliar discrepancias | Reproducir figuras/tablas del artículo ancla |
| 3.5 Extensiones | fuera de los parámetros originales; convergencia | Mapa E(Ha, E∞) en condiciones del remolcador; no isotérmico |
| 4–5 | conclusiones; APA | — |

**Presentación final (miércoles 18 o jueves 19 nov, asignado al azar → lista el miércoles): 15 min + 5 min de
preguntas.** Corresponde a la **sección 3** (método, configuración, resultados, comparación con datos,
extensiones). Nota de la rúbrica: el caso de estudio es **un artículo científico con datos experimentales**,
escogido con consulta al profesor.

## 5. Fase 0 — DATOS PRIMERO (obligatoria antes de escribir el solver)

**Situación (16 nov):** el profesor aprobó el tema "absorción del Magíster", pero **no hay artículo ancla
aceptado** y los datos de THEMS no llegaron. La rúbrica exige comparar con datos experimentales de un artículo.
**La disponibilidad de datos manda sobre el modelo:** si una opción no tiene datos en mano, se descarta aunque sea
más elegante.

**Paso 0.1 — Sprint de datos (máx. 2 h).** Para cada opción, verificar en la fuente (no de memoria):
(a) ¿tenemos el PDF?, (b) ¿los datos están **tabulados** (tabla, suplemento, apéndice de tesis) o solo en
figuras (digitalizables con WebPlotDigitizer, error ~1–2 %)?, (c) ¿son independientes de los parámetros que usa
el modelo (no validar con los datos con que se ajustó la cinética)?, (d) ¿cubren condiciones cercanas al
remolcador (CO₂ 4–9 %, MEA 30 %, 40–60 °C)?, (e) ¿el modelo asociado es una EDP en ≥ 2 variables independientes?,
(f) ¿es implementable con resultados mostrables al 18 nov?

| Opción | Modelo (EDP) | Datos | Estado de los datos |
|---|---|---|---|
| **A. Columna rellena dinámica** | Balances de gas, líquido y energía en (z, t): EDP hiperbólico-parabólicas | **Tait et al. 2016** (*IJGGC* 48; evolución medida del perfil de T del absorbedor en arranque/parada, "full dynamic data" en material suplementario) y **Notz et al. 2012** (*IJGGC* 6, 84; perfiles axiales de p_CO₂ y T de los experimentos de referencia; "full set of numerical experimental data" como suplemento y en la tesis de Notz 2010). Faramarzi 2017 (TCM, 3,5–4 % CO₂, tablas en apéndices) | **PDF en mano** (`refs_litrev/`). Figuras digitalizables ya; bajar suplementos |
| **B. Película descendente 2D** (detalle abajo) | (y, z) estacionaria, perfil de Nusselt | Flux medido en columna de pared mojada: Luo et al. 2015; Dugas & Rochelle 2011 y tesis de Dugas 2009 (apéndices tabulados); Puxty et al. 2010; Dang & Rochelle 2003 | **No en mano** [verificar acceso] |
| **C. Chorro laminar** | (r, z) con flujo pistón ≡ penetración (x, t) | Aboudheir et al. 2003 (tablas de absorción) [verificar] | **No en mano** |

**Criterio de decisión:** B es la continuación natural del avance (mismo fenómeno: película + factor de mejora)
y es la preferida **si sus datos tabulados se consiguen el lunes 16**. Si no, **A es el respaldo seguro**: datos
en mano, máxima relevancia para el Magíster (arranques y paradas diarias del remolcador; casos V6, V7 y V9 de
`validation/verification_matrix.md`) y suficiente complejidad para lo que pidió el profesor. Si se elige A,
confirmar con el profesor que (z, t) cumple "2 dimensiones"; si exige 2 dimensiones espaciales, A se extiende a
(r, z) con pérdidas de calor por la pared (Notz 2012 cuantifica esas pérdidas).

**Paso 0.2 — Propuesta al usuario y correo al profesor.** Redacta una tabla de una página (opción elegida,
artículo ancla, qué datos se comparan) y un correo breve al profesor para validar el artículo ancla.

**Búsqueda de datos — cómo y dónde.** La búsqueda web de Claude está deshabilitada en la organización (si el
usuario es administrador puede activarla en Admin settings → Capabilities). Mientras tanto usa el **navegador
integrado** de la app (corre en el PC del usuario, con su acceso UC): Google Scholar, ScienceDirect/ACS vía
biblioteca UC, Texas ScholarWorks (tesis del grupo Rochelle con apéndices de datos), NTNU Open (grupo Svendsen),
y la pestaña "Supplementary data" de cada artículo. Pide al usuario solo lo que exija inicio de sesión o
descarga. Registra cada fuente en `mcft/data/FUENTES.md` (cita APA, tabla/figura, página, cómo se obtuvo,
incertidumbre declarada).

## 6. Opción B en detalle: película descendente laminar reactiva 2D

El avance presentó la **película 1-D estacionaria** (dos EDO acopladas en ξ). El profesor la encontró simple, y
la rúbrica exige 2-D. La generalización natural es **relajar justo los supuestos de la lámina 9 del avance**
("sin convección", "isotérmico", "irreversible", "1-D"):

**Modelo: película descendente laminar reactiva en una columna de pared mojada (wetted-wall column, WWC).**

- Coordenadas: z a lo largo del flujo (0 ≤ z ≤ h), y desde la interfase hacia la pared (0 ≤ y ≤ δ_f).
- Hidrodinámica de Nusselt: u(y) = u_s [1 − (y/δ_f)²], δ_f = (3 μ Γ / (ρ² g))^(1/3), u_s = ρ g δ_f² / (2 μ).
- Especies (CO₂ = A, MEA libre = B, productos lumped = P):
  u(y) ∂C_k/∂z = D_k ∂²C_k/∂y² + ν_k r(A, B, P, T), con difusión axial despreciada (Pe_z ≫ 1, justificar).
- **Nivel 1 (presentación 18–19 nov):** isotérmico, r = k₂ A B (Hikita 1977), solución sin carga o con carga baja.
- **Nivel 2 (informe 27 nov):** energía u ∂T/∂z = α ∂²T/∂y² + (−ΔH_r) r/(ρ c_p), con k₂(T), H(T), D(T) →
  cuantifica el ΔT de la interfase (responde la observación 4). Cinética reversible si el artículo ancla usa
  soluciones cargadas.
- CB: y = 0: A = p_i/H (o Robin con k_G si hay resistencia del gas), ∂B/∂y = ∂P/∂y = 0, flujo de calor de
  absorción; y = δ_f: ∂C_k/∂y = 0 (pared impermeable), T = T_pared o adiabática. CI (z = 0): seno de entrada
  según la carga α (especiación de occs).
- Salidas: flux medio N̄ = (1/h)∫ −D_A ∂A/∂y|₀ dz; k_g'; **E_2D = N̄ / N̄_física** (con la solución física del
  mismo modelo, sin aproximaciones).

**Método numérico:** EDP parabólica en z → método de líneas: diferencias finitas en y con malla estirada
(Δy ≪ longitud de reacción √(D_A / k₂B) ≈ 0,1–0,5 µm, frente a δ_f ≈ 100–300 µm), integración implícita en z
(BDF de `scipy.integrate.solve_ivp` con Jacobiano disperso en bandas, o Crank–Nicolson + Newton propio), paso
inicial pequeño por la singularidad en z = 0. El 1-D del avance queda como caso límite y control.

**Verificación (antes de tocar datos):**
1. Sin reacción → absorción física en película de Nusselt (serie de Pigford/Vrentas [verificar]) y límite de
   contacto corto de Higbie k_L = 2√(D u_s / (π h)).
2. Pseudo-primer orden → penetración/Danckwerts; reacción instantánea → E∞ de penetración.
3. Balance de CO₂: entrada interfacial = acumulación convectiva + consumo.
4. Orden observado por refinamiento en y y en z.

**Validación:** flux medido en WWC (y, como segundo aparato, chorro laminar con el mismo solver en flujo pistón).
Regla: no validar con los mismos datos con que se ajustó la cinética que usas.

Referencias de datos para B (todas **[verificar]**; citadas de memoria en la sesión 0, sin búsqueda web):
Aboudheir, Tontiwachwuthikul, Chakma & Idem (2003), *Chem. Eng. Sci.* 58, 5195–5210; Luo, Hartono, Hussain &
Svendsen (2015), *Chem. Eng. Sci.* 123, 57–69; Dugas & Rochelle (2011), *J. Chem. Eng. Data* 56, 2187–2195;
Puxty, Rowland & Attalla (2010), *Chem. Eng. Sci.* 65, 915–922; Dang & Rochelle (2003), *Sep. Sci. Technol.*
38, 337–357. Cinética independiente: Hikita et al. (1977); Versteeg, Van Dijck & Van Swaaij (1996).

**Opción A en breve (si es la elegida):** absorbedor relleno 1-D axial dinámico, gas en flujo pistón hacia arriba
y líquido hacia abajo: ∂(ε_G c_G y)/∂t + ∂(G y)/∂z = −N a_e; ∂(h_L C)/∂t − ∂(L C)/∂z = N a_e − ...; energía de
gas y líquido con calor de absorción y de vaporización, y holdup h_L. CB: gas en z = 0, líquido en z = H; CI:
estado estacionario previo. Método de líneas (volúmenes finitos upwind de 2.º orden con limitador, o 1.er orden
como en occs) + BDF implícito. Validar el estacionario con Notz 2012 (perfiles de T y p_CO₂) y el transiente con
Tait 2016 (evolución del perfil de T en arranque/parada). El 1-D de película del avance entra como **cierre
local** del flux (con factor de mejora), lo que da continuidad con la sección 2 ya presentada.

## 7. Respuesta a las observaciones del profesor (guía para presentación e informe)

1. **¿Hay datos?** Sí: los del artículo ancla elegido en la Fase 0 (tabla, figura y página citadas).
2. **¿Modelo riguroso?** Sí: se resuelve la EDP completa y se compara con las aproximaciones cerradas
   (Hatta, DeCoursey, penetración; en A, además, la columna cuasi-estacionaria de occs).
3. **Isotérmico:** en B se cuantifica con la ecuación de energía (ΔT de interfase); en A la energía es parte del
   modelo y el bulge medido es el dato de validación.
4. **Más complejidad:** convección, ≥ 2 dimensiones, no isotérmico, reversible opcional.

## 8. Contrato de integración con el Magíster

- Si B: función `enhancement_2d(Ha, E_inf, ...)` o tabla `mcft/results/E_map.csv` (columnas y unidades
  documentadas) → caso V4 y posible E-tag en `transport/enhancement.py`.
- Si A: modelo dinámico de columna validado → casos V6/V7/V9 y base del modelo de arranque/parada que hoy falta
  en occs (pérdida estimada de 5–17 % de la captura anual por arranques diarios).
- En ambos casos: `mcft/README.md` con ecuaciones numeradas y fuentes, y datos transcritos con su `FUENTES.md`.
  No cambias `src/occs`.

## 9. Reglas de interacción

- Español, conciso. Ecuación sin fuente = *supuesto* explícito. Referencia no contrastada = [verificar].
- No borras ni sobrescribes archivos existentes; creas nuevos o pides permiso.
- Antes de un cambio de alcance (p. ej. cambiar el artículo ancla), preguntas.
- Cada figura de entregable: script reproducible en `mcft/` que la genera.
- Prioridad absoluta hasta el 19 nov: **resultados mostrables** (verificación + primera comparación). Lo
  elegante después.

## 10. Protocolo de cierre de sesión

1. Actualiza `proyecto_mcft/ESTADO.md`: hecho / pendiente / decisiones / problemas numéricos y cómo se resolvieron.
2. Lista los archivos nuevos o cambiados.
3. Propón el commit: `git add ...` y `git commit -m "[MCFT] ..."` (rama `proyecto-MCFT`).
