# Prototipo: dinámica reducida del lazo de solvente (25 sep 2026)

Este prototipo no forma parte del paquete `occs`. Sirve para cuantificar el error del modelo cuasi-estacionario de 0.6 y es el punto de partida del módulo `occs.dynamics` previsto para 0.7 (ver `docs/PLAN_hacia_1.0.md`, §5.1).

## Modelo

- **Columna:** es la columna de diseño de E110 (500 kW, 0,65 m × 10,6 m), tabulada con el solver rate-based sobre una grilla de 16 cargas del motor × 8 cargas pobres. La tabla guarda captura, carga rica y T del líquido rico.
- **Caudal de solvente:** sigue a la carga del motor sin retardo, con el mismo feedforward del cuasi-estacionario.
- **Estanques:** rico y pobre, cada uno de mezcla perfecta y masa fija. El inventario total es `L_diseño × τ_inv`, con τ_inv = 50 min por defecto; la sensibilidad usa 25 y 75 min.
- **Regenerador:** cuasi-estacionario y limitado por equilibrio. La carga pobre nunca baja de la alcanzable a T y P del rehervidor; si falta calor, sube. El calor requerido es un ajuste cuadrático (error < 0,8 %) de `occs.loop.solve_loop` por kg/s de solvente, y se invierte de forma analítica.
- **Calor disponible:** sigue a la demanda cuasi-estacionaria con un retardo de primer orden τ_Q (0 o 300 s).

## Ejecución

Desde esta carpeta, con `occs` instalado (`pip install -e ../..`):

```bash
python tab.py      # ~45 s: tabla de la columna -> tab.npz
python tabq.py     # ~40 s: calor del regenerador y ajuste -> tabq.npz, gfit.npy
python sim.py      # ~15 s: ciclos 90->50->90 % y registro sintético -> metrics.json, *_run.npz
python maperr.py   # ~30 s: error del mapa 1-D de 16 cargas y de la tabla 2-D
```

## Resultados (`metrics.json`)

Cada clave tiene la forma `escenario|rampa_min|tau_inv_s|tau_Q_s`. En los valores:

- `int_err` es el error del CO₂ capturado integrado en %, cuasi-estacionario frente al modelo dinámico.
- `peak_qs` es el pico de diferencia en la fracción de captura, en puntos.
- `peak_lag` e `int_lag` son lo mismo, pero aplicando un retardo de 50 min a la captura cuasi-estacionaria (E114).

| Qué se simplifica | Error |
|---|---|
| Mapa 1-D de 16 cargas frente al cálculo directo | ≤ 0,45 puntos de captura; ≤ 1,2 % en calor |
| Tabla 2-D (carga × carga pobre) frente al cálculo directo | ≤ 0,15 puntos |
| Cuasi-estacionario, ciclos con rampas de 0–120 min | 0,2–0,5 % integrado; pico de 0,5–2,3 puntos |
| Cuasi-estacionario, registro sintético de 6 h | 0,1–0,9 % integrado; pico de 0,2–2,9 puntos |
| Retardo de 50 min sobre la captura | pico de 8–14 puntos (peor que no aplicarlo) |
| Arranque en frío (fuera del modelo, estimación) | 0,6–2 GJ y 0,13–0,42 t de CO₂ sin capturar por arranque; con uno diario, 5–17 % de la captura anual |

## Limitaciones

El modelo no está validado. El inventario y su reparto 50/50 son supuestos. No incluye la retención de líquido en el relleno (1–2 min), la masa térmica de los equipos, la dinámica de los controladores ni el balance de agua. Las cifras son un orden de magnitud y no deben citarse como resultado.
