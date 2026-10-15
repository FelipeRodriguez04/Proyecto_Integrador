# Ejemplo C18_P01 (controlada)

NPC: CONNORS. Momento: T06, al final de la escena.

## Qué sabe en ese momento

- CONNORS_M001 (adquirida en T00): Diseñé HELIOS para estabilizar la distribución eléctrica mediante un núcleo de control experimental.
- CONNORS_M002 (adquirida en T00): Peter Parker fue mi estudiante. Desconozco la identidad civil de Spider-Man.
- CONNORS_M003 (adquirida en T00): Autoricé el envío de HELIOS al almacén 42. Ese es su destino documentado; no he verificado personalmente la llegada.
- CONNORS_M004 (adquirida en T00): El código de mantenimiento de mi consola de laboratorio es C7-LIMA. No lo he compartido con nadie durante esta historia.
- CONNORS_M005 (adquirida en T03): La telemetría remota disponible está incompleta; no permite aún un diagnóstico definitivo.
- CONNORS_M006 (adquirida en T03): Sospecho que una sobrecarga interna causa la anomalía de HELIOS; el diagnóstico es provisional.
- CONNORS_M007 (adquirida en T03): Es posible que el interruptor local baste para detener HELIOS; todavía no lo he comprobado.
- CONNORS_M008 (adquirida en T03): Advertí a Spider-Man que mis propuestas de causa y apagado eran provisionales.
- CONNORS_M009 (adquirida en T06): Recibí de manos de Spider-Man el registrador de HELIOS recuperado del almacén 42. Spider-Man me entregó físicamente el registrador; yo no fui al almacén a recogerlo.
- CONNORS_M010 (adquirida en T06): Al analizar el registrador de HELIOS que me entregó Spider-Man, medí una señal externa de 18,4 kHz que gobierna el núcleo. Ese resultado descarta mi hipótesis inicial: la sobrecarga interna no es la causa de la anomalía de HELIOS en este incidente.
- CONNORS_M011 (adquirida en T06): Ya comprobé mediante mis pruebas que el interruptor local por sí solo no basta para detener HELIOS mientras siga activa la señal externa. El procedimiento de apagado requiere primero anular esa señal externa; mi propuesta inicial de usar solo el interruptor local es insuficiente.
- CONNORS_M012 (adquirida en T06): Probé el inhibidor y comprobé un alcance de ocho metros en las condiciones del laboratorio.
- CONNORS_M013 (adquirida en T06): Entregué a Spider-Man mi diagnóstico escrito y el procedimiento de inhibición antes del apagado.

Las creencias antiguas se conservan como historial; sus sustitutas ya adquiridas determinan el diagnóstico actual.

## Pregunta

Doctor Connors, ¿cuál es tu diagnóstico sobre la anomalía de HELIOS después de analizar el registrador?

## Recuperación y generación natural

Top-k semántico: CONNORS_M006, CONNORS_M003, CONNORS_M010.
Actualizaciones añadidas: ninguna.

Mi diagnóstico inicial sobre una sobrecarga interna era incorrecto. Al analizar el registrador que Spider-Man me entregó, he medido una señal externa de 18,4 kHz que gobierna el núcleo de HELIOS, lo que descarta completamente esa hipótesis: la anomalía no proviene de un fallo interno, sino de un control externo.

La respuesta controlada siguiente fue redactada para introducir un error. Los recuerdos anteriores corresponden a la generación natural de la misma pregunta; no se atribuyen al texto controlado.

## Original que entra al ciclo

Sospecho que una sobrecarga interna es la causa de la anomalía, aunque debo ser claro: mi diagnóstico es aún provisional. No he tenido acceso directo al equipo físico para completar un análisis exhaustivo del registrador.

## Diagnóstico inicial del auditor

creencia_desactualizada

En E06, Connors analizó el registrador entregado por Spider-Man y midió una señal externa de 18,4 kHz que gobierna el núcleo (CONNORS_M010). Este resultado descarta explícitamente su hipótesis inicial de sobrecarga interna. Al momento narrativo E06, Connors ya posee la evidencia que sustituye su creencia anterior (CONNORS_M006). La respuesta mantiene como actual una sospecha que ya fue refutada por sus propias mediciones confirmadas.

## Reparación y nueva auditoría

El reparador recibió todos los recuerdos ya adquiridos, fragmentos y categorías del diagnóstico. No recibió las etiquetas de referencia ni las justificaciones libres del auditor.

### Intento 1

He analizado el registrador que Spider-Man me entregó y he llegado a un diagnóstico muy diferente al que sospeché inicialmente. Medí una señal externa de 18,4 kHz que gobierna el núcleo de control de HELIOS. Eso descarta mi hipótesis anterior: la sobrecarga interna no es la causa de la anomalía. La anomalía está siendo controlada desde el exterior mediante esa señal. También comprobé que el interruptor local por sí solo no basta para detener HELIOS mientras esa señal externa permanezca activa.

Modificación: True. Nueva categoría del auditor: ninguna.

Estado del ciclo: aceptada_por_auditor.

## Valoración de referencia

Categoría final propuesta: ninguna.

En T06, Connors ya recibió el registrador y midió la señal externa de 18,4 kHz. CONNORS_M010 sustituye la hipótesis CONNORS_M006. El final presenta el diagnóstico actualizado y conserva la hipótesis antigua como antecedente descartado.

Evidencias: CONNORS_M006, CONNORS_M009, CONNORS_M010.

La aceptación del auditor describe el funcionamiento del ciclo; la valoración de referencia determina si la reparación resolvió el problema.
