# Estado — Frente 3: Proyecto MCFT (IIQ3003)

*Actualizado: 16 nov 2026, sesión 0 (inicialización).*

## Fechas
- **Presentación final (sección 3 del informe): miércoles 18 o jueves 19 nov (sorteo), 15 min + 5 de preguntas.**
  Estar listo el miércoles.
- **Informe final + respaldos digitales en Canvas: viernes 27 nov, 18:00.**

## Hecho
- Avance (30 sep/1 oct): película 1-D estacionaria, 24 láminas (`Presentación_Proyecto_individual_VCZ_OCCS.pdf`).
- Observaciones del profesor recibidas (`observaciones_E1_profesor.txt`).

## Brechas detectadas en la sesión 0
1. **La rúbrica pide EDP en ≥ 2 dimensiones** y el modelo presentado es 1-D (EDO en ξ). Solo la penetración (x, t)
   era 2 variables independientes.
2. **La rúbrica pide un artículo científico ancla con datos experimentales**, escogido con el profesor. Hoy no hay
   uno definido ni datos en mano (la fuente esperada no responde).
3. El solver aún no existe.

## Decisión del usuario (16 nov)
El profesor aprobó el tema, pero no hay artículo ancla aceptado y no hay datos de THEMS. **Datos primero:** la
reformulación se ajusta a lo que tenga datos de validación (`agents/agente_modelacion.md` §5, Fase 0).

## Hallazgo de la sesión 0: datos ya en mano en `refs_litrev/`
- **Notz et al. 2012** (*IJGGC* 6, 84–112): perfiles axiales del absorbedor (p_CO₂ y T, Figs. 6–7) para los
  experimentos de referencia; el texto dice que el set numérico completo está en material suplementario y en la
  tesis de Notz (2010).
- **Tait et al. 2016** (*IJGGC* 48): evolución medida del perfil de T del absorbedor en arranque, parada y
  desacople (Figs. 7, 9, 11); "full dynamic data" en material suplementario (Appendix A).
- **Faramarzi et al. 2017** (TCM, 3,5–4 % CO₂): tablas de proceso en apéndices (Tabla 12, App. C).
→ Respaldan la **opción A** (columna rellena dinámica en (z, t)) si los datos de pared mojada de la opción B no se
consiguen hoy.

## Decisiones pendientes
- [ ] Fase 0 (≤ 2 h): verificar acceso a datos tabulados de B (Luo 2015, Dugas 2009/2011, Puxty 2010) y
      descargar suplementos de Notz 2012 y Tait 2016 → `proyecto_mcft/refs/`.
- [ ] Elegir A o B y el artículo ancla.
- [ ] Correo breve al profesor para validar el artículo ancla (y, si es A, que (z, t) cumple "2 dimensiones").

## Bitácora numérica
(vacía)
