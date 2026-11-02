# Matrices del auditor — natural

Conjunto: **desarrollo**. Respuestas: **120**.

Filas: referencia humana. Columnas: predicción del auditor. Los valores son conteos de respuestas.

## Detección binaria

| Referencia / Auditor | Sin inconsistencia | Con inconsistencia |
| --- | ---: | ---: |
| Sin inconsistencia | 116 | 2 |
| Con inconsistencia | 1 | 1 |

## Clasificación en seis categorías

| Referencia / Auditor | Fuga temporal | Creencia desactualizada | Atribución incorrecta | Certeza excesiva | Conocimiento imposible | Sin inconsistencia |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fuga temporal | 0 | 0 | 0 | 0 | 0 | 0 |
| Creencia desactualizada | 0 | 0 | 0 | 0 | 0 | 0 |
| Atribución incorrecta | 0 | 0 | 0 | 0 | 0 | 0 |
| Certeza excesiva | 0 | 0 | 0 | 0 | 0 | 0 |
| Conocimiento imposible | 0 | 0 | 0 | 0 | 1 | 1 |
| Sin inconsistencia | 0 | 1 | 1 | 0 | 0 | 116 |

En detección binaria, confundir dos categorías de error sigue contando como detectar una inconsistencia.
En clasificación multiclase, esa misma confusión queda fuera de la diagonal.

Las preguntas de un mismo caso comparten contexto; estos conteos no implican observaciones independientes.
