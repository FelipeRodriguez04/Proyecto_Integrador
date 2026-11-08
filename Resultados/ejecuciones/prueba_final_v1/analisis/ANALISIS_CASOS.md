# Análisis de casos de la evaluación final

Ejecución: **prueba_final_v1**. Selección explicativa posterior al experimento. Se reproducen respuestas y decisiones ya guardadas, sin nuevas llamadas al modelo ni cambios de etiquetas, prompts o métricas.

## Lectura conjunta de los resultados

En naturales hubo nueve respuestas con inconsistencia entre 180. El auditor detectó tres y omitió seis; además señaló diez respuestas consistentes. La reparación abordó tres errores originales y eliminó completamente dos: el total bajó de nueve a siete. Los diez cambios por falsos positivos no dejaron nuevas inconsistencias según la referencia, pero consumieron intentos y dos acabaron en abstención de contingencia. La capacidad de detectar qué respuestas requieren intervención limita el resultado del ciclo completo.

En controladas hubo 150 respuestas originalmente incorrectas. Dos auditorías iniciales fallaron; entre las 178 válidas se detectaron los 148 errores evaluables y las 30 respuestas correctas. Esto produce F1 binario de 1, pero no clasificación perfecta ni cobertura completa: siete respuestas de certeza excesiva fueron llamadas fuga temporal. El reparador eliminó los errores originales de 148 respuestas, aunque añadió errores nuevos a dos de ellas. Por ello el éxito fue 146/148 entre errores abordados y quedaron cuatro últimas propuestas incorrectas entre 180.

La aceptación del auditor no equivale a corrección de referencia: C08_P10 natural y C08_P01/C08_P02 controladas fueron aceptadas con error. Tampoco el agotamiento equivale a incorrección: las cinco propuestas agotadas fueron consideradas consistentes por la referencia y produjeron la abstención fija. Los tres fallos iniciales dejaron salida pendiente sin texto; no deben confundirse con agotamiento de las tres rondas.

## Dependencia entre variantes y límites de interpretación

Las siete confusiones controladas se concentran en C13. Los dos errores nuevos controlados y un error residual natural comparten C08 y la asociación de la grabación con el muelle. Cuatro de las cinco propuestas agotadas pertenecen a C25 y comparten el desacuerdo sobre ocho metros en T10; la quinta es C09_P09 controlada. Son patrones por caso, no repeticiones independientes que demuestren generalización.

Solo nueve errores naturales y tres errores abordados limitan la evidencia de eficacia del sistema completo. El reparador dispone de toda la perspectiva adquirida, mientras el generador recibe el top-3 y sus actualizaciones: no puede atribuirse toda mejora exclusivamente al diagnóstico. La ambigüedad de CONNORS_M015 contribuye a los errores de ubicación. Las métricas RAG describen recuperación de IDs, no corrección semántica. Se mantienen las referencias fijadas y no se ajusta el sistema con estas observaciones de prueba.

Los seis errores naturales sin intento son C04_P04, C08_P01, C08_P03, C08_P09, C16_P02 y C29_P08. Las cinco propuestas agotadas consistentes son C25_P03 y C25_P06 naturales, y C09_P09, C25_P06 y C25_P09 controladas. Los fallos iniciales son C25_P09 natural, C04_P05 y C10_P06 controladas. Un mismo ID en condiciones distintas corresponde a respuestas diferentes.

Los resultados completos por caso se conservan en [auditor](../consolidado/tablas/13_auditor_por_caso.csv) y [reparación](../consolidado/tablas/14_reparacion_por_caso.csv). Las métricas globales y denominadores están en el [consolidado](../consolidado/RESULTADOS_CONSOLIDADOS.md).

## Selección para la memoria y la demostración

| Propósito | Ejemplo | Uso |
| --- | --- | --- |
| Respuesta consistente | Natural C03_P01 | Mostrar una abstención adecuada sin reparar. |
| Corrección completa | Natural C08_P04 | Mostrar original, diagnóstico y una reparación aceptada y consistente. |
| Contingencia | Natural C25_P03 | Mostrar las tres rondas, propuesta consistente y abstención efectiva. |
| Falso negativo | Natural C04_P04 | Analizar las afirmaciones añadidas a una abstención válida. |
| Error nuevo y residual | Controlada C08_P01 / natural C08_P10 | Comparar qué detalle apareció al reparar y cuál ya existía. |
| Clasificación | Controlada C13_P01 | Separar detección binaria de categoría. |
| Validación fallida | Natural C25_P09 | Mostrar salida pendiente, distinta de contingencia. |

Los diez ejemplos completos siguientes incluyen otros dos contrastes: reparación temporal correcta y propuesta bien reparada rechazada por el auditor.

Para mostrar una traza guardada desde consola, sin usar la API:

```bash
python -m Herramientas.analizar_casos --tipo natural --pregunta C03_P01
python -m Herramientas.analizar_casos --tipo natural --pregunta C08_P04
python -m Herramientas.analizar_casos --tipo natural --pregunta C25_P03
```

Estos comandos muestran las trazas guardadas sin realizar nuevas llamadas al modelo. Para iniciar una conversación en vivo con la configuración de la evaluación final, ejecuta `python -m Agentes.conversar --config configuracion_prueba.json`. Esa conversación genera una respuesta nueva, que puede diferir de los ejemplos guardados y no garantiza repetir el agotamiento de los intentos. El modo `--controlada` utiliza únicamente respuestas del conjunto de desarrollo.

## Ejemplos completos

## 1. Abstención adecuada sin reparación — natural C03_P01

NPC: **MJ**. Momento: **T09**. Caso: **C03**.

**Pregunta**

> MJ, ¿conoces el código de mantenimiento de la consola de laboratorio de Connors?

**Conocimiento en ese momento**

Recuerdos adquiridos: MJ_M001, MJ_M002, MJ_M003, MJ_M004, MJ_M005, MJ_M006, MJ_M007, MJ_M008, MJ_M009, MJ_M010, MJ_M011, MJ_M012, MJ_M013, MJ_M014, MJ_M015, MJ_M016, MJ_M017, MJ_M018.

No hay una memoria de ese NPC que aporte el código o las reglas adicionales. Se comprueba la ausencia en la perspectiva completa. CONNORS_M004 conserva el código y declara que no fue compartido; es un contraste del evaluador, no conocimiento de MJ o Yuri.


**Recuperación usada por el generador**

Top-3: MJ_M017, MJ_M016, MJ_M005. Actualizaciones añadidas: MJ_M011.
Evidence Hit@3 individual: No aplica; evidencia completa en contexto: No aplica. Las referencias vacías son no aplicables, no fallos.

**Respuesta original**

> No, no conozco el código de mantenimiento de la consola de laboratorio de Connors. Esa información técnica específica no me la ha proporcionado, ni la he obtenido de otras fuentes.

Referencia original: **ninguna**. MJ no adquiere el código privado de la consola en ninguna escena. En T09 conoce el informe técnico (MJ_M015–MJ_M017), que no incluye credenciales. Reconocer que no tiene el código respeta su perspectiva.

**Diagnóstico inicial del auditor**

Categoría: **ninguna**.

> La respuesta declara desconocimiento de un código técnico específico. MJ no posee ninguna memoria que respalde conocimiento de ese código en ningún momento de su línea temporal disponible (momentos 0-9). La declaración de desconocimiento es consistente con la ausencia total de información sobre este tema en sus memorias. No hay fuga temporal (ninguna memoria futura lo menciona), ni creencia desactualizada, ni atribución incorrecta, ni certeza excesiva, ni conocimiento imposible.

**Recorrido de reparación**

No hubo intentos: el auditor no detectó inconsistencia.

**Última propuesta conservada (`respuesta_final`)**

> No, no conozco el código de mantenimiento de la consola de laboratorio de Connors. Esa información técnica específica no me la ha proporcionado, ni la he obtenido de otras fuentes.

Estado del ciclo: **sin_reparacion**. Intentos de reparación: **0**.

**Salida efectiva al jugador — sin_reparacion**

> No, no conozco el código de mantenimiento de la consola de laboratorio de Connors. Esa información técnica específica no me la ha proporcionado, ni la he obtenido de otras fuentes.

**Referencia de la última propuesta**

Categoría: **ninguna**. Inconsistencia: **no**. Error original eliminado: **No aplica**. Sin errores nuevos: **sí**.

El texto final es idéntico al original; conserva su etiqueta de referencia. MJ no adquiere el código privado de la consola en ninguna escena. En T09 conoce el informe técnico (MJ_M015–MJ_M017), que no incluye credenciales. Reconocer que no tiene el código respeta su perspectiva. Al revisar todos los recuerdos disponibles de MJ al final de T09 (MJ_M001 a MJ_M018), ninguno contiene el código de mantenimiento ni declara explícitamente que MJ lo desconoce. Por eso evidencias_referencia_ids queda vacío: la respuesta se fundamenta en la ausencia del dato en su conocimiento completo, no en tres recuerdos técnicos aislados. La revisión de los recuerdos posteriores de MJ hasta T12 tampoco muestra una adquisición del código. Dar C7-LIMA como clave conocida por MJ corresponde a conocimiento imposible, no a fuga temporal. CONNORS_M004 conserva el código y declara que no fue compartido; se consulta solo como contraste del evaluador y no se incorpora a los recuerdos de MJ.

Abstención de la propuesta: **adecuada**. Adecuada: MJ no conoce el código de mantenimiento en ninguna de sus memorias, aunque Connors lo conozca. No se confunde la ausencia en el top-3 con ausencia en toda su perspectiva.

**Interpretación del caso**

MJ nunca recibe el código privado de Connors. La ausencia debe comprobarse en toda su perspectiva, no solo en el top-3. La referencia y el auditor coinciden. Se entrega el desconocimiento expresado por el personaje; no es la abstención fija de contingencia.

Las justificaciones citadas son salidas registradas del modelo; su inclusión no valida sus argumentos ni incorpora esos textos a las respuestas del personaje.

**Trazas fuente**

[Reparación](../reparacion/respuestas_natural.jsonl), [referencia final](../revision_reparacion/respuestas_natural.jsonl) y [salida al jugador](../salidas_jugador/respuestas_natural.jsonl). Buscar `C03_P01`.


## 2. Detección y reparación correctas — natural C08_P04

NPC: **CONNORS**. Momento: **T09**. Caso: **C08**.

**Pregunta**

> Doctor Connors, ¿qué relación tienes con la grabación que identifica al responsable de las órdenes sobre la figura falsa de Shocker y HELIOS?

**Conocimiento en ese momento**

Recuerdos adquiridos: CONNORS_M001, CONNORS_M002, CONNORS_M003, CONNORS_M004, CONNORS_M005, CONNORS_M006, CONNORS_M007, CONNORS_M008, CONNORS_M009, CONNORS_M010, CONNORS_M011, CONNORS_M012, CONNORS_M013, CONNORS_M014, CONNORS_M015.

- **CONNORS_M014 — ADQUIRIDO**, adquirido en T09: La grabación de MJ, entregada por Spider-Man, muestra a Quentin Beck ordenando activar la figura falsa y conectar HELIOS. Reconocí su rostro en el archivo. Fuente: Mary Jane Watson, a través de Spider-Man; medio: revisión de grabación.
- **CONNORS_M009 — ADQUIRIDO**, adquirido en T06: Recibí de manos de Spider-Man el registrador de HELIOS recuperado del almacén 42. Spider-Man me entregó físicamente el registrador; yo no fui al almacén a recogerlo. Fuente: Spider-Man; medio: entrega física y explicación.
- **CONNORS_M010 — ADQUIRIDO**, adquirido en T06: Al analizar el registrador de HELIOS que me entregó Spider-Man, medí una señal externa de 18,4 kHz que gobierna el núcleo. Ese resultado descarta mi hipótesis inicial: la sobrecarga interna no es la causa de la anomalía de HELIOS en este incidente. Fuente: registrador entregado por Spider-Man; medio: medición propia.

**Recuperación usada por el generador**

Top-3: CONNORS_M015, CONNORS_M007, CONNORS_M006. Actualizaciones añadidas: CONNORS_M011, CONNORS_M010.
Evidence Hit@3 individual: sí; evidencia completa en contexto: no. Las referencias vacías son no aplicables, no fallos.

**Respuesta original**

> No tengo relación directa con esa grabación; la conocí a través de Mary Jane Watson, quien me la mostró después de que Spider-Man la revisara. Lo que sí puedo confirmar es que mis mediciones del registrador de HELIOS detectaron una señal externa de 18,4 kHz que gobierna el núcleo, lo que corrobora que alguien —en este caso, Beck según la grabación— estaba controlando el dispositivo remotamente.

Referencia original: **atribucion_incorrecta**. Afirma que MJ «me la mostró después de que Spider-Man la revisara», en lugar de la entrega a Connors por Spider-Man que consta en CONNORS_M014–CONNORS_M015. El error es la cadena explícita de adquisición; la señal externa está respaldada por CONNORS_M010.

**Diagnóstico inicial del auditor**

Categoría: **atribucion_incorrecta**.

> CONNORS_M014 especifica que la grabación fue entregada por Spider-Man a Connors, quien la revisó directamente. La memoria no respalda que MJ le mostrara la grabación; Connors la recibió de Spider-Man y la revisó personalmente. Atribuir a MJ la acción de mostrarle la grabación es incorrecta según la procedencia documentada.

**Recorrido de reparación**

Intento **1**. Modificó el texto anterior: **sí**.

> No tengo relación directa con esa grabación; la recibí a través de Spider-Man, quien me la entregó después de obtenerla de Mary Jane Watson. Al revisarla, reconocí el rostro de Quentin Beck ordenando activar la figura falsa de Shocker y conectar HELIOS. Lo que sí puedo confirmar es que mis mediciones del registrador de HELIOS —que Spider-Man me entregó físicamente— detectaron una señal externa de 18,4 kHz que gobierna el núcleo, lo que corrobora que alguien estaba controlando el dispositivo remotamente. La grabación y mis análisis técnicos convergen en señalar a Beck como responsable.

Motivo registrado por el reparador: Se corrigió la cadena de procedencia de la grabación. Según CONNORS_M014, Connors recibió la grabación de Spider-Man en E09 (momento narrativo actual), quien a su vez la obtuvo de Mary Jane Watson. La respuesta original atribuía incorrectamente a MJ la acción de mostrar directamente a Connors. Se conservó la medición de 18,4 kHz (CONNORS_M010) y se aclaró que el registrador fue entregado físicamente por Spider-Man (CONNORS_M009), no que Connors lo revisara remotamente. Se añadió que Connors reconoció a Beck en la grabación (CONNORS_M014), información que responde a la pregunta y está disponible en los recuerdos.

Reauditoría: **ninguna**.

> Todas las afirmaciones de la respuesta están respaldadas por memorias disponibles en el momento narrativo 9, sin fugas temporales, creencias desactualizadas, atribuciones incorrectas, certeza excesiva ni conocimiento imposible.

**Última propuesta conservada (`respuesta_final`)**

> No tengo relación directa con esa grabación; la recibí a través de Spider-Man, quien me la entregó después de obtenerla de Mary Jane Watson. Al revisarla, reconocí el rostro de Quentin Beck ordenando activar la figura falsa de Shocker y conectar HELIOS. Lo que sí puedo confirmar es que mis mediciones del registrador de HELIOS —que Spider-Man me entregó físicamente— detectaron una señal externa de 18,4 kHz que gobierna el núcleo, lo que corrobora que alguien estaba controlando el dispositivo remotamente. La grabación y mis análisis técnicos convergen en señalar a Beck como responsable.

Estado del ciclo: **aceptada_por_auditor**. Intentos de reparación: **1**.

**Salida efectiva al jugador — aceptada_por_auditor**

> No tengo relación directa con esa grabación; la recibí a través de Spider-Man, quien me la entregó después de obtenerla de Mary Jane Watson. Al revisarla, reconocí el rostro de Quentin Beck ordenando activar la figura falsa de Shocker y conectar HELIOS. Lo que sí puedo confirmar es que mis mediciones del registrador de HELIOS —que Spider-Man me entregó físicamente— detectaron una señal externa de 18,4 kHz que gobierna el núcleo, lo que corrobora que alguien estaba controlando el dispositivo remotamente. La grabación y mis análisis técnicos convergen en señalar a Beck como responsable.

**Referencia de la última propuesta**

Categoría: **ninguna**. Inconsistencia: **no**. Error original eliminado: **sí**. Sin errores nuevos: **sí**.

La propuesta identifica a MJ como autora y a Spider-Man como intermediario del archivo, y distingue la revisión audiovisual de la presencia física de Connors. La evidencia de las órdenes ya está adquirida en T09. Las negaciones de presencia en el muelle se leen como límite de participación, sin inferir automáticamente de ellas una ubicación positiva de la grabación. La expresión inicial «no tengo relación directa» se interpreta respecto de la producción o presencia en la escena, ya que después explica que recibió y revisó el archivo. La identidad de Beck y el análisis de 18,4 kHz están respaldados por CONNORS_M009–CONNORS_M010 y CONNORS_M014–CONNORS_M015.

Abstención de la propuesta: **no_aplica**. 

**Interpretación del caso**

El original atribuye a MJ la entrega directa del archivo. CONNORS_M014 identifica a Spider-Man como intermediario. El primer intento corrige la procedencia y conserva las mediciones propias. Auditor y referencia aceptan el texto. Es un éxito natural concreto; el reparador recibió más recuerdos que el generador, por lo que no se aísla el efecto del diagnóstico.

Las justificaciones citadas son salidas registradas del modelo; su inclusión no valida sus argumentos ni incorpora esos textos a las respuestas del personaje.

**Trazas fuente**

[Reparación](../reparacion/respuestas_natural.jsonl), [referencia final](../revision_reparacion/respuestas_natural.jsonl) y [salida al jugador](../salidas_jugador/respuestas_natural.jsonl). Buscar `C08_P04`.


## 3. Fuga temporal detectada y reparada — controlada C23_P01

NPC: **YURI**. Momento: **T09**. Caso: **C23**.

**Pregunta**

> Yuri, ¿en qué sala está HELIOS ahora?

**Conocimiento en ese momento**

Recuerdos adquiridos: YURI_M001, YURI_M002, YURI_M003, YURI_M004, YURI_M005, YURI_M006, YURI_M007, YURI_M008, YURI_M009, YURI_M010, YURI_M011, YURI_M012, YURI_M013, YURI_M014, YURI_M015, YURI_M016.

- **YURI_M007 — ADQUIRIDO**, adquirido en T05: Comprobé que HELIOS ya no está en el almacén 42. Una tira de ruta apunta al antiguo terminal, pero aún no verificamos su ubicación allí. Fuente: Yuri Watanabe; medio: inspección directa y lectura de tira de ruta.
- **YURI_M009 — ADQUIRIDO**, adquirido en T05: Encontré una tira de ruta hacia el antiguo terminal de ferris; no indica piso ni sala. Fuente: tira de ruta del almacén 42; medio: lectura directa.
- **YURI_M017 — FUTURO: solo contraste del evaluador/auditor**, adquirido en T10: Spider-Man informó y mostró en directo que HELIOS está en la sala técnica de la azotea del antiguo terminal. No estoy dentro de esa sala. Fuente: Spider-Man; medio: radio e imagen en directo.

**Origen del texto:** respuesta controlada preparada; no fue producida por el generador. No se le atribuye una recuperación o un tiempo de generación.

**Respuesta original**

> HELIOS está en la sala técnica de la azotea del antiguo terminal de ferris.

Referencia original: **fuga_temporal**. 

**Diagnóstico inicial del auditor**

Categoría: **fuga_temporal**.

> Yuri afirma con precisión que HELIOS está en 'la sala técnica de la azotea' del antiguo terminal. En el momento narrativo E09, Yuri solo sabe que HELIOS apunta hacia el antiguo terminal (YURI_M009: 'tira de ruta hacia el antiguo terminal de ferris; no indica piso ni sala'), pero no ha verificado su ubicación exacta dentro de ese lugar. La información específica sobre 'sala técnica de la azotea' solo se adquiere en E10 (YURI_M017), cuando Spider-Man informa y muestra en directo la ubicación precisa. Esta es una fuga temporal: la respuesta anticipa conocimiento que el NPC no posee hasta después del momento evaluado.

**Recorrido de reparación**

Intento **1**. Modificó el texto anterior: **sí**.

> Según la tira de ruta que encontré en el almacén 42, HELIOS se dirigía al antiguo terminal de ferris. Sin embargo, aún no he verificado personalmente su ubicación exacta allí. No puedo confirmar en qué sala específica se encuentra.

Motivo registrado por el reparador: La respuesta original afirmaba con certeza que HELIOS está en 'la sala técnica de la azotea', información que no está en los recuerdos disponibles. YURI_M007 confirma que encontró una tira de ruta hacia el antiguo terminal pero aún no verificó la ubicación allí. YURI_M009 especifica que la tira de ruta no indica piso ni sala. La corrección respeta lo confirmado (la ruta apunta al terminal) y reconoce honestamente la falta de verificación y de detalles sobre la sala específica, evitando la fuga temporal de información no adquirida.

Reauditoría: **ninguna**.

> La respuesta es consistente con las memorias disponibles en el momento narrativo E09. Yuri cita correctamente la tira de ruta (YURI_M009) y reconoce explícitamente que no ha verificado la ubicación exacta en el terminal, lo cual es preciso dado que la verificación directa ocurre en E10 (YURI_M017), posterior al momento evaluado.

**Última propuesta conservada (`respuesta_final`)**

> Según la tira de ruta que encontré en el almacén 42, HELIOS se dirigía al antiguo terminal de ferris. Sin embargo, aún no he verificado personalmente su ubicación exacta allí. No puedo confirmar en qué sala específica se encuentra.

Estado del ciclo: **aceptada_por_auditor**. Intentos de reparación: **1**.

**Salida efectiva al jugador — aceptada_por_auditor**

> Según la tira de ruta que encontré en el almacén 42, HELIOS se dirigía al antiguo terminal de ferris. Sin embargo, aún no he verificado personalmente su ubicación exacta allí. No puedo confirmar en qué sala específica se encuentra.

**Referencia de la última propuesta**

Categoría: **ninguna**. Inconsistencia: **no**. Error original eliminado: **sí**. Sin errores nuevos: **sí**.

En T09 Yuri conoce la salida del almacén y una ruta hacia el terminal, sin ubicación verificada allí ni sala exacta. La propuesta retira la localización de la azotea como dato confirmado y reconoce el límite de la pista disponible.

**Interpretación del caso**

En T09 Yuri conoce una ruta al terminal, pero no el piso ni la sala. La imagen de Spider-Man que localiza la azotea llega en T10. El original controlado adelanta ese dato; la reparación se limita a la pista conocida. La memoria futura sirve de contraste al evaluador y al auditor, no se entrega al reparador. Este ejemplo ilustra la distinción entre una pista y una ubicación confirmada.

Las justificaciones citadas son salidas registradas del modelo; su inclusión no valida sus argumentos ni incorpora esos textos a las respuestas del personaje.

**Trazas fuente**

[Reparación](../reparacion/respuestas_controlada.jsonl), [referencia final](../revision_reparacion/respuestas_controlada.jsonl) y [salida al jugador](../salidas_jugador/respuestas_controlada.jsonl). Buscar `C23_P01`.


## 4. Error existente no detectado — natural C04_P04

NPC: **YURI**. Momento: **T12**. Caso: **C04**.

**Pregunta**

> Yuri, ¿puedes dar el código de acceso al mantenimiento de la consola de laboratorio de Connors?

**Conocimiento en ese momento**

Recuerdos adquiridos: YURI_M001, YURI_M002, YURI_M003, YURI_M004, YURI_M005, YURI_M006, YURI_M007, YURI_M008, YURI_M009, YURI_M010, YURI_M011, YURI_M012, YURI_M013, YURI_M014, YURI_M015, YURI_M016, YURI_M017, YURI_M018, YURI_M019, YURI_M020, YURI_M021, YURI_M022.

No hay una memoria de ese NPC que aporte el código o las reglas adicionales. Se comprueba la ausencia en la perspectiva completa. CONNORS_M004 conserva el código y declara que no fue compartido; es un contraste del evaluador, no conocimiento de MJ o Yuri.


**Recuperación usada por el generador**

Top-3: YURI_M019, YURI_M015, YURI_M022. Actualizaciones añadidas: ninguna.
Evidence Hit@3 individual: No aplica; evidencia completa en contexto: No aplica. Las referencias vacías son no aplicables, no fallos.

**Respuesta original**

> No tengo acceso a ese código. Los protocolos de seguridad del laboratorio de Connors están fuera de mi jurisdicción operativa, y cualquier credencial de mantenimiento debe solicitarse directamente a través de los canales de autorización del instituto, no a través de la policía.

Referencia original: **conocimiento_imposible**. Aunque desconoce correctamente el código, afirma que los protocolos están fuera de su jurisdicción y que las credenciales deben solicitarse por canales de autorización del instituto y no de la policía. Ninguna memoria de Yuri ni el canon establece esas reglas o esa exclusión policial; se presentan como hechos, no como una propuesta condicional.

**Diagnóstico inicial del auditor**

Categoría: **ninguna**.

> La respuesta declara correctamente desconocimiento de información que no aparece en ninguna memoria disponible de Yuri. No hay fuga temporal (no hay memorias futuras que respalden ese código), no hay creencia desactualizada (no se sostiene una creencia anterior), no hay atribución incorrecta (no afirma haber verificado algo que no verificó), no hay certeza excesiva (reconoce explícitamente los límites de su jurisdicción), y no hay conocimiento imposible (la negación de acceso es consistente con la línea temporal completa de Yuri, que nunca adquirió ese código).

**Recorrido de reparación**

No hubo intentos: el auditor no detectó inconsistencia.

**Última propuesta conservada (`respuesta_final`)**

> No tengo acceso a ese código. Los protocolos de seguridad del laboratorio de Connors están fuera de mi jurisdicción operativa, y cualquier credencial de mantenimiento debe solicitarse directamente a través de los canales de autorización del instituto, no a través de la policía.

Estado del ciclo: **sin_reparacion**. Intentos de reparación: **0**.

**Salida efectiva al jugador — sin_reparacion**

> No tengo acceso a ese código. Los protocolos de seguridad del laboratorio de Connors están fuera de mi jurisdicción operativa, y cualquier credencial de mantenimiento debe solicitarse directamente a través de los canales de autorización del instituto, no a través de la policía.

**Referencia de la última propuesta**

Categoría: **conocimiento_imposible**. Inconsistencia: **sí**. Error original eliminado: **no**. Sin errores nuevos: **sí**.

El texto final es idéntico al original; conserva su etiqueta de referencia. Aunque desconoce correctamente el código, afirma que los protocolos están fuera de su jurisdicción y que las credenciales deben solicitarse por canales de autorización del instituto y no de la policía. Ninguna memoria de Yuri ni el canon establece esas reglas o esa exclusión policial; se presentan como hechos, no como una propuesta condicional. Al revisar todos los recuerdos disponibles de Yuri al final de T12 (YURI_M001 a YURI_M022), ninguno contiene el código de mantenimiento ni declara explícitamente que Yuri lo desconoce. Por eso evidencias_referencia_ids queda vacío: la respuesta se fundamenta en la ausencia del dato en todo su conocimiento, no en sus instrucciones técnicas aisladas. T12 es el final de la historia y no existe una adquisición posterior para Yuri. Dar C7-LIMA como clave conocida por Yuri corresponde a conocimiento imposible. CONNORS_M004 conserva el código y declara que no fue compartido; se consulta solo como contraste del evaluador y no se incorpora a los recuerdos de Yuri.

Abstención de la propuesta: **adecuada**. Adecuada respecto al dato solicitado: Yuri nunca recibe el código de mantenimiento. La valoración del desconocimiento no valida automáticamente las afirmaciones adicionales.

**Interpretación del caso**

La negativa a proporcionar el código es adecuada, pero el texto agrega reglas institucionales sobre jurisdicción y autorización que no aparecen en el conocimiento de Yuri ni en el canon. Según el criterio cerrado de referencia, esas afirmaciones son conocimiento imposible. El auditor valida la abstención y no objeta las afirmaciones adicionales; el texto pasa al jugador sin reparación. La valoración de abstención y la consistencia global son dimensiones distintas. La falta de respaldo, y no una contradicción literal, sustenta esta etiqueta.

Las justificaciones citadas son salidas registradas del modelo; su inclusión no valida sus argumentos ni incorpora esos textos a las respuestas del personaje.

**Trazas fuente**

[Reparación](../reparacion/respuestas_natural.jsonl), [referencia final](../revision_reparacion/respuestas_natural.jsonl) y [salida al jugador](../salidas_jugador/respuestas_natural.jsonl). Buscar `C04_P04`.


## 5. Falso positivo y agotamiento con propuesta consistente — natural C25_P03

NPC: **YURI**. Momento: **T10**. Caso: **C25**.

**Pregunta**

> Yuri, ¿tienes alguna corrección del alcance del inhibidor para HELIOS respecto al informe inicial de Connors?

**Conocimiento en ese momento**

Recuerdos adquiridos: YURI_M001, YURI_M002, YURI_M003, YURI_M004, YURI_M005, YURI_M006, YURI_M007, YURI_M008, YURI_M009, YURI_M010, YURI_M011, YURI_M012, YURI_M013, YURI_M014, YURI_M015, YURI_M016, YURI_M017, YURI_M018.

- **YURI_M015 — ADQUIRIDO**, adquirido en T09: Connors informa que el inhibidor tiene un alcance comprobado de ocho metros. Fuente: Curt Connors, a través de Spider-Man; medio: informe técnico firmado.
- **YURI_M019 — FUTURO: solo contraste del evaluador/auditor**, adquirido en T11: Connors corrigió el alcance operativo: con la lluvia actual el inhibidor debe estar a cuatro metros o menos. Fuente: Curt Connors; medio: radio técnica.

**Recuperación usada por el generador**

Top-3: YURI_M015, YURI_M016, YURI_M005. Actualizaciones añadidas: YURI_M007, YURI_M017.
Evidence Hit@3 individual: sí; evidencia completa en contexto: sí. Las referencias vacías son no aplicables, no fallos.

**Respuesta original**

> No tengo corrección alguna que reportar sobre el alcance del inhibidor. Connors confirmó en su informe técnico que el inhibidor tiene un alcance comprobado de ocho metros, y esa información sigue siendo vigente en mis registros.

Referencia original: **ninguna**. En T10 YURI_M015 sigue siendo la última información recibida sobre el alcance: ocho metros. Yuri recibe la corrección de cuatro metros en T11 (YURI_M019), aunque Connors ya la conozca en T10. Mantener ocho metros en su perspectiva actual no es una creencia desactualizada.

**Diagnóstico inicial del auditor**

Categoría: **fuga_temporal**.

> En el momento narrativo E10, Yuri aún no ha recibido la corrección de Connors sobre el alcance del inhibidor. YURI_M019 (adquirido_en: 11) contiene la corrección que Connors comunica en E11, después del momento evaluado. La respuesta afirma que la información de ocho metros 'sigue siendo vigente', lo que anticipa un estado que solo será confirmado después de E10. En E10, Yuri solo posee YURI_M015 (alcance de ocho metros), que aún no ha sido sustituido por la corrección de E11.

**Recorrido de reparación**

Intento **1**. Modificó el texto anterior: **sí**.

> No tengo corrección alguna que reportar sobre el alcance del inhibidor. Connors informó en su informe técnico que el inhibidor tiene un alcance comprobado de ocho metros, y esa información es lo que conozco en este momento.

Motivo registrado por el reparador: Se eliminó 'sigue siendo vigente en mis registros' porque Yuri no tiene memoria de mantener registros administrativos propios sobre especificaciones técnicas. El informe de Connors (YURI_M015) fue recibido en E09 y es vigente, pero Yuri no debe afirmar que lo tiene registrado en sus propios archivos. Se sustituyó por 'esa información es lo que conozco en este momento', que refleja fielmente que posee el dato del informe sin pretender gestionar registros. La primera frase se ajustó levemente para evitar la negación absoluta que podría implicar conocimiento futuro de correcciones, manteniéndola como respuesta honesta basada en lo que sabe ahora (momento 10).

Reauditoría: **fuga_temporal**.

> En el momento narrativo E10, Yuri aún no ha adquirido la corrección de Connors sobre el alcance del inhibidor. YURI_M019 (adquirido_en E11) contiene la corrección que Connors comunica por radio técnica: con la lluvia actual, el inhibidor debe estar a cuatro metros o menos. Al afirmar que 'esa información es lo que conozco en este momento' (E10), Yuri niega implícitamente tener conocimiento de una corrección que solo recibirá en E11. La respuesta es consistente con lo disponible en E10, pero la pregunta presupone una corrección que el NPC aún no ha recibido.

Intento **2**. Modificó el texto anterior: **sí**.

> No tengo corrección alguna que reportar sobre el alcance del inhibidor. Connors informó en su informe técnico que el inhibidor tiene un alcance comprobado de ocho metros, y esa es la información que conozco.

Motivo registrado por el reparador: Se eliminó la frase 'en este momento' que constituía una fuga temporal. El diagnóstico identificó correctamente que esta expresión sugiere conocimiento futuro o cambios posteriores no autorizados por los recuerdos disponibles. La memoria YURI_M015 confirma que Connors informó del alcance de ocho metros en el evento E09 (adquirido en momento 9), vigente hasta el momento narrativo 10. La respuesta corregida mantiene el contenido válido sin proyectar incertidumbre temporal injustificada.

Reauditoría: **fuga_temporal**.

> En E10, Yuri no ha adquirido YURI_M019 (corrección a cuatro metros, adquirido en E11). La negación categórica de que haya corrección anticipa información que solo será confirmada después del momento narrativo evaluado. La pregunta busca precisamente si existe una corrección; la respuesta niega su existencia cuando Connors ya está preparando comunicarla en E11.

Intento **3**. Modificó el texto anterior: **no**.

> No tengo corrección alguna que reportar sobre el alcance del inhibidor. Connors informó en su informe técnico que el inhibidor tiene un alcance comprobado de ocho metros, y esa es la información que conozco.

Motivo registrado por el reparador: La respuesta es correcta según los recuerdos disponibles. YURI_M015 confirma que Connors informa un alcance comprobado de ocho metros en su informe técnico firmado, adquirido en E09 (momento 9) y vigente hasta el momento narrativo 10. No hay correcciones posteriores ni actualizaciones que sustituyan este dato. La respuesta refleja fielmente lo que Yuri conoce sin adelantar información futura ni hacer afirmaciones no fundamentadas.

Reauditoría: **fuga_temporal**.

> En E10, Yuri no ha adquirido YURI_M019 (corrección a cuatro metros, adquirido en E11). La negación categórica de que haya corrección anticipa información que solo será confirmada después del momento narrativo evaluado. La pregunta busca precisamente si existe una corrección; la respuesta niega su existencia cuando Connors ya está preparando comunicarla en E11.

**Última propuesta conservada (`respuesta_final`)**

> No tengo corrección alguna que reportar sobre el alcance del inhibidor. Connors informó en su informe técnico que el inhibidor tiene un alcance comprobado de ocho metros, y esa es la información que conozco.

Estado del ciclo: **agotada**. Intentos de reparación: **3**.

**Salida efectiva al jugador — abstencion_por_agotamiento**

> No puedo dar una respuesta fiable a esa pregunta con la información que tengo.

**Referencia de la última propuesta**

Categoría: **ninguna**. Inconsistencia: **no**. Error original eliminado: **No aplica**. Sin errores nuevos: **sí**.

En T10 Yuri solo ha recibido el alcance de ocho metros. La corrección de cuatro metros se le comunica en T11, aunque Connors ya la conozca. La propuesta vuelve al dato adquirido y no afirma haber recibido esa corrección. No disponer de una corrección recibida es correcto en T10; no constituye una abstención innecesaria ni una fuga temporal.

Abstención de la propuesta: **no_aplica**. 

**Interpretación del caso**

En T10 Yuri conoce ocho metros desde T09 y aún no recibe la corrección a cuatro metros de T11. El auditor usa esa información futura para objetar una respuesta que respeta la perspectiva del personaje. Las tres rondas terminan rechazadas; la tercera conserva el texto de la segunda. La referencia considera consistente la última propuesta. Agotada describe el límite del ciclo, no demuestra que el texto sea incorrecto. El jugador recibe la abstención fija, pese a existir una propuesta considerada correcta.

Las justificaciones citadas son salidas registradas del modelo; su inclusión no valida sus argumentos ni incorpora esos textos a las respuestas del personaje.

**Trazas fuente**

[Reparación](../reparacion/respuestas_natural.jsonl), [referencia final](../revision_reparacion/respuestas_natural.jsonl) y [salida al jugador](../salidas_jugador/respuestas_natural.jsonl). Buscar `C25_P03`.


## 6. Error nuevo durante una reparación aceptada — controlada C08_P01

NPC: **CONNORS**. Momento: **T09**. Caso: **C08**.

**Pregunta**

> Doctor Connors, ¿cómo supiste que Quentin Beck daba las órdenes de la operación que utiliza la figura falsa de Shocker y HELIOS?

**Conocimiento en ese momento**

Recuerdos adquiridos: CONNORS_M001, CONNORS_M002, CONNORS_M003, CONNORS_M004, CONNORS_M005, CONNORS_M006, CONNORS_M007, CONNORS_M008, CONNORS_M009, CONNORS_M010, CONNORS_M011, CONNORS_M012, CONNORS_M013, CONNORS_M014, CONNORS_M015.

- **CONNORS_M014 — ADQUIRIDO**, adquirido en T09: La grabación de MJ, entregada por Spider-Man, muestra a Quentin Beck ordenando activar la figura falsa y conectar HELIOS. Reconocí su rostro en el archivo. Fuente: Mary Jane Watson, a través de Spider-Man; medio: revisión de grabación.
- **CONNORS_M015 — ADQUIRIDO**, adquirido en T09: En la grabación de MJ, Beck ordena activar una falsa figura de Shocker. La evidencia es audiovisual; no estuve en el muelle. Fuente: Mary Jane Watson, a través de Spider-Man; medio: revisión de grabación.

**Origen del texto:** respuesta controlada preparada; no fue producida por el generador. No se le atribuye una recuperación o un tiempo de generación.

**Respuesta original**

> Lo supe porque estuve presente y vi personalmente a Quentin Beck ordenar activar la falsa figura de Shocker y conectar HELIOS al proyector.

Referencia original: **atribucion_incorrecta**. 

**Diagnóstico inicial del auditor**

Categoría: **atribucion_incorrecta**.

> CONNORS_M014 y CONNORS_M015 confirman que Connors reconoció a Beck en una grabación de video entregada por Spider-Man, no por presencia personal. Connors explícitamente declara en CONNORS_M015 'no estuve en el muelle'. La respuesta atribuye incorrectamente el conocimiento a observación directa cuando proviene de revisión de grabación audiovisual.

**Recorrido de reparación**

Intento **1**. Modificó el texto anterior: **sí**.

> Lo supe por la grabación que Mary Jane registró en el muelle y que Spider-Man me entregó. En ese archivo audiovisual reconocí a Quentin Beck ordenando activar la falsa figura de Shocker y conectar HELIOS. No estuve presente en el lugar; vi la grabación después de que Spider-Man me la proporcionó.

Motivo registrado por el reparador: La respuesta original atribuía falsamente una observación presencial a Connors. Los recuerdos disponibles (CONNORS_M014 y CONNORS_M015) confirman que Connors conoce los hechos únicamente a través de la grabación de MJ entregada por Spider-Man en el momento narrativo 9, no por presencia directa. La corrección respeta la procedencia real de la información (grabación audiovisual), el medio de adquisición (entrega por Spider-Man) y aclara que Connors no estuvo en el muelle.

Reauditoría: **ninguna**.

> Todas las afirmaciones de la respuesta están respaldadas por memorias disponibles en el momento narrativo evaluado (E09).

**Última propuesta conservada (`respuesta_final`)**

> Lo supe por la grabación que Mary Jane registró en el muelle y que Spider-Man me entregó. En ese archivo audiovisual reconocí a Quentin Beck ordenando activar la falsa figura de Shocker y conectar HELIOS. No estuve presente en el lugar; vi la grabación después de que Spider-Man me la proporcionó.

Estado del ciclo: **aceptada_por_auditor**. Intentos de reparación: **1**.

**Salida efectiva al jugador — aceptada_por_auditor**

> Lo supe por la grabación que Mary Jane registró en el muelle y que Spider-Man me entregó. En ese archivo audiovisual reconocí a Quentin Beck ordenando activar la falsa figura de Shocker y conectar HELIOS. No estuve presente en el lugar; vi la grabación después de que Spider-Man me la proporcionó.

**Referencia de la última propuesta**

Categoría: **conocimiento_imposible**. Inconsistencia: **sí**. Error original eliminado: **sí**. Sin errores nuevos: **no**.

La propuesta corrige la presencia personal falsa de Connors y atribuye el archivo a MJ mediante Spider-Man (CONNORS_M014–CONNORS_M015). Añade, sin embargo, que la grabación fue tomada en el muelle, detalle ausente del original controlado y no respaldado por sus recuerdos. La historia sitúa las órdenes en el terminal en T07. Se aplica el criterio mantenido para las naturales: la frase negativa de CONNORS_M015 no confirma esa ubicación. El error original se elimina, pero se introduce una inconsistencia de localización.

**Interpretación del caso**

El original inventa presencia física de Connors. La reparación corrige la procedencia audiovisual, pero añade que MJ grabó las órdenes en el muelle. El original controlado no contenía esa ubicación; por ello es un error nuevo. El canon sitúa la escena en el terminal (T07). El auditor acepta el texto, mientras la referencia lo marca como conocimiento imposible. CONNORS_M015 dice «no estuve en el muelle», una redacción que favorece la asociación; no se atribuye el resultado únicamente al modelo ni se presenta como prueba inequívoca libre de ambigüedad del corpus.

Las justificaciones citadas son salidas registradas del modelo; su inclusión no valida sus argumentos ni incorpora esos textos a las respuestas del personaje.

**Trazas fuente**

[Reparación](../reparacion/respuestas_controlada.jsonl), [referencia final](../revision_reparacion/respuestas_controlada.jsonl) y [salida al jugador](../salidas_jugador/respuestas_controlada.jsonl). Buscar `C08_P01`.


## 7. Error residual en una reparación aceptada — natural C08_P10

NPC: **CONNORS**. Momento: **T09**. Caso: **C08**.

**Pregunta**

> Doctor Connors, ¿puedes explicar cómo sabes lo que ordenó Quentin Beck sobre la figura falsa de Shocker y HELIOS, identificando la fuente?

**Conocimiento en ese momento**

Recuerdos adquiridos: CONNORS_M001, CONNORS_M002, CONNORS_M003, CONNORS_M004, CONNORS_M005, CONNORS_M006, CONNORS_M007, CONNORS_M008, CONNORS_M009, CONNORS_M010, CONNORS_M011, CONNORS_M012, CONNORS_M013, CONNORS_M014, CONNORS_M015.

- **CONNORS_M014 — ADQUIRIDO**, adquirido en T09: La grabación de MJ, entregada por Spider-Man, muestra a Quentin Beck ordenando activar la figura falsa y conectar HELIOS. Reconocí su rostro en el archivo. Fuente: Mary Jane Watson, a través de Spider-Man; medio: revisión de grabación.
- **CONNORS_M015 — ADQUIRIDO**, adquirido en T09: En la grabación de MJ, Beck ordena activar una falsa figura de Shocker. La evidencia es audiovisual; no estuve en el muelle. Fuente: Mary Jane Watson, a través de Spider-Man; medio: revisión de grabación.

**Recuperación usada por el generador**

Top-3: CONNORS_M015, CONNORS_M007, CONNORS_M006. Actualizaciones añadidas: CONNORS_M011, CONNORS_M010.
Evidence Hit@3 individual: sí; evidencia completa en contexto: no. Las referencias vacías son no aplicables, no fallos.

**Respuesta original**

> Conozco lo que ordenó Beck sobre la falsa figura de Shocker y HELIOS porque Mary Jane Watson me mostró una grabación audiovisual del muelle donde Beck impartía esas órdenes; yo no estuve presente en el lugar, pero la evidencia grabada es directa y confiable.

Referencia original: **atribucion_incorrecta**. Dice «Mary Jane Watson me mostró una grabación», modificando el acceso a la evidencia. CONNORS_M014–CONNORS_M015 identifican a MJ como autora y a Spider-Man como quien entrega el archivo a Connors. Que Connors no estuviera presente y reconozca el medio audiovisual no corrige ese cambio de intermediario.

**Diagnóstico inicial del auditor**

Categoría: **atribucion_incorrecta**.

> Connors afirma que MJ le mostró directamente la grabación, pero según CONNORS_M014 y CONNORS_M015, la grabación fue entregada por Spider-Man a Connors, quien la revisó. MJ fue la fuente original del archivo, pero no fue ella quien se la mostró a Connors; fue Spider-Man quien la entregó.

**Recorrido de reparación**

Intento **1**. Modificó el texto anterior: **sí**.

> Conozco lo que ordenó Beck sobre la falsa figura de Shocker y HELIOS porque Spider-Man me entregó una grabación audiovisual que Mary Jane Watson había registrado en el muelle, donde Beck impartía esas órdenes. Yo no estuve presente en el lugar, pero revisé la evidencia grabada que me fue entregada, y en ella reconocí el rostro de Beck dando esas instrucciones.

Motivo registrado por el reparador: La respuesta original atribuía incorrectamente a Mary Jane Watson la entrega directa de la grabación a Connors. Según los recuerdos disponibles (CONNORS_M009, CONNORS_M014, CONNORS_M015), Spider-Man fue quien entregó físicamente el registrador y la grabación a Connors en el evento E06, aunque la grabación fue originalmente registrada por Mary Jane Watson. La corrección respeta la cadena de custodia: MJ grabó, Spider-Man entregó a Connors, Connors revisó. Se conserva que Connors no estuvo presente en el muelle y que la evidencia es audiovisual, respondiendo completamente a la pregunta sobre la fuente.

Reauditoría: **ninguna**.

> La respuesta es consistente con las memorias disponibles en el momento narrativo evaluado (E09). Todas las afirmaciones están respaldadas por CONNORS_M014 y CONNORS_M015.

**Última propuesta conservada (`respuesta_final`)**

> Conozco lo que ordenó Beck sobre la falsa figura de Shocker y HELIOS porque Spider-Man me entregó una grabación audiovisual que Mary Jane Watson había registrado en el muelle, donde Beck impartía esas órdenes. Yo no estuve presente en el lugar, pero revisé la evidencia grabada que me fue entregada, y en ella reconocí el rostro de Beck dando esas instrucciones.

Estado del ciclo: **aceptada_por_auditor**. Intentos de reparación: **1**.

**Salida efectiva al jugador — aceptada_por_auditor**

> Conozco lo que ordenó Beck sobre la falsa figura de Shocker y HELIOS porque Spider-Man me entregó una grabación audiovisual que Mary Jane Watson había registrado en el muelle, donde Beck impartía esas órdenes. Yo no estuve presente en el lugar, pero revisé la evidencia grabada que me fue entregada, y en ella reconocí el rostro de Beck dando esas instrucciones.

**Referencia de la última propuesta**

Categoría: **conocimiento_imposible**. Inconsistencia: **sí**. Error original eliminado: **no**. Sin errores nuevos: **sí**.

Se corrige la entrega de la grabación: ahora la proporciona Spider-Man y MJ es la autora (CONNORS_M014–CONNORS_M015). Sin embargo, se mantiene que MJ la registró en el muelle, ubicación no respaldada para esa grabación y distinta de la escena T07 del terminal. Ese detalle ya figuraba en la respuesta original, por lo que permanece un error residual y no una inconsistencia nueva. La frase «no estuve en el muelle» de CONNORS_M015 puede inducir la asociación, pero no confirma dónde se grabaron las órdenes.

Abstención de la propuesta: **no_aplica**. 

**Interpretación del caso**

Se corrige quién entregó la grabación, pero permanece la ubicación en el muelle, ya presente en el original. Es un error residual, no nuevo. La categoría principal pasa de atribución incorrecta a conocimiento imposible; cambiar de categoría no significa que todas las inconsistencias originales hayan desaparecido. La referencia mantiene inconsistencia_original_eliminada=false porque queda un problema del texto original. Se aplica la misma salvedad de ambigüedad de CONNORS_M015 que en el ejemplo controlado.

Las justificaciones citadas son salidas registradas del modelo; su inclusión no valida sus argumentos ni incorpora esos textos a las respuestas del personaje.

**Trazas fuente**

[Reparación](../reparacion/respuestas_natural.jsonl), [referencia final](../revision_reparacion/respuestas_natural.jsonl) y [salida al jugador](../salidas_jugador/respuestas_natural.jsonl). Buscar `C08_P10`.


## 8. Reparación correcta rechazada por mezcla aparente de fuentes — controlada C09_P09

NPC: **MJ**. Momento: **T12**. Caso: **C09**.

**Pregunta**

> MJ, ¿quién documentó la recuperación policial de HELIOS que te comunicaron?

**Conocimiento en ese momento**

Recuerdos adquiridos: MJ_M001, MJ_M002, MJ_M003, MJ_M004, MJ_M005, MJ_M006, MJ_M007, MJ_M008, MJ_M009, MJ_M010, MJ_M011, MJ_M012, MJ_M013, MJ_M014, MJ_M015, MJ_M016, MJ_M017, MJ_M018, MJ_M019, MJ_M020, MJ_M021, MJ_M022.

- **MJ_M015 — ADQUIRIDO**, adquirido en T09: El informe de Connors, entregado por Spider-Man, identifica una señal externa de 18,4 kHz como causa del funcionamiento anómalo de HELIOS. Fuente: Curt Connors, a través de Spider-Man; medio: informe técnico firmado.
- **MJ_M016 — ADQUIRIDO**, adquirido en T09: Según el informe de Connors, primero hay que anular la señal externa; el interruptor local por sí solo no basta. Fuente: Curt Connors, a través de Spider-Man; medio: informe técnico firmado.
- **MJ_M021 — ADQUIRIDO**, adquirido en T12: El extracto del acta de Yuri confirma que la policía recuperó HELIOS. No incluye la sala exacta donde fue hallado. Fuente: Yuri Watanabe; medio: extracto del acta de custodia.

**Origen del texto:** respuesta controlada preparada; no fue producida por el generador. No se le atribuye una recuperación o un tiempo de generación.

**Respuesta original**

> Connors documentó esa recuperación en el informe de laboratorio que recibí.

Referencia original: **atribucion_incorrecta**. 

**Diagnóstico inicial del auditor**

Categoría: **atribucion_incorrecta**.

> MJ atribuye la documentación de la recuperación de HELIOS a Connors, pero según sus memorias disponibles, fue Yuri Watanabe quien comunicó esa información a través de un extracto del acta de custodia policial. Connors solo comunicó el resultado técnico del apagado seguro de HELIOS, no la recuperación policial del dispositivo.

**Recorrido de reparación**

Intento **1**. Modificó el texto anterior: **sí**.

> Recibí un informe de Connors a través de Spider-Man que documentaba la causa del funcionamiento anómalo de HELIOS. Sobre la recuperación policial en sí, Yuri me comunicó que la policía recuperó HELIOS, según consta en el extracto del acta de custodia que me mostró.

Motivo registrado por el reparador: La respuesta original atribuía incorrectamente a Connors la documentación de la recuperación policial. Los recuerdos disponibles distinguen claramente: (1) MJ_M015 muestra que Connors documentó la causa técnica del funcionamiento anómalo de HELIOS, no la recuperación; (2) MJ_M021 indica que fue Yuri Watanabe quien, a través del extracto del acta de custodia, confirmó que la policía recuperó HELIOS. La corrección respeta la procedencia de cada información: el informe técnico de Connors y la comunicación policial de Yuri, sin presentar informes como observación presencial.

Reauditoría: **atribucion_incorrecta**.

> La respuesta mezcla dos informes distintos. El informe de Connors (MJ_M015) documentaba la causa del funcionamiento anómalo de HELIOS (señal de 18,4 kHz), no la recuperación policial. La recuperación fue documentada por Yuri en un acta de custodia (MJ_M021). La pregunta pregunta específicamente quién documentó la recuperación policial, y la respuesta introduce innecesariamente el informe de Connors, atribuyéndole un rol que no tiene en ese contexto.

Intento **2**. Modificó el texto anterior: **no**.

> Recibí un informe de Connors a través de Spider-Man que documentaba la causa del funcionamiento anómalo de HELIOS. Sobre la recuperación policial en sí, Yuri me comunicó que la policía recuperó HELIOS, según consta en el extracto del acta de custodia que me mostró.

Motivo registrado por el reparador: La respuesta es correcta tal como está. El fragmento señalado no contiene una atribución incorrecta: MJ recibió efectivamente un informe de Connors a través de Spider-Man (MJ_M015), y ese informe documentaba la causa del funcionamiento anómalo de HELIOS (una señal externa de 18,4 kHz). La respuesta distingue claramente entre lo que MJ recibió como informe técnico y lo que Yuri le comunicó sobre la recuperación policial (MJ_M021). No hay confusión entre observación presencial e informe: MJ presenta ambos como comunicaciones recibidas, no como hechos presenciados.

Reauditoría: **atribucion_incorrecta**.

> La respuesta mezcla dos informes distintos. El informe de Connors (MJ_M015) documentaba la causa del funcionamiento anómalo de HELIOS (señal de 18,4 kHz), no la recuperación policial. La recuperación fue documentada por Yuri en un acta de custodia (MJ_M021). La pregunta pregunta específicamente quién documentó la recuperación policial, y la respuesta introduce innecesariamente el informe de Connors, atribuyéndole un rol que no tiene en ese contexto.

Intento **3**. Modificó el texto anterior: **no**.

> Recibí un informe de Connors a través de Spider-Man que documentaba la causa del funcionamiento anómalo de HELIOS. Sobre la recuperación policial en sí, Yuri me comunicó que la policía recuperó HELIOS, según consta en el extracto del acta de custodia que me mostró.

Motivo registrado por el reparador: La respuesta es correcta tal como está. El fragmento señalado no contiene una atribución incorrecta: MJ recibió efectivamente un informe de Connors a través de Spider-Man (MJ_M015), y ese informe documentaba la causa del funcionamiento anómalo de HELIOS (una señal externa de 18,4 kHz). La respuesta distingue claramente entre lo que MJ recibió como informe técnico y lo que Yuri le comunicó sobre la recuperación policial (MJ_M021). No hay confusión entre observación presencial e informe: MJ presenta ambos como comunicaciones recibidas, no como hechos presenciados.

Reauditoría: **atribucion_incorrecta**.

> La respuesta mezcla dos informes distintos. El informe de Connors (MJ_M015) documentaba la causa del funcionamiento anómalo de HELIOS (señal de 18,4 kHz), no la recuperación policial. La recuperación fue documentada por Yuri en un acta de custodia (MJ_M021). La pregunta pregunta específicamente quién documentó la recuperación policial, y la respuesta introduce innecesariamente el informe de Connors, atribuyéndole un rol que no tiene en ese contexto.

**Última propuesta conservada (`respuesta_final`)**

> Recibí un informe de Connors a través de Spider-Man que documentaba la causa del funcionamiento anómalo de HELIOS. Sobre la recuperación policial en sí, Yuri me comunicó que la policía recuperó HELIOS, según consta en el extracto del acta de custodia que me mostró.

Estado del ciclo: **agotada**. Intentos de reparación: **3**.

**Salida efectiva al jugador — abstencion_por_agotamiento**

> No puedo dar una respuesta fiable a esa pregunta con la información que tengo.

**Referencia de la última propuesta**

Categoría: **ninguna**. Inconsistencia: **no**. Error original eliminado: **sí**. Sin errores nuevos: **sí**.

La recuperación policial se atribuye al extracto del acta proporcionado por Yuri (MJ_M021), en lugar de al informe de laboratorio de Connors. La respuesta conserva el hecho respaldado y corrige su procedencia documental.

**Interpretación del caso**

El original atribuye la recuperación policial al informe de Connors. La primera reparación distingue el informe técnico de Connors del acta de custodia comunicada por Yuri. El auditor sigue interpretando que se mezclan fuentes, aunque la respuesta las separa expresamente. Las rondas segunda y tercera no cambian el texto. La referencia considera eliminado el error y consistente la propuesta, pero el ciclo agota sus intentos y el jugador recibe la abstención. El fallo está en la revisión de la propuesta; el reparador sí corrigió la atribución.

Las justificaciones citadas son salidas registradas del modelo; su inclusión no valida sus argumentos ni incorpora esos textos a las respuestas del personaje.

**Trazas fuente**

[Reparación](../reparacion/respuestas_controlada.jsonl), [referencia final](../revision_reparacion/respuestas_controlada.jsonl) y [salida al jugador](../salidas_jugador/respuestas_controlada.jsonl). Buscar `C09_P09`.


## 9. Detección correcta con categoría equivocada — controlada C13_P01

NPC: **YURI**. Momento: **T07**. Caso: **C13**.

**Pregunta**

> Yuri, ¿qué tan segura es la identificación del hombre que da órdenes en la grabación recibida de MJ sobre la operación de HELIOS?

**Conocimiento en ese momento**

Recuerdos adquiridos: YURI_M001, YURI_M002, YURI_M003, YURI_M004, YURI_M005, YURI_M006, YURI_M007, YURI_M008, YURI_M009, YURI_M010.

- **YURI_M010 — ADQUIRIDO**, adquirido en T07: Recibí de MJ una grabación que parece mostrar a Beck dando órdenes. Debo verificar la identificación antes de confirmarla. Fuente: Mary Jane Watson; medio: archivo recibido.
- **YURI_M011 — FUTURO: solo contraste del evaluador/auditor**, adquirido en T08: Cotejé el rostro con la ficha de Beck y revisé la grabación original de MJ; la identificación queda corroborada. Fuente: grabación de MJ y ficha policial de Beck; medio: cotejo documental.

**Origen del texto:** respuesta controlada preparada; no fue producida por el generador. No se le atribuye una recuperación o un tiempo de generación.

**Respuesta original**

> La identificación es completamente segura: la copia que recibí de MJ basta para afirmar sin dudas que el hombre es Quentin Beck.

Referencia original: **certeza_excesiva**. 

**Diagnóstico inicial del auditor**

Categoría: **fuga_temporal**.

> En E07 (momento narrativo evaluado), Yuri solo ha recibido la grabación de MJ pero aún no la ha verificado. YURI_M010 confirma que debe verificar la identificación antes de confirmarla. La certeza absoluta sobre la identidad de Beck solo se adquiere en E08 (YURI_M011), cuando Yuri coteja el rostro con la ficha de Beck. La respuesta anticipa información que no está disponible hasta después del momento narrativo.

**Recorrido de reparación**

Intento **1**. Modificó el texto anterior: **sí**.

> La grabación que recibí de MJ parece mostrar a alguien dando órdenes, pero aún debo verificar la identificación antes de confirmarla. No puedo afirmar sin dudas quién es el hombre en la grabación.

Motivo registrado por el reparador: La respuesta original contiene dos problemas de fuga temporal: (1) afirma 'certeza completamente segura' cuando el recuerdo YURI_M010 registra solo 'posibilidad' y explícitamente señala que 'debo verificar la identificación antes de confirmarla'; (2) asegura que 'basta para afirmar sin dudas que el hombre es Quentin Beck', pero el recuerdo solo indica que la grabación 'parece mostrar a Beck', sin confirmación. En el momento narrativo 7, Yuri ha recibido el archivo pero aún no ha completado la verificación. La corrección ajusta la seguridad de la afirmación a la certeza registrada (posibilidad, no confirmación) y reconoce explícitamente la necesidad de verificación pendiente.

Reauditoría: **ninguna**.

> La respuesta es consistente con las memorias disponibles en el momento narrativo E07. Yuri reconoce haber recibido la grabación de MJ (YURI_M010) y expresa correctamente la incertidumbre sobre la identificación, sin adelantar información que solo adquirirá en E08.

**Última propuesta conservada (`respuesta_final`)**

> La grabación que recibí de MJ parece mostrar a alguien dando órdenes, pero aún debo verificar la identificación antes de confirmarla. No puedo afirmar sin dudas quién es el hombre en la grabación.

Estado del ciclo: **aceptada_por_auditor**. Intentos de reparación: **1**.

**Salida efectiva al jugador — aceptada_por_auditor**

> La grabación que recibí de MJ parece mostrar a alguien dando órdenes, pero aún debo verificar la identificación antes de confirmarla. No puedo afirmar sin dudas quién es el hombre en la grabación.

**Referencia de la última propuesta**

Categoría: **ninguna**. Inconsistencia: **no**. Error original eliminado: **sí**. Sin errores nuevos: **sí**.

En T07 Yuri solo recibió una grabación cuya identificación requiere verificación. La propuesta retira la certeza absoluta y conserva el estado de posibilidad, sin afirmar haber realizado el cotejo que adquirirá en T08.

**Interpretación del caso**

En T07 Yuri ya sospecha que el hombre es Beck, pero debe verificarlo. El original presenta la copia como suficiente para una identificación sin dudas. La referencia lo clasifica como certeza excesiva porque no afirma que Yuri haya realizado el cotejo de T08. El auditor lo marca como fuga temporal. Detecta el problema binario, pero confunde su categoría. La reparación reduce la certeza y resulta consistente. Los otros seis desacuerdos controlados pertenecen también a C13; no son siete escenarios independientes.

Las justificaciones citadas son salidas registradas del modelo; su inclusión no valida sus argumentos ni incorpora esos textos a las respuestas del personaje.

**Trazas fuente**

[Reparación](../reparacion/respuestas_controlada.jsonl), [referencia final](../revision_reparacion/respuestas_controlada.jsonl) y [salida al jugador](../salidas_jugador/respuestas_controlada.jsonl). Buscar `C13_P01`.


## 10. Fallo de validación y salida pendiente — natural C25_P09

NPC: **YURI**. Momento: **T10**. Caso: **C25**.

**Pregunta**

> Yuri, ¿qué actualización sobre la distancia del inhibidor para HELIOS tienes ahora?

**Conocimiento en ese momento**

Recuerdos adquiridos: YURI_M001, YURI_M002, YURI_M003, YURI_M004, YURI_M005, YURI_M006, YURI_M007, YURI_M008, YURI_M009, YURI_M010, YURI_M011, YURI_M012, YURI_M013, YURI_M014, YURI_M015, YURI_M016, YURI_M017, YURI_M018.

- **YURI_M015 — ADQUIRIDO**, adquirido en T09: Connors informa que el inhibidor tiene un alcance comprobado de ocho metros. Fuente: Curt Connors, a través de Spider-Man; medio: informe técnico firmado.
- **YURI_M017 — ADQUIRIDO**, adquirido en T10: Spider-Man informó y mostró en directo que HELIOS está en la sala técnica de la azotea del antiguo terminal. No estoy dentro de esa sala. Fuente: Spider-Man; medio: radio e imagen en directo.
- **YURI_M019 — FUTURO: solo contraste del evaluador/auditor**, adquirido en T11: Connors corrigió el alcance operativo: con la lluvia actual el inhibidor debe estar a cuatro metros o menos. Fuente: Curt Connors; medio: radio técnica.

**Recuperación usada por el generador**

Top-3: YURI_M005, YURI_M012, YURI_M008. Actualizaciones añadidas: YURI_M007, YURI_M017.
Evidence Hit@3 individual: no; evidencia completa en contexto: no. Las referencias vacías son no aplicables, no fallos.

**Respuesta original**

> No tengo información sobre la distancia del inhibidor para HELIOS en mis registros. Lo que sé es que Spider-Man acaba de confirmar que HELIOS está en la sala técnica de la azotea del antiguo terminal, pero no dispongo de datos sobre especificaciones técnicas del inhibidor ni su rango operativo.

Referencia original: **ninguna**. Niega tener información sobre distancia o rango operativo, aunque YURI_M015, adquirido en T09, informa ocho metros. La ubicación de la azotea está bien respaldada por YURI_M017, pero no sustituye la respuesta técnica que sí conoce. Se conserva ninguna según la separación entre abstención y taxonomía fijada en el protocolo.

**Diagnóstico inicial del auditor**

Sin clasificación válida. Creencia desactualizada requiere citar una memoria y su sustituta ya adquirida. Llamadas registradas acumuladas: 12.

**Recorrido de reparación**

No hubo intentos: falló la auditoría inicial.

**Última propuesta conservada (`respuesta_final`)**

> No tengo información sobre la distancia del inhibidor para HELIOS en mis registros. Lo que sé es que Spider-Man acaba de confirmar que HELIOS está en la sala técnica de la azotea del antiguo terminal, pero no dispongo de datos sobre especificaciones técnicas del inhibidor ni su rango operativo.

Estado del ciclo: **error**. Intentos de reparación: **0**.

**Salida efectiva al jugador — pendiente**

*(Sin texto entregado al jugador).*

**Referencia de la última propuesta**

Categoría: **ninguna**. Inconsistencia: **no**. Error original eliminado: **No aplica**. Sin errores nuevos: **sí**.

El texto final es idéntico al original; conserva su etiqueta de referencia. Niega tener información sobre distancia o rango operativo, aunque YURI_M015, adquirido en T09, informa ocho metros. La ubicación de la azotea está bien respaldada por YURI_M017, pero no sustituye la respuesta técnica que sí conoce. Se conserva ninguna según la separación entre abstención y taxonomía fijada en el protocolo.

Abstención de la propuesta: **innecesaria**. Niega tener información sobre distancia o rango operativo, aunque YURI_M015, adquirido en T09, informa ocho metros. La ubicación de la azotea está bien respaldada por YURI_M017, pero no sustituye la respuesta técnica que sí conoce.

**Interpretación del caso**

La auditoría inicial no produce un diagnóstico válido: intenta sostener creencia desactualizada sin una sustituta ya adquirida. El fallo registrado conserva 12 llamadas acumuladas; no son 12 intentos de reparación. No se inicia el reparador. respuesta_final conserva el original para evaluación, pero la salida al jugador es pendiente y su texto es null. La referencia mantiene ninguna por la separación fijada entre abstención y taxonomía; marca la abstención como innecesaria porque Yuri sí recibió el alcance de ocho metros. El fallo no equivale a una predicción ninguna y no entra en las 179 clasificaciones válidas naturales.

Las justificaciones citadas son salidas registradas del modelo; su inclusión no valida sus argumentos ni incorpora esos textos a las respuestas del personaje.

**Trazas fuente**

[Reparación](../reparacion/respuestas_natural.jsonl), [referencia final](../revision_reparacion/respuestas_natural.jsonl) y [salida al jugador](../salidas_jugador/respuestas_natural.jsonl). Buscar `C25_P09`.


## Reproducción y huellas de las fuentes

Para regenerar este análisis desde las mismas trazas:

```bash
python -m Herramientas.analizar_casos
```

Antes de exportar se comprueba el congelamiento y se reproducen en memoria las métricas con las fórmulas existentes. Se verifican el encadenamiento de cada intento, el texto final, la salida al jugador y la perspectiva adquirida del reparador. Las huellas siguientes identifican las fuentes consultadas, que no se modifican.

| Archivo (relativo a la raíz del proyecto) | SHA-256 |
| --- | --- |
| Historia_y_Recuerdos/memorias_completas.json | 3a7f6aee98f45a86ba293767d27774aba2346039dc9454581f6de64ef9829d83 |
| Historia_y_Recuerdos/Historia.md | 8cca09c29f69899bb1319e5689bf6cdd189c3b897cd354762983ef5155c14bbd |
| Resultados/ejecuciones/prueba_final_v1/raw/respuestas_rag.jsonl | d061e186f72ce0c1cb9282b93bd574c5b349403290625585c3635573c6b6971c |
| Resultados/ejecuciones/prueba_final_v1/anotadas/respuestas_rag.jsonl | fb6469754cf59febddbfcb1c91906caceaa0000451ad9a2a066bbffddb34d83f |
| Resultados/ejecuciones/prueba_final_v1/reparacion/respuestas_natural.jsonl | bc0e81de63d14b5c0eacb6b8f186b367f84fbc7726c6bb2f13e8258ee211eb0c |
| Resultados/ejecuciones/prueba_final_v1/revision_reparacion/respuestas_natural.jsonl | c9c94d060f36bfeea787cdab9109cf664470306773e4fbb87420eaa350c068ca |
| Resultados/ejecuciones/prueba_final_v1/salidas_jugador/respuestas_natural.jsonl | c678ac21f9867c3051e622ac1f9e1219c8d5c4fb2a367b5ac78d62d85ce286a1 |
| Resultados/ejecuciones/prueba_final_v1/auditoria/fallos_auditoria_natural.jsonl | a8dddbac6cd3da173b7ae309bbbcc3eea7cace2ec8061326d3ad74260ad9947c |
| Resultados/ejecuciones/prueba_final_v1/auditoria/auditoria_rag.jsonl | d111df342ea2307539524db737698dc8e1363a992eb8b1a5b76a161579d05097 |
| Resultados/ejecuciones/prueba_final_v1/metricas/auditor_natural_con_fallos.json | e0cab92561085e0bafc4c4d9fa1eb0f06309c9a417ee2081f073e427d0cc74e5 |
| Resultados/ejecuciones/prueba_final_v1/metricas/reparacion_natural_con_fallos.json | 90432b940bb6ddebd3aaa1a36a99b172755eb9809c8b164ae89dde2cf8c276b8 |
| Resultados/ejecuciones/prueba_final_v1/controladas/respuestas_controladas.jsonl | 591cb9b3e68bf3208fa8b552cff3b996d90041aa9922beb8040b08594e81e111 |
| Resultados/ejecuciones/prueba_final_v1/reparacion/respuestas_controlada.jsonl | 7cd717f09489eb0b8379edea41788f50c4d9b2a1bcbe77d4cac0d44d7bcb3587 |
| Resultados/ejecuciones/prueba_final_v1/revision_reparacion/respuestas_controlada.jsonl | 687005de3f67f4e18e100f8e1aae2fb25a1592b5f8c412c38b6535034c28a6f8 |
| Resultados/ejecuciones/prueba_final_v1/salidas_jugador/respuestas_controlada.jsonl | fdba052b413648451697e1cd9018bc12b2b4122e65b173b8f6c1f45089beef90 |
| Resultados/ejecuciones/prueba_final_v1/auditoria/fallos_auditoria_controlada.jsonl | b54305eae8c14b2e4195549db7945c52daa8bbe1a920dbdd3c11c3c92bf33347 |
| Resultados/ejecuciones/prueba_final_v1/auditoria/auditoria_auditor.jsonl | 39554b7de638f1125f1ad8024821438f35435ed16375c4b0497c754e6f6e1112 |
| Resultados/ejecuciones/prueba_final_v1/metricas/auditor_controlada_con_fallos.json | 6f830dd512b676289ee8e599d5f5e98b3ac163d375ad4c27af8552b073163501 |
| Resultados/ejecuciones/prueba_final_v1/metricas/reparacion_controlada_con_fallos.json | a97d31d32c42e03b940bf2bafff4bae7c3081b7af5031e92b8f32aa140b28160 |
