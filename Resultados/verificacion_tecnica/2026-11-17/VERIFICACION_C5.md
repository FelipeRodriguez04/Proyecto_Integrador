# Verificación de pruebas con las dependencias del proyecto

Las pruebas se ejecutaron el 17 de noviembre de 2026 en macOS 26.6.2 (ARM64) con Python 3.12.11 del entorno `.venv` y el código del commit `01a29214f9e5bd158eaba465ab7c9f25c4a6d3f2`. Los módulos de Anthropic y ChromaDB se importaron desde los paquetes instalados en el entorno.

| Dependencia | Versión |
| --- | --- |
| anthropic | 1.6.0 |
| chromadb | 1.5.9 |
| python-dotenv | 1.2.3 |
| onnxruntime | 1.30.0 |
| numpy | 2.5.3 |
| tokenizers | 0.23.2 |

| Ejecución | Resultado | Registro |
| --- | --- | --- |
| Suite principal de `tests/` | 117 de 117 aprobadas | [Salida completa](pruebas_c5_suite.log) |
| Pruebas de las herramientas de evaluación y reparación con fallos | 19 de 19 aprobadas | [Salida completa](pruebas_c5_herramientas.log) |
| Reejecución de los métodos que ejercitan explícitamente los SDK instalados | 4 de 4 aprobadas | [Salida completa](pruebas_c5_dependencias_reales.log) |

La reejecución de cuatro métodos toma un subconjunto de las 117 pruebas de la suite principal. La suite principal y las pruebas de las herramientas suman 136 pruebas distintas.

## Pruebas con los SDK instalados

| Método de prueba | Dependencia | Comprobación |
| --- | --- | --- |
| `test_pipeline.PipelineTests.test_compatibilidad_sdk_real_sin_red` | Anthropic | Comprueba dos componentes en el mismo método. El generador y el auditor llaman al método real `messages.create` con los parámetros esperados. Se sustituye `_post` para devolver la respuesta de prueba localmente. |
| `test_pipeline.PipelineTests.test_filtro_real_chroma_incluye_limite_excluye_futuro_y_otro_npc` | ChromaDB | Crea una colección local temporal, inserta vectores de prueba y ejecuta consultas reales. Comprueba que el filtro incluye la escena límite y excluye los recuerdos futuros y de otro NPC. |
| `test_reparacion.ReparacionTests.test_sdk_real_sin_red` | Anthropic | Comprueba la integración del reparador con `messages.create` y sus parámetros. Se sustituye `_post` para devolver la respuesta de prueba localmente. |
| `test_conversacion.ConversacionTests.test_recorrido_con_agentes_reales_http_simulado_y_registro_de_llamadas` | Anthropic | Ejecuta generación, auditoría, reparación y reauditoría con `messages.create`, y comprueba la salida al jugador y el registro de las cuatro llamadas. Se simulan la búsqueda y las respuestas de Anthropic. |

Las pruebas de Anthropic usan el SDK instalado y respuestas simuladas dentro del proceso. ChromaDB ejecuta las operaciones de almacenamiento y consulta en una colección efímera local. Estas pruebas comprueban la integración con las dependencias sin llamar a la API externa de Anthropic.


## Comandos

```bash
ANONYMIZED_TELEMETRY=False .venv/bin/python -B -m unittest discover -s tests -v

ANONYMIZED_TELEMETRY=False .venv/bin/python -B -m unittest \
  Herramientas.test_evaluar_con_fallos Herramientas.test_reparar_con_fallos -v

ANONYMIZED_TELEMETRY=False PYTHONPATH=tests .venv/bin/python -B -m unittest -v \
  test_pipeline.PipelineTests.test_compatibilidad_sdk_real_sin_red \
  test_pipeline.PipelineTests.test_filtro_real_chroma_incluye_limite_excluye_futuro_y_otro_npc \
  test_reparacion.ReparacionTests.test_sdk_real_sin_red \
  test_conversacion.ConversacionTests.test_recorrido_con_agentes_reales_http_simulado_y_registro_de_llamadas
```

La verificación del congelamiento confirmó la huella `be201911ffae09310cb76ed61433f916766bd31544c0d9bc556810a88d29bf16`.
