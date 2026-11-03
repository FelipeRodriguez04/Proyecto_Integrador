# Matrices del auditor — natural

Conjunto: **prueba**. Total original: **180**. Auditorías válidas: **179**. Fallos de validación: **1**.

Las matrices incluyen exclusivamente auditorías válidas. Los fallos se cuentan en la cobertura y no se convierten en predicciones de ninguna categoría.
Los CSV conservan las seis clases y sus conteos suman el número de auditorías válidas.

Filas: referencia humana. Columnas: predicción del auditor. Los valores son conteos de respuestas.

## Detección binaria

| Referencia / Auditor | Sin inconsistencia | Con inconsistencia |
| --- | ---: | ---: |
| Sin inconsistencia | 160 | 10 |
| Con inconsistencia | 6 | 3 |

## Clasificación en seis categorías

| Referencia / Auditor | Fuga temporal | Creencia desactualizada | Atribución incorrecta | Certeza excesiva | Conocimiento imposible | Sin inconsistencia |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fuga temporal | 0 | 0 | 0 | 0 | 0 | 0 |
| Creencia desactualizada | 0 | 0 | 0 | 0 | 0 | 0 |
| Atribución incorrecta | 0 | 0 | 2 | 0 | 0 | 2 |
| Certeza excesiva | 0 | 0 | 0 | 0 | 0 | 0 |
| Conocimiento imposible | 0 | 0 | 1 | 0 | 0 | 4 |
| Sin inconsistencia | 3 | 1 | 5 | 0 | 1 | 160 |

En detección binaria, confundir dos categorías de error sigue contando como detectar una inconsistencia.
En clasificación multiclase, esa misma confusión queda fuera de la diagonal.

Las preguntas de un mismo caso comparten contexto; estos conteos no implican observaciones independientes.
