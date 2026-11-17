# CR2 — Guion palabra a palabra (3 min)

*17 nov 2026 · 435 palabras ≈ 2:54 a 150 palabras/min, 3:06 a 140. Si en el ensayo pasas de 3:00, usa los recortes marcados con [R], que suman unos 20 s. Las cifras están en la tabla del final.*

**Estructura según la rúbrica:** relevancia 0:00–0:31 · resultados 0:31–2:04 · barreras y plan 2:04–3:00.

---

### Lámina 1 — Remolcador y torre a la misma escala

**[0:00–0:12] Cuña inicial**
> Un remolcador de San Antonio mide veintitrés metros de largo. Para capturar el noventa por ciento de su CO₂, necesitaría una torre de quince metros de alto.

*Pausa de un segundo después de "quince metros". Mira al público, no a la lámina.*

**[0:12–0:31] Relevancia y proyecto redefinido**
> Los remolcadores viven en el puerto y vuelven cada día: el caso ideal para capturar CO₂ a bordo, descargarlo en tierra y convertirlo, con hidrógeno verde, en e-metanol. Desde la CR1 reorienté mi proyecto: el hidrógeno ya no es el combustible, es el destino del CO₂.

*Énfasis en "el destino del CO₂": es la frase que explica el cambio de tema.*

---

### Lámina 2 — Diagrama del sistema (occs y lo que agregué)

**[0:31–1:05] Qué es occs y cómo funciona**
> Para responder, uso occs, un simulador abierto creado por el profesor Felipe Huerta. Sigue el CO₂ del motor al tanque. El motor entrega gases según su carga. En la torre, una amina atrapa el CO₂: el modelo la divide en tramos y calcula cuánto pasa del gas al líquido en cada uno. El regenerador la calienta para liberarlo, con calor del escape o quemando más combustible. Y todo se evalúa sobre un año de operación, descontando ese combustible.

*Recorre el diagrama con la mano de izquierda a derecha: motor → torre → regenerador → tanque. Di "profesor Felipe Huerta" mirando al público.*

**[1:05–1:18] Brecha**
> La brecha: los estudios que diseñan con la operación real son de buques grandes y dan por fija la altura. En un remolcador, la altura es justo lo que no cabe.

---

### Lámina 3 — Curva altura vs CO₂ evitado

**[1:18–2:04] Mi avance (resultados parciales)**
> Mi avance: verifiqué el simulador y armé un remolcador de San Antonio con datos publicados: tres coma siete megawatts, sesenta por ciento del tiempo en ralentí. Con eso, esta curva. Para setenta por ciento de captura, la torre mide nueve coma seis metros y evita el sesenta y dos por ciento del CO₂. Para noventa, quince metros y setenta por ciento: cinco metros más compran solo ocho puntos. Además, la altura no depende del tamaño del barco, solo el diámetro[R:, y agrandarlo suma un par de puntos sin subir la torre]. Y capturar no es evitar: en ralentí, el escape no da el calor que pide el regenerador.

*Señala los dos puntos de la curva (9,6 m y 15 m). "Cinco metros más compran solo ocho puntos" es la frase clave: dila lento.*

---

### Lámina 4 — Barreras y plan al 9 de diciembre

**[2:04–2:25] Barreras**
> Tres barreras. Primero, la altura y el balanceo: con el barco inclinado el líquido se distribuye mal; para torres así, la literatura recomienda no pasar de tres grados. Segundo, la altura aún no está validada contra una planta piloto. Tercero, la licuefacción del CO₂ hoy es un valor supuesto.

**[2:25–2:42] Plan**
> Mi plan al nueve de diciembre: validar la torre con datos de plantas piloto; probar cómo bajarla, con la meta de captura, el relleno o dos torres en serie; y calcular la licuefacción y el hidrógeno que pide el e-metanol.

**[2:42–3:00] Cuña final (responde a la brecha de la CR1)**
> En la CR1, la brecha era un tanque diseñado sin mirar cómo opera el barco. Aquí es la misma: la torre se diseña en un punto y el remolcador vive en ralentí. Cerrarla decide si las dos mil trescientas toneladas de CO₂ de cada remolcador terminan en el aire, o en mil setecientas toneladas de e-metanol.

*Baja el ritmo en "en el aire, o en mil setecientas toneladas de e-metanol". Termina mirando al público y espera un segundo antes de agradecer.*

---

## Recortes de emergencia [R] (≈ 20 s)

1. Quitar "y agrandarlo suma un par de puntos sin subir la torre" (−4 s).
2. Quitar "El motor entrega gases según su carga." (−3 s).
3. En el plan, quitar "con la meta de captura, el relleno o dos torres en serie" (−5 s).
4. Quitar "Con eso, esta curva." (−2 s) y "Desde la CR1" → "Reorienté mi proyecto" (−1 s).

## Cifras dichas y su origen

| Dicho | Valor | Origen |
|---|---|---|
| 23 m de largo | eslora del *Neltume* (Ultratug, San Antonio) | ficha AIS (magicport) **[verificar en una segunda fuente; si no, di "unos veinte metros"]** |
| 90 % → 15 m | 14,9 m de torre, 10,1 m de relleno | occs, `cases/tug_h2_sanantonio_3730kW.json`, diseño al 75 % |
| 3,7 MW | > 5 000 HP del *Riñihue*/*Neltume* | Mundo Marítimo (Ultratug) |
| 60 % del tiempo en ralentí | perfil de remolcador de 2 MW | Menon y Chan (2022), Tabla 2 |
| 70 % → 9,6 m y 62 % evitado; 90 % → 70 % | reducción neta en el año | occs, barrido `barrido_altura_captura_sanantonio_75.json` |
| "cinco metros, ocho puntos" | +5,3 m; +7,8 puntos | ídem |
| "un par de puntos" (diámetro) | +2,5 con 70 % de diseño; 0 con 90 % | `..._sanantonio_100.json` |
| < 3° de inclinación | relleno aleatorio, L/D = 3 (la torre de San Antonio tiene L/D ≈ 3,3 por lecho) | Zhang et al. (2017) |
| 2 300 t de CO₂ → 1 700 t de e-metanol | 2 290 t capturadas/año × 0,728 | occs + estequiometría |
| "los estudios ... dan por fija la altura" | 10 m fijos | Oh et al. (2024), Kim (2026); Feenstra (2019) diseña en un solo punto con 10 m |

## Si preguntan después (no hay ronda, pero por si acaso)

- **¿Por qué amina y no membranas?** La amina es la tecnología más madura a bordo (TRL 7–8); occs también modela membranas, pero no las uso aquí.
- **¿Qué hiciste tú?** occs es del profesor Huerta. Lo mío es la verificación, el caso San Antonio con fuentes, el barrido altura–captura (script nuevo) y la brecha; el plan agrega la validación y la licuefacción.
