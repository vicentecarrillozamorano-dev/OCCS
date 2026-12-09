# Resumen

Archivo para documentar el funcionamiento del código, el fenómeno físico, las ecuaciones que lo modelan y sus fuentes respectivas. Incluye el PFD del sistema, explicaciones del modelo y los supuestos.

Redactado y diseñado por Vicente Carrillo Zamorano, para el proyecto individual del curso Procesamiento de Hidrógeno y energías sustentables - IIQ3843

# Introducción

El presente documento tiene como objetivo dejar claro el funcionamiento del código existente, desarrollado por el profesor Felipe Huerta (OCCS v0.8), así como los parches y aportes realizados durante este proyecto. Además, y en mayor profunidad, busca explicar el modelo físico detrás del mismo, referenciando debidadmente el origen de las ecuaciones utilizadas, sus rangos de validez, y citando a los autores correspondientes.

Como se indica en el README.md, el programa OCCS tiene como objetivo la simulación de un sistema de captura de carbono a bordo de una embarcación. La versión actual comprende la simulación desde la combustión del diésel, calculando las emisiones, la energía necesaria en los equipos, el dimenisonamiento de las columnas de absorción y desorción, y finalmente calculando la cantidad de CO2 capturada.

# Process Flow Diagram

Primeramente, se presenta el diagrama de flujo de procesos del sistema (PFD).

[![1796823357468](image/modelo/1796823357468.png)]()

**Tabla de corrientes del PFD** (punto de diseño: remolcador de San Antonio, 75 % de carga, 90 % de captura, con parche incluído; valores de la corrida de occs) (asistido por IA tras la ejecución del OCCS).

| #  | Corriente               | Flujo (kg/h) | T (°C) | P (bar) | Composición                                         |
| -- | ----------------------- | ------------ | ------- | ------- | ---------------------------------------------------- |
| 1  | Escape del motor        | 15 379       | 533     | 1,01    | CO₂ 7,95 · H₂O 8,6 · O₂ 8,4 · N₂ 75,1 (% mol) |
| 2  | Salida del economizador | 15 379       | 295     | 1,01    | igual que 1                                          |
| 3  | Salida del quench       | 15 250       | 40      | 1,01    | CO₂ 8,1 · H₂O 7,3 (% mol, saturado)               |
| 4  | Entrada al absorbedor   | 15 250       | 40      | 1,02    | igual que 3                                          |
| 5  | Gas tratado (chimenea)  | 13 777       | 48      | 1,00    | CO₂ 0,85 · H₂O 10,1 (% mol)                       |
| 6  | Solvente pobre          | 51 500       | 40      | –      | MEA 30 % en peso · α = 0,23                        |
| 7  | Solvente rico           | ≈ 53 200    | 54      | –      | α = 0,39                                            |
| 8  | Solvente pobre caliente | 51 500       | ≈ 120  | 1,9     | α = 0,23                                            |
| 9  | CO₂ producto           | 1 684        | 40      | 1,9     | ≈ 96 % CO₂ · 4 % H₂O                             |
| 10 | CO₂ al estanque        | 1 684        | 20      | 60      | CO₂ líquido                                        |

**Energía y momentum:** economizador 1 167 kW al rehervidor · quench 1 262 kW · soplador 14,6 kW (ΔP total 2 318 Pa) · enfriador de pobre 1 279 kW · rehervidor 2 280 kW (4,87 GJ/t; 1 167 kW desde el escape + 1 114 kW de caldera) · condensador 645 kW · compresión 136 kW (3 etapas, 1,9 → 60 bar) · bombas y agua de mar 46 kW · estanque 22,1 m³ por viaje (14,7 t/día).

El diagrama abarca las siguientes unidades:

1. Motor: Se simula la combustión del diésel de acuerdo a las especificaciones de entrada (tipo de motor, relación aire/combustible, perfil de carga en el tiempo)
2. Economizador: Aprovecha gran parte de la energía térmica del gas de escape, al enfriarlo desde ~400°C hasta 170°C. Se enfría hasta ese punto debido a que a menores temperaturas, condensan compuestos ácidos del gas de escape, que pueden corroer el intercambiador.
3. Enfriador por contacto directo (DCC): Enfría nuevamente el gas de escape, hasta unos 40°C, para operar en condiciones más eficientes en la columna de absorción.
4. Soplador: Transporta el gas de escape del motor al absorbedor. Requiere energía.
5. **Columna de absorción**: Equipo principal del simulador, torre con relleno aleatorio, que utiliza como solvente monoetanolamina (MEA) al 30% en peso de CO2. Esta columna toma el gas de escape ya enfriado, lo pone en contacto en la MEA pobre (en CO2), y realiza el intercambio de masa para entregar MEA rica en CO2 y gas de escape pobre en CO2, que se libera a la atmósfera. La reacción es exotérmica, y por ende se llega a un punto máximo de temperatura dentro de la columna.
6. Intercambiador de calor: Conecta el solvente (MEA) pobre en CO2 caliente del regenerador, que precalienta al rico frío del absorbedor, formando un ciclo.
7. **Regenerador**: Columna de desorción con rehervidor, que permite la separación de MEA-CO2 utilizando el calor residual del gas de escape + calor adicional de caldera (incrementa el gasto de diésel). Se conecta con el asborbedor, estableciendo un lazo de solvente rico/pobre, además de entregar la corriente final de CO2 "puro" (pureza exacta no reportada, pero de un balance de presiones parciales, se tiene una concentración aproximada de 96%, sin considerar presencia de trazas de contaminantes)
8. Compresión: Se comprime el flujo de CO2 a unos 60 bar, para su almacenamiento líquido.
9. Almacenamiento/tanque: Se dimensiona el volumen requerido para el almacenamiento de la cantidad de CO2 dimensionada, a la presión entregada por el compresor previo. Es importante señalar que el método final de almacenamiento no ha sido definido, por lo cual podría cambiar, pero no es el alcance del proyecto.

Como se desea implementar la captura de carbono a bordo de un barco remolcador, las restricciones físicas dominan el diseño del sistema. Esto es importante de tener en mente para luego introducir los cambios y casos de estudio analizados en el proyecto.

# Supuestos generales y consideraciones

El simulador requiere de una gran cantidad de supuestos, para muchos de los equipos utilizados. Los más importantes se recopilan aquí:

* Estado estacionario por modo de carga: la diferencia de escala entre la operación del barco (horas) y la transferencia de masa en la columna (minutos) deja a esta última como estacionaria respecto al perfil de operación del barco y la captura agregada.
* Columna vertical sin considerar el movimiento del buque (absorbedor): el balanceo reduce el área efectiva y con ello causa mala distribución del líquido, empeorando la transferencia real (Di et al, 2019).
* El empaque aleatorio supone como aceptable la teoría de Onda, con sus correlaciones para los valores de k_G, k_l y a_e (constantes de transferencia de fase gaseoesa, líquida y área efectiva). Esto proviene de (Onda et al., 1968).
* Se supone teoría de doble película para la transferencia de masa en el absorbedor, para el flujo interfacial.
* Se consideran valores estándar para las eficiencias energéticas de equipos auxiliares (soplador, bombas, compresor, rehervidor y caldera). Deben ser ajustadas si se realiza un caso real.
* Economizador es ideal: captura todo el calor sensible del enfriamiento hasta tope de 170°C.
* Para los casos de estudio, se utiliza como referencia el motor MAN D2676. Este se considera escalable para el estudio del perfil de carga de un remolcador en San Antonio, hasta una potencia de 3840 kW. Este se acota con un motor CAT 3516C (razón aire-combustible estimada a partir de los datos del motor) , tomado como referencia por su uso reciente en remolcadores chilenos (SAAM towage, 2022).
* La altura de la columna de regeneración no es calculada de manera precisa, por ahora se considera como *placeholder*, podría surgir como nuevo factor limitante de altura.
* La embarcación puede realizar descargas diarias en el puerto, con lo cual solo se debe considerar almacenamiento para un día de operación (calculando las horas/día a partir del perfil de carga entregado).

# Definición de las ecuaciones

Una vez definido el proceso global, para poder definir las ecuaciones utilizadas, se separa el documento por bloques para tener cada expresión dentro de su contexto de uso.

Es importante mencionar que en el repositorio original del profesor Felipe Huerta, ya se encuentran debidamente definidas la totalidad de las ecuaciones utilizadas por OCCS, razón por la cual el alcance de esta sección es la explicación en palabras propias de las expresiones, con especial énfasis en la descripción del absorbedor, equipo que fue caso de estudio y de algunas modificaciones durante el proyecto.

Para la explicación detallada original, con todas las variables de cada ecuación y su fuente original (proveniente de OCCS v0.8), véase el documento `docs/theory.md`.

## Bloque 0: Propiedades y constantes.

Abarca las ecuaciones 5, 6, 7, 8 y 89. Establecen la referencia de los valores de las propiedades de las especies con las que se trabaja en sus diferentes fases. Comprende densidades, capacidades caloríficas, presiones de vapor, difusividades. Permite caracterizar los compuetos y las fases.

Definición breve de las ecuaciones:

E5: Entalpía de referencia de los flujos.

E6-8;E89: correlaciones y definiciones para las propiedades mencionadas anteriormente: densidad GI, constantes de capacidad calorífica, presiones de saturación y difusividad respectivamente.

## Bloque 1: Combustión y escape

Este bloque comprende el cálculo de las emisiones de CO2 a partir de la relación aire-combustible, la descripción del motor, y el perfil de carga del barco, todos entregados dentro de un archivo .json que el OCCS toma como entrada.

Con esto, entre las E1-E4 se calcula el consumo de combustible, la emisión de CO2, entregando tanto la cantidad como la composición y temperatura del gas de escape.

Estas ecuaciones se utilizan en el archivo `fuel.py`, y son el punto de partida del sistema.

## Bloque 2: DCC y soplador

Describe el enfriamiento y posterior movimiento del gas de escape. Para esto, se utilizan las ecuaciones E21-E24, las cuales a partir de la cantidad de gas de escape calculadas por el bloque 1, calculan la energía que libera el mismo al llevarlo hasta ~40°C mediante un enfriamiento directo.

Las ecuaciones que respectan al enfriador, consideran un balance de masa (E21), seguido de un balance de energía (E22) utilizando las entalpías de referencia (ver Bloque 0), junto con la entalpía de vaporización de acuerdo a la correlación de Watson (E23).

Luego, sigue la ecuación de ventilador incompresible para calcular el trabajo requerido (E24), con una eficiencia $\eta=0.6$. Además, utiliza la E48 para definir el agua de mar como corriente de enfriamiento.

## Bloque 3: Absorbedor

Unidad principal del sistema, pone en contacto el CO2 en estado gaseoso con el flujo de MEA acuosa. Se utilizan dos modelos simultáneamente para el dimensionamiento de la altura y el diámetro de la columna. El primero es un modelo de screening, por unidades de transferencia (que captura la transferencia en un solo coeficiente global K_Ga), ubicado en `absorber_ntu` y calcula el diámetro a partir de la hidráulica de la columna (caída de presión), fijando un flujo de gas a un 75% de la velocidad de inundación. Abarca ecuaciones E10-18.

Por su parte, el segundo modelo es rate-based, y modela de manera más precisa la transferencia de masa entre la fase gaseosa y la líquida. Utiliza correlaciones empíricas para las constantes de transferencia, cuya validez es un objeto de estudio importante, y se profundiza en el estudio de la cinética y un factor de mejora en un proyecto paralelo (ver README.md, sección Proyecto MCFT). Abarca ecuaciones E90-E101

Por otro lado, para modelar el empaque de la columna, se dispone de una carpeta con 2 opciones de packing diferentes. El trabajo presente aquí utiliza el packing de Onda para un relleno aleatorio de 25mm (Onda et al., 1968). Utiliza las ecuaciones E85-E88.

El absorbedor finalmente toma como entradas la corriente enfriada que sale del DCC, debidamente caracterizada (T, P, flujo molar, composición), las especificaciones de la columna (altura de relleno, diámetro, flujo y carga de MEA), y el tipo de empaque a utilizar.

Luego, entrega como salida el gas tratado, con la composición de CO2 restante, el CO2 capturado, el solvente rico con su nueva carga $\alpha$. Al ser una resolución discreta por celdas, también entrega el perfil de temperaturas a lo largo de la columna, considerando que la absorción es una reacción exotérmica (Kim & Svendsen, 2007). Cabe destacar que el programa busca la altura iterando para encontrar la captura de diseño objetivo especificada.

Al ser la unidad de mayor enfoque en este proyecto, debido a que la restricción principal en la que busca aportar este proyecto es la reducción de la altura de la columna, se entrega un diagrama de flujo de este equipo.

[{

Sobre este equipo, se realizó un parche o modificación al código original, el cual consistió en revisar la transferencia de masa del absorbedor mediante un estudio 2D, considerando que la absorción es reactiva. Esto implica que a medida que absorbe CO2, la reacción con la MEA lo consume, lo cual aumenta la fuerza motriz de la transferencia de masa.

Este comportamiento se captura en el factor de mejora E, que cuantifica la aceleración de absorción por la reacción. Este factor es entonces recalculado a partir del parche implementado, pasa a multiplicar a k_L y con ello cambia la altura dimensionada (y la constante cinética k2). Originalmente, OCCS utilizaba el valor de k_2 de Hikita (1977), y con el parche este valor e incrementa 3-4 veces. Finalmente, esto disminuye la altura requerida para la captura.

Esto queda implementado en un nuevo archivo, `transport/enhancement_mcft.py`, y modificando los archivos `absorber_rate.py` y `profile.py`, para permitir la elección del factor de mejora a utilizar.

Finalmente, las ecuaciones del absorbedor se presentan a continuación (transcripción asistida por IA):

**Balances por celda j** (z hacia arriba; el gas sube de j−1 a j, el líquido baja de j+1 a j; i = CO₂, H₂O):

$$
n^G_{i,j} - n^G_{i,j-1} + N_{i,j}\, a_e A_c\, \Delta z = 0 \qquad \text{(E90, gas)}
$$

$$
n^L_{i,j} - n^L_{i,j+1} - N_{i,j}\, a_e A_c\, \Delta z = 0 \qquad \text{(E91, líquido)}
$$

$$
G\, c_{p,G}\,(T_{G,j}-T_{G,j-1}) + h_T\, a_e A_c\, \Delta z\,(T_{G,j}-T_{L,j}) = 0 \qquad \text{(E98)}
$$

$$
L\, c_{p,L}\,(T_{L,j}-T_{L,j+1}) = a_e A_c\, \Delta z\,\left[h_T (T_G-T_L) + N_{CO_2}\,\Delta H_{abs} + N_{H_2O}\,\Delta H_{vap}\right] \qquad \text{(E99)}
$$

**Flujo interfacial** (resistencias en serie; la reacción acelera el lado líquido por el factor E):

$$
\frac{1}{K_G} = \frac{1}{k_G} + \frac{H_{CO_2}}{E\,k_L}, \qquad N_{CO_2} = K_G\,(p_{CO_2} - p^*_{CO_2}) \qquad \text{(E96)}
$$

$$
N_{H_2O} = k_{G,H_2O}\,\left(p_{H_2O} - x_{H_2O}\, p_{sat}(T_L)\right) \qquad \text{(E97)}
$$

**Factor de mejora** (A = CO₂, B = MEA libre, ν = 2):

$$
Ha = \frac{\sqrt{k_2\, C_B\, D_A}}{k_L} \qquad \text{(E92)}
$$

$$
E = -\frac{Ha^2}{2(E_\infty-1)} + \sqrt{\frac{Ha^4}{4(E_\infty-1)^2} + \frac{E_\infty\, Ha^2}{E_\infty-1} + 1} \qquad \text{(E95, DeCoursey 1974)}
$$

|     | occs original                                                                        | Con parche (este proyecto)                                                                                                   |
| --- | ------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------- |
| k₂ | $\log_{10} k_2 = 10{,}99 - 2152/T$ [m³ kmol⁻¹ s⁻¹] (E66, Hikita et al., 1977) | $k_2 = 1{,}63 \cdot 4{,}396\times10^{6}\, e^{-3693/T}$ [m³ mol⁻¹ s⁻¹] (P1, Luo et al., 2015 + ajuste MCFT)            |
| E∞ | $E_\infty = 1 + \dfrac{D_B C_B}{\nu D_A C_{A,i}}$ (E93, película)                 | $E_\infty = \sqrt{\dfrac{D_A}{D_B}} + \dfrac{C_B}{\nu C_{A,i}}\sqrt{\dfrac{D_B}{D_A}}$ (P2, penetración, Danckwerts 1970) |

**Condiciones de borde:** en z = 0 entra el gas del quench (40 °C, saturado en agua); en z = Z entra el solvente pobre (MEA 30 % en peso, 40 °C, carga α_pobre dada por el regenerador, E70).

**Diseño:** el diámetro sale de la hidráulica (E16–E18) y la altura de relleno Z se busca (`brentq`) hasta que la captura iguala la objetivo (E110).

## Bloque 4: Intercambiador de calor y bombas

Entre el absorbedor y el regenerador se ubican 2 equipos auxiliares: intercambiador de calor y bombas de solvente.

IDC: Intercambia el calor de los flujos de MEA pobre caliente (salida del regenerador), con la MEA rica fría (salida del absorbedor). Se consideran flujos iguales y un acercamiento de 10°C. Ubicado en `loop.py`.

Bombas rica y pobre: la primera lleva solvente desde el fondo del absorbedor hacia el regenerador, y la segunda lleva solvente desde el fondo del regenerador al tope del absorbedor. Ubicado en `auxiliaries.py`

## Bloque 5: Regenerador

Calienta el solvente rico (MEA cargada) para revertir la reacción y liberar el CO2, regenerando la MEA para ser reutilizada. A diferencia del absorbedor, este se modeló mediante una etapa de equilibrio.

Requiere de un rehervidor en el fondo (120°C, limitada por la degradación térmica de MEA) y de un condensador en el tope (40°C, valor por defecto en occs)

Así, toma como entradas el caudal de solvente rico del absorbedor (con sus características nuevas: moles, carga y temperatura), junto a las condiciones de operación (temperaturas de rehervidor y condensador, acercamiento de temperaturas, capacidad calorífica del solvente, eficiencia del rehervidor y carga de MEA (30%)). Luego, entrega como salidas:

* Carga pobre del solvente que vuelve al absorbedor
* Calor requerido por el rehervidor
* Calor a retirar por el condensador
* Razón agua/CO2 del tope

Estas ecuaciones también se encuentran en `loop.py`,

## Bloque 6: Compresión y almacenamiento

Finalmente, a partir del flujo de CO2 entregado por el regenerador, la última parte del código calcula tanto el trabajo necesario por el compresor para llevar el gas a las condiciones especificadas. Como se mencionó anteriormente, queda pendiente la decisión de almacenamiento, pero para las simulaciones presentadas, se escogió CO2 presurizado a ~60 bar.

Así, el código presente en `storage.py` calcula el requerimiento energético de la compresión, además de la masa de acero requerida según la presión de diseño establecida. De esta manera, la función `size_storage()` dimensiona el almacenamiento necesario para un viaje.

Este bloque comprende las ecuaciones E50-E58.

## Bloque 7: Balances de energía y captura neta

Debido al requerimiento energético extra de algunas partes de la planta, es importante considerar cómo estas impactan al consumo de diésel agregado de la embarcación, y en consecuencia aumentan las emisiones de CO2. Esto es realizado en OCCS, en el código `energy.py`, en donde se integran los diversos requerimientos y créditos energéticos explicados previamente, y el neto se considera como consumo extra de combustible y con ello se incrementan debidamente las emisiones.

Con esto en consideración, se llega a un valor de captura neta menor al observado directamente en la salida del regenerador. Esto se calcula con la ecuación E43, en `energy.py` y se agrega al perfil anual con E112, ubicada en `profile.py`.
