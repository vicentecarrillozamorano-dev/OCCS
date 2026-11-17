# Proyecto H2 (IIQ3843): alcance, brecha y resultados para la CR2

## Changelog
- **17 nov 2026 (3):** caso San Antonio a 3 840 kW (5 148 HP) y 28,8 m; archivos de caso renombrados a `tug_h2_sanantonio.json` y `tug_h2_sanantonio_lambda_const.json`; almacenamiento comparado con occs; ver §10.
- 16 nov 2026 (2): fuentes con paywall, caso San Antonio a 3 730 kW (§9).
- 16 nov 2026: creación (§0–§8).

*16 nov 2026 · agente Hidrógeno · borrador para discutir con Vicente, no para presentar tal cual.*
*Todas las cifras de occs vienen del remolcador **proxy** (MAN D2676 LE425, 478 kW, MGO) con un perfil de operación **PLACEHOLDER** de 2 600 h/año. Lo que no está verificado contra la fuente se marca **[verificar]**.*

---

## 0. En cinco líneas

1. **Brecha:** los estudios que diseñan la captura a bordo con el perfil de carga real (Oh 2024, Kim 2026, Elkafas 2026) son de buques oceánicos de más de 10 MW, y todos **fijan la altura de la columna en 10 m** para dimensionar solo el diámetro. En un remolcador, en cambio, **la altura es la restricción** y más de la mitad de las horas son a ≤ 25 % de carga (58 % en el perfil placeholder). Nadie ha cuantificado esa combinación.
2. **Pregunta:** ¿cuánto CO₂ neto se evita en un año de operación portuaria con una columna que quepa en un remolcador, y qué palancas bajan la altura sin perder reducción neta?
3. **Resultado 1 (verificado hoy):** con 90 % de captura de diseño, el absorbedor mide **14,9 m** (10,1 m de relleno) y esa altura **no cambia con el tamaño del motor**: con 4 × la potencia sube el diámetro (0,55 → 1,10 m), pero la altura no.
4. **Resultado 2:** los rendimientos son decrecientes. Con 70 % de diseño la columna mide 9,6 m y la reducción neta es de 62 %; con 90 %, 14,9 m y 70 %. Es decir, **5,3 m más de columna compran solo 8,5 puntos netos**. Además, dimensionar el diámetro a plena carga sube la reducción neta 1,4–2,5 puntos con la misma altura.
5. **Propuesta al 9 dic:** reemplazar los placeholders que más pesan en la altura (perfil de carga con fuente y validación del absorbedor contra planta piloto), estudiar las palancas de altura y calcular la cadena de almacenamiento diario hacia e-metanol con H₂ verde. Ese es el puente con el curso.

---

## 1. Qué verifiqué hoy corriendo occs

Ejecuté occs en la nube sobre una copia del repositorio (no hay shell en tu PC desde esta sesión); **no se modificó nada de `src/occs/` ni de `cases/`**.

| Verificación | Resultado |
|---|---|
| `pytest -m "not slow"` | **395 pasan**, 4 omitidos (lentos), 0 fallan (4 min 53 s) |
| `python examples/tug_study.py` vs `examples/results/tug_study.json` guardado | idéntico: diferencia relativa máxima 4 × 10⁻¹⁵ |
| Cifra "70 % → 9,7 m" del CHANGELOG 0.8 | La corrida da **9,58 m** de altura total (5,68 m de relleno) con λ variable y 9,55 m con λ constante, ambos con diseño al 75 %. Con diseño al 50 % da 9,65 m. El 9,7 m del CHANGELOG es un redondeo hacia arriba o viene de otra configuración; **usar 9,6 m** y corregir el CHANGELOG al integrar a `main`. |
| Escalamiento (motor × 4 = 1 912 kW, mismo perfil) | Diámetro 0,55 → 1,10 m (∝ √caudal); **relleno 10,10 m y altura 14,89 m idénticos**; captura y reducción neta idénticas. |

Script nuevo, reproducible: `proyecto_h2/scripts/barrido_altura_captura.py` (llama a `profile.evaluate` y `layout.evaluate`; resultados en `proyecto_h2/resultados/*.json`). Figura: `proyecto_h2/figuras/altura_vs_captura.png`.

---

## 2. Qué dice la literatura (lo que leí hoy)

| Trabajo | Buque / escala | Cómo trata la carga variable | Cómo trata la altura | Relevancia |
|---|---|---|---|---|
| Oh et al. (2024), *Chem. Eng. J.* 483, 149136 (acceso abierto) | Portacontenedores de 3 840 TEU, WinGD 6X72DF de 18,2 MW, GNL | Cinco capacidades de diseño (50–90 % de carga) evaluadas sobre un perfil real (carga media 49 %, entre 36 y 60 %) | **Relleno fijo en 10 m** "por espacio limitado y operación del radar"; turndown de 2,5:1 por la altura limitada y el movimiento del buque | Método base que occs ya implementa (E110–E112). Conclusión: **conviene la capacidad pequeña** (evitación de 56–59 %) |
| Kim (2026), *J. Mar. Sci. Eng.* 14, 1056 (acceso abierto) | El mismo motor de 18,2 MW | Matriz de diseño × operación 5 × 5 (50–90 %), **sin ponderar por viaje** | **Relleno fijo en 10 m**; solo varía el diámetro (3,23–4,06 m) | Confirma que la sobrecarga degrada la captura de forma asimétrica. Deja fuera el almacenamiento, la ponderación por viaje y la dinámica |
| Elkafas y Lazakis (2026), *J. Clean. Prod.* 567, 148640 (acceso abierto) | Portacontenedores con datos operacionales reales | Marco dinámico; capacidades de 2–16 t CO₂/h | Espacio medido en TEU desplazados | Óptimo en 10 t/h con 70,1 % de evitación. Es el antecedente "dinámico", pero en un buque grande |
| Zhao et al. (2025), *Carbon Capture Sci. Technol.* 15, 100402 (revisión, acceso abierto) | Panorama general de OCCS | Señala que la carga "varía continuamente" y que casi todos los estudios suponen 75–100 % | "La altura de las columnas es un factor limitante importante" (§2.2.3) | **No aborda buques pequeños ni el movimiento del buque** |
| LR Advisory para ICS (2026), vía gCaptain/World Ports, 1 jul 2026 **[verificar en el informe primario, MEPC 85/7/10]** | Industria | — | — | Aminas en TRL 7–8, captura de 70–95 %, penalización de combustible de 9–30 %; **menos de 10 puertos** con recepción de CO₂, casi todos en el norte de Europa; buques pequeños con costos desproporcionados; demostración de captura → metanol verde (Panasia/HMM) |
| Robert Allan / Baird Maritime (2025) | Remolcadores de asistencia | — | Se diseñan con timonera baja y mástil abatible para trabajar **bajo el abanico de proa** de los buques | Argumento físico de por qué la altura es crítica en un remolcador **[verificar si hay una norma o cifra de calado aéreo]** |
| Ultratug (Mundo Marítimo) | Remolcadores *Riñihue* y *Neltume*, San Antonio | — | — | > 5 000 HP y 73,5 t de bollard pull: un remolcador real de San Antonio tiene **≈ 3,7 MW, unas 8 veces el proxy** |
| Jamma et al. (2026), *Energy Convers. Manag. X* 30, 101780 (acceso abierto) | Remolcador *Akashi Maru*, Tokio, 2 × 1 323 kW | Perfil medido cada 5 s durante 3 h 15 min | — | Implica una carga media de ≈ 490 kW, ≈ 19 % de la potencia instalada (**cálculo mío a partir de las energías reportadas [verificar en su Fig. 1b]**) |

**Lectura:** el problema "perfil de carga + diseño de la columna" ya existe para buques oceánicos, pero allí la altura es un supuesto fijo y la variable de diseño es el diámetro o la capacidad. En el remolcador ocurre al revés: el diámetro sobra (0,5–1,5 m) y lo que no cabe es la altura.

---

## 3. Brecha formalizada (propuesta)

**Brecha:** los métodos de diseño de captura a bordo con perfil de carga real se han aplicado solo a buques oceánicos (> 10 MW), con la altura de columna fija y cargas de 36–90 %. **No hay evaluación de embarcaciones portuarias**, cuya operación está dominada por la baja carga y donde la altura es la restricción física. Nadie ha cuantificado el compromiso entre **altura de columna y CO₂ neto evitado en el año**, incluida la energía de regeneración a baja carga y una cadena de almacenamiento con descarga diaria en puerto.

**Continuidad con la CR1** (el tema cambió, pero el tipo de brecha es el mismo): en la CR1 la brecha era que "nadie modela el perfil de carga del buque junto al modelo del tanque". Aquí es la misma idea aplicada a la captura: **el equipo se diseña en un punto y el barco vive en otro**. Esto sirve para la cuña final que pide la rúbrica.

**Pregunta de investigación:** *¿Qué reducción neta anual de CO₂ logra un remolcador portuario con una columna de absorción con MEA que quepa a bordo, y cuánto la cambian las palancas de diseño (captura objetivo, carga de diseño, relleno) y la cadena de almacenamiento diario?*

**Hipótesis de trabajo** (falsables con occs):

- H1: la altura depende de la captura objetivo y del relleno, no del tamaño del barco. **Ya respaldada** por el escalamiento × 4.
- H2: existe un "codo" alrededor de 70–80 % de captura de diseño, a partir del cual cada metro adicional rinde poco en reducción neta. **Ya respaldada** por el barrido.
- H3: con descarga diaria, el almacenamiento presurizado sin planta de frío es preferible a bordo. Hoy está apoyada en un kWh/t placeholder para el modo refrigerado; **hay que calcularlo**.

---

## 4. La modelación detrás (lo que hace occs, en una cadena)

```
Motor (mapa de carga)      Acondicionamiento      Absorbedor rate-based           Regenerador         Almacenamiento CO2
SFOC, λ, T_esc por carga → quench a 40 °C,       → balances por celda (E90–E99),  → lazo E70–E76,     → presurizado/refrigerado/gas
E1–E4 (combustión MGO)     soplador (E21)          Onda (E85–E89), DeCoursey        calor residual      E50–E58; compresión
                                                    (E95), VLE medido (E67)          E46, neto E43       multietapa, Barlow, PR
        ↑                                                   ↑                                   ↑
Perfil de operación (5 bins, 2 600 h)     Diseño E110: D por inundación a la carga de diseño;     Layout E150–E155: altura total =
E111: desvío del exceso de gas,           Z por la captura objetivo con el modelo rate-based      relleno + sumidero + distribuidores
caudal mínimo por turndown 2,5:1          E112: totales anuales = suma de masas, no de %           + lavado + tope (PLACEHOLDER)
```

**Validación actual** (`validation/verification_matrix.md`):

- **Validado:** VLE CO₂–MEA contra datos medidos (Aronu 2011, Jou 1995; desviación documentada); energía del regenerador contra planta piloto (Notz 2012, dentro de 5 %); comparación con dos estudios marinos (Luo y Wang 2017, Güler y Ergin 2021).
- **No validado:**
  - El **absorbedor rate-based contra un perfil medido de planta piloto** (V6/V7, `todo`), que es justo lo que fija la altura. Los datos ya están en mano: Notz 2012 y, a 3,5–4 % de CO₂ (análogo marino), TCM/Faramarzi 2017 y Tait 2016.
  - La cinética y el factor de mejora (V4, frente MCFT).
  - Las holguras de altura (4,8 m de los 14,9 m, un **32 %**), que son PLACEHOLDER.

---

## 5. Resultados parciales (corridas de hoy)

**Barrido captura de diseño → altura** (λ variable, diseño al 75 %, Ø 0,55 m):

| Captura de diseño | Relleno Z (m) | Altura total (m) | Captura en el año | Reducción neta en el año | Calor residual / calor del regenerador | Planta (m³ / t en operación) |
|---|---|---|---|---|---|---|
| 50 % | 3,9 | 7,6 | 53,4 % | 46,7 % | 92 % | 19 / 9,0 |
| 60 % | 4,6 | 8,4 | 62,8 % | 54,8 % | 91 % | 21 / 10,6 |
| **70 %** | **5,7** | **9,6** | **71,9 %** | **61,9 %** | 88 % | 24 / 12,2 |
| 80 % | 7,2 | 11,8 | 80,7 % | 66,3 % | 79 % | 27 / 13,8 |
| 85 % | 8,4 | 13,1 | 85,0 % | 68,4 % | 76 % | 28 / 14,6 |
| **90 %** | **10,1** | **14,9** | **89,2 %** | **70,4 %** | 72 % | 30 / 15,5 |
| 95 % | 13,6 | 19,0 | 93,3 % | 72,2 % | 69 % | 33 / 16,8 |

Con λ constante el comportamiento es el mismo (90 % → 14,8 m, neto 65,2 %; 70 % → 9,55 m, neto 57,4 %).

**Lecturas para la charla:**

1. **La altura manda y no se achica con el barco.** El diámetro crece con la raíz del caudal de gas; la altura depende del número de unidades de transferencia (captura objetivo) y del relleno. Un remolcador real de 3,7 MW tendría una columna de ≈ 1,5 m de diámetro (√7,7 × 0,55, extrapolado, **sin correr**), pero con la misma altura.
2. **Capturar no es evitar.** La captura anual es de 89 %, pero la reducción neta es de 70 %, porque el regenerador necesita calor. A baja carga el escape no alcanza: en ralentí (35 % de las horas) hay 29 kW de calor residual para una demanda de 67 kW, y el resto se quema en una caldera. Mientras más alta la captura objetivo, menor la fracción cubierta por calor residual (92 % → 69 %).
3. **Rendimientos decrecientes.** De 9,6 a 14,9 m (+55 % de altura) la reducción neta pasa de 62 % a 70 % (+8,5 puntos).
4. **Una palanca que no cuesta altura:** dimensionar el diámetro a plena carga (Ø 0,63 m) elimina el desvío de gas en el pico. La reducción neta sube de 61,9 % a 64,4 % con 70 % de diseño y de 70,4 % a 71,8 % con 90 %, con la misma altura, a cambio de más volumen de planta (24 → 31 m³ con 70 %). Es **lo contrario de lo que Oh 2024 encontró para el portacontenedores** (allí conviene la capacidad pequeña), porque el perfil del remolcador tiene picos cortos al 100 %.
5. **Almacenamiento con descarga diaria** (sin cambios desde la 0.8): 0,75 t de CO₂ por día. Presurizado a ~60 bar: 1,1 m³, 81 kWh/t y 1,8 t de acero. Refrigerado a 7 bar y −49 °C: 0,7 m³ y 226 kWh/t (placeholder). Gas a 50 bar: 5,2 m³.
6. **Puente con H₂ (estequiométrico):** CO₂ + 3 H₂ → CH₃OH + H₂O. Cada tonelada de CO₂ requiere 0,137 t de H₂ y da 0,728 t de metanol. Con 270 t de CO₂ al año del proxy: **≈ 37 t de H₂ y ≈ 197 t de e-metanol al año** por remolcador.

---

## 6. Barreras (para el tramo de 60 s)

1. **Física: la altura.** Unos 15 m para 90 % de captura en una embarcación que trabaja bajo el abanico de proa de los buques. Hay que encontrar la combinación de captura, relleno e intensificación que quepa.
2. **Datos:** el remolcador y el perfil son proxy y placeholder (los datos de THEMS dependen del NDA). Los puntos a carga parcial del motor están **estimados**, y el proxy es unas 8 veces más chico que un remolcador de asistencia de San Antonio (sin efecto en la altura, por H1).
3. **Validación:** la altura sale de correlaciones (Onda ±20–30 %) no contrastadas aún con un perfil medido, y un 32 % de la altura son holguras placeholder.
4. **Almacenamiento:** el kWh/t del modo refrigerado es un dato de entrada, no un cálculo.
5. **Fuera del modelo:** el movimiento del buque (balance y cabeceo) sobre la distribución del líquido, y la falta de recepción de CO₂ en puertos sudamericanos.

---

## 7. Qué sería útil y apropiado hacer al 9 de diciembre (tres opciones)

Restricciones: unas 3 semanas; la entrega MCFT (27 nov) compite por tiempo; el curso pide modelación con un vínculo con el H₂; y lo ideal es que sirva a la tesis.

| | **A. Mínimo sólido** | **B. Recomendado** | **C. Ambicioso** |
|---|---|---|---|
| Columna | Curva altura–neto con 2 casos λ y 3 cargas de diseño (ya hecha), más un perfil de carga **con fuente** | A + **validación V7** del absorbedor contra TCM/Tait 2016 → banda de incertidumbre de la altura; palancas: tamaño del relleno (25 vs 38/50 mm), dos columnas en serie | B + relleno estructurado e intensificación (RPB) como cotas de literatura |
| Almacenamiento | Tal cual (0.8) | **Modelo físico de licuefacción** (ciclo de compresión de vapor, con fuente: Seo 2016, Park 2025) en lugar de 226 kWh/t, como cambio candidato en `storage.py` con E-tag y test | B + llenado del tanque y descarga en puerto |
| Puente H₂ | Estequiometría | **Balance H₂ → e-metanol por remolcador y por flota**, energía de electrólisis con fuente | B + costo nivelado con fuente |
| Tamaño | Proxy de 478 kW | **Proxy + caso escalado a un remolcador de San Antonio** (≈ 3,7 MW, nuevo `cases/tug_h2_*.json` con fuentes) | B + datos de THEMS si llegan |
| Valor para la tesis | Bajo | **Alto:** V7 cierra un `todo` de la matriz, y la licuefacción y el caso de referencia entran a `main` | Alto, pero con riesgo de no terminar |

**Recomiendo B.** Responde la pregunta con incertidumbre declarada, cierra dos pendientes del simulador (V7 y la licuefacción) y le da al curso su contenido de H₂ (compresión multietapa, licuefacción, recipientes a presión y e-combustibles), que la CR2 solo puede anunciar.

---

## 8. Decisiones que necesito de ti

1. ¿Adoptamos la brecha y la pregunta del §3, y la opción B del §7?
2. ¿Presento en la CR2 el **proxy como "remolcador pequeño"** y uso el escalamiento para decir que la conclusión de altura vale para remolcadores de San Antonio? ¿O prefieres no mencionar el tamaño?
3. ¿El resultado "diámetro a plena carga" va en la charla? (Es contraintuitivo y contrasta con Oh 2024, pero agrega un número.)
4. ¿Hay acceso UC a los artículos con paywall que conviene leer (lista en `proyecto_h2/datos/FUENTES.md` §3)?

---

## Fuentes

Ver `proyecto_h2/datos/FUENTES.md` (registro completo con DOI, fecha de acceso y estado).

---

## 9. Actualización (16 nov, tarde): fuentes con paywall y caso San Antonio

**Decisiones de Vicente:** brecha y opción B aceptadas; el diámetro a plena carga queda como mención breve; el proxy se mantiene explicado y se escala a un remolcador de San Antonio.

**Lo que agregan las fuentes nuevas** (detalle en `datos/FUENTES.md`):

- **Feenstra et al. (2019):** el antecedente más cercano en escala (1,3 y 3 MW). Diseña a 100 % de carga, sin perfil, con un absorbedor de 10 m × 1,5 m; los equipos van "en la casa de máquinas y la chimenea por la altura de las columnas". Su altura es del mismo orden que la de occs. **Refuerza la brecha:** se diseña en un punto y a la altura se la acomoda, no se la optimiza.
- **Tian et al. (2025)** (piloto a bordo) declara explícitamente que no estudió "el efecto de la altura de la torre ... particularmente importante en entornos marinos con espacio limitado". Es una cita directa para la brecha.
- **Zhang et al. (2017) y Di et al. (2019):** el movimiento del buque degrada la distribución del líquido y el área de transferencia. Con relleno aleatorio y L/D = 3, la inclinación debe ser < 3°, y el efecto empeora con L/D. La columna del proxy tiene L/D ≈ 9 por lecho (5 m / 0,55 m); la de San Antonio, ≈ 3,3 (5 m / 1,54 m), justo en el rango de Zhang. **Barrera nueva: la esbeltez**, no solo la altura.
- **Menon y Chan (2022):** perfil de un remolcador de 2 MW (60 % idling, 15 % tránsito, 10 % standby, 15 % remolque) con la potencia de cada modo. **Kose (2026):** 1 871–3 991 h/año de operación medida en remolcadores con CAT 3512 (1,2–1,8 MW). **Schlaerth et al. (2021)** no trae datos de carga del motor; sirve solo para la relevancia.
- **ICS (MEPC 85/7/10):** la absorción es más adecuada para rutas regulares con recepción en puerto. El remolcador es el caso extremo de ruta regular.
- **Seo et al. (2016):** marco para la licuefacción (6–65 bar, óptimo de 15 bar a gran escala). Es la base de la opción B.

**Caso nuevo:** `cases/tug_h2_sanantonio_3730kW.json`.

- **Potencia:** 3 730 kW, porque los remolcadores *Riñihue* y *Neltume* de Ultratug en San Antonio tienen > 5 000 HP y 73,5 t de bollard pull. La flota de SAAM en Chile y Perú tiene 65 t de BP en promedio y las unidades nuevas tienen 2 × 2 200 kW.
- **Perfil:** fracciones de Menon y Chan.
- **Horas:** 3 190 h/año, la media de Kose.
- **Supuesto:** se usa el mapa específico del MAN D2676 escalado (los motores reales son de la clase CAT 3516 o MTU 4000).

Resultados (diseño al 75 %; `resultados/barrido_altura_captura_sanantonio_*.json`):

| Captura de diseño | Ø (m) | Altura (m) | Captura / neto en el año | CO₂ capturado (t/año) | Planta (m³ / t en operación) |
|---|---|---|---|---|---|
| 70 % | 1,54 | 9,6 | 74,0 / 62,2 % | 1 862 | 167 / 89 |
| 80 % | 1,54 | 11,8 | 82,9 / 66,3 % | 2 085 | 191 / 100 |
| 90 % | 1,54 | 14,9 | 91,1 / 70,0 % | 2 290 | 219 / 112 |

- **H1 confirmada con un perfil distinto y con fuente:** la misma altura que el proxy; el diámetro escala con √(potencia) (0,55 × √7,8 = 1,54 m).
- **Diámetro a plena carga** (Ø 1,77 m): +2,5 puntos netos con 70 % de diseño, +1,4 con 80 % y **0 con 90 %** (69,9 %). La palanca depende del perfil: con el de Menon hay pocas horas a plena carga.
- **Almacenamiento diario: 6,3 t de CO₂ por día.** Refrigerado: 5,7 m³ y 2,3 t de acero (226 kWh/t, placeholder). Presurizado: 9,4 m³, **14,8 t de acero** y 81 kWh/t. Gas: 44 m³. **A esta escala el presurizado ya no es obviamente mejor**, lo que hace más necesario el modelo de licuefacción (opción B).
- **Puente H₂ (estequiométrico):** 2 290 t de CO₂ al año → ≈ 315 t de H₂ → ≈ 1 670 t de e-metanol al año por remolcador.
- **Barrera de layout:** 219 m³ y 112 t en un casco de ~23 m de eslora (holguras PLACEHOLDER).

---

## 10. Actualización (17 nov): 3 840 kW, emisiones y almacenamiento

- **Potencia:** 3 840 kW (5 148 HP, Mundo Marítimo). La altura no cambia (14,9 m para 90 %); el diámetro pasa a 1,56 m.
- **Emisión base:** la servilleta con fuentes da 2 240 t/año. occs da 2 589 t/año porque su consumo específico sube a baja carga. Con los datos de Kose, remolcadores de 1,2–1,8 MW emiten 830–2 530 t/año.
- **Exceso de aire:** el CAT 3516C trabaja con λ ≈ 2,0. Las dos variantes de occs (λ variable 1,56→3,3; λ constante 1,56) lo encierran.
  - Neto con 90 %: 63,5–69,8 %.
  - Neto con 70 % (9,6 m): 57,7–62,1 %, es decir 1 494–1 607 t evitadas al año.
- **Almacenamiento** (90 %, 6,46 t/día; resultados en `barrido_altura_captura_sanantonio_75*.json`):

| Modo | Tanque | Acero | Energía | Neto |
|---|---|---|---|---|
| Presurizado ≈ 60 bar, 20 °C | 9,7 m³ | 15,2 t | 81 kWh/t (calculado) | 69,8 % |
| Refrigerado 7 bar, −49 °C | 5,9 m³ | 2,4 t | 226 kWh/t (supuesto) | **60,1 %** |
| Gas 50 bar | 45 m³ | 35 t | 76 kWh/t | 70,1 % |

  occs ya descuenta de la reducción neta la energía de compresión o licuefacción (E40–E46, `electrical_duty`). Propuesta: presurizado sin frío para la descarga diaria; evaluar 15 bar/−27 °C (Seo 2016) como punto intermedio.
- **Masa:** el absorbedor pesa ≈ 12,6 t en operación; la planta completa suma 225 m³ y 116 t (holguras PLACEHOLDER).
