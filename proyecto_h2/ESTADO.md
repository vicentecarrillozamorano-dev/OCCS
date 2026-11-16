# Estado — Frente 2: Proyecto Hidrógeno (IIQ3843)

*Actualizado: 16 nov 2026, sesión 0 (inicialización).*

## Fechas
- **CR2 (charla relámpago, 3 min): martes 17 nov.** ← prioridad 1
- Entrega final: 9 dic (formato y rúbrica: **pendiente**, no está en la carpeta).

## Hecho
- Rúbrica CR2 leída (ver `agents/agente_hidrogeno.md` §4).
- Resultados disponibles sin correr nada nuevo: `examples/results/tug_study.json` (remolcador proxy 478 kW).

## Insumos que faltan (los entrega el usuario)
- Láminas y/o retroalimentación de la **CR1** y cuál fue la **brecha** identificada (la cuña final debe responderla).
- Formato de la CR2 (¿láminas?, ¿cuántas?, ¿plantilla del curso?).
- Enunciado/rúbrica de la entrega final del 9 dic.
- Si hay datos reales de THEMS o se sigue con el proxy.

## Esqueleto propuesto de la CR2 (a validar)
| Tramo | Tiempo | Contenido | Apoyo visual |
|---|---|---|---|
| Cuña inicial + relevancia | 0:00–0:30 | Remolcadores: motores pequeños, operación diaria en puerto; el CO₂ capturado puede volver al puerto como materia prima con H₂ verde (e-metanol) | Diagrama propio del sistema: motor → quench → absorbedor/regenerador → compresión → tanque → descarga en puerto |
| Resultados parciales | 0:30–2:00 | (1) La altura manda: ~10 m de relleno para 90 % de captura en el proxy de 478 kW; (2) almacenamiento diario 0,75 t CO₂: refrigerado 0,7 m³ vs presurizado 1,1 m³ (81 kWh/t, sin planta de frío) vs gas 5,2 m³ | 1 gráfico de barras volumen/energía por modo; 1 cifra grande de altura |
| Barreras y plan al 9 dic | 2:00–3:00 | Barreras: altura de columna, datos reales del buque, licuefacción a bordo. Plan: curva altura–captura, modelo físico de licuefacción, caso con datos reales. Cuña final ligada a la brecha de la CR1 | Línea de tiempo con 3 hitos |

Todas las cifras: corrida `examples/tug_study.py` sobre caso **proxy** con perfil **placeholder** (decirlo).

## Pendiente
- [ ] Recibir insumos de la CR1 → escribir guion palabra a palabra (~420 palabras) y notas.
- [ ] Diagrama del sistema físico (elaboración propia).
- [ ] 2–3 láminas mínimas.
- [ ] Ensayo cronometrado.
