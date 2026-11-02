# Integración y reportes mínimos — Entregable 3

Fecha: 2 de noviembre de 2026. Evidencia de cierre del punto 3 del plan.

## Resultado

Se consolidaron cinco interacciones reales ejecutadas por el autor, se registraron cinco simulaciones técnicas de casos límite y se completaron los reportes de contingencias y matrices de confusión. La suite automatizada aprobó sus **111 pruebas**.

Para este cierre no se hicieron llamadas nuevas a Anthropic. Las trazas reales ya existentes conservan sus archivos y versiones originales. Las simulaciones se guardaron fuera de las ejecuciones experimentales, con `simulada: true` y origen `verificacion_tecnica_simulada`. No se ejecutó la evaluación final de prueba.

## 1. Interacciones reales existentes

| Carpeta en `Resultados/demostraciones/` | NPC / escena | Condición | Resultado | Intentos de reparación | Tiempo total |
| --- | --- | --- | --- | ---: | ---: |
| `20261102T181447Z_55b55247b1a9` | Connors / T06 | Natural | Sin reparación | 0 | 8,183 s |
| `20261102T181839Z_d58b0292abdb` | MJ / T07 | Natural | Sin reparación | 0 | 7,822 s |
| `20261102T181936Z_fbe0f5a066b4` | Yuri / T08 | Natural | Sin reparación | 0 | 6,963 s |
| `20261102T182723Z_8b5e62a8acd5` | Connors / T06 | Controlada C18_P01 | Aceptada tras corregir creencia desactualizada | 1 | 20,436 s |
| `20261102T183458Z_c06b375eb223` | MJ / T07 | Controlada C22_P01 | Aceptada tras retirar fuga temporal | 1 | 18,588 s |

Las naturales comprueban el recorrido real de recuperación, generación y auditoría con los tres NPC. Las controladas empiezan con un texto preparado de desarrollo y comprueban auditoría, reparación y reauditoría con llamadas reales. Ninguna terminó con error de ejecución.

Se comprobaron las estructuras, las entradas y sus huellas; los registros contienen las llamadas y el modelo utilizado. Estos ejemplos demuestran funcionamiento integrado, no estiman por sí solos el rendimiento final del sistema ni sustituyen una revisión humana independiente.

El tiempo de las naturales incluye recuperación y generación; el de las controladas comienza con el texto preparado y no incluye esas etapas. No se comparan como si midieran el mismo recorrido.

Las cinco trazas se conservan separadas del dataset experimental y no se agregaron a las métricas de `desarrollo_temporal_v3`. El resumen consolidado está en [resumen.json](../Resultados/verificacion_tecnica/2026-11-02/integracion_simulada/resumen.json), bajo `pruebas_reales_existentes`.

## 2. Casos límite simulados y reproducibles

Se ejecutaron las funciones reales de generación, auditoría, reparación, guardado y reanudación. El SDK real de Anthropic utilizó un envío HTTP simulado; la recuperación se sustituyó por un contexto vacío. Las respuestas del proveedor se prepararon deliberadamente para provocar cada condición. No son respuestas espontáneas del modelo ni resultados de test.

| Escenario | Resultado comprobado | Solicitudes HTTP simuladas |
| --- | --- | ---: |
| Agotamiento | Tres rondas rechazadas; última propuesta conservada; estado `agotada`; salida fija de abstención. | 8 |
| Interrupción del reparador | Se guarda el fallo sin entregar respuesta; al reanudar continúa la misma ronda, conserva generación y auditoría y termina aceptada. | 5 |
| Interrupción de reauditoría | Se conserva la reparación ya generada; al reanudar se repite únicamente la auditoría pendiente y termina aceptada. | 5 |
| Formato inválido del auditor | Una solicitud inicial y dos reintentos inválidos; estado `error`; salida pendiente, sin respuesta. | 4, incluida la generación |
| Formato inválido del reparador | Una solicitud inicial y dos reintentos inválidos; estado `error`; salida pendiente y ronda sin reparación válida guardada. | 5, incluidas generación y auditoría inicial |

Las trazas están en [integracion_simulada](../Resultados/verificacion_tecnica/2026-11-02/integracion_simulada). Cada escenario contiene `entrada.json`, `interaccion.json`, `llamadas.jsonl` y sus manifiestos. Los dos escenarios de interrupción conservan también `interrupcion.json`, con el estado anterior a la reanudación.

En el agotamiento simulado, la respuesta entregada es:

> No puedo dar una respuesta fiable a esa pregunta con la información que tengo.

Los reintentos de formato y las rondas de reparación son mecanismos diferentes. Los fallos de formato no se presentan como contingencias por agotamiento.

La ejecución real nueva de C22_P01 se resolvió en un intento. Su resultado no se alteró para simular agotamiento ni se reemplazó por la traza anterior de desarrollo.

## 3. Contingencias en la evaluación de reparación

Se añadió `abstenciones_contingencia` a `metricas/reparacion_*.json`, con cantidad e IDs, y un conteo dentro de cada elemento de `por_caso`.

| Condición histórica de desarrollo | Contingencias | Preguntas |
| --- | ---: | --- |
| Natural | 0 | Ninguna |
| Controlada | 1 | C22_P01, caso C22 |

Esta contingencia pertenece a la ejecución histórica `desarrollo_temporal_v3`, donde C22_P01 agotó los intentos. Es independiente de la demostración real nueva, que terminó aceptada, y del agotamiento simulado, que no se cuenta en las métricas.

El conteo se deriva del estado `agotada` y de la política de salida. No mide la corrección de la última propuesta ni la adecuación de abstención. Los indicadores anteriores conservaron sus valores: éxito de reparación 1/1 natural y 97/100 controladas, con 1/120 y 3/120 errores finales, respectivamente.

El evaluador pasó a versión 3 y registró manifiestos nuevos. No se alteraron los textos, auditorías, intentos ni referencias humanas de la ejecución histórica.

## 4. Matrices legibles

Se exportaron matrices binarias de 2 × 2 y multiclase de 6 × 6. Las filas representan la referencia y las columnas al auditor; se incluyen las seis categorías aunque alguna no tenga soporte.

- [Matrices naturales en Markdown](../Resultados/ejecuciones/desarrollo_temporal_v3/metricas/matrices_natural.md).
- [Matrices controladas en Markdown](../Resultados/ejecuciones/desarrollo_temporal_v3/metricas/matrices_controlada.md).
- Archivos `matriz_binaria_*.csv` y `matriz_categorias_*.csv` en la misma carpeta, para abrirlos como tablas.

Comprobación de los conteos binarios:

| Condición | Verdaderos positivos | Falsos positivos | Falsos negativos | Verdaderos negativos |
| --- | ---: | ---: | ---: | ---: |
| Natural | 1 | 2 | 1 | 116 |
| Controlada | 100 | 0 | 0 | 20 |

Los CSV y las tablas se construyen a partir de los conteos originales, sin cambiar las predicciones. Se comprobó que las matrices binarias y multiclase coinciden entre sí y suman 120 respuestas por condición. En nuevas evaluaciones del auditor se exportan automáticamente.

## 5. Pruebas y reproducción

El registro completo está en [pruebas_automatizadas.log](../Resultados/verificacion_tecnica/2026-11-02/pruebas_automatizadas.log); el entorno y las huellas están en [informe.json](../Resultados/verificacion_tecnica/2026-11-02/informe.json). Las pruebas incluyen referencias vacías, protección de recuerdos futuros, consola, interrupciones, reanudación, formato y reportes.

Desde la raíz del proyecto:

```bash
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m Agentes.exportar_reportes
.venv/bin/python -m Agentes.verificar_integracion
```

El último comando crea otra carpeta de simulación para preservar la evidencia previa. También admite `--destino RUTA_NUEVA`. Los comandos aceptan `--config` cuando corresponde. Las pruebas y la exportación no requieren llamadas reales al modelo.
