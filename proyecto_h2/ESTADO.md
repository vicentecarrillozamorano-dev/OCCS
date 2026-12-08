# Estado — Frente 2: Proyecto Hidrógeno (IIQ3843)

## Changelog
- **17 nov 2026 (noche) — cierre de la CR2:**
  - **Charla relámpago 2 presentada hoy; según Vicente, salió bien.** Nota y comentarios: pendientes.
  - Versión presentada: PDF de 3 láminas editado en Canva (`CR2/CR2_Carrillo.pdf`).
  - Se restauró `CR2/guion_CR2.md` (se había borrado en el otro equipo) con el guion final, adaptado a la distribución final.
  - Se subieron las figuras del diagrama y del gráfico, y el script de láminas v4.
  - Corregido el nombre de la rama: `proyecto-h2`.
- **17 nov 2026 — cierre de la sesión 1 (Cowork, 16–17 nov):** alcance y brecha definidos; caso San Antonio con fuentes; barridos de altura y almacenamiento; CR2 lista (3 láminas + guion), falta el diagrama propio.
- 16 nov 2026 — sesión 0: inicialización.

---

## Fechas
- **CR2 (charla relámpago, 3 min): martes 17 nov — PRESENTADA.** Salió bien según Vicente; la retroalimentación está pendiente.
- **Entrega final: 9 dic.** Formato y rúbrica **pendientes** (no están en la carpeta).

## Decisiones tomadas (Vicente, 16–17 nov)
1. **Proyecto redefinido:** de barcos a H₂ (CR1) a **captura de CO₂ a bordo de remolcadores portuarios**. El H₂ entra como destino del CO₂ (CO₂ + H₂ verde → e-metanol).
2. **Brecha:** los diseños de captura a bordo que consideran cómo opera el barco (Oh 2024, Kim 2026, Elkafas y Lazakis 2026) son de buques de más de 10 MW, con carga de 36–90 % y **altura fija en 10 m**. Nadie ha evaluado embarcaciones portuarias, que son chicas, pasan el 60 % del tiempo en ralentí y tienen la **altura como restricción**. Oportunidad: vuelven al puerto cada día. Pregunta final: **¿cuánto CO₂ cabe en un remolcador?** (invertir la pregunta: captura dada la altura disponible).
3. **Alcance: opción B** (`CR2/alcance_y_brecha.md` §7): perfil con fuente (hecho), validación de la torre contra planta piloto, palancas de altura, modelo físico de licuefacción y balance H₂ → e-metanol.
4. **Caso de referencia: remolcador de San Antonio** (no el proxy de 478 kW, que queda solo como respaldo). El diámetro dimensionado a carga máxima va como mención breve.
5. **CR2:** exactamente 3 láminas (relevancia / resultados / barreras y plan), en PDF. Diagrama del sistema físico de elaboración propia (Vicente, draw.io); edición final en Canva.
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
- **CR2 presentada (17 nov).** Contenido final de cada lámina:
  - **L1, relevancia:** foto del *Riñihue* (Portal Portuario); cifra de servilleta ≈ 2 200 t CO₂/año ≈ 500 autos; pivote desde la CR1; brecha; la pregunta "¿Cabe la planta OCCS dentro del remolcador?".
  - **L2, avance:** diagrama del remolcador (draw.io, a escala); esquema de bloques de occs (entradas → motor → DCC → torre ⇄ regenerador → tanque → salidas); almacenamiento refrigerado (60 % neto) frente a presurizado (70 % neto); tabla de datos con fuentes; primer dimensionamiento. Después del PDF enviado, Vicente cambió la tarjeta "1,56 m de diámetro" por **"14,9 m de altura (90 % de captura)"**.
  - **L3, barreras y plan:** gráfico altura → % capturado y % evitado (PNG; el gráfico nativo perdía las líneas en Canva); 4 barreras (altura, validación, licuefacción, destino del CO₂); plan de 3 semanas; cierre "9,6 m → 58–62 % ≈ 1 500–1 600 t/año".
  - Guion final en `CR2/guion_CR2.md` (≈ 3:00).

## Pendiente inmediato
- [ ] Registrar la nota y los comentarios de la CR2 cuando lleguen (aquí y en `CR2/alcance_y_brecha.md`).
- [ ] Para el informe final, corregir el diagrama del remolcador: marcas "14 m" → **15 m (14,9)** y "9 m" → **9,6 m**; el tanque debe decir "CO₂", no "CO2 MEA". Pivote: "usarlo **con** H₂ verde", no "para".
- [ ] Confirmar "< 10 puertos con recepción de CO₂" en el informe LR/ICS (hoy es fuente secundaria).
- [ ] Copiar la versión final de Canva (con la tarjeta de 14,9 m) sobre `CR2/CR2_Carrillo.pdf` si difiere de la que está en la carpeta.

## Plan al 9 dic (sin fechas, por objetivo)
1. **Invertir la pregunta:** captura y reducción neta en función de la altura disponible. Falta el dato de altura disponible: pedirlo al armador (THEMS/Ultratug) o buscar planos; no se encontró un calado aéreo público.
2. **Validar la torre** contra planta piloto: Tait 2016 y TCM/Faramarzi 2017 (3,5–4 % de CO₂) y Notz 2012. Cierra V6/V7 de `validation/verification_matrix.md`.
3. **Modelo físico de licuefacción** (Seo et al. 2016; Park et al. 2025; Güler y Ergin 2021) que reemplace los 226 kWh/t; evaluar 15 bar / −27 °C. Es un cambio candidato a `storage.py`: requiere E-tag, test y aviso a Vicente antes.
4. **Destino del CO₂:** balance H₂ → e-metanol por remolcador (≈ 0,137 t de H₂ y 0,728 t de metanol por t de CO₂) y opciones de recepción en San Antonio.
5. Opcional: mapa del motor CAT 3516C en lugar del MAN escalado; incertidumbre de las holguras de altura (≈ 4,8 m de 14,9 m, PLACEHOLDER).
6. Recibir la rúbrica de la entrega final.

## Archivos del frente (todos nuevos; ningún archivo original de occs modificado)
| Archivo | Qué es |
|---|---|
| `proyecto_h2/ESTADO.md` | este archivo |
| `proyecto_h2/CR2/alcance_y_brecha.md` | alcance, brecha, resultados y decisiones (§0–§10) |
| `proyecto_h2/CR2/guion_CR2.md` | guion final de la CR2 + origen de cifras (restaurado el 17 nov) |
| `proyecto_h2/CR2/CR2_Carrillo.pdf` | **versión presentada** (exportada de Canva) |
| `proyecto_h2/CR2/CR2_Carrillo.pptx` | base editable generada por el script (v4); **no** incluye las ediciones de Canva |
| `proyecto_h2/datos/FUENTES.md` | registro de fuentes |
| `proyecto_h2/scripts/barrido_altura_captura.py` | barrido captura → altura (`--case`, `--design-load`, `--storage-mode`, `--tag`) |
| `proyecto_h2/scripts/laminas_CR2_build.js` | genera la base de las láminas (pptxgenjs) |
| `proyecto_h2/resultados/*.json` | barridos (proxy y San Antonio; almacenamiento refrigerado y gas) |
| `proyecto_h2/figuras/diagrama_remolcador.png` | diagrama del remolcador (Vicente, draw.io) |
| `proyecto_h2/figuras/altura_vs_captura_sanantonio.png` | gráfico de la L3 (300 dpi, fondo transparente) |
| `proyecto_h2/figuras/altura_vs_captura.png` | figura del proxy de 478 kW (antigua) |
| `cases/tug_h2_sanantonio.json`, `cases/tug_h2_sanantonio_lambda_const.json` | casos de San Antonio |

Los obsoletos de las versiones anteriores ya fueron borrados (Vicente, 17 nov).

## Cómo retomar en otro dispositivo
1. `git fetch --all && git switch proyecto-h2 && git pull`.
2. Abrir una tarea de Cowork en el proyecto "OCCS - Maestro" con la carpeta OCCS conectada, y pegar:
   "Eres el agente de `agents/agente_hidrogeno.md`. Lee ese archivo y `proyecto_h2/ESTADO.md`, y dime en 5 líneas dónde quedamos."
3. Para reproducir los resultados: `pip install -e .` y luego `python proyecto_h2/scripts/barrido_altura_captura.py --case sanantonio`.

## Notas para el coordinador
- `agents/agente_hidrogeno.md` §5 todavía describe el proxy de 478 kW como caso base. Actualizarlo a "San Antonio, 3 840 kW".
- La sugerencia de `.gitignore` (`*.pptx`, `proyecto_*/**/*.pdf`) dejaría las láminas fuera de git: sincronizarlas por OneDrive o forzarlas con `git add -f`.
- CHANGELOG 0.8 dice "9,7 m para 70 %"; la corrida da 9,6 m.
