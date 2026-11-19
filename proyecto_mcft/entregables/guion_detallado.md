# Guion detallado — Presentación final MCFT

*Texto completo para leer o ensayar (~1 900 palabras ≈ 12,5 min a ritmo normal, más pausas ≈ 14 min). Es el mismo texto de las notas del orador de cada lámina.*

## Hilo conductor

La presentación cuenta una sola historia en cuatro pasos:

1. **Qué problema y qué artículo** (láminas 1–4): de la columna del remolcador aislamos una película líquida; el artículo de Luo midió exactamente eso y publicó sus datos.
2. **Qué modelo y cómo se resuelve** (5–10): una EDP 2D con tres especies, resuelta con método de líneas y BDF; se demuestra que el código está bien (convergencia y soluciones exactas).
3. **Qué dice el modelo** (11–16): la MEA se agota en la superficie; por eso la fórmula simple del artículo no basta y su k₂ es aparente; corrigiéndolo, la EDP reproduce los datos sin sesgo.
4. **Hasta dónde llega** (17–20): el supuesto isotérmico es razonable, la fórmula simple sobrestima el flujo en columnas reales, y el modelo predice experimentos independientes dentro de sus límites.

## 1. Absorción reactiva de CO₂ en MEA: película laminar en dos dimensiones

Buenos días. Presento la parte final del proyecto: cómo resolví numéricamente el modelo de absorción de CO2 con reacción en una película líquida, y qué tan bien reproduce los datos y resultados del artículo que elegí como caso de estudio.

## 2. Del remolcador a una película de 0,2 mm

Recuerdo el caso. Mi magíster estudia la captura de CO2 a bordo de un remolcador, con una columna de MEA al 30 por ciento cuya altura es el problema. Dentro de la columna, el CO2 pasa a películas líquidas delgadas que bajan por el relleno: ese es el fenómeno que aíslo. En el avance presenté una película 1D y sus fórmulas cerradas; las observaciones fueron sobre datos, rigor, el supuesto isotérmico y más complejidad. Hoy muestro una EDP en 2D, resuelta numéricamente y comparada con un artículo con datos.

*Transición:* Con eso claro, paso al artículo que elegí como caso de estudio.

## 3. Luo, Hartono, Hussain y Svendsen (2015)

El caso de estudio es este artículo de Luo y coautores, de la universidad noruega NTNU, en Chemical Engineering Science, 2015. Midieron cuánto CO2 absorbe MEA ya cargada con CO2 en una columna de pared mojada, un aparato de laboratorio con área conocida. Con eso calcularon la constante de la reacción, suponiendo que la MEA nunca escasea en la superficie: el pseudo-primer orden. Y publicaron todas las variables de cada experimento, lo que permite probar otro modelo contra sus datos.

*Transición:* De este artículo, tres cosas guían la comparación.

## 4. Qué buscamos reproducir

Tres cosas del artículo guían la comparación. La figura 14: flujo calculado contra medido con su modelo. La figura 16: cómo cambia el flujo con la fuerza impulsora; su modelo se separa de la fórmula simple cuando la MEA empieza a agotarse. Y la tabla del suplemento con las variables de cada experimento: son la entrada y la comparación de mi modelo. Uso las 72 filas de MEA 5 molar, la concentración del remolcador.

*Transición:* Para reproducirlas, este es el modelo.

## 5. Película laminar reactiva en (y, z)

Este es el modelo. A la izquierda, la película: el líquido baja por la pared y la reacción ocurre en una capa de décimas de micrón junto a la superficie. Para cada especie, el cambio a lo largo del flujo, en z, se equilibra con la difusión hacia dentro, en y, y con la reacción. La velocidad es la parábola de Nusselt: cero en la pared, máxima en la superficie. Abajo, las condiciones de borde: en la superficie, lo que entrega el gas es lo que absorbe el líquido, una condición de Robin, y la MEA no se evapora; en la pared nada cruza; y el líquido entra en equilibrio. Supuestos: estacionario, laminar, sin difusión en z, isotérmico y carga hasta 0,42.

*Transición:* Si lo escribo especie por especie, queda así.

## 6. Lo que resuelve el solver: tres EDP acopladas

Escrito por especie son tres ecuaciones acopladas por la reacción. El CO2 entra por la superficie y se consume. La MEA se consume el doble, porque cada CO2 necesita dos MEA: una forma el carbamato y otra recibe el protón. Carbamato y MEA protonada se producen, y como difunden igual basta una ecuación para ambos. La reacción es reversible: el término inverso hace que la velocidad sea cero en el líquido de entrada. Lo que entrega el solver es el flujo de CO2 en la superficie, promediado a lo largo de la película: el número que mide el experimento.

*Transición:* Para resolverlo necesito datos de entrada; vienen de estas relaciones auxiliares.

## 7. Ecuaciones auxiliares: los datos de entrada del solver

Estas ecuaciones auxiliares no son parte del solver, pero definen la química y las propiedades que necesita como entrada: la solubilidad fija el CO2 en la superficie, las difusividades y la viscosidad vienen de correlaciones publicadas, la cinética es la de Luo, y el tiempo de contacto sale del coeficiente medido en cada experimento. Para los datos de Luo uso la solubilidad, difusividad y presión de equilibrio que ellos tabularon, para comparar en las mismas condiciones.

*Transición:* Con el modelo definido, paso a cómo lo resuelvo numéricamente.

## 8. Método de líneas: celdas en y, BDF en z

Para resolverlo uso el método de líneas. Como no hay difusión en z, la ecuación se avanza hacia abajo como si z fuera el tiempo. Corto el espesor en N celdas y en cada una escribo un balance: difusión que entra menos la que sale, más o menos la reacción. Eso da 3N ecuaciones ordinarias en z que un integrador avanza de la entrada a la salida. La malla es exponencial porque la reacción ocurre en décimas de micrón dentro de 240 micrones: con celdas iguales necesitaría unas 24 mil, estirándolas bastan 120. Y uso BDF, implícito, porque el problema es rígido: la reacción es cien mil veces más rápida que el recorrido del líquido, y un método explícito necesitaría millones de pasos.

*Transición:* La pregunta natural es cuántas celdas hacen falta.

## 9. ¿Cuántas celdas bastan?

¿Cuántas celdas bastan? Duplico el número de celdas y miro cuánto cambia el flujo. A la izquierda, deja de cambiar desde unas cien celdas. Como no conozco la solución exacta, estimo la referencia extrapolando a infinitas celdas con Richardson, usando las dos mallas más finas. A la derecha, el error: cada vez que duplico las celdas cae cuatro veces, justo lo que predice un esquema de segundo orden. Eso confirma que el método funciona como debe, y con 120 celdas el error queda bajo 0,1 por ciento, muy por debajo de la incertidumbre experimental.

*Transición:* Ya con la malla fija, lo primero es comprobar que el código resuelva bien.

## 10. Primero: ¿el código resuelve bien las ecuaciones?

Antes de comparar con datos verifico que el código resuelva bien las ecuaciones, usando casos con solución exacta. A la izquierda, una reacción de primer orden: el eje vertical es E, cuánto aumenta el flujo gracias a la reacción, y el horizontal es Hatta, qué tan rápida es la reacción frente a la difusión. El solver cae sobre la solución exacta de Danckwerts. A la derecha, sin reacción: el Sherwood, el coeficiente de transferencia sin dimensiones, sigue a Higbie al inicio y tiende a 3,41 en películas largas, el valor clásico. Esto valida la implementación, no la física: eso viene con los datos.

*Transición:* Verificado el código, vamos a los resultados.

## 11. Perfiles 2D: el CO₂ penetra ~1 µm y consume la MEA

Este es el resultado central: los perfiles 2D para un experimento de Luo con carga 0,4 y 14 kilopascales. El eje horizontal es la distancia a la superficie, en escala logarítmica; el vertical, la posición a lo largo de la película, de arriba hacia abajo. A la izquierda, en azul, el CO2: penetra apenas un micrón porque la reacción lo consume. A la derecha, en naranja, la MEA: blanco es intacta, naranja intenso es consumida. A medida que el líquido baja, la MEA junto a la superficie se agota, hasta quedar en 30 por ciento a la salida.

*Transición:* Si corto esos perfiles a la salida, el efecto se ve más claro.

## 12. La MEA se agota en la superficie

Cortando a la salida, para cuatro experimentos con la misma carga y distinta presión de CO2: con 0,7 kilopascales queda 94 por ciento de la MEA en la superficie y la hipótesis de Luo se cumple; con 14 kilopascales queda 30 por ciento. En los 72 experimentos el rango va de 16 a 98 por ciento. Las fórmulas simples suponen que siempre queda el cien por ciento, y por eso sobrestiman el flujo cuando hay mucho CO2. Esto es lo que el modelo completo captura.

*Transición:* Antes de comparar con el artículo, los problemas que aparecieron en el camino.

## 13. Bitácora numérica y de datos

La rúbrica pide los problemas de ejecución. Los más importantes fueron de datos: la columna LMPCO2 del suplemento es la fuerza impulsora y no la presión del gas, lo que detecté porque el modelo fallaba justo donde la presión de equilibrio es grande; y la tabla de 1 molar tiene filas inconsistentes, que filtré. En lo numérico, la rigidez y el flujo infinito en la entrada se resolvieron con BDF, un primer paso muy pequeño y una ecuación extra para el flujo medio.

*Transición:* Ahora sí, la comparación con el artículo.

## 14. Reproducción de la Fig. 16 de Luo

Primera comparación con el artículo: su figura 16, flujo contra fuerza impulsora en MEA sin carga. Para ellos, la fórmula simple es una recta y su modelo se separa sobre unos 15 kilopascales. En mi reproducción, la recta coincide exactamente. Mi EDP también se curva, pero antes, y se aplana en la línea punteada: el máximo físico, cuando la reacción es instantánea y solo limita la llegada de MEA. Con el tiempo de contacto de su columna, la curva de Luo supera ese máximo, así que en esa figura debieron usar otros parámetros que no reportan. La tendencia se reproduce; el detalle depende de esos parámetros.

*Transición:* La segunda comparación es con todos los experimentos.

## 15. Los 72 experimentos: calculado vs medido

Segunda comparación: la figura 14, calculado contra medido para los 72 experimentos; más cerca de la diagonal es mejor. En a, la fórmula simple de Luo con su cinética: 8,6 por ciento de error, como reportan ellos. En b, mi EDP con la misma cinética: queda 15 por ciento baja, sobre todo a carga alta, justo donde la MEA se agota. En c corrijo un solo parámetro, k2: el sesgo desaparece y el error queda en 13 por ciento.

*Transición:* ¿Por qué hubo que corregir k₂? Lo resumo en esta lámina.

## 16. La fórmula simple subestima k₂: con la EDP, el valor que reproduce los datos es 1,63 veces mayor

¿Por qué hay que corregir k2? Luo calculó su k2 desde los flujos medidos con la fórmula simple, que supone que la MEA no se agota. Como sí se agota, el flujo medido es menor y la fórmula lo atribuye a una reacción más lenta: su k2 es aparente, compensa un efecto que la fórmula no ve. Cuando pongo ese k2 en mi EDP, que sí ve el agotamiento, el efecto se cuenta dos veces y el flujo queda 15 por ciento bajo. Ajustando k2 dentro de la EDP, el valor es 1,63 veces mayor, y el error queda en 13 por ciento sin sesgo, como el modelo del propio artículo.

*Transición:* Antes de las extensiones, respondo la observación del supuesto isotérmico.

## 17. ¿Es razonable suponer temperatura constante?

La tercera observación fue el supuesto isotérmico. A escala de película, el calor de reacción se libera en el primer micrón, pero el calor difunde unas cien veces más rápido que el CO2 y se reparte en unos 400 micrones. Con una cota superior, en los 72 experimentos la superficie se calienta como máximo 1,8 grados, lo que cambia el flujo en menos de 3 por ciento. Es un supuesto razonable. El máximo de temperatura de la columna es un efecto de escala de columna, que se trata con propiedades a la temperatura local.

*Transición:* Paso a las extensiones fuera de los parámetros del artículo.

## 18. ¿Qué tan buenas son las fórmulas cerradas?

Como extensión fuera del artículo, evalúo las fórmulas cerradas que usan los simuladores. El eje horizontal es Hatta y el vertical E. A la izquierda la MEA abunda y todo coincide; a la derecha se agota y E llega a un techo, E infinito. Hatta lo ignora y sigue subiendo. DeCoursey, la fórmula de mi simulador, se aplana, pero con el E infinito de película queda hasta 29 por ciento bajo; con el de penetración, 5 por ciento. En el fondo de la columna del remolcador, la fórmula simple sobrestima el flujo en 30 por ciento, lo que subdimensionaría la columna; DeCoursey queda dentro de 8.

*Transición:* Y como extra, la prueba con experimentos independientes.

## 19. Extra: ¿funciona con experimentos que no usó?

Como extra, probé experimentos que no se usaron en ningún ajuste: si la física está bien, el modelo debería funcionar en otro aparato y otro laboratorio. En el chorro laminar de Aboudheir el error es 9 por ciento con sesgo de más 2; en la pared mojada de Dugas entre 40 y 60 grados, 14 por ciento. Aparecen dos límites: sobre carga 0,42 falta la química del bicarbonato, y a 80 o 100 grados la cinética se extrapola. Queda para el informe.

*Transición:* Cierro con las conclusiones.

## 20. Qué deja el proyecto y qué sigue

Para cerrar. El modelo 2D está resuelto con método de líneas y BDF, y verificado con orden dos. El resultado físico principal es que la MEA se agota en la superficie, entre 16 y 98 por ciento, así que el pseudo-primer orden no siempre vale. Reproduje el artículo y concilié la diferencia: la constante intrínseca es 1,63 veces la publicada, con 13 por ciento de error y sin sesgo. El supuesto isotérmico es razonable, y DeCoursey funciona dentro de 8 por ciento mientras la fórmula simple llega a 30. Para el informe: validación externa completa, película no isotérmica y química a cargas altas. Muchas gracias.

## 21. Bibliografía citada

Referencias principales. El código, los datos transcritos y el documento con todas las ecuaciones etiquetadas están en el repositorio del proyecto.

---

## Anexo: preguntas probables y respuestas cortas

**¿Para qué 2D, si en la pared mojada da casi lo mismo que la penetración?**
Porque eso no se sabía de antemano: el 2D es el que demuestra que la hipótesis de penetración de Luo es válida en su aparato (diferencia < 0,05 %; el CO₂ penetra pocos µm en una película de 240 µm). Además, el mismo código cubre los casos donde sí importa: películas largas o reacción lenta, donde aparece el Sherwood de 3,41 (lámina 10).

**¿Qué es la extrapolación de Richardson?**
Si el error baja como Δy² (segundo orden), con dos mallas (N y 2N) se estima el valor con infinitas celdas: N̄∞ ≈ N̄₂N + (N̄₂N − N̄N)/3. Se usa como "solución exacta" para medir el error de cada malla.

**¿Por qué BDF y no un método explícito o Crank–Nicolson?**
Por la rigidez: la reacción ocurre en ~10⁻⁵ s y el líquido recorre la película en ~1 s; un método explícito necesitaría pasos del orden de la escala más rápida (millones). Crank–Nicolson también es implícito, pero de paso fijo y tiende a oscilar en problemas rígidos; BDF ajusta el paso y controla el error por sí solo.

**Ajustaste k₂ con los mismos datos que comparas: ¿no es circular?**
El ajuste es la reproducción del artículo (rúbrica 3.4). Por eso la prueba independiente se hace con datos que no entraron al ajuste: el chorro de Aboudheir y la pared mojada de Dugas (lámina 19).

**¿Por qué tu Fig. 16 no coincide con la de Luo?**
La recta de pseudo-1.er orden coincide exactamente. Su curva supera el máximo físico (reacción instantánea) si se usa el tiempo de contacto de su propia columna; por lo tanto, para esa figura usaron otros parámetros que no reportan. Nuestra curva respeta ese máximo, verificado contra la solución exacta de E∞.

**¿Qué es el bicarbonato y por qué el modelo falla sobre α ≈ 0,42?**
Con mucha carga, parte del carbamato reacciona con agua y libera MEA formando bicarbonato (MEACOO⁻ + H₂O ⇌ MEA + HCO₃⁻). El modelo agrupado no lo incluye y calcula la MEA libre como M₀(1 − 2α), que tiende a cero cerca de α = 0,5. En la realidad queda más MEA libre, por eso el modelo subestima el flujo.

**¿Por qué la cinética "soft" y no la termolecular del artículo?**
La termolecular, con las propias concentraciones de Luo, subestima sus k_obs en MEA 5 M cargada por un factor 2–3; la "soft" las reproduce (0,87–0,94). El artículo reconoce ese sesgo del modelo de concentraciones.

**¿Qué supuestos no tienen fuente?**
D del carbamato = D_MEA (mismo supuesto de Luo) y la altura de la pared mojada de Luo (0,10 m), que no afecta: el error es 13,2 % con 0,05, 0,10 o 0,20 m.

**¿El jacobiano numérico es un problema?**
No para estos resultados: la solución converge con orden 2 y reproduce las exactas. Un jacobiano analítico solo aceleraría casos extremos (k ≥ 10⁶ s⁻¹).

**¿La película tiene ondas? (Re = 4Γ/μ ≈ 25–70)**
Puede haber ondas suaves que aumentan k_L, pero en reacción rápida el flujo depende de √(k₂D) y casi no de k_L; además, el tiempo de contacto se toma del k_l medido en el mismo aparato.

**¿Qué aporta esto a la tesis del remolcador?**
En el fondo de la columna, la fórmula simple sobrestima el flujo en 30 % y subdimensionaría la altura; DeCoursey con E∞ de penetración basta (±5–8 %) sin resolver la EDP en cada celda de la columna.
