# Ecosistema de trabajo OCCS — plan integrado y flujo con agentes

*Creado el 16 nov 2026 (sesión de inicialización, proyecto Claude "OCCS - Maestro"). Documento vivo: lo actualiza solo el coordinador (ver §2).*

---

## 1. Qué es un "agente" aquí (sin complicarse)

Un agente **no es un programa que corre solo**: es una conversación de Claude que arranca leyendo
**un archivo de instrucciones** (`agents/agente_*.md`) y **un archivo de estado** (`ESTADO.md` del frente).
Trabajar "en paralelo" significa tener una conversación distinta por frente, cada una con su contexto limpio.

| Rol | Archivo de instrucciones | Estado (memoria entre sesiones) | Rama Git | Carpeta de entregables |
|---|---|---|---|---|
| **Coordinador / Maestro** (esta conversación o el proyecto "OCCS - Maestro") | este `README.md` | este `README.md` §6 | `main` (solo merges) | — |
| Agente Hidrógeno (Frente 2) | `agente_hidrogeno.md` | `proyecto_h2/ESTADO.md` | `proyecto-H2` | `proyecto_h2/` |
| Agente Modelación MCFT (Frente 3) | `agente_modelacion.md` | `proyecto_mcft/ESTADO.md` | `proyecto-MCFT` | `proyecto_mcft/` |
| Agente Magíster (Frente 1) | `agente_magister.md` | `proyecto_magister/ESTADO.md` | `main` | `proyecto_magister/` |

**Por qué 3 + 1 y no más:** cada frente tiene una rúbrica y un plazo distinto; más agentes (p. ej. uno "de
bibliografía" o "de revisión") fragmentarían el contexto sin ganar nada a esta escala. La revisión cruzada la hace
el coordinador al integrar.

**Nombres de carpetas:** se usan las que ya existen (`proyecto_h2/`, `proyecto_mcft/`) y se agrega
`proyecto_magister/`, en lugar de `entregables_*`, para no duplicar. Si prefieres `entregables_*`, renómbralas con
`git mv` una sola vez y actualiza esta tabla.

### Cómo abrir una sesión de agente (copiar y pegar)

> Eres el agente definido en `agents/agente_hidrogeno.md` del repositorio occs (carpeta conectada). Lee ese
> archivo, luego `proyecto_h2/ESTADO.md`, y dime en 5 líneas dónde quedamos y qué propones hacer hoy.
> Tarea de hoy: [...]

Al cerrar: *"Cierra la sesión según tu protocolo"* → el agente actualiza `ESTADO.md` y te da el mensaje de commit.

### ¿Chat o Cowork?

**Cowork, dentro del proyecto "OCCS - Maestro", con la carpeta OCCS conectada.** Una tarea de Cowork por frente
(una para H2, otra para MCFT). Solo Cowork lee y escribe tu carpeta, corre Python y usa el navegador integrado;
un chat normal del proyecto no ve tus archivos (úsalo solo para preguntas rápidas). Reutiliza la misma tarea
durante varios días; cuando se ponga larga o lenta, ciérrala con el protocolo y abre otra: el `ESTADO.md` hace de
puente.

**Búsqueda web:** está deshabilitada en la organización. Si eres administrador, actívala en Admin settings →
Capabilities. Mientras tanto los agentes buscan con el navegador integrado de la app, en tu PC.

### Dónde corre cada cosa

- **Cowork (como ahora):** Claude lee y escribe archivos de tu carpeta y ejecuta Python en la nube sobre copias.
  En esta sesión **no tiene shell en tu PC**, así que los `git` los ejecutas tú (te deja los comandos listos).
- **Claude Code en tu PC (opcional, recomendable para el solver MCFT):** corre `pytest`, `git` y Python
  directamente en el repo. Mismo archivo de agente: `claude` → "Lee agents/agente_modelacion.md …".

---

## 2. Git: ramas, carpetas y sincronización entre tus dos computadores

```
main ──────────●──────────────●────────────────●──── (simulador; Magíster)
                \              ↑ merge (dic)    ↑ merge (dic)
proyecto-H2      ●──●──●──●────┘                |
                  \                             |
proyecto-MCFT      ●──●──●──●──●──●─────────────┘   (solver 2D aislado en mcft/)
```

**Reglas**

1. `main` = simulador estable (lo que pasa `pytest -m "not slow"`). Nadie trabaja directo en `main` salvo el
   coordinador para merges y para `agents/`.
2. `proyecto-H2` y `proyecto-MCFT` salen de `main`. **No se tocan archivos de `src/occs/` desde las ramas de curso**
   salvo que el agente lo declare como "cambio candidato a integración" (ver contrato en cada agente).
3. El código MCFT vive en una carpeta propia `mcft/` (paquete independiente, solo numpy/scipy/matplotlib).
   Así el merge a `main` es trivial y no rompe tests.
4. Mensajes de commit con prefijo: `[H2]`, `[MCFT]`, `[MAG]`, `[AGENTS]`.
5. `agents/` se edita **solo en `main`** y se propaga con `git merge main` a las ramas.

**Rutina en cada computador (siempre igual)**

```bash
# al empezar
git fetch --all
git switch <rama-del-frente>
git pull
# al terminar
git add <archivos>            # nunca "git add ." con PDFs grandes sin revisar
git commit -m "[MCFT] ..."
git push
```

Nunca dejes trabajo sin `push` al cambiar de computador.

**Primera vez (hoy), en el PC donde está la carpeta:**

```bash
cd "D:/Vicente_2/UC 2/s10/magister/OCCS"
git switch main                       # hoy estás en proyecto-MCFT (mismo commit que main)
# agrega a .gitignore (ver §5) antes del primer add
git add agents/ proyecto_h2/ESTADO.md proyecto_mcft/ESTADO.md proyecto_magister/ESTADO.md .gitignore
git commit -m "[AGENTS] agentes, plan integrado y estados iniciales"
git push
git switch -c proyecto-H2 && git push -u origin proyecto-H2
git switch proyecto-MCFT && git merge main && git push
```

---

## 3. Ruta integrada: cómo cada frente alimenta al Magíster

La idea central: **los cursos no son desvíos, son dos verificaciones que el simulador hoy tiene pendientes.**

### Frente 3 (MCFT) → Magíster

| Producto MCFT | Dónde entra en occs | Qué decide para la tesis |
|---|---|---|
| Solver 2D de película descendente reactiva (`mcft/`) con E_2D exacto | Verificación **V4** de `validation/verification_matrix.md` ("kinetics and enhancement closure vs wetted-wall flux", hoy `todo`) | Si DeCoursey (E95) es aceptable en la envolvente del remolcador |
| Mapa E_2D / E_DeCoursey sobre (Ha, E∞) con los puntos tope–medio–fondo de la columna | Nueva ecuación en `transport/enhancement.py` (tabla de corrección opcional, nueva etiqueta E) si el error es sistemático | La altura Z ∝ 1/(K_G a): un sesgo de E es un sesgo directo de la altura |
| Extensión no isotérmica (ΔT en la interfase) | Justifica (o corrige) la película isotérmica de `absorber_rate` | Responde la observación del profesor y un supuesto de la tesis |
| Corrección de D_A con μ_agua(T) | Bug conocido en `absorber_rate._local` (D_A ~28 % alto a 40 °C) | Cambio de cifras de regresión → CHANGELOG |
| Datos de pared mojada / chorro laminar transcritos | `validation/data/` como dataset D11+ (medido) | Primera validación cinética contra medición |

### Frente 2 (Hidrógeno) → Magíster

| Producto H2 | Dónde entra en occs | Qué decide para la tesis |
|---|---|---|
| Caso de estudio acotado del remolcador (`cases/tug_*.json` con supuestos explícitos) | Caso de referencia de la tesis | Escenario base para todas las comparaciones |
| Barrido captura objetivo × altura máxima de columna | `profile.design()` con `max_height` (prioridad de la tesis) | Curva "altura vs captura": el argumento central del Magíster |
| Almacenamiento: refrigerado vs presurizado vs gas (E55–E58) + modelo físico de licuefacción | `storage.py` (hoy el modo refrigerado usa kWh/t de entrada, placeholder) | Volumen, masa y energía de la cadena de almacenamiento |
| Vínculo CCU: CO₂ descargado en puerto + H₂ verde → e-metanol | Capítulo de contexto / escenario de valor del CO₂ | Relevancia y economía del CO₂ capturado |

### Cronograma (semana crítica y después)

| Fecha | Frente 2 — H2 | Frente 3 — MCFT | Frente 1 — Magíster |
|---|---|---|---|
| **Lun 16 nov** | Guion CR2 (3 min) + diagrama propio + 1–2 láminas con resultados del `tug_study` | **Fase 0: sprint de datos** (2 h) → elegir opción A/B y artículo ancla; correo al profesor; empezar solver | Congelado |
| **Mar 17 nov** | **Charla relámpago CR2** | Solver + verificación con límites analíticos + convergencia de malla | — |
| **Mié 18 / Jue 19 nov** | — | **Presentación final MCFT, 15 + 5 min** (sorteo: lista el miércoles) | — |
| 20–27 nov | Definir alcance final; correr casos | Extensiones (no isotérmica, reversible), validación, **informe 27 nov 18:00** | — |
| 28 nov–9 dic | Estudio columna + almacenamiento; **entrega final 9 dic** | — | Integrar bug D_A, V4 |
| dic → | — | Merge `mcft/` → `main` | Integración, auditoría, intensificación |

---

## 4. Convenciones comunes (heredadas de `docs/PLAN_hacia_1.0.md` §4)

- Toda ecuación nueva en `src/occs` lleva etiqueta `E###` en `docs/theory.md`, con fuente, rango y test.
- Todo valor sin fuente se marca `PLACEHOLDER` (código) o *supuesto* (informes). Referencias no contrastadas con la fuente: **[verificar]**.
- Unidades explícitas en los JSON (`[478, "kW"]`).
- Ningún agente borra ni sobrescribe archivos existentes sin pedir permiso explícito.
- Figuras de presentaciones: "elaboración propia asistida por IA (Claude, Anthropic, 2026)".
- Respuestas en español, concisas.

## 5. Higiene del repositorio (sugerido, no aplicado)

Hoy **no están versionados**: `agents/`, `proyecto_h2/`, `proyecto_mcft/`, `refs_litrev/`. El repo es GPL y
`verification_matrix.md` dice que los PDF de literatura no se suben. Sugerencia para `.gitignore`:

```
refs_litrev/
proyecto_*/**/*.pdf
*.pptx
```

(las rúbricas y presentaciones quedan locales o en OneDrive; si quieres versionarlas, usa Git LFS). Otros
detalles: `pyproject.toml` dice `version = "0.6.0"` aunque el CHANGELOG va en 0.8.0; `base.pkl` en la raíz está
versionado y no está documentado.

## 6. Estado global (lo actualiza el coordinador)

- 16 nov: inicialización. Agentes creados.
- 16 nov (2): decisiones del usuario: H2 sigue con remolcador proxy + búsqueda de datos reales con fuente; la CR1
  fue de otro tema (solo referencia de estilo); MCFT sin artículo ancla ni datos de THEMS → **datos primero**
  (Fase 0 en `agente_modelacion.md`), con respaldo en datos ya en mano (Notz 2012, Tait 2016); presentación
  MCFT 15 + 5 min, miércoles o jueves al azar. Pendiente: rúbrica de la entrega final H2.
- 17 nov: **H2** — CR2 presentada (rama `proyecto-h2`, commit `9519094`). Caso de referencia: remolcador de San
  Antonio, 3 840 kW. Detalle en `proyecto_h2/ESTADO.md` de esa rama.
- 19 nov: **MCFT** — presentación final hecha.
- 27–28 nov: **MCFT cerrado** — informe LaTeX y notebook único entregados (rama `proyecto-MCFT`, commit
  `29112ca`). Resumen y entradas para la tesis en `proyecto_mcft/ESTADO.md`.
- 7 dic: revisión de estado de las ramas:
  - `proyecto-MCFT`: local = GitHub. ESTADO cerrado (7 dic).
  - `proyecto-h2`: local = GitHub (`9519094`, 17 nov). Sin avances desde la CR2. **Entrega final: 9 dic**; la
    rúbrica la recibe directamente la tarea de la entrega final (no se versiona). Pendiente: actualizar
    `agents/agente_hidrogeno.md` §5 (caso base San Antonio, no el proxy de 478 kW).
  - `main`: **atrasada respecto de GitHub** (falta el merge del PR #1, `.gitignore`; hacer `git pull`).
    `proyecto_magister/ESTADO.md` sigue en el 16 nov: descongelar el frente y registrar las entradas de MCFT
    (k₂ × 1,63, DeCoursey con E∞ de penetración, +30 % de pseudo-1.er orden en el fondo de la columna).
- 7 dic (2): **`main` unificada.** Se unió `proyecto-h2` (historias no relacionadas: la rama se había recreado
  el 16 nov) y luego `proyecto-MCFT`. La entrega final de H2 (9 dic) se hace desde `main`, fijada con un tag.
  `proyecto_magister/ESTADO.md` sigue pendiente de actualizar.
