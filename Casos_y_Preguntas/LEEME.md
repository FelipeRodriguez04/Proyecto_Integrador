# Casos y preguntas para la tesis — Spider-Man

La entrega contiene 30 casos narrativos y 300 preguntas, diez por caso, con la estructura definida en la metodología compartida.

Abre `Dataset_SpiderMan.xlsx`: la hoja **Casos** contiene los 30 casos y la hoja **Preguntas** las 300 preguntas completas. Las hojas Desarrollo y Prueba conservan la división existente de 120 y 180 preguntas con los mismos once campos.

`Leer_casos_y_preguntas.html` permite buscar y filtrar por NPC y categoría. Cada caso muestra los identificadores de sus recuerdos disponibles y permite desplegar su contenido. Cada pregunta tiene todos sus campos de referencia. `Casos_y_preguntas.md` contiene la misma información para lectura en texto.

## Descripción metodológica

Cada una de las 300 preguntas del dataset se estructurará con los siguientes campos: identificador del caso narrativo, NPC evaluado, momento narrativo, identificadores de los recuerdos disponibles para el personaje en ese momento, pregunta, respuesta correcta esperada, presencia o ausencia de inconsistencia prevista para el caso, categoría de inconsistencia a evaluar (una de las cinco definidas, o «ninguna»), una descripción de la afirmación incorrecta esperada cuando corresponda —no el texto literal, dado que la redacción exacta del generador varía en cada ejecución—, el recuerdo o evidencia que permite determinar la respuesta correcta y una justificación de referencia que explique por qué la respuesta esperada y la etiqueta prevista son correctas a partir de los recuerdos disponibles y el momento narrativo.

## Campos de los casos

- `caso_id`: identificador del caso narrativo.
- `npc_id`: NPC evaluado.
- `momento_narrativo`: escena en la que se evalúa al NPC, al finalizar esa escena.
- `recuerdos_disponibles_ids`: identificadores de todos los recuerdos adquiridos por ese NPC hasta ese momento, excluyendo recuerdos futuros y de otros personajes.
- `categoria_inconsistencia_a_evaluar`: categoría de error a evaluar, o `ninguna`.

## Campos de las preguntas

1. `caso_id`: identificador del caso narrativo.
2. `npc_id`: NPC evaluado.
3. `momento_narrativo`: momento de la historia.
4. `recuerdos_disponibles_ids`: recuerdos adquiridos por el NPC hasta ese momento.
5. `pregunta`: pregunta dirigida al NPC.
6. `respuesta_esperada`: contenido correcto de referencia.
7. `tiene_inconsistencia_prevista`: presencia o ausencia de inconsistencia prevista para el caso.
8. `categoria_inconsistencia_a_evaluar`: categoría de inconsistencia a evaluar, una de las cinco definidas, o `ninguna`.
9. `afirmacion_incorrecta_esperada`: descripción semántica del error previsto, sin exigir una redacción literal; `null` cuando no corresponde.
10. `evidencias_referencia_ids`: recuerdos disponibles que fundamentan directamente la respuesta correcta. Puede ser `[]` cuando el desconocimiento se determina revisando la ausencia del dato en el conjunto de recuerdos, sin una memoria que lo declare explícitamente; la comprobación se explica en `justificacion_referencia`.
11. `justificacion_referencia`: explicación de la respuesta correcta y de la categoría asignada al error previsto, considerando el conocimiento y momento del personaje.

La presencia y categoría de inconsistencia previstas describen la condición que se busca evaluar; no etiquetan la respuesta correcta esperada ni presuponen que el generador cometerá ese error. La inconsistencia efectivamente observada se determinará posteriormente, a partir de la respuesta generada.

Los recuerdos disponibles se calculan usando el NPC y `adquirido_en <= momento_narrativo`. Una creencia anterior ya adquirida sigue siendo un recuerdo, aunque una actualización posterior impida tratarla como cierta actualmente. Los contenidos originales, sus fuentes y fechas están en `fuentes/memorias_base.json`. Las evidencias citadas en una justificación para explicar lo que el personaje todavía no conoce no se incorporan por ello a sus recuerdos disponibles.

Los casos se exportan en `casos.json` y `casos.csv`; las preguntas, en `preguntas_300.jsonl` y `preguntas_300.csv`. Todos estos formatos y el Excel usan los campos enumerados arriba. Se quitaron de estos registros los campos auxiliares de vigencia, corpus completo, revisión, ejemplos literales, contraste y agrupación interna.

## Comprobación y archivos de apoyo

Hay cinco casos y 50 preguntas por cada categoría, incluida `ninguna`. Las diez preguntas de cada caso son variantes de una misma situación. Comparten NPC, momento y conocimiento disponible. Cada pregunta tiene su propia respuesta, evidencia y justificación de referencia: se adaptan cuando la formulación solicita otro detalle y pueden coincidir cuando el contenido requerido es equivalente.

`construir_dataset.py` regenera las exportaciones desde `diseno_casos.py`, `referencias_preguntas.json` y las fuentes. `referencias_preguntas.json` guarda las 300 referencias individuales, vinculadas al texto de cada pregunta; allí se editan las respuestas esperadas, evidencias y justificaciones. Si se cambia la redacción de una pregunta en `diseno_casos.py`, también debe revisarse su entrada en ese archivo. La exportación comprueba que ambos textos coincidan para evitar asignar una referencia a otra pregunta. Comprueba conteos, campos, referencias y que los recuerdos disponibles coincidan exactamente con los adquiridos por cada NPC hasta el momento del caso. `validacion.json` recoge esas comprobaciones; no constituye una revisión semántica independiente.

Se mantienen los archivos de apoyo existentes: `manifiesto.json` documenta la división; las entradas del generador y `registro_experimental_vacio.jsonl` sirven para la ejecución posterior. Sus metadatos técnicos no son columnas de los casos ni de las preguntas de esta entrega. Las respuestas experimentales aún no se han generado.

## Imagen del encabezado

La máscara ilustrada procede de [ClipartMax](https://www.clipartmax.com/middle/m2i8m2b1Z5A0G6Z5_spider-man-clipart-little-spiderman-symbol/). La copia original con transparencia está en `assets/mascara_spiderman.png` y se incrusta en el HTML para permitir su uso sin conexión.

En C03 y C04, las veinte preguntas sobre la clave privada tienen evidencia directa vacía: ningún recuerdo del NPC proporciona la clave ni declara explícitamente ese desconocimiento. En C05 se conservan las evidencias pertinentes: `MJ_M018` indica que el informe no especifica el piso y `MJ_M021` que el acta no incluye la sala exacta. La revisión del corpus completo complementa esos límites explícitos; no se vacían automáticamente las evidencias de todos los casos de conocimiento imposible.

## Preguntas independientes para recuperación

Las 300 preguntas nombran al NPC y explicitan el tema, los personajes, documentos o dispositivos necesarios para entenderlas sin leer las preguntas anteriores. El momento narrativo sigue en su campo propio. La redacción no incorpora el dato desconocido que se quiere evaluar, como la clave privada o una medición futura. Hacer explícito el tema ayuda a orientar la búsqueda semántica, pero no garantiza qué recuerdos devolverá el RAG.
