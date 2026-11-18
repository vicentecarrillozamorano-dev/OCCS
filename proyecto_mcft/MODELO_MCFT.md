# MODELO_MCFT — Absorción reactiva de CO₂ en MEA acuosa en una película laminar 2D

*Proyecto computacional IIQ3003 (Prof. Héctor Jorquera) · Vicente Carrillo · versión 1.0, 18 nov 2026.*
*Documento de referencia del código en `proyecto_mcft/mcft/`. Mismo esquema que `docs/theory.md` de occs:
cada ecuación tiene **etiqueta (M##), título, fuente, qué hace y rango de validez**, y la §10 mapea cada
etiqueta a la función que la implementa. Lo que no tiene fuente se declara como **supuesto**; las referencias
no contrastadas con el original se marcan **[verificar]**.*

---

## 0. Resumen cuantitativo

- **Modelo:** película líquida laminar reactiva en dos dimensiones espaciales (y normal a la interfase, z en la
  dirección del flujo), tres especies (CO₂ libre, MEA libre, carbamato = MEAH⁺) con reacción reversible de
  2.º orden, perfil de velocidad de Nusselt (pared mojada) o flujo pistón (chorro laminar), condición de Robin
  con la resistencia del gas. Es la generalización 2D del modelo 1D del avance (película de Whitman) y del
  modelo de penetración (x, t) del artículo ancla.
- **Artículo ancla:** Luo, Hartono, Hussain & Svendsen (2015), *Chem. Eng. Sci.* 123, 57–69: 72 puntos de pared
  mojada (WWC) en MEA 5 M (22–67 °C, α = 0–0,4) con todas las variables de cada experimento.
- **Método:** método de líneas: volúmenes finitos de 2.º orden en y (malla exponencial con celda mínima
  ~10⁻³ µm) + BDF implícito de orden variable en z con Jacobiano disperso. 120–200 celdas; 0,1–0,3 s por caso.
- **Verificación:** reproduce Higbie (error 3×10⁻⁵), la solución exacta de Danckwerts de 1.er orden
  (≤ 8×10⁻⁴ en Ha = 0,2–600), el E∞ exacto de penetración (1,5×10⁻⁴) y el Sherwood asintótico de la película
  de Nusselt (3,414); balance de CO₂ cerrado a ≤ 10⁻¹⁰; **orden observado 2,00** al refinar la malla.
- **Reproducción del artículo:** con la fórmula de pseudo-1.er orden y la cinética de Luo se recupera su
  resultado (AAD 8,6 % en 5 M; Luo reporta 11–14 %).
- **Hallazgo 1 (conciliación):** resolviendo la EDP completa con la misma cinética, el flujo cae 15 % en promedio
  (hasta 50 % a α = 0,4): el agotamiento de MEA en la interfase **no es despreciable** (en los puntos de mayor
  fuerza impulsora la MEA interfacial cae a 16–50 % de B_b, con Ha/E∞ de hasta 1,4). Por eso el k₂ que Luo extrajo con pseudo-1.er orden es **aparente**. Re-ajustando
  k₂ con la EDP 2D, **k₂,intrínseco = 1,63 (IC95 1,43–1,86) × k₂,Luo**, con AAD 13,2 % y sesgo 0.
- **Validación independiente (chorro laminar, Aboudheir 2002, otro aparato y otro laboratorio):** EDP 2D con
  k₂ re-ajustado: **AAD 9,3 %, sesgo +2 %** (40 puntos, α ≤ 0,30). La combinación inconsistente
  (k₂ intrínseco + fórmula de pseudo-1.er orden) falla (AAD 23 %, sesgo +23 %).
- **Dugas & Rochelle 2011 (WWC 7 m):** 40–60 °C y α < 0,45: AAD 14 %; 80–100 °C (fuera del rango de la
  cinética): −35 %; α ≈ 0,5: el modelo de especiación agrupada deja de ser válido (bicarbonato).
- **Aproximaciones cerradas:** DeCoursey con el E∞ de película (como en occs, E95) subestima E hasta **29 %**
  cerca de Ha ≈ E∞; con el E∞ de penetración el error baja a **≤ 5 %**.
- **Supuesto isotérmico (observación 3 del profesor):** el calentamiento interfacial es **≤ 2,4 K** en los
  experimentos y **≤ 0,3 K** en la columna del remolcador, lo que da **≤ 3 % y ≤ 0,5 %** en el flujo.

---

## 1. Alcance y decisión

**Pregunta.** ¿Cuánto acelera la reacción CO₂–MEA la absorción en una película líquida real (con convección,
reversibilidad y agotamiento de amina) y qué tan bien la representan las fórmulas cerradas (Hatta, DeCoursey)
que usan los simuladores de columnas como occs?

**Por qué este modelo (opción B).** Continúa el hilo del avance (película + factor de mejora) y levanta
exactamente los supuestos de su lámina 9 ("sin convección", "1D", "irreversible"). Además, es el problema que
miden los aparatos de laboratorio de transferencia de masa con área conocida (pared mojada y chorro laminar),
y eso permite comparar contra datos tabulados.

**Datos (detalle en `mcft/data/FUENTES.md`).**

| Conjunto | Aparato | Condiciones | Uso |
|---|---|---|---|
| Luo et al. 2015 (suplemento, Tabla 2) | WWC | MEA 5 M, 22–67 °C, α 0–0,4, 72 puntos | **Ancla:** reproducción + re-ajuste de k₂ |
| Luo et al. 2015 (suplemento, Tabla 1) | WWC | MEA 1 M, 20 puntos consistentes | Control de concentración |
| Aboudheir 2002 (tesis, App. F) | Chorro laminar | MEA 5,0–5,1 M, 20–60 °C, α 0,01–0,47, CO₂ puro | **Validación independiente** |
| Dugas & Rochelle 2011 (Tabla 1) | WWC | MEA 7 m, 40–100 °C, α 0,25–0,50 | Validación + extrapolación |

Regla del agente: no se valida con los datos usados para ajustar la cinética. El k₂ se ajusta solo con Luo 5 M;
Aboudheir y Dugas quedan como predicción.

---

## 2. Supuestos (con justificación y rango)

| Id | Supuesto | Justificación | Se rompe cuando |
|---|---|---|---|
| S1 | Película laminar lisa, sin ondas (Nusselt) | Re_película = 4Γ/μ ≈ 20–60 en las WWC | Re > ~20–30: ondas que aumentan k_L (no afecta en reacción rápida, ver §7.4) |
| S2 | Difusión axial despreciable | Pe_z = u_s h / D ~ 10⁷ | Nunca en estos aparatos |
| S3 | Interfase plana | Penetración (≤ 30 µm) ≪ radio del tubo/chorro (≥ 0,25 mm) | — |
| S4 | Isotérmico | ΔT_i ≤ 2,4 K, ver M90 y §8.3 | Flujos > 1 mol m⁻² s⁻¹ o CO₂ puro a alta T |
| S5 | Especiación agrupada CO₂ + 2 MEA ⇌ MEACOO⁻ + MEAH⁺ | Carbamato domina para α < 0,45 (Aboudheir 2003, Fig. 4) | α ≳ 0,45: bicarbonato y reversión del carbamato |
| S6 | D_carbamato = D_MEAH⁺ = D_MEA | Iones de tamaño similar; mismo supuesto que Luo §5 | — (*supuesto*) |
| S7 | Gas: resistencia en serie k_g constante (Robin) | Luo caracteriza k_g de su WWC | — |
| S8 | Propiedades constantes en la película (evaluadas en el seno) | Variación de carga dentro de la película < 1 % | — |
| S9 | Sin efecto del movimiento del buque | Aparatos de laboratorio | Columna a bordo (fuera del alcance MCFT) |

---

## 3. Modelo matemático

### M01 — Balance de especie en una película laminar estacionaria
**Fuente:** ecuación de continuidad de especies, Bird, Stewart & Lightfoot (2002), ec. 19.1-16, con S1–S3.
$$u(y)\,\frac{\partial C_k}{\partial z} = D_k\,\frac{\partial^2 C_k}{\partial y^2} + s_k\, r(A,B,C), \qquad k \in \{A,B,C\}$$
con 0 < y < L, 0 < z < h. A = CO₂ libre, B = MEA libre, C = carbamato (= MEAH⁺). **Qué hace:** transporte por
convección en z, difusión en y y reacción. **Validez:** S1–S3, S8. Es parabólica en z: z hace el papel del tiempo.

### M02 — Estequiometría
**Fuente:** reacción global CO₂ + 2 MEA ⇌ MEACOO⁻ + MEAH⁺ (Luo 2015, ec. 3).
s_A = −1, s_B = −ν = −2, s_C = +1. Como C y MEAH⁺ tienen igual difusividad (S6), igual condición inicial y
condición de borde de flujo nulo, son idénticas en todo el dominio, y la electroneutralidad se cumple sin
resolver una ecuación adicional.

### M03 — Condiciones de borde e inicial
**Fuente:** Luo 2015, ecs. 41–42 (penetración); Danckwerts (1970), cap. 2.
- Interfase (y = 0), CO₂ (Robin): −D_A ∂A/∂y = k_g′ (P_b − H A). Si k_g′ → ∞ se recupera Dirichlet A = P_b/H.
- Interfase, especies no volátiles: ∂B/∂y = ∂C/∂y = 0.
- y = L: ∂C_k/∂y = 0 (pared impermeable en Nusselt; seno en flujo pistón con L = 8√(D_max τ)).
- Entrada (z = 0): C_k = C_k,b (líquido en equilibrio a su carga, M41).

**Validez:** S7 y gas bien mezclado. P_b es la presión media del gas (para Luo: LMPCO2 + LMP*CO2, decisión D1).

### M04 — Perfil de velocidad de Nusselt (pared mojada)
**Fuente:** Bird et al. (2002), §2.2 (película descendente laminar).
$$u(y) = u_s\left[1-\left(\frac{y}{\delta}\right)^2\right], \qquad u_s = \frac{\rho g \delta^2}{2\mu}, \qquad \delta = \left(\frac{3\mu\Gamma}{\rho^2 g}\right)^{1/3}$$
y se mide desde la interfase. **Validez:** S1. La cara y = δ es la pared (u = 0).

### M05 — Película a partir del tiempo de contacto
**Fuente:** M04 + definición τ = h/u_s. Dados h y τ: u_s = h/τ, δ = √(2 μ u_s/(ρ g)). Se usa porque los artículos
reportan k_l (y por M70b, τ) y no siempre Γ. **Validez:** la del k_l reportado.

### M06 — Chorro laminar como flujo pistón
**Fuente:** Danckwerts (1970), §5.2; Aboudheir et al. (2003), §3.
u(y) = u_s = 4 L_v/(π d²), τ = π d² h/(4 L_v), área = π d h. **Validez:** chorro sin capa límite interna
(Aboudheir reporta concordancia de la absorción física con penetración).

### M07 — Flujo interfacial local y medio
N(z) = −D_A ∂A/∂y|₀ ; N̄ = (1/h)∫₀ʰ N dz. Se integra como una ecuación extra dQ/dz = N(z), lo que da precisión de
BDF incluso con la singularidad N ~ z^(−1/2) en la entrada.

### M08 — Factor de mejora del modelo
E₂D = N̄ / [k_L (A_i − A_b)], con k_L el coeficiente físico del mismo aparato (M70 o el k_l reportado). Es exacto
dentro del modelo: no usa ninguna aproximación.

### M09 — Números adimensionales
Ha = √(k_app D_A)/k_L (Hatta, con k_app = k₂ B_b); E∞ (M74–M76); Pe_z = u_s h/D_A; Graetz⁻¹ = z D_A/(u_s δ²).

---

## 4. Propiedades, cinética y equilibrio

*Todas de Luo 2015 (ajustadas para 1 M y 5 M, 298–343 K, α 0–0,4), salvo indicación. Para Luo se usan H y D_CO₂
tabulados por punto. Para Aboudheir y Dugas se usan las correlaciones 5 M (7 m ≈ 30 % en peso ≈ 5 M).*

| Tag | Magnitud | Fuente | Comprobación |
|---|---|---|---|
| M20 | Densidad ρ(T, α) | Luo ecs. 15–16 | — |
| M21 | Viscosidad μ(T, α) | Luo ecs. 17–18 | 1,63 mPa s a 40 °C, α = 0 (correcto para MEA 30 %) |
| M22 | Henry H(T, α) (analogía N₂O) | Luo ecs. 19–20 (Hartono 2014) | 5 M: H/H_tabulado = 1,01 ± 0,03 (72 puntos) |
| M23 | μ del agua | Vogel [verificar fuente] | 0,89 mPa s a 25 °C |
| M24 | D_CO₂ en agua | Versteeg et al. 1996; Luo ec. 21 | — |
| M25 | D_CO₂ = D_w (μ_w/μ)^0,8 | Versteeg & van Swaaij 1988; Luo ec. 22 | D/D_tabulado = 1,00 ± 0,02 |
| M25b | (μ_w/μ) = (D_CO₂/D_w)^(1/0,8) | Inversión de M25 | Hace D_MEA coherente con el D_CO₂ de cada punto de Luo |
| M26 | D_MEA = exp(−13,275 − 2198,3/T − 0,07814 [MEA]) (μ_w/μ)^0,6 | Snijder et al. 1993; Luo ecs. 23–24 | D_MEA/D_CO₂ ≈ 0,5 |
| M30–M32 | Termolecular: k_app = (k_MEA[MEA] + k_H₂O[H₂O])[MEA] | Luo ecs. 30, 32, 33 | Subestima k_obs 5 M a α ≥ 0,3 (factor 2–3): **no se usa como caso base** |
| M33 | [H₂O] por balance con ρ | — | — |
| **M34** | **Cinética "soft": r = k₂(T) [MEA][CO₂], k₂ = 4,396×10⁶ e^(−3693/T) m³ mol⁻¹ s⁻¹ (5 M)** | Luo ecs. 27–28 | k₂·B_libre / k_obs = 0,87–0,94 por grupo de carga |
| **M35** | **Re-ajuste con la EDP 2D: k₂ = f · k₂,soft, f = 1,63 (ln f = 0,489 ± 0,067)** | Este trabajo (§7.2) | Activación adicional no significativa (−0,5 ± 0,45 kK) |
| M40 | P*(T, α) modelo "soft" | Luo ecs. 25–26 (VLE de Aronu 2011) | 15 Pa a 40 °C, α = 0,25 (Dugas: 15,7 Pa) |
| M41 | Seno: A_b = P*/H; B_b = M₀(1−2α); C_b = M₀ α | Luo ec. 29 + S5 | Válido para α ≲ 0,42 |
| M42 | K = C_b²/(A_b B_b²), calibrada en el seno | Este trabajo (consistencia termodinámica) | r = 0 en el seno; K = ∞ si α = 0 |
| **M43** | **r = f k₂ B [A − C²/(K B²)]** | M34 + M42 | Velocidad neta; se anula en el equilibrio local |

**Notas de lectura de Luo.**
1. En M22 y M40, el término exp(…) multiplica a α elevado a (b/T + c). Esta lectura reproduce los P* de Dugas.
2. La columna "k_H₂O[H₂O]" de su Tabla 1 es en realidad k_H₂O. Para reproducir k_obs sin carga hay que
   multiplicar por [H₂O]; se comprobó con los datos.

---

## 5. Método numérico

### M50 — Malla exponencial
y(ξ) = L (e^{βξ} − 1)/(e^{β} − 1), con caras en ξ_j = j/N. β se elige para que la primera celda sea
min(√(D_A/k_app)/10, √(D_A τ)/50): ~0,01 µm frente a δ ≈ 240 µm. En el estudio de convergencia **β se mantiene
fijo** y solo se duplica N, así que el mapeo es el mismo y el orden formal se conserva.

### M51 — Velocidad por celda
Promedio exacto de M04 en cada celda: ū_j = u_s[1 − (y_{j+½}³ − y_{j−½}³)/(3δ²Δ_j)] > 0, sin singularidad en la
pared (u = 0 solo en la cara y = δ).

### M52 — Gradiente interfacial de 2.º orden
A′(0) ≈ c₀A₀ + c₁A₁ + c₂A₂ (derivada de Lagrange con nodos 0, y₁, y₂ en malla no uniforme):
c₀ = −(1/y₁ + 1/y₂), c₁ = y₂/(y₁(y₂−y₁)), c₂ = −y₁/(y₂(y₂−y₁)).

### M53 — Concentración interfacial (Robin)
A₀ = [k_g′P_b + D_A(c₁A₁ + c₂A₂)] / (k_g′H − D_A c₀); N = k_g′(P_b − H A₀). En Dirichlet: A₀ = P_b/H.

### M54 — Semidiscretización (método de líneas)
ū_j dC_{k,j}/dz = [F_{k,j−½} − F_{k,j+½}]/Δ_j + s_k r_j, con F_{j+½} = −D_k (C_{j+1} − C_j)/(y_{j+1} − y_j).
Resultan 3N + 1 EDO rígidas en z (la rigidez ~ k_app ~ 10⁴–10⁵ s⁻¹ frente a 1/τ ~ 1–500 s⁻¹). Se integran con
**BDF de orden variable** (`scipy.integrate.solve_ivp`), Jacobiano por diferencias finitas con patrón disperso
en banda (±1 celda, 3 especies), rtol = 10⁻⁷, atol relativo 10⁻⁹ y primer paso 10⁻¹⁰ h por la singularidad en
z = 0.

### M60 — Balance global de CO₂ (control)
N̄ h = Σ_j ū_j Δ_j [(A_j − A_b) + (C_j − C_b)]|_{z=h}. Debe coincidir con M07 hasta la tolerancia de integración.

### Configuración (rúbrica 3.2)
N = 120 celdas en validación y 200 en verificación y perfiles. Criterio de suficiencia: con β fijo, el error de
Richardson con N = 120 es < 0,1 % en N̄ (Fig. V3), muy por debajo de la incertidumbre experimental (±5–10 %).

### Bitácora numérica (rúbrica 3.3)
1. **Jacobiano numérico con k ≥ 10⁶ s⁻¹:** aparecen avisos de desborde en la estimación del Jacobiano por
   diferencias finitas, pero la solución converge (E∞ con error 1,5×10⁻⁴). Para producción conviene un
   Jacobiano analítico (pendiente para el informe).
2. **B → 0 en la interfase con reacción reversible:** el término C²/(K B²) diverge. Se acota con
   B_min = 10⁻⁶ mol/m³. No se activó en los casos con α ≤ 0,42.
3. **Suplemento de Luo, Tabla 1 (1 M):** 35 de 55 filas son internamente inconsistentes (N ≠ K_G·LMPD hasta
   en un factor 18; lo verifiqué renderizando el .doc original). Se filtran (D5) y quedan 20 filas.
4. **Columna LMPCO2 de Luo:** es la fuerza impulsora (P − P*) y no la presión del gas. Lo detecté porque la
   EDP subpredecía 50 % a 65 °C y α = 0,4; corregido en D1.
5. **Tiempo de cálculo:** 0,1–0,3 s por punto (BDF + Jacobiano disperso). Las 72 corridas de Luo toman ~4 s en
   2 núcleos y el re-ajuste ~1 min.

---

## 6. Verificación (antes de tocar datos)

| Prueba | Referencia | Resultado |
|---|---|---|
| V1a Absorción física, flujo pistón | Higbie (M70) | error −2,9×10⁻⁵ |
| V1b 1.er orden, k₁ = 0,1–10⁶ s⁻¹ (Ha 0,2–600) | Danckwerts exacta (M72) | error −3×10⁻⁵ a −7,8×10⁻⁴ |
| V1c 2.º orden, k₂ = 10⁵, B_b = 50 | E∞ exacto de penetración (M76) | error −1,5×10⁻⁴ |
| V1d Nusselt, contacto largo | Sh∞ = 3,41 (M71) | 3,4142 |
| Balance M60 | — | ≤ 10⁻¹⁰ en todas las corridas |
| V3 Convergencia (Ha = E∞ = 100) | Richardson | **orden 1,99–2,00** (pistón y Nusselt) |

Figuras: `fig_V1_limites.png`, `fig_V2_E_vs_Ha.png`, `fig_V3_convergencia.png`. Datos: `verif_*.csv`.

---

## 7. Validación con datos experimentales

### 7.1 Decisiones de interpretación (D1–D5, `mcft/data.py`)
- **D1:** en Luo, LMPCO2 = fuerza impulsora; P_b = LMPCO2 + LMP*CO2.
- **D2:** k_g′ = k_g/(RT).
- **D3:** τ = 4D/(π k_l²), a partir del k_l físico tabulado (M70b).
- **D4:** altura de la WWC de Luo h = 0,10 m (*supuesto*; Luo et al. 2012 [verificar]). La sensibilidad es
  nula: AAD 13,18 / 13,17 / 13,17 % para h = 0,05 / 0,10 / 0,20 m, con δ = 170 / 240 / 340 µm.
- **D5:** filtro de consistencia interna del suplemento (ver bitácora).

### 7.2 Luo 2015 — reproducción, conciliación y re-ajuste (Fig. D1)

| Método (5 M, 72 puntos) | AAD | Sesgo |
|---|---|---|
| (a) Fórmula de pseudo-1.er orden (Luo ec. 9) + k₂ de Luo = **reproducción del artículo** | 8,6 % | −3,3 % |
| (b) EDP 2D (Nusselt) + k₂ de Luo | 18,1 % | −15,2 % |
| (b′) Penetración (modelo de Luo §5) + k₂ de Luo | 18,1 % | −15,1 % |
| DeCoursey (E∞ película) + k₂ de Luo | 21,0 % | −17,7 % |
| (c) EDP 2D + k₂ re-ajustado (×1,63) | 13,2 % | 0,0 % |

**Conciliación.** Luo extrajo k_obs suponiendo pseudo-1.er orden (E = Ha). Con fuerzas impulsoras de 10–15 kPa,
Ha/E∞ (penetración) llega a 0,5–1,4, y la EDP completa muestra que la MEA interfacial cae a 16–50 % de B_b
(con ~1 kPa no hay agotamiento: 0,95–0,98 B_b). La fórmula
cerrada atribuye esa caída del flujo a una cinética más lenta, así que el k₂ publicado es aparente. Luo
advierte el efecto (su Fig. 16), pero lo considera despreciable bajo 15 kPa. Nuestro resultado coincide
con la teoría clásica (van Krevelen–Hoftijzer y DeCoursey, Fig. V2) y no con esa afirmación.

**Nusselt vs. penetración.** La diferencia máxima es 4,7×10⁻⁴: con penetración de 1–30 µm frente a δ ≈ 240 µm,
el perfil parabólico es indistinguible de u_s. Esto valida la hipótesis de Luo para su WWC. La geometría 2D
completa importa solo con contacto largo o reacción lenta (Fig. V1 derecha, régimen de Graetz).

### 7.3 Aboudheir 2002 — chorro laminar, validación independiente (Fig. D2)

| α ≤ 0,30 (40 puntos) | k₂ de Luo | k₂ re-ajustado |
|---|---|---|
| EDP 2D | 16,5 % (sesgo −16,5) | **9,3 % (sesgo +2,1)** |
| Pseudo-1.er orden | 5,5 % (−3,9) | 22,8 % (+22,7) |
| DeCoursey (E∞ película) | 24,3 % | 11,3 % |
| DeCoursey (E∞ penetración) | 18,5 % | 8,6 % |

**Lectura.** Funcionan los pares **consistentes**: cinética aparente con fórmula aparente, o cinética
intrínseca con EDP o DeCoursey bien formulado. Los pares cruzados fallan en ±20 %. Para un simulador
(occs) la recomendación es k₂ intrínseco + DeCoursey con E∞ de penetración. A α ≈ 0,47 todos los modelos
subpredicen 50 %: es el límite de S5.

### 7.4 Dugas & Rochelle 2011 — WWC 7 m (Fig. D4)
40–60 °C y α < 0,45: EDP 2D re-ajustada AAD 14 % (6 puntos). 80–100 °C: −35 % (extrapolación fuera de
298–343 K y con P* de 1–19 kPa, donde domina la reversibilidad). α ≈ 0,50: falla por S5. Dugas reporta ±10 % en
k_g′.

---

## 8. Extensiones (rúbrica 3.5)

### 8.1 Mapa de error de las fórmulas cerradas (Fig. X1)
Sobre Ha ∈ [1, 1000] × E∞ ∈ [3, 3000] (143 corridas): DeCoursey con E∞ de película subestima hasta 29–35 % en
la diagonal Ha ~ E∞; con E∞ de penetración (M75) el error es ≤ 5 % en todo el mapa. Los datos de Luo y
Aboudheir caen justo en esa diagonal.

### 8.2 Condiciones del remolcador (caso occs 500 kW; condiciones representativas = *supuesto*)
k_L = 4×10⁻⁵ m/s (Onda en el caso de 500 kW), MEA 5 M, k₂ re-ajustado:

| Zona | T, α, P_CO₂ | Ha | E∞ | Error pseudo-1.er orden | Error DeCoursey (película / penetración) |
|---|---|---|---|---|---|
| Tope | 40 °C, 0,22, 0,5 kPa | 310 | 7650 | +1,5 % | −0,5 / +0,1 % |
| Medio | 50 °C, 0,33, 2,5 kPa | 310 | 1280 | +10,5 % | −2,0 / +1,5 % |
| Fondo | 45 °C, 0,42, 5 kPa | 173 | 341 | **+29,7 %** | +1,1 / +8,3 % |

En el fondo rico, la hipótesis de pseudo-1.er orden sobreestima el flujo en 30 %. Como la altura
Z ∝ 1/(K_G a), la sección rica de la columna quedaría subdimensionada. DeCoursey queda dentro de ±8 %.

### 8.3 M90 — Calentamiento interfacial (respuesta a la observación 3)
**Fuente:** sólido semi-infinito con flujo de calor constante en la superficie (Carslaw & Jaeger 1959, §2.9)
[verificar], con q = N̄ (−ΔH_abs), ΔH = 85 kJ/mol (Kim & Svendsen 2007) [verificar valor a la carga],
k = 0,45 W m⁻¹ K⁻¹ y ρc_p = 3,7 MJ m⁻³ K⁻¹ (*supuestos*):
$$\Delta T_i(\tau) = \frac{2\,q}{\sqrt{k\rho c_p}}\sqrt{\frac{\tau}{\pi}}$$
**Validez:** reacción rápida (calor liberado en ≤ 1 µm, capa térmica √(α_th τ) ≈ 400 µm ≫, Le ≈ 100). Es una
cota superior porque supone que todo el calor queda en el líquido.
**Resultado:** ΔT_i ≤ 1,8 K (Luo), ≤ 2,4 K (Aboudheir) y ≤ 0,27 K (remolcador). Con E_a/R = 3693 K,
1 K ⇒ Δk₂/k₂ ≈ 3,8 % ⇒ ΔN/N ≈ 1,9 %. **El supuesto isotérmico de la película es válido.** El máximo de
temperatura del perfil de la columna (que mostraba el avance) es un efecto de escala de columna (calor
sensible del gas y del líquido a lo largo de z), no de la película. En la columna se trata usando
propiedades a la T local.

### 8.4 Pendiente para el informe (27 nov)
1. Ecuación de energía acoplada en (y, z), para confirmar numéricamente M90.
2. Especiación completa con bicarbonato (Kent–Eisenberg de occs, E67) para α > 0,42.
3. Jacobiano analítico.
4. Validación contra Dang & Rochelle (2003) y Puxty et al. (2010).
5. Tabla E-corrección para occs (V4).

---

## 9. Respuesta a las observaciones del profesor

1. **¿Hay datos?** Sí: 72 + 20 puntos de WWC (Luo 2015), 49 de chorro laminar (Aboudheir 2002) y 12 de WWC
   (Dugas 2011), transcritos con tabla y página en `mcft/data/FUENTES.md`.
2. **¿Modelo riguroso?** Sí: se resuelve la EDP 2D completa (agotamiento de MEA, reversibilidad, convección,
   resistencia del gas) y se compara con Hatta, pseudo-1.er orden, penetración y DeCoursey (§7–8). El error de
   las aproximaciones llega a 30 %.
3. **Isotérmico:** justificado cuantitativamente (M90, ≤ 2 % en el flujo).
4. **Más complejidad:** 2D con convección de Nusselt, tres especies acopladas, reacción reversible, condición
   de Robin y re-ajuste cinético con el modelo riguroso.

---

## 10. Mapa ecuación → código

| Tag | Archivo | Función |
|---|---|---|
| M01–M03, M07 | `mcft/solver.py` | `solve()` (`rhs`, `interface`) |
| M04, M51 | `mcft/solver.py` | `cell_velocity()` |
| M05 | `mcft/data.py` | `_nusselt_from_tau()` |
| M06 | `mcft/data.py` | `load_aboudheir()`, `aboudheir_case()` |
| M20–M26 | `mcft/model.py` | `density`, `viscosity`, `henry`, `viscosity_water`, `diff_co2_water`, `diff_co2`, `diff_mea`, `diff_ratio_from_dco2` |
| M30–M34 | `mcft/model.py` | `k_mea`, `k_h2o`, `k_app`, `water_conc`, `k2_soft` |
| M35 | `mcft/validate.py` | `k_mult_arrhenius()`, `fit_kinetics()` |
| M40–M43 | `mcft/model.py` | `p_star_soft`, `bulk_state`, `k_eq_from_bulk`, `rate` |
| M50 | `mcft/solver.py` | `stretched_grid()`, `beta_for_first_cell()` |
| M52–M54 | `mcft/solver.py` | `solve()` (pesos c₀–c₂, `rhs`) |
| M60 | `mcft/solver.py` | `solve()` → `Result.N_mean_balance` |
| M70–M78 | `mcft/limits.py` | `kl_higbie`, `tau_from_kl`, `flux_penetration_first_order`, `E_hatta`, `E_inf_*`, `E_decoursey`, `flux_two_resistances` |
| M80–M81 | `mcft/validate.py` | `aad()`, `bias()` |
| M90 | `scripts/perfiles_y_extensiones.py` | `dT_interface()` |

Scripts reproducibles: `scripts/verificacion.py` → `scripts/validacion.py` → `scripts/perfiles_y_extensiones.py`
(en ese orden). El notebook `MCFT_resultados.ipynb` los ejecuta y muestra las tablas y figuras.

---

## 11. Referencias (APA)

- Aboudheir, A. (2002). *Kinetics, modeling and simulation of carbon dioxide absorption into highly concentrated
  and loaded monoethanolamine solutions* [Tesis doctoral, University of Regina]. Apéndice F. [verificar título exacto]
- Aboudheir, A., Tontiwachwuthikul, P., Chakma, A., & Idem, R. (2003). Kinetics of the reactive absorption of
  carbon dioxide in high CO₂-loaded, concentrated aqueous monoethanolamine solutions. *Chemical Engineering
  Science, 58*, 5195–5210.
- Bird, R. B., Stewart, W. E., & Lightfoot, E. N. (2002). *Transport phenomena* (2.ª ed.). Wiley.
- Carslaw, H. S., & Jaeger, J. C. (1959). *Conduction of heat in solids* (2.ª ed.). Oxford. [verificar sección]
- Danckwerts, P. V. (1970). *Gas–liquid reactions*. McGraw-Hill.
- DeCoursey, W. J. (1974). Absorption with chemical reaction: development of a new relation for the Danckwerts
  model. *Chemical Engineering Science, 29*, 1867–1872. [verificar]
- Dugas, R. E., & Rochelle, G. T. (2011). CO₂ absorption rate into concentrated aqueous monoethanolamine and
  piperazine. *Journal of Chemical & Engineering Data, 56*, 2187–2195.
- Ganesan, et al. (2026). Experimental validation of kinetics and VLE of carbon dioxide absorption in aqueous
  MEA. [completar autores, revista y volumen; cita a Aboudheir 2003 y Luo 2015: sirve para la rúbrica 2.1]
- Higbie, R. (1935). The rate of absorption of a pure gas into a still liquid during short periods of exposure.
  *Transactions of the AIChE, 31*, 365–389.
- Kim, I., & Svendsen, H. F. (2007). Heat of absorption of carbon dioxide (CO₂) in monoethanolamine (MEA) and
  2-(aminoethyl)ethanolamine (AEEA) solutions. *Industrial & Engineering Chemistry Research, 46*, 5803–5809.
- Luo, X., Hartono, A., Hussain, S., & Svendsen, H. F. (2015). Mass transfer and kinetics of carbon dioxide
  absorption into loaded aqueous monoethanolamine solutions. *Chemical Engineering Science, 123*, 57–69.
- Pigford, R. L. (1941). *Counter-diffusion in a wetted wall column* [Tesis doctoral, University of Illinois].
  [verificar]
- Snijder, E. D., te Riele, M. J. M., Versteeg, G. F., & van Swaaij, W. P. M. (1993). Diffusion coefficients of
  several aqueous alkanolamine solutions. *Journal of Chemical & Engineering Data, 38*, 475–480.
- Versteeg, G. F., & van Swaaij, W. P. M. (1988). Solubility and diffusivity of acid gases (CO₂, N₂O) in aqueous
  alkanolamine solutions. *Journal of Chemical & Engineering Data, 33*, 29–34.
- Versteeg, G. F., van Dijck, L. A. J., & van Swaaij, W. P. M. (1996). On the kinetics between CO₂ and
  alkanolamines both in aqueous and non-aqueous solutions. An overview. *Chemical Engineering
  Communications, 144*, 113–158.
