# Estado — Frente 2: Proyecto Hidrógeno (IIQ3843)

## Changelog

- **17 nov 2026 — cierre de la sesión 1 (Cowork, 16–17 nov):** alcance y brecha definidos; caso San Antonio con fuentes; barridos de altura y almacenamiento; CR2 lista (3 láminas + guion), falta el diagrama propio.
- 16 nov 2026 — sesión 0: inicialización.

---

## Fechas

- **CR2 (charla relámpago, 3 min): martes 17 nov.** Material listo salvo el diagrama propio y el ensayo.
- **Entrega final: 9 dic.** Formato y rúbrica **pendientes** (no están en la carpeta).

## Decisiones tomadas (Vicente, 16–17 nov)

1. **Proyecto redefinido:** de barcos a H₂ (CR1) a **captura de CO₂ a bordo de remolcadores portuarios**. El H₂ entra como destino del CO₂ (CO₂ + H₂ verde → e-metanol).
2. **Brecha:** los diseños de captura a bordo que consideran cómo opera el barco (Oh 2024, Kim 2026, Elkafas y Lazakis 2026) son de buques de más de 10 MW, con carga de 36–90 % y **altura fija en 10 m**. Nadie ha evaluado embarcaciones portuarias, que son chicas, pasan el 60 % del tiempo en ralentí y tienen la **altura como restricción**. Oportunidad: vuelven al puerto cada día. Pregunta final: **¿cuánto CO₂ cabe en un remolcador?** (invertir la pregunta: captura dada la altura disponible).
3. **Alcance: opción B** (`CR2/alcance_y_brecha.md` §7): perfil con fuente (hecho), validación de la torre contra planta piloto, palancas de altura, modelo físico de licuefacción y balance H₂ → e-metanol.
4. **Caso de referencia: remolcador de San Antonio** (no el proxy de 478 kW, que queda solo como respaldo). El diámetro dimensionado a carga máxima va como mención breve.
5. **CR2:** exactamente 3 láminas (relevancia / resultados / barreras y plan), en PDF. Vicente hace el diagrama del sistema físico en draw.io.
6. **Archivos:** un solo archivo por documento, editado en el mismo lugar y con changelog al inicio; nada de versiones nuevas.
7. occs es del **Prof. Felipe Huerta**. Vicente no ha modificado `src/occs/`; lo propio es lo de esta sesión.

## Hecho

- **occs verificado** (en la nube, sobre una copia): 395 tests rápidos pasan; `tug_study.json` se reproduce a 4 × 10⁻¹⁵. La cifra "70 % → 9,7 m" del CHANGELOG 0.8 da en realidad **9,6 m**; corregirla al integrar a `main`.
- **Literatura leída:** 11 PDFs con paywall + acceso abierto. Registro en `datos/FUENTES.md`, con el aporte de cada uno y las cifras marcadas para verificar.
- **Caso San Antonio** (`cases/tug_h2_sanantonio.json`): 3 840 kW (5 148 HP, Mundo Marítimo), 28,8 m de eslora; perfil de Menon y Chan 2022 (60 % idling); 3 190 h/año (Kose 2026). Variante `..._lambda_const.json`. **Supuesto:** el mapa del motor es el MAN D2676 escalado.
- **Contraste del escape:** ficha del CAT 3516C → λ ≈ 2,0 entre 23 y 100 % de carga (cálculo propio). Las dos variantes de occs lo encierran.
- **Resultados** (`resultados/barrido_altura_captura_sanantonio_*.json`):
  - 90 % de captura de diseño → torre de **14,9 m**, Ø 1,56 m, neto 63,5–69,8 %.
  - 70 % → **9,6 m**, neto 57,7–62,1 % = **1 490–1 610 t evitadas al año**.
  - La altura no depende del tamaño del barco (verificado de 478 a 3 840 kW).
  - Almacenamiento (6,5 t/día): presurizado ≈ 60 bar → 9,7 m³, 15 t de acero, 81 kWh/t, neto 70 %. Refrigerado 7 bar → 5,9 m³, 2,4 t de acero, 226 kWh/t (**supuesto**), neto 60 %. Gas → 45 m³, descartado.
- **Emisión base:** servilleta con fuentes = **2 240 t/año ≈ 500 autos** (cuña); occs = 2 589 t/año.
- **CR2:** `CR2/CR2_Carrillo.pptx` y `.pdf` (3 láminas; las notas del orador tienen el guion) + `CR2/guion_CR2.md` (429 palabras, ≈ 2:58, con el origen de cada cifra).

## Pendiente inmediato (CR2)

- [ ] Diagrama del sistema físico en draw.io → pegarlo en el recuadro de la lámina 2 → exportar el PDF **desde el mismo** `CR2_Carrillo.pptx`.
- [ ] Ensayo cronometrado (≥ 2 veces). Recortes [R] en el guion si pasa de 3:00.
- [ ] Opcional: confirmar "< 10 puertos con recepción de CO₂" en el informe LR/ICS (hoy es fuente secundaria); si no, decir "muy pocos puertos".

## Plan al 9 dic (sin fechas, por objetivo)

1. **Invertir la pregunta:** captura y reducción neta en función de la altura disponible. Falta el dato de altura disponible: pedirlo al armador (THEMS/Ultratug) o buscar planos; no se encontró un calado aéreo público.
2. **Validar la torre** contra planta piloto: Tait 2016 y TCM/Faramarzi 2017 (3,5–4 % de CO₂) y Notz 2012. Cierra V6/V7 de `validation/verification_matrix.md`.
3. **Modelo físico de licuefacción** (Seo et al. 2016; Park et al. 2025; Güler y Ergin 2021) que reemplace los 226 kWh/t; evaluar 15 bar / −27 °C. Es un cambio candidato a `storage.py`: requiere E-tag, test y aviso a Vicente antes.
4. **Destino del CO₂:** balance H₂ → e-metanol por remolcador (≈ 0,137 t de H₂ y 0,728 t de metanol por t de CO₂) y opciones de recepción en San Antonio.
5. Opcional: mapa del motor CAT 3516C en lugar del MAN escalado; incertidumbre de las holguras de altura (≈ 4,8 m de 14,9 m, PLACEHOLDER).
6. Recibir la rúbrica de la entrega final.

## Archivos de la sesión (todos nuevos; ninguno original de occs modificado)

| Archivo                                                                         | Qué es                                                                                  |
| ------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| `proyecto_h2/ESTADO.md`                                                       | este archivo                                                                             |
| `proyecto_h2/CR2/alcance_y_brecha.md`                                         | alcance, brecha, resultados y decisiones (§0–§10)                                     |
| `proyecto_h2/CR2/guion_CR2.md`                                                | guion palabra a palabra + origen de cifras                                               |
| `proyecto_h2/CR2/CR2_Carrillo.pptx` / `.pdf`                                | láminas (pptx y pdf; ver nota de git)                                                   |
| `proyecto_h2/CR2/estructura_charla.md`                                        | **obsoleto**, borrar                                                               |
| `proyecto_h2/datos/FUENTES.md`                                                | registro de fuentes                                                                      |
| `proyecto_h2/scripts/barrido_altura_captura.py`                               | barrido captura → altura (`--case`, `--design-load`, `--storage-mode`, `--tag`) |
| `proyecto_h2/scripts/laminas_CR2_build.js`                                    | genera las láminas (pptxgenjs) desde los JSON de resultados                             |
| `proyecto_h2/resultados/*.json`                                               | barridos (proxy y San Antonio)                                                           |
| `proyecto_h2/figuras/altura_vs_captura.png`                                   | figura del proxy (antigua)                                                               |
| `cases/tug_h2_sanantonio.json`, `cases/tug_h2_sanantonio_lambda_const.json` | casos nuevos                                                                             |

**Para borrar (obsoletos):** 

- `proyecto_h2/CR2/`: `CR2_Carrillo_v1.pptx`, `CR2_Carrillo_v2.pptx`, `CR2_Carrillo_v2.pdf`, `guion_CR2_v2.md`, `estructura_charla.md`
- `proyecto_h2/scripts/laminas_CR2_v2_build.js`
- `proyecto_h2/resultados/barrido_altura_captura_sanantonio_75_bajas.json`
- `cases/tug_h2_sanantonio_3730kW.json`, `cases/tug_h2_sanantonio_3730kW_lambda_const.json`

UPDATE VICENTE:  Fueron borrados todos.

## Cómo retomar en otro dispositivo

1. `git fetch --all && git switch proyecto-H2 && git pull`.
2. Abrir una tarea de Cowork en el proyecto "OCCS - Maestro" con la carpeta OCCS conectada, y pegar:
   "Eres el agente de `agents/agente_hidrogeno.md`. Lee ese archivo y `proyecto_h2/ESTADO.md`, y dime en 5 líneas dónde quedamos."
3. Para reproducir los resultados: `pip install -e .` y luego `python proyecto_h2/scripts/barrido_altura_captura.py --case sanantonio`.

## Notas para el coordinador

- `agents/agente_hidrogeno.md` §5 todavía describe el proxy de 478 kW como caso base. Actualizarlo a "San Antonio, 3 840 kW".
- La sugerencia de `.gitignore` (`*.pptx`, `proyecto_*/**/*.pdf`) dejaría las láminas fuera de git: sincronizarlas por OneDrive o forzarlas con `git add -f`.
- CHANGELOG 0.8 dice "9,7 m para 70 %"; la corrida da 9,6 m.
