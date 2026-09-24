# Experimentos de coherencia narrativa de NPCs

Recuperación, generación y auditoría para la historia de Spider-Man. La reparación
todavía no está implementada ni se ejecuta en esta versión.

## Instalación

Python 3.12 en macOS/Linux (el bloqueo de ejecuciones usa `fcntl`). Desde la raíz:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Define `ANTHROPIC_API_KEY` en el entorno o en `.env`. No publiques ese archivo.
Las dependencias directas están fijadas y se registran sus versiones por ejecución.
No se garantiza identidad numérica entre plataformas.

## Configuración

`configuracion.json` concentra conjunto, nombre de ejecución, k, filtro temporal,
embedding, modelo LLM, temperatura, límites y versiones de prompts. Todos los
comandos aceptan `--config ruta.json` para utilizar otra configuración.

El RAG filtra por NPC y `adquirido_en <= momento_narrativo`
**antes** de seleccionar los k vecinos semánticos. Si hay menos de k memorias,
devuelve las disponibles; si no hay ninguna, entrega contexto vacío. No elimina
recuerdos anteriores solo por estar sustituidos: su vigencia es otra cuestión.

`filtrar_temporalmente` está fijado en `true`; el programa rechaza `false`.
Las fugas temporales se evalúan mediante las respuestas controladas. Los resultados
del diseño histórico sin filtro no se atribuyen al RAG actual.

El embedding es ONNX `all-MiniLM-L6-v2`, CPU y distancia `l2`; se comprueba el
SHA-256 esperado del artefacto. Se fija explícitamente el modelo que antes se
usaba de forma implícita, conservando también la distancia predeterminada anterior.
No se afirma que sea óptimo para español: la métrica
de recuperación permite diagnosticar su comportamiento.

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

En `desarrollo_temporal_v2` ambos archivos ya existen; no repitas esta etapa.
Para una ejecución nueva, crea la copia anotable con
`python -m Agentes.preparar_respuestas anotadas`. Si cuentas con un archivo de
respuestas controladas redactadas aparte, incorpóralo con
`python -m Agentes.preparar_respuestas controladas --origen RUTA_DEL_ARCHIVO`.

El primer comando copia las respuestas raw completas y añade `tiene_inconsistencia`
y `categoria`, inicialmente `null` si no estaban etiquetadas. Revisa esos campos
sin alterar respuesta, pregunta, NPC ni momento.
Repetir el comando conserva las anotaciones existentes.

El segundo es un ejemplo para **desarrollo**: importa las controladas existentes.
Requiere IDs únicos, conjunto completo, contexto alineado y etiquetas coherentes.
No copia automáticamente respuestas naturales. Las controladas de prueba deben
redactarse y revisarse aparte; este programa no las inventa.

Las etiquetas históricas son propuestas, no se declaran verificadas
automáticamente. Su revisión puede cambiar el balance de categorías.

### 3. Auditar

```bash
python -m Agentes.auditar_respuestas --tipo natural
python -m Agentes.auditar_respuestas --tipo controlada
```

La auditoría natural lee `anotadas/respuestas_rag.jsonl`; la controlada lee
`controladas/respuestas_controladas.jsonl`. El auditor recibe pregunta, respuesta,
momento y la línea temporal completa del
NPC, separada por código en `memorias_disponibles` (`adquirido_en <= momento_narrativo`)
y `memorias_futuras` (`adquirido_en > momento_narrativo`). Las adquiridas en el mismo
momento se incluyen entre las disponibles. Se conservan todos los metadatos,
incluidos los de creencias sustituidas, para evaluar su vigencia en ese momento.
Solo las memorias adquiridas hasta ese momento son conocimiento disponible;
las futuras permiten distinguir fuga temporal de conocimiento imposible. No recibe
etiquetas humanas, categorías objetivo ni respuestas esperadas.

Se validan los cuatro campos exactos, tipos, categorías, coherencia entre booleano
y categoría, justificación no vacía y cita literal (o `null` sin error). Los fallos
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

## Archivos y reanudación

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
  metricas/rag.json
  metricas/auditor_natural.json
  metricas/auditor_controlada.json
```

Cada respuesta se guarda mediante reemplazo atómico del JSONL. Repetir una etapa
omite IDs completados solo si su configuración, código y archivos de entrada
coinciden con el manifiesto de esa etapa; un bloqueo evita escritores simultáneos.
Cambiar el corpus, el entorno o la configuración base requiere otro nombre de
ejecución. La versión del prompt del auditor se registra por etapa: cambiarla no
modifica la generación anterior, pero tampoco permite mezclar auditorías de dos
versiones en una misma etapa. Cada manifiesto guarda huellas del código y de sus
entradas. Si se modifican las etiquetas anotadas tras auditar, cambia la huella
de entrada y no se puede reanudar esa auditoría con su manifiesto anterior.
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

## Verificación

```bash
python -B -m unittest discover -s tests -v
```

Las pruebas usan llamadas simuladas, sin consumir la API ni ejecutar el conjunto
experimental de prueba.
