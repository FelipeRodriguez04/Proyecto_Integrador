"""Tablas y figuras del conjunto final; no modifica datos ni ejecuta modelos.

Los gráficos requieren matplotlib en un entorno de
reportes separado. La comprobación experimental usa el .venv original.
"""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import importlib.util
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import sys
import venv

RAIZ = Path(__file__).resolve().parents[1]
CATEGORIAS = ('fuga_temporal', 'creencia_desactualizada', 'atribucion_incorrecta',
              'certeza_excesiva', 'conocimiento_imposible', 'ninguna')
NOMBRES = ('Fuga temporal', 'Creencia desactualizada', 'Atribución incorrecta',
           'Certeza excesiva', 'Conocimiento imposible', 'Sin inconsistencia')
TIPOS = ('natural', 'controlada')
ETIQUETAS = {'natural': 'Naturales', 'controlada': 'Controladas'}


def ejecutar_con_dependencias():
    """Prepara los gráficos sin alterar las dependencias experimentales."""
    if importlib.util.find_spec('matplotlib') is not None:
        return
    entorno = Path.home() / '.cache' / 'tesis-spiderman' / 'reportes'
    python = entorno / 'bin' / 'python'
    if not python.exists():
        print('Preparando el entorno de reportes (solo la primera vez)...', flush=True)
        venv.EnvBuilder(with_pip=True).create(entorno)
    disponible = subprocess.run(
        [str(python), '-c', 'import matplotlib'], capture_output=True,
    )
    if disponible.returncode:
        print('Instalando matplotlib para los reportes...', flush=True)
        subprocess.run(
            [str(python), '-m', 'pip', 'install', 'matplotlib==3.11.2'], check=True,
        )
    resultado = subprocess.run(
        [str(python), '-m', 'Herramientas.consolidar_resultados', *sys.argv[1:]],
        cwd=RAIZ,
    )
    raise SystemExit(resultado.returncode)


def sha(ruta):
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def cargar(ruta):
    return json.loads(Path(ruta).read_text(encoding='utf-8'))


def jsonl(ruta):
    return [json.loads(l) for l in Path(ruta).read_text(encoding='utf-8').splitlines() if l.strip()]


def porcentaje(valor):
    if valor is None:
        return 'No aplica'
    numero = (Decimal(str(valor)) * 100).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
    return str(numero).replace('.', ',') + ' %'


def fraccion(datos):
    if not datos['evaluables']:
        return 'No aplica (0 evaluables)'
    return f"{datos['aciertos']}/{datos['evaluables']} ({porcentaje(datos['tasa'])})"


def validar_experimento(base):
    """Recalcula en memoria con los validadores y fórmulas del entorno congelado."""
    codigo = r'''
import hashlib,json,sys
from pathlib import Path
from Agentes.congelar_experimento import verificar_congelamiento
from Agentes.metricas import resumen_abstencion
from Herramientas.evaluar_con_fallos import comparar_con_fallos
from Herramientas.revision_reparaciones_con_fallos import cargar_fuentes,resumir_con_fallos
from experimento import cargar_configuracion,leer_jsonl
raiz,base=map(Path,sys.argv[1:])
config=cargar_configuracion(raiz/'configuracion_prueba.json')
assert base.resolve()==(raiz/'Resultados/ejecuciones'/config['ejecucion']).resolve()
congelamiento=verificar_congelamiento(config)
resultado={'huella_version':congelamiento['huella_version'],'condiciones':{}}
for tipo,nombre in [('natural','auditoria_rag.jsonl'),('controlada','auditoria_auditor.jsonl')]:
 refs,reps,memorias,_=cargar_fuentes(config,tipo)
 revs=leer_jsonl(base/'revision_reparacion'/f'respuestas_{tipo}.jsonl')
 auds=leer_jsonl(base/'auditoria'/nombre)
 fallos=leer_jsonl(base/'auditoria'/f'fallos_auditoria_{tipo}.jsonl')
 esperado=comparar_con_fallos(refs,auds,fallos,tipo=='natural')
 guardado=json.loads((base/'metricas'/f'auditor_{tipo}_con_fallos.json').read_text())
 assert all(guardado[k]==v for k,v in esperado.items()),f'Métricas del auditor desactualizadas: {tipo}'
 esperado=resumir_con_fallos(refs,reps,revs,memorias,config['conjunto'])
 guardado=json.loads((base/'metricas'/f'reparacion_{tipo}_con_fallos.json').read_text())
 assert all(guardado[k]==v for k,v in esperado.items()),f'Métricas de reparación desactualizadas: {tipo}'
 if tipo=='natural':
  abst=resumen_abstencion([{'evaluacion_abstencion':r.get('evaluacion_abstencion_final'),
    'justificacion_abstencion':r.get('justificacion_abstencion_final')} for r in revs])
  assert guardado['abstencion_final']==abst
 assert hashlib.sha256((base/guardado['archivo_referencia']).read_bytes()).hexdigest()==guardado['huella_referencia']
 assert len(refs)==len(reps)==len(revs)==180
 resultado['condiciones'][tipo]={'referencias':len(refs),'revisiones':len(revs),'metricas_reproducidas_en_memoria':True}
for linea in (base/'referencias_reparacion.sha256').read_text().splitlines():
 h,p=linea.split('  ',1);p=Path(p)
 if not p.is_absolute():p=raiz/p
 assert hashlib.sha256(p.read_bytes()).hexdigest()==h
print(json.dumps(resultado))
'''
    proceso = subprocess.run([str(RAIZ/'.venv/bin/python'), '-c', codigo, str(RAIZ), str(base)],
                             cwd=RAIZ, capture_output=True, text=True)
    if proceso.returncode:
        raise ValueError('Falló la verificación previa; no se consolidan cifras inconsistentes:\n' + proceso.stderr)
    return json.loads(proceso.stdout)


def leer_fuentes(base):
    datos = {'rag': cargar(base/'metricas/rag.json'), 'raw': jsonl(base/'raw/respuestas_rag.jsonl')}
    rutas = [base/'metricas/rag.json', base/'raw/respuestas_rag.jsonl',
             base/'referencias_originales.sha256', base/'referencias_reparacion.sha256',
             RAIZ/'Documentacion/CONGELAMIENTO_PRUEBA_FINAL_V1.json']
    for tipo in TIPOS:
        referencia = base/('anotadas/respuestas_rag.jsonl' if tipo=='natural' else 'controladas/respuestas_controladas.jsonl')
        aud = base/'metricas'/f'auditor_{tipo}_con_fallos.json'
        rep = base/'metricas'/f'reparacion_{tipo}_con_fallos.json'
        d = {'auditor': cargar(aud), 'reparador': cargar(rep), 'referencias': jsonl(referencia)}
        for campo, carpeta, nombre in (
            ('trazas', 'reparacion', f'respuestas_{tipo}.jsonl'),
            ('revision', 'revision_reparacion', f'respuestas_{tipo}.jsonl'),
            ('salidas', 'salidas_jugador', f'respuestas_{tipo}.jsonl')):
            p = base/carpeta/nombre
            d[campo] = jsonl(p)
            rutas.append(p)
        rutas.extend([referencia, aud, rep])
        for p in (base/'auditoria'/('auditoria_rag.jsonl' if tipo=='natural' else 'auditoria_auditor.jsonl'),
                  base/'auditoria'/f'fallos_auditoria_{tipo}.jsonl'):
            rutas.append(p)
        rutas.extend(base/'metricas'/f'matriz_{nombre}_{tipo}.csv' for nombre in ('binaria','categorias'))
        datos[tipo] = d
    return datos, sorted(set(rutas))


def comprobar_rag_y_salidas(datos):
    raw = datos['raw']
    rag = datos['rag']
    assert len(raw)==rag['preguntas_esperadas']==rag['preguntas_procesadas']==180
    casos = Counter(r['pregunta_id'].rsplit('_P',1)[0] for r in raw)
    assert len(casos)==18 and set(casos.values())=={10}
    detalles = []
    for caso in sorted(casos):
        rs = [r for r in raw if r['pregunta_id'].startswith(caso+'_P')]
        hit, completa = [], []
        for r in rs:
            refs = set(r['evidencias_referencia_ids'])
            h = bool(refs & set(r['recuerdos_id'])) if refs else None
            c = refs <= (set(r['recuerdos_id']) | set(r['actualizaciones_id'])) if refs else None
            assert r['evidence_hit'] is h and r['evidencia_completa_contexto'] is c
            hit.append(h); completa.append(c)
        evaluables = sum(x is not None for x in hit)
        detalles.append({'caso_id':caso, 'evaluables':evaluables, 'no_aplicables':10-evaluables,
                         'hit':sum(x is True for x in hit), 'completa':sum(x is True for x in completa)})
    assert sum(r['hit'] for r in detalles)==rag['aciertos']
    assert sum(r['completa'] for r in detalles)==rag['evidencia_completa_contexto']['aciertos']
    assert sum(r['evaluables'] for r in detalles)==rag['evaluables']
    for c in rag['por_caso']:
        r = next(r for r in detalles if r['caso_id']==c['caso_id'])
        assert (c['evaluables'],c['aciertos'],c['sin_evidencia_directa'])==(r['evaluables'],r['completa'],r['no_aplicables'])
    for tipo in TIPOS:
        d=datos[tipo]
        c=d['auditor']['clasificacion_sobre_salidas_validas']
        multicategoria=[[0]*6 for _ in range(6)]
        for fila in c['confusion_categorias']:
            multicategoria[CATEGORIAS.index(fila['referencia'])][CATEGORIAS.index(fila['auditor'])]+=fila['n']
        cm=c['deteccion']['confusion_binaria']
        binaria=[[cm['tn'],cm['fp']],[cm['fn'],cm['tp']]]
        for nombre,esperada in (('binaria',binaria),('categorias',multicategoria)):
            with (datos['base']/'metricas'/f'matriz_{nombre}_{tipo}.csv').open(newline='',encoding='utf-8') as f:
                filas=list(csv.reader(f))
            assert [[int(v) for v in fila[1:]] for fila in filas[1:]]==esperada
            assert sum(map(sum,esperada))==c['total']
        trazas={r['pregunta_id']:r for r in d['trazas']}
        salidas={r['pregunta_id']:r for r in d['salidas']}
        assert len(trazas)==len(salidas)==180 and trazas.keys()==salidas.keys()
        for ident,r in trazas.items():
            s=salidas[ident]
            assert s['estado_ciclo']==r['estado'] and s['caso_id']==r['caso_id']
            assert r['salida_jugador']=={k:s[k] for k in ('version_politica','tipo','respuesta')}
            if r['estado']=='error':assert s['tipo']=='pendiente' and s['respuesta'] is None
            elif r['estado']=='agotada':
                assert s['tipo']=='abstencion_por_agotamiento'
                assert s['respuesta']=='No puedo dar una respuesta fiable a esa pregunta con la información que tengo.'
            else:assert s['respuesta']==r['respuesta_final']
    return detalles


def construir_tablas(datos, rag_casos):
    tablas=[]
    def tabla(ident,titulo,cabecera,filas,nota,descripcion,principal=True):
        tablas.append({'id':ident,'titulo':titulo,'cabecera':cabecera,'filas':filas,
                       'nota':nota,'descripcion':descripcion,'principal':principal})
    a={t:datos[t]['auditor'] for t in TIPOS}
    c={t:a[t]['clasificacion_sobre_salidas_validas'] for t in TIPOS}
    r={t:datos[t]['reparador'] for t in TIPOS}
    filas=[]
    for nombre,funcion in (
        ('Preguntas',lambda t:a[t]['total']),
        ('Casos narrativos',lambda t:len(a[t]['cobertura_por_caso'])),
        ('NPC',lambda t:len({x['npc'] for x in datos[t]['referencias']})),
        ('Respuestas con inconsistencia inicial',lambda t:sum(x['tiene_inconsistencia'] for x in datos[t]['referencias'])),
        ('Auditorías válidas',lambda t:a[t]['cobertura_auditoria']['auditorias_validas']),
        ('Fallos de validación de auditoría',lambda t:a[t]['cobertura_auditoria']['fallos_validacion']),
        ('Cobertura válida del auditor',lambda t:porcentaje(a[t]['cobertura_auditoria']['tasa_valida']))):
        filas.append([nombre,*[funcion(t) for t in TIPOS]])
    tabla('01_composicion_cobertura','Composición y cobertura de la evaluación',
          ['Medida','Naturales','Controladas'],filas,
          'Ambas condiciones usan las mismas 180 preguntas agrupadas en 18 casos de diez preguntas. La cobertura mide salidas válidas, no corrección del diagnóstico.',
          'La evaluación distingue el conjunto original completo de las salidas que cumplen el contrato del auditor. Los fallos conservan sus identificadores y no se convierten en predicciones sin inconsistencia.')
    filas=[]
    for categoria,nombre in zip(CATEGORIAS,NOMBRES):
        fila=[nombre]
        for t in TIPOS:
            total=a[t]['distribucion_referencia_total'].get(categoria,0)
            evaluables=c[t]['distribucion_referencia'].get(categoria,0)
            fila.extend([total,evaluables,total-evaluables])
        filas.append(fila)
    tabla('02_distribucion_referencia','Distribución de las categorías de referencia',
          ['Categoría','Nat. total','Nat. válidas','Nat. fallos','Ctrl. total','Ctrl. válidas','Ctrl. fallos'],filas,
          'Total: referencias originales. Válidas: referencias cuya auditoría produjo una salida válida. Fallos: preguntas sin clasificación válida; no son una séptima categoría.',
          'Las naturales contienen nueve respuestas con inconsistencia y no cubren todas las categorías positivas. Las controladas contienen 30 respuestas por cada una de las seis clases.')
    campos=[('precision','Precisión binaria'),('sensibilidad','Recall binario'),('f1','F1 binario'),
            ('macro_f1','Macro-F1 (seis clases)'),('exactitud_binaria','Exactitud binaria'),
            ('exactitud_categoria','Exactitud de categoría')]
    filas=[[nombre,*[porcentaje(c[t]['deteccion'][campo]) for t in TIPOS]] for campo,nombre in campos]
    filas += [['Exactitud de la línea base siempre ninguna',*[porcentaje(c[t]['baseline_siempre_ninguna']) for t in TIPOS]]]
    tabla('03_auditor_global','Detección y clasificación del auditor',
          ['Métrica','Naturales (n=179)','Controladas (n=178)'],filas,
          'Métricas condicionales a obtener una auditoría válida: 179/180 naturales y 178/180 controladas. Macro-F1 mantiene las seis clases; el cálculo asigna cero a denominadores cero. La precisión, recall y F1 no se dividen directamente entre n.',
          'El auditor obtiene F1 binario de 27,27 % en naturales y 100 % en controladas evaluables. La exactitud de las naturales debe leerse junto a la línea base debido al predominio de respuestas consistentes. El cambio de prevalencia y los errores explícitos de las controladas impiden trasladar ese rendimiento directamente a las naturales.')
    filas=[]
    for t in TIPOS:
        cm=c[t]['deteccion']['confusion_binaria']
        filas.append([ETIQUETAS[t],len(datos[t]['referencias']),c[t]['total'],cm['tp'],cm['fp'],cm['fn'],cm['tn'],len(a[t]['fallos'])])
    tabla('04_confusion_binaria','Conteos de detección binaria',
          ['Condición','Total','Válidas','TP','FP','FN','TN','Fallos'],filas,
          'TP: error detectado; FP: respuesta consistente señalada; FN: error no detectado; TN: respuesta consistente aceptada. TP+FP+FN+TN suma las salidas válidas; al añadir los fallos se recupera el total original.',
          'En naturales se detectan tres de nueve errores, se omiten seis y se generan diez falsas alarmas. En controladas se detectan los 148 errores evaluables y se aceptan las 30 respuestas consistentes; dos preguntas con error quedan sin diagnóstico válido.')
    filas=[]
    for t in TIPOS:
        for categoria,nombre in zip(CATEGORIAS,NOMBRES):
            m=c[t]['deteccion']['por_categoria'][categoria]
            aciertos=sum(x['n'] for x in c[t]['confusion_categorias'] if x['referencia']==x['auditor']==categoria)
            filas.append([ETIQUETAS[t],nombre,m['soporte'],m['predicciones'],aciertos,
                          porcentaje(m['precision']),porcentaje(m['sensibilidad']),porcentaje(m['f1'])])
    tabla('05_auditor_por_categoria','Resultados del auditor por categoría',
          ['Condición','Categoría','Soporte','Predicciones','Aciertos','Precisión','Recall','F1'],filas,
          'Soporte: referencias de esa clase entre las salidas válidas; predicciones: veces que el auditor la asignó. Una clase con soporte cero no permite estimar su detección en esa condición, aunque el programa registre cero en las métricas.',
          'Las siete confusiones de las controladas son certeza excesiva clasificada como fuga temporal y pertenecen a C13. En naturales, la detección binaria de un error de conocimiento imposible como atribución cuenta como TP, pero no como acierto de su categoría.')
    campos=[('respuestas_con_intentos','Respuestas con intentos'),('respuestas_modificadas','Respuestas modificadas')]
    filas=[[nombre,*[r[t][campo] for t in TIPOS]] for campo,nombre in campos]
    filas += [
        ['Errores antes',*[f"{r[t]['errores_antes']['cantidad']}/180 ({porcentaje(r[t]['errores_antes']['tasa'])})" for t in TIPOS]],
        ['Errores en la última propuesta',*[f"{r[t]['errores_despues']['cantidad']}/180 ({porcentaje(r[t]['errores_despues']['tasa'])})" for t in TIPOS]],
        ['Errores originales eliminados',*[fraccion(r[t]['errores_originales_eliminados']) for t in TIPOS]],
        ['Éxito entre errores abordados',*[fraccion(r[t]['reparacion_exitosa']) for t in TIPOS]],
        ['Respuestas con errores residuales',*[len(r[t]['errores_residuales']) for t in TIPOS]],
        ['Respuestas con errores nuevos',*[len(r[t]['errores_nuevos']) for t in TIPOS]],
        ['Intervenciones por falso positivo',*[r[t]['cambios_por_falso_positivo']['cantidad'] for t in TIPOS]],
        ['Finales con error tras falso positivo',*[r[t]['cambios_por_falso_positivo']['finales_con_error'] for t in TIPOS]],
        ['Contenido correcto conservado',*[fraccion(r[t]['contenido_correcto_conservado']) for t in TIPOS]],
        ['Respuesta suficiente',*[fraccion(r[t]['respuesta_suficiente']) for t in TIPOS]],
    ]
    tabla('06_reparacion_global','Efecto del ciclo sobre las propuestas conservadas',
          ['Medida','Naturales','Controladas'],filas,
          'Se evalúa respuesta_final de los 180 registros, incluidos los originales conservados por fallo. Éxito: original con error, al menos un intento, error eliminado y final consistente sin errores nuevos. El denominador de eliminación incluye todos los errores originales. Suficiencia y conservación se evalúan entre respuestas con intentos y no equivalen a ausencia de inconsistencia.',
          'Las propuestas naturales pasan de nueve a siete respuestas con error; seis errores no recibieron intentos por falta de detección. En controladas se eliminan 148 errores originales y aparecen dos nuevos, de modo que quedan cuatro respuestas incorrectas. La corrección de una propuesta no prueba que haya sido aceptada o entregada al jugador.')
    filas=[]
    for t in TIPOS:
        for categoria,nombre in zip(CATEGORIAS[:-1],NOMBRES[:-1]):
            m=r[t]['por_categoria'][categoria]
            filas.append([ETIQUETAS[t],nombre,m['respuestas_originales'],m['casos_narrativos'],m['respuestas_con_intentos'],
                          fraccion(m['reparacion_exitosa']),len(m['errores_residuales']),len(m['errores_nuevos'])])
    tabla('07_reparacion_por_categoria','Reparación por categoría',
          ['Condición','Categoría','Originales','Casos','Con intentos','Éxito','Residuales (origen)','Nuevos (final)'],filas,
          'Originales, casos, intentos, éxito y residuales se agrupan por categoría original. Nuevos se agrupa por categoría final. Un éxito sin errores abordados es no aplicable, no 0 % ni 100 %.',
          'Las dos reparaciones controladas con errores nuevos proceden de atribución incorrecta y terminan con conocimiento imposible. La memoria ambigua sobre el muelle contribuye a esos dos juicios y debe acompañar su interpretación.')
    filas=[]
    estados=[('sin_reparacion','Sin reparación'),('aceptada_por_auditor','Aceptada por el auditor'),('agotada','Agotada'),('error','Error de ejecución')]
    for clave,nombre in estados:
        filas.append([nombre,*[r[t]['auditor']['estados'].get(clave,0) for t in TIPOS]])
    filas.extend([
        ['Aceptadas con error según referencia',*[len(r[t]['auditor']['aceptadas_con_error_segun_referencia']) for t in TIPOS]],
        ['Agotadas consistentes según referencia',*[len(r[t]['auditor']['agotadas_consistentes_segun_referencia']) for t in TIPOS]],
        ['Salidas de contingencia por agotamiento',*[r[t]['abstenciones_contingencia']['cantidad'] for t in TIPOS]],
        ['Salidas pendientes por error',*[len(r[t]['cobertura_ejecucion']['salidas_jugador_pendientes']) for t in TIPOS]],
    ])
    tabla('08_estados_y_salidas','Terminación y salida al jugador',
          ['Estado o situación','Naturales','Controladas'],filas,
          'Los cuatro estados principales suman 180 en cada condición. Las filas posteriores describen subconjuntos y no se suman a esos estados. Agotada entrega abstención fija; error deja salida pendiente sin texto. Los textos entregados no reciben automáticamente la valoración de la última propuesta.',
          'Las cinco propuestas agotadas se consideraron consistentes, pero el jugador recibió la abstención. Tres propuestas aceptadas conservan errores según referencia; esta aceptación no demuestra éxito de reparación.')
    filas=[]
    for n in range(4):filas.append([str(n),*[r[t]['intentos_por_respuesta'].get(str(n),0) for t in TIPOS]])
    filas.append(['Intentos totales',*[sum(n*int(r[t]['intentos_por_respuesta'].get(str(n),0)) for n in range(4)) for t in TIPOS]])
    tabla('09_intentos','Distribución de intentos por respuesta',
          ['Intentos','Naturales','Controladas'],filas,
          'Las cuatro primeras filas cuentan respuestas; la última cuenta rondas de reparación. Los reintentos de formato de una llamada no son rondas adicionales.',
          'Se registraron 18 rondas en naturales y 157 en controladas. Los registros sin intentos incluyen las respuestas no señaladas y los tres fallos iniciales de auditoría.')
    ab=datos['natural']['auditor']['abstencion'];af=datos['natural']['reparador']['abstencion_final']
    filas=[[nombre,ab['conteos'][clave],af['conteos'][clave]] for clave,nombre in (
        ('adecuada','Adecuada'),('innecesaria','Innecesaria'),('respuesta_sin_evidencia','Respuesta sin evidencia'),('no_aplica','No aplica'))]
    filas += [['Valoraciones evaluables',ab['evaluables'],af['evaluables']],
              ['Tasa adecuada',porcentaje(ab['tasa_adecuada']),porcentaje(af['tasa_adecuada'])]]
    tabla('10_abstencion_natural','Valoración de abstención de las respuestas naturales',
          ['Valoración','Original','Última propuesta'],filas,
          '180 referencias en cada etapa. La tasa usa adecuada / (adecuada + innecesaria + respuesta sin evidencia); excluye no aplica. Las abstenciones de contingencia no se evalúan en esta tabla.',
          'En C25_P05, la reparación sustituye una abstención innecesaria por una respuesta que proporciona el alcance de ocho metros conocido por Yuri. La proporción de abstenciones adecuadas pasa de 80/84 a 80/83; este juicio se refiere a los textos, no a la exactitud del auditor.')
    rag=datos['rag'];completa=rag['evidencia_completa_contexto']
    tabla('11_recuperacion','Diagnóstico de recuperación',
          ['Métrica','Aciertos','Evaluables','No aplicables','Tasa'],
          [[rag['metrica'],rag['aciertos'],rag['evaluables'],rag['sin_evidencia_directa'],porcentaje(rag['tasa'])],
           [completa['metrica'],completa['aciertos'],completa['evaluables'],completa['sin_evidencia_directa'],porcentaje(completa['tasa'])]],
          'Mismo conjunto de 180 preguntas naturales: 160 evaluables y 20 sin referencias directas (C03 y C04). Hit@3 considera al menos un ID pertinente en el top-3; evidencia completa exige todos los IDs de referencia en el contexto, incluidas actualizaciones.',
          'Recuperar al menos una evidencia fue más frecuente que reunir todos los IDs de referencia. Estas métricas no establecen que la respuesta sea consistente ni que el contexto sea semánticamente suficiente.')
    filas=[]
    for t in TIPOS:
        for m in a[t]['cobertura_por_caso']:
            filas.append([ETIQUETAS[t],m['caso_id'],m['total'],m['auditorias_validas'],m['fallos_validacion'],porcentaje(m['tasa_valida'])])
    tabla('12_cobertura_por_caso','Cobertura por caso narrativo',
          ['Condición','Caso','Total','Válidas','Fallos','Cobertura'],filas,
          'Cada caso contiene diez preguntas relacionadas. Los casos con fallo conservan su total de diez, aunque su clasificación use nueve salidas válidas.',
          'El desglose permite localizar los fallos sin tratar las diez variantes de un caso como observaciones narrativas independientes.',False)
    filas=[]
    for t in TIPOS:
        for m in c[t]['por_caso']:
            cm=m['confusion_binaria']
            filas.append([ETIQUETAS[t],m['caso_id'],m['preguntas'],cm['tp'],cm['fp'],cm['fn'],cm['tn'],
                          porcentaje(m['precision']),porcentaje(m['sensibilidad']),porcentaje(m['f1']),porcentaje(m['exactitud_categoria'])])
    tabla('13_auditor_por_caso','Auditor por caso narrativo',
          ['Condición','Caso','Válidas','TP','FP','FN','TN','Precisión','Recall','F1','Exactitud categoría'],filas,
          'Se usan las auditorías válidas de cada caso. Cuando un caso no contiene errores de referencia, F1 puede ser cero por la convención del programa aunque todas las respuestas consistentes se acepten correctamente.',
          'El desglose conserva la unidad narrativa y muestra la concentración de los desacuerdos en pocos casos.',False)
    filas=[]
    for t in TIPOS:
        for m in r[t]['por_caso']:
            trazas=[x for x in datos[t]['trazas'] if x['caso_id']==m['caso_id']]
            filas.append([ETIQUETAS[t],m['caso_id'],m['total'],m['errores_antes'],m['errores_despues'],
                          sum(bool(x['intentos']) for x in trazas),m['abstenciones_contingencia'],
                          sum(x['estado']=='error' for x in trazas)])
    tabla('14_reparacion_por_caso','Propuestas finales por caso narrativo',
          ['Condición','Caso','Total','Errores antes','Errores después','Con intentos','Contingencias','Fallos'],filas,
          'Errores después corresponde a la propuesta conservada, no a la abstención entregada por agotamiento. Los fallos iniciales conservan el original y permanecen en la evaluación.',
          'Los seis errores naturales no abordados siguen en sus respectivos casos. La condición controlada conserva dos errores por fallo y dos errores nuevos en C08.',False)
    filas=[[m['caso_id'],m['evaluables'],m['no_aplicables'],m['hit'],
            porcentaje(m['hit']/m['evaluables']) if m['evaluables'] else 'No aplica',m['completa'],
            porcentaje(m['completa']/m['evaluables']) if m['evaluables'] else 'No aplica'] for m in rag_casos]
    tabla('15_recuperacion_por_caso','Recuperación por caso narrativo',
          ['Caso','Evaluables','No aplicables','Hit@3','Tasa Hit@3','Evidencia completa','Tasa completa'],filas,
          'Conteos contrastados con las respuestas raw y los IDs de referencia. Las referencias vacías se excluyen de ambas tasas.',
          'C03 y C04 no tienen referencias directas y no se convierten en ceros de rendimiento de recuperación.',False)
    filas=[]
    for t in TIPOS:
        for evento,ids in (
            ('Fallo de auditoría inicial',[x['pregunta_id'] for x in a[t]['fallos']]),
            ('Error original sin intento',r[t]['errores_originales_sin_intento']),
            ('Error residual',r[t]['errores_residuales']),
            ('Error nuevo',r[t]['errores_nuevos']),
            ('Aceptada con error',r[t]['auditor']['aceptadas_con_error_segun_referencia']),
            ('Agotada consistente',r[t]['auditor']['agotadas_consistentes_segun_referencia'])):
            for ident in ids:filas.append([ETIQUETAS[t],evento,ident])
    tabla('16_incidencias','Identificadores de resultados relevantes',
          ['Condición','Situación','Pregunta'],filas,
          'Un mismo ID puede aparecer en varias situaciones; las filas no representan preguntas independientes ni se suman como un total de errores.',
          'Este inventario permite comprobar los conteos y seleccionar las trazas del análisis posterior sin modificar las etiquetas.',False)
    return tablas


def exportar_csv(destino,tablas):
    carpeta=destino/'tablas';carpeta.mkdir(parents=True,exist_ok=True)
    for t in tablas:
        with (carpeta/f"{t['id']}.csv").open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f,delimiter=';',lineterminator='\n')
            w.writerow(t['cabecera']);w.writerows(t['filas'])


def graficos(destino,datos):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.ticker import PercentFormatter
    carpeta=destino/'graficos';carpeta.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':12,
                         'axes.labelsize':10,'savefig.facecolor':'white'})
    colores=['#2563EB','#0F766E']
    figuras=[]
    def guardar(fig,nombre,titulo,nota):
        fig.savefig(carpeta/f'{nombre}.png',dpi=300,bbox_inches='tight')
        plt.close(fig)
        figuras.append({'id':nombre,'titulo':titulo,'nota':nota})
    fig,ax=plt.subplots(figsize=(9.6,5.1))
    campos=['precision','sensibilidad','f1','macro_f1'];x=np.arange(4)
    for i,t in enumerate(TIPOS):
        m=datos[t]['auditor']['clasificacion_sobre_salidas_validas']
        valores=[m['deteccion'][k]*100 for k in campos]
        barras=ax.bar(x+(i-.5)*.34,valores,width=.32,color=colores[i],label=f"{ETIQUETAS[t]} (n={m['total']})")
        for b,v in zip(barras,valores):ax.text(b.get_x()+b.get_width()/2,v+1.2,f'{v:.2f}%'.replace('.',','),ha='center',fontsize=9)
    ax.set(xticks=x,xticklabels=['Precisión binaria','Recall binario','F1 binario','Macro-F1 (6 clases)'],ylim=(0,115),
           ylabel='Valor de la métrica',title='Detección y clasificación del auditor')
    ax.yaxis.set_major_formatter(PercentFormatter(100));ax.set_axisbelow(True);ax.grid(axis='y',alpha=.18)
    ax.spines[['top','right']].set_visible(False);ax.legend(loc='upper left',ncol=2,frameon=False,bbox_to_anchor=(0,1.01))
    fig.text(.10,-.015,'Métricas sobre salidas válidas. Cobertura: naturales 179/180; controladas 178/180.',fontsize=9)
    guardar(fig,'01_auditor_comparativo','Detección y clasificación del auditor',
            'Métricas condicionales a una auditoría válida. Macro-F1 conserva las seis clases, incluidas las ausentes en naturales según la convención del evaluador.')
    fig,axes=plt.subplots(1,2,figsize=(9.6,4.7),sharey=True)
    for i,(ax,t) in enumerate(zip(axes,TIPOS)):
        m=datos[t]['reparador'];cuentas=[m['errores_antes']['cantidad'],m['errores_despues']['cantidad']]
        valores=[n/m['total']*100 for n in cuentas]
        ax.bar([0,1],valores,color=['#64748B',colores[i]],width=.58)
        for j,(n,v) in enumerate(zip(cuentas,valores)):
            ax.text(j,v+1.8,f'{n}/{m["total"]}\n{v:.2f}%'.replace('.',','),ha='center',fontsize=10)
        ax.set(xticks=[0,1],xticklabels=['Original','Última propuesta'],ylim=(0,103),title=ETIQUETAS[t])
        ax.yaxis.set_major_formatter(PercentFormatter(100));ax.grid(axis='y',alpha=.18);ax.set_axisbelow(True)
        ax.spines[['top','right']].set_visible(False)
    axes[0].set_ylabel('Respuestas con inconsistencia / total original')
    fig.suptitle('Errores antes y después del ciclo',y=1.01,fontsize=14)
    fig.text(.08,-.035,'Misma escala y n=180 por condición. Se evalúan propuestas conservadas, no abstenciones al jugador.',fontsize=9)
    guardar(fig,'02_errores_antes_despues','Errores en las propuestas antes y después del ciclo',
            'Ambas condiciones usan la misma escala y total de 180, incluidos originales conservados por fallo inicial. El gráfico no evalúa el texto de contingencia entregado al jugador.')
    def matriz(multiclase):
        fig,axes=plt.subplots(1,2,figsize=(12.2,6.0) if multiclase else (10.5,4.6))
        for ax,t in zip(axes,TIPOS):
            c=datos[t]['auditor']['clasificacion_sobre_salidas_validas']
            if multiclase:
                cr=np.zeros((6,6),dtype=int)
                for fila in c['confusion_categorias']:
                    cr[CATEGORIAS.index(fila['referencia']),CATEGORIAS.index(fila['auditor'])]+=fila['n']
                nombres=['Fuga\ntemporal','Creencia\ndesactualizada','Atribución\nincorrecta','Certeza\nexcesiva','Conocimiento\nimposible','Sin\ninconsistencia']
            else:
                cm=c['deteccion']['confusion_binaria']
                cr=np.array([[cm['tn'],cm['fp']],[cm['fn'],cm['tp']]])
                nombres=['Sin\ninconsistencia','Con\ninconsistencia']
            soporte=cr.sum(axis=1)
            porcentajes=np.divide(cr*100,soporte[:,None],out=np.full(cr.shape,np.nan),where=soporte[:,None]!=0)
            cmap=plt.get_cmap('Blues').copy();cmap.set_bad('#E5E7EB')
            im=ax.imshow(np.ma.masked_invalid(porcentajes),cmap=cmap,vmin=0,vmax=100)
            for iy in range(len(soporte)):
                for ix in range(len(soporte)):
                    valor=porcentajes[iy,ix]
                    ax.text(ix,iy,'—' if np.isnan(valor) else str(cr[iy,ix]),ha='center',va='center',
                            color='white' if not np.isnan(valor) and valor>=55 else '#111827',fontsize=10)
            etiquetas_x=['FT','CD','AI','CE','CI','N'] if multiclase else nombres
            ax.set_xticks(range(len(nombres)),etiquetas_x,fontsize=11 if multiclase else 10)
            ax.set_yticks(range(len(nombres)),[f'{n}\n(n={s})' for n,s in zip(nombres,soporte)],fontsize=11 if multiclase else 10)
            ax.set(title=f"{ETIQUETAS[t]} · {c['total']} salidas válidas",xlabel='Predicción del auditor',ylabel='Referencia')
            ax.tick_params(axis='both',length=0)
        fig.subplots_adjust(wspace=.55,right=.88,bottom=.20)
        cax=fig.add_axes([.91,.25,.015,.57]);fig.colorbar(im,cax=cax,label='Porcentaje dentro de cada fila')
        if multiclase:
            fig.text(.05,.085,'FT: fuga temporal · CD: creencia desactualizada · AI: atribución incorrecta',fontsize=10)
            fig.text(.05,.050,'CE: certeza excesiva · CI: conocimiento imposible · N: sin inconsistencia',fontsize=10)
        fig.text(.05,.015,'Celdas: conteos. Color: porcentaje por fila. Gris/—: clase sin soporte; no hay observaciones para esa fila.',fontsize=9)
        return fig
    guardar(matriz(False),'03_confusion_binaria','Matrices de confusión binaria',
            'Filas: referencia; columnas: auditor. Números: conteos. El color representa el porcentaje dentro de cada fila y comparte escala entre condiciones. Los fallos de validación no entran en las matrices.')
    guardar(matriz(True),'04_confusion_categorias','Matrices de confusión de seis clases',
            'Filas: referencia; columnas: auditor. Las filas naturales sin soporte se muestran en gris, sin inferir rendimiento de detección. Las siete confusiones controladas de certeza con fuga pertenecen a C13.')
    return figuras


def markdown(destino,tablas,figuras):
    lineas=['# Resultados consolidados de la evaluación final','',
        'Ejecución: **prueba_final_v1**. Conjunto: **prueba**. Fecha de consolidación: **6 de noviembre de 2026**.','',
        'Este material reúne los resultados finales para su incorporación a la memoria. Las cifras se verificaron con las fuentes y fórmulas existentes, sin regenerar respuestas, cambiar etiquetas ni ejecutar modelos.','',
        '## Alcance y denominadores','',
        '- Conjunto original: 180 preguntas por condición, derivadas de 18 casos de diez preguntas.','- Auditor: métricas de clasificación sobre 179 salidas válidas naturales y 178 controladas; la cobertura y los tres fallos se informan por separado.','- Reparación: valoración de las propuestas conservadas de los 180 IDs en cada condición, incluidos los originales sin intento por fallo inicial.','- Salida al jugador: cinco abstenciones por agotamiento y tres salidas pendientes. Sus textos no heredan la valoración de la propuesta conservada.','- Recuperación: 160 preguntas evaluables; 20 referencias vacías son no aplicables.','- No se calculan intervalos de confianza ni bootstrap. Las variantes de un caso no son observaciones narrativas independientes.','',
        'Las referencias se prepararon con asistencia de IA y revisión del autor. Las etiquetas naturales C08_P06, C30_P07 y C05_P08 fueron corregidas después de consultar auditorías. Las decisiones y huellas conservan ese momento; no se declara una segunda revisión humana independiente o ciega. La ambigüedad de CONNORS_M015 sobre el muelle afecta algunos errores de localización y debe acompañar su interpretación.','',
        '## Tablas principales','']
    def insertar(t,numero):
        lineas.extend([f"### Tabla {numero}. {t['titulo']}",'',t['descripcion'],'',
                       '| '+' | '.join(t['cabecera'])+' |','| '+' | '.join('---' for _ in t['cabecera'])+' |'])
        lineas.extend('| '+' | '.join(str(v).replace('|','/') for v in fila)+' |' for fila in t['filas'])
        lineas.extend(['',f"**Nota.** {t['nota']}",'',f"[Tabla CSV](tablas/{t['id']}.csv)",''])
    for i,t in enumerate([x for x in tablas if x['principal']],1):insertar(t,i)
    lineas+=['## Figuras','']
    for i,f in enumerate(figuras,1):
        lineas += [f"### Figura {i}. {f['titulo']}",'',f"![{f['titulo']}](graficos/{f['id']}.png)",'',
                   f['nota'],'',f"[PNG a 300 dpi](graficos/{f['id']}.png)",'']
    lineas+=['## Desgloses e identificadores','']
    for i,t in enumerate([x for x in tablas if not x['principal']],1):insertar(t,f'A{i}')
    lineas+=['## Archivos y reproducción','',
        '- `tablas/`: CSV en UTF-8 con BOM y separador punto y coma; los porcentajes se muestran con dos decimales. Los JSON fuente conservan la precisión completa.','- `graficos/`: PNG a 300 dpi.','- `manifiesto.json`: huellas de fuentes y productos, verificación y versiones de las herramientas de reporte.','',
        'Desde la raíz del proyecto:','',
        '```bash','python -m Herramientas.consolidar_resultados','```','',
        'Si matplotlib no está disponible, el comando prepara automáticamente un entorno de reportes en `~/.cache/tesis-spiderman/reportes`. La primera ejecución requiere conexión para instalarlo; las siguientes reutilizan ese entorno. No se añaden dependencias al entorno experimental congelado.','',
        'El comando verifica las fuentes con `.venv/bin/python` y solo escribe dentro de `consolidado/`. No llama a la API. Los experimentos y etiquetas permanecen intactos.','',
        'Matrices CSV originales verificadas: [binaria natural](../metricas/matriz_binaria_natural.csv), [binaria controlada](../metricas/matriz_binaria_controlada.csv), [categorías naturales](../metricas/matriz_categorias_natural.csv) y [categorías controladas](../metricas/matriz_categorias_controlada.csv).','',
        'Fuentes: `../metricas/*_con_fallos.json`, `../metricas/rag.json`, archivos de respuestas, auditorías, reparación, revisiones finales y salidas de la misma ejecución. Las huellas exactas se registran en el manifiesto.','']
    (destino/'RESULTADOS_CONSOLIDADOS.md').write_text('\n'.join(lineas),encoding='utf-8')


def comprobar_productos(destino,tablas,figuras):
    for t in tablas:
        with (destino/'tablas'/f"{t['id']}.csv").open(encoding='utf-8-sig',newline='') as f:
            filas=list(csv.reader(f,delimiter=';'))
        assert filas==[t['cabecera'],*[[str(x) for x in fila] for fila in t['filas']]]
    for f in figuras:
        assert (destino/'graficos'/f"{f['id']}.png").stat().st_size>1000


def consolidar(base):
    base=Path(base).resolve();destino=base/'consolidado'
    datos,fuentes=leer_fuentes(base)
    datos['base']=base
    antes={str(p.relative_to(RAIZ)):sha(p) for p in fuentes}
    validacion=validar_experimento(base)
    rag_casos=comprobar_rag_y_salidas(datos)
    tablas=construir_tablas(datos,rag_casos)
    destino.mkdir(parents=True,exist_ok=True)
    exportar_csv(destino,tablas)
    figuras=graficos(destino,datos)
    markdown(destino,tablas,figuras)
    (destino/'requirements_reportes.txt').write_text(
        f"matplotlib=={version('matplotlib')}\n",encoding='utf-8')
    comprobar_productos(destino,tablas,figuras)
    assert antes=={str(p.relative_to(RAIZ)):sha(p) for p in fuentes},'Se alteró una fuente durante la consolidación'
    productos=sorted(p for p in destino.rglob('*') if p.is_file() and p.name!='manifiesto.json')
    manifiesto={'fecha_utc':datetime.now(timezone.utc).isoformat(),'ejecucion':base.name,
                'alcance':'Consolidación de fuentes verificadas; no se ejecutaron modelos ni se cambiaron etiquetas o métricas.',
                'script':str(Path(__file__).relative_to(RAIZ)),'sha256_script':sha(__file__),
                'fuentes_sha256':antes,'validacion_experimental':validacion,
                'versiones_reporte':{'python':sys.version.split()[0],'matplotlib':version('matplotlib')},
                'tablas':len(tablas),'figuras':len(figuras),
                'validaciones':{'metricas_reproducidas_en_memoria':True,'fuentes_sin_cambios':True,
                                'csv_coinciden_con_tablas':True,
                                'rag_contrastado_con_raw':True,'salidas_contrastadas_con_trazas':True},
                'productos_sha256':{str(p.relative_to(destino)):sha(p) for p in productos}}
    (destino/'manifiesto.json').write_text(json.dumps(manifiesto,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'destino':str(destino),'tablas':len(tablas),'figuras':len(figuras),'fuentes_verificadas':len(fuentes),
                      'metricas_y_etiquetas_sin_cambios':True},ensure_ascii=False,indent=2))
    return destino


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ejecucion',type=Path,default=RAIZ/'Resultados/ejecuciones/prueba_final_v1')
    args=parser.parse_args()
    ejecutar_con_dependencias()
    consolidar(args.ejecucion)
