<!-- Sección de instrucciones de ejecución para pegar en README.md.
     Escrita con IA (Claude Opus 5.5): documentación de ejecución, permitida por la rúbrica; declararla. -->

## Cómo reproducir

**Requisitos:** Python ≥ 3.10 y git. Dependencias declaradas en `pyproject.toml`: numpy y scipy; pytest y matplotlib en el extra `dev`.

```bash
git clone https://github.com/vicentecarrillozamorano-dev/OCCS.git
cd OCCS
git checkout entrega-H2-2026-12-09
python -m venv .venv
# Windows: .venv\Scripts\activate     ·     Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"      # incluye pytest y matplotlib
```

### Verificación del código

```bash
python -m pytest -m "not slow" -q                      # tests de occs + del parche (~5 min)
python -m pytest tests/test_enhancement_mcft.py -q     # solo el parche (~10 s)
python examples/tug_study.py                           # reproduce examples/results/tug_study.json
```

### Caso base (occs original, remolcador de San Antonio)

```bash
python proyecto_h2/scripts/barrido_altura_captura.py --case sanantonio --design-load 0.75
python proyecto_h2/scripts/barrido_altura_captura.py --case sanantonio_lambda_const --design-load 0.75
```
Escribe `proyecto_h2/resultados/barrido_altura_captura_sanantonio*_75.json` (≈ 15 s por punto).

Almacenamiento refrigerado y gas comprimido (comparación de almacenamiento):
```bash
python proyecto_h2/scripts/barrido_altura_captura.py --case sanantonio --storage-mode refrigerated --tag refrigerado --targets 0.7 0.9
python proyecto_h2/scripts/barrido_altura_captura.py --case sanantonio --storage-mode compressed_gas --tag gas --targets 0.9
```

### Caso nuevo (con el parche) y comparación con el caso base

```bash
python proyecto_h2/scripts/caso_nuevo_parche.py                  # todas las corridas (~25 min) + figuras
python proyecto_h2/scripts/caso_nuevo_parche.py --solo-figuras   # regrafica desde el JSON (segundos)
```
Escribe `proyecto_h2/resultados/caso_nuevo_parche.json`.

### Figuras

| Figura | Archivo | Se genera con |
|---|---|---|
| CO₂ evitado según la altura disponible (principal) | `proyecto_h2/figuras/fig1_evitado_vs_altura.png` | `caso_nuevo_parche.py` |
| Altura de relleno según la captura de diseño (descomposición del parche) | `proyecto_h2/figuras/fig2_relleno_vs_captura.png` | `caso_nuevo_parche.py` |
| Perfiles de Ha, E∞, resistencia y carga en la columna | `proyecto_h2/figuras/fig3_perfiles_columna.png` | `caso_nuevo_parche.py` |
| Altura vs captura, caso base (CR2) | `proyecto_h2/figuras/altura_vs_captura_sanantonio.png` | `barrido_altura_captura.py` (resultados) |
| Esquema físico (PFD) | `proyecto_h2/figuras/…` | elaboración propia en draw.io (fuente `.drawio.xml` en la misma carpeta) |

### Dónde está la modificación respecto de occs

```bash
git diff occs-v0.8-huerta -- src/     # solo el parche: 1 archivo nuevo + 2 archivos con líneas [parche H2]
```
Detalle de ecuaciones, implementación y tests: [`docs/parche_H2.md`](docs/parche_H2.md).
