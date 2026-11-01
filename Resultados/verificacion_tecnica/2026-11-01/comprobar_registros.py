"""Verificación local reproducible; no genera respuestas ni escribe ejecuciones.

Ejecutar desde la raíz:
.venv/bin/python Resultados/verificacion_tecnica/2026-11-01/comprobar_registros.py
"""
from collections import Counter
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
import hashlib
import json
import platform
import re
import subprocess
import sys

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ))
from experimento import MEMORIAS, cargar_configuracion, leer_jsonl, sha_archivo
from Agentes.memoria_temporal import construir_perspectiva
from Agentes.generador import preparar_entrada_generador
from Agentes.metricas import caso_de, evidencia_completa
from Agentes.evaluar import comparar
from Agentes.evaluar_reparaciones import cargar_fuentes, resumir
from Agentes.reparar_respuestas import salida_jugador
from ChromaDB.rag import _coleccion, ruta_indice

SALIDA = Path(__file__).resolve().parent
config = cargar_configuracion()
corpus = json.loads(MEMORIAS.read_text())
por_id = {m['memoria_id']: m for m in corpus}
assert len(por_id) == len(corpus) == 68
archivos = sorted(p for p in (RAIZ / 'Resultados/ejecuciones').rglob('*') if p.is_file() and p.suffix in {'.json', '.jsonl'})
antes = {str(p.relative_to(RAIZ)): sha_archivo(p) for p in archivos}
reporte = {
    'fecha_utc': datetime.now(timezone.utc).isoformat(),
    'alcance': 'Verificación local de estructura, integridad y cálculos. Sin API LLM ni evaluación experimental de test.',
    'commit_base': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=RAIZ, text=True).strip(),
    'python': platform.python_version(), 'ejecutable': sys.executable, 'plataforma': platform.platform(),
    'dependencias': {p: version(p) for p in ('anthropic', 'chromadb', 'python-dotenv', 'onnxruntime', 'numpy', 'tokenizers')},
    'pruebas_automatizadas': {}, 'perspectivas': 0, 'consultas_filtro_chroma_real': 0,
    'memorias_indexadas': {}, 'registros': {},
}
dependencias = subprocess.run([sys.executable, '-m', 'pip', 'check'], capture_output=True, text=True)
assert dependencias.returncode == 0, dependencias.stdout + dependencias.stderr
reporte['pip_check'] = {'codigo_salida': dependencias.returncode, 'salida': dependencias.stdout.strip()}
for linea in (RAIZ / 'requirements.txt').read_text().splitlines():
    if linea.strip() and not linea.lstrip().startswith('#'):
        paquete, esperada = linea.strip().split('==')
        assert version(paquete) == esperada, f'Versión distinta de requirements: {paquete}'
fuentes = [RAIZ / 'experimento.py', *sorted((RAIZ / 'Agentes').glob('*.py')),
           *sorted((RAIZ / 'ChromaDB').glob('*.py')), *sorted((RAIZ / 'tests').glob('test_*.py'))]
for archivo in fuentes:
    compile(archivo.read_text(), str(archivo), 'exec')
reporte['archivos_python_compilados_sin_ejecutar'] = len(fuentes)
log = (SALIDA / 'pruebas_automatizadas.log').read_text()
assert 'Código de salida: 0' in log and '\nOK\n' in log
cantidad = int(re.search(r'Ran (\d+) tests', log).group(1))
reporte['pruebas_automatizadas'] = {'comando': '.venv/bin/python -m unittest discover -s tests -v',
    'total': cantidad, 'resultado': 'OK',
    'por_modulo': dict(Counter(re.findall(r'\((test_[^.]+)\.', log))),
    'llamadas_llm': 'Simuladas; SDK real comprobado con envío HTTP sustituido',
    'chroma': 'Incluye una prueba con colección real temporal y embeddings suministrados'}

for npc in ('MJ', 'YURI', 'CONNORS'):
    col = _coleccion(str(ruta_indice(npc)), json.dumps(config, sort_keys=True))
    propias = [m for m in corpus if m['npc_id'] == npc]
    assert col.count() == len(propias)
    datos = col.get(include=['documents', 'metadatas'])
    assert set(datos['ids']) == {m['memoria_id'] for m in propias}
    for ident, documento, metadata in zip(datos['ids'], datos['documents'], datos['metadatas']):
        assert documento == por_id[ident]['contenido']
        assert metadata['npc_id'] == npc and metadata['adquirido_en'] == por_id[ident]['adquirido_en']
    reporte['memorias_indexadas'][npc] = len(propias)
    for momento in range(13):
        perspectiva = construir_perspectiva(npc, momento, corpus)
        seguros = perspectiva['recuerdos_disponibles']
        disponibles = {m['memoria_id'] for m in propias if m['adquirido_en'] <= momento}
        assert {m['memoria_id'] for m in seguros} == disponibles
        assert {m['memoria_id'] for m in perspectiva['memorias_futuras']} == {m['memoria_id'] for m in propias} - disponibles
        for m in seguros:
            assert m['npc_id'] == npc and m['adquirido_en'] <= momento
            assert m['valid_to'] is None or m['valid_to'] <= momento
            assert set(m['actualizaciones_ids']) <= disponibles
            assert all(por_id[i]['adquirido_en'] <= momento for i in m['supersedes'])
        reporte['perspectivas'] += 1
        filtro = {'$and': [{'npc_id': npc}, {'adquirido_en': {'$lte': momento}}]}
        assert set(col.get(where=filtro, include=[])['ids']) == disponibles
        reporte['consultas_filtro_chroma_real'] += 1

for nombre, auxiliar in [('desarrollo_temporal_v3', False), ('desarrollo_auxiliar_v3', True)]:
    base = RAIZ / 'Resultados/ejecuciones' / nombre
    raw = leer_jsonl(base / 'raw/respuestas_rag.jsonl')
    esperadas = 8 if auxiliar else 120
    assert len(raw) == esperadas
    for r in raw:
        reconstruida = preparar_entrada_generador(r['npc'], r['pregunta'],
            [{'memoria_id': i} for i in r['recuerdos_id']], r['momento_narrativo'])
        assert reconstruida == r['contexto_generador'], r['pregunta_id']
        assert [m['memoria_id'] for m in reconstruida['actualizaciones']] == r['actualizaciones_id']
        if not auxiliar:
            assert evidencia_completa(r['recuerdos_id'] + r['actualizaciones_id'],
                                     r['evidencias_referencia_ids']) == r['evidencia_completa_contexto']
    refs = leer_jsonl(base / 'anotadas/respuestas_rag.jsonl')
    assert {r['pregunta_id']: r['respuesta'] for r in refs} == {r['pregunta_id']: r['respuesta'] for r in raw}
    auditor = comparar(refs, leer_jsonl(base / 'auditoria/auditoria_rag.jsonl'))
    guardado = json.loads((base / 'metricas/auditor_natural.json').read_text())
    assert auditor == guardado
    reporte['registros'][nombre] = {'contextos_generador_reconstruidos': len(raw),
        'naturales_sin_cambios_en_anotadas': True, 'metricas_auditor_natural_reproducidas': True}
    if auxiliar:
        continue
    for tipo in ('natural', 'controlada'):
        referencias, reparaciones = cargar_fuentes(base, tipo)
        assert len(referencias) == len(reparaciones) == esperadas
        revisiones = leer_jsonl(base / 'revision_reparacion' / f'respuestas_{tipo}.jsonl')
        calculado = resumir(referencias, reparaciones, revisiones, corpus)
        previo = json.loads((base / 'metricas' / f'reparacion_{tipo}.json').read_text())
        assert all(previo[k] == v for k, v in calculado.items())
        exportadas = leer_jsonl(base / 'salidas_jugador' / f'respuestas_{tipo}.jsonl')
        assert {r['pregunta_id'] for r in reparaciones} == {r['pregunta_id'] for r in exportadas}
        por_salida = {r['pregunta_id']: r for r in exportadas}
        for r in reparaciones:
            assert salida_jugador(r) == {k: por_salida[r['pregunta_id']][k] for k in ('version_politica', 'tipo', 'respuesta')}
        reporte['registros'][nombre][tipo] = {'reparaciones_validadas': len(reparaciones),
            'intentos_validados': sum(len(r['intentos']) for r in reparaciones),
            'revisiones_validadas': len(revisiones), 'salidas_validadas': len(exportadas),
            'estados': dict(Counter(r['estado'] for r in reparaciones)),
            'contingencias': [r['pregunta_id'] for r in exportadas if r['tipo'] == 'abstencion_por_agotamiento'],
            'metricas_reparacion_reproducidas': True}
        if tipo == 'controlada':
            audit = comparar(referencias, leer_jsonl(base / 'auditoria/auditoria_auditor.jsonl'), evaluar_abstencion=False)
            assert audit == json.loads((base / 'metricas/auditor_controlada.json').read_text())
            reporte['registros'][nombre][tipo]['metricas_auditor_reproducidas'] = True

# Se comprueban los IDs y la separación, sin ejecutar preguntas reservadas.
desarrollo = leer_jsonl(RAIZ / 'Casos_y_Preguntas/entradas_generador_desarrollo.jsonl')
prueba = leer_jsonl(RAIZ / 'Casos_y_Preguntas/entradas_generador_prueba.jsonl')
assert len(desarrollo) == 120 and len(prueba) == 180
assert not {caso_de(p) for p in desarrollo} & {caso_de(p) for p in prueba}
assert not {p['pregunta_id'] for p in desarrollo} & {p['pregunta_id'] for p in prueba}
reporte['separacion_dataset'] = {'preguntas_desarrollo': 120, 'preguntas_prueba': 180,
    'casos_desarrollo': len({caso_de(p) for p in desarrollo}), 'casos_prueba': len({caso_de(p) for p in prueba}),
    'solapamiento_ids_y_casos': False, 'preguntas_test_ejecutadas': 0}

assert antes == {str(p.relative_to(RAIZ)): sha_archivo(p) for p in archivos}
reporte['archivos_historicos_comprobados_sin_modificar'] = len(archivos)
reporte['huellas_fuentes'] = {str(p.relative_to(RAIZ)): sha_archivo(p) for p in
    [RAIZ / 'experimento.py', RAIZ / 'requirements.txt', RAIZ / 'configuracion.json', MEMORIAS,
     *sorted((RAIZ / 'Agentes').glob('*.py')), *sorted((RAIZ / 'ChromaDB').glob('*.py')),
     *sorted((RAIZ / 'tests').glob('test_*.py'))]}
reporte['limites_reintentos'] = {'rondas_reparacion': 3,
    'reintentos_adicionales_formato_auditor': config['llm']['reintentos_formato_auditor'],
    'reintentos_adicionales_formato_reparador': 2,
    'diferencia': 'Un reintento de formato no equivale a una ronda completa de reparación y reauditoría'}
reporte['pendiente'] = ['Aplicación conversacional integrada',
    'Nueva comprobación completa con llamadas reales tras integrar el prototipo',
    'Congelamiento del protocolo y configuración antes de evaluar test']
reporte['resultado'] = 'APROBADO para el alcance local descrito'
(SALIDA / 'informe.json').write_text(json.dumps(reporte, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({k: reporte[k] for k in ('resultado', 'perspectivas', 'consultas_filtro_chroma_real', 'memorias_indexadas', 'registros', 'archivos_historicos_comprobados_sin_modificar')}, ensure_ascii=False, indent=2))
