# Verificación del estado técnico actual — Entregable 3

Fecha: 1 de noviembre de 2026. Corresponde al punto 1 del plan: verificar la implementación existente antes de integrar el prototipo conversacional.

**Resultado:** las 84 pruebas automatizadas y las comprobaciones locales adicionales aprobaron. No se detectaron fallos funcionales dentro de este alcance. No fue necesario modificar los módulos del sistema, los prompts, las anotaciones ni las métricas históricas.

## Entorno y evidencias

- Python 3.12.11, usando `.venv/bin/python` del proyecto.
- Anthropic 1.6.0, ChromaDB 1.5.9 y python-dotenv 1.2.3, coincidentes con `requirements.txt`.
- ONNX Runtime 1.30.0, NumPy 2.5.3 y tokenizers 0.23.2.
- `pip check`: sin dependencias incompatibles.
- Compilación estática de 21 archivos Python: aprobada.
- Commit base comprobado: `4e9889996af70adf731ec8260240a1ae2b59140a`. Este es un registro del estado inspeccionado, no el congelamiento experimental definitivo.

Las versiones completas, huellas y cantidades están en [informe.json](../Resultados/verificacion_tecnica/2026-11-01/informe.json). El resultado detallado de cada prueba está en [pruebas_automatizadas.log](../Resultados/verificacion_tecnica/2026-11-01/pruebas_automatizadas.log).

## Pruebas automatizadas

| Módulo | Pruebas aprobadas | Qué comprueba |
| --- | ---: | --- |
| `test_memoria_temporal` | 12 | Adquisición, vigencia, sustitución, actualizaciones y contextos sin recuerdos futuros o ajenos. |
| `test_pipeline` | 13 | Esquemas, filtrado, separación de personajes, SDK real con HTTP simulado y ChromaDB real en una colección temporal. |
| `test_fase3` | 24 | Auditoría por afirmaciones, evidencias, categorías, recuperación y abstención. |
| `test_reparacion` | 21 | Reparador, reauditoría, historial, reanudación, agotamiento, salidas y registros de llamadas. |
| `test_evaluacion_reparaciones` | 14 | Referencia humana separada de la aceptación automática, métricas y evidencias vacías, incluidas las 20 referencias C03/C04. |
| **Total** | **84** | **Sin fallos ni errores.** |

Las pruebas verifican que un fallo del auditor pueda reanudarse sin repetir la reparación guardada; que un fallo del reparador retome la misma ronda; y que los registros terminados no vuelvan a llamar al modelo. El agotamiento conserva la última propuesta y los tres intentos, y asigna la abstención a la salida al jugador.

Los dos reintentos adicionales de formato son distintos de las tres rondas de reparación y reauditoría. Las pruebas comprueban ambos límites y el tratamiento de respuestas truncadas o con formato inválido.

## Comprobaciones sobre datos e índices existentes

| Comprobación | Resultado |
| --- | --- |
| Índices reales de ChromaDB | 22 recuerdos de MJ, 22 de Yuri y 24 de Connors; IDs, contenidos y metadatos comprobados contra el corpus. |
| Perspectivas temporales | 39 combinaciones: tres NPC por 13 escenas. Se verificó adquisición, separación de futuras y cierre de vigencia conocido. |
| Filtro en los índices reales | 39 consultas de filtrado. Los IDs elegibles coinciden exactamente con el conocimiento adquirido por cada NPC en cada escena. |
| Contextos guardados del generador | 120 principales y 8 auxiliares reconstruidos con el código actual; coinciden con los registros. |
| Naturales y copias anotadas | Los textos coinciden; las anotaciones no modificaron las respuestas raw. |
| Reparaciones principales | 240 registros validados, junto con sus 107 intentos, entradas seguras, auditorías y estados. |
| Revisiones de reparación | 240 revisiones validadas con las reglas actuales. Se comprueba su integridad, sin realizar una nueva anotación humana. |
| Salidas al jugador | 240 salidas coinciden con la política actual; una contingencia controlada, C22_P01. |
| Métricas | Reproducidos en memoria los resultados del auditor principal y auxiliar y de las reparaciones principales; coinciden con los JSON existentes. |
| Separación de casos | 12 casos y 120 preguntas de desarrollo; 18 casos y 180 preguntas de prueba; sin solapamiento de casos ni IDs. |
| Conservación de resultados | Huellas de 64 archivos JSON/JSONL históricos iguales antes y después de la comprobación. |

La reconstrucción de las entradas del reparador comprueba que los recuerdos autorizados y el diagnóstico preparado coinciden con lo guardado. Las pruebas de protección verifican además que no se copien las justificaciones libres del auditor ni los metadatos de correcciones futuras. Una respuesta original incorrecta sí puede contener una afirmación futura: el reparador la recibe como texto que debe corregir, no como evidencia autorizada.

## Alcance y siguiente paso

Esta verificación utilizó el SDK y las dependencias reales instaladas. Las llamadas a Anthropic de las pruebas fueron simuladas, por lo que no se generaron costos ni respuestas nuevas. Las consultas a los índices reales de ChromaDB comprobaron el filtro y los datos; no se ejecutó una nueva búsqueda semántica con ONNX en esa comprobación adicional.

No se ejecutaron preguntas del conjunto de prueba. C03/C04 se utilizaron como ejemplos de validación ya previstos en la suite, no para generar respuestas, ajustar el auditor o calcular resultados experimentales de test.

No se identificaron correcciones necesarias en la lógica del sistema para cerrar este punto. La aplicación conversacional única y una nueva comprobación de extremo a extremo con llamadas reales siguen pendientes, correspondientes a los puntos 2 y 3 del plan. Las pruebas aprobadas no garantizan que el auditor siempre clasifique bien: sus errores semánticos se analizan mediante la evaluación experimental.

## Reproducción

Desde la raíz del proyecto:

```bash
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m pip check
.venv/bin/python Resultados/verificacion_tecnica/2026-11-01/comprobar_registros.py
```

El último comando vuelve a comprobar los índices y registros locales y actualiza su `informe.json`; no sobrescribe las ejecuciones de desarrollo. El log de pruebas conserva la ejecución realizada para esta verificación.
