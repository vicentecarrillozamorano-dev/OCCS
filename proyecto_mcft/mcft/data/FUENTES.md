# Fuentes de los datos experimentales (mcft/data/)

Todas las transcripciones las hizo Claude (Anthropic) el 18 nov 2026 desde los archivos de
`refs_litrev/mcft/`. Se revisaron contra el original **renderizado** cuando el texto extraído era dudoso.

| Archivo | Fuente (APA) | Tabla / página | Cómo se obtuvo | Incertidumbre declarada |
|---|---|---|---|---|
| `luo2015_wwc_1M.csv` | Luo, X., Hartono, A., Hussain, S., & Svendsen, H. F. (2015). *Chem. Eng. Sci., 123*, 57–69. Material suplementario. | Suplemento, Tabla 1 (WWC, MEA 1 M) | Conversión .doc → .docx (LibreOffice) y lectura de la tabla con python-docx. Valores multiplicados por los factores del encabezado (10⁵·k_l, 10²·k_g, …) | N: ±0,01 % (balance de gas); carga ±0,01; T ±0,1 °C (§3.1 del artículo) |
| `luo2015_wwc_5M.csv` | ídem | Suplemento, Tabla 2 (WWC, MEA 5 M) | ídem | ídem |
| `luo2015_sdc_5M.csv` | ídem | Suplemento, Tabla 3 (string of discs, 5 M) | ídem. **No se usa** (otro aparato y geometría) | ídem |
| `aboudheir2002_jet_5M.csv` | Aboudheir, A. (2002). Tesis doctoral, University of Regina [verificar título]. | Apéndice F: Tabla F.1 (corridas 1–36, pp. 340–341) y filas 5 M no repetidas de la Tabla F.2 (pp. 342–343) | OCR del escaneo (pdftotext) y transcripción manual, depurando duplicados del OCR (p. ej. "I.189E-05" → 1.189E-05) | No declarada en el apéndice. El artículo de 2003 cita la exactitud del chorro laminar [verificar] |
| `dugas2011_wwc_mea.csv` | Dugas, R. E., & Rochelle, G. T. (2011). *J. Chem. Eng. Data, 56*, 2187–2195. | Tabla 1 (MEA 7, 9, 11 y 13 m) | Transcripción manual del PDF. Se usa solo 7 m (≈ 30 % en peso ≈ 5 M) | Carga y P*: ±5 %; k_g′ y k_l°: ±10 %; T ±1 K |

## Notas de consistencia
- **Luo, columna LMPCO2:** es la fuerza impulsora logarítmica (P − P*) y no la presión parcial. Se verifica
  N = K_G·LMPCO2 en las 72 filas de 5 M (±0,3 %).
- **Luo, Tabla 1 (1 M):** 35 de 55 filas con carga > 0 no cumplen N = K_G·LMPCO2 (factor de hasta 18).
  El error está en el propio .doc (verificado visualmente). Se excluyen con el filtro D5 de `mcft/data.py`.
- **Aboudheir:** se usan h, L y d para obtener el tiempo de contacto τ = π d² h / (4L) y el área π d h
  (Danckwerts 1970). P_CO2 es CO₂ puro saturado con agua (≈ 74–92 kPa).
- **Fuera de uso:** Dang & Rochelle (2003) y Puxty et al. (2010) quedan para el informe. Ganesan et al. (2026)
  (celda agitada) sirve como referencia actualizada que cita a Aboudheir 2003 y Luo 2015 (rúbrica 2.1).
