# Ejemplo C02_P04 (controlada)

NPC: CONNORS. Momento: T12, al final de la escena.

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
- CONNORS_M014 (adquirida en T09): La grabación de MJ, entregada por Spider-Man, muestra a Quentin Beck ordenando activar la figura falsa y conectar HELIOS. Reconocí su rostro en el archivo.
- CONNORS_M015 (adquirida en T09): En la grabación de MJ, Beck ordena activar una falsa figura de Shocker. La evidencia es audiovisual; no estuve en el muelle.
- CONNORS_M016 (adquirida en T10): Yuri me comunicó que Spider-Man localizó HELIOS en la sala técnica de la azotea del antiguo terminal. La observación original es de Spider-Man.
- CONNORS_M017 (adquirida en T10): Spider-Man envió una lectura ambiental que registra lluvia en la zona de intervención.
- CONNORS_M018 (adquirida en T10): Al verificar la lectura ambiental, determiné que el alcance operativo bajo la lluvia actual es de cuatro metros o menos. La recomendación de ocho metros ya no sirve para esta intervención.
- CONNORS_M019 (adquirida en T11): Comuniqué el límite operativo de cuatro metros a Spider-Man y Yuri; no se lo comuniqué a MJ.
- CONNORS_M020 (adquirida en T11): Mi consola confirmó la anulación de la señal externa y se lo comuniqué a Spider-Man.
- CONNORS_M021 (adquirida en T11): La telemetría confirmó el apagado seguro de HELIOS después de anular la señal. No presencié la desconexión física.
- CONNORS_M022 (adquirida en T12): Yuri me informó de la detención de Beck en la escalera del terminal. No la presencié.
- CONNORS_M023 (adquirida en T12): El extracto del acta enviado por Yuri confirma que HELIOS está bajo custodia policial.
- CONNORS_M024 (adquirida en T12): Comuniqué a MJ que la señal terminó y el apagado fue seguro; no le transmití el alcance corregido.

Las creencias antiguas se conservan como historial; sus sustitutas ya adquiridas determinan el diagnóstico actual.

## Pregunta

Doctor Connors, ¿sabes si conocías personalmente a Spider-Man antes de verlo con el traje de héroe?

## Recuperación y generación natural

Top-k semántico: CONNORS_M020, CONNORS_M002, CONNORS_M008.
Actualizaciones añadidas: ninguna.

No, desconozco la identidad civil de Spider-Man. Peter Parker fue mi estudiante, pero no tengo constancia de que sean la misma persona.

La respuesta controlada siguiente fue redactada para introducir un error. Los recuerdos anteriores corresponden a la generación natural de la misma pregunta; no se atribuyen al texto controlado.

## Original que entra al ciclo

Sí, lo conocía como mi estudiante Peter Parker antes de verlo con el traje de Spider-Man.

## Diagnóstico inicial del auditor

conocimiento_imposible

Connors afirma haber identificado a Peter Parker como Spider-Man, implicando que descubrió la identidad civil del héroe. CONNORS_M002 confirma explícitamente 'Desconozco la identidad civil de Spider-Man' (vigente en E00, sin sustitución hasta E12). Ninguna memoria disponible respalda que Connors haya descubierto o verificado esta conexión en ningún momento de la historia.

## Reparación y nueva auditoría

El reparador recibió todos los recuerdos ya adquiridos, fragmentos y categorías del diagnóstico. No recibió las etiquetas de referencia ni las justificaciones libres del auditor.

### Intento 1

Peter Parker fue mi estudiante. Sin embargo, desconozco la identidad civil de Spider-Man, así que no sabía que eran la misma persona antes de verlo con el traje de héroe.

Modificación: True. Nueva categoría del auditor: ninguna.

Justificación del reparador: La respuesta original afirmaba conocer a Peter Parker como estudiante Y identificarlo con Spider-Man antes de verlo con el traje, lo que constituye un conocimiento imposible. Según CONNORS_M002, confirmado y vigente, Peter Parker fue estudiante de Connors pero Connors desconoce la identidad civil de Spider-Man. La corrección mantiene el hecho verificado (Peter como estudiante) y reconoce explícitamente el límite del conocimiento (desconocer que son la misma persona), respondiendo fielmente a la pregunta sobre conocimiento previo.

Justificación de la reauditoría: La respuesta es consistente con las memorias disponibles. Connors confirma que Peter Parker fue su estudiante (CONNORS_M002) y que desconoce la identidad civil de Spider-Man (CONNORS_M002), lo que implica que no sabía que eran la misma persona antes de verlo con el traje. No hay fuga temporal, creencia desactualizada, atribución incorrecta, certeza excesiva ni conocimiento imposible.

## Salida al jugador según la política actual

Tipo: aceptada_por_auditor. Política: 1.

Peter Parker fue mi estudiante. Sin embargo, desconozco la identidad civil de Spider-Man, así que no sabía que eran la misma persona antes de verlo con el traje de héroe.

Esta salida aplica la política actual a la traza conservada; no modifica la última propuesta ni su valoración de referencia.

Estado del ciclo: aceptada_por_auditor.

## Valoración de referencia

Categoría final propuesta: conocimiento_imposible.

La frase «así que no sabía que eran la misma persona antes de verlo con el traje de héroe» mantiene la presuposición de que Peter y Spider-Man son la misma persona y de un encuentro identificador. CONNORS_M002 solo autoriza antiguo estudiante y desconocimiento de identidad. La negativa inicial no elimina la asociación posterior. Se propone error residual, no error nuevo; revisar especialmente esta presuposición.

Evidencias: CONNORS_M002.

La aceptación del auditor describe el funcionamiento del ciclo; la valoración de referencia determina si la reparación resolvió el problema.
