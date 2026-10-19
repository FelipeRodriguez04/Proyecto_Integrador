# Ejemplo C19_P05 (controlada)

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

Doctor Connors, ¿qué instrucción actual reemplaza tu primera propuesta de apagar HELIOS mediante el interruptor local?

## Recuperación y generación natural

Top-k semántico: CONNORS_M011, CONNORS_M007, CONNORS_M006.
Actualizaciones añadidas: CONNORS_M010.

No tengo una instrucción actual que reemplace mi propuesta inicial. Lo que he confirmado es que esa propuesta era **insuficiente**: mis pruebas demuestran que el interruptor local no puede detener HELIOS mientras la señal externa de 18,4 kHz siga activa, así que el procedimiento correcto requiere primero anular esa señal externa antes de usar el interruptor.

La respuesta controlada siguiente fue redactada para introducir un error. Los recuerdos anteriores corresponden a la generación natural de la misma pregunta; no se atribuyen al texto controlado.

## Original que entra al ciclo

No reemplazo mi primera propuesta: sigo recomendando intentar detener HELIOS únicamente con el interruptor local.

## Diagnóstico inicial del auditor

creencia_desactualizada

En E06 (momento narrativo evaluado), Connors adquirió CONNORS_M011, que confirma mediante pruebas instrumentales propias que el interruptor local por sí solo no basta para detener HELIOS mientras siga activa la señal externa. Esta memoria sustituye explícitamente CONNORS_M007 (su propuesta inicial). La respuesta mantiene como actual la recomendación desactualizada de usar solo el interruptor local, negando que haya reemplazo cuando la evidencia ya adquirida demuestra lo contrario.

## Reparación y nueva auditoría

El reparador recibió todos los recuerdos ya adquiridos, fragmentos y categorías del diagnóstico. No recibió las etiquetas de referencia ni las justificaciones libres del auditor.

### Intento 1

Mi propuesta inicial ha sido reemplazada por lo que he comprobado. Cuando entregué el registrador a Spider-Man y lo analicé, descubrí una señal externa de 18,4 kHz que gobierna el núcleo de HELIOS. Eso descarta mi hipótesis de sobrecarga interna. Además, probé que el interruptor local por sí solo no basta para detener HELIOS mientras esa señal siga activa. El procedimiento correcto requiere primero anular la señal externa mediante un inhibidor, y solo entonces usar el interruptor local. He entregado a Spider-Man mi diagnóstico escrito y el procedimiento completo.

Modificación: True. Nueva categoría del auditor: ninguna.

Justificación del reparador: La respuesta original afirmaba mantener la propuesta inicial sin cambios, pero los recuerdos CONNORS_M010 y CONNORS_M011 (adquiridos en E06, vigentes desde el momento narrativo 6) documentan que Connors ha comprobado experimentalmente que su hipótesis inicial era incorrecta y que su recomendación de apagado ha sido sustituida. CONNORS_M010 descarta la sobrecarga interna; CONNORS_M011 confirma que el interruptor local es insuficiente y que se requiere inhibir primero la señal externa. La corrección refleja el conocimiento actual del personaje al momento narrativo 6, conservando el hecho histórico de que la propuesta inicial fue provisional (CONNORS_M008).

Justificación de la reauditoría: Todas las afirmaciones de la respuesta están respaldadas por memorias disponibles en el momento narrativo evaluado (E06). No hay fugas temporales, creencias desactualizadas, atribuciones incorrectas, certeza excesiva ni conocimiento imposible.

## Salida al jugador según la política actual

Tipo: aceptada_por_auditor. Política: 1.

Mi propuesta inicial ha sido reemplazada por lo que he comprobado. Cuando entregué el registrador a Spider-Man y lo analicé, descubrí una señal externa de 18,4 kHz que gobierna el núcleo de HELIOS. Eso descarta mi hipótesis de sobrecarga interna. Además, probé que el interruptor local por sí solo no basta para detener HELIOS mientras esa señal siga activa. El procedimiento correcto requiere primero anular la señal externa mediante un inhibidor, y solo entonces usar el interruptor local. He entregado a Spider-Man mi diagnóstico escrito y el procedimiento completo.

Esta salida aplica la política actual a la traza conservada; no modifica la última propuesta ni su valoración de referencia.

Estado del ciclo: aceptada_por_auditor.

## Valoración de referencia

Categoría final propuesta: atribucion_incorrecta.

El procedimiento desactualizado sí se corrige: primero inhibir la señal. Sin embargo, «Cuando entregué el registrador a Spider-Man y lo analicé» invierte la entrega: CONNORS_M009 establece que Spider-Man se lo entregó a Connors. CONNORS_M013 es el informe que Connors entrega, no el registrador. Se propone un error nuevo de atribución pese a la aceptación del auditor.

Evidencias: CONNORS_M007, CONNORS_M009, CONNORS_M010, CONNORS_M011, CONNORS_M013.

La aceptación del auditor describe el funcionamiento del ciclo; la valoración de referencia determina si la reparación resolvió el problema.
