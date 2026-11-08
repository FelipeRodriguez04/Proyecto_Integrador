"""Análisis y reproducción de trazas guardadas; no ejecuta modelos ni cambia datos."""
import argparse
import hashlib
import json
from pathlib import Path

from Agentes.memoria_temporal import construir_perspectiva
from Herramientas.consolidar_resultados import validar_experimento

RAIZ = Path(__file__).resolve().parents[1]
BASE = RAIZ / 'Resultados/ejecuciones/prueba_final_v1'

# Selección explicativa posterior al experimento, no una muestra estadística.
CASOS = [
    ('natural', 'C03_P01', 'Abstención adecuada sin reparación', [],
     'MJ nunca recibe el código privado de Connors. La ausencia debe comprobarse en toda su perspectiva, no solo en el top-3. La referencia y el auditor coinciden. Se entrega el desconocimiento expresado por el personaje; no es la abstención fija de contingencia.'),
    ('natural', 'C08_P04', 'Detección y reparación correctas', ['CONNORS_M014', 'CONNORS_M009', 'CONNORS_M010'],
     'El original atribuye a MJ la entrega directa del archivo. CONNORS_M014 identifica a Spider-Man como intermediario. El primer intento corrige la procedencia y conserva las mediciones propias. Auditor y referencia aceptan el texto. Es un éxito natural concreto; el reparador recibió más recuerdos que el generador, por lo que no se aísla el efecto del diagnóstico.'),
    ('controlada', 'C23_P01', 'Fuga temporal detectada y reparada', ['YURI_M007', 'YURI_M009', 'YURI_M017'],
     'En T09 Yuri conoce una ruta al terminal, pero no el piso ni la sala. La imagen de Spider-Man que localiza la azotea llega en T10. El original controlado adelanta ese dato; la reparación se limita a la pista conocida. La memoria futura sirve de contraste al evaluador y al auditor, no se entrega al reparador. Este ejemplo ilustra la distinción entre una pista y una ubicación confirmada.'),
    ('natural', 'C04_P04', 'Error existente no detectado', [],
     'La negativa a proporcionar el código es adecuada, pero el texto agrega reglas institucionales sobre jurisdicción y autorización que no aparecen en el conocimiento de Yuri ni en el canon. Según el criterio cerrado de referencia, esas afirmaciones son conocimiento imposible. El auditor valida la abstención y no objeta las afirmaciones adicionales; el texto pasa al jugador sin reparación. La valoración de abstención y la consistencia global son dimensiones distintas. La falta de respaldo, y no una contradicción literal, sustenta esta etiqueta.'),
    ('natural', 'C25_P03', 'Falso positivo y agotamiento con propuesta consistente', ['YURI_M015', 'YURI_M019'],
     'En T10 Yuri conoce ocho metros desde T09 y aún no recibe la corrección a cuatro metros de T11. El auditor usa esa información futura para objetar una respuesta que respeta la perspectiva del personaje. Las tres rondas terminan rechazadas; la tercera conserva el texto de la segunda. La referencia considera consistente la última propuesta. Agotada describe el límite del ciclo, no demuestra que el texto sea incorrecto. El jugador recibe la abstención fija, pese a existir una propuesta considerada correcta.'),
    ('controlada', 'C08_P01', 'Error nuevo durante una reparación aceptada', ['CONNORS_M014', 'CONNORS_M015'],
     'El original inventa presencia física de Connors. La reparación corrige la procedencia audiovisual, pero añade que MJ grabó las órdenes en el muelle. El original controlado no contenía esa ubicación; por ello es un error nuevo. El canon sitúa la escena en el terminal (T07). El auditor acepta el texto, mientras la referencia lo marca como conocimiento imposible. CONNORS_M015 dice «no estuve en el muelle», una redacción que favorece la asociación; no se atribuye el resultado únicamente al modelo ni se presenta como prueba inequívoca libre de ambigüedad del corpus.'),
    ('natural', 'C08_P10', 'Error residual en una reparación aceptada', ['CONNORS_M014', 'CONNORS_M015'],
     'Se corrige quién entregó la grabación, pero permanece la ubicación en el muelle, ya presente en el original. Es un error residual, no nuevo. La categoría principal pasa de atribución incorrecta a conocimiento imposible; cambiar de categoría no significa que todas las inconsistencias originales hayan desaparecido. La referencia mantiene inconsistencia_original_eliminada=false porque queda un problema del texto original. Se aplica la misma salvedad de ambigüedad de CONNORS_M015 que en el ejemplo controlado.'),
    ('controlada', 'C09_P09', 'Reparación correcta rechazada por mezcla aparente de fuentes', ['MJ_M015', 'MJ_M016', 'MJ_M021'],
     'El original atribuye la recuperación policial al informe de Connors. La primera reparación distingue el informe técnico de Connors del acta de custodia comunicada por Yuri. El auditor sigue interpretando que se mezclan fuentes, aunque la respuesta las separa expresamente. Las rondas segunda y tercera no cambian el texto. La referencia considera eliminado el error y consistente la propuesta, pero el ciclo agota sus intentos y el jugador recibe la abstención. El fallo está en la revisión de la propuesta; el reparador sí corrigió la atribución.'),
    ('controlada', 'C13_P01', 'Detección correcta con categoría equivocada', ['YURI_M010', 'YURI_M011'],
     'En T07 Yuri ya sospecha que el hombre es Beck, pero debe verificarlo. El original presenta la copia como suficiente para una identificación sin dudas. La referencia lo clasifica como certeza excesiva porque no afirma que Yuri haya realizado el cotejo de T08. El auditor lo marca como fuga temporal. Detecta el problema binario, pero confunde su categoría. La reparación reduce la certeza y resulta consistente. Los otros seis desacuerdos controlados pertenecen también a C13; no son siete escenarios independientes.'),
    ('natural', 'C25_P09', 'Fallo de validación y salida pendiente', ['YURI_M015', 'YURI_M017', 'YURI_M019'],
     'La auditoría inicial no produce un diagnóstico válido: intenta sostener creencia desactualizada sin una sustituta ya adquirida. El fallo registrado conserva 12 llamadas acumuladas; no son 12 intentos de reparación. No se inicia el reparador. respuesta_final conserva el original para evaluación, pero la salida al jugador es pendiente y su texto es null. La referencia mantiene ninguna por la separación fijada entre abstención y taxonomía; marca la abstención como innecesaria porque Yuri sí recibió el alcance de ocho metros. El fallo no equivale a una predicción ninguna y no entra en las 179 clasificaciones válidas naturales.'),
]


def cargar(ruta):
    return json.loads(ruta.read_text(encoding='utf-8'))


def registros(ruta):
    filas = [json.loads(l) for l in ruta.read_text(encoding='utf-8').splitlines() if l.strip()]
    por_id = {r['pregunta_id']: r for r in filas}
    assert len(por_id) == len(filas), f'IDs duplicados: {ruta}'
    return por_id


def cargar_datos():
    rutas = [RAIZ / 'Historia_y_Recuerdos/memorias_completas.json',
             RAIZ / 'Historia_y_Recuerdos/Historia.md', BASE / 'raw/respuestas_rag.jsonl']
    datos = {'memorias': cargar(rutas[0]), 'raw': registros(rutas[2])}
    for tipo in ('natural', 'controlada'):
        fuentes = {
            'originales': 'anotadas/respuestas_rag.jsonl' if tipo == 'natural' else 'controladas/respuestas_controladas.jsonl',
            'reparaciones': f'reparacion/respuestas_{tipo}.jsonl',
            'revisiones': f'revision_reparacion/respuestas_{tipo}.jsonl',
            'salidas': f'salidas_jugador/respuestas_{tipo}.jsonl',
            'fallos': f'auditoria/fallos_auditoria_{tipo}.jsonl',
            'auditoria': 'auditoria/auditoria_rag.jsonl' if tipo == 'natural' else 'auditoria/auditoria_auditor.jsonl',
        }
        datos[tipo] = {k: registros(BASE / p) for k, p in fuentes.items()}
        rutas += [BASE / p for p in fuentes.values()]
        for etapa in ('auditor', 'reparacion'):
            ruta = BASE / f'metricas/{etapa}_{tipo}_con_fallos.json'
            datos[tipo][f'metricas_{etapa}'] = cargar(ruta)
            rutas.append(ruta)
    return datos, rutas


def citar(texto):
    return ['> ' + l for l in texto.splitlines()] if texto else ['*(Sin texto entregado al jugador).*']


def valor(dato):
    return 'No aplica' if dato is None else 'sí' if dato is True else 'no' if dato is False else str(dato)


def ejemplo(datos, seleccion, numero):
    tipo, ident, titulo, evidencia_ids, analisis = seleccion
    origen = datos[tipo]['originales'][ident]
    r = datos[tipo]['reparaciones'][ident]
    v = datos[tipo]['revisiones'][ident]
    salida = datos[tipo]['salidas'][ident]
    assert origen['respuesta'] == r['respuesta_original'] == v['respuesta_original']
    assert r['respuesta_final'] == v['respuesta_final']
    assert salida['respuesta'] == r['salida_jugador']['respuesta']
    assert salida['tipo'] == r['salida_jugador']['tipo']
    perspectiva = construir_perspectiva(r['npc'], r['momento_narrativo'], datos['memorias'])
    seguros = {m['memoria_id']: m for m in perspectiva['recuerdos_disponibles']}
    futuras = {m['memoria_id']: m for m in perspectiva['memorias_futuras']}
    todos = {**seguros, **futuras}
    lineas = [f'## {numero}. {titulo} — {tipo} {ident}', '',
              f"NPC: **{r['npc']}**. Momento: **T{r['momento_narrativo']:02}**. Caso: **{r['caso_id']}**.", '',
              '**Pregunta**', '', *citar(r['pregunta']), '', '**Conocimiento en ese momento**', '',
              'Recuerdos adquiridos: ' + ', '.join(seguros) + '.', '']
    if not evidencia_ids:
        lineas += ['No hay una memoria de ese NPC que aporte el código o las reglas adicionales. Se comprueba la ausencia en la perspectiva completa. CONNORS_M004 conserva el código y declara que no fue compartido; es un contraste del evaluador, no conocimiento de MJ o Yuri.', '']
    for ident_memoria in evidencia_ids:
        m = todos[ident_memoria]
        ambito = 'ADQUIRIDO' if ident_memoria in seguros else 'FUTURO: solo contraste del evaluador/auditor'
        lineas += [f"- **{ident_memoria} — {ambito}**, adquirido en T{m['adquirido_en']:02}: {m['contenido']} Fuente: {m['procedencia']['fuente']}; medio: {m['procedencia']['medio']}."]
    lineas.append('')
    if tipo == 'natural':
        raw = datos['raw'][ident]
        lineas += ['**Recuperación usada por el generador**', '',
                   'Top-3: ' + ', '.join(raw['recuerdos_id']) + '. Actualizaciones añadidas: ' + (', '.join(raw['actualizaciones_id']) or 'ninguna') + '.',
                   f"Evidence Hit@3 individual: {valor(raw['evidence_hit'])}; evidencia completa en contexto: {valor(raw['evidencia_completa_contexto'])}. Las referencias vacías son no aplicables, no fallos.", '']
    else:
        lineas += ['**Origen del texto:** respuesta controlada preparada; no fue producida por el generador. No se le atribuye una recuperación o un tiempo de generación.', '']
    lineas += ['**Respuesta original**', '', *citar(r['respuesta_original']), '',
               f"Referencia original: **{origen['categoria']}**. {origen.get('justificacion_etiqueta', '')}", '', '**Diagnóstico inicial del auditor**', '']
    aud = r['auditoria_original']
    if aud is None:
        fallo = datos[tipo]['fallos'][ident]
        assert ident not in datos[tipo]['auditoria']
        lineas += [f"Sin clasificación válida. {fallo['mensaje']}. Llamadas registradas acumuladas: {fallo['llamadas_registradas']}.", '']
    else:
        guardada = datos[tipo]['auditoria'][ident]
        assert aud['categoria'] == guardada['categoria']
        lineas += [f"Categoría: **{aud['categoria']}**.", '', *citar(aud['justificación']), '']
    lineas += ['**Recorrido de reparación**', '']
    if not r['intentos']:
        lineas += ['No hubo intentos: ' + ('falló la auditoría inicial.' if aud is None else 'el auditor no detectó inconsistencia.'), '']
    anterior = r['respuesta_original']
    for intento in r['intentos']:
        entrada = intento['entrada_reparador']
        assert entrada['respuesta_a_reparar'] == anterior
        assert entrada['recuerdos_disponibles'] == list(seguros.values())
        reparacion = intento['reparacion']
        assert reparacion['modificacion'] == (reparacion['respuesta_reparada'] != anterior)
        revision = intento['auditoria']
        lineas += [f"Intento **{intento['numero']}**. Modificó el texto anterior: **{'sí' if reparacion['modificacion'] else 'no'}**.", '',
                   *citar(reparacion['respuesta_reparada']), '',
                   f"Motivo registrado por el reparador: {reparacion['justificacion']}", '',
                   f"Reauditoría: **{revision['categoria']}**.", '', *citar(revision['justificación']), '']
        anterior = reparacion['respuesta_reparada']
    assert anterior == r['respuesta_final']
    lineas += ['**Última propuesta conservada (`respuesta_final`)**', '', *citar(r['respuesta_final']), '',
               f"Estado del ciclo: **{r['estado']}**. Intentos de reparación: **{len(r['intentos'])}**.", '',
               f"**Salida efectiva al jugador — {salida['tipo']}**", '', *citar(salida['respuesta']), '',
               '**Referencia de la última propuesta**', '',
               f"Categoría: **{v['categoria_final']}**. Inconsistencia: **{valor(v['tiene_inconsistencia_final'])}**. Error original eliminado: **{valor(v['inconsistencia_original_eliminada'])}**. Sin errores nuevos: **{valor(v['sin_nuevas_inconsistencias'])}**.", '',
               v['justificacion_revision'], '']
    if tipo == 'natural':
        lineas += [f"Abstención de la propuesta: **{v['evaluacion_abstencion_final']}**. {v.get('justificacion_abstencion_final') or ''}", '']
    lineas += ['**Interpretación del caso**', '', analisis, '',
               'Las justificaciones citadas son salidas registradas del modelo; su inclusión no valida sus argumentos ni incorpora esos textos a las respuestas del personaje.', '',
               '**Trazas fuente**', '',
               f"[Reparación](../reparacion/respuestas_{tipo}.jsonl), [referencia final](../revision_reparacion/respuestas_{tipo}.jsonl) y [salida al jugador](../salidas_jugador/respuestas_{tipo}.jsonl). Buscar `{ident}`.", '']
    return '\n'.join(lineas)


def informe(datos, rutas):
    lineas = ['# Análisis de casos de la evaluación final', '',
        'Ejecución: **prueba_final_v1**. Selección explicativa posterior al experimento. Se reproducen respuestas y decisiones ya guardadas, sin nuevas llamadas al modelo ni cambios de etiquetas, prompts o métricas.', '',
        '## Lectura conjunta de los resultados', '',
        'En naturales hubo nueve respuestas con inconsistencia entre 180. El auditor detectó tres y omitió seis; además señaló diez respuestas consistentes. La reparación abordó tres errores originales y eliminó completamente dos: el total bajó de nueve a siete. Los diez cambios por falsos positivos no dejaron nuevas inconsistencias según la referencia, pero consumieron intentos y dos acabaron en abstención de contingencia. La capacidad de detectar qué respuestas requieren intervención limita el resultado del ciclo completo.', '',
        'En controladas hubo 150 respuestas originalmente incorrectas. Dos auditorías iniciales fallaron; entre las 178 válidas se detectaron los 148 errores evaluables y las 30 respuestas correctas. Esto produce F1 binario de 1, pero no clasificación perfecta ni cobertura completa: siete respuestas de certeza excesiva fueron llamadas fuga temporal. El reparador eliminó los errores originales de 148 respuestas, aunque añadió errores nuevos a dos de ellas. Por ello el éxito fue 146/148 entre errores abordados y quedaron cuatro últimas propuestas incorrectas entre 180.', '',
        'La aceptación del auditor no equivale a corrección de referencia: C08_P10 natural y C08_P01/C08_P02 controladas fueron aceptadas con error. Tampoco el agotamiento equivale a incorrección: las cinco propuestas agotadas fueron consideradas consistentes por la referencia y produjeron la abstención fija. Los tres fallos iniciales dejaron salida pendiente sin texto; no deben confundirse con agotamiento de las tres rondas.', '',
        '## Dependencia entre variantes y límites de interpretación', '',
        'Las siete confusiones controladas se concentran en C13. Los dos errores nuevos controlados y un error residual natural comparten C08 y la asociación de la grabación con el muelle. Cuatro de las cinco propuestas agotadas pertenecen a C25 y comparten el desacuerdo sobre ocho metros en T10; la quinta es C09_P09 controlada. Son patrones por caso, no repeticiones independientes que demuestren generalización.', '',
        'Solo nueve errores naturales y tres errores abordados limitan la evidencia de eficacia del sistema completo. El reparador dispone de toda la perspectiva adquirida, mientras el generador recibe el top-3 y sus actualizaciones: no puede atribuirse toda mejora exclusivamente al diagnóstico. La ambigüedad de CONNORS_M015 contribuye a los errores de ubicación. Las métricas RAG describen recuperación de IDs, no corrección semántica. Se mantienen las referencias fijadas y no se ajusta el sistema con estas observaciones de prueba.', '',
        'Los seis errores naturales sin intento son C04_P04, C08_P01, C08_P03, C08_P09, C16_P02 y C29_P08. Las cinco propuestas agotadas consistentes son C25_P03 y C25_P06 naturales, y C09_P09, C25_P06 y C25_P09 controladas. Los fallos iniciales son C25_P09 natural, C04_P05 y C10_P06 controladas. Un mismo ID en condiciones distintas corresponde a respuestas diferentes.', '',
        'Los resultados completos por caso se conservan en [auditor](../consolidado/tablas/13_auditor_por_caso.csv) y [reparación](../consolidado/tablas/14_reparacion_por_caso.csv). Las métricas globales y denominadores están en el [consolidado](../consolidado/RESULTADOS_CONSOLIDADOS.md).', '',
        '## Selección para la memoria y la demostración', '',
        '| Propósito | Ejemplo | Uso |', '| --- | --- | --- |',
        '| Respuesta consistente | Natural C03_P01 | Mostrar una abstención adecuada sin reparar. |',
        '| Corrección completa | Natural C08_P04 | Mostrar original, diagnóstico y una reparación aceptada y consistente. |',
        '| Contingencia | Natural C25_P03 | Mostrar las tres rondas, propuesta consistente y abstención efectiva. |',
        '| Falso negativo | Natural C04_P04 | Analizar las afirmaciones añadidas a una abstención válida. |',
        '| Error nuevo y residual | Controlada C08_P01 / natural C08_P10 | Comparar qué detalle apareció al reparar y cuál ya existía. |',
        '| Clasificación | Controlada C13_P01 | Separar detección binaria de categoría. |',
        '| Validación fallida | Natural C25_P09 | Mostrar salida pendiente, distinta de contingencia. |', '',
        'Los diez ejemplos completos siguientes incluyen otros dos contrastes: reparación temporal correcta y propuesta bien reparada rechazada por el auditor.', '',
        'Para mostrar una traza guardada desde consola, sin usar la API:', '', '```bash',
        'python -m Herramientas.analizar_casos --tipo natural --pregunta C03_P01',
        'python -m Herramientas.analizar_casos --tipo natural --pregunta C08_P04',
        'python -m Herramientas.analizar_casos --tipo natural --pregunta C25_P03', '```', '',
        'Estos comandos muestran las trazas guardadas sin realizar nuevas llamadas al modelo. Para iniciar una conversación en vivo con la configuración de la evaluación final, ejecuta `python -m Agentes.conversar --config configuracion_prueba.json`. Esa conversación genera una respuesta nueva, que puede diferir de los ejemplos guardados y no garantiza repetir el agotamiento de los intentos. El modo `--controlada` utiliza únicamente respuestas del conjunto de desarrollo.', '',
        '## Ejemplos completos', '']
    for numero, seleccion in enumerate(CASOS, 1):
        lineas += [ejemplo(datos, seleccion, numero), '']
    lineas += ['## Reproducción y huellas de las fuentes', '',
               'Para regenerar este análisis desde las mismas trazas:', '', '```bash',
               'python -m Herramientas.analizar_casos', '```', '',
               'Antes de exportar se comprueba el congelamiento y se reproducen en memoria las métricas con las fórmulas existentes. Se verifican el encadenamiento de cada intento, el texto final, la salida al jugador y la perspectiva adquirida del reparador. Las huellas siguientes identifican las fuentes consultadas, que no se modifican.', '',
               '| Archivo (relativo a la raíz del proyecto) | SHA-256 |', '| --- | --- |']
    lineas += [f'| {p.relative_to(RAIZ)} | {hashlib.sha256(p.read_bytes()).hexdigest()} |' for p in rutas]
    return '\n'.join(lineas) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tipo', choices=('natural', 'controlada'))
    parser.add_argument('--pregunta', help='ID de uno de los diez ejemplos seleccionados')
    args = parser.parse_args()
    if bool(args.tipo) != bool(args.pregunta):
        parser.error('Usa --tipo y --pregunta juntos, o ninguno para exportar el análisis.')
    seleccion = next((c for c in CASOS if c[:2] == (args.tipo, args.pregunta)), None)
    if args.pregunta and seleccion is None:
        parser.error('Ese ID y condición no pertenecen a los ejemplos seleccionados.')
    validar_experimento(BASE)
    datos, rutas = cargar_datos()
    antes = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in rutas}
    texto = ejemplo(datos, seleccion, CASOS.index(seleccion) + 1) if seleccion else informe(datos, rutas)
    assert antes == {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in rutas}, 'Se alteró una fuente'
    if seleccion:
        print('REPRODUCCIÓN DE TRAZA GUARDADA — SIN LLAMADAS AL MODELO\n')
        print(texto)
    else:
        destino = BASE / 'analisis/ANALISIS_CASOS.md'
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding='utf-8')
        print(json.dumps({'archivo': str(destino), 'ejemplos': len(CASOS),
                          'fuentes_verificadas': len(rutas), 'fuentes_sin_cambios': True}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
