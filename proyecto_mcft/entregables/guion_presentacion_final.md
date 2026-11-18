# Guion — Presentación final MCFT (19 nov 2026, 15 + 5 min)
Láminas: https://claude.ai/artifact/Ra2mQF97gNcY1wgs37oNYz (artefacto Slides; exportar a PPTX/PDF desde Compartir › Exportar).
Figuras fuente: `proyecto_mcft/resultados/`. Cifras: `resultados/tabla_resumen.csv`.

## 1. Absorción reactiva de CO₂ en MEA: película laminar en dos dimensiones  (~26 s)

Buenos días. En el avance presenté la película 1D y sus límites analíticos. Hoy muestro la sección 3: cómo generalicé el modelo a una EDP en dos dimensiones, cómo la resolví y verifiqué, y cómo se compara con datos experimentales de tres fuentes independientes. Al final, lo que esto implica para un simulador de columnas como el de mi magíster.

## 2. Las cuatro observaciones, respondidas  (~25 s)

Empiezo por las cuatro observaciones del avance, porque ordenan todo lo que sigue. Ahora hay datos tabulados de tres laboratorios. Se resuelve la EDP completa y las fórmulas cerradas quedan solo como comparación. El supuesto isotérmico está cuantificado. Y el modelo pasó de una película 1D estacionaria a una película 2D con convección, tres especies y reacción reversible.

## 3. Un artículo ancla y dos validaciones  (~33 s)

El artículo ancla es Luo y coautores, 2015. Su suplemento trae, para cada experimento de pared mojada, todas las variables: coeficientes, solubilidad, difusividad y flujo. Además, ellos resuelven un modelo de penetración, así que hay resultados de modelo que reproducir. Para validar de forma independiente uso el chorro laminar de Aboudheir, otro aparato y otro laboratorio, y la pared mojada de Dugas, que llega a 100 °C. La regla es no validar con los datos usados para ajustar.

## 4. Película laminar reactiva en (y, z)  (~45 s)

Este es el modelo. Para cada especie, el transporte convectivo en la dirección del flujo z se equilibra con la difusión normal a la interfase y con la reacción. La velocidad es la parábola de Nusselt en la pared mojada y un flujo pistón en el chorro. La reacción es reversible: el término inverso se calibra para que la velocidad sea cero en el seno. En la interfase hay una condición de Robin con la resistencia del gas; la MEA y los productos no son volátiles; la pared es impermeable; y el líquido entra en equilibrio. Es parabólica en z, que hace el papel del tiempo.

## 5. Método de líneas: volúmenes finitos + BDF  (~39 s)

Como la ecuación es parabólica en z, uso el método de líneas: discretizo en y con volúmenes finitos conservativos y queda un sistema de EDO en z. La dificultad son las escalas: la zona de reacción mide décimas de micrón dentro de una película de 240 micrones, así que la malla se estira exponencialmente hacia la interfase. El flujo interfacial usa un gradiente de tres puntos de segundo orden combinado con la condición de Robin. El sistema es muy rígido, por eso integro con BDF implícito y un Jacobiano disperso en banda.

## 6. ¿Cuántos nodos bastan? Refinamiento con β fijo  (~34 s)

Para decidir cuántos nodos bastan, fijo el parámetro de estiramiento y duplico N, de modo que el mapeo de la malla no cambie. El error frente a la extrapolación de Richardson cae con pendiente menos dos: el orden observado es 2,00, igual al formal. Con 120 celdas el error de discretización es menor que 0,1 por ciento, muy por debajo de la incertidumbre experimental. En z, BDF controla el error con tolerancia relativa de 10 a la menos 7.

## 7. El solver reproduce las soluciones exactas  (~32 s)

Antes de comparar con datos, verifiqué el código contra soluciones exactas. Sin reacción reproduce Higbie. Con reacción de primer orden coincide con la solución de Danckwerts en cinco décadas de Hatta. Con reacción instantánea tiende al E infinito exacto de penetración. En la película de Nusselt con contacto largo, el Sherwood local tiende a 3,41, el valor clásico de la película descendente. Y el balance global de CO2 cierra a 10 a la menos 10.

## 8. DeCoursey falla si E∞ se define mal  (~42 s)

Esta figura responde a la segunda observación. Los puntos son la EDP exacta, la línea discontinua es DeCoursey y la gris es Hatta. Hatta solo funciona mientras Hatta es mucho menor que E infinito. DeCoursey, la fórmula que usa occs, subestima hasta 29 por ciento si E infinito se calcula con la fórmula de película, porque con difusividad de MEA igual a la mitad de la del CO2 el límite de penetración es 1,4 veces mayor. Con el E infinito de penetración, el error baja a 5 por ciento. Es un hallazgo directo para el simulador del magíster.

## 9. La MEA se agota en la interfase  (~44 s)

Este es un resultado típico: un punto de Luo con carga 0,4 y 14 kilopascales de fuerza impulsora. A la izquierda, el CO2 libre penetra menos de un micrón: toda la reacción ocurre muy cerca de la interfase, dentro de una película de 240 micrones. A la derecha, la MEA libre cae a 30 por ciento del seno en la interfase a la salida. Si la MEA se agota así, la hipótesis de pseudo-primer orden con la que se interpretaron los datos no se cumple. En los 72 puntos, la MEA interfacial va de 16 a 98 por ciento según la fuerza impulsora.

## 10. Luo 2015: reproducción, discrepancia y conciliación  (~48 s)

Comparación con el artículo. En el panel a reproduzco el resultado de Luo con su fórmula de pseudo-primer orden y su cinética: 8,6 por ciento de error medio; ellos reportan entre 11 y 14. En el panel b resuelvo la EDP completa con la misma cinética: el flujo cae 15 por ciento en promedio, sobre todo a carga 0,3 y 0,4. La discrepancia es sistemática y tiene una causa física: el agotamiento de MEA de la lámina anterior. En el panel c re-ajusto un solo parámetro, un factor sobre k2, con la EDP: el sesgo desaparece y el error medio queda en 13 por ciento, igual al de su propio modelo de penetración.

## 11. El k₂ que se extrae con pseudo-1.er orden es aparente: el intrínseco es 1,63 veces mayor  (~41 s)

La conclusión de la comparación es esta. Luo obtuvo su k2 suponiendo que la MEA no se agota. Como sí se agota, la fórmula atribuye la caída del flujo a una reacción más lenta, y el k2 resultante es aparente. Con la EDP, el k2 intrínseco es 1,63 veces mayor. Un detalle más: en esta pared mojada, el perfil parabólico de Nusselt y el flujo pistón de penetración difieren en menos de 0,05 por ciento, porque el CO2 penetra unos pocos micrones. La hipótesis de penetración de Luo era correcta; la de pseudo-primer orden no.

## 12. Chorro laminar: otro aparato, otro laboratorio  (~44 s)

Ahora la prueba independiente: el chorro laminar de Aboudheir, con contactos de 2 a 14 milisegundos y CO2 puro. Ningún dato de aquí entró al ajuste. Con el k2 re-ajustado y el mismo solver, ahora en flujo pistón, la EDP predice los flujos con 9 por ciento de error medio y sesgo de más 2 por ciento hasta carga 0,3. A la izquierda se ve que reproduce la débil dependencia con el tiempo de contacto, típica de reacción rápida. Los círculos grises, a carga 0,47, quedan 50 por ciento abajo: es el límite de la especiación agrupada, que muestro en dos láminas.

## 13. Cinética y modelo deben ser consistentes  (~35 s)

Esta tabla resume la lección práctica. La cinética aparente funciona con la fórmula aparente, porque los errores se compensan. La cinética intrínseca funciona con la EDP, o con DeCoursey si E infinito se define con penetración. Las combinaciones cruzadas fallan en 20 por ciento, en uno u otro sentido. Para el simulador de la tesis, la recomendación es usar el k2 intrínseco con DeCoursey y E infinito de penetración, sin necesidad de resolver la EDP en cada celda de la columna.

## 14. Válido hasta α ≈ 0,42 y 25–70 °C  (~42 s)

Esta figura muestra calculado sobre medido en función de la carga para los tres conjuntos. Hasta carga 0,4 los puntos caen en la banda de más o menos 20 por ciento, salvo algunos de Dugas a 40 grados y baja carga, que son altos frente a los otros laboratorios. Sobre 0,42 el modelo subpredice mucho: con carga cercana a 0,5 la MEA libre calculada como uno menos dos alfa casi desaparece, y en la realidad el bicarbonato libera MEA. A 80 y 100 grados extrapolo la cinética fuera de su rango. Ambos límites quedan como extensión para el informe.

## 15. Bitácora numérica y de datos  (~39 s)

La rúbrica pide los problemas de ejecución. Los más importantes fueron de datos y no numéricos. La columna LMPCO2 de Luo resultó ser la fuerza impulsora y no la presión del gas; lo detecté porque la EDP se desviaba 50 por ciento justo donde P estrella es grande. La tabla de 1 molar del suplemento tiene filas inconsistentes, que filtré con un criterio objetivo. En lo numérico, la rigidez y la singularidad en la entrada se resolvieron con BDF, un primer paso muy pequeño y una ecuación extra para el flujo medio.

## 16. Mapa de error y condiciones del remolcador  (~39 s)

Como extensión, barrí el plano Hatta-E infinito con 143 corridas de la EDP. A la izquierda, DeCoursey con E infinito de película: la banda azul de error está justo sobre la diagonal donde caen los datos y las condiciones de una columna real. A la derecha, con E infinito de penetración, el mapa queda prácticamente blanco. Las estrellas son tope, medio y fondo de la columna del remolcador. En el fondo rico, la hipótesis de pseudo-primer orden sobreestima el flujo en 30 por ciento, lo que subdimensionaría la altura de esa sección.

## 17. La interfase se calienta menos de 2,5 K  (~46 s)

Tercera observación: el perfil de temperatura de la columna que mostré en el avance tiene un máximo. A escala de película, el calor de reacción se libera en el primer micrón, pero como el número de Lewis es cercano a 100, se reparte en una capa térmica cien veces más gruesa. La cota superior del calentamiento interfacial es 2,4 kelvin en el chorro y 0,3 en la columna del remolcador, es decir, menos de 3 por ciento en el flujo. El máximo de temperatura de la columna es un balance de energía a escala de columna, que se trata con propiedades locales; la película puede tratarse como isotérmica.

## 18. Qué deja el proyecto y qué falta  (~38 s)

Para cerrar. El solver 2D está verificado con orden dos y cuatro soluciones exactas. Reproduje el artículo y concilié la discrepancia: el k2 extraído con pseudo-primer orden es aparente. Con el k2 intrínseco, el modelo predice datos independientes de chorro laminar con 9 por ciento de error y sin sesgo. Para el simulador del magíster, la recomendación es concreta: cinética intrínseca con DeCoursey y E infinito de penetración. Para el informe quedan la ecuación de energía acoplada, la especiación con bicarbonato y dos conjuntos de datos más. Muchas gracias.

## 19. Bibliografía citada  (~9 s)

Referencias principales. El código, los datos transcritos y el documento con todas las ecuaciones etiquetadas quedan en el repositorio del proyecto.

---
Total ≈ 1641 palabras ≈ 11.7 min a 140 palabras/min.
