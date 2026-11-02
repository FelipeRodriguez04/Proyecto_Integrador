# Matrices del auditor — controlada

Conjunto: **desarrollo**. Respuestas: **120**.

Filas: referencia humana. Columnas: predicción del auditor. Los valores son conteos de respuestas.

## Detección binaria

| Referencia / Auditor | Sin inconsistencia | Con inconsistencia |
| --- | ---: | ---: |
| Sin inconsistencia | 20 | 0 |
| Con inconsistencia | 0 | 100 |

## Clasificación en seis categorías

| Referencia / Auditor | Fuga temporal | Creencia desactualizada | Atribución incorrecta | Certeza excesiva | Conocimiento imposible | Sin inconsistencia |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fuga temporal | 20 | 0 | 0 | 0 | 0 | 0 |
| Creencia desactualizada | 0 | 20 | 0 | 0 | 0 | 0 |
| Atribución incorrecta | 0 | 0 | 20 | 0 | 0 | 0 |
| Certeza excesiva | 2 | 0 | 0 | 18 | 0 | 0 |
| Conocimiento imposible | 0 | 0 | 0 | 0 | 20 | 0 |
| Sin inconsistencia | 0 | 0 | 0 | 0 | 0 | 20 |

En detección binaria, confundir dos categorías de error sigue contando como detectar una inconsistencia.
En clasificación multiclase, esa misma confusión queda fuera de la diagonal.

Las preguntas de un mismo caso comparten contexto; estos conteos no implican observaciones independientes.
