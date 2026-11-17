# Registro de fuentes — Proyecto H2 (IIQ3843)

## Changelog
- **17 nov 2026 (3):**
  - F7 corregida: 5 148 HP (3 840 kW) y 28,8 m de eslora (Asenav). Se descarta el dato de 23 m de magicport.
  - Nuevas F27 a F29: Damen ASD 2810, Güler y Ergin 2021 (Tabla 5) y emisiones de remolcadores calculadas con Kose.
  - Nota sobre calado aéreo: no se encontró ningún dato público.
- 17 nov 2026 (2): F24–F26 (CAT 3516C, US EPA, West P&I).
- 16 nov 2026 (2): lectura de los 11 PDFs con paywall agregados por Vicente.
- 16 nov 2026: creación.

Regla (agente_hidrogeno.md §6): ningún dato entra a un caso sin fuente. **Estado:** *leído* (abrí el texto o el resumen y la cifra viene de ahí), *secundario* (lo vi citado por terceros), *[verificar]* (falta abrir la fuente primaria o leer un valor de una figura).
PDFs en `refs_litrev/` (no versionado). Búsqueda inicial: 16 nov 2026 con Crossref, DuckDuckGo y el navegador integrado. Los artículos con paywall los agregó Vicente el mismo día.
*Actualizado: 16 nov 2026 (2), con la lectura de los 11 PDFs nuevos.*

## 1. Fuentes y lo que aporta cada una

### 1.1 Captura a bordo: diseño, altura y perfil de carga

| # | Referencia (APA) | Dato usado | Ubicación | Estado | Aporte al proyecto |
|---|---|---|---|---|---|
| F1 | Oh, J., Kim, D., Roussanaly, S., Anantharaman, R., & Lim, Y. (2024). Optimal capacity design of amine-based onboard CO₂ capture systems under variable marine engine loads. *Chem. Eng. J., 483*, 149136. https://doi.org/10.1016/j.cej.2024.149136 | Motor de 18,2 MW; carga media del perfil 49 % (36–60 %); relleno fijo en 10 m "por espacio limitado y operación del radar"; turndown de 2,5:1; Ø 3,21–4,03 m; evitación de 56–59 %; óptimas las capacidades pequeñas | §3.1–3.3, §4.2–4.3, Tablas 2, 4 y 8, §6.2 | leído | **Alto.** Es el método que occs implementa (E110–E112) y el antecedente directo de la brecha |
| F2 | Kim (2026). Variable-load design of MEA-based onboard carbon capture for LNG-fueled ships with ORC support. *J. Mar. Sci. Eng., 14*(11), 1056. https://doi.org/10.3390/jmse14111056 | Relleno fijo en 10 m; Ø 3,23–4,06 m; matriz 5 × 5 sin ponderar por viaje | §2.2, §3.1, §4.1 | leído **[verificar el nombre completo del autor]** | **Alto (brecha).** También fija la altura |
| F3 | Elkafas, A. G., & Lazakis, I. (2026). Integrated dynamic, regulatory, and economic assessment of onboard carbon capture systems. *J. Clean. Prod., 567*, 148640. https://doi.org/10.1016/j.jclepro.2026.148640 | Datos operacionales reales; 2–16 t/h; evitación de 19–74 %; óptimo en 10 t/h con 70,1 % | resumen | leído | **Medio.** Antecedente "dinámico", pero en un portacontenedores; no trata la altura |
| F4 | Zhao, Li, Zhang, & Song (2025). Current status of onboard carbon capture and storage (OCCS) system: A survey of technical assessment. *Carbon Capture Sci. Technol., 15*, 100402. https://doi.org/10.1016/j.ccst.2025.100402 | "La altura de las columnas es un factor limitante importante"; la carga varía continuamente pero se suponen 75–100 %; tabla de capturas por solvente | §2.2.3(4), §2.5, Tabla 2 | leído (PDF completo) **[verificar los nombres completos]** | **Alto (brecha).** Confirma que la revisión no trata embarcaciones portuarias ni el movimiento del buque |
| F13 | Feenstra, M., Monteiro, J., van den Akker, J. T., Abu-Zahra, M. R. M., Gilling, E., & Goetheer, E. (2019). Ship-based carbon capture onboard of diesel or LNG-fuelled ships. *Int. J. Greenh. Gas Control, 85*, 1–10. https://doi.org/10.1016/j.ijggc.2019.03.008 | Buques de 1 280 kW (fluvial) y 3 000 kW (carga); **diseño a 100 % de carga** ("conservador"); absorbedor **H = 10 m, Ø = 1,5 m**, stripper de 14 m, quench de 13,9 m (3 000 kW); los equipos se ubican en la casa de máquinas y la chimenea "por la altura de las columnas"; cita cargas típicas de 10–25 % en un crucero del Báltico | §2.1–2.2, Tabla 8, §6.3 | leído | **Alto.** Es el antecedente más cercano en escala (MW). Diseña en un solo punto (100 %), sin perfil. **Chequeo cruzado:** su absorbedor de 10 m es del mismo orden que el relleno de occs (10,1 m para 90 %) |
| F14 | Tian, Y., Tian, Z., Gao, W., Zhou, Y., Zhang, Y., Jin, X., Bolat, P., Zhou, Y., & Wang, X. (2025). Experimental study of onboard carbon capture pilot plant with a compact integrated stripper under variable parameters. *J. Clean. Prod., 522*, 146362. https://doi.org/10.1016/j.jclepro.2025.146362 | Piloto con absorbedor de 3,7 × 0,16 m, CO₂ de 4–10 %, L/G de 2–6; captura máxima de 88,6 %; 3,97 MJ/kg CO₂; **declara no haber explorado "el efecto de la altura de la torre ... particularmente importante en entornos marinos con espacio limitado"** | resumen, Tabla de equipos, §5 | leído | **Medio-alto.** Cita textual que respalda la brecha. Posible punto de contraste (escala de laboratorio, efecto pared) |
| F15 | Di, X., Ma, J., & Huang, Y. (2019). Mass-transfer area in a pilot-scale structured-packing column under different types of ship motion. *Chem. Eng. Sci., 203*, 302–311. https://doi.org/10.1016/j.ces.2019.03.056 | Columna de 0,8 m con Mellapak 250X; la inclinación de 3–5° **siempre reduce** el área de transferencia; el efecto crece con la velocidad del gas; balance, heave y sway según el período | §4.1–4.4 | leído (las magnitudes están en figuras) **[verificar el % en la Fig. 4]** | **Medio (barrera).** El movimiento del buque reduce el área efectiva → la altura de occs sería optimista |
| F16 | Zhang, M., Li, Y., Li, Y., Han, H., & Teng, L. (2017). Numerical simulations on the effect of sloshing on liquid flow maldistribution of randomly packed column. *Appl. Therm. Eng., 112*, 585–594. https://doi.org/10.1016/j.applthermaleng.2016.10.049 | Relleno aleatorio (Pall) bajo sloshing: con L/D = 3, la inclinación máxima debe ser **< 3°**; la mala distribución **aumenta con L/D** (estudiado 1,5–5); ~10 % de área seca | resumen, §5.4, conclusiones | leído | **Medio-alto (barrera nueva).** El proxy de 478 kW tiene L/D ≈ 9 por lecho, más esbelta que lo estudiado. El caso San Antonio (Ø 1,54 m) tiene ≈ 3,3 por lecho, **justo el caso de Zhang (< 3°)**. No solo importa la altura, también la esbeltez |

### 1.2 Remolcadores: tamaño, perfil y emisiones

| # | Referencia | Dato usado | Ubicación | Estado | Aporte |
|---|---|---|---|---|---|
| F17 | Menon, N. V., & Chan, S. H. (2022). Technoeconomic and environmental assessment of HyForce, a hydrogen-fuelled harbour tug. *Int. J. Hydrogen Energy, 47*, 6924–6935. https://doi.org/10.1016/j.ijhydene.2021.12.064 | Remolcador de 2 MW y 45 t de BP; **perfil (Tabla 2): idling 60 %, tránsito 15 %, standby 10 %, remolque 15 %** (repartido 35/35/15/15 % entre 25/50/75/100 % de BP); **potencia por modo (Tabla 3): 400 / 800 / 600 / 700–1 940 kW**; 12 h/día (supuesto); los remolcadores van de < 250 a 3 000 kW de potencia al eje [cita MESD 2020] y emitieron **40,3 Mt de CO₂ en 2018** [cita el Cuarto Estudio GEI de la IMO, Faber et al. 2020] | Introducción, Tablas 2–3 | leído. El perfil es **predicho, no medido**; el 40,3 Mt es **[verificar en Faber et al. 2020]** | **Alto.** **Reemplaza el perfil placeholder** en el caso San Antonio (carga media 0,295). Doble puente con H₂: es un remolcador a H₂ |
| F18 | Kose, S. (2026). Spatial response of harbor craft emissions to tugboat electrification: a 3-year activity-based assessment in the Eastern Mediterranean. *Environ. Sci. Pollut. Res., 33*, 4908–4924. https://doi.org/10.1007/s11356-026-37619-w | 3 remolcadores con CAT 3512B/C de **1 230–1 765 kW** (Tabla 1); **tiempo de operación medido de 1 871–3 991 h/año** (media de 9 años-remolcador: 3 186 h; Tablas 2–4, sumas mías); ≈ 0,9 h por maniobra; factor de carga de 0,58 "medido en terreno" | Tablas 1–4 y 7 | leído | **Alto.** **Horas anuales con fuente:** el placeholder de 2 600 h queda dentro del rango; el caso San Antonio usa 3 190 h |
| F19 | Schlaerth, H., Ko, J., Sugrue, R., Preble, C., & Ban-Weiss, G. (2021). Determining black carbon emissions and activity from in-use harbor craft in Southern California. *Atmos. Environ., 256*, 118382. https://doi.org/10.1016/j.atmosenv.2021.118382 | Por AIS (2017): los remolcadores sumaron 264 280 h de operación a < 24 mn y pasaron más tiempo "no idle" a < 3 mn de la costa que cualquier otro tipo de buque; el tiempo detenido se estimó en 145 398 h/año | §3.1, Tabla A.3 | leído | **Bajo para el modelo** (no trae la distribución de carga del motor ni potencias). Sirve para la **relevancia**: los remolcadores concentran la actividad costera |
| F7 | Mundo Marítimo (s. f.). Ultratug destina dos remolcadores de última generación al puerto de San Antonio. | *Riñihue* y *Neltume* (Asenav, Valdivia): **5 148 HP, 73,5 t de BP, 28,8 m de eslora** | — | leído (17 nov) **[agregar la fecha]** | **Alto.** Escala: 5 148 hp × 0,7457 = **3 840 kW**. (El dato anterior de 23 m de magicport se descarta.) |
| F20 | Sanmar / Ultratug (2025–2026), notas de prensa de entrega de los remolcadores RAmparts 2400SX-MKII: 2 × CAT 3516E de ≥ 2 200 kW, 75 t de BP | — | — | leído (resumen del buscador) | Cota superior de potencia de la flota nueva (4,4 MW) |
| F21 | SAAM Towage (2025, 31 jul). Refuerza su flota... | **BP medio de la flota de Chile y Perú: 65 t**; unidades nuevas de 24,4 m de eslora y 80 t de BP | — | leído (resumen del buscador) | Confirma que 3,7 MW es representativo (65–80 t de BP) |
| F8 | Jamma, Bujlo, & Ulleberg (2026). *Energy Convers. Manag. X, 30*, 101780 | Remolcador de 2 × 1 323,5 kW; perfil medido de 3 h 15 min; carga media ≈ 19 % (**cálculo mío**) | Fig. 1b | leído **[verificar]** | **Bajo-medio.** Contraste: perfil medido con carga aún más baja |
| F6 | Baird Maritime (2025). Best Small Harbour Tug — Rascal. | Timonera baja y mástil abatible para trabajar bajo el abanico de proa | — | leído (resumen) | Argumento cualitativo de la restricción de altura |

### 1.3 Almacenamiento, contexto e industria

| # | Referencia | Dato usado | Estado | Aporte |
|---|---|---|---|---|
| F22 | Seo, Y., Huh, C., Lee, S., & Chang, D. (2016). Comparison of CO₂ liquefaction pressures for ship-based carbon capture and storage (CCS) chain. *Int. J. Greenh. Gas Control, 52*, 1–12. https://doi.org/10.1016/j.ijggc.2016.06.011 | 7 presiones de licuefacción entre 6 y 65 bar; alimentación a 1,8 bar y 40 °C (como el stripper de occs); al subir la presión, la compresión sube y la refrigeración baja; **óptimo por costo de ciclo de vida: 15 bar / −27 °C** (cadena a gran escala); compara el Linde–Hampson preenfriado con el ciclo cerrado | leído (las potencias están en la Fig. 11) **[verificar los valores de la Fig. 11]** | **Alto para la opción B.** Marco para el modelo de licuefacción y para un **cuarto modo a 15 bar** |
| F11 | Park, Ji, Cheon, & Lee (2025). *J. Mar. Sci. Eng., 13*, 1976 | Compresión de vapor: COP 8,35 % mayor y consumo específico 11,45 % menor que Linde–Hampson | leído (resumen) | Medio: elección del ciclo |
| F23 | ICS (2026, 25 sep). *OCCS — An independent study — Key findings and policy issues* (MEPC 85/7/10). IMO. | La absorción es la más madura, pero depende de instalaciones de recepción; **más adecuada para buques en rutas regulares** (§8, §15); el tráfico tramp es ≈ 2/3 de la flota; EEDI, EEXI y CII no reconocen la captura (§23) | leído (documento completo) | **Alto (relevancia).** El remolcador es el caso extremo de "ruta regular": vuelve al mismo puerto cada día |
| F5 | Morgan, P. (2026, 1 jul). The state of onboard carbon capture at sea in 2026. *gCaptain*/World Ports (resume el informe LR Advisory para ICS) | TRL 7–8; captura de 70–95 %; penalización de 9–30 %; < 10 puertos con recepción; metanol verde Panasia/HMM | secundario (las cifras no están en MEPC 85/7/10; están en el informe completo) | Medio |
| F9 | Ministerio de Energía (2020). *Estrategia Nacional de Hidrógeno Verde* | 25 GW de electrólisis "construida y en desarrollo" al 2030 (p. 20); transporte marítimo con derivados del H₂ (p. 13); metanol verde (p. 14) | leído | Puente con H₂ |
| F10 | IMO (2025, 17 oct). *IMO net-zero shipping talks to resume in 2026* | Net-Zero Framework aplazado; prensa: reanudación en diciembre de 2026 | secundario **[verificar la fecha]** | Cuña de relevancia (opcional) |
| F12 | Nuran et al. (2025). *Sustainability, 17*, 5834 | Escenarios de remolcadores híbridos | resumen | Bajo |


### 1.4 Agregadas el 17 nov (guion v2)

| # | Referencia | Dato usado | Estado | Aporte |
|---|---|---|---|---|
| F24 | Caterpillar (s. f.). *3516C DITA marine performance data sheet, tug & salvage, 2 350 bkW @ 1 800 rpm* (PDS DM8435-04). emc.cat.com | Curva de hélice: potencia, BSFC (203–219 g/kWh entre 9 y 100 %), aire de admisión y combustible por punto. **λ calculado por mí** (aire a 25 °C y 1 bar, diésel de 0,838 kg/L, AFR estequiométrico de 14,5): ≈ 2,0 entre 23 y 100 % de carga; 2,6 al 13 %; 3,0 al 9 % | leído vía WebFetch **[verificar en el PDF; supuestos de densidad]** | **Alto.** Contraste del mapa del motor: el real queda entre las dos variantes de occs |
| F25 | US EPA (s. f.). *Greenhouse gas emissions from a typical passenger vehicle* | 4,6 t de CO₂ por año (22,2 mpg; 11 500 mi/año) | leído | Cuña: 2 515 / 4,6 = 547 autos |
| F26 | West of England P&I (s. f.). *The risk of tugs capsizing due to girting* (boletín de prevención de pérdidas) | "Tugs generally have a small freeboard"; el momento escorante crece con la altura del punto de tiro | leído | Barrera de la altura: margen de estabilidad del remolcador |

### 1.5 Agregadas el 17 nov (3)

| # | Referencia | Dato usado | Estado | Aporte |
|---|---|---|---|---|
| F27 | Damen (s. f.). *ASD Tug 2810, brief specification* (MV Lynx, 2015) | 28,67 × 10,43 × 4,60 m (puntal); calado de 4,94 m; 4 935 bhp; 60,7 t de BP | leído (WebFetch) | Remolcador del mismo tamaño que el *Riñihue*. **No informa altura ni calado aéreo** |
| F28 | Güler, E., & Ergin, S. (2021). *Int. J. Greenh. Gas Control, 110*, 103438, Tabla 5 (VLCC) | Licuefacción: 820,7 kW en total; **247,2 t de equipos de licuefacción**; equipos de captura 526,7 t; compresión de CO₂ en 2 etapas y refrigeración con NH₃ en 2 etapas | leído (PDF en refs_litrev) | Dificultad de licuar a bordo (masa y potencia) |
| F29 | Emisiones de remolcadores a partir de Kose (2026), **cálculo propio** con E = P × LF × OT × EF (LF 0,58; EF 620 g/kWh) | Remolcadores de 1,2–1,8 MW: 830–2 530 t de CO₂/año (media de 1 860 t; 9 años-remolcador). La flota total del puerto (3 remolcadores + 2 embarcaciones) baja de 6 852 a 6 200 t (texto de Kose) | cálculo | Contraste bibliográfico de la cuña |

**Calado aéreo de remolcadores:** no encontré un valor público (Damen, Robert Allan, Crowley y Uzmar no lo informan en sus fichas; solo hay menciones cualitativas a "timonera baja, mástil abatible" para trabajar bajo el abanico). Para justificar la altura se usa: (i) 15 m ≈ la mitad de la eslora (28,8 m); (ii) Oh 2024 y Kim 2026 limitan la torre a 10 m incluso en buques de 18 MW; (iii) Robert Allan / Baird 2025 (trabajo bajo el abanico de proa); (iv) West P&I (poco francobordo, estabilidad). **Pendiente:** pedirle al armador la altura disponible (THEMS/Ultratug) o buscar los planos de disposición general.

## 2. Cálculos propios (no son fuentes)

- Estequiometría CO₂ + 3 H₂ → CH₃OH + H₂O: 0,1374 t de H₂ y 0,7280 t de CH₃OH por t de CO₂.
- Perfil placeholder del proxy: 900/2 600 = 34,6 % en ralentí; carga media de 0,352.
- 5 148 hp × 0,7457 = 3 839 kW → 3 840 kW (escala San Antonio; antes 5 000 hp → 3 730 kW).
- Servilleta de la emisión anual: 3 840 kW × 0,295 (carga media de Menon y Chan) × 3 190 h × 0,62 t/MWh = 2 240 t de CO₂/año ≈ 487 autos (4,6 t/año).
- λ del CAT 3516C: aire (m³/min × 60 × 1,17 kg/m³) / (combustible L/h × 0,838 kg/L × 14,46) ≈ 1,95–2,09 entre 23 y 100 % de carga.
- Perfil de Menon y Chan expresado como fracción de los 2 000 kW instalados: 0,20 (60 % del tiempo), 0,30 (10 %), 0,35 (5,25 %), 0,40 (15 %), 0,543 (5,25 %), 0,714 (2,25 %), 0,97 (2,25 %); carga media de 0,295.
- Horas medias de Kose (2026): (3 900 + 1 871 + 1 991 + 2 604 + 3 991 + 3 487 + 3 378 + 3 985 + 3 465) / 9 = 3 186 h/año.

## 3. Pendientes de fuente

- Kwak et al. (2024), *Fuel, 358*, 130082: absorción en el escape de un motor HiMSEN de 1,075 MW (citado en Zhao 2025, Tabla 2). Es con NaOH, no con MEA, así que la prioridad es baja.
- Faber et al. (2020), *Fourth IMO GHG Study*: confirmar las 40,3 Mt de CO₂ de los remolcadores en 2018.
- US EPA (2022), EPA-420-B-22-011: factores de carga de embarcaciones portuarias (en las tablas CSV).
- Ficha técnica del *Riñihue*/*Neltume* (motores) con Ultratug o en Equasis.
