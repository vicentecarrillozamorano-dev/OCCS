# Entrega final proyecto individual: Captura de carbono a bordo (OCCS) de un remolcador en San Antonio. Vicente Carrillo Zamorano

El presente repositorio trabaja sobre el simulador de captura de carbono a bordo (OCCS) desarrollado por el profesor Felipe Huerta. Su última versión es la 0.8, y sobre ella se realizaron casos de estudio y algunas modificaciones. Este documento tiene como objetivo realizar una descripción general del programa, separando el alcance del proyecto y el aporte personal del software original, además de mostrar los principales resultados y casos estudiados.

# Resumen

El proyecto presente utiliza el simulador de captura de carbono OCCS para el cálculo y dimensionamiento de la altura de la columna de absorción requerida. Se utilizó como caso de estudio un remolcador operativo en el puerto de San Antonio, para lo cual se cruzaron múltiples fuentes de datos para obtener un perfil de trabajo estimado. Tras un dimensionamiento inicial, en el que la altura requerida fue demasiado alta (~15 metros), se estudia la cinética de la columna, y se implementa un parche para 2 de los parámetros relevantes: $k_2$ y $E_{\infty}$. Con el cambio implementado, se redujo la altura requerida a aproximadamente 10 metros, una mejora notable pero sigue siendo demasiado alta. El trabajo futuro propone la validación con plantas piloto, para recalcular los parámetros cinéticos de manera precisa, junto a la cuantificación de ciertos supuestos utilizados (sloshing, destino del CO2, impacto sobre estabilidad).

La escritura de código fue realizada con la asistencia de inteligencia artificial, en particular la de Claude, modelo Opus 5.5. La redacción de los documentos README y modelo.md fue realizada personalmente, con asistencia solo en *proofreading.*

# Autoría y aporte personal

El proyecto busca utilizar el programa OCCS, desarrollado por el profesor, y aplicarlo a un caso de estudio real, proponiendo mejoras en donde se vea prudente. Debido a esto, es particularmente importante separar el trabajo propio de aquel realizado por el profesor.

Así, se clarifica que el simulador completo, los casos de estudio base (barco proxy), la documentación original encontrada en `docs` y los resultados originales son de total autoría del profesor.

Por otro lado, el aporte personal se detalla a continuación:

1. Búsqueda de datos de caso de estudio aplicado, remolcador operativo en el puerto de San Antonio
2. Aplicación del simulador al caso de estudio, más discusión respecto a su factibilidad y dónde se puede mejorar
3. Modificación del factor de mejora para mayor precisión de la columna de absorción (ver sección Trabajo paralelo - MCFT). Se implementa como un parche a OCCS
4. Análisis final y discusión de resultados del parche versus OCCS original.

# Contexto

En el marco del objetivo global de la reducción de las emisiones de carbono, destacan las posibilidades de lograrlo mediante el uso de combustibles no fósiles, o en su defecto, el tratamiento del gas de escape generado.

El trabajo mostrado acá, busca modelar la captura de carbono a bordo de una embarcación, especialmente considerando casos de estudio y perfiles de carga de barcos chilenos. Específicamente, busca revisar el caso de un barco remolcador, por poseer un particular perfil de carga y condiciones de operación que parecieran incentivar la captura de carbono (mucho tiempo en ralentí, a baja eficiencia lo cual implica una peor combustión, y la posibilidad de descarga diaria en puerto). Además, las emisiones de un remolcador no son despreciables, un remolcador estándar en el puerto de San Antonio emite entre 2240-2590 toneladas de CO2 por año (estimación propia según perfiles de carga estudiados).

Sin embargo, posee una clara desventaja: el espacio. Los remolcadores disponen de un espacio muy limitado para colocar una planta de captura, lo cual dificulta su implementación. En particular, supone un gran desafío la altura necesaria de la columna de absorción, principal equipo encargado de la captura de CO2.

# Caso de estudio

De esta manera, se busca utilizar el simulador para evaluar la implementación de OCCS en un remolcador chileno, para lo cual se realizaron diversas búsquedas de literatura para encontrar datos que se asemejen a los reales.

Debido a la falta de información disponible de la flota actual, cuyos datos completos no estuvieron disponibles, fue necesario cruzar diferentes estudios y fuentes para obtener un perfil de trabajo similar al de un remolcador operativo. La principal referencia para asuntos de tamaño y potencia fue el remolcador Riñihue, que opera desde 2015 en la bahía de San Antonio. Sin embargo, no se logró encontrar datos para sus emisiones, horas activas, perfil de carga del motor, entre otros aspectos cruciales para la modelación de la captura.

Para estos datos faltantes, se tuvo que completar con supuestos de otros estudios marítimos, aunque estos no fueran necesariamente realizados en Chile. Con este cruce de información, se llegó a un perfil completo, pero sigue siendo una idealización de la realidad del Riñihue, por lo que se debe tener eso en mente antes de concluir.

La tabla a continuación resume los datos encontrados para modelar el remolcador de San Antonio, junto con su fuente (tabla exportada con asistencia de IA, fuentes completas disponibles en el documento `proyecto_h2/datos/FUENTES.md`):

| Parámetro          | Valor                                         | Fuente                                                    |
| ------------------- | --------------------------------------------- | --------------------------------------------------------- |
| Potencia instalada  | 3 840 kW (5 148 HP)                           | Mundo Marítimo (Ultratug, remolcadores Riñihue/Neltume) |
| Eslora              | 28,8 m                                        | ídem                                                     |
| Perfil de carga     | 7 modos, 60 % del tiempo en ralentí          | Menon y Chan (2022)                                       |
| Horas de operación | 3 190 h/año                                  | Kose (2026)                                               |
| Mapa del motor      | MAN D2676 escalado (supuesto)                 | caso de occs                                              |
| Exceso de aire λ   | variable / constante (encierran el CAT 3516C) | hoja de datos CAT + cálculo propio                       |
| Combustible         | MGO                                           | –                                                        |
| Almacenamiento      | CO₂ líquido a ≈ 60 bar, descarga diaria    | occs (E50–E58)                                           |

Con estos datos, se busca dimensionar la altura de la columna de absorción requerida para alcanzar cierto nivel de captura de CO2, así como calcular la reducción neta de las emisiones de CO2.

Se indica la reducción neta, pues para la captura del mismo se requiere de un consumo energético adicional (requerida por equipos auxiliares como sopladores, rehervidores o condensadores)

Dentro del repositorio, estos datos encontrados se almacenan como caso de estudio, en la siguiente ubicación: `cases/tug_h2_sanantonio.json` y `cases/tug_h2_sanantonio_lambda_const.json`.

# Trabajo paralelo - MCFT

Como parte del proyecto de otro curso, Modelación Computacional de Fenómenos de Transporte, se estudió en mayor detalle la absorción reactiva de MEA-CO2, para evaluar la aceleración de la absorción gracias al consumo de CO2 y subsecuente aumento de la fuerza motriz.

Sus resultados, figuras e informe respectivo se pueden encontrar en este mismo repositorio, en `proyecto_mcft`. Allí se encuentra el estudio completo, incluyendo el desarrollo de un modelo 2D de la película CO2-MEA y la comparación de la cinética de diferentes modelos.

Para el alcance de esta entrega, se integra su resultado como una modificación del parámetro de factor de mejora $E_{\infty}$ y  $k_2$, consecuencia de la absorción reactiva. $k_2$ incrementa su valor entre 3,2 y 4,1 veces respecto al usado previamente por OCCS, mientras que el nuevo valor de $E_{\infty}$ proviene de otro modelo (penetración de Danckwerts), considerado más preciso.

Esta modificación afecta al cálculo de la altura de la columna, por lo que se consideró pertinente su inclusión dentro de las modificaciones al código original.

# Modelo

Existe una gran cantidad de tecnologías y opciones para realizar la captura de CO2. Dentro de estas, OCCS utiliza una planta de captura basada en la absorción con monoetanolamina (MEA), por su alto nivel de desarrollo tecnológico (TRL 9 en tierra) y costo comparativo menor (International Chamber of Shipping, 2026).

La planta completa utiliza los siguientes equipos:

1. Economizador
2. Enfriador por contacto directo (DCC/Quench)
3. Soplador
4. Columna de absorción de relleno aleatorio
5. Intercambiadores de calor
6. Bombas de solvente
7. Columna de regeneración de MEA, con rehervidor y condensador
8. Compresor
9. Tanque de almacenamiento

En el documento `modelo.md` se encuentra el detalle de la planta, con un diagrama de flujo de proceso respectivo y explicaciones de cada bloque, junto con la referencia a la documentación original respecto a las ecuaciones del programa (`docs/theory.md`).

Es importante mencionar que, dentro de estos equipos, el proyecto dedica más esfuerzos al estudio de la columna de absorción, razón por la cual existe un mayor nivel de detalle en la descripción de este en `modelo.md`, a la vez que las modificaciones y parches son aplicadas a ese equipo.

# Métodos numéricos utilizados

Para la resolución/simulación de la planta, el simulador OCCS provisto por el profesor Felipe Huerta en su versión 0.8, cuenta con toda la documentación respectiva de las ecuaciones utilizadas por el programa, incluyendo los métodos numéricos para resolverlas.

De esta manera, dentro del alcance de este proyecto, **no** se modificaron los métodos numéricos. Las modificaciones, parches y casos de estudio fueron implementados en un módulo nuevo para preservar la modularidad del programa, y separar los avances personales (ver Resultados), y no requirieron de una nueva implementación numérica.

Dicho esto, a continuación se presenta la explicación de los métodos de acuerdo a lo dictado por la documentación original (Huerta, 2026):

| Bloque                   | Método                                                                                                                            |
| ------------------------ | ---------------------------------------------------------------------------------------------------------------------------------- |
| Motor, escape, quench    | algebraico explícito por punto de carga (E1–E4, E21–E23)                                                                        |
| Diámetro del absorbedor | hidráulica: inundación y ΔP (E16–E18)                                                                                          |
| Absorbedor               | volúmenes finitos (14 celdas), 6 incógnitas por celda; homotopía en 5 pasos (E100) + Newton amortiguado con Jacobiano coloreado |
| Propiedades del solvente | tabla (α, T) con spline bicúbico (E101)                                                                                          |
| Regenerador              | punto fijo amortiguado para la carga pobre (E70) y balances (E71–E76)                                                             |
| Diseño                  | búsqueda de la altura de relleno con `brentq` hasta la captura objetivo (E110)                                                  |
| Totales anuales          | suma de masas por modo (E112)                                                                                                      |

# Reproducción del programa

 La ejecución del simulador para los casos de estudio fue llevada a cabo con asistencia de IA, razón por la cual las instrucciones de reproducción fueron detalladas por la misma, basado en los pasos de ejecución originales de occs.

## Cómo reproducir (instrucciones desarrolladas con asistencia de IA)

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

| Figura                                                                      | Archivo                                                  | Se genera con                                                               |
| --------------------------------------------------------------------------- | -------------------------------------------------------- | --------------------------------------------------------------------------- |
| CO₂ evitado según la altura disponible (principal)                        | `proyecto_h2/figuras/fig1_evitado_vs_altura.png`       | `caso_nuevo_parche.py`                                                    |
| Altura de relleno según la captura de diseño (descomposición del parche) | `proyecto_h2/figuras/fig2_relleno_vs_captura.png`      | `caso_nuevo_parche.py`                                                    |
| Perfiles de Ha, E∞, resistencia y carga en la columna                      | `proyecto_h2/figuras/fig3_perfiles_columna.png`        | `caso_nuevo_parche.py`                                                    |
| Altura vs captura, caso base (CR2)                                          | `proyecto_h2/figuras/altura_vs_captura_sanantonio.png` | `barrido_altura_captura.py` (resultados)                                  |
| Esquema físico (PFD)                                                       | `proyecto_h2/figuras/PFD.png`                          | elaboración propia en draw.io (fuente `.drawio.xml` en la misma carpeta) |

### Dónde está la modificación respecto de occs

```bash
git diff occs-v0.8-huerta -- src/     # solo el parche: 1 archivo nuevo + 2 archivos con líneas [parche H2]
```

Detalle de ecuaciones, implementación y tests: [`docs/parche_H2.md`](docs/parche_H2.md).

# Resultados

Recordando el objetivo del estudio, el cálculo de la altura de la columna de absorción para una determinada captura, se presentan a continuación los valores más relevantes para la comparación del modelo base (OCCS, v0.8) con el parche aplicado.

| Indicador                               | occs original         | Con parche            | Diferencia  |
| --------------------------------------- | --------------------- | --------------------- | ----------- |
| Relleno para 70 % de captura            | 5,67 m                | 3,43 m                | −39,6 %    |
| Relleno para 90 % de captura            | 10,10 m               | 6,04 m                | −40,2 %    |
| Altura total del absorbedor (90 %)      | 14,89 m               | 10,83 m               | −27,2 %    |
| Diámetro                               | 1,56 m                | 1,56 m                | sin cambio  |
| Masa del absorbedor (90 %)              | 12,6 t                | 8,7 t                 | −31 %      |
| Reducción neta anual (diseño de 90 %) | 69,8 % (1 808 t/año) | 70,0 % (1 812 t/año) | +0,2 puntos |
| CO₂ evitado con 9,6 m disponibles      | 62,1 % (1 609 t/año) | 68,9 % (1 783 t/año) | +11 %       |
| CO₂ evitado con 7 m disponibles        | 41,7 % (1 081 t/año) | 60,0 % (1 553 t/año) | +44 %       |

*Remolcador de San Antonio, 3 840 kW, λ variable, diseño al 75 % de carga, 3 190 h/año. Fuente: `proyecto_h2/resultados/tablas_caso_nuevo.md` (T1 y T4).*

A partir de estos resultados, es posible concluir que con la aplicación del parche, la captura de carbono requiere una altura de relleno considerablemente menor, lo cual es muy favorable para el objetivo final del proyecto. Los cambios se deben principalmente a que el modelo original utiliza valores mucho menores para la constante cinética k2, lo cual ralentiza la reacción y con ello se requiere más relleno para la captura deseada.

Por otro lado, dado que la captura objetivo es la misma en ambos casos, la reducción neta anual se mantiene casi constante (pues el CO2 capturado es el mismo). Este cambio contrasta un ligero aumento en el calor requerido por el rehervidor del regenerador en el caso del parche, con una disminución de la energía eléctrica requerida por el soplador (al ser una columna más baja, $\Delta$P es menor). De todas maneras, el cambio es muy pequeño.

La siguiente figura muestra un gráfico altura de relleno vs captura de CO2, para el modelo original y el parche aplicado. (realizado con asistencia de IA a partir de los datos entregados por OCCS).

![1796864643648](image/README/1796864643648.png)

*Figura 1: Altura de relleno vs captura de CO2, para ambos casos [Elaboración propia asistida con IA, a partir de resultados OCCS]*

Similarmente, la siguiente figura compara los diferentes perfiles de captura, en la altura de relleno necesaria para conseguir cierto nivel de captura.

![1796864868692](image/README/1796864868692.png)

*Figura 2: Captura de CO2 vs altura de relleno, para las posibles combinaciones de parches de parámetros [Elaboración propia asistida con IA, a partir de resultados OCCS]*

Las tablas comparativas completas, más los resultados totales, se encuentran disponibles en `proyecto_h2/resultados/tablas_caso_nuevo.md`.

Para verificar que el resultado no fuera causado por alguna modificación no deseada, se realizaron tests de verificación que pasaron sin problemas. El modelo nuevo, con la opción de parche "desactivada" reproduce los resultados originales.

Otras verificaciones consideran el balance global de masa de CO2, que en ambos casos otorga valores prácticamente nulos (1e-16)

## Conclusiones

Un aspecto importante a considerar antes de poder generar conclusiones de los resultados previos, es la falta de datos de validación para el caso de estudio. Si bien la absorción de CO2 por MEA ha sido bien estudiada, para poder tomar estos resultados con mayor certeza, es necesaria la validación contra una planta piloto que ponga a prueba la captura diseñada, a las condiciones de operaciones estimadas del barco remolcador.

Por otro lado, la limitación más importante es el hecho de que el cambio principal (el valor de $k_2$) proviene de estudios realizados en columnas de absorción con pared mojada y **no en columna rellena**, que es lo que utiliza OCCS. Esto limita considerablemente la utilidad de los resultados, pero se realizó de esa manera por la falta de disponibilidad de datos cinéticos para columnas rellenas (la mayoría de publicaciones con datos cinéticos eran realizadas en sistemas simplificados, con el objetivo de aislar la cinética).

Finalmente, OCCS no considera el efecto del movimiento del buque sobre la captura de CO2 ni sigue la presencia de compuestos azufrados, lo cual sí ocurre en la realidad.

Por estos motivos, los resultados previos y conclusiones deben entenderse dentro de su contexto, y con cierto grado de holgura para una posible aplicación real.

Dicho esto, las principales conclusiones son:

* Se utilizó el simulador OCCS para dimensionar la captura de carbono a bordo de un remolcador chileno.
* Se cruzaron datos para crear un perfil similar a la realidad del remolcador, debido a la falta de disponibilidad de datos reales.
* El caso base muestra que, para una captura objetivo del 90%, se requiere un relleno de 10,1 metros de altura, consiguiendo una reducción neta de las emisiones de 69,8%. Considerando el perfil de trabajo anual, se traduce en 1808 toneladas de CO2 evitados en un año.
* Se aplicó un parche sobre la columna de absorción, que modifica algunos parámetros relevantes para el dimensionamiento (factor de mejora $E$, constante cinética $k_2$). Su implementación en el programa no implicó mayor complejidad computacional y se verificó que no hubiera corrompido el funcionamiento base.
* El caso de estudio con el parche, muestra una considerable reducción en la altura de relleno requerida por la columna de absorción, de 6,04 metros, con lo cual se consigue una reducción neta de emisiones de CO2 de 70,0%, casi idéntico al caso base. Con ello, se obtienen 1812 toneladas de CO2 evitado al año.

Así, el trabajo muestra resultados favorables, pero es importante recordar las consideraciones descritas previamente.

## Trabajo futuro

Para continuar con el desarrollo del software, se tienen ciertos ejes que pueden trabajarse para mejorar la precisión de los resultados. Estos son:

* Validación contra planta piloto: como ya se dijo, resulta crucial tener datos experimentales de la columna rellena para calcular los parámetros cinéticos más cercanos a la realidad de operación.
* Definición del almacenamiento y destino del CO2: no se hizo mayor hincapié en las posibilidades de almacenamiento del CO2 capturado, pero es un punto importante a considerar, pues de ello depende tanto el requerimiento energético adicional (por ejemplo, si se desea almacenar en condiciones criogénicas), como el destino del CO2 una vez sea descargado en puerto. Es crucial definir o proponer rutas de uso para el CO2 capturado, pues implica la creación o modificación de cadenas de valor, y eso requiere de un trabajo logístico e infraestructura portuaria previa.
* Cuantificar efecto del sloshing: el simulador OCCS no considera en sus cálculos el impacto del movimiento de la nave sobre la absorción. Diferentes investigaciones confirman que sí afecta, limitando el contacto entre ambas películas. Esto es particularmente importante en embarcaciones pequeñas, más susceptibles a inclinarse por oleaje, y especialmente remolcadores por su perfil de trabajo (tire/empuje)
* Estimar impacto sobre estabilidad del remolcador: similarmente, la implementación de una planta de captura a bordo tendría un impacto sobre la estabilidad del barco (al modificar su centro de gravedad). Esto no es parte del alcance del simulador actual, pero sí es un factor importante a considerar si es que se desea llevar estos resultados a una implementación real.

# Referencias

Carrillo Zamorano, V. (2026). *Modelo 2D de película descendente reactiva CO₂–MEA* [Informe de proyecto, Modelación Computacional de Fenómenos de Transporte]. Pontificia Universidad Católica de Chile. Disponible en `proyecto_mcft/`.

Caterpillar. (s. f.). *3516C DITA marine performance data sheet: Tug & salvage, 2 350 bkW @ 1 800 rpm* (PDS DM8435-04). https://emc.cat.com

DeCoursey, W. J. (1974). Absorption with chemical reaction: Development of a new relation for the Danckwerts model. *Chemical Engineering Science, 29*(9), 1867–1872.

Huerta, F. (2026). *occs: On-board carbon capture and storage* (Versión 0.8.0, commit b5c8d86) [Software; repositorio privado]. GitHub. https://github.com/fdt-uc-chile/occs

International Chamber of Shipping. (2026). *Onboard carbon capture and storage: An independent study. Key findings and policy issues* (MEPC 85/7/10). International Maritime Organization.

Kose, S. (2026). Spatial response of harbor craft emissions to tugboat electrification: A 3-year activity-based assessment in the Eastern Mediterranean. *Environmental Science and Pollution Research, 33*, 4908–4924. https://doi.org/10.1007/s11356-026-37619-w

Menon, N. V., & Chan, S. H. (2022). Technoeconomic and environmental assessment of HyForce, a hydrogen-fuelled harbour tug. *International Journal of Hydrogen Energy, 47*, 6924–6935. https://doi.org/10.1016/j.ijhydene.2021.12.064

Morgan, P. (2026, 1 de julio). The state of onboard carbon capture at sea in 2026. *gCaptain*.

Mundo Marítimo. (s. f.). *Ultratug destina dos remolcadores de última generación al puerto de San Antonio*. Mundo Marítimo.

Importante, las referencias acá mencionadas son solo las usadas en este mismo README. El archivo ubicado en `proyecto_h2/datos/FUENTES.md` recopila todas las fuentes revisadas durante el proyecto semestral, incluyendo las entregas previas.

# Declaración de uso de IA

Vicente Carrillo Zamorano

Proyecto P32

09/12/26

Usé IA para:

* Escribir, depurar o modificar el código
* Documentar el código
* Elaborar o mejorar figuras (gráficos comparativos)
* Revisión de errores y proofreading. Asistencia en escritura de ecuaciones y creación de tablas.
  * Esto podría caer bajo "mejorar la estructura o redacción del texto", por lo cual lo explico: en la misma conversación general, se le fue pidiendo cada cierto tiempo a Claude una revisión de que lo colocado en los documentos redactados, fuera verificado contra los resultados obtenidos. Asimismo, se le pidió revisar si había cometido errores ortográficos o si quedaban ciertos placeholders dentro del texto, así como si las referencias cruzadas estaban correctas.
  * La herramienta es Claude, versión Opus 5.5 en esfuerzo Alto.
  * No afectó directamente ningún archivo, pues todas las correcciones fueron sugeridas dentro de la conversación, no sobre los archivos redactados.
  * Verifiqué el resultado yendo a las carpetas respectivas dentro del repositorio, y verificando que tuviera sentido el valor reportado por los resultados del OCCS con lo indicado por Claude en la conversación.
  * Esta conversación se adjunta en el siguiente enlace, por si se desea revisar: [[claude.ai/chat/ce8659f5-9b72-4e01-9fcb-fa061f29d8aa](https://claude.ai/chat/ce8659f5-9b72-4e01-9fcb-fa061f29d8aa)]
  * Reflexión: el trabajo asistido por Claude realizado durante el proyecto, fue de muchísima ayuda. Es innegable el potencial que tiene para escribir código, habilidad en la que por mucho supera mis capacidades. En ese sentido, no tengo como competir contra la velocidad a la que este puede corregir el programa que estábamos usando, ejecutar tests y generar resultados. Los resultados arrojados en general fueron muy precisos, pero esto dependía en gran parte de la calidad del prompt utilizado para pedirle cierta tarea, pues en determinadas ocasiones cuando la instrucción fue muy ambigua, el resultado también, y me entregaba valores y gráficos muy avanzados, pero que no eran el alcance deseado. Otro factor muy importante a considerar es que si no se especifica qué hacer con los valores no descritos, esto queda a libertad del agente, lo cual vence completamente el propósito de investigación y aprendizaje que se busca lograr en el curso. El caso de ejemplo de una limitación encontrada durante el uso de IA como coding harness, fue lo que acabo de mencionar, pues durante la creación del parche con los nuevos parámetros cinéticos, al principio el agente tomaba valores arbitrarios para ciertos parámetros, o cuyas fuentes no estaban al día. Allí, por supuesto que debí interceder para colocar valores que tengan sentido físico y un respaldo al cual acudir.
    Finalmente, creo que la herramienta es muy útil y acelera mucho la obtención de resultados, pero no así la interpretación y aprendizaje; pues resulta imposible seguirle el ritmo a los resultados que entrega, y eso empeora en cierta medida el aprendizaje, que es tedioso y requiere de bastante tiempo.
