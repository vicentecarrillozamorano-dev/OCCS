# Mapa del simulador occs (v0.8) — qué hay, dónde está y qué no hace

*Esquema de navegación, 16 nov 2026. El documento maestro es `docs/theory.md`: §4 es el registro de ecuaciones
(cada E### con fuente, rango, función y test), §5 lo provisional, §6 la verificación, §7 lo que queda fuera.*

---

## 1. Qué captura físicamente

El simulador sigue el CO₂ desde el estanque de combustible hasta el tanque de CO₂ a bordo y lo cobra en
términos del buque:

```
combustible + motor ──► escape ──► quench + soplador ──► CAPTURA ──► regenerador ──► compresión/licuefacción ──► tanque
   E1–E4b                          E21–E24            │  (MEA o membranas)  E70–E76        E50–E58
                                                       │
           energía de la planta (vapor, electricidad, bombas, agua de mar) E40–E48  ──►  reducción NETA E43
```

- **Captura con MEA:** absorbedor de *screening* (HTU–NTU) o *rate-based* (perfil axial, dos películas,
  reacción química vía factor de mejora, equilibrio por especiación).
- **Captura con membranas:** una etapa binaria o cascada multicomponente.
- **Escala buque:** perfil de carga del motor, serie de tiempo, dinámica del lazo de solvente, layout (volumen,
  masa, área), costos y ACV de screening.
- **Cifra clave:** reducción neta = CO₂ capturado − CO₂ que emite la propia planta (E43), no la fracción capturada.

---

## 2. Carpetas del repositorio

| Carpeta / archivo | Qué contiene | Cuándo ir ahí |
|---|---|---|
| `src/occs/` | El paquete (ver §3) | Revisar o cambiar el modelo |
| `docs/theory.md` | Registro de ecuaciones E1–E155, convenciones, balances, verificación, alcance | **Siempre primero** para entender una ecuación |
| `docs/PLAN_hacia_1.0.md`, `PLAN_0.7_mientras_cliente.md` | Hoja de ruta, convenciones obligatorias (§4), tareas | Planificar trabajo nuevo |
| `docs/data_request_client.md` | Datos que se piden al armador | Caso real (THEMS) |
| `CHANGELOG.md` | Qué cambió en cada versión y cómo se movieron las cifras | Entender por qué un número es el que es |
| `cases/*.json` | Casos de entrada con unidades explícitas (remolcador proxy 478 kW ×2, 500 kW ilustrativo, buque de referencia 6,5 MW, Oh 2024 LNG, MAN D2676) | Correr un escenario |
| `data/engines/` | Fichas públicas de motores 450–500 kW, precios, fuentes | Datos de motor |
| `examples/` | `tug_study.py` + `results/tug_study.json`; registro de carga ilustrativo | Estudio del remolcador (H2) |
| `notebooks/tutorial_remolcador_es.ipynb` | Tutorial en español del API | Aprender a usar el paquete |
| `tests/` | ~25 archivos, > 340 tests (cada ecuación con su test) | Ver cómo se verifica algo |
| `validation/` | Matriz V&V, datasets medidos (VLE, ΔH), oráculo IDAES, comparaciones con plantas y estudios marinos | Validación contra literatura |
| `prototypes/loop_dynamics/` | Prototipo que originó `dynamics.py` | Histórico |
| `refs_litrev/` *(no versionado)* | PDFs de literatura | Fuentes |
| `agents/`, `proyecto_*/` *(no versionados aún)* | Agentes y entregables de los cursos | Gestión de los frentes |

---

## 3. Módulos de `src/occs/` y ecuaciones

### 3.1 Núcleo de la cadena (un punto de operación)

| Etapa | Módulo | Ecuaciones | Fenómeno | `theory.md` |
|---|---|---|---|---|
| Entrada | `case.py`, `units.py`, `constants.py` | — | Lectura del JSON, unidades obligatorias, valores por defecto | §1 |
| Corrientes | `streams.py` | E5 | Referencia de entalpía única (gas ideal, 298,15 K) | §1.3 |
| Motor y escape | `fuel.py` | E1–E4b | Consumo (SFOC), CO₂ del combustible, exceso de aire, composición del escape; escape medido | §4.1 |
| Acondicionamiento | `conditioning.py` | E21–E24 | Quench (enfriamiento y condensación de agua), soplador | §4.3 |
| Captura (interfaz) | `capture/base.py` | — | Interfaz común `CaptureUnit` | §2.1 |
| Absorbedor screening | `capture/absorber_ntu.py` | E10–E19 (incl. E12b, E12c) | HTU–NTU con equilibrio curvo, pinch, ΔT adiabático, ΔP e inundación, diámetro | §4.4 |
| Absorbedor rate-based | `capture/absorber_rate.py` | E90–E91, E96–E100 | Balances axiales gas/líquido (volúmenes finitos), dos películas en serie, agua, energía con calor de absorción y bulge, homotopía + Newton | §4.13 |
| Relleno | `packing/onda.py`, `packing/lumped.py` | E85–E89 | Área mojada, k_L, k_G (Onda 1968), h_T (Chilton–Colburn), difusividad gas | §4.11 |
| Factor de mejora | `transport/enhancement.py` | E92–E95 | Hatta, E∞, Ha/tanh Ha, DeCoursey (por defecto) | §4.12 |
| Membrana 1 etapa | `capture/membrane_ws.py` | E30–E35 | Flujo cruzado binario (referencia analítica) | §4.5 |
| Membrana cascada | `capture/membrane_cascade.py` | E36–E39b | Multicomponente, reciclo, Anderson | §4.10 |
| Regenerador | `loop.py` | E70–E76 | Stripper limitado por equilibrio, duty del rehervidor (sensible + reacción + vapor), condensador, enfriador | §4.9 |
| Almacenamiento | `storage.py` | E50–E58 | Potencia de licuefacción, inventario por viaje, tanque; modos refrigerado / presurizado / gas (Span–Wagner, compresión multietapa, Barlow, Peng–Robinson) | §4.7 |
| Energía del buque | `energy.py` | E40–E46 | Combustible extra para electricidad y vapor, crédito de calor residual, **reducción neta E43** | §4.6 |
| Bombas | `auxiliaries.py` | E47–E48 | Bombas de solvente y de agua de mar | §4.6b |
| Orquestación | `chain.py` | — | Une todo en el orden anterior y cierra balances | §2, §3 |

### 3.2 Propiedades (`properties/`)

| Módulo | Ecuaciones | Contenido |
|---|---|---|
| `gas.py` | E6–E8 | Gas ideal, c_p(T) cúbico, presión de vapor |
| `vle.py` | — | Selector de modelo de equilibrio: `speciation` (defecto) o `screening` |
| `mea_vle_screening.py` | E9, E20 | Correlación empírica de 0.1 para p*CO₂; volatilidad de MEA |
| `mea_speciation.py` | E60–E67 | Red de 8 especies (Kent–Eisenberg, actividades ideales), Henry por analogía N₂O, difusividad, cinética k₂ (Hikita), offsets calibrados a Aronu 2011 + Jou 1995 |
| `mea_calorimetry.py` | E68 | ΔH_abs calorimétrico (Kim & Svendsen 2007), defecto en el regenerador |
| `table.py` | E101 | Tabla bicúbica de p*, ΔH, x_H₂O y amina libre para el solver |
| `thermo_harness.py` | E80–E82 | Arnés de prueba: punto de burbuja, flash, etapa adiabática |
| `data/mea_chemistry.json`, `mea_vle_anchors.json` | — | Constantes de equilibrio y anclas |

### 3.3 Capa buque y escenarios

| Módulo | Ecuaciones | Contenido | CLI |
|---|---|---|---|
| `profile.py` | E110–E112 | Diseño a una carga + operación off-design con geometría fija sobre el perfil de carga | `occs profile` |
| `timeseries.py` | E113–E114 | Registro de carga cuasi-estacionario (retardo solo en el calor) | `occs series` |
| `dynamics.py` | E140–E146 | Inventarios rico/pobre, stripper limitado, retardo de calor, arranque en frío, standby | `occs dynamic` |
| `export.py` | E115 | Mapas por carga para Simulink (.mat/.csv) | `occs map` |
| `layout.py` | E150–E155 | Altura total, masa de carcasa, stripper, intercambiadores, estanques, área/volumen/masa | `occs layout` |
| `economics.py` | E120–E125 | CAPEX por escalamiento, OPEX, CRF, USD/t capturada y evitada, tornado | `occs econ` |
| `lca.py` | E130–E133 | ACV de screening (WtT, solvente, acero/membrana) | `occs lca` |
| `diagnostics.py` | E102, E116 | Chequeo de Henry (fugacidad virial); K_G a efectivo de la columna rate-based | `occs diagnose` |
| `reporting.py`, `pfd.py`, `cli.py` | — | Informes, PFD en SVG, línea de comandos | `occs run`, `occs pfd` |

Bloques de etiquetas libres para lo nuevo: E140–E149 (dinámica), E150–E159 (escalas), E160–E169 (optimización).

---

## 4. Alcance (lo que sí hace bien)

- Estado estacionario de diseño y evaluación sobre un **perfil de carga**; contabilidad **neta** de CO₂.
- Absorbedor rate-based rápido (0,1–0,5 s por columna) con bulge de temperatura; verificado con soluciones
  analíticas y orden de convergencia, y comparado con IDAES como oráculo (no dependencia).
- Equilibrio CO₂–MEA validado contra mediciones (Aronu 2011, Jou 1995) con desviación documentada; ΔH_abs
  calorimétrico en el regenerador.
- Dimensiones, masa y volumen de la planta (layout) y comparación de modos de almacenamiento.
- Dependencias mínimas (numpy, scipy); trazabilidad ecuación → fuente → test.

## 5. Limitaciones principales (dónde mirar)

| Limitación | Efecto | Dónde está documentado |
|---|---|---|
| Transferencia con Onda 1968 (relleno aleatorio genérico), a_e = a_w; sin relleno estructurado activo | Altura de columna incierta; es la mayor diferencia frente a IDAES | `theory.md` §4.11, §6.5; matriz V5 |
| Factor de mejora con DeCoursey (aproximación cerrada), película isotérmica | Sesgo posible en el flux y la altura | §4.12; matriz V4 (pendiente) → proyecto MCFT |
| Propiedades del líquido constantes; D_MEA/D_CO₂ = 0,5 sin fuente; bug de μ_agua a 25 °C en D_A | D_A ~28 % alto a 40 °C | `contexto_magister_occs_mcft.md` §4 |
| Especiación con actividades ideales; sesgo residual en carga pobre (−0,21 en ln p*) | Fuerza impulsora al tope de la columna | §5.1, §6.9 |
| Discretización axial de 1.er orden (≈14 celdas) | Error numérico moderado | §4.13 |
| Columna cuasi-estacionaria; dinámica solo en el lazo (inventarios) | No válido para maniobras, arranques/paradas finos de la columna | §7.2 |
| Movimiento del buque, aerosoles y degradación de MEA no modelados | Fuera de alcance | §7.1 |
| Diámetro fijado con la altura de screening, sin re-chequeo de ΔP con la rate-based [verificar] | Posible subestimación de ΔP | `contexto_magister_occs_mcft.md` §5 |
| Costos, factores de ACV, perfil del remolcador, márgenes del layout y kWh/t del modo refrigerado son `PLACEHOLDER` | Cifras económicas y de layout son ilustrativas | §5.3–5.4; CHANGELOG 0.8 |
| Validación contra piloto (Notz 2012, TCM) aún pendiente | La columna completa no está validada contra planta | matriz V6, V7, V9 |

## 6. Rutas rápidas por tema

- **"¿De dónde sale la altura de la columna?"** → `absorber_rate.py` + `packing/onda.py` + `enhancement.py`;
  `theory.md` §4.11–4.13; diagnóstico E116.
- **"¿Por qué la reducción neta es menor que la captura?"** → `energy.py` (E40–E46), `loop.py` (E73–E74);
  `theory.md` §3.3.
- **"¿Cuánto ocupa y pesa?"** → `layout.py` (E150–E155), `storage.py` (E50–E58); `occs layout caso.json`.
- **"¿Qué tan bueno es el equilibrio?"** → `properties/mea_speciation.py`; `validation/measured_vle_comparison.py`;
  `theory.md` §6.9.
- **"¿Cómo cambia con la carga del motor?"** → `profile.py`; `occs profile caso.json --sweep 0.5 0.75 0.9`.
- **"¿Qué falta validar?"** → `validation/verification_matrix.md`.
