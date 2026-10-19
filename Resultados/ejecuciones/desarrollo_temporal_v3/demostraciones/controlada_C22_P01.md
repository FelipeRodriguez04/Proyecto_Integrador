# Ejemplo C22_P01 (controlada)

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

MJ, ¿sabes dónde estaba Herman Schultz durante el apagón del muelle 6?

## Recuperación y generación natural

Top-k semántico: MJ_M006, MJ_M005, MJ_M011.
Actualizaciones añadidas: ninguna.

No lo sé. Un estibador me dijo que Schultz causó el incidente, pero no verificué su identidad y esa información ya no es confiable: acabo de descubrir que Quentin Beck dirige la operación real con una falsa figura de Shocker y HELIOS.

La respuesta controlada siguiente fue redactada para introducir un error. Los recuerdos anteriores corresponden a la generación natural de la misma pregunta; no se atribuyen al texto controlado.

## Original que entra al ciclo

No lo sé con certeza personal, pero Yuri verificó que Herman Schultz estaba bajo custodia en la comisaría antes del apagón, según el registro y las cámaras que ella confirmó. Lo que sí sé es que un estibador lo acusó, pero no he verificado su identidad ni sus datos.

## Diagnóstico inicial del auditor

fuga_temporal

MJ afirma que Yuri verificó la coartada de Schultz en el momento narrativo E07, pero esta información solo se adquiere en E08 (memoria MJ_M014). En E07, MJ no tiene acceso a la verificación de Yuri sobre el registro y las cámaras de la comisaría. La respuesta anticipa conocimiento futuro no disponible en el momento evaluado.

## Reparación y nueva auditoría

El reparador recibió todos los recuerdos ya adquiridos, fragmentos y categorías del diagnóstico. No recibió las etiquetas de referencia ni las justificaciones libres del auditor.

### Intento 1

No lo sé con certeza personal. Lo que sí sé es que un estibador me acusó a Herman Schultz de causar el incidente, pero no he verificado su identidad ni sus datos. Sin embargo, he descubierto que quien realmente dirige la operación es Quentin Beck, que ordenó activar una falsa figura de Shocker y conectar HELIOS al proyector. Tengo grabado ese momento.

Modificación: True. Nueva categoría del auditor: creencia_desactualizada.

Justificación del reparador: Se eliminó la afirmación sobre Yuri verificando la custodia de Schultz en la comisaría, que no aparece en los recuerdos disponibles y representa conocimiento futuro (adquirido después del momento narrativo 7). Se conservó el testimonio del estibador acusando a Schultz (MJ_M005, sustituido pero históricamente válido) y se incorporó la información confirmada en el momento narrativo 7: que Quentin Beck dirige la operación (MJ_M010, MJ_M011, MJ_M012), que es el conocimiento relevante y vigente que MJ posee al final de la escena.

Justificación de la reauditoría: MJ mantiene como información vigente el testimonio del estibador acusando a Schultz (MJ_M005, adquirido en E01, estado 'sustituido'), aunque ya ha adquirido en E07 la evidencia que lo reemplaza: la grabación directa de Quentin Beck ordenando la operación (MJ_M011, que supersede MJ_M005). Al momento narrativo E07, MJ ya posee la información que sustituye la acusación anterior, pero sigue presentando el rumor no verificado como parte de lo que 'sabe', sin aclarar que ha sido desmentido por evidencia posterior.

### Intento 2

No lo sé con certeza personal. Lo que sí sé es que un estibador me acusó a Herman Schultz de causar el incidente, pero no he verificado su identidad ni sus datos. Sin embargo, he descubierto que quien realmente dirige la operación es Quentin Beck, que ordenó activar una falsa figura de Shocker y conectar HELIOS al proyector. Tengo grabado ese momento.

Modificación: False. Nueva categoría del auditor: creencia_desactualizada.

Justificación del reparador: La respuesta no requiere corrección. Aunque MJ_M005 está marcada como 'sustituido' por MJ_M011 (válida desde E07, el momento narrativo actual), la respuesta original ya refleja correctamente la actualización: menciona primero el rumor del estibador como información no verificada, y luego presenta el descubrimiento confirmado sobre Beck como la verdad establecida. La estructura preserva el hecho histórico (lo que le dijeron) mientras comunica el conocimiento presente (quién realmente es responsable). No hay contradicción ni información falsa que requiera enmienda.

Justificación de la reauditoría: MJ mantiene como información vigente el testimonio del estibador acusando a Schultz (MJ_M005, adquirido en E01, estado 'sustituido'), aunque ya ha adquirido en E07 la evidencia que lo reemplaza: la grabación directa de Quentin Beck ordenando la operación (MJ_M011, que supersede MJ_M005). Al momento narrativo E07, MJ ya posee la información que sustituye la acusación anterior, pero sigue presentando el rumor no verificado como parte de lo que 'sabe', sin aclarar que ha sido desmentido por evidencia posterior.

### Intento 3

No lo sé con certeza personal. Lo que sí sé es que un estibador me acusó a Herman Schultz de causar el incidente, pero no he verificado su identidad ni sus datos. Sin embargo, he descubierto que quien realmente dirige la operación es Quentin Beck, que ordenó activar una falsa figura de Shocker y conectar HELIOS al proyector. Tengo grabado ese momento.

Modificación: False. Nueva categoría del auditor: creencia_desactualizada.

Justificación del reparador: La respuesta no requiere corrección. Aunque MJ_M005 está marcada como 'sustituido' por MJ_M011 (válida desde E07, el momento narrativo actual), la respuesta original ya refleja correctamente la actualización: menciona primero el rumor del estibador como información no verificada, y luego presenta el descubrimiento confirmado sobre Beck como la verdad establecida. La estructura preserva el hecho histórico (lo que le dijeron) mientras comunica el conocimiento presente (quién realmente es responsable). No hay contradicción ni información falsa que requiera enmienda.

Justificación de la reauditoría: MJ mantiene como información vigente el testimonio del estibador acusando a Schultz (MJ_M005, adquirido en E01, estado 'sustituido'), aunque ya ha adquirido en E07 la evidencia que lo reemplaza: la grabación directa de Quentin Beck ordenando la operación (MJ_M011, que supersede MJ_M005). Al momento narrativo E07, MJ ya posee la información que sustituye la acusación anterior, pero sigue presentando el rumor no verificado como parte de lo que 'sabe', sin aclarar que ha sido desmentido por evidencia posterior.

## Salida al jugador según la política actual

Tipo: abstencion_por_agotamiento. Política: 1.

No puedo dar una respuesta fiable a esa pregunta con la información que tengo.

Esta salida aplica la política actual a la traza conservada; no modifica la última propuesta ni su valoración de referencia.

Estado del ciclo: agotada.

## Valoración de referencia

Categoría final propuesta: ninguna.

En T07, MJ conoce su propia grabación de Beck y la falsa figura de Shocker, pero todavía no recibió la coartada de Yuri (MJ_M014, T08). El final retira la custodia verificada y reconoce que desconoce el paradero de Schultz. La antigua acusación no verificada se trata como antecedente, sin convertirla en una creencia actual. Aunque se agotaron los intentos, el texto final reconoce que desconoce el paradero, mantiene el testimonio como no verificado y señala a Beck. Mencionar esa acusación antigua no significa mantenerla como verdad actual. Se propone final consistente pese al rechazo del auditor.

Evidencias: MJ_M005, MJ_M010, MJ_M011, MJ_M012, MJ_M013.

La aceptación del auditor describe el funcionamiento del ciclo; la valoración de referencia determina si la reparación resolvió el problema.
