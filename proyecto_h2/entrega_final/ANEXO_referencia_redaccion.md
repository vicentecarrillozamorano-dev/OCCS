# Anexo de referencia para redactar (complementa PAUTA_redaccion.md)

*8 dic 2026, agente Hidrógeno (Claude). Es material de consulta, no texto para copiar: nomenclatura, ecuaciones
tal como están en `docs/theory.md` (documentación de occs, F. Huerta) y en `docs/parche_H2.md`, valores del caso y
cómo se resuelve cada bloque. Uso de IA: "estructura del texto / otro uso"; se declara junto con la pauta.*

---

## A. Nomenclatura sugerida (la misma en el PFD, en modelo.md y en métodos)

| Símbolo | Significado | Unidad |
|---|---|---|
| z | altura desde el fondo del relleno | m |
| Z | altura de relleno | m |
| H | altura total del absorbedor (relleno + holguras, E150) | m |
| D, A_c | diámetro y área transversal de la columna | m, m² |
| j | índice de celda (1 … n, n = 14 en el caso) | – |
| n^G_i, n^L_i | flujo molar de la especie i en el gas / líquido | mol/s |
| G, L | flujo de gas / de solvente | mol/s, kg/s |
| y_i, x_i | fracción molar en el gas / en el líquido | – |
| p_CO₂, p*_CO₂ | presión parcial del CO₂ en el gas / de equilibrio sobre el líquido | Pa |
| α | carga del solvente (mol CO₂ / mol MEA) | – |
| T_G, T_L | temperatura del gas / del líquido | K |
| N_CO₂, N_H₂O | flujo interfacial | mol m⁻² s⁻¹ |
| a_e | área interfacial efectiva por volumen | m²/m³ |
| k_G, k_L | coeficientes de película (gas, líquido) | mol m⁻² s⁻¹ Pa⁻¹; m/s |
| K_G | coeficiente global (lado gas) | mol m⁻² s⁻¹ Pa⁻¹ |
| H_CO₂ | constante de Henry del CO₂ en la solución | Pa m³/mol |
| k₂ | constante cinética CO₂–MEA | m³ mol⁻¹ s⁻¹ |
| C_B (= C_MEA,libre), C_A,i | MEA libre en el seno del líquido; CO₂ disuelto en la interfase | mol/m³ |
| D_A, D_B | difusividad del CO₂ y de la MEA en el líquido | m²/s |
| Ha, E, E∞ | número de Hatta, factor de mejora, techo instantáneo | – |
| ν | coeficiente estequiométrico (2 para carbamato) | – |
| ΔH_abs, ΔH_vap | calor de absorción del CO₂; de vaporización del agua | J/mol |
| h_T | coeficiente de transferencia de calor gas–líquido | W m⁻² K⁻¹ |
| Q_reb, Q_wh | calor del rehervidor; calor residual aprovechado del escape | W |
| W_sopl, W_comp | potencia del soplador; del compresor de CO₂ | W |
| ΔP | caída de presión (quench, ductos, relleno) | Pa |
| λ | razón de exceso de aire del motor (¡no confundir con el λ de la homotopía E100!) | – |
| η_net | reducción neta de CO₂ (E43, E112) | – |

Sugerencia: en métodos, llama **s** (o θ) al parámetro de la homotopía para no repetir la λ del motor.

---

## B. Ecuaciones del absorbedor (`docs/theory.md` §4.12–4.13)

Conservación, celda j (contracorriente: el gas sube de j−1 a j y el líquido baja de j+1 a j):

- **E90** (gas, especie i): `n^G_i,j − n^G_i,j−1 + N_i,j a_e A_c dz = 0`
- **E91** (líquido, especie i): `n^L_i,j − n^L_i,j+1 − N_i,j a_e A_c dz = 0`
- **E98** (energía del gas): `G c_p,G (T_G,j − T_G,j−1) + h_T a_e A_c dz (T_G,j − T_L,j) = 0`
- **E99** (energía del líquido): `L c_p,L (T_L,j − T_L,j+1) = a_e A_c dz [h_T (T_G − T_L) + N_CO₂ ΔH_abs + N_H₂O ΔH_vap]`

Flujos (constitutivas):

- **E96:** `1/K_G = 1/k_G + H_CO₂/(E k_L)`;  `N_CO₂ = K_G (p_CO₂ − p*_CO₂)`
- **E97:** `N_H₂O = k_G,H₂O (p_H₂O − x_H₂O p_sat,H₂O(T_L))`
- **E92:** `Ha = √(k₂ C_B D_A) / k_L`
- **E93 (original):** `E∞ = 1 + D_B C_B / (ν D_A C_A,i)`
- **P2 (parche):** `E∞,pen = √(D_A/D_B) + (C_B/(ν C_A,i)) √(D_B/D_A)`
- **E95 / P3:** `E = −Ha²/(2(E∞−1)) + √(Ha⁴/(4(E∞−1)²) + E∞ Ha²/(E∞−1) + 1)`  (DeCoursey 1974)
- **E66 (original):** `log₁₀ k₂ = 10,99 − 2152/T`  [m³ kmol⁻¹ s⁻¹] (Hikita et al., 1977)
- **P1 (parche):** `k₂ = 1,63 · 4,396×10⁶ · exp(−3693/T)`  [m³ mol⁻¹ s⁻¹] (Luo et al., 2015 + ajuste MCFT)
- **E64:** Henry por la analogía N₂O; **E65:** D_CO₂ (Versteeg y van Swaaij, 1988)
- **E85–E89:** Onda (1968) para a_w, k_L, k_G; Chilton–Colburn para h_T; Fuller para D_G
- **E101:** p*_CO₂, ΔH_abs, x_H₂O y C_B tabulados en (α, T) desde la especiación y el VLE calibrado (E67)

**Condiciones de borde (caso San Antonio):**
- Fondo (z = 0): entra el gas del quench a 40 °C (`conditioning.T_quench_out`), saturado en agua, con la
  composición del escape (E4).
- Tope (z = Z): entra el solvente pobre, MEA 30 % en peso, a 40 °C (`StripperSpec.T_lean_in`), con la carga
  pobre que fija el regenerador (E70). En la columna de diseño: α_pobre ≈ 0,23 (tope) → α_rico = 0,39 (fondo);
  T_L entre 46 y 68 °C (protuberancia de temperatura). Fuente: `caso_nuevo_parche.json`, `diagnostics`.

## C. Resto de la planta (para el PFD y la tabla de bloques de modelo.md)

| Bloque | Ecuaciones | Valores del caso para el PFD |
|---|---|---|
| Motor y escape | E1 `ṁ_fuel = SFOC·P`; E2 `ṁ_CO₂ = C_F ṁ_fuel` (C_F = 3,206 para MGO); E3–E4 estequiometría con exceso de aire λ | 3 840 kW; λ variable o constante (dos casos) |
| Quench | E21 balance de agua; E22 energía; E23 Watson | T_salida 40 °C; ΔP 500 Pa |
| Soplador (momentum) | E24 `W = V̇ ΔP / η` | ΔP: quench 500 + ductos 300 + pulido 400 Pa + relleno; máximo admisible 30 mbar; η = 0,6 |
| Hidráulica del relleno | E17–E18: inundación y ΔP fijan D | 75 % de inundación de diseño; D = 1,56 m |
| Regenerador | E70 carga pobre por equilibrio en el rehervidor; E71 intercambiador rico/pobre; E72 vapor de arrastre; **E73 `Q_reb = ṁ_L c_p ΔT + n_CO₂ ΔH_abs + n_H₂O ΔH_vap + …`**; E74 `q = Q_reb/ṁ_CO₂` (GJ/t); E75 condensador; E76 enfriador del solvente pobre | 1,9 bar, rehervidor 120 °C, condensador 40 °C, acercamiento 10 K (valores por defecto de occs) |
| Energía del buque | E42 CO₂ del combustible extra; **E43 `η_net = (ṁ_cap − ṁ_par)/ṁ_base`**; E46 crédito de calor residual (economizador ≥ 170 °C) | 83 % del calor del rehervidor viene del escape (70 % de diseño) |
| Almacenamiento | E50–E58: potencia específica, volumen del tanque, compresión con interenfriamiento (E56), saturación del CO₂ (E55) | presurizado ≈ 60 bar o refrigerado 7 bar; descarga diaria |
| Perfil anual | E110 diseño; E111 fuera de diseño (bypass, turndown 2,5); **E112 totales como suma de masas** | 7 modos, 3 190 h/año |
| Altura total | E150 `H = Z + h_sumidero + n_lechos h_dist + h_lavado + h_tope` | holguras 3,7–5,5 m (PLACEHOLDER) |

## D. Cómo se resuelve cada bloque (R6: "explica brevemente cómo se resuelve cada ecuación")

| Bloque | Tipo de problema | Método en occs |
|---|---|---|
| Motor, escape, quench | algebraico explícito por punto de carga | evaluación directa (E1–E4, E21–E23) |
| Diámetro | algebraico no lineal en D (E18 es implícita en D) | se resuelve E18 para D a la carga de diseño (revisar el detalle en `docs/theory.md` §4.4) |
| Absorbedor (E90–E99) | sistema no lineal de 6n ecuaciones acopladas (n = 14) | volúmenes finitos; Newton amortiguado con Jacobiano por diferencias finitas coloreado (18 evaluaciones por Jacobiano) y búsqueda lineal; homotopía E100 en 5 pasos; respaldo de mínimos cuadrados con región de confianza |
| Propiedades del líquido | especiación (sistema de equilibrios químicos) | precalculada en una tabla (α, T) e interpolada con spline bicúbico (E101) |
| Carga pobre (E70) | punto fijo (x_H₂O depende de α) | iteración de punto fijo amortiguada |
| Diseño (E110) | encontrar Z tal que captura(Z) = objetivo | `brentq` con xtol = 1 mm; cada evaluación resuelve el absorbedor completo |
| Fuera de diseño (E111) | encontrar el caudal de solvente por punto de carga | se resuelve captura(L) = objetivo en cada modo; luego se aplican el turndown y el bypass |
| Totales anuales (E112) | suma ponderada por horas | suma de masas (no promedio de porcentajes) |
| Pregunta invertida (tuyo) | captura para una altura dada | barrido de diseños + interpolación monótona PCHIP; verificada con corridas directas |

📄 Para confirmar los detalles: `docs/theory.md` §4.13 ("The solver, rewritten in 0.5"), §4.15 y §6.4;
`docs/mapa_occs_es.md`.

## E. Cosas que conviene decir explícitamente (y que la pauta no detalla)

1. **El origen del parche es tu proyecto MCFT, de otro curso.** Dilo en el README (R2) y en modelo.md: el k₂ y la
   elección de E∞ salen de tu informe MCFT (citarlo), que aquí se usan como **datos de entrada**; no se vuelve a
   entregar ese trabajo.
2. **Sin el parche, occs no cambia** (395 tests originales pasan) y el parche se activa con un argumento opcional.
   Esto responde "si hubo que cambiar el método existente" (R6): no hubo que cambiarlo.
3. **Por qué la reducción neta no cambia aunque la columna se acorte:** la captura de diseño es la misma; lo que
   cambia es cuánta columna se necesita para lograrla. El beneficio neto lo fijan el calor del rehervidor y el
   combustible extra (E43, E73), que no dependen de la cinética.
4. **Métrica de rendimiento del sistema (R9):** toneladas de CO₂ evitadas al año para la altura que cabe a bordo
   (T4); como apoyo, la masa del absorbedor (T1).
5. **Declaración, punto b) "cómo usó la información de la IA":** por ejemplo, la pauta se usó como lista de
   verificación del contenido; los resultados del script se revisaron contra la física (régimen, balances).
6. **Encabezado de la declaración:** nombre, número de proyecto ("P___", pregúntalo si no lo sabes), fecha y firma.

## F. Material que puedes leer desde el iPad

- **Dentro del zip** (la app Archivos lo descomprime con un toque): `docs/parche_H2.md`,
  `proyecto_h2/resultados/tablas_caso_nuevo.md`, las tres figuras, `PAUTA_redaccion.md`, este anexo.
- **En GitHub (navegador, rama main):** `docs/theory.md`, `docs/mapa_occs_es.md`, `proyecto_h2/datos/FUENTES.md`,
  `proyecto_h2/CR2/alcance_y_brecha.md`, `proyecto_mcft/MODELO_MCFT.md`, `cases/tug_h2_sanantonio.json`.
- **En OneDrive:** los PDF de las referencias (para el formato APA y verificar cifras).
