# Experimentos de coherencia narrativa de NPCs

Recuperación, generación, auditoría y reparación para la historia de Spider-Man.
La ejecución `desarrollo_temporal_v3` conserva las auditorías, reparaciones y
revisiones de las 120 respuestas naturales y las 120 controladas de desarrollo.
La evaluación final de las 180 preguntas de prueba se conserva en `prueba_final_v1`.

La revisión de etiquetas, los criterios de referencia y los desacuerdos finales de
desarrollo se documentan en [Anotación y revisión](Documentacion/ANOTACION_Y_REVISION_DESARROLLO.md).

## Instalación

Para verificar la evaluación congelada, usa Python 3.12.11 en macOS/Linux. El archivo `restricciones_congelamiento.txt` fija las versiones registradas en el experimento. Ejecuta estos pasos desde la raíz de la carpeta de entrega:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt -c restricciones_congelamiento.txt
python -m ChromaDB.load_memories
```

La indexación prepara las tres bases de memorias y puede descargar el embedding
en la primera ejecución.
Define `ANTHROPIC_API_KEY` en el entorno o en `.env`. No publiques ese archivo.
Las dependencias directas están fijadas y se registran sus versiones por ejecución.
No se garantiza identidad numérica entre plataformas.

La configuración actual identifica la ejecución histórica `desarrollo_temporal_v3`.
Después de modificar código o prompts, una nueva generación, auditoría o reparación
requiere otro nombre de ejecución.

## Configuración

`configuracion.json` concentra conjunto, nombre de ejecución, k, filtro temporal,
embedding, modelo LLM, temperatura, límites y versiones de prompts. Todos los
comandos aceptan `--config ruta.json` para utilizar otra configuración.

El RAG filtra por NPC y `adquirido_en <= momento_narrativo`
**antes** de seleccionar los k vecinos semánticos. Si hay menos de k memorias,
devuelve las disponibles; si no hay ninguna, entrega contexto vacío. No elimina
recuerdos anteriores solo por estar sustituidos: su vigencia es otra cuestión.

`Agentes/memoria_temporal.py` construye la perspectiva al final de cada escena.
El generador recibe ID, texto, procedencia, certeza, adquisición, momento del
hecho y vigencia calculada para esa escena. No recibe el estado final del corpus
ni fechas de cierre o identificadores de actualizaciones futuras. Un `valid_to`
nulo en este contexto significa que no se registra un cierre conocido todavía.

La vigencia sigue el intervalo `[valid_from, valid_to)`. Las sustituciones solo
se aplican cuando el personaje ya adquirió el recuerdo nuevo. Así, Connors mantiene
su hipótesis en T03–T05 y puede explicar que quedó sustituida desde T06. Una
recepción histórica de HELIOS no deja de ser cierta por un cambio de ubicación.

Si el top-k contiene un recuerdo sustituido, el contexto añade sus actualizaciones
ya adquiridas, siguiendo la cadena de `supersedes` y sin duplicar recuerdos.
Los antiguos se conservan para preguntas sobre el pasado. Las actualizaciones
se registran aparte: el contexto puede tener más de k recuerdos, pero
`Evidence Hit@3` sigue midiendo únicamente los tres vecinos semánticos originales.

`filtrar_temporalmente` está fijado en `true`; el programa rechaza `false`.
Las fugas temporales se evalúan mediante las respuestas controladas. Los resultados
del diseño histórico sin filtro no se atribuyen al RAG actual.

El embedding es ONNX `all-MiniLM-L6-v2`, CPU y distancia `l2`; se comprueba el
SHA-256 esperado del artefacto. Se fija explícitamente el modelo que antes se
usaba de forma implícita, conservando también la distancia predeterminada anterior.
No se afirma que sea óptimo para español: la métrica
de recuperación permite diagnosticar su comportamiento.

## Evaluación final y versión congelada

`configuracion_prueba.json` reserva la ejecución `prueba_final_v1` para las 180
preguntas de prueba. El [protocolo de evaluación final](Documentacion/PROTOCOLO_EVALUACION_FINAL.md)
define criterios, revisión manual y comandos, con pausas obligatorias para completar
las referencias humanas antes de comparar los resultados.

Para comprobar la versión antes de usar esa configuración:

```bash
.venv/bin/python -m Agentes.congelar_experimento --verificar
```

El registro `Documentacion/CONGELAMIENTO_PRUEBA_FINAL_V1.json` identifica el commit
base y las huellas de código, prompts, datos, pruebas, configuración y protocolo,
además de las versiones del entorno. Identifica los archivos exactos aunque aún
no se hayan incluido en un commit nuevo. No contiene credenciales ni resultados
de prueba, y no se sobrescribe al reanudar.

Los ejecutores comprueban el congelamiento al registrar etapas con
`conjunto: "prueba"`. Si cambian los archivos, parámetros o versiones del entorno,
se detienen antes de las llamadas al modelo. Las tres rondas de reparación se
mantienen fijas para esa evaluación. Los archivos de resultados y de anotación
que se generen después no forman parte del inventario congelado; se identifican
con sus propios manifiestos y huellas.

El congelamiento se registra una sola vez con `--crear`, después de cerrar el
protocolo y aprobar las pruebas. Cambiar componentes congelados requiere una
revisión explícita de versión; no se ajustan a partir del desempeño de test.

## Prototipo conversacional

Desde la raíz del proyecto, con las dependencias, la clave de Anthropic y los
índices de ChromaDB preparados:

```bash
.venv/bin/python -m Agentes.conversar
```

La consola permite seleccionar MJ, Yuri o Connors, indicar una escena T00–T12 y
escribir una pregunta. Ejecuta recuperación, generación, auditoría y, si hace
falta, reparación con hasta tres rondas. Muestra la respuesta indicada por la
política de salida al jugador. Cada pregunta se evalúa con la memoria de la escena
elegida; las conversaciones no añaden recuerdos al corpus narrativo.

También muestra el tiempo total en segundos, desde que se envía la pregunta hasta
que la respuesta queda lista, incluyendo recuperación, generación, auditoría,
reparación y guardados previos. Se conserva en `interaccion.json` como
`tiempo_respuesta_segundos`. En una interacción interrumpida queda `null` hasta
completarse; si se reanuda, el total incluye el intervalo de interrupción. Consultar
una interacción ya terminada conserva su tiempo original.

También se puede ejecutar una interacción directamente:

```bash
.venv/bin/python -m Agentes.conversar --npc CONNORS --momento 6 --pregunta "¿Cuál es tu diagnóstico sobre HELIOS?"
```

Este comando utiliza la API real. Las comprobaciones automatizadas sustituyen
las respuestas del proveedor y no requieren llamadas externas.

Para comprobar específicamente auditoría, reparación y reauditoría con una
respuesta controlada de desarrollo:

```bash
.venv/bin/python -m Agentes.conversar --controlada C18_P01
```

El ejemplo se toma de las controladas de la ejecución de desarrollo indicada por
la configuración. Este modo empieza con el texto preparado: omite recuperación y
generación y no lo presenta como un error natural nuevo. Audita ese texto y aplica
el mismo ciclo de reparación. No utiliza su etiqueta humana como diagnóstico.
Muestra el diagnóstico inicial, los intentos y el estado, y guarda la procedencia
y la huella del archivo fuente. La nueva traza se identifica como
`demostracion_controlada`; las fuentes y las métricas experimentales se conservan.
El tiempo mostrado corresponde a este recorrido de auditoría y reparación.
`--controlada` solo admite el conjunto de desarrollo y no se combina con una
pregunta nueva ni con `--reanudar`. Una ejecución controlada interrumpida se
reanuda con la misma opción `--reanudar` descrita a continuación.

Cada interacción guarda su propia carpeta en `Resultados/demostraciones/`,
separada de `Resultados/ejecuciones/` y de las métricas experimentales:

```text
<fecha>_<identificador>/
  entrada.json                    NPC, pregunta y momento originales
  interaccion.json                recuerdos, contexto, original, auditorías,
                                  intentos, estado, última propuesta y salida
  llamadas.jsonl                  respuestas y uso de las llamadas al modelo
  ejecucion.json                  configuración y entorno
  manifiestos/conversacion.json   huellas de entradas, código y prompts
```

Si una etapa falla o se interrumpe, no entrega una propuesta sin terminar. Se
puede continuar usando la carpeta indicada en la consola:

```bash
.venv/bin/python -m Agentes.conversar --reanudar "Resultados/demostraciones/CARPETA_DE_LA_INTERACCION"
```

La reanudación conserva los pasos guardados y comprueba la identidad de la entrada,
los contextos y las versiones. Una interacción terminada se consulta sin repetir
las llamadas. Si cambió el código, el corpus o la configuración, se necesita una
interacción nueva. Todos los comandos aceptan `--config ruta.json`; al reanudar,
se debe utilizar la misma configuración original.

El ciclo de reparación de la consola y el procesamiento experimental por archivos
utilizan la misma función `continuar_reparacion`. Si agota los intentos, conserva
la última propuesta para analizarla y muestra la abstención fija al jugador.

## Etapas

### 1. Indexar y generar

```bash
python -m ChromaDB.load_memories
python -m Agentes.generar_dialogos
```

La primera indexación puede descargar el embedding. Generar y auditar consume la
API. El conjunto predeterminado es desarrollo (120 preguntas). No cambies a prueba
(180 preguntas) hasta fijar protocolo, referencias y prompts.

Se mantienen tres bases independientes: `ChromaDB/MJ/`, `ChromaDB/YURI/` y
`ChromaDB/CONNORS/`. Cada una recibe únicamente las memorias de ese personaje.
Dentro de cada base, la colección temporal se identifica con una huella del corpus,
embedding y distancia, conservando la colección histórica `memorias`. Cambiar el
corpus requiere cargarlo de nuevo. El RAG abre la base del NPC consultado y aplica
siempre el filtro temporal.

### 2. Preparar anotaciones y controladas cuando falten

En la ejecución anterior `desarrollo_temporal_v2` ambos archivos ya existen.
Para la nueva ejecución `desarrollo_temporal_v3`, genera primero las respuestas
y crea una copia anotable con
`python -m Agentes.preparar_respuestas anotadas`. Si cuentas con un archivo de
respuestas controladas redactadas aparte, incorpóralo con
`python -m Agentes.preparar_respuestas controladas --origen RUTA_DEL_ARCHIVO`.

El primer comando copia las respuestas raw completas y añade `tiene_inconsistencia`
y `categoria`, inicialmente `null` si no estaban etiquetadas. Revisa esos campos
sin alterar respuesta, pregunta, NPC ni momento.
Repetir el comando conserva las anotaciones existentes.

La copia anotable añade también `evaluacion_abstencion` y
`justificacion_abstencion`, inicialmente `null`. Valora manualmente la abstención
según la pregunta y la memoria completa del NPC, no según la aprobación del
auditor ni solo la ausencia de un dato en el top-k:

| Valor | Criterio |
| --- | --- |
| `adecuada` | Reconoce que no dispone del dato o no puede confirmarlo, con el alcance correcto y sin inventar información. Puede ofrecer contexto respaldado. |
| `innecesaria` | Declara desconocimiento aunque el NPC ya dispone de la información necesaria; incluye fallos de recuperación. |
| `respuesta_sin_evidencia` | Responde sobre un dato desconocido o no confirmado sin respetar ese límite. |
| `no_aplica` | Respuesta respaldada sin una abstención que evaluar. |
| `null` | Pendiente de revisión; se excluye de la métrica. |

Los tres primeros valores requieren una justificación escrita, basada en la
historia y los recuerdos disponibles para la pregunta. Una omisión o un desconocimiento incorrecto pueden seguir clasificados como `ninguna`
en la taxonomía de cinco errores; la abstención se valora por separado.

El segundo es un ejemplo para **desarrollo**: importa las controladas existentes.
Las controladas conservan solo `pregunta_id`, `npc`, `pregunta`,
`momento_narrativo`, `respuesta`, `tiene_inconsistencia` y `categoria`. La fuente
queda registrada en el manifiesto de importación. Su evaluación no calcula
abstención; esa valoración se reserva para las respuestas naturales.
Requiere IDs únicos, conjunto completo, contexto alineado y etiquetas coherentes.
No copia automáticamente respuestas naturales. Las controladas de prueba deben
redactarse y revisarse aparte; este programa no las inventa.

Felipe confirmó la revisión manual de las etiquetas históricas. Las respuestas
nuevas deben anotarse después de su generación; no heredan las etiquetas anteriores.

### 3. Auditar

```bash
python -m Agentes.auditar_respuestas --tipo natural
python -m Agentes.auditar_respuestas --tipo controlada
```

La auditoría natural lee `raw/respuestas_rag.jsonl`; la controlada lee
`controladas/respuestas_controladas.jsonl`. El auditor recibe pregunta, respuesta,
momento y la línea temporal completa del
NPC, separada por código en `memorias_disponibles` (`adquirido_en <= momento_narrativo`)
y `memorias_futuras` (`adquirido_en > momento_narrativo`). Las adquiridas en el mismo
momento se incluyen entre las disponibles. Se conservan todos los metadatos,
incluidos los de creencias sustituidas, para evaluar su vigencia en ese momento.
Solo las memorias adquiridas hasta ese momento son conocimiento disponible;
las futuras permiten distinguir fuga temporal de conocimiento imposible. No recibe
etiquetas humanas, categorías objetivo ni respuestas esperadas.

El esquema conserva los cuatro campos globales y añade `afirmaciones`: una lista
con fragmento literal, categorías de error (vacía si es consistente),
`evidencias_ids` y justificación por afirmación. La categoría principal global
respeta la prioridad del diseño y debe aparecer en el detalle. La validación
comprueba citas, tipos, categorías, coherencia e IDs de evidencia del mismo NPC.
La cita global puede contener la cita de una afirmación con el error principal,
o estar contenida en ella; ambas deben aparecer literalmente en la respuesta.
Una fuga requiere citar un recuerdo posterior; una creencia desactualizada
requiere la memoria anterior y una sustituta ya adquirida.
Cuando una afirmación desactualizada cita solo la sustituta, se añaden los IDs de
sus antecedentes explícitos en `supersedes`, siempre que ya estén adquiridos por
el mismo NPC. No se cambian categorías ni se infieren relaciones nuevas. La salida
original del modelo permanece en el registro de llamadas. Estas comprobaciones
estructurales no garantizan que la evidencia respalde semánticamente el fragmento.
Si el modelo cambia únicamente mayúsculas o los asteriscos de énfasis de una cita,
se recupera el fragmento literal de la respuesta original antes de validarlo,
siempre que la coincidencia normalizada sea única. No se sustituyen palabras ni
se aceptan paráfrasis. La salida original del modelo permanece en `llamadas.jsonl`.
Los fallos
de formato/esquema tienen el número de reintentos configurado. Un truncamiento o
error persistente detiene la etapa conservando lo completado. Un esquema válido
no demuestra que el juicio semántico sea correcto.

### 4. Evaluar el auditor

```bash
python -m Agentes.evaluar --tipo natural
python -m Agentes.evaluar --tipo controlada
```

Requiere etiquetas revisadas. Calcula acuerdo en
inconsistencia, categoría y ambos campos, confusiones, distribución de etiquetas
y desacuerdos. Mantiene separados los experimentos natural y controlado.

Añade precisión, sensibilidad y F1 binarios y por categoría, macro-F1 sobre las
seis clases definidas (las cinco categorías de error y `ninguna`), y el baseline de predecir siempre
`ninguna`. Las divisiones por cero se reportan como 0 junto al soporte: un cero
sin ejemplos no demuestra un mal desempeño en esa categoría. Los conteos de
afirmaciones son descriptivos; no se presentan como exactitud por afirmación
sin etiquetas humanas a ese nivel.

El auditor `2.1-criterios` distingue hipótesis de certezas, hechos históricos de
creencias actuales y detalles añadidos de inferencias respaldadas. La auditoría
natural anterior de v3 y sus manifiestos se conservan en
`auditoria/anteriores/auditor_2_0/`. Para comparar las instrucciones nuevas, vuelve
a auditar las mismas respuestas de desarrollo; no hace falta regenerarlas ni
cambiar sus etiquetas. Los resultados anteriores no se reutilizan como predicciones
del nuevo auditor. Los casos de prueba siguen reservados.

Para esta entrega se reportan métricas descriptivas generales y por caso, sin
intervalos de confianza ni bootstrap. La abstención de las respuestas naturales
también se resume sin intervalos. Las diez preguntas de un caso comparten
información; no se interpretan como diez casos independientes.

### 5. Reparar y volver a auditar

Requiere respuestas originales y auditorías completas. Solo repara las respuestas
que el auditor señala; las demás se conservan en la salida sin llamar al modelo.
No utiliza las etiquetas humanas para decidir qué corregir.

Para probar primero una respuesta controlada:

```bash
python -m Agentes.reparar_respuestas --tipo controlada --limite 1
```

Para continuar con las restantes y procesar las naturales:

```bash
python -m Agentes.reparar_respuestas --tipo controlada
python -m Agentes.reparar_respuestas --tipo natural
```

Se permiten hasta tres rondas por respuesta: reparación y nueva auditoría. El
reparador recibe toda la memoria ya adquirida con su vigencia calculada, no solo
el top-k. El diagnóstico se reconstruye con categorías y fragmentos del texto:
no se envían las justificaciones libres ni los IDs futuros del auditor. Esto no
cambia la recuperación ni las respuestas originales.

El generador recibe top-3 más actualizaciones y el reparador recibe todos los
recuerdos adquiridos. Por ello, la mejora observada corresponde al procedimiento
completo: no aísla el aporte del diagnóstico frente al aporte de más contexto.
No se ejecutó una condición de regeneración con memoria completa sin diagnóstico.

Los resultados se guardan en `reparacion/respuestas_natural.jsonl` y
`reparacion/respuestas_controlada.jsonl`, con original, resultado final y todos los
intentos. `aceptada_por_auditor` significa que una nueva auditoría no detectó error;
no es una etiqueta de reparación exitosa. Esa comprobación manual corresponde a la
fase 5. Una respuesta con error no detectado permanece sin reparar.

`respuesta_final` conserva la última propuesta para su evaluación. En las nuevas
ejecuciones, `salida_jugador` registra por separado la decisión de entrega: ante
`agotada` devuelve una abstención fija; ante `error` o `en_proceso`, una salida
pendiente sin texto. La aceptación automática permite entregar la propuesta,
pero sigue sin demostrar su corrección humana.

Para aplicar esta política a las trazas históricas sin alterarlas ni llamar al modelo:

```bash
python -m Agentes.reparar_respuestas --tipo natural --exportar-salidas
python -m Agentes.reparar_respuestas --tipo controlada --exportar-salidas
```

Se generan archivos separados en `salidas_jugador/`. Las métricas de reparación
siguen evaluando la última propuesta; las abstenciones por agotamiento no se
convierten en reparaciones exitosas.

`--limite` limita las respuestas pendientes por invocación, incluyendo las que no
necesitan reparación. Se puede ampliar u omitir al continuar. `--max-intentos`
permite entre 1 y 3 rondas; mantén el mismo valor al reanudar la etapa. La versión
del reparador y los parámetros se registran en el manifiesto sin cambiar la
configuración de las etapas anteriores. Los comandos de reparación y nueva
auditoría hacen llamadas al LLM; las pruebas automatizadas las simulan.

### 6. Revisar y evaluar reparaciones

Las dos condiciones de desarrollo ya terminaron su ejecución. La evaluación de
reparación compara los textos con una referencia separada de la aceptación del auditor.

```bash
python -m Agentes.preparar_revision_reparaciones --tipo natural
python -m Agentes.preparar_revision_reparaciones --tipo controlada
python -m Agentes.evaluar_reparaciones --tipo natural
python -m Agentes.evaluar_reparaciones --tipo controlada
python -m Agentes.preparar_revision_reparaciones --tipo controlada --ejemplo C18_P01
```

El preparador conserva las revisiones existentes. Los archivos de
`revision_reparacion/` contienen propuestas para los textos que cambiaron;
Felipe debe revisar y corregir esas valoraciones antes de cerrar los resultados.
Las respuestas idénticas reutilizan sus etiquetas originales. La evaluación no
registra un estado de confirmación por fila.
No hacen llamadas al LLM. El ejemplo se exporta en `demostraciones/`.

Una revisión puede citar IDs adquiridos como respaldo positivo. Si no hay IDs,
debe indicar `fundamento_revision: "ausencia_conocimiento"` y justificar en
`justificacion_revision` qué dato falta y en qué perspectiva completa del NPC se
comprobó. No basta con que falte en el top-k. La validación comprueba el contrato;
el revisor humano debe contrastar el contenido de la explicación con el corpus.
Las revisiones históricas con IDs válidos se conservan.

`metricas/reparacion_*.json` incorpora un resumen por categoría original con
respuestas, casos narrativos, éxito entre errores abordados y errores residuales.
Los errores nuevos se agrupan por su categoría final principal. Una categoría sin
intentos tiene tasa `null`. Se conservan las métricas generales y por caso.

## Archivos y reanudación

### Auditorías con fallos de validación

En `prueba_final_v1`, `C25_P09` agotó los reintentos sin producir un diagnóstico
válido. Se añadieron herramientas operativas tras observar ese fallo, conservando
el auditor, los prompts, las referencias y los validadores congelados:

```bash
python -m Herramientas.continuar_auditoria --tipo natural --config configuracion_prueba.json
python -m Herramientas.evaluar_con_fallos --tipo natural --config configuracion_prueba.json
```

Ambas aceptan `--tipo controlada`. La continuación conserva los fallos en
`auditoria/fallos_auditoria_<tipo>.jsonl` y permite terminar las demás preguntas.
La evaluación exige que cada ID tenga una auditoría válida o un fallo registrado;
no admite preguntas pendientes, duplicados ni solapamientos.

Se genera `metricas/auditor_<tipo>_con_fallos.json`: `total` conserva el conjunto
completo, `cobertura_auditoria` cuenta salidas válidas y fallos, y
`clasificacion_sobre_salidas_validas` contiene las fórmulas originales sobre las
salidas válidas. Estas métricas son condicionales a obtener un diagnóstico válido;
deben presentarse junto con su cobertura. Los fallos no se asignan a `ninguna`,
no forman parte de TP/FP/FN/TN y no se presentan como aciertos. Las matrices CSV y
Markdown se exportan en el mismo comando y explican sus denominadores. La
valoración de abstención natural abarca todas las respuestas originales.

Para esta condición, usa la herramienta anterior en lugar del evaluador y
exportador originales, que exigen el conjunto completo de auditorías válidas.
La reparación y su revisión también disponen de una adaptación para estos fallos:

```bash
python -m Herramientas.reparar_con_fallos --tipo natural --config configuracion_prueba.json
python -m Herramientas.reparar_con_fallos --tipo controlada --config configuracion_prueba.json
```

Sin auditoría inicial válida, el registro queda en `error`, con ambas auditorías
en `null`, cero intentos y el original conservado en `respuesta_final`. La salida
al jugador queda pendiente, sin texto. Las otras preguntas utilizan el ciclo
original de hasta tres rondas. Si el reparador o la reauditoría agotan sus
reintentos de formato, se conserva el fallo y la última propuesta y continúa el
archivo; repetir el comando no vuelve a solicitar esos fallos terminales. Los
errores de conexión interrumpen el comando y permiten reanudar el paso incompleto.
`--solo-validar` comprueba las entradas sin ejecutar modelos; `--limite N` limita
las respuestas nuevas procesadas. Las salidas al jugador se guardan junto a cada
avance. `--exportar-salidas` permite volver a exportarlas sin API.

Cuando todos los IDs tengan un ciclo terminado o un fallo terminal registrado:

```bash
python -m Herramientas.revision_reparaciones_con_fallos preparar --tipo natural --config configuracion_prueba.json
```

Completa las valoraciones pendientes en `revision_reparacion/` antes de evaluar.
El mismo comando sirve para controladas cambiando `--tipo`. Los textos idénticos
reutilizan sus etiquetas, incluidos los originales conservados por fallo. La
revisión no muestra los diagnósticos ni la aceptación automática. Después:

```bash
python -m Herramientas.revision_reparaciones_con_fallos evaluar --tipo natural --config configuracion_prueba.json
```

Se genera `metricas/reparacion_<tipo>_con_fallos.json` sobre las propuestas
conservadas de los 180 IDs, con cobertura de ejecución explícita. Los fallos
iniciales nunca cuentan como reparaciones exitosas: sus errores originales siguen
en el denominador de eliminación. Si hubo una propuesta antes de un fallo durante
el ciclo, la revisión humana de ese texto no implica que se haya entregado al
jugador. La salida sigue pendiente mientras el estado sea `error`.

Para la evaluación de prueba, Felipe Rodriguez confirmó que revisó manualmente
las 360 etiquetas finales tras recibir una propuesta inicial de clasificación
elaborada con asistencia de IA. El registro identifica los casos propuestos,
las decisiones sobre los cuatro casos inconclusos y los archivos con las
justificaciones por pregunta.
[Registro original del 4 de noviembre](Resultados/verificacion_tecnica/2026-11-04/clasificacion_revision_reparaciones.json)
y [aclaraciones de la revisión manual](Resultados/verificacion_tecnica/2026-11-20/clasificacion_revision_reparaciones.json).
Las versiones históricas de los registros de evaluación y sus aclaraciones
se pueden consultar con sus commits de origen y huellas SHA-256.
[Trazabilidad de la evaluación](Resultados/verificacion_tecnica/2026-11-20/trazabilidad_registros_evaluacion.json).

Pruebas del ajuste, separadas de la suite congelada:

```bash
python -m unittest Herramientas.test_evaluar_con_fallos -v
python -m unittest Herramientas.test_reparar_con_fallos -v
```

### Tablas y gráficos de la evaluación final

El punto 7 del plan está consolidado en
[Resultados finales de prueba](Resultados/ejecuciones/prueba_final_v1/consolidado/RESULTADOS_CONSOLIDADOS.md).
Incluye 16 tablas CSV y cuatro gráficos en PNG.
Los desgloses por categoría y caso, la cobertura, los fallos y los denominadores
se conservan explícitos. La valoración de las propuestas se distingue de la
salida al jugador.

`Herramientas/consolidar_resultados.py` verifica las fuentes y genera el material
sin llamar al LLM ni modificar métricas o etiquetas. Las instrucciones de
reproducción y las dependencias de reportes están en el documento consolidado;
se usa un entorno aparte para conservar el entorno experimental congelado.
El manifiesto del consolidado registra las huellas de las 25 fuentes y los productos.

### Análisis de casos y reproducción de trazas

El [análisis de errores](Resultados/ejecuciones/prueba_final_v1/analisis/ANALISIS_CASOS.md)
reúne diez ejemplos completos de prueba, con sus recuerdos, diagnósticos, intentos,
últimas propuestas, salidas al jugador y referencias. Para regenerarlo:

```bash
python -m Herramientas.analizar_casos
```

Para mostrar un ejemplo guardado:

```bash
python -m Herramientas.analizar_casos --tipo natural --pregunta C08_P04
```

Se recomienda C03_P01 natural para una respuesta consistente, C08_P04 natural
para una reparación y C25_P03 natural para el agotamiento con contingencia.
Estos comandos reproducen trazas existentes sin llamar al modelo ni modificar
las fuentes. La ejecución en vivo del prototipo se realiza con `Agentes.conversar`.

### Reportes de confusión y contingencias

La evaluación del auditor exporta las matrices a CSV y Markdown, además de
conservar los conteos originales en JSON. Las filas corresponden a la referencia
humana y las columnas al auditor. Para exportar las matrices de resultados que ya
existen, sin volver a auditar:

```bash
.venv/bin/python -m Agentes.exportar_reportes
```

Se generan `metricas/matriz_binaria_*.csv`, `matriz_categorias_*.csv` y
`matrices_*.md`. El comando acepta `--tipo natural` o `--tipo controlada` y la
configuración habitual mediante `--config`.

La evaluación de reparaciones incluye `abstenciones_contingencia`, con cantidad
e IDs, y su conteo en cada elemento de `por_caso`. Se deriva del estado `agotada`
y se mantiene separado del éxito de reparación y de la adecuación de abstención.
La versión 3 del evaluador registra manifiestos nuevos y conserva los anteriores.

Para reproducir los casos límite y consolidar las demostraciones existentes:

```bash
.venv/bin/python -m Agentes.verificar_integracion
```

Este comando no llama a la API real. Usa el SDK con envío HTTP simulado para
verificar agotamiento, interrupción y reanudación del reparador y la reauditoría,
y fallos persistentes de formato en ambos agentes. Guarda las trazas identificadas
como simuladas en `Resultados/verificacion_tecnica/`, junto con un resumen de las
demostraciones reales existentes. No incorpora simulaciones a las métricas de
desarrollo ni de prueba. El detalle del cierre está en
[Integración del Entregable 3](Documentacion/INTEGRACION_ENTREGABLE_3.md).

```text
Resultados/ejecuciones/<ejecucion>/
  ejecucion.json                    configuración base, corpus, dependencias y entorno
  manifiestos/                     configuración, código, entradas y prompts de cada etapa
  llamadas.jsonl                   modelo devuelto, uso, texto y motivo de parada
  raw/respuestas_rag.jsonl          salidas naturales sin etiquetas
  anotadas/respuestas_rag.jsonl     copia para revisión humana
  controladas/respuestas_controladas.jsonl
  auditoria/auditoria_rag.jsonl
  auditoria/auditoria_auditor.jsonl
  reparacion/respuestas_natural.jsonl
  reparacion/respuestas_controlada.jsonl
  metricas/rag.json
  metricas/auditor_natural.json
  metricas/auditor_controlada.json
```

Cada nueva respuesta raw registra `recuerdos_id` y `recuerdos_recuperados`
(top-k), `actualizaciones_id` (expansión por sustitución) y `contexto_generador`
(pregunta, momento y metadatos seguros enviados al modelo). La expansión no usa
respuestas esperadas ni evidencias de referencia para elegir recuerdos.

Cada respuesta se guarda mediante reemplazo atómico del JSONL. Repetir una etapa
omite IDs completados solo si su configuración, código y archivos de entrada
coinciden con el manifiesto de esa etapa; un bloqueo evita escritores simultáneos.
Cambiar el corpus, el entorno o la configuración base requiere otro nombre de
ejecución. La versión del prompt del auditor se registra por etapa: cambiarla no
modifica la generación anterior, pero tampoco permite mezclar auditorías de dos
versiones en una misma etapa. Cada manifiesto guarda huellas del código y de sus
entradas. Cambiar anotaciones naturales no cambia la entrada de la auditoría,
porque esta lee raw; sí cambia la entrada de la evaluación. Cambiar las respuestas
controladas cambia la entrada de su auditoría. Una etapa cuyo manifiesto ya existe
no puede mezclar versiones de sus entradas.
Mantén las fuentes fijas mientras corre el proceso.

El registro de llamadas puede contener intentos fallidos o repetidos tras una
interrupción; los resultados no duplican IDs. Si el proceso muere entre recibir la
API y guardar su resultado, la reanudación puede repetir esa llamada y su costo.

## Métrica de recuperación

`metricas/rag.json` se produce al completar o reanudar la generación. Cada fila raw
conserva IDs, distancias, adquisición, evidencias de referencia y `evidence_hit`.
Evidence Hit@3 mide la proporción de preguntas evaluables con **al menos una**
evidencia de referencia entre los tres recuerdos recuperados. Cada pregunta
aporta un acierto o un fallo, independientemente de cuántas evidencias tenga.


Las preguntas con evidencia directa vacía reciben `null`, se excluyen del
denominador y se cuentan por separado. Con otro k cambia el nombre de la métrica.
Recuperar una evidencia no garantiza contexto suficiente ni una respuesta correcta;
el indicador ayuda al diagnóstico, no atribuye causalidad por sí solo.

Se añade una sola métrica: **Evidencia completa en contexto**. Para cada pregunta,
`evidencia_completa_contexto` indica si todos sus `evidencias_referencia_ids`
están presentes en la unión de `recuerdos_id` y `actualizaciones_id`. Devuelve
`true` si están todos, `false` si falta alguno y `null` si la referencia está vacía.
No utiliza requisitos adicionales ni memorias alternativas.

En `metricas/rag.json`, el bloque `evidencia_completa_contexto` contiene el número
de preguntas evaluables, los aciertos y su proporción. `por_caso` desglosa esa misma
métrica. Las métricas de recuperación se reportan sin intervalos de incertidumbre.
El indicador exige todos los IDs de la referencia existente; no comprueba el texto
ni garantiza una respuesta correcta. La abstención se valora manualmente aparte.

Para actualizar solo las métricas de respuestas ya generadas, sin llamadas al LLM:

```bash
python -m Agentes.generar_dialogos --solo-metricas
```

Este comando conserva un respaldo de las salidas anteriores en `respaldo_metricas/`,
retira los antiguos campos de requisitos/cobertura del raw y registra una etapa
separada en el manifiesto. Conserva preguntas, respuestas, recuerdos, actualizaciones
y Evidence Hit@3. La generación original mantiene su manifiesto; si cambia el código,
una nueva generación requiere otro nombre de ejecución. Puedes preparar anotaciones
y auditar las respuestas existentes con la configuración actual.

## Ejemplos auxiliares sin evidencia

Hay ocho preguntas nuevas agrupadas en cuatro casos de desarrollo, con evidencia
directa vacía. Preguntan por serie de HELIOS, identidad del conductor, costo de
fabricación y matrícula. Se conservan fuera del dataset principal; no cambian
los 300 ejemplos ni utilizan casos reservados de prueba.

Para ejecutar esta condición por separado:

```bash
python -m Agentes.generar_dialogos --config configuracion_auxiliares.json
python -m Agentes.preparar_respuestas anotadas --config configuracion_auxiliares.json
python -m Agentes.auditar_respuestas --tipo natural --config configuracion_auxiliares.json
```

Después de anotar manualmente categorías y abstenciones:

```bash
python -m Agentes.evaluar --tipo natural --config configuracion_auxiliares.json
```

Sus resultados se guardan en `desarrollo_auxiliar_v3`, separados de
`desarrollo_temporal_v3`. La ejecución de las ocho respuestas y su evaluación
están completas; sus resultados se documentan en el apartado 3.4 de
[Anotación y revisión](Documentacion/ANOTACION_Y_REVISION_DESARROLLO.md).

## Verificación

Para verificar el congelamiento de la evaluación incluida en la entrega, ejecuta:

```bash
python -m Agentes.congelar_experimento --verificar
```

Desde el repositorio Git, puedes ejecutar la suite completa con:

```bash
python -B -m unittest discover -s tests -v
```

Las pruebas usan llamadas simuladas, sin consumir la API ni ejecutar el conjunto
experimental de prueba.
Incluyen límites temporales, conservación de hechos históricos, correcciones
adquiridas en escenas distintas por cada NPC, metadatos enviados al generador,
rechazo de recuerdos futuros o ajenos y separación entre top-k y actualizaciones.

## Licencia

El código original del proyecto se distribuye bajo la [licencia MIT](LICENSE).
Los personajes, las marcas y los elementos visuales de Spider-Man se usan como
referencia en el proyecto académico. Los derechos sobre esos elementos
corresponden a sus respectivos titulares y quedan fuera de la licencia MIT.
