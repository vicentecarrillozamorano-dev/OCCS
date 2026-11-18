# CR2 — Guion final (3 láminas, ≈ 3:00)

## Changelog
- **17 nov 2026 (noche):** archivo restaurado (se borró en el otro equipo). Contiene el guion final, adaptado a la distribución de la versión presentada (foto del *Riñihue* en L1, diagrama y esquema de occs en L2, gráfico PNG en L3), con el cambio de la tarjeta "diámetro" → "14,9 m de altura". **La CR2 se presentó el 17 nov; según Vicente, salió bien.**
- 17 nov 2026 (v3): 3 840 kW y 28,8 m; cuña de servilleta; almacenamiento en L2.
- 17 nov 2026 (v2): exactamente 3 láminas en el orden de la rúbrica.
- 17 nov 2026 (v1): primera versión, de 4 láminas.

*≈ 440 palabras ≈ 3:00 a 145–150 palabras/min. Recortes opcionales: [R].*

---

## Lámina 1 · Relevancia (≈ 40 s)

[foto] Este es el Riñihue, un remolcador de San Antonio. Emite unas dos mil doscientas toneladas de CO₂ al año: lo mismo que quinientos autos.

[pivote] En la CR1 estudié barcos a hidrógeno. Pero esos combustibles tardarán en llegar a escala, y la flota actual sigue quemando diésel. Por eso pivoteé: capturar el CO₂ de la flota actual, directamente a bordo.

[brecha] Eso se ha estudiado en buques gigantes. Un remolcador es chico, vive en ralentí y tiene poca altura, pero descarga en el puerto cada día.

[pregunta] La pregunta: ¿cabe la planta de captura dentro del remolcador?

## Lámina 2 · Resultados parciales (≈ 77 s)

[esquema de bloques] Para responderla uso OCCS, el simulador abierto del profesor Felipe Huerta. Con la ficha del motor y un año de perfil de carga, sigue el CO₂ del motor al tanque: enfría el escape, calcula tramo a tramo cuánto CO₂ atrapa la amina en la torre, y cuánto calor pide el regenerador para liberarlo, descontando el combustible extra.

[tabla de datos] Mi avance fue aterrizarlo al Riñihue, cruzando fuentes: tres coma ocho megawatts y veintinueve metros de eslora; sesenta por ciento del tiempo en ralentí; unas tres mil horas al año, medidas en remolcadores; y el escape, contrastado con un motor Caterpillar real.

[cifras + diagrama] El primer dimensionamiento da una torre de casi quince metros de alto, y seis toneladas y media de CO₂ al día que guardar. Así se vería a bordo.

[almacenamiento] ¿Cómo guardarlas? Refrigerar exige comprimir, secar y enfriar el CO₂, la misma cadena que el hidrógeno. Como el remolcador descarga cada día, propongo no refrigerar: comprimirlo a sesenta bar, a temperatura ambiente. Con los valores actuales usa un tercio de la energía, y eso importa, porque esa energía sale del mismo diésel: refrigerando, la reducción neta cae diez puntos.

## Lámina 3 · Barreras y plan (≈ 63 s)

[gráfico] Y esa es la barrera: quince metros son la mitad de la eslora. Incluso en buques de dieciocho megawatts los estudios limitan la torre a diez metros [R: y un remolcador además trabaja bajo la proa de los buques].

[barreras 2–4] Hay tres barreras más: la altura no está validada contra una planta piloto, la energía de licuefacción refrigerada es un valor supuesto, y menos de diez puertos en el mundo reciben CO₂.

[plan] Mi plan para las próximas tres semanas: invertir la pregunta y calcular cuánto capturamos con la altura disponible; validar la torre; calcular la licuefacción; y definir el destino del CO₂ con hidrógeno verde.

[cierre] Porque con una torre de nueve metros y medio ya evitaríamos cerca de mil quinientas toneladas al año por remolcador. En la CR1 la brecha era diseñar sin mirar cómo opera el barco; ahora la pregunta cambia: no cuánta torre hace falta, sino cuánto CO₂ cabe en un remolcador.

---

## Origen de cada cifra

| Dicho | Valor | Origen |
|---|---|---|
| dos mil doscientas toneladas, quinientos autos | 3 840 kW × 0,295 × 3 190 h × 0,62 t/MWh = 2 240 t; ÷ 4,6 t/auto = 487 | Servilleta: Mundo Marítimo, Menon y Chan 2022, Kose 2026, IMO 2021; US EPA. (occs da 2 589 t) |
| tres coma ocho MW, veintinueve metros | 5 148 HP = 3 839 kW; 28,8 m | Mundo Marítimo (*Riñihue*/*Neltume*, Asenav) |
| sesenta por ciento en ralentí | 60 % idling | Menon y Chan 2022, Tabla 2 |
| tres mil horas | 1 871–3 991 h, media de 3 186 h | Kose 2026, Tablas 2–4 |
| motor Caterpillar | λ ≈ 2,0 entre 23 y 100 % de carga | ficha CAT 3516C (cálculo propio) |
| casi quince metros; seis toneladas y media | 14,9 m (90 %); 2 358 t/año ÷ 365 | occs, `barrido_altura_captura_sanantonio_75.json` |
| sesenta bar, un tercio, diez puntos | 81 frente a 226 kWh/t (este último **supuesto**); neto 69,8 → 60,1 % | occs; `..._75_refrigerado.json` |
| diez metros en buques de dieciocho MW | relleno fijo en 10 m | Oh et al. 2024; Kim 2026 |
| bajo la proa | trabajo bajo el abanico de proa | Robert Allan / Baird Maritime 2025 |
| menos de diez puertos | < 10 en el mundo | LR para ICS 2026 (vía gCaptain) **[secundaria]** |
| nueve metros y medio, mil quinientas | 9,6 m → 57,7–62,1 % × 2 589 t = 1 494–1 607 t | occs (λ constante / variable) |
