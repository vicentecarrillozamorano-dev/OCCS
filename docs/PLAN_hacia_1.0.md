# occs: mejoras recientes y plan de desarrollo hasta la versión 1.0

*Preparado el 25 de septiembre de 2026 por F. Huerta (con Claude) para continuar el desarrollo en una nueva conversación. Este documento cubre solo el código y su hoja de ruta; la gestión del proyecto (Gantt, entregables, reunión con la contraparte) está en otros documentos.*

---

## 0. Cómo retomar el trabajo

**Dónde está cada cosa** (rutas relativas al repositorio `occs`, carpeta `OCCS/occs/`; es privado en GitHub):

| Ruta | Contenido |
|---|---|
| `src/occs/` | Código fuente de occs 0.6.0 (idéntico a `OCCS/occs-0.6.0.zip`) |
| `docs/theory.md` | Registro de ecuaciones E1–E133: fuente, rango de validez, implementación y test. **Es el documento maestro del modelo.** |
| `CHANGELOG.md` | Qué cambió en cada versión y cómo se movieron las cifras |
| `cases/*.json` | Casos: `reference_ship.json` (6,5 MW), `small_vessel_500kW.json` (ilustrativo), `oh2024_container_lng.json` |
| `OCCS/notebooks/occs_demo_es.ipynb` | Recorrido del API 0.6, en español (fuera del repositorio) |
| `prototypes/loop_dynamics/` | Prototipo de dinámica del lazo (25 sep); ver su `README.md` |
| `data/engines/` | Fichas públicas de motores de 200–600 kW (MAN, Cat, Scania, Cummins), precios, fuentes y chequeos (25 sep); ver su `README.md` |
| `cases/man_d2676_le425_478kW.json` | Caso con el punto nominal publicado del MAN D2676 LE425 y cargas parciales ESTIMADAS |

**Instalación y pruebas:**

```bash
cd OCCS/occs
pip install -e .
pytest -m "not slow"          # 340 tests, unos 4 min
occs run cases/small_vessel_500kW.json
```

**Texto sugerido para abrir la nueva conversación:**

> Continúo el desarrollo de occs, un paquete Python para simular captura de CO₂ a bordo (MEA y membranas). Lee `docs/PLAN_hacia_1.0.md`, `CHANGELOG.md` y `docs/theory.md` §7 y §9 del repositorio. Trabajemos en la tarea [0.7-T1] respetando las convenciones de la §4 del plan.

**Repositorio:** `OCCS/occs` es un repositorio git (rama `main`) con el historial 0.5.0 → 0.6.0 y las etiquetas `v0.5.0` y `v0.6.0`. Cada tarea de este plan va en su propia rama y su propio commit, y se integra a `main` cuando pasan los tests.

---

## 1. Qué es occs hoy (0.6.0)

occs simula la cadena completa de captura a bordo:

1. motor y escape;
2. acondicionamiento del gas (quench y soplador);
3. captura: absorbedor MEA screening (HTU–NTU) o rate-based, o membrana de una etapa o cascada;
4. regenerador y lazo de solvente;
5. licuefacción y almacenamiento;
6. contabilidad neta de CO₂ en términos del buque.

La contabilidad descuenta el CO₂ del combustible que gasta la propia planta. Por eso **la cifra que importa es la reducción neta, no la captura**.

| Capacidad | Cómo se usa |
|---|---|
| Un punto de operación, varias tecnologías | `occs run caso.json` |
| Diseño a una carga y operación con geometría fija sobre un perfil de carga | `occs profile caso.json --sweep 0.5 0.75 0.9` |
| Registro de tiempo (CSV), cuasi-estacionario | `occs series caso.json registro.csv --window 600` |
| Mapa por carga para Simulink (.mat / .csv) | `occs map caso.json mapa.mat` |
| Costos y sensibilidad (valores provisionales) | `occs econ caso.json --sensitivity` |
| ACV preliminar, cambio climático (valores provisionales) | `occs lca caso.json` |
| Diagnósticos: K_Ga y ley de Henry | `occs diagnose caso.json` |
| PFD en SVG con tabla de corrientes | `occs pfd caso.json carpeta/` |

**Cifras de referencia de 0.6** (sirven de prueba de regresión: si cambian, hay que explicarlo en el CHANGELOG):

| Caso | Tecnología | Reducción neta | kW eléctricos | Otros |
|---|---|---|---|---|
| 6,5 MW referencia | MEA | 29,3 % | 605 | — |
| 6,5 MW referencia | Membrana, 1 etapa / cascada | −14,1 % / −46,0 % | 4 088 / 6 998 | — |
| 500 kW al 75 % | MEA | 60,5 % | 57 | 0,65 m × 10,6 m; 22 t añadidas |
| 500 kW al 75 % | Membrana, 1 etapa / cascada | 8,0 % / −80,9 % | 177 / 411 | exploratorio |
| 500 kW, perfil de 1 000 h | MEA, diseño a 50/75/90 % | 54,9 / 58,9 / 60,5 % | — | — |
| 500 kW | MEA, economía | — | — | 557 USD/t evitada (placeholder) |
| 500 kW | MEA, ACV | — | — | 544 t CO₂e/año, 54 % de la línea base (placeholder) |

---

## 2. Mejoras de código en 0.6 (23 sep 2026)

| Mejora | Ecuación | Módulo | Qué cambió en los resultados |
|---|---|---|---|
| N_OG por integral exacta, en base libre de soluto; la media logarítmica queda como opción (`ntu_method`) | E12c | `capture/absorber_ntu.py` | Altura screening de 1,65 → 1,49 m (referencia); detecta pinch interior |
| Verificación de la ley de Henry: coeficiente de fugacidad virial (Tsonopoulos) y Poynting | E102 | `diagnostics.py` | Error de p = Hx: 0,17 % a 6 % de CO₂. La incertidumbre real está en H de la solución (razón 1,045) |
| K_Ga efectivo de la columna rate-based | E116 | `diagnostics.py` | El K_Ga global supuesto (5×10⁻⁴) es 2,5× optimista; con el efectivo, el screening da 8,7 m frente a 10,6 m del rate-based |
| Bombas de solvente y de agua de mar | E47–E48 | `auxiliaries.py`, `chain.py`, `profile.py` | −1 a −2 puntos de reducción neta |
| Escape medido en la sección `engine` de un punto | E4b | `fuel.py`, `case.py` | Consumo de combustible inferido desde el CO₂ medido |
| Serie de tiempo cuasi-estacionaria, con retardo opcional **solo de presentación** | E113–E114 | `timeseries.py` | Registro sintético: 58,0 % neto |
| Mapas de carga para un bloque de Lib_NHB_v1 (i = P_el/V_bus) | E115 | `export.py` | 16 cargas × 13 variables |
| Reciclo de la cascada acelerado con Anderson (profundidad 5) | E39b | `capture/membrane_cascade.py` | 16 barridos en vez de 274; converge con selectividad 100–200 |
| Costos: CAPEX escalado por capacidad, OPEX, CRF, USD/t capturada y evitada, tornado | E120–E125 | `economics.py` | **Costos de referencia placeholder** |
| ACV preliminar: WtT del combustible, solvente, acero y membrana incorporados | E130–E133 | `lca.py` | **Factores placeholder** |
| API pública de la columna de diseño: `quenched_gas`, `rate_spec`, `solve_column`, `column_profile`, `run_operating_points` | — | `profile.py` | El notebook ya no usa métodos privados |
| Generador de PFD | — | `pfd.py` | — |

**Pruebas:** 340 tests rápidos (21 nuevos en 0.6); 105 ecuaciones registradas.

---

## 3. Hallazgos posteriores a 0.6 (25 sep): aún no están en el paquete

Se construyó un modelo reducido del lazo de solvente (`prototypes/loop_dynamics/`) para medir cuánto error introduce el supuesto cuasi-estacionario. El modelo tiene:

- la columna de diseño tabulada en función de la carga del motor y la carga pobre;
- estanques rico y pobre de mezcla perfecta, con 50 min de inventario;
- el regenerador cuasi-estacionario, limitado por equilibrio;
- el calor, que sigue a la demanda con 5 min de retardo.

| Qué se simplifica | Error que se paga (caso de 500 kW) |
|---|---|
| Mapa 1-D de 16 cargas | ≤ 0,45 puntos de captura; ≤ 1,2 % en el calor del rehervidor |
| Tabla 2-D (carga × carga pobre) | ≤ 0,15 puntos |
| Seguimiento de carga cuasi-estacionario | 0,1–0,9 % del CO₂ capturado integrado; pico < 3 puntos |
| Retardo de primer orden de 50 min sobre la captura (E114) | pico de 8–14 puntos: **peor que no aplicarlo** |
| Arranque en frío (no modelado) | 0,13–0,42 t de CO₂ y 0,6–2 GJ por arranque; con uno diario, **5–17 % de la captura anual** |

**Consecuencias para el código:**

1. **El retardo de E114 no debe aplicarse a la captura.** La columna responde en minutos; lo único lento es la deriva de la carga pobre, y el regenerador limitado por equilibrio la amortigua. El retardo tiene sentido solo sobre la demanda de calor. Hay que corregirlo en 0.7 (tarea 0.7-T2).
2. **La dinámica del lazo cuesta poco:** la tabla 2-D más dos ecuaciones diferenciales ocupan unas 150 líneas. Un bloque NHB con esa estructura cabe en el proyecto, a diferencia de un bloque totalmente dinámico (columna rate-based co-simulada como FMU, regenerador e intercambiadores dinámicos).
3. **El término dominante que falta son los arranques y paradas, no el seguimiento de carga.** Para embarcaciones pequeñas que parten y paran a diario, es el siguiente modelo a construir.
4. El K_Ga por defecto del screening (5×10⁻⁴) se mantuvo por reproducibilidad, pero es optimista. Debe pasar a depender del relleno (tarea 0.8-T3).

**Limitaciones conocidas que siguen abiertas:** la calibración del equilibrio viene de un modelo (IDAES) y no de mediciones; no hay datos de motor ni de carga del socio; los costos y factores de emisión son placeholders; las membranas se dimensionan carga a carga, lo que da una envolvente y no una planta fija; el balanceo del buque, la degradación de MEA y los aerosoles no se modelan.

---

## 4. Convenciones del repositorio (obligatorias)

1. **Toda ecuación nueva recibe una etiqueta `E###` en `docs/theory.md`**, con fuente, rango de validez, módulo y test. `tests/test_documentation.py` falla si una etiqueta del código no está registrada. Los bloques libres para lo nuevo son E140–E149 (dinámica), E150–E159 (escalas) y E160–E169 (optimización).
2. **Cada ecuación tiene un test**, de preferencia contra un límite analítico, un invariante (balance de masa o energía) o una segunda implementación, y no solo contra un número guardado.
3. **Unidades explícitas en los casos JSON** (`[500, "kW"]`). Un número sin unidad es un error, y el informe lista todo valor por defecto que se usó.
4. **Todo valor provisional se declara como `PLACEHOLDER`** en el código y se advierte en el informe de salida. Nunca se presenta como resultado.
5. **Las cifras de la §1 son la prueba de regresión.** Si una cambia, se explica en el CHANGELOG con la tabla "antes / después", como en 0.6.
6. **No se rompe el API pública** (`occs.profile`, `occs.chain.run`, `Case.from_json`, la CLI). Si hace falta cambiarla, primero se marca como obsoleta durante una versión.
7. Antes de cada commit: `pytest -m "not slow"`. Los tests lentos se corren antes de cada versión.
8. **Los resultados cuasi-estacionarios no se presentan como transientes.** Arranque, parada y maniobra quedan fuera de validez hasta que exista el modelo correspondiente.

---

## 5. Hoja de ruta 0.7 → 1.0

El presupuesto que queda en el proyecto (hasta el 13 nov) es de unas 60–70 h. Las tareas están priorizadas así:

- **[D]** debe estar para el cierre del proyecto;
- **[C]** conviene;
- **[P]** puede quedar para después del 13 nov.

La versión 1.0 completa es ambiciosa para ese plazo; si no alcanza, lo que se posterga es la optimización y el DOI (§5.4).

### 5.1 occs 0.7: dinámica del lazo e integración con Lib_NHB_v1 (semanas 7–8, unas 22 h)

| Tarea | Prioridad | Qué hacer | Horas |
|---|---|---|---|
| **0.7-T1** Módulo `occs.dynamics` (E140–E144) | D | Llevar el prototipo al paquete: tabla 2-D de la columna generada por `export.py`; estanques rico y pobre con masa y reparto como entradas del caso (`loop_inventory`); regenerador limitado por equilibrio con inversión del calor requerido (sustituir el ajuste por una llamada tabulada a `loop.solve_loop`); calor con retardo τ_Q; integración con paso fijo y exponencial exacta por paso. Comando `occs dynamic caso.json registro.csv`. | 8 |
| **0.7-T2** Corregir E114 | D | Aplicar el retardo solo a `Q_reb` y a los calores. Emitir una advertencia si se pide sobre la captura, o reemplazar el retardo por `occs.dynamics` cuando el caso tenga `loop_inventory`. Actualizar el notebook §9 y la figura de la serie. | 2 |
| **0.7-T3** Mapa 2-D para Simulink | D | `occs map --dynamic` exporta captura(carga, α_pobre), α_rico(carga, α_pobre), el calor requerido por kg/s y L(carga) en .mat, con metadatos de rango y unidades. | 3 |
| **0.7-T4** Bloque NHB | D | Con N. Estay: subsistema enmascarado en `Lib_NHB_v1` con tablas de interpolación y dos integradores, que toma i = P_el/V_bus de su nodo. Verificar que reproduce `occs dynamic` en un escalón de 50 → 90 %. | 6 |
| **0.7-T5** Arranque y parada (E145–E146) | C | Calentar el inventario caliente (fracción como entrada) hasta T del rehervidor con el calor disponible; sin captura hasta alcanzarla; opción de mantener la planta caliente en puerto (standby) con su consumo. Detectar arranques en el CSV (carga ≈ 0). Reportar CO₂ no capturado y calor por arranque y por año. | 3 |

**Condición para cerrar 0.7:**

- en estado estacionario, `occs.dynamics` reproduce `occs profile` con error < 0,1 %;
- conserva masa de CO₂ y de MEA en el lazo (test de invariante);
- el bloque NHB reproduce la respuesta al escalón con error < 1 punto;
- el calor de arranque coincide con el cálculo analítico M·c_p·ΔT.

### 5.2 occs 0.8: datos reales y distintas escalas (semanas 9–10, unas 20 h)

| Tarea | Prioridad | Qué hacer | Horas |
|---|---|---|---|
| **0.8-T1** Caso del buque real | D | Con los datos del socio (mapa de motor, registro de carga, servicios, espacio): `cases/<buque>.json` y un registro CSV real. Mientras no lleguen, usar `cases/man_d2676_le425_478kW.json` (datos públicos; ver `data/engines/README.md` §6 para lo que falta). | 3 |
| **0.8-T2** Familia de casos por escala (E150–E153) | D | Casos de 250, 500 y 750 kW y de 2 y 6,5 MW con el mismo tipo de motor. Comando `occs scale` que barre la potencia del motor y reporta reducción neta, kW, calor, masa, altura y diámetro, y USD/t en función del MCR. | 5 |
| **0.8-T3** Reglas de escala en el absorbedor | D | Chequear que D/d_relleno ≥ 10–15 (a 0,65 m con relleno de 25 mm es 26, pero el diámetro baja con la escala) y elegir el tamaño nominal automáticamente; imponer diámetro mínimo y turndown del distribuidor por escala; hacer que el K_Ga del screening dependa del relleno usando E116, en vez del valor fijo. | 4 |
| **0.8-T4** Relleno estructurado | C | Área efectiva de Tsai y coeficientes de Billet–Schultes, como segunda implementación de la interfaz de relleno. Es necesario sobre ~2 MW, y el oráculo IDAES ya usa Tsai. | 4 |
| **0.8-T5** Calibración del equilibrio con datos medidos | C | Reemplazar el objetivo IDAES de E67 por Aronu et al. (2011) y registrar el conjunto en `validation/datasets.md`. | 3 |
| **0.8-T6** Membranas a pequeña escala | C | Barrido de diseño a 500 kW (razón de presiones, selectividad, número de etapas, módulos discretos). Mapa de membrana con planta fija, no envolvente. | 3 |

**Condición para cerrar 0.8:**

- la familia de 5 escalas corre sin errores;
- las advertencias de D/d y turndown aparecen donde corresponde;
- la curva de reducción neta frente al MCR queda en el notebook;
- el equilibrio queda dentro de la dispersión de los datos medidos en 40–120 °C, o la desviación queda documentada.

### 5.3 occs 0.9: verificación, validación y evaluación (semana 11, unas 12 h)

| Tarea | Prioridad | Qué hacer | Horas |
|---|---|---|---|
| **0.9-T1** Casos de literatura | D | Luo & Wang (2017) y Güler et al. como casos versionados con tabla "publicado frente a occs" en `validation/`. | 4 |
| **0.9-T2** Datos de costo y ACV | D | Sustituir los placeholders por cotizaciones, referencias o inventario (ecoinvent o equivalente), con la fuente citada en cada valor. | 3 |
| **0.9-T3** Propagación de incertidumbre | C | Monte Carlo sobre las entradas inciertas (inventario, K_Ga, costos, horas/año, arranques/año). Reportar intervalos de reducción neta y USD/t. | 3 |
| **0.9-T4** Validación de transientes | P | Si aparecen datos de planta piloto, contrastar `occs.dynamics` con un escalón medido. | 2 |

**Condición para cerrar 0.9:** tabla de validación con desviaciones; ningún placeholder en los casos que se presenten.

### 5.4 occs 1.0: versión estable (semana 12 o posterior, unas 10 h + [P])

| Tarea | Prioridad | Qué hacer | Horas |
|---|---|---|---|
| **1.0-T1** Congelar el API | D | Interfaz `CaptureUnit` versionada; `schema_version` en los casos JSON, con un migrador desde 0.6; versionado semántico desde aquí. | 3 |
| **1.0-T2** Documentación | D | Guía de usuario (instalación, configurar un buque, escape medido, series, mapas), más theory.md al día y el notebook actualizado. | 4 |
| **1.0-T3** Reproducibilidad | D | Un script `make_report_figures.py` que regenere todas las cifras y figuras del informe final desde los casos, con semillas fijas. | 2 |
| **1.0-T4** Integración continua | C | GitHub Actions con los tests rápidos en cada push y los lentos cada noche. | 1 |
| **1.0-T5** Optimización sobre el perfil (E160–E165) | P | Elegir carga de diseño, carga pobre y presión del regenerador que maximicen la reducción neta o minimicen USD/t evitada, con restricciones de altura, masa y kW. | 6 |
| **1.0-T6** Publicación | P | Licencia GPL-3.0 revisada, DOI en Zenodo, y CITATION.cff con el reconocimiento a HSL si se usa el oráculo IDAES. | 2 |

**Condición para cerrar 1.0:**

- todos los tests pasan, incluidos los lentos;
- la documentación permite configurar un buque nuevo sin leer el código;
- el script regenera el informe final;
- ninguna cifra publicada depende de un placeholder no declarado.

### 5.5 Resumen de esfuerzo

| Versión | Semanas | Horas [D] | Horas [C] | Horas [P] |
|---|---|---|---|---|
| 0.7 | 7–8 | 19 | 3 | — |
| 0.8 | 9–10 | 12 | 10 | — |
| 0.9 | 11 | 7 | 3 | 2 |
| 1.0 | 12 | 9 | 1 | 8 |
| **Total** | | **47** | **17** | **10** |

Con 60–70 h disponibles caben todas las [D] y la mayor parte de las [C]. Las [P] quedan para después del 13 nov.

---

## 6. Dependencias y riesgos

| Riesgo | Efecto | Mitigación |
|---|---|---|
| El socio no entrega datos de motor, carga y arranques | 0.8-T1 queda ilustrativo; no se puede fijar el término de arranques (5–17 %) | Pedirlos ahora; mantener los casos ilustrativos declarados; reportar la sensibilidad a los arranques/año |
| No hay sesión con N. Estay a tiempo | 0.7-T4 se atrasa | Entregar el .mat y un modelo Simulink mínimo de prueba, sin depender del resto de la librería |
| Faltan datos medidos de VLE | 0.8-T5 no se completa | Aronu et al. (2011) es público; si no, mantener la calibración IDAES declarada como modelo |
| El modelo dinámico no tiene validación | Los transientes quedan como orden de magnitud | Declararlo en el informe; 0.9-T4 si aparecen datos |
| Costos poco representativos a pequeña escala | USD/t no creíbles | Exponentes de escala por equipo con fuente; presentar intervalos (0.9-T3) |

---

## 7. Lista para la primera sesión

- [ ] Clonar o actualizar el repositorio y crear la rama `0.7-dynamics`
- [ ] `pip install -e .` y `pytest -m "not slow"` (340 tests)
- [ ] Correr `prototypes/loop_dynamics/` (tab → tabq → sim → maperr) y comparar con su `metrics.json`
- [ ] Leer `theory.md` §4.15–4.17 (perfil, series, mapas) y §7.2 (escalas de tiempo)
- [ ] Empezar 0.7-T1: crear `src/occs/dynamics.py` y reservar E140–E144 en `theory.md`
- [ ] Hacer 0.7-T2 (corrección de E114) en la misma rama; es pequeña y evita que se sigan produciendo figuras engañosas
