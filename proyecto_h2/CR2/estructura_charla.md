# CR2 — Estructura propuesta de la charla (3 min, ≈ 420 palabras)

*Borrador del 16 nov 2026 para validar antes de escribir el guion palabra a palabra. Rúbrica: 30 s relevancia → 90 s resultados → 60 s barreras y plan; cuña inicial y cuña final que responde a la brecha de la CR1.*

**Hilo único:** *¿cabe la captura de CO₂ en un remolcador?* Responde a la crítica de la CR1 ("enfocarse en un único problema; menos información con más impacto").

| # | Tramo (rúbrica) | Tiempo | Palabras | Qué se dice | Lámina |
|---|---|---|---|---|---|
| 1 | **Cuña inicial** | 0:00–0:10 | ~25 | "Un remolcador de San Antonio mide 23 metros de largo. Para capturar el 90 % de su CO₂ necesitaría una torre de 15 metros de alto." | **L1:** silueta del remolcador y la columna a la misma escala (elaboración propia) |
| 2 | **Relevancia y proyecto redefinido** | 0:10–0:30 | ~50 | Los remolcadores operan pegados a la costa y vuelven al puerto cada día, que es justo el caso que el informe ICS (2026) identifica como el más favorable para capturar a bordo y descargar en puerto. En el puerto, ese CO₂ más H₂ verde da e-metanol. **Una frase sobre el cambio de tema:** "En la CR1 hablé de tanques de hidrógeno; reorienté el proyecto hacia mi tesis: el H₂ entra como destino del CO₂ capturado." | L1 |
| 3 | **Herramienta (reconocimiento) y brecha** | 0:30–1:00 | ~70 | "Trabajo sobre **occs**, un simulador abierto desarrollado por **[profesor / proyecto ANILLO-CC]**: sigue el CO₂ del motor al tanque, con una columna con MEA resuelta por transferencia de masa, y lo evalúa sobre un año de operación con cuenta **neta**." Brecha: "Los diseños que consideran cómo opera el barco existen solo para buques de más de 10 MW, y todos fijan la altura en 10 m. En un remolcador la altura es justamente lo que no cabe, y el 60 % del tiempo está en ralentí." | **L2:** diagrama propio del sistema físico (motor → enfriamiento → absorbedor → regenerador → compresión → tanque → puerto/e-metanol), marcando **qué viene de occs** y **qué agregué** |
| 4 | **Resultados parciales (mi avance)** | 1:00–2:00 | ~140 | (a) Verifiqué la base: 395 pruebas pasan y el caso de referencia se reproduce. (b) Construí un caso de remolcador de San Antonio con fuentes: 3,7 MW, perfil de Menon y Chan, horas medidas de Kose. (c) **Curva altura–reducción neta:** 70 % de diseño → 9,6 m y 62 % neto; 90 % → 14,9 m y 70 % neto: 5 m más de torre compran 8 puntos. (d) **La altura no depende del tamaño del barco:** de 0,5 a 3,7 MW cambia el diámetro (0,55 → 1,54 m), no la altura. (e) **Capturar no es evitar:** en ralentí el escape no entrega el calor que pide el regenerador. (f) Breve: dimensionar el diámetro para la carga máxima agrega hasta 2,5 puntos sin subir la torre. | **L3:** la curva (una sola figura) + 2 cifras grandes (14,9 m y 70 %) |
| 5 | **Barreras** | 2:00–2:25 | ~55 | (1) La altura y la **esbeltez**: con el movimiento del barco el líquido se distribuye mal (< 3° de inclinación para una columna 3 veces más alta que ancha; la nuestra es 9 veces). (2) La altura aún no está validada contra una planta piloto, y un tercio son holguras supuestas. (3) La licuefacción usa un valor de entrada, no un cálculo. | **L4:** tres íconos con una palabra cada uno |
| 6 | **Plan al 9 de diciembre** | 2:25–2:50 | ~50 | Semana 1: validar la columna contra plantas piloto (Tait 2016, TCM). Semana 2: palancas para bajar la altura (meta de captura, relleno, dos columnas en serie). Semana 3: modelo de licuefacción y balance H₂ → e-metanol; informe. | L4: línea de tiempo con 3 hitos |
| 7 | **Cuña final (brecha de la CR1)** | 2:50–3:00 | ~30 | "En la CR1 la brecha era que el tanque se diseñaba sin mirar cómo opera el barco. Aquí es la misma: la torre se diseña en un punto y el remolcador vive en ralentí. Cerrarla decide si las 2 300 toneladas de CO₂ de cada remolcador terminan en el aire o en 1 700 toneladas de e-metanol." | L4 (o negro) |

**Láminas:** 4 + 1 de respaldo oculta (tabla de supuestos y fuentes). Estilo de la CR1 (Inter, tarjetas grises, acentos verde y azul), poco texto. Pie de figura: "Elaboración propia asistida por IA (Claude, Anthropic, 2026)".

**Cifras de la charla y su origen:**

| Cifra | Origen |
|---|---|
| 23 m de eslora | Ficha AIS del Neltume, magicport **[verificar en otra fuente]** |
| 15 m, 70 % neto, 9,6 m y 62 % neto | Corrida occs, `cases/tug_h2_sanantonio_3730kW.json` |
| 3,7 MW | Ultratug, > 5 000 HP |
| 60 % en ralentí | Menon y Chan (2022), Tabla 2 |
| 2 300 t de CO₂ y 1 700 t de e-metanol | occs + estequiometría |
| < 3° con L/D = 3 | Zhang et al. (2017) |
| 10 m fijos en los estudios grandes | Oh (2024), Kim (2026), Feenstra (2019) |

**Cifras que NO usaría sin verificar:** las 40,3 Mt de CO₂ de los remolcadores en 2018 (solo citadas por Menon y Chan) y la fecha de la votación de la IMO.

**Por decidir:**

1. Nombre y forma de reconocer al autor de occs.
2. Qué parte del estudio 0.8 del remolcador (casos proxy, `tug_study`, layout) es tuya y cuál del profesor, para no atribuirte trabajo ajeno ni restarte el propio.
