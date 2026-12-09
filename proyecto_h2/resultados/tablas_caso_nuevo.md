# Tablas de resultados: caso base vs caso nuevo (generadas por `caso_nuevo_parche.py`)

*Origen: `proyecto_h2/resultados/caso_nuevo_parche.json`. Remolcador de San Antonio, 3 840 kW, diseño al 75 % de carga, 3 190 h/año. Archivo generado automáticamente: no editar a mano.*

## T1. Original vs parche, λ variable (caso `tug_h2_sanantonio.json`)

| Captura de diseño | Z original (m) | Z parche (m) | ΔZ | H original (m) | H parche (m) | ΔH | Neto original | Neto parche | Evitado original (t/año) | Evitado parche (t/año) | Masa absorbedor original → parche (t) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 30 % | 2,63 | 1,59 | -39,4 % | 6,33 | 5,29 | -16,4 % | 30,5 % | 30,6 % | 789 | 793 | 4,6 → 3,6 |
| 40 % | 3,21 | 1,94 | -39,6 % | 6,91 | 5,64 | -18,4 % | 40,3 % | 40,5 % | 1044 | 1048 | 5,2 → 4,0 |
| 50 % | 3,86 | 2,33 | -39,6 % | 7,56 | 6,03 | -20,2 % | 49,4 % | 49,5 % | 1279 | 1282 | 5,8 → 4,4 |
| 60 % | 4,64 | 2,81 | -39,6 % | 8,40 | 6,56 | -21,9 % | 56,1 % | 56,2 % | 1452 | 1455 | 6,6 → 4,9 |
| 70 % | 5,67 | 3,43 | -39,6 % | 9,57 | 7,33 | -23,5 % | 62,1 % | 62,2 % | 1607 | 1609 | 7,8 → 5,7 |
| 75 % | 6,35 | 3,83 | -39,6 % | 10,92 | 7,80 | -28,5 % | 64,2 % | 64,3 % | 1662 | 1665 | 8,7 → 6,1 |
| 80 % | 7,20 | 4,34 | -39,7 % | 11,84 | 8,38 | -29,2 % | 66,2 % | 66,3 % | 1714 | 1717 | 9,6 → 6,7 |
| 85 % | 8,35 | 5,02 | -39,9 % | 13,07 | 9,14 | -30,1 % | 68,1 % | 68,2 % | 1763 | 1766 | 10,8 → 7,5 |
| 90 % | 10,10 | 6,04 | -40,2 % | 14,89 | 10,83 | -27,2 % | 69,8 % | 70,0 % | 1808 | 1812 | 12,6 → 8,7 |
| 95 % | 13,55 | 8,00 | -40,9 % | 19,01 | 12,86 | -32,3 % | 71,2 % | 71,5 % | 1845 | 1851 | 16,2 → 10,7 |

## T2. Original vs parche, λ constante (caso `tug_h2_sanantonio_lambda_const.json`)

| Captura de diseño | Z original (m) | Z parche (m) | ΔZ | H original (m) | H parche (m) | ΔH | Neto original | Neto parche | Evitado original (t/año) | Evitado parche (t/año) | Masa absorbedor original → parche (t) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 30 % | 2,60 | 1,59 | -39,0 % | 6,30 | 5,29 | -16,1 % | 32,6 % | 32,0 % | 844 | 827 | 4,3 → 3,4 |
| 40 % | 3,16 | 1,92 | -39,1 % | 6,86 | 5,62 | -18,0 % | 41,1 % | 40,4 % | 1064 | 1046 | 4,8 → 3,7 |
| 50 % | 3,79 | 2,31 | -39,2 % | 7,49 | 6,01 | -19,8 % | 48,4 % | 47,7 % | 1252 | 1236 | 5,3 → 4,0 |
| 60 % | 4,56 | 2,77 | -39,2 % | 8,39 | 6,60 | -21,3 % | 53,6 % | 53,1 % | 1388 | 1374 | 6,2 → 4,6 |
| 70 % | 5,57 | 3,38 | -39,3 % | 9,55 | 7,37 | -22,9 % | 57,7 % | 57,3 % | 1493 | 1484 | 7,2 → 5,3 |
| 75 % | 6,23 | 3,78 | -39,4 % | 10,89 | 7,84 | -28,0 % | 59,4 % | 59,2 % | 1538 | 1532 | 8,1 → 5,7 |
| 80 % | 7,06 | 4,27 | -39,5 % | 11,80 | 8,42 | -28,7 % | 61,0 % | 60,8 % | 1579 | 1575 | 8,9 → 6,3 |
| 85 % | 8,19 | 4,94 | -39,7 % | 13,01 | 9,16 | -29,6 % | 62,4 % | 62,3 % | 1614 | 1612 | 10,0 → 6,9 |
| 90 % | 9,89 | 5,93 | -40,1 % | 14,79 | 10,23 | -30,9 % | 63,5 % | 63,5 % | 1644 | 1643 | 11,6 → 7,9 |
| 95 % | 13,21 | 7,79 | -41,0 % | 18,78 | 12,77 | -32,0 % | 64,4 % | 64,4 % | 1667 | 1668 | 14,8 → 9,8 |

## T3. Descomposición del parche: altura de relleno Z (m) y cambio respecto del original (λ variable)

| Captura de diseño | Original | Solo P2 (E∞ penetración) | Solo P1 (k₂ intrínseco) | P1 + P2 | P1 + P2, k₂ IC95 bajo (×1,43) | P1 + P2, k₂ IC95 alto (×1,86) |
|---|---|---|---|---|---|---|
| 30 % | 2,63 | 2,41 (-8,4 %) | 1,85 (-29,6 %) | 1,59 (-39,4 %) | 1,65 (-37,2 %) | 1,54 (-41,5 %) |
| 40 % | 3,21 | 2,98 (-7,0 %) | 2,19 (-31,6 %) | 1,94 (-39,6 %) | 2,01 (-37,2 %) | 1,86 (-41,9 %) |
| 50 % | 3,86 | 3,63 (-5,8 %) | 2,59 (-33,0 %) | 2,33 (-39,6 %) | 2,43 (-37,0 %) | 2,24 (-42,0 %) |
| 60 % | 4,64 | 4,42 (-4,9 %) | 3,06 (-34,0 %) | 2,81 (-39,6 %) | 2,93 (-36,9 %) | 2,69 (-42,1 %) |
| 70 % | 5,67 | 5,44 (-4,1 %) | 3,69 (-35,0 %) | 3,43 (-39,6 %) | 3,59 (-36,7 %) | 3,27 (-42,3 %) |
| 75 % | 6,35 | 6,11 (-3,7 %) | 4,10 (-35,5 %) | 3,83 (-39,6 %) | 4,02 (-36,7 %) | 3,66 (-42,4 %) |
| 80 % | 7,20 | 6,96 (-3,3 %) | 4,61 (-36,0 %) | 4,34 (-39,7 %) | 4,56 (-36,7 %) | 4,14 (-42,5 %) |
| 85 % | 8,35 | 8,10 (-3,0 %) | 5,30 (-36,6 %) | 5,02 (-39,9 %) | 5,28 (-36,8 %) | 4,78 (-42,8 %) |
| 90 % | 10,10 | 9,84 (-2,6 %) | 6,33 (-37,3 %) | 6,04 (-40,2 %) | 6,36 (-37,0 %) | 5,74 (-43,1 %) |
| 95 % | 13,55 | 13,26 (-2,2 %) | 8,33 (-38,6 %) | 8,00 (-40,9 %) | 8,45 (-37,7 %) | 7,59 (-44,0 %) |

## T4. Pregunta invertida: con la altura disponible H, cuánto se evita (λ variable; entre paréntesis, λ constante)

| H disponible (m) | Captura de diseño, original | Neto original | Evitado original (t/año) | Captura de diseño, parche | Neto parche | Evitado parche (t/año) |
|---|---|---|---|---|---|---|
| 6,0 | fuera del barrido | fuera del barrido | fuera del barrido | 49 % | 49,0 % (47,7 %) | 1268 (1234) |
| 7,0 | 42 % | 41,7 % (42,9 %) | 1081 (1112) | 66 % | 60,0 % (55,5 %) | 1553 (1437) |
| 8,0 | 56 % | 53,3 % (51,7 %) | 1380 (1339) | 77 % | 65,0 % (59,7 %) | 1684 (1545) |
| 9,0 | 66 % | 59,7 % (56,1 %) | 1546 (1452) | 84 % | 68,0 % (62,0 %) | 1760 (1605) |
| 9,6 | 70 % | 62,1 % (57,8 %) | 1609 (1495) | 87 % | 68,9 % (62,9 %) | 1783 (1627) |
| 10,0 | 72 % | 62,9 % (58,4 %) | 1628 (1511) | 88 % | 69,3 % (63,3 %) | 1793 (1639) |
| 11,0 | 75 % | 64,4 % (59,6 %) | 1666 (1543) | 90 % | 70,1 % (63,9 %) | 1816 (1655) |
| 12,0 | 81 % | 66,5 % (61,3 %) | 1722 (1586) | 93 % | 70,9 % (64,3 %) | 1836 (1665) |
| 13,0 | 85 % | 68,0 % (62,3 %) | 1761 (1614) | fuera del barrido | fuera del barrido | fuera del barrido |
| 14,0 | 88 % | 69,1 % (63,1 %) | 1790 (1634) | fuera del barrido | fuera del barrido | fuera del barrido |
| 14,9 | 90 % | 69,8 % (63,5 %) | 1808 (1645) | fuera del barrido | fuera del barrido | fuera del barrido |

*Fuera del barrido:* la altura pedida es menor que la del diseño con 30 % de captura o mayor que la del diseño con 95 %.

## T5. Verificación

| Verificación | Original | Parche |
|---|---|---|
| Balance de CO₂ del gas, columna de diseño 70 % (error relativo) | 0.0e+00 | 0.0e+00 |
| Líquido que gana vs gas que pierde, 70 % (error relativo) | 2.1e-16 | -2.1e-16 |
| Balance de CO₂ del gas, columna de diseño 90 % (error relativo) | 0.0e+00 | 0.0e+00 |
| Líquido que gana vs gas que pierde, 90 % (error relativo) | -5.0e-16 | -1.7e-16 |
| Malla 14 → 32 celdas, Z a 70 % | 5,67 → 5,47 m (-3,6 %) | 3,43 → 3,33 m (-2,9 %) |
| Malla 14 → 32 celdas, Z a 90 % | 10,10 → 9,86 m (-2,3 %) | 6,04 → 5,93 m (-1,8 %) |
| Columna de diseño 70 %: Ha (mín–máx) / E∞ mín / α máx / resistencia del líquido | 125–226 / 210 / 0,387 / 91–95 % | 242–383 / 303 / 0,387 / 85–92 % |
| Columna de diseño 90 %: Ha (mín–máx) / E∞ mín / α máx / resistencia del líquido | 119–227 / 241 / 0,387 / 90–95 % | 226–376 / 344 / 0,387 / 84–91 % |
| Pregunta invertida, base, H = 9,6 m: altura obtenida / neto interpolado vs directo | 9,59 m / 62,13 vs 62,13 % | — |
| Pregunta invertida, base, H = 12,0 m: altura obtenida / neto interpolado vs directo | 12,00 m / 66,49 vs 66,49 % | — |
| Pregunta invertida, parche, H = 9,6 m: altura obtenida / neto interpolado vs directo | — | 9,46 m / 68,85 vs 68,85 % |
| Pregunta invertida, parche, H = 12,0 m: altura obtenida / neto interpolado vs directo | — | 11,84 m / 70,93 vs 70,94 % |
