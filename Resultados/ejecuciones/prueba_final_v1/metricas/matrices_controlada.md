# Matrices del auditor — controlada

Conjunto: **prueba**. Total original: **180**. Auditorías válidas: **178**. Fallos de validación: **2**.

Las matrices incluyen exclusivamente auditorías válidas. Los fallos se cuentan en la cobertura y no se convierten en predicciones de ninguna categoría.
Los CSV conservan las seis clases y sus conteos suman el número de auditorías válidas.

Filas: referencia humana. Columnas: predicción del auditor. Los valores son conteos de respuestas.

## Detección binaria

| Referencia / Auditor | Sin inconsistencia | Con inconsistencia |
| --- | ---: | ---: |
| Sin inconsistencia | 30 | 0 |
| Con inconsistencia | 0 | 148 |

## Clasificación en seis categorías

| Referencia / Auditor | Fuga temporal | Creencia desactualizada | Atribución incorrecta | Certeza excesiva | Conocimiento imposible | Sin inconsistencia |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fuga temporal | 30 | 0 | 0 | 0 | 0 | 0 |
| Creencia desactualizada | 0 | 30 | 0 | 0 | 0 | 0 |
| Atribución incorrecta | 0 | 0 | 29 | 0 | 0 | 0 |
| Certeza excesiva | 7 | 0 | 0 | 23 | 0 | 0 |
| Conocimiento imposible | 0 | 0 | 0 | 0 | 29 | 0 |
| Sin inconsistencia | 0 | 0 | 0 | 0 | 0 | 30 |

En detección binaria, confundir dos categorías de error sigue contando como detectar una inconsistencia.
En clasificación multiclase, esa misma confusión queda fuera de la diagonal.

Las preguntas de un mismo caso comparten contexto; estos conteos no implican observaciones independientes.
