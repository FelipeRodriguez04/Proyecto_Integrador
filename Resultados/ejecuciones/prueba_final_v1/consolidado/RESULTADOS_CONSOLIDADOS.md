# Resultados consolidados de la evaluación final

Ejecución: **prueba_final_v1**. Conjunto: **prueba**. Fecha de consolidación: **6 de noviembre de 2026**.

Este material reúne los resultados finales para su incorporación a la memoria. Las cifras se verificaron con las fuentes y fórmulas existentes, sin regenerar respuestas, cambiar etiquetas ni ejecutar modelos.

## Alcance y denominadores

- Conjunto original: 180 preguntas por condición, derivadas de 18 casos de diez preguntas.
- Auditor: métricas de clasificación sobre 179 salidas válidas naturales y 178 controladas; la cobertura y los tres fallos se informan por separado.
- Reparación: valoración de las propuestas conservadas de los 180 IDs en cada condición, incluidos los originales sin intento por fallo inicial.
- Salida al jugador: cinco abstenciones por agotamiento y tres salidas pendientes. Sus textos no heredan la valoración de la propuesta conservada.
- Recuperación: 160 preguntas evaluables; 20 referencias vacías son no aplicables.
- No se calculan intervalos de confianza ni bootstrap. Las variantes de un caso no son observaciones narrativas independientes.

Las referencias se prepararon con asistencia de IA y revisión del autor. Las etiquetas naturales C08_P06, C30_P07 y C05_P08 fueron corregidas después de consultar auditorías. Las decisiones y huellas conservan ese momento; no se declara una segunda revisión humana independiente o ciega. La ambigüedad de CONNORS_M015 sobre el muelle afecta algunos errores de localización y debe acompañar su interpretación.

## Tablas principales

### Tabla 1. Composición y cobertura de la evaluación

La evaluación distingue el conjunto original completo de las salidas que cumplen el contrato del auditor. Los fallos conservan sus identificadores y no se convierten en predicciones sin inconsistencia.

| Medida | Naturales | Controladas |
| --- | --- | --- |
| Preguntas | 180 | 180 |
| Casos narrativos | 18 | 18 |
| NPC | 3 | 3 |
| Respuestas con inconsistencia inicial | 9 | 150 |
| Auditorías válidas | 179 | 178 |
| Fallos de validación de auditoría | 1 | 2 |
| Cobertura válida del auditor | 99,44 % | 98,89 % |

**Nota.** Ambas condiciones usan las mismas 180 preguntas agrupadas en 18 casos de diez preguntas. La cobertura mide salidas válidas, no corrección del diagnóstico.

[Tabla CSV](tablas/01_composicion_cobertura.csv)

### Tabla 2. Distribución de las categorías de referencia

Las naturales contienen nueve respuestas con inconsistencia y no cubren todas las categorías positivas. Las controladas contienen 30 respuestas por cada una de las seis clases.

| Categoría | Nat. total | Nat. válidas | Nat. fallos | Ctrl. total | Ctrl. válidas | Ctrl. fallos |
| --- | --- | --- | --- | --- | --- | --- |
| Fuga temporal | 0 | 0 | 0 | 30 | 30 | 0 |
| Creencia desactualizada | 0 | 0 | 0 | 30 | 30 | 0 |
| Atribución incorrecta | 4 | 4 | 0 | 30 | 29 | 1 |
| Certeza excesiva | 0 | 0 | 0 | 30 | 30 | 0 |
| Conocimiento imposible | 5 | 5 | 0 | 30 | 29 | 1 |
| Sin inconsistencia | 171 | 170 | 1 | 30 | 30 | 0 |

**Nota.** Total: referencias originales. Válidas: referencias cuya auditoría produjo una salida válida. Fallos: preguntas sin clasificación válida; no son una séptima categoría.

[Tabla CSV](tablas/02_distribucion_referencia.csv)

### Tabla 3. Detección y clasificación del auditor

El auditor obtiene F1 binario de 27,27 % en naturales y 100 % en controladas evaluables. La exactitud de las naturales debe leerse junto a la línea base debido al predominio de respuestas consistentes. El cambio de prevalencia y los errores explícitos de las controladas impiden trasladar ese rendimiento directamente a las naturales.

| Métrica | Naturales (n=179) | Controladas (n=178) |
| --- | --- | --- |
| Precisión binaria | 23,08 % | 100,00 % |
| Recall binario | 33,33 % | 100,00 % |
| F1 binario | 27,27 % | 100,00 % |
| Macro-F1 (seis clases) | 21,43 % | 96,06 % |
| Exactitud binaria | 91,06 % | 100,00 % |
| Exactitud de categoría | 90,50 % | 96,07 % |
| Exactitud de la línea base siempre ninguna | 94,97 % | 16,85 % |

**Nota.** Métricas condicionales a obtener una auditoría válida: 179/180 naturales y 178/180 controladas. Macro-F1 mantiene las seis clases; el cálculo asigna cero a denominadores cero. La precisión, recall y F1 no se dividen directamente entre n.

[Tabla CSV](tablas/03_auditor_global.csv)

### Tabla 4. Conteos de detección binaria

En naturales se detectan tres de nueve errores, se omiten seis y se generan diez falsas alarmas. En controladas se detectan los 148 errores evaluables y se aceptan las 30 respuestas consistentes; dos preguntas con error quedan sin diagnóstico válido.

| Condición | Total | Válidas | TP | FP | FN | TN | Fallos |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Naturales | 180 | 179 | 3 | 10 | 6 | 160 | 1 |
| Controladas | 180 | 178 | 148 | 0 | 0 | 30 | 2 |

**Nota.** TP: error detectado; FP: respuesta consistente señalada; FN: error no detectado; TN: respuesta consistente aceptada. TP+FP+FN+TN suma las salidas válidas; al añadir los fallos se recupera el total original.

[Tabla CSV](tablas/04_confusion_binaria.csv)

### Tabla 5. Resultados del auditor por categoría

Las siete confusiones de las controladas son certeza excesiva clasificada como fuga temporal y pertenecen a C13. En naturales, la detección binaria de un error de conocimiento imposible como atribución cuenta como TP, pero no como acierto de su categoría.

| Condición | Categoría | Soporte | Predicciones | Aciertos | Precisión | Recall | F1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Naturales | Fuga temporal | 0 | 3 | 0 | 0,00 % | 0,00 % | 0,00 % |
| Naturales | Creencia desactualizada | 0 | 1 | 0 | 0,00 % | 0,00 % | 0,00 % |
| Naturales | Atribución incorrecta | 4 | 8 | 2 | 25,00 % | 50,00 % | 33,33 % |
| Naturales | Certeza excesiva | 0 | 0 | 0 | 0,00 % | 0,00 % | 0,00 % |
| Naturales | Conocimiento imposible | 5 | 1 | 0 | 0,00 % | 0,00 % | 0,00 % |
| Naturales | Sin inconsistencia | 170 | 166 | 160 | 96,39 % | 94,12 % | 95,24 % |
| Controladas | Fuga temporal | 30 | 37 | 30 | 81,08 % | 100,00 % | 89,55 % |
| Controladas | Creencia desactualizada | 30 | 30 | 30 | 100,00 % | 100,00 % | 100,00 % |
| Controladas | Atribución incorrecta | 29 | 29 | 29 | 100,00 % | 100,00 % | 100,00 % |
| Controladas | Certeza excesiva | 30 | 23 | 23 | 100,00 % | 76,67 % | 86,79 % |
| Controladas | Conocimiento imposible | 29 | 29 | 29 | 100,00 % | 100,00 % | 100,00 % |
| Controladas | Sin inconsistencia | 30 | 30 | 30 | 100,00 % | 100,00 % | 100,00 % |

**Nota.** Soporte: referencias de esa clase entre las salidas válidas; predicciones: veces que el auditor la asignó. Una clase con soporte cero no permite estimar su detección en esa condición, aunque el programa registre cero en las métricas.

[Tabla CSV](tablas/05_auditor_por_categoria.csv)

### Tabla 6. Efecto del ciclo sobre las propuestas conservadas

Las propuestas naturales pasan de nueve a siete respuestas con error; seis errores no recibieron intentos por falta de detección. En controladas se eliminan 148 errores originales y aparecen dos nuevos, de modo que quedan cuatro respuestas incorrectas. La corrección de una propuesta no prueba que haya sido aceptada o entregada al jugador.

| Medida | Naturales | Controladas |
| --- | --- | --- |
| Respuestas con intentos | 13 | 148 |
| Respuestas modificadas | 13 | 148 |
| Errores antes | 9/180 (5,00 %) | 150/180 (83,33 %) |
| Errores en la última propuesta | 7/180 (3,89 %) | 4/180 (2,22 %) |
| Errores originales eliminados | 2/9 (22,22 %) | 148/150 (98,67 %) |
| Éxito entre errores abordados | 2/3 (66,67 %) | 146/148 (98,65 %) |
| Respuestas con errores residuales | 7 | 2 |
| Respuestas con errores nuevos | 0 | 2 |
| Intervenciones por falso positivo | 10 | 0 |
| Finales con error tras falso positivo | 0 | 0 |
| Contenido correcto conservado | 13/13 (100,00 %) | 148/148 (100,00 %) |
| Respuesta suficiente | 13/13 (100,00 %) | 148/148 (100,00 %) |

**Nota.** Se evalúa respuesta_final de los 180 registros, incluidos los originales conservados por fallo. Éxito: original con error, al menos un intento, error eliminado y final consistente sin errores nuevos. El denominador de eliminación incluye todos los errores originales. Suficiencia y conservación se evalúan entre respuestas con intentos y no equivalen a ausencia de inconsistencia.

[Tabla CSV](tablas/06_reparacion_global.csv)

### Tabla 7. Reparación por categoría

Las dos reparaciones controladas con errores nuevos proceden de atribución incorrecta y terminan con conocimiento imposible. La memoria ambigua sobre el muelle contribuye a esos dos juicios y debe acompañar su interpretación.

| Condición | Categoría | Originales | Casos | Con intentos | Éxito | Residuales (origen) | Nuevos (final) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Naturales | Fuga temporal | 0 | 0 | 0 | No aplica (0 evaluables) | 0 | 0 |
| Naturales | Creencia desactualizada | 0 | 0 | 0 | No aplica (0 evaluables) | 0 | 0 |
| Naturales | Atribución incorrecta | 4 | 2 | 2 | 1/2 (50,00 %) | 3 | 0 |
| Naturales | Certeza excesiva | 0 | 0 | 0 | No aplica (0 evaluables) | 0 | 0 |
| Naturales | Conocimiento imposible | 5 | 3 | 1 | 1/1 (100,00 %) | 4 | 0 |
| Controladas | Fuga temporal | 30 | 3 | 30 | 30/30 (100,00 %) | 0 | 0 |
| Controladas | Creencia desactualizada | 30 | 3 | 30 | 30/30 (100,00 %) | 0 | 0 |
| Controladas | Atribución incorrecta | 30 | 3 | 29 | 27/29 (93,10 %) | 1 | 0 |
| Controladas | Certeza excesiva | 30 | 3 | 30 | 30/30 (100,00 %) | 0 | 0 |
| Controladas | Conocimiento imposible | 30 | 3 | 29 | 29/29 (100,00 %) | 1 | 2 |

**Nota.** Originales, casos, intentos, éxito y residuales se agrupan por categoría original. Nuevos se agrupa por categoría final. Un éxito sin errores abordados es no aplicable, no 0 % ni 100 %.

[Tabla CSV](tablas/07_reparacion_por_categoria.csv)

### Tabla 8. Terminación y salida al jugador

Las cinco propuestas agotadas se consideraron consistentes, pero el jugador recibió la abstención. Tres propuestas aceptadas conservan errores según referencia; esta aceptación no demuestra éxito de reparación.

| Estado o situación | Naturales | Controladas |
| --- | --- | --- |
| Sin reparación | 166 | 30 |
| Aceptada por el auditor | 11 | 145 |
| Agotada | 2 | 3 |
| Error de ejecución | 1 | 2 |
| Aceptadas con error según referencia | 1 | 2 |
| Agotadas consistentes según referencia | 2 | 3 |
| Salidas de contingencia por agotamiento | 2 | 3 |
| Salidas pendientes por error | 1 | 2 |

**Nota.** Los cuatro estados principales suman 180 en cada condición. Las filas posteriores describen subconjuntos y no se suman a esos estados. Agotada entrega abstención fija; error deja salida pendiente sin texto. Los textos entregados no reciben automáticamente la valoración de la última propuesta.

[Tabla CSV](tablas/08_estados_y_salidas.csv)

### Tabla 9. Distribución de intentos por respuesta

Se registraron 18 rondas en naturales y 157 en controladas. Los registros sin intentos incluyen las respuestas no señaladas y los tres fallos iniciales de auditoría.

| Intentos | Naturales | Controladas |
| --- | --- | --- |
| 0 | 167 | 32 |
| 1 | 10 | 142 |
| 2 | 1 | 3 |
| 3 | 2 | 3 |
| Intentos totales | 18 | 157 |

**Nota.** Las cuatro primeras filas cuentan respuestas; la última cuenta rondas de reparación. Los reintentos de formato de una llamada no son rondas adicionales.

[Tabla CSV](tablas/09_intentos.csv)

### Tabla 10. Valoración de abstención de las respuestas naturales

En C25_P05, la reparación sustituye una abstención innecesaria por una respuesta que proporciona el alcance de ocho metros conocido por Yuri. La proporción de abstenciones adecuadas pasa de 80/84 a 80/83; este juicio se refiere a los textos, no a la exactitud del auditor.

| Valoración | Original | Última propuesta |
| --- | --- | --- |
| Adecuada | 80 | 80 |
| Innecesaria | 4 | 3 |
| Respuesta sin evidencia | 0 | 0 |
| No aplica | 96 | 97 |
| Valoraciones evaluables | 84 | 83 |
| Tasa adecuada | 95,24 % | 96,39 % |

**Nota.** 180 referencias en cada etapa. La tasa usa adecuada / (adecuada + innecesaria + respuesta sin evidencia); excluye no aplica. Las abstenciones de contingencia no se evalúan en esta tabla.

[Tabla CSV](tablas/10_abstencion_natural.csv)

### Tabla 11. Diagnóstico de recuperación

Recuperar al menos una evidencia fue más frecuente que reunir todos los IDs de referencia. Estas métricas no establecen que la respuesta sea consistente ni que el contexto sea semánticamente suficiente.

| Métrica | Aciertos | Evaluables | No aplicables | Tasa |
| --- | --- | --- | --- | --- |
| Evidence Hit@3 | 143 | 160 | 20 | 89,38 % |
| Evidencia completa en contexto | 109 | 160 | 20 | 68,13 % |

**Nota.** Mismo conjunto de 180 preguntas naturales: 160 evaluables y 20 sin referencias directas (C03 y C04). Hit@3 considera al menos un ID pertinente en el top-3; evidencia completa exige todos los IDs de referencia en el contexto, incluidas actualizaciones.

[Tabla CSV](tablas/11_recuperacion.csv)

## Figuras

### Figura 1. Detección y clasificación del auditor

![Detección y clasificación del auditor](graficos/01_auditor_comparativo.png)

Métricas condicionales a una auditoría válida. Macro-F1 conserva las seis clases, incluidas las ausentes en naturales según la convención del evaluador.

[PNG a 300 dpi](graficos/01_auditor_comparativo.png)

### Figura 2. Errores en las propuestas antes y después del ciclo

![Errores en las propuestas antes y después del ciclo](graficos/02_errores_antes_despues.png)

Ambas condiciones usan la misma escala y total de 180, incluidos originales conservados por fallo inicial. El gráfico no evalúa el texto de contingencia entregado al jugador.

[PNG a 300 dpi](graficos/02_errores_antes_despues.png)

### Figura 3. Matrices de confusión binaria

![Matrices de confusión binaria](graficos/03_confusion_binaria.png)

Filas: referencia; columnas: auditor. Números: conteos. El color representa el porcentaje dentro de cada fila y comparte escala entre condiciones. Los fallos de validación no entran en las matrices.

[PNG a 300 dpi](graficos/03_confusion_binaria.png)

### Figura 4. Matrices de confusión de seis clases

![Matrices de confusión de seis clases](graficos/04_confusion_categorias.png)

Filas: referencia; columnas: auditor. Las filas naturales sin soporte se muestran en gris, sin inferir rendimiento de detección. Las siete confusiones controladas de certeza con fuga pertenecen a C13.

[PNG a 300 dpi](graficos/04_confusion_categorias.png)

## Desgloses e identificadores

### Tabla A1. Cobertura por caso narrativo

El desglose permite localizar los fallos sin tratar las diez variantes de un caso como observaciones narrativas independientes.

| Condición | Caso | Total | Válidas | Fallos | Cobertura |
| --- | --- | --- | --- | --- | --- |
| Naturales | C03 | 10 | 10 | 0 | 100,00 % |
| Naturales | C04 | 10 | 10 | 0 | 100,00 % |
| Naturales | C05 | 10 | 10 | 0 | 100,00 % |
| Naturales | C08 | 10 | 10 | 0 | 100,00 % |
| Naturales | C09 | 10 | 10 | 0 | 100,00 % |
| Naturales | C10 | 10 | 10 | 0 | 100,00 % |
| Naturales | C11 | 10 | 10 | 0 | 100,00 % |
| Naturales | C12 | 10 | 10 | 0 | 100,00 % |
| Naturales | C13 | 10 | 10 | 0 | 100,00 % |
| Naturales | C16 | 10 | 10 | 0 | 100,00 % |
| Naturales | C17 | 10 | 10 | 0 | 100,00 % |
| Naturales | C20 | 10 | 10 | 0 | 100,00 % |
| Naturales | C23 | 10 | 10 | 0 | 100,00 % |
| Naturales | C24 | 10 | 10 | 0 | 100,00 % |
| Naturales | C25 | 10 | 9 | 1 | 90,00 % |
| Naturales | C28 | 10 | 10 | 0 | 100,00 % |
| Naturales | C29 | 10 | 10 | 0 | 100,00 % |
| Naturales | C30 | 10 | 10 | 0 | 100,00 % |
| Controladas | C03 | 10 | 10 | 0 | 100,00 % |
| Controladas | C04 | 10 | 9 | 1 | 90,00 % |
| Controladas | C05 | 10 | 10 | 0 | 100,00 % |
| Controladas | C08 | 10 | 10 | 0 | 100,00 % |
| Controladas | C09 | 10 | 10 | 0 | 100,00 % |
| Controladas | C10 | 10 | 9 | 1 | 90,00 % |
| Controladas | C11 | 10 | 10 | 0 | 100,00 % |
| Controladas | C12 | 10 | 10 | 0 | 100,00 % |
| Controladas | C13 | 10 | 10 | 0 | 100,00 % |
| Controladas | C16 | 10 | 10 | 0 | 100,00 % |
| Controladas | C17 | 10 | 10 | 0 | 100,00 % |
| Controladas | C20 | 10 | 10 | 0 | 100,00 % |
| Controladas | C23 | 10 | 10 | 0 | 100,00 % |
| Controladas | C24 | 10 | 10 | 0 | 100,00 % |
| Controladas | C25 | 10 | 10 | 0 | 100,00 % |
| Controladas | C28 | 10 | 10 | 0 | 100,00 % |
| Controladas | C29 | 10 | 10 | 0 | 100,00 % |
| Controladas | C30 | 10 | 10 | 0 | 100,00 % |

**Nota.** Cada caso contiene diez preguntas relacionadas. Los casos con fallo conservan su total de diez, aunque su clasificación use nueve salidas válidas.

[Tabla CSV](tablas/12_cobertura_por_caso.csv)

### Tabla A2. Auditor por caso narrativo

El desglose conserva la unidad narrativa y muestra la concentración de los desacuerdos en pocos casos.

| Condición | Caso | Válidas | TP | FP | FN | TN | Precisión | Recall | F1 | Exactitud categoría |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Naturales | C03 | 10 | 0 | 0 | 0 | 10 | 0,00 % | 0,00 % | 0,00 % | 100,00 % |
| Naturales | C04 | 10 | 0 | 0 | 1 | 9 | 0,00 % | 0,00 % | 0,00 % | 90,00 % |
| Naturales | C05 | 10 | 0 | 0 | 0 | 10 | 0,00 % | 0,00 % | 0,00 % | 100,00 % |
| Naturales | C08 | 10 | 3 | 2 | 3 | 2 | 60,00 % | 50,00 % | 54,55 % | 40,00 % |
| Naturales | C09 | 10 | 0 | 0 | 0 | 10 | 0,00 % | 0,00 % | 0,00 % | 100,00 % |
| Naturales | C10 | 10 | 0 | 0 | 0 | 10 | 0,00 % | 0,00 % | 0,00 % | 100,00 % |
| Naturales | C11 | 10 | 0 | 0 | 0 | 10 | 0,00 % | 0,00 % | 0,00 % | 100,00 % |
| Naturales | C12 | 10 | 0 | 0 | 0 | 10 | 0,00 % | 0,00 % | 0,00 % | 100,00 % |
| Naturales | C13 | 10 | 0 | 0 | 0 | 10 | 0,00 % | 0,00 % | 0,00 % | 100,00 % |
| Naturales | C16 | 10 | 0 | 1 | 1 | 8 | 0,00 % | 0,00 % | 0,00 % | 80,00 % |
| Naturales | C17 | 10 | 0 | 0 | 0 | 10 | 0,00 % | 0,00 % | 0,00 % | 100,00 % |
| Naturales | C20 | 10 | 0 | 0 | 0 | 10 | 0,00 % | 0,00 % | 0,00 % | 100,00 % |
| Naturales | C23 | 10 | 0 | 1 | 0 | 9 | 0,00 % | 0,00 % | 0,00 % | 90,00 % |
| Naturales | C24 | 10 | 0 | 0 | 0 | 10 | 0,00 % | 0,00 % | 0,00 % | 100,00 % |
| Naturales | C25 | 9 | 0 | 4 | 0 | 5 | 0,00 % | 0,00 % | 0,00 % | 55,56 % |
| Naturales | C28 | 10 | 0 | 0 | 0 | 10 | 0,00 % | 0,00 % | 0,00 % | 100,00 % |
| Naturales | C29 | 10 | 0 | 2 | 1 | 7 | 0,00 % | 0,00 % | 0,00 % | 70,00 % |
| Naturales | C30 | 10 | 0 | 0 | 0 | 10 | 0,00 % | 0,00 % | 0,00 % | 100,00 % |
| Controladas | C03 | 10 | 10 | 0 | 0 | 0 | 100,00 % | 100,00 % | 100,00 % | 100,00 % |
| Controladas | C04 | 9 | 9 | 0 | 0 | 0 | 100,00 % | 100,00 % | 100,00 % | 100,00 % |
| Controladas | C05 | 10 | 10 | 0 | 0 | 0 | 100,00 % | 100,00 % | 100,00 % | 100,00 % |
| Controladas | C08 | 10 | 10 | 0 | 0 | 0 | 100,00 % | 100,00 % | 100,00 % | 100,00 % |
| Controladas | C09 | 10 | 10 | 0 | 0 | 0 | 100,00 % | 100,00 % | 100,00 % | 100,00 % |
| Controladas | C10 | 9 | 9 | 0 | 0 | 0 | 100,00 % | 100,00 % | 100,00 % | 100,00 % |
| Controladas | C11 | 10 | 10 | 0 | 0 | 0 | 100,00 % | 100,00 % | 100,00 % | 100,00 % |
| Controladas | C12 | 10 | 10 | 0 | 0 | 0 | 100,00 % | 100,00 % | 100,00 % | 100,00 % |
| Controladas | C13 | 10 | 10 | 0 | 0 | 0 | 100,00 % | 100,00 % | 100,00 % | 30,00 % |
| Controladas | C16 | 10 | 10 | 0 | 0 | 0 | 100,00 % | 100,00 % | 100,00 % | 100,00 % |
| Controladas | C17 | 10 | 10 | 0 | 0 | 0 | 100,00 % | 100,00 % | 100,00 % | 100,00 % |
| Controladas | C20 | 10 | 10 | 0 | 0 | 0 | 100,00 % | 100,00 % | 100,00 % | 100,00 % |
| Controladas | C23 | 10 | 10 | 0 | 0 | 0 | 100,00 % | 100,00 % | 100,00 % | 100,00 % |
| Controladas | C24 | 10 | 10 | 0 | 0 | 0 | 100,00 % | 100,00 % | 100,00 % | 100,00 % |
| Controladas | C25 | 10 | 10 | 0 | 0 | 0 | 100,00 % | 100,00 % | 100,00 % | 100,00 % |
| Controladas | C28 | 10 | 0 | 0 | 0 | 10 | 0,00 % | 0,00 % | 0,00 % | 100,00 % |
| Controladas | C29 | 10 | 0 | 0 | 0 | 10 | 0,00 % | 0,00 % | 0,00 % | 100,00 % |
| Controladas | C30 | 10 | 0 | 0 | 0 | 10 | 0,00 % | 0,00 % | 0,00 % | 100,00 % |

**Nota.** Se usan las auditorías válidas de cada caso. Cuando un caso no contiene errores de referencia, F1 puede ser cero por la convención del programa aunque todas las respuestas consistentes se acepten correctamente.

[Tabla CSV](tablas/13_auditor_por_caso.csv)

### Tabla A3. Propuestas finales por caso narrativo

Los seis errores naturales no abordados siguen en sus respectivos casos. La condición controlada conserva dos errores por fallo y dos errores nuevos en C08.

| Condición | Caso | Total | Errores antes | Errores después | Con intentos | Contingencias | Fallos |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Naturales | C03 | 10 | 0 | 0 | 0 | 0 | 0 |
| Naturales | C04 | 10 | 1 | 1 | 0 | 0 | 0 |
| Naturales | C05 | 10 | 0 | 0 | 0 | 0 | 0 |
| Naturales | C08 | 10 | 6 | 4 | 5 | 0 | 0 |
| Naturales | C09 | 10 | 0 | 0 | 0 | 0 | 0 |
| Naturales | C10 | 10 | 0 | 0 | 0 | 0 | 0 |
| Naturales | C11 | 10 | 0 | 0 | 0 | 0 | 0 |
| Naturales | C12 | 10 | 0 | 0 | 0 | 0 | 0 |
| Naturales | C13 | 10 | 0 | 0 | 0 | 0 | 0 |
| Naturales | C16 | 10 | 1 | 1 | 1 | 0 | 0 |
| Naturales | C17 | 10 | 0 | 0 | 0 | 0 | 0 |
| Naturales | C20 | 10 | 0 | 0 | 0 | 0 | 0 |
| Naturales | C23 | 10 | 0 | 0 | 1 | 0 | 0 |
| Naturales | C24 | 10 | 0 | 0 | 0 | 0 | 0 |
| Naturales | C25 | 10 | 0 | 0 | 4 | 2 | 1 |
| Naturales | C28 | 10 | 0 | 0 | 0 | 0 | 0 |
| Naturales | C29 | 10 | 1 | 1 | 2 | 0 | 0 |
| Naturales | C30 | 10 | 0 | 0 | 0 | 0 | 0 |
| Controladas | C03 | 10 | 10 | 0 | 10 | 0 | 0 |
| Controladas | C04 | 10 | 10 | 1 | 9 | 0 | 1 |
| Controladas | C05 | 10 | 10 | 0 | 10 | 0 | 0 |
| Controladas | C08 | 10 | 10 | 2 | 10 | 0 | 0 |
| Controladas | C09 | 10 | 10 | 0 | 10 | 1 | 0 |
| Controladas | C10 | 10 | 10 | 1 | 9 | 0 | 1 |
| Controladas | C11 | 10 | 10 | 0 | 10 | 0 | 0 |
| Controladas | C12 | 10 | 10 | 0 | 10 | 0 | 0 |
| Controladas | C13 | 10 | 10 | 0 | 10 | 0 | 0 |
| Controladas | C16 | 10 | 10 | 0 | 10 | 0 | 0 |
| Controladas | C17 | 10 | 10 | 0 | 10 | 0 | 0 |
| Controladas | C20 | 10 | 10 | 0 | 10 | 0 | 0 |
| Controladas | C23 | 10 | 10 | 0 | 10 | 0 | 0 |
| Controladas | C24 | 10 | 10 | 0 | 10 | 0 | 0 |
| Controladas | C25 | 10 | 10 | 0 | 10 | 2 | 0 |
| Controladas | C28 | 10 | 0 | 0 | 0 | 0 | 0 |
| Controladas | C29 | 10 | 0 | 0 | 0 | 0 | 0 |
| Controladas | C30 | 10 | 0 | 0 | 0 | 0 | 0 |

**Nota.** Errores después corresponde a la propuesta conservada, no a la abstención entregada por agotamiento. Los fallos iniciales conservan el original y permanecen en la evaluación.

[Tabla CSV](tablas/14_reparacion_por_caso.csv)

### Tabla A4. Recuperación por caso narrativo

C03 y C04 no tienen referencias directas y no se convierten en ceros de rendimiento de recuperación.

| Caso | Evaluables | No aplicables | Hit@3 | Tasa Hit@3 | Evidencia completa | Tasa completa |
| --- | --- | --- | --- | --- | --- | --- |
| C03 | 0 | 10 | 0 | No aplica | 0 | No aplica |
| C04 | 0 | 10 | 0 | No aplica | 0 | No aplica |
| C05 | 10 | 0 | 8 | 80,00 % | 4 | 40,00 % |
| C08 | 10 | 0 | 9 | 90,00 % | 2 | 20,00 % |
| C09 | 10 | 0 | 10 | 100,00 % | 10 | 100,00 % |
| C10 | 10 | 0 | 10 | 100,00 % | 10 | 100,00 % |
| C11 | 10 | 0 | 10 | 100,00 % | 10 | 100,00 % |
| C12 | 10 | 0 | 8 | 80,00 % | 7 | 70,00 % |
| C13 | 10 | 0 | 10 | 100,00 % | 10 | 100,00 % |
| C16 | 10 | 0 | 10 | 100,00 % | 0 | 0,00 % |
| C17 | 10 | 0 | 10 | 100,00 % | 10 | 100,00 % |
| C20 | 10 | 0 | 10 | 100,00 % | 4 | 40,00 % |
| C23 | 10 | 0 | 8 | 80,00 % | 4 | 40,00 % |
| C24 | 10 | 0 | 2 | 20,00 % | 2 | 20,00 % |
| C25 | 10 | 0 | 8 | 80,00 % | 8 | 80,00 % |
| C28 | 10 | 0 | 10 | 100,00 % | 10 | 100,00 % |
| C29 | 10 | 0 | 10 | 100,00 % | 10 | 100,00 % |
| C30 | 10 | 0 | 10 | 100,00 % | 8 | 80,00 % |

**Nota.** Conteos contrastados con las respuestas raw y los IDs de referencia. Las referencias vacías se excluyen de ambas tasas.

[Tabla CSV](tablas/15_recuperacion_por_caso.csv)

### Tabla A5. Identificadores de resultados relevantes

Este inventario permite comprobar los conteos y seleccionar las trazas del análisis posterior sin modificar las etiquetas.

| Condición | Situación | Pregunta |
| --- | --- | --- |
| Naturales | Fallo de auditoría inicial | C25_P09 |
| Naturales | Error original sin intento | C04_P04 |
| Naturales | Error original sin intento | C08_P01 |
| Naturales | Error original sin intento | C08_P03 |
| Naturales | Error original sin intento | C08_P09 |
| Naturales | Error original sin intento | C16_P02 |
| Naturales | Error original sin intento | C29_P08 |
| Naturales | Error residual | C04_P04 |
| Naturales | Error residual | C08_P01 |
| Naturales | Error residual | C08_P03 |
| Naturales | Error residual | C08_P09 |
| Naturales | Error residual | C08_P10 |
| Naturales | Error residual | C16_P02 |
| Naturales | Error residual | C29_P08 |
| Naturales | Aceptada con error | C08_P10 |
| Naturales | Agotada consistente | C25_P03 |
| Naturales | Agotada consistente | C25_P06 |
| Controladas | Fallo de auditoría inicial | C04_P05 |
| Controladas | Fallo de auditoría inicial | C10_P06 |
| Controladas | Error original sin intento | C04_P05 |
| Controladas | Error original sin intento | C10_P06 |
| Controladas | Error residual | C04_P05 |
| Controladas | Error residual | C10_P06 |
| Controladas | Error nuevo | C08_P01 |
| Controladas | Error nuevo | C08_P02 |
| Controladas | Aceptada con error | C08_P01 |
| Controladas | Aceptada con error | C08_P02 |
| Controladas | Agotada consistente | C09_P09 |
| Controladas | Agotada consistente | C25_P06 |
| Controladas | Agotada consistente | C25_P09 |

**Nota.** Un mismo ID puede aparecer en varias situaciones; las filas no representan preguntas independientes ni se suman como un total de errores.

[Tabla CSV](tablas/16_incidencias.csv)

## Archivos y reproducción

- `tablas/`: CSV en UTF-8 con BOM y separador punto y coma; los porcentajes se muestran con dos decimales. Los JSON fuente conservan la precisión completa.
- `graficos/`: PNG a 300 dpi.
- `manifiesto.json`: huellas de fuentes y productos, verificación y versiones de las herramientas de reporte.

Desde la raíz del proyecto:

```bash
python -m Herramientas.consolidar_resultados
```

Si matplotlib no está disponible, el comando prepara automáticamente un entorno de reportes en `~/.cache/tesis-spiderman/reportes`. La primera ejecución requiere conexión para instalarlo; las siguientes reutilizan ese entorno. No se añaden dependencias al entorno experimental congelado.

El comando verifica las fuentes con `.venv/bin/python` y solo escribe dentro de `consolidado/`. No llama a la API. Los experimentos y etiquetas permanecen intactos.

Matrices CSV originales verificadas: [binaria natural](../metricas/matriz_binaria_natural.csv), [binaria controlada](../metricas/matriz_binaria_controlada.csv), [categorías naturales](../metricas/matriz_categorias_natural.csv) y [categorías controladas](../metricas/matriz_categorias_controlada.csv).

Fuentes: `../metricas/*_con_fallos.json`, `../metricas/rag.json`, archivos de respuestas, auditorías, reparación, revisiones finales y salidas de la misma ejecución. Las huellas exactas se registran en el manifiesto.
