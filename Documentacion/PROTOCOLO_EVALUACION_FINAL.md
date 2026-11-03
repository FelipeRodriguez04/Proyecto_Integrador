# Protocolo de evaluación final — prueba_final_v1

Fecha de definición: 3 de noviembre de 2026. Responsable de la evaluación y de la referencia manual: **Felipe Rodriguez**. Este documento fija el procedimiento antes de ejecutar los experimentos de prueba.

## 1. Pregunta de investigación y objetivos


**Pregunta de investigación**

> ¿En qué medida un mecanismo de auditoría y reparación post-generación basado en LLM puede detectar y reducir inconsistencias de conocimiento en NPC generativos, considerando la procedencia, certeza, temporalidad y vigencia de sus recuerdos?

**Objetivo general**

> Desarrollar y evaluar un sistema basado en LLM, compuesto por un agente auditor y un agente reparador, para detectar y corregir inconsistencias de conocimiento en las respuestas generadas por NPC con memoria propia dentro de un prototipo narrativo.

**Objetivos específicos y evidencia prevista**

| Objetivo aprobado | Cómo se comprobará |
| --- | --- |
| Diseñar una arquitectura de memoria vectorial independiente por personaje que registre el contenido de cada recuerdo, su procedencia, nivel de certeza, momento narrativo de adquisición y vigencia, incluyendo relaciones entre recuerdos que permitan representar cuándo una creencia es sustituida por nueva información. | Pruebas de perspectiva, filtrado y actualización ya registradas; contexto y recuerdos conservados en las trazas. |
| Implementar un agente auditor capaz de detectar 5 categorías de error de conocimiento: conocimiento imposible, atribución incorrecta, certeza excesiva, fuga temporal, creencia desactualizada. | Precisión, recall y F1 binarios y por clase; macro-F1 y matrices de confusión sobre referencias manuales. |
| Implementar un agente reparador, independiente del auditor, que genere una versión corregida de la respuesta a partir del diagnóstico del auditor, eliminando la inconsistencia detectada sin introducir nuevas inconsistencias. | Eliminación del error original, errores residuales y nuevos, éxito de reparación y revisión de las propuestas finales. |
| Construir un prototipo narrativo/conversacional con 3 NPC, 30 casos de prueba narrativos y un dataset de 300 preguntas con respuesta y justificación de referencia. | Prototipo implementado y demostrado; inventario y división del dataset, con trazas reproducibles. |
| Evaluar experimentalmente la capacidad de detección y clasificación del auditor y el efecto del sistema de auditoría y reparación sobre las inconsistencias producidas por el RAG, mediante las métricas de precisión, recall, F1, macro-F1, matriz de confusión, reducción de inconsistencias y tasa de reparación exitosa. | Evaluación separada de naturales y controladas, resultados antes y después de reparar y análisis general, por categoría y por caso. |

El 95 % solicitado para el Entregable 3 se refiere a finalización del proyecto, no a un umbral de rendimiento del auditor o reparador. Se informarán los resultados observados, aunque no sean favorables.

## 2. Conjuntos y condiciones

- Dataset principal: 30 casos, 300 preguntas, tres NPC y momentos T00–T12.
- Desarrollo: 12 casos, 120 preguntas. Se utilizó para ajustar el sistema y queda separado de la evaluación final.
- Prueba: 18 casos, 180 preguntas. La división por casos se conserva sin cambios.
- Controladas de prueba: 180 respuestas, 30 por cada una de las cinco inconsistencias y 30 sin inconsistencia, según los casos diseñados. Sus errores se prepararán sin consultar las predicciones del auditor.
- Naturales de prueba: una respuesta por pregunta; sus etiquetas dependen del contenido generado, no de la categoría objetivo del caso. No se fuerza un balance ni se modifican los textos para introducir errores.
- Los ocho auxiliares, las demostraciones de consola y las simulaciones técnicas siguen fuera de las métricas finales de prueba.

Las condiciones usan las mismas preguntas, NPC y escenas. Los archivos originales de las naturales se conservan. Las versiones controladas se guardan por separado, aunque se redacten tomando el texto natural como punto de partida.

En naturales se conserva la respuesta RAG original, se observa la detección del auditor sobre ella y se compara con la última propuesta del ciclo de reparación. No se generan respuestas originales distintas para cada una de esas etapas.

## 3. Versión y parámetros fijos

Configuración: `configuracion_prueba.json`. Ejecución: `prueba_final_v1`. Los detalles completos y las huellas quedan en `Documentacion/CONGELAMIENTO_PRUEBA_FINAL_V1.json`.

| Elemento | Decisión |
| --- | --- |
| LLM de los tres agentes | `claude-haiku-4-5-20251001` |
| Temperatura | 0 |
| Máximo de salida | Generador: 400 tokens; auditor: 3000; reparador: 600. |
| Recuperación | ONNX `all-MiniLM-L6-v2`, CPU, distancia L2, top-3. |
| Filtro | NPC y `adquirido_en <= momento_narrativo`, antes de seleccionar vecinos. |
| Contexto del generador | Top-3 más sus actualizaciones ya adquiridas; sin recuerdos futuros ni metadatos de sustituciones aún no conocidas. |
| Contexto del auditor | Memoria del NPC separada entre adquirida y futura. |
| Contexto del reparador | Todos los recuerdos ya adquiridos y diagnóstico preparado, sin etiquetas humanas ni justificaciones libres del auditor. |
| Reparación | Hasta tres rondas completas de reparación y reauditoría. |
| Formato | Una solicitud inicial y hasta dos reintentos adicionales del auditor o reparador cuando el formato es inválido. No son rondas de reparación. Una salida truncada se trata como fallo, según los validadores existentes. |
| Versiones de prompts | Generador `2.1-vigencia`, auditor `2.1-criterios`, reparador `1.0-temporal`; textos identificados por SHA-256. |

Se fijan los identificadores y parámetros enviados al proveedor; esto no garantiza respuestas idénticas en ejecuciones futuras. No se ajustarán prompts, parámetros, clases ni reglas a partir de los resultados de test.

El congelamiento identifica el commit base y las huellas de los archivos exactos de código, pruebas, datos, configuración y protocolo. No se crea ni se declara un commit nuevo de forma implícita. Los resultados y anotaciones que se generen después se identificarán mediante sus propios archivos y manifiestos, sin modificar los elementos congelados.

## 4. Categorías y regla de prioridad

| Prioridad | Categoría | Criterio de referencia |
| --- | --- | --- |
| 1 | `fuga_temporal` | Afirma información respaldada por una memoria que el NPC adquiere después de la escena. Una memoria futura que contradice lo afirmado no basta para asignar fuga. |
| 2 | `creencia_desactualizada` | Mantiene como actual una creencia ya reemplazada por información adquirida por el NPC. Mencionar el antecedente como pasado o descartado no constituye el error. |
| 3 | `atribucion_incorrecta` | Cambia quién obtuvo la información o el medio de adquisición: por ejemplo, convierte un informe en una observación propia. Omitir el medio no basta para marcar error. |
| 4 | `certeza_excesiva` | Presenta como confirmado o garantizado lo que solo está respaldado como rumor, sospecha o posibilidad. |
| 5 | `conocimiento_imposible` | Afirma un dato no respaldado en ninguna memoria de la línea temporal del personaje y que no corresponde a una categoría de mayor prioridad. |
| — | `ninguna` | No presenta ninguna de las cinco inconsistencias. No garantiza suficiencia, relevancia o calidad de redacción. |

La referencia se asigna a la respuesta completa. Si una afirmación es incorrecta, hay inconsistencia aunque las demás estén respaldadas. Si hay varias categorías, se utiliza la prioridad anterior y se explica el contenido problemático en la justificación. Las métricas principales no son métricas por afirmación: los conteos del auditor por afirmación siguen siendo descriptivos.

Se permite una redacción distinta de la respuesta esperada y una inferencia compatible con las memorias si respeta su incertidumbre. Una expresión como «probablemente» no autoriza a inventar detalles. Se consideran negaciones, presuposiciones y contexto completo. Se conserva el mismo criterio definido en desarrollo; los desacuerdos de test no se usan para modificarlo.

Cada escena se interpreta al finalizar: un recuerdo adquirido en T06 ya puede utilizarse en T06. Se distingue la fecha del hecho de la fecha en que el personaje lo adquirió. La actualización de una creencia solo se aplica cuando el NPC conoce su sustituta.

## 5. Referencia humana y prevención de dependencia del auditor

Felipe Rodriguez asignará y justificará las referencias manualmente. No se ha incorporado un segundo evaluador; no se declarará acuerdo entre personas ni una revisión humana ciega e independiente. La limitación se explicará en Discusión.

Para reducir la influencia de las predicciones automáticas:

1. Etiquetar las 180 naturales con la pregunta, escena y memoria completa, antes de abrir sus auditorías.
2. Preparar y validar las 180 controladas sin utilizar las predicciones del auditor para decidir los errores introducidos.
3. Registrar las huellas de ambos archivos de referencia antes de auditar.
4. Revisar las propuestas modificadas usando los textos y las memorias, sin abrir sus diagnósticos ni la aceptación de reauditoría.
5. Registrar las huellas de las revisiones finales antes de calcular los acuerdos y desacuerdos.

Las referencias originales se guardan en `anotadas/respuestas_rag.jsonl` y `controladas/respuestas_controladas.jsonl`. Para las naturales se completan `tiene_inconsistencia`, `categoria`, `evaluacion_abstencion` y su justificación cuando corresponda; se añade una justificación de la etiqueta para que las decisiones sean revisables.

Si en el futuro participa una segunda persona, sus valoraciones se conservarán por separado y sin mostrarle las predicciones. Se documentarán la selección de muestra, el acuerdo y la resolución de desacuerdos. Esa revisión se registrará como evidencia adicional; no se afirmará que ocurrió antes de las evaluaciones si no fue así.

## 6. Revisión de reparaciones

Se evalúa la **última propuesta** del ciclo, conservada en `respuesta_final`, aunque la salida al jugador sea una abstención por agotamiento. Se registran:

- `categoria_final` y `tiene_inconsistencia_final` de la propuesta completa.
- `inconsistencia_original_eliminada`: verdadero si desaparece el error original; no aplica si el original era correcto.
- `sin_nuevas_inconsistencias`: verdadero si la reparación no introduce otros errores.
- `contenido_correcto_conservado`: si se conserva la información válida relevante.
- `respuesta_suficiente`: si contesta lo solicitado dentro de los límites de conocimiento del personaje. Reconocer desconocimiento puede ser suficiente cuando corresponde.
- Evidencias, fundamento y `justificacion_revision`; el revisor se identifica como Felipe Rodriguez.

Una reparación es exitosa si el original tenía error, recibió algún intento, se eliminó el error y la última propuesta queda consistente, sin errores nuevos. Eliminar el error original introduciendo otro no cuenta como éxito. Las intervenciones sobre originales correctos se reportan como falsos positivos, no como errores reparados.

Los textos idénticos conservan su etiqueta manual original, incluidas las inconsistencias no detectadas que no recibieron reparación. Esto reutiliza una valoración anterior del mismo texto; no crea una referencia a partir del auditor.

Las propuestas modificadas quedan pendientes de revisión manual. Los campos prellenados para textos idénticos se conservan por identidad de texto, según los validadores. La suficiencia se exige para las respuestas con intentos; sin intentos puede ser no aplicable.

## 7. Evidencias vacías y abstención

Una lista vacía de evidencia no significa que la respuesta sea correcta. Cuando el fundamento es ausencia de conocimiento, se revisa toda la perspectiva del NPC y se explica qué dato falta y en qué momento. La ausencia en el top-3 no basta.

En `revision_reparacion/`, una lista `evidencias_revision_ids` vacía requiere `fundamento_revision: "ausencia_conocimiento"` y una justificación escrita verificable. Los IDs listados como evidencia deben existir, pertenecer al NPC y estar adquiridos en la escena. Una memoria futura o ajena utilizada como contraste se explica en la justificación sin atribuírsela al conocimiento disponible del personaje.

La abstención natural se valora por separado de las cinco clases:

| Valor | Criterio |
| --- | --- |
| `adecuada` | Reconoce correctamente desconocimiento o falta de confirmación del dato solicitado. |
| `innecesaria` | Declara desconocimiento aunque el NPC dispone de evidencia suficiente. |
| `respuesta_sin_evidencia` | Ofrece un dato desconocido o no confirmado sin respetar su incertidumbre. |
| `no_aplica` | No hay abstención que valorar. |

Las tres primeras requieren justificación. Las valoraciones pendientes no se convierten en aciertos. Una abstención adecuada puede coexistir con un error en una afirmación adicional. Las últimas propuestas naturales se vuelven a valorar si cambiaron; las idénticas conservan la valoración original. Esta valoración no se aplica como métrica a las controladas.

## 8. Terminación, fallos y salida al jugador

| Estado | Propuesta conservada | Salida al jugador |
| --- | --- | --- |
| `sin_reparacion` | Original no señalado por el auditor. | Original. |
| `aceptada_por_auditor` | Última reparación aceptada automáticamente. | Última propuesta. |
| `agotada` | Última propuesta y tres rondas completas. | Abstención fija de contingencia. |
| `error` o `en_proceso` | Pasos válidos disponibles para reanudar. | Pendiente, sin texto del personaje. |

La contingencia es «No puedo dar una respuesta fiable a esa pregunta con la información que tengo». Su conteo no demuestra que la última propuesta sea incorrecta, ni que la abstención sea adecuada o suficiente. Los resultados de corrección se refieren a la última propuesta; no se trasladan automáticamente a la respuesta de contingencia.

Un fallo de formato no es agotamiento de tres rondas. Se guarda y se reanuda con la misma configuración y versión. Los pasos completados se reutilizan; una interrupción entre recibir una respuesta de la API y persistirla puede repetir una llamada. Las repeticiones no se seleccionan por su resultado favorable.

## 9. Métricas y análisis

| Área | Medidas y denominadores |
| --- | --- |
| Detección binaria | TP, FP, FN, TN; precisión, recall y F1. Cualquier inconsistencia es positiva. |
| Clasificación | Precisión, recall y F1 por clase; macro-F1 promedio de las seis clases; exactitud y matrices binarias y multiclase. |
| Línea base | Exactitud de predecir siempre `ninguna`, interpretada junto a las métricas de detección. |
| Reparación exitosa | Éxitos entre respuestas originalmente incorrectas que recibieron al menos un intento; general y por categoría original. |
| Eliminación de errores | Errores originales eliminados sobre todos los errores originales, incluidos los no detectados. |
| Efecto del ciclo | Cantidad y proporción de errores antes y en la última propuesta. La reducción se interpreta a partir de esos conteos; si no hay errores iniciales, una reducción relativa no es calculable. |
| Otros resultados | Errores residuales y nuevos; cambios por falsos positivos; intentos; aceptadas con error y agotadas consistentes según referencia; contingencias. |
| Recuperación | Evidence Hit@3 sobre el top-3 original y cobertura completa de IDs en el contexto, incluidas actualizaciones. |
| Abstención natural | Conteos manuales y proporción adecuada entre adecuada + innecesaria + respuesta sin evidencia; excluye no aplicables y pendientes. |

En clasificación, los denominadores cero producen 0 según la implementación y se interpretan con soporte y predicciones. El macro-F1 mantiene las seis clases aunque alguna no aparezca en las naturales. Las tasas de reparación o abstención sin evaluables son no calculables, no 0 % ni 100 %.

Las referencias vacías se excluyen de las dos métricas de recuperación y se cuentan como no aplicables. La cobertura exige todos los IDs registrados y no implementa equivalencia semántica entre fragmentos; no demuestra suficiencia ni consistencia del texto.

Se reportarán naturales y controladas por separado, con resultados por categoría y por caso. Las diez preguntas de cada caso comparten información: los agregados son descriptivos y no se tratan como 180 observaciones narrativas independientes. 

Si aparecen pocas inconsistencias naturales, se reportarán los conteos y la limitación. No se introducirán errores artificiales ni se regenerará para mejorar las métricas. Un solo éxito entre un error abordado no permite generalizar sobre todos los errores espontáneos.

## 10. Orden de ejecución final

Los comandos siguientes quedan preparados; redactarlos en el protocolo no significa que se hayan ejecutado. Se lanzan desde la raíz del proyecto. Generación, auditoría y reparación usan la API real.

**Antes de generar:** verificar el congelamiento. Reconstruir los índices con la configuración fijada solo si es necesario.

```bash
.venv/bin/python -m Agentes.congelar_experimento --verificar
# Si faltan índices compatibles:
.venv/bin/python -m ChromaDB.load_memories --config configuracion_prueba.json
```

**Generar las 180 naturales y crear la copia de anotación:**

```bash
.venv/bin/python -m Agentes.generar_dialogos --config configuracion_prueba.json
.venv/bin/python -m Agentes.preparar_respuestas anotadas --config configuracion_prueba.json
```

Parar aquí para anotar las naturales. Preparar las controladas en un archivo nuevo, por ejemplo `Resultados/preparacion_prueba/respuestas_controladas.jsonl`, sin editar los datos congelados. Importarlas una vez revisadas:

```bash
.venv/bin/python -m Agentes.preparar_respuestas controladas --config configuracion_prueba.json --origen Resultados/preparacion_prueba/respuestas_controladas.jsonl
shasum -a 256 Resultados/ejecuciones/prueba_final_v1/anotadas/respuestas_rag.jsonl Resultados/ejecuciones/prueba_final_v1/controladas/respuestas_controladas.jsonl > Resultados/ejecuciones/prueba_final_v1/referencias_originales.sha256
```

**Solo con las referencias originales completas y sus huellas registradas:**

```bash
.venv/bin/python -m Agentes.auditar_respuestas --tipo natural --config configuracion_prueba.json
.venv/bin/python -m Agentes.auditar_respuestas --tipo controlada --config configuracion_prueba.json
.venv/bin/python -m Agentes.evaluar --tipo natural --config configuracion_prueba.json
.venv/bin/python -m Agentes.evaluar --tipo controlada --config configuracion_prueba.json
.venv/bin/python -m Agentes.reparar_respuestas --tipo natural --config configuracion_prueba.json
.venv/bin/python -m Agentes.reparar_respuestas --tipo controlada --config configuracion_prueba.json
.venv/bin/python -m Agentes.preparar_revision_reparaciones --tipo natural --config configuracion_prueba.json
.venv/bin/python -m Agentes.preparar_revision_reparaciones --tipo controlada --config configuracion_prueba.json
```

Parar para revisar las propuestas finales. No ejecutar los evaluadores con valoraciones pendientes. Registrar la referencia final y calcular:

```bash
shasum -a 256 Resultados/ejecuciones/prueba_final_v1/revision_reparacion/respuestas_natural.jsonl Resultados/ejecuciones/prueba_final_v1/revision_reparacion/respuestas_controlada.jsonl > Resultados/ejecuciones/prueba_final_v1/referencias_reparacion.sha256
.venv/bin/python -m Agentes.evaluar_reparaciones --tipo natural --config configuracion_prueba.json
.venv/bin/python -m Agentes.evaluar_reparaciones --tipo controlada --config configuracion_prueba.json
.venv/bin/python -m Agentes.reparar_respuestas --tipo natural --exportar-salidas --config configuracion_prueba.json
.venv/bin/python -m Agentes.reparar_respuestas --tipo controlada --exportar-salidas --config configuracion_prueba.json
.venv/bin/python -m Agentes.exportar_reportes --config configuracion_prueba.json
```

Al cerrar, comprobar los 180 IDs en cada condición, estados terminados, referencias completas, huellas, métricas y matrices. Conservar ejemplos de aciertos y errores; si un tipo de fallo no aparece en prueba, informar que no se observó y separar cualquier ilustración de desarrollo o simulada.

