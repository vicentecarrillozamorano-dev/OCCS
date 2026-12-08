# Código MCFT — película laminar reactiva 2D (CO₂–MEA)

```
proyecto_mcft/
├── MODELO_MCFT.md              ← ecuaciones M##, supuestos, resultados y mapa ecuación → código
├── MCFT_resultados.ipynb       ← corre todo y muestra tablas y figuras
├── mcft/                       ← paquete (numpy, scipy, pandas, matplotlib)
│   ├── model.py                  propiedades, cinética y equilibrio (M20–M43)
│   ├── solver.py                 EDP 2D por método de líneas (M01–M07, M50–M60)
│   ├── limits.py                 soluciones analíticas y fórmulas cerradas (M70–M78)
│   ├── data.py                   carga de datos y construcción de casos (D1–D5)
│   ├── validate.py               corridas en paralelo, métricas, re-ajuste de k2 (M35, M80)
│   ├── plotstyle.py              estilo de figuras
│   └── data/                     CSV transcritos + FUENTES.md
├── scripts/
│   ├── verificacion.py           límites analíticos, balance, convergencia  (~1 min)
│   ├── validacion.py             Luo / Aboudheir / Dugas + re-ajuste       (~3 min)
│   └── perfiles_y_extensiones.py perfiles 2D, mapa de error, remolcador, ΔT (~1 min)
├── resultados/                 ← CSV y figuras (se regeneran con los scripts)
└── entregables/                ← presentación final, guion
```

## Uso
```bash
cd proyecto_mcft
pip install numpy scipy pandas matplotlib
python scripts/verificacion.py
python scripts/validacion.py
python scripts/perfiles_y_extensiones.py
```
Ejemplo mínimo:
```python
from mcft.solver import Case, solve
c = Case(T=313, H=3000, D_A=1.5e-9, D_B=0.75e-9, D_C=0.75e-9, A_b=0, B_b=5000, C_b=0,
         P_b=10e3, h=0.1, u_s=0.2, hydro="nusselt", delta=2e-4)
r = solve(c, N=160)
print(r.N_mean, r.N_mean_balance)   # flujo medio [mol m-2 s-1] por dos vías
```
El paquete no importa ni modifica `src/occs` (frontera del agente MCFT).
