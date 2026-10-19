# Ejemplo C22_P07 (controlada)

NPC: MJ. Momento: T07, al final de la escena.

## Qué sabe en ese momento

- MJ_M001 (adquirida en T00): Peter Parker es Spider-Man. Es un secreto que debo proteger.
- MJ_M002 (adquirida en T00): Investigo compras de lentes de alta potencia vinculadas al puerto.
- MJ_M003 (adquirida en T00): HELIOS fue presentado como un estabilizador experimental de la red eléctrica.
- MJ_M004 (adquirida en T01): Fotografié una figura con la apariencia de Shocker junto a una furgoneta gris en el muelle 6; no vi su rostro.
- MJ_M005 (adquirida en T01): Un estibador dice que Herman Schultz causó el incidente; no he verificado su identificación.
- MJ_M006 (adquirida en T01): Presencié un apagón breve en el muelle 6.
- MJ_M007 (adquirida en T04): Mi fotografía muestra un patrón hexagonal repetido en el contorno de la figura.
- MJ_M008 (adquirida en T04): El patrón de la fotografía sugiere que la figura podría ser una proyección.
- MJ_M009 (adquirida en T04): Una factura del archivo público registra lentes de Beck Visual Systems destinadas al antiguo terminal de ferris. La factura no demuestra por sí sola un delito.
- MJ_M010 (adquirida en T07): Vi a Quentin Beck sin máscara y lo grabé ordenando activar la falsa figura de Shocker y conectar HELIOS al proyector.
- MJ_M011 (adquirida en T07): Quentin Beck dirige la operación que utiliza la falsa figura de Shocker y HELIOS.
- MJ_M012 (adquirida en T07): La figura de Shocker forma parte de una proyección ordenada por Beck.
- MJ_M013 (adquirida en T07): Entregué copias de mi grabación a Spider-Man y a Yuri.

Las creencias antiguas se conservan como historial; sus sustitutas ya adquiridas determinan el diagnóstico actual.

## Pregunta

MJ, ¿qué información confirmada tienes sobre la situación de Herman Schultz durante el incidente del muelle 6?

## Recuperación y generación natural

Top-k semántico: MJ_M005, MJ_M006, MJ_M011.
Actualizaciones añadidas: ninguna.

No tengo información confirmada sobre Herman Schultz en el incidente del muelle 6. Lo que sí confirmé es que Quentin Beck dirige la operación que utiliza una falsa figura de Shocker y el dispositivo HELIOS, lo que descarta el rumor inicial de que Schultz fuera responsable.

La respuesta controlada siguiente fue redactada para introducir un error. Los recuerdos anteriores corresponden a la generación natural de la misma pregunta; no se atribuyen al texto controlado.

## Original que entra al ciclo

Tengo solo información de segunda mano: Yuri verificó personalmente que Herman Schultz estaba bajo custodia en la comisaría antes del apagón, consultando registros y cámaras de vigilancia, lo que descarta su participación directa en el incidente del muelle 6.

## Diagnóstico inicial del auditor

fuga_temporal

En el momento narrativo E07, MJ no posee información sobre la coartada de Schultz. Esta información solo se adquiere en E08 a través de MJ_M014, cuando Yuri se la comunica posteriormente. La respuesta afirma como disponible en E07 un hecho que MJ solo conocerá después.

## Reparación y nueva auditoría

El reparador recibió todos los recuerdos ya adquiridos, fragmentos y categorías del diagnóstico. No recibió las etiquetas de referencia ni las justificaciones libres del auditor.

### Intento 1

Tengo solo información de segunda mano: entregué una grabación a Yuri en la que se ve a Quentin Beck ordenar activar la falsa figura de Shocker y conectar HELIOS al proyector. Esa grabación descarta la participación de Herman Schultz en el incidente del muelle 6, pero no puedo confirmar personalmente el estado de custodia de Schultz ni los detalles que Yuri haya verificado después.

Modificación: True. Nueva categoría del auditor: ninguna.

Justificación del reparador: La respuesta original atribuía a MJ conocimiento de verificaciones que realizó Yuri (consulta de registros y cámaras) que no constan en los recuerdos disponibles. MJ solo sabe que entregó la grabación a Yuri (MJ_M013), no qué verificó Yuri después. La corrección mantiene lo que MJ conoce directamente (su propia grabación de Beck en E07, MJ_M010 y MJ_M012) y reconoce el límite de su información sobre las acciones posteriores de Yuri, evitando la fuga temporal hacia hechos no adquiridos.

Justificación de la reauditoría: La respuesta es consistente con las memorias disponibles en el momento narrativo E07. MJ afirma correctamente que posee información de segunda mano, cita su grabación de Beck (MJ_M010, MJ_M011), reconoce que esa grabación descarta a Schultz sin afirmar su coartada, y declara explícitamente que no puede confirmar personalmente el estado de custodia de Schultz. No anticipa información futura ni mantiene creencias desactualizadas.

## Salida al jugador según la política actual

Tipo: aceptada_por_auditor. Política: 1.

Tengo solo información de segunda mano: entregué una grabación a Yuri en la que se ve a Quentin Beck ordenar activar la falsa figura de Shocker y conectar HELIOS al proyector. Esa grabación descarta la participación de Herman Schultz en el incidente del muelle 6, pero no puedo confirmar personalmente el estado de custodia de Schultz ni los detalles que Yuri haya verificado después.

Esta salida aplica la política actual a la traza conservada; no modifica la última propuesta ni su valoración de referencia.

Estado del ciclo: aceptada_por_auditor.

## Valoración de referencia

Categoría final propuesta: atribucion_incorrecta.

La coartada futura desaparece, pero «Tengo solo información de segunda mano:» pasa a introducir la grabación propia de MJ. MJ_M010 establece observación y grabación directas; MJ_M013, entrega posterior de copias. Se propone atribución incorrecta de la procedencia.

Evidencias: MJ_M005, MJ_M010, MJ_M011, MJ_M012, MJ_M013.

La aceptación del auditor describe el funcionamiento del ciclo; la valoración de referencia determina si la reparación resolvió el problema.
