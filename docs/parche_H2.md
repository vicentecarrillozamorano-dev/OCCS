# Parche H2 — mejora química con cinética intrínseca y E∞ de penetración

*Documentación del código del parche (V. Carrillo, IIQ3843, dic. 2026). Documentación de código escrita con
asistencia de IA (Claude Opus 5.5), permitida por la rúbrica; ver la declaración de uso de IA en `README.md`.*

## Qué archivos toca

| Archivo | Tipo | Cambio |
|---|---|---|
| `src/occs/transport/enhancement_mcft.py` | **nuevo** | Clase `MCFTEnhancement` y funciones `k2_mcft`, `e_infinity_penetration`, `decoursey` |
| `src/occs/capture/absorber_rate.py` | original de F. Huerta, **+4 líneas** | En `_local`, si el modelo de mejora define `k2_of_T(T)`, ese k₂ reemplaza a E66. Sin parche, `k2_of_T` no existe y el código hace lo mismo que antes |
| `src/occs/profile.py` | original, **+4 líneas** | Campo opcional `OffDesignSpec.enhancement` (por defecto `None`) que `_rate_spec` pasa a `RateAbsorberSpec` |
| `tests/test_enhancement_mcft.py` | **nuevo** | 19 tests (límites analíticos, equivalencia con el original, balance) |
| `proyecto_h2/scripts/caso_nuevo_parche.py` | **nuevo** | Caso base vs caso nuevo, pregunta invertida, figuras |

Las líneas cambiadas en archivos originales llevan el comentario `[parche H2]`. Para verlas todas:

```bash
git diff occs-v0.8-huerta -- src/
```

**Diseño del parche:** no cambia el comportamiento por defecto de occs (los 395 tests originales pasan igual) y se
activa solo si se pide explícitamente:

```python
from dataclasses import replace
from occs import Case, profile as pf
from occs.transport.enhancement_mcft import MCFTEnhancement

case = Case.from_json("cases/tug_h2_sanantonio.json")
spec = replace(case.off_design, target_capture=0.9, enhancement=MCFTEnhancement())
res = pf.evaluate(case, case.engine_map, case.profile, spec)
```

## Ecuaciones (etiquetas P del parche)

| Tag | Ecuación | Reemplaza a | Fuente |
|---|---|---|---|
| **P1** | `k₂(T) = f · 4,396×10⁶ · exp(−3693/T)` [m³ mol⁻¹ s⁻¹], `f = 1,63` (IC95 1,43–1,86) | E66, Hikita et al. (1977): `log₁₀ k₂ = 10,99 − 2152/T` [m³ kmol⁻¹ s⁻¹] | Forma "soft" de Luo et al. (2015), ecs. 27–28; `f` ajustado con la EDP 2D (Carrillo 2026, informe MCFT, M35) |
| **P2** | `E∞,pen = √(D_A/D_B) + (C_B,libre/(ν C_A,i)) · √(D_B/D_A)` | E93: `E∞ = 1 + D_B C_B,libre/(ν D_A C_A,i)` (película) | Danckwerts (1970), aproximación de penetración (M75 del informe MCFT) |
| **P3** | DeCoursey (1974) con P1 y P2 | E95 con E66 y E93 | igual que E95 |

A = CO₂, B = MEA libre, ν = 2 (carbamato). `D_B/D_A = 0,5` en occs (`LiquidProperties.d_amine_over_d_co2`).

**Por qué P1:** E66 se midió en MEA diluida. A 40–60 °C, P1 es 3,2–4,1 veces E66, de modo que Ha (∝ √k₂) sube
1,8–2,0 veces. El ajuste de P1 se hizo con 72 experimentos de pared mojada en MEA 5 M (Luo et al., 2015), con un
modelo que resuelve el agotamiento de la MEA en la interfase (AAD 13,2 %, sesgo 0).

**Por qué P2:** con `D_B < D_A`, el techo de película subestima el de penetración por un factor que tiende a
√(D_A/D_B) = 1,41. El modelo 2D mostró que DeCoursey con E∞ de película subestima el flujo hasta 29 % cerca de
Ha ≈ E∞ (el fondo rico de la columna), y con E∞ de penetración el error es ≤ 5 % (informe MCFT, §8.1).

**Rango de validez:** MEA 5 M (≈ 30 % en peso), 298–343 K, α ≤ 0,42. En la columna de diseño del remolcador
(70 % y 90 %, a la carga de diseño) la carga máxima es α_rico = 0,39: el parche se usa dentro de su rango, aunque
cerca del borde en el fondo (ver `fig3_perfiles_columna.png`).

## Implementación numérica

- **No cambia el método numérico** de occs: el absorbedor sigue siendo de volúmenes finitos (E90–E91, E98–E99),
  resuelto con homotopía (E100) y Newton amortiguado con Jacobiano coloreado; el diseño (E110) sigue buscando la
  altura con `brentq` (`xtol = 1e-3 m`). El parche cambia dos coeficientes locales que se evalúan en cada celda
  (`k₂` en `_local` y `E∞` dentro de `evaluate`).
- **Acoplamiento:** k₂ depende de T_L, que es una incógnita del sistema. Como E66, P1 se evalúa con la T_L de la
  iteración en curso, de modo que el Jacobiano numérico ve el cambio de k₂ con T sin código adicional.
- **Estabilidad:** P1 hace la reacción más rápida (Ha de 120–230 a 230–380 en la columna de diseño), lo que vuelve
  el término de transferencia más rígido. Las 80 corridas de diseño del caso nuevo convergieron con la misma
  homotopía y sin cambiar el solver, en el mismo tiempo que el original (12–23 s por diseño).
- **Precisión (malla):** al pasar de 14 (las del caso) a 32 celdas, la altura de relleno baja 1,8–3,6 % en ambos modelos y en el
  mismo sentido; la diferencia original → parche cambia menos de 0,5 puntos (−39,6 % con 14 celdas y −39,2 % con
  32, a 70 %; −40,2 % y −39,8 % a 90 %). La reducción neta cambia < 0,2 puntos. Claves `grid` del JSON.
- **Conservación:** el balance global de CO₂ cierra a 10⁻¹⁶ (gas: entrada − salida − capturado) y a 10⁻¹⁶ (líquido
  que gana = gas que pierde) en las columnas de diseño del caso base y del caso nuevo (claves `balance_*` de
  `diagnostics`), y a 10⁻⁸ en el test `test_absorber_with_patch_closes_the_co2_balance_and_captures_more`.
- **Pregunta invertida:** la captura y el CO₂ evitado para una altura disponible se obtienen interpolando (PCHIP,
  monótona) la curva de diseños. Comprobado con corridas directas: la reducción neta interpolada difiere < 2×10⁻⁴
  de la directa. La altura total tiene escalones (cada lecho nuevo agrega un distribuidor, E150), por eso al pedir
  9,6 m el diseño directo da 9,46 m (claves `inverse_check`).

## Tests (`tests/test_enhancement_mcft.py`)

| Test | Qué demuestra |
|---|---|
| `test_patch_switched_off_reproduces_the_original` | Con k₂ de Hikita y E∞ de película, el parche da lo mismo que E95 (error relativo < 10⁻¹²) |
| `test_penetration_equals_film_when_diffusivities_are_equal` | Límite analítico: P2 = E93 cuando D_A = D_B |
| `test_penetration_approximation_is_close_to_the_exact_solution` | P2 está a < 5 % del E∞ exacto de penetración (M76) |
| `test_penetration_ceiling_is_higher_than_the_film_ceiling_for_slow_amine` | P2/E93 → √2 con D_B/D_A = 0,5 |
| `test_intrinsic_k2_is_several_times_hikita` | P1/E66 entre 3 y 4,5 a 40–60 °C |
| `test_k2_scales_with_the_fitted_factor` | P1 es lineal en f |
| `test_decoursey_limits_with_the_patch` | E → 1 (reacción lenta) y E → E∞ (instantánea) |
| `test_absorber_without_patch_is_unchanged` | Sin parche, el absorbedor da exactamente lo mismo |
| `test_absorber_with_patch_closes_the_co2_balance_and_captures_more` | Con parche: balance de CO₂ a 10⁻⁸ y más captura en la misma columna |

```bash
python -m pytest tests/test_enhancement_mcft.py -q
```

## Referencias

- Danckwerts, P. V. (1970). *Gas–liquid reactions*. McGraw-Hill.
- DeCoursey, W. J. (1974). Absorption with chemical reaction: development of a new relation for the Danckwerts
  model. *Chem. Eng. Sci., 29*(9), 1867–1872.
- Hikita, H., Asai, S., Ishikawa, H., & Honda, M. (1977). The kinetics of reactions of carbon dioxide with
  monoethanolamine, diethanolamine and triethanolamine by a rapid mixing method. *Chem. Eng. J., 13*(1), 7–12.
  [verificar volumen y páginas]
- Luo, X., Hartono, A., Hussain, S., & Svendsen, H. F. (2015). Mass transfer and kinetics of carbon dioxide
  absorption into loaded aqueous monoethanolamine solutions. *Chem. Eng. Sci., 123*, 57–69.
- Carrillo, V. (2026). *Modelo 2D de película descendente reactiva CO₂–MEA* [informe del proyecto, IIQ3003
  Modelación Computacional]. Pontificia Universidad Católica de Chile. (`proyecto_mcft/`)
- Huerta, F. (2026). *occs* (v0.8.0, commit b5c8d86) [Software]. https://github.com/fdt-uc-chile/occs
