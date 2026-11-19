# Guion tipo pauta — Presentación final MCFT

*19 nov 2026 · 15 min + 5 de preguntas · láminas: https://claude.ai/artifact/Ra2mQF97gNcY1wgs37oNYz*

Tiempo total planificado: **13 min 25 s**. Las láminas 7 (auxiliares), 13 (bitácora) y 19 (externa) se pueden acortar si vas atrasado.

**Hilo conductor (una frase):** *aíslo la película de la columna, la resuelvo en 2D con un método verificado, muestro que la MEA se agota en la superficie, y eso explica por qué la cinética del artículo es aparente y por qué la fórmula simple sobrestima el flujo.*

| # | Lámina | Tiempo (acum.) | Idea central | Palabras clave | Frase ancla | Transición |
|---|---|---|---|---|---|---|
| 1 | Absorción reactiva de CO₂ en MEA: película laminar en dos dimensiones | 15 s (0:15) | Qué voy a mostrar | sección 3 · resolver · comparar | "Resolví el modelo y lo comparé con el artículo." | → recordar el caso |
| 2 | Del remolcador a una película de 0,2 mm | 40 s (0:55) | De dónde viene el problema | remolcador · altura de la columna · películas en el relleno · avance 1D · 4 observaciones | "Aíslo lo que pasa en una película." | → el artículo que elegí |
| 3 | Luo, Hartono, Hussain y Svendsen (2015) | 35 s (1:30) | El artículo ancla | Luo 2015 · pared mojada · MEA cargada · k₂ con pseudo-1.er orden · datos completos | "Publicaron todo: por eso se puede probar otro modelo." | → qué voy a reproducir |
| 4 | Qué buscamos reproducir | 30 s (2:00) | Qué se compara | Fig. 14 (paridad) · Fig. 16 (flujo vs ΔP) · tabla del suplemento · 72 filas 5 M | "Misma física, pero con la EDP completa." | → el modelo |
| 5 | Película laminar reactiva en (y, z) | 50 s (2:50) | Geometría, EDP, CB | convección en z = difusión en y + reacción · Nusselt · Robin · pared impermeable · entra en equilibrio · Pe ~ 10⁷ | "z hace el papel del tiempo." | → escrito por especie |
| 6 | Lo que resuelve el solver: tres EDP acopladas | 40 s (3:30) | Las 3 EDP y la salida | A se consume · B ×2 · C se produce · reversible: r = 0 en equilibrio · N̄ = lo que se mide | "El solver entrega N̄: lo mismo que mide el experimento." | → de dónde salen los datos de entrada |
| 7 | Ecuaciones auxiliares: los datos de entrada del solver | 30 s (4:00) | Entradas del solver | H · D · μ, ρ · k₂ · P* · composición de entrada · τ desde k_l · tabulados de Luo | "No están en el solver, pero lo alimentan." | → cómo se resuelve |
| 8 | Método de líneas: celdas en y, BDF en z | 55 s (4:55) | Método de líneas + BDF | N celdas · balance por celda · 3N EDO · malla exponencial (0,1 µm vs 240 µm) · rigidez (10⁵) · BDF implícito | "Corto en celdas, avanzo hacia abajo." | → cuántas celdas |
| 9 | ¿Cuántas celdas bastan? | 40 s (5:35) | Convergencia | duplicar N · referencia de Richardson · error ÷ 4 · orden 2 · N = 120 · < 0,1 % | "Duplicar celdas divide el error por cuatro." | → ¿resuelve bien? |
| 10 | Primero: ¿el código resuelve bien las ecuaciones? | 40 s (6:15) | Verificación con exactas | E = mejora · Ha = rapidez · Danckwerts · Sh → 3,41 · implementación ≠ física | "Valida el código, no la física." | → resultados |
| 11 | Perfiles 2D: el CO₂ penetra ~1 µm y consume la MEA | 45 s (7:00) | Resultado central 2D | CO₂ penetra ~1 µm · MEA blanca = intacta · naranja = consumida · se agota al bajar · 30 % | "El CO₂ entra un micrón y se come la MEA." | → cortar a la salida |
| 12 | La MEA se agota en la superficie | 40 s (7:40) | Agotamiento de MEA | 0,7 kPa → 94 % · 14 kPa → 30 % · rango 16–98 % · fórmulas suponen 100 % | "Más CO₂, más agotamiento: eso no lo ven las fórmulas simples." | → qué problemas hubo |
| 13 | Bitácora numérica y de datos | 30 s (8:10) | Problemas de ejecución | LMPCO2 = ΔP · filas 1 M inconsistentes · rigidez · entrada singular | "Los problemas fueron más de datos que numéricos." | → comparación con el artículo |
| 14 | Reproducción de la Fig. 16 de Luo | 50 s (9:00) | Reproducción Fig. 16 | recta coincide · EDP se curva antes · máximo físico (E∞) · Luo lo supera ⇒ otros parámetros | "La tendencia se reproduce; el detalle depende de parámetros no reportados." | → los 72 experimentos |
| 15 | Los 72 experimentos: calculado vs medido | 40 s (9:40) | Reproducción Fig. 14 | diagonal = mejor · a) 8,6 % · b) −15 % · c) corregir k₂ → 13 % | "Con un solo parámetro desaparece el sesgo." | → por qué corregir k₂ |
| 16 | La fórmula simple subestima k₂: con la EDP, el valor que reproduce los datos es 1,63 veces mayor | 50 s (10:30) | Conciliación | k₂ aparente · compensa el agotamiento · contado dos veces · ×1,63 · IC 1,43–1,86 · 13 % sin sesgo | "Su k₂ compensa un efecto que su fórmula no ve." | → supuesto isotérmico |
| 17 | ¿Es razonable suponer temperatura constante? | 40 s (11:10) | Observación 3 | calor en 1 µm · se reparte en 400 µm · ≤ 1,8 K · ≤ 3 % · columna ≠ película | "Sí, es razonable." | → extensiones |
| 18 | ¿Qué tan buenas son las fórmulas cerradas? | 50 s (12:00) | Fórmulas cerradas | Hatta ignora el techo · DeCoursey: película −29 %, penetración 5 % · remolcador +30 % vs ±8 % | "La fórmula simple subdimensionaría la columna." | → extra: otros experimentos |
| 19 | Extra: ¿funciona con experimentos que no usó? | 35 s (12:35) | Validación externa (extra) | no usados en ajuste · chorro 9 %, +2 % · Dugas 14 % · límites α > 0,42 y 80–100 °C | "Funciona en otro aparato y otro laboratorio." | → conclusiones |
| 20 | Qué deja el proyecto y qué sigue | 45 s (13:20) | Cierre | verificado · MEA se agota · k₂ ×1,63 · isotérmico ok · DeCoursey ±8 % · futuro: externa, no isotérmico, bicarbonato | "Muchas gracias." | → preguntas |
| 21 | Bibliografía citada | 5 s (13:25) | Referencias | — | — | — |

## Números que hay que saber de memoria

- Película: δ ≈ 240 µm; zona de reacción 0,1–1 µm; Pe_z ~ 10⁷.
- Malla: N = 120 celdas, primera celda ~0,01 µm; orden observado 2,00; error < 0,1 %.
- Verificación: Danckwerts < 0,1 %; Sh → 3,41; balance de CO₂ ≤ 10⁻¹⁰.
- MEA en la superficie: 94 % (0,7 kPa) → 30 % (14 kPa); rango 16–98 %.
- Luo 5 M (72 puntos): fórmula simple 8,6 %; EDP con k₂ publicada −15 %; k₂ ×1,63 (IC95 1,43–1,86) → 13 %, sesgo 0.
- Isotérmico: ΔT ≤ 1,8 K ⇒ ≤ 3 % en el flujo.
- DeCoursey: −29 % (E∞ película) vs ≤ 5 % (E∞ penetración). Remolcador, fondo: pseudo-1.er orden +30 %.
- Externa: chorro 9 % (sesgo +2 %); Dugas 40–60 °C 14 %.
