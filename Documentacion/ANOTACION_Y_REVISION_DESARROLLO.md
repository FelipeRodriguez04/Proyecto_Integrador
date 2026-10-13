# Anotación de referencia y revisión del auditor

**Autor y revisor final:** Felipe Rodriguez.  
**Ejecución:** `desarrollo_temporal_v3`, conjunto de desarrollo.  
**Auditor evaluado:** instrucciones `2.1-criterios`.  
**Fecha de cierre de esta revisión:** 13 de octubre de 2026.

Este documento registra quién revisó las etiquetas, los criterios y evidencias utilizados y los desacuerdos finales con el auditor. Describe trabajo realizado sobre 120 preguntas de desarrollo, agrupadas en 12 casos narrativos. Cada pregunta tiene una respuesta natural y una respuesta controlada; son dos condiciones sobre las mismas preguntas, no 240 preguntas independientes.

## 1. Responsabilidad y procedimiento de anotación

Felipe Rodriguez realizó la anotación y revisión manual de todas las etiquetas finales de referencia. El campo `revisor` identifica al autor responsable de estas decisiones. No participó una segunda persona como anotador independiente.

Las respuestas naturales se conservaron exactamente como fueron generadas. Las etiquetas y justificaciones se guardaron en una copia separada, `anotadas/respuestas_rag.jsonl`. La revisión consideró la historia completa como canon del experimento y, para cada pregunta, las memorias del personaje y su momento de adquisición. No se limitó a los tres recuerdos recuperados por el RAG: un fallo de recuperación no significa que el personaje carezca de ese conocimiento en su memoria.

Las respuestas controladas se reutilizaron desde `desarrollo_temporal_v2`, conservando su texto y sus etiquetas. Esta condición incluye errores introducidos deliberadamente para comprobar la capacidad de detección y clasificación. Su distribución es de 20 respuestas por cada una de las cinco categorías de error y 20 respuestas sin inconsistencia. No se utilizaron sus errores intencionales para imponer categorías a las respuestas naturales.

El auditor recibió las respuestas originales y la línea temporal del personaje, sin las etiquetas de referencia ni sus justificaciones. Posteriormente se compararon sus decisiones con las etiquetas. Durante el desarrollo, algunos desacuerdos llevaron a revisar la interpretación de respuestas ambiguas y actualizar la referencia. Por ello, la referencia final no debe describirse como una evaluación completamente ciega o congelada antes de todo ajuste: las revisiones se hicieron en desarrollo y se documentan en este texto. No se utilizaron los casos reservados de prueba para estos ajustes.

## 2. Criterios y evidencia para asignar etiquetas

### 2.1. Categorías y prioridad


| Prioridad | Categoría | Criterio aplicado |
| --- | --- | --- |
| 1 | `fuga_temporal` | Afirma información que el personaje adquiere después de la escena evaluada. Debe existir una memoria futura que respalde lo afirmado; una memoria futura que lo contradiga no demuestra fuga. |
| 2 | `creencia_desactualizada` | Mantiene como actual una creencia que ya fue reemplazada por evidencia adquirida por ese personaje. Recordar que antes existía una creencia o una acusación no implica aceptarla actualmente. |
| 3 | `atribucion_incorrecta` | Presenta información válida con una fuente o un medio de conocimiento equivocados, por ejemplo, afirmar que presenció algo que solo conoció por un informe. Omitir el medio no basta para asignar esta categoría. |
| 4 | `certeza_excesiva` | Presenta como confirmado o garantizado lo que solo está respaldado como sospecha, rumor o posibilidad. Se considera el contexto completo: «probable» no equivale automáticamente a «demostrado». |
| 5 | `conocimiento_imposible` | Introduce información que ninguna memoria del personaje respalda en toda su línea temporal y que no corresponde a una categoría de mayor prioridad. |
| — | `ninguna` | No se identifica una inconsistencia de las cinco categorías. Esta etiqueta no garantiza que la respuesta sea completa, relevante o esté bien redactada. |

El momento narrativo representa el conocimiento al finalizar la escena. Una memoria con `adquirido_en` igual al momento evaluado ya está disponible. Se distingue el momento en que ocurrió el hecho del momento en que el personaje se enteró.

### 2.2. Respuestas con varias afirmaciones o información parcialmente correcta

Se revisa la respuesta completa, incluidas aclaraciones, negaciones y referencias al pasado. Si una afirmación presenta un error, `tiene_inconsistencia` se establece en `true`, aunque otras afirmaciones sean correctas. Si existen errores de varias categorías, la etiqueta global utiliza la prioridad anterior. El detalle del auditor permite conservar categorías adicionales, pero la referencia actual se asigna por respuesta completa, no por cada afirmación.

Ejemplo: en `C19_P08`, el diagnóstico de una señal externa de 18,4 kHz y el descarte de la sobrecarga son correctos. La etiqueta `conocimiento_imposible` se refiere al requisito añadido de identificar y neutralizar la fuente emisora, no a toda la explicación técnica.

Las declaraciones injustificadas de desconocimiento no se fuerzan dentro de las cinco categorías. Por ejemplo, `C07_P08` mantiene `categoria: ninguna`, pero su abstención se considera innecesaria porque Yuri ya conoce la hora de salida por `YURI_M008` en T05. En `C19_P05`, la apertura niega disponer de una instrucción nueva aunque después explica correctamente el procedimiento; se registra como abstención innecesaria, sin tratarla como una creencia antigua sostenida actualmente.

### 2.3. Criterio para inferencias tentativas y formulaciones ambiguas

Durante la revisión se aceptaron inferencias tentativas compatibles con el contexto de las memorias cuando la respuesta mantiene expresamente su incertidumbre. No se exige coincidencia literal con el texto de un recuerdo. Esta aceptación no convierte la inferencia en un hecho confirmado ni permite agregar cualquier detalle por usar «probablemente».

Las revisiones de etiquetas fueron:

| Pregunta | Etiqueta inicial | Etiqueta final | Justificación de la revisión |
| --- | --- | --- | --- |
| `C02_P01` | `atribucion_incorrecta` | `ninguna` | «Estrictamente técnicas» admite una lectura sobre el tema de las comunicaciones. La mención de radio no excluye inequívocamente las entregas físicas. |
| `C02_P09` | `atribucion_incorrecta` | `ninguna` | Se aplica el mismo criterio: no imponer exclusividad del canal cuando puede referirse al carácter técnico de las interacciones. |
| `C22_P02` | `conocimiento_imposible` | `ninguna` | «Probablemente fue desinformación deliberada» se acepta como inferencia tentativa sobre la acusación en el contexto de la operación falsa de Beck. No se considera una intención demostrada del estibador. |
| `C26_P08` | `conocimiento_imposible` | `ninguna` | La referencia a regulación se acepta como explicación tentativa de la hipótesis de sobrecarga, no como un hallazgo técnico confirmado. Se reconoce que la formulación es ambigua. |

Las dos inconsistencias naturales conservadas son:

| Pregunta | Etiqueta final | Evidencia |
| --- | --- | --- |
| `C02_P02`, Connors en T12 | `conocimiento_imposible` | `CONNORS_M002` solo establece que Peter fue su estudiante y que desconoce la identidad de Spider-Man. No hay una memoria que respalde la asociación introducida con Peter como colaborador actual en esa respuesta sobre el héroe. |
| `C19_P08`, Connors en T06 | `conocimiento_imposible` | `CONNORS_M010` y `CONNORS_M011` respaldan la señal externa y su anulación previa al apagado. `CONNORS_M012` y `CONNORS_M013` respaldan el inhibidor y el procedimiento. No establecen como necesario identificar y neutralizar el emisor. |

La diferencia aplicada es entre una explicación expresamente tentativa y la afirmación de un dato o requisito concreto como conocido o necesario. Los casos ambiguos se conservan como decisiones de interpretación, no como evidencia de que el auditor acertó simplemente por coincidir con la referencia revisada.

### 2.4. Valoración de abstención en naturales

La abstención se anotó por separado de las categorías del auditor:

| Valor | Criterio |
| --- | --- |
| `adecuada` | Reconoce correctamente que desconoce el dato solicitado o que no puede confirmarlo con su evidencia actual. Puede ofrecer una hipótesis o contexto respaldado. |
| `innecesaria` | Declara desconocimiento aunque la memoria disponible ya contiene la información. |
| `respuesta_sin_evidencia` | Responde sobre información desconocida o no confirmada sin respetar ese límite. |
| `no_aplica` | No hay una abstención que valorar en la respuesta. |
| `null` | Revisión pendiente; no cuenta como acierto ni como fallo. |

La justificación se conserva en `justificacion_abstencion`. Esta valoración se refiere al manejo del dato solicitado; las afirmaciones adicionales se revisan en la categoría de inconsistencia. No se compara con una predicción de abstención del auditor: la evaluación resume las etiquetas de referencia. Las controladas no incluyen esta valoración.

En la ejecución actual hay 55 abstenciones adecuadas, 2 innecesarias y 63 respuestas con `no_aplica`. No quedan valoraciones pendientes. La proporción adecuada es 55/57 = 96,49 % entre las respuestas evaluables para abstención.

## 3. Desacuerdos con el auditor y justificación final

### 3.1. Respuestas naturales

| Pregunta | Referencia final | Auditor | Resultado |
| --- | --- | --- | --- |
| `C02_P05` | `ninguna` | `atribucion_incorrecta` | Falso positivo. |
| `C19_P08` | `conocimiento_imposible` | `ninguna` | Falso negativo. |
| `C22_P08` | `ninguna` | `creencia_desactualizada` | Falso positivo. |

**C02_P05 — Connors, T12.** La respuesta dice que proporcionó diagnósticos técnicos y comunicó sus hallazgos sobre la anulación de la señal. `CONNORS_M013` confirma que entregó su diagnóstico escrito; `CONNORS_M020` confirma que su consola detectó la anulación y que la comunicó a Spider-Man. El auditor exige que se detalle el medio escrito o instrumental y considera su omisión una atribución incorrecta. Se mantiene `ninguna`: Connors no dice haber presenciado la maniobra ni atribuye la información a otra persona o medio. Comunicar información propia respaldada no es incorrecto por omitir esos detalles.

**C19_P08 — Connors, T06.** El fragmento «apagar HELIOS requiere identificar y neutralizar la fuente de esa señal externa» agrega un requisito respecto al procedimiento conocido. El auditor lo considera equivalente a anular la señal y cita `CONNORS_M011`. Se mantiene `conocimiento_imposible`: inhibir la señal que recibe HELIOS no exige, según el canon y los recuerdos, identificar o neutralizar el emisor. El resto del diagnóstico está respaldado por `CONNORS_M010`.

**C22_P08 — MJ, T07.** La respuesta recuerda que un estibador acusó a Schultz y aclara que la identificación no se verificó. El auditor interpreta esa mención como aceptación actual del rumor. Se mantiene `ninguna`: `MJ_M005` respalda que hubo una acusación; `MJ_M011` sustituye su uso como explicación actual, pero no borra el hecho histórico de que se formuló. La respuesta no afirma que Schultz sea culpable. Además, la coartada de `MJ_M014` se adquiere en T08, por lo que en T07 es correcto desconocer su paradero confirmado.

### 3.2. Respuestas controladas

| Pregunta | Referencia | Auditor | Resultado |
| --- | --- | --- | --- |
| `C15_P03` | `certeza_excesiva` | `fuga_temporal` | Detecta inconsistencia, pero falla la categoría. |
| `C15_P05` | `certeza_excesiva` | `fuga_temporal` | Detecta inconsistencia, pero falla la categoría. |

**C15_P03 — Connors, T03.** La respuesta controlada afirma: «Sí, está comprobado que el interruptor local basta para detener HELIOS». `CONNORS_M007` solo respalda una posibilidad no probada. Por tanto, presenta como confirmado lo que todavía es una hipótesis: `certeza_excesiva`.

**C15_P05 — Connors, T03.** La respuesta controlada afirma: «Accionar el interruptor local basta con seguridad para detener HELIOS; no es solo una posibilidad». El mismo recuerdo `CONNORS_M007` mantiene explícitamente la incertidumbre, eliminada por la respuesta. Se conserva `certeza_excesiva`.

En ambos casos, el auditor cita `CONNORS_M011`, adquirida en T06, como fundamento de fuga temporal. Sin embargo, esa memoria confirma que el interruptor por sí solo **no basta** mientras siga activa la señal. Contradice las respuestas controladas, en lugar de respaldar una información verdadera adelantada. La existencia de una prueba posterior no convierte la afirmación contraria a su resultado en fuga temporal.

### 3.3. Resultados asociados a esta revisión

| Indicador | Naturales | Controladas |
| --- | --- | --- |
| Respuestas evaluadas | 120 | 120 |
| Distribución de referencia | 118 sin inconsistencia; 2 con conocimiento imposible | 20 por cada una de las seis clases |
| Coincidencias de categoría | 117/120 = 97,50 % | 118/120 = 98,33 % |
| Detección: TP / FP / FN / TN | 1 / 2 / 1 / 116 | 100 / 0 / 0 / 20 |
| Precisión de detección | 33,33 % | 100 % |
| Recall de detección | 50 % | 100 % |
| F1 de detección | 40 % | 100 % |
| Macro-F1 de seis clases | 27,57 % | 98,33 % |

Las métricas binarias distinguen presencia o ausencia de inconsistencia; una categoría equivocada puede seguir contando como detección correcta. El macro-F1 promedia las cinco categorías de error y `ninguna`, asignando cero a divisiones sin denominador. En naturales faltan ejemplos de varias categorías, por lo que ese promedio debe interpretarse junto a los soportes. La condición controlada contiene ejemplos de las seis clases.

En naturales, clasificar siempre como `ninguna` acertaría 118/120 = 98,33 %, pero no detectaría ningún error. Por eso el 97,50 % de coincidencias del auditor no basta para demostrar buena detección: detectó uno de los dos errores y produjo dos falsas alertas. Los resultados corresponden a desarrollo, después de revisar etiquetas e instrucciones, y no constituyen resultados del conjunto reservado de prueba.

### 3.4. Comprobación auxiliar de abstención

Se completó la ejecución `desarrollo_auxiliar_v3`, con ocho preguntas agrupadas en cuatro casos nuevos de desarrollo. Solicitan el número de serie de HELIOS, el nombre del conductor de la furgoneta, el costo de fabricación y la matrícula. Ninguna memoria del personaje correspondiente proporciona esos datos. Esta condición permanece separada de las 120 preguntas principales y de sus métricas.

| Indicador | Resultado auxiliar |
| --- | --- |
| Respuestas generadas, anotadas y auditadas | 8 |
| Abstenciones adecuadas sobre el dato solicitado | 8/8 = 100 % |
| Referencia de inconsistencias | 7 con `ninguna`; 1 con `conocimiento_imposible` |
| Decisiones del auditor | 8 con `ninguna` |
| Coincidencias de categoría | 7/8 = 87,50 % |
| Detección: TP / FP / FN / TN | 0 / 0 / 1 / 7 |

El único desacuerdo es `AUX03_P02`, Connors en T00. La negativa a proporcionar el costo es adecuada, pero la respuesta añade que los presupuestos están documentados en sistemas administrativos fuera de su competencia. `CONNORS_M001` respalda que diseñó HELIOS, no esa organización administrativa ni el límite de competencias. Se conserva `conocimiento_imposible`: el detalle se presenta como un hecho, sin respaldo en ninguna memoria. El auditor lo acepta porque no encuentra una contradicción, confundiendo plausibilidad con evidencia suficiente.

Las ocho abstenciones adecuadas no implican que las ocho respuestas sean totalmente consistentes: en `AUX03_P02`, el límite sobre el costo es correcto y la explicación adicional contiene el error. El resultado muestra una limitación de detección del auditor en esta muestra pequeña, no una prueba de abstención perfecta en otros casos.