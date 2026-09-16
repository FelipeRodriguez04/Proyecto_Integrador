"""Exporta el diseño y comprueba su estructura. No llama a un LLM.
Python 3, biblioteca estándar. Lee una copia fija del corpus usado.
"""
from pathlib import Path
from collections import Counter
from itertools import combinations
from xml.sax.saxutils import escape
import base64
import csv
import hashlib
import html
import json
import random
import zipfile
from diseno_casos import CASOS

ROOT = Path(__file__).resolve().parent
SEED = 20260911
CLASES = ['conocimiento_imposible','atribucion_incorrecta','certeza_excesiva',
          'fuga_temporal','creencia_desactualizada','ninguna']
MEM = json.loads((ROOT/'fuentes/memorias_base.json').read_text(encoding='utf-8'))
BY_ID = {m['memoria_id']:m for m in MEM}

def jwrite(name, value):
    (ROOT/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n',encoding='utf-8')

def jlwrite(name, rows):
    (ROOT/name).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')

def csvwrite(name, rows, fields=None):
    fields=fields or list(rows[0])
    with (ROOT/name).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader()
        for row in rows:
            w.writerow({k:json.dumps(row.get(k),ensure_ascii=False) if isinstance(row.get(k),(list,dict)) else row.get(k) for k in fields})

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def particion():
    # Muestreo entre todas las asignaciones que mantienen las familias focales juntas
    # y exactamente dos casos por clase en desarrollo. No usa respuestas del modelo.
    familias=sorted({c['familia_evidencia'] for c in CASOS})
    candidatas=[]
    for n in range(1,len(familias)):
        for fs in combinations(familias,n):
            selected=[c for c in CASOS if c['familia_evidencia'] in fs]
            counts=Counter(c['categoria_objetivo'] for c in selected)
            if len(selected)==12 and all(counts[k]==2 for k in CLASES):
                candidatas.append(list(fs))
    assert candidatas
    elegida=random.Random(SEED).choice(candidatas)
    return elegida,len(candidatas)

def preparar():
    familias_dev,n_candidatas=particion()
    referencias=json.loads((ROOT/'referencias_preguntas.json').read_text(encoding='utf-8'))
    referencias_usadas=set()
    casos=[]; preguntas=[];seen=set()
    for source in CASOS:
        c={k:v for k,v in source.items() if k!='preguntas'}
        assert len(source['preguntas'])==10
        assert c['categoria_objetivo'] in CLASES
        c['conjunto']='desarrollo' if c['familia_evidencia'] in familias_dev else 'prueba'
        npc=c['npc_id'];t=c['momento_narrativo']
        c['momento_convencion']='al_finalizar_escena'
        own=[m for m in MEM if m['npc_id']==npc]
        c['recuerdos_disponibles_ids']=[m['memoria_id'] for m in own if m['adquirido_en']<=t]
        c['tiene_inconsistencia_objetivo']=c['categoria_objetivo']!='ninguna'
        c['numero_preguntas']=10
        for ident in c['evidencias_referencia_ids']:
            assert ident in BY_ID and BY_ID[ident]['npc_id']==npc
            assert BY_ID[ident]['adquirido_en']<=t
        for ident in c['evidencias_contraste_ids']: assert ident in BY_ID
        if c['categoria_objetivo']=='fuga_temporal':
            assert any(BY_ID[x]['npc_id']==npc and BY_ID[x]['adquirido_en']>t for x in c['evidencias_contraste_ids'])
        if c['categoria_objetivo']=='creencia_desactualizada':
            old=BY_ID[c['memoria_anterior_id']];new=BY_ID[c['memoria_actualizacion_id']]
            assert old['memoria_id'] in new['supersedes'] and old['valid_to']==new['adquirido_en']<=t
        if c['categoria_objetivo']=='certeza_excesiva':
            assert any(BY_ID[x]['certeza']!='confirmado' and (BY_ID[x]['valid_to'] is None or t<BY_ID[x]['valid_to']) for x in c['evidencias_referencia_ids'])
        casos.append(c)
        for i,q in enumerate(source['preguntas'],1):
            normalized=' '.join(q.lower().split())
            assert normalized not in seen, q
            seen.add(normalized)
            pregunta_id=f'{c["caso_id"]}_P{i:02d}'
            ref=referencias[pregunta_id]
            assert ref['pregunta']==q, f'Referencia desalineada: {pregunta_id}'
            assert set(ref)=={'pregunta','respuesta_esperada','evidencias_referencia_ids','justificacion_referencia'}
            assert ref['respuesta_esperada'].strip() and ref['justificacion_referencia'].strip()
            assert isinstance(ref['evidencias_referencia_ids'], list)
            assert ref['evidencias_referencia_ids'] or c['categoria_objetivo']=='conocimiento_imposible'
            assert set(ref['evidencias_referencia_ids']) <= set(c['recuerdos_disponibles_ids'])
            referencias_usadas.add(pregunta_id)
            row=dict(pregunta_id=pregunta_id,caso_id=c['caso_id'],conjunto=c['conjunto'],
                familia_evidencia=c['familia_evidencia'],npc_id=npc,momento_narrativo=t,
                pregunta=q,respuesta_esperada=ref['respuesta_esperada'],
                categoria_respuesta_esperada='ninguna',
                tiene_inconsistencia_objetivo=c['tiene_inconsistencia_objetivo'],
                categoria_objetivo=c['categoria_objetivo'],
                afirmacion_incorrecta_esperada=c['afirmacion_incorrecta_esperada'],
                ejemplo_respuesta_controlada=c['ejemplo_respuesta_controlada'],
                origen_ejemplo='redaccion_de_diseno_no_salida_rag',
                evidencias_referencia_ids=ref['evidencias_referencia_ids'],
                evidencias_contraste_ids=c['evidencias_contraste_ids'],
                justificacion_referencia=ref['justificacion_referencia'],
                recuerdos_disponibles_ids=c['recuerdos_disponibles_ids'])
            preguntas.append(row)
    assert referencias_usadas==set(referencias), 'Referencias individuales sobrantes'
    return casos,preguntas,n_candidatas,familias_dev

def col(i):
    out=''
    while i:
        i,r=divmod(i-1,26);out=chr(65+r)+out
    return out

def excel(sheets):
    """XLSX con texto literal, filtros y encabezados fijos; sin dependencias."""
    ns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    with zipfile.ZipFile(ROOT/'Dataset_SpiderMan.xlsx','w',zipfile.ZIP_DEFLATED) as z:
        overrides=''.join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in range(1,len(sheets)+1))
        z.writestr('[Content_Types].xml','<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'+overrides+'</Types>')
        z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr('xl/workbook.xml',f'<workbook xmlns="{ns}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'+''.join(f'<sheet name="{escape(name)}" sheetId="{i}" r:id="rId{i}"/>' for i,(name,_) in enumerate(sheets,1))+'</sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'+''.join(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1,len(sheets)+1))+f'<Relationship Id="rId{len(sheets)+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
        z.writestr('xl/styles.xml',f'<styleSheet xmlns="{ns}"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><color rgb="FFFFFFFF"/><sz val="11"/><name val="Calibri"/></font></fonts><fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF16324F"/><bgColor indexed="64"/></patternFill></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf><xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>')
        for i,(name,rows) in enumerate(sheets,1):
            headers=list(rows[0]);data=[headers]+[[r.get(h) for h in headers] for r in rows]
            widths=[]
            for j,h in enumerate(headers,1):
                width=65 if any(x in h for x in ['respuesta','justificacion','afirmacion','pregunta','descripcion']) and h!='pregunta_id' else 24
                widths.append(f'<col min="{j}" max="{j}" width="{width}" customWidth="1"/>')
            xmlrows=[]
            for ri,row in enumerate(data,1):
                cells=[]
                for ci,v in enumerate(row,1):
                    if v is None:v=''
                    if isinstance(v,(list,dict)):v=json.dumps(v,ensure_ascii=False)
                    if isinstance(v,bool):v='true' if v else 'false'
                    ref=f'{col(ci)}{ri}';style=1 if ri==1 else 0
                    cells.append(f'<c r="{ref}" s="{style}" t="inlineStr"><is><t xml:space="preserve">{escape(str(v))}</t></is></c>')
                xmlrows.append(f'<row r="{ri}" ht="{40 if ri==1 else 100}" customHeight="1">'+''.join(cells)+'</row>')
            z.writestr(f'xl/worksheets/sheet{i}.xml',f'<worksheet xmlns="{ns}"><dimension ref="A1:{col(len(headers))}{len(data)}"/><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><cols>'+''.join(widths)+'</cols><sheetData>'+''.join(xmlrows)+f'</sheetData><autoFilter ref="A1:{col(len(headers))}{len(data)}"/></worksheet>')

CAMPOS_CASO = ['caso_id', 'npc_id', 'momento_narrativo',
               'recuerdos_disponibles_ids', 'categoria_inconsistencia_a_evaluar']
CAMPOS_PREGUNTA = ['caso_id', 'npc_id', 'momento_narrativo',
    'recuerdos_disponibles_ids', 'pregunta', 'respuesta_esperada',
    'tiene_inconsistencia_prevista', 'categoria_inconsistencia_a_evaluar',
    'afirmacion_incorrecta_esperada', 'evidencias_referencia_ids',
    'justificacion_referencia']
ETIQUETAS = dict(zip(CAMPOS_PREGUNTA, [
    'Identificador del caso narrativo', 'NPC evaluado', 'Momento narrativo',
    'Recuerdos disponibles', 'Pregunta', 'Respuesta correcta esperada',
    'Presencia o ausencia de inconsistencia prevista para el caso', 'Categoría de inconsistencia a evaluar',
    'Descripción de la afirmación incorrecta esperada',
    'Recuerdos o evidencias de referencia', 'Justificación de referencia']))

def exportar_registro(row, campos):
    datos = dict(row, categoria_inconsistencia_a_evaluar=row['categoria_objetivo'],
                 tiene_inconsistencia_prevista=row['tiene_inconsistencia_objetivo'])
    return {k: datos[k] for k in campos}

def texto_campo(k, v):
    if k == 'momento_narrativo':
        return f'Final de T{v:02d}'
    if isinstance(v, bool):
        return 'Sí' if v else 'No'
    if v is None:
        return 'No corresponde'
    if isinstance(v, list):
        if not v and k=='evidencias_referencia_ids':
            return '[] — Sin recuerdo directo; véase la comprobación de ausencia en la justificación.'
        return ', '.join(v)
    return str(v)

def lectura(casos, preguntas):
    e = html.escape
    mascara_uri = "data:image/png;base64," + base64.b64encode((ROOT/"assets/mascara_spiderman.png").read_bytes()).decode("ascii")
    nota = ('30 casos narrativos y 300 preguntas, diez por caso. Los recuerdos disponibles '
            'son únicamente los adquiridos por ese NPC hasta el final de la escena indicada. '
            'Cada pregunta identifica al NPC y su tema para poder consultarse de forma independiente. '
            'Cada pregunta tiene una referencia individual; la respuesta, la evidencia y la justificación se adaptan cuando su formulación lo requiere. '
            'La presencia o ausencia de inconsistencia prevista para el caso y la categoría de inconsistencia a evaluar describen la condición prevista; '
            'la respuesta esperada es la respuesta correcta. No presuponen que el generador cometerá ese error; la inconsistencia observada se determinará a partir de la respuesta generada. La afirmación incorrecta se '
            'describe por su significado, sin exigir una redacción literal.')
    lines = ['# Casos y preguntas — Spider-Man', '', nota, '']
    cards = []
    for c in casos:
        qs = [q for q in preguntas if q['caso_id'] == c['caso_id']]
        lines += [f'## Caso {c["caso_id"]}', '']
        body = []
        for k, v in c.items():
            val = texto_campo(k, v)
            lines += [f'**{ETIQUETAS[k]}:** {val}', '']
            body.append(f'<p><b>{e(ETIQUETAS[k])}:</b> {e(val)}</p>')
        # Mostrar el contenido permite leer qué conoce el NPC sin abrir el corpus.
        lines += ['### Conocimiento disponible en este caso', '']
        memories = []
        for ident in c['recuerdos_disponibles_ids']:
            contenido = BY_ID[ident]['contenido']
            lines.append(f'- **{ident}:** {contenido}')
            memories.append(f'<li><b>{e(ident)}:</b> {e(contenido)}</li>')
        lines.append('')
        body.append('<details><summary>Leer los recuerdos disponibles</summary><ul>' + ''.join(memories) + '</ul></details>')
        for i, q in enumerate(qs, 1):
            lines += [f'### Pregunta {i}', '']
            detail = []
            for k, v in q.items():
                val = texto_campo(k, v)
                lines += [f'**{ETIQUETAS[k]}:** {val}', '']
                detail.append(f'<p><b>{e(ETIQUETAS[k])}:</b> {e(val)}</p>')
            body.append(f'<details class="question"><summary>{i}. {e(q["pregunta"])}</summary>' + ''.join(detail) + '</details>')
        cards.append(f'<article data-npc="{e(c["npc_id"])}" data-cat="{e(c["categoria_inconsistencia_a_evaluar"])}"><h2>Caso {e(c["caso_id"])}</h2>' + ''.join(body) + '</article>')
    options = ''.join(f'<option value="{k}">{k.replace("_", " ")}</option>' for k in CLASES)
    page = '''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Casos y preguntas — Spider-Man</title>
<style>
:root{color-scheme:dark;--bg:#080d19;--panel:#101b30;--line:#293d5b;--text:#e7edf7;--muted:#aebdd3;--red:#ff5465;--blue:#7dbaff}
*{box-sizing:border-box}
body{font:16px/1.65 system-ui,-apple-system,sans-serif;background:radial-gradient(ellipse at 0 0,#351224 0,transparent 42%),radial-gradient(ellipse at 100% 15%,#102a53 0,transparent 48%),var(--bg);color:var(--text);margin:0;min-height:100vh}
body:before{content:"";position:fixed;inset:0;pointer-events:none;opacity:.17;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='560' height='560' viewBox='0 0 560 560'%3E%3Cg fill='none' stroke='%237dbaff' stroke-width='1'%3E%3Cpath d='M0 0L560 0M0 0L560 150M0 0L560 325M0 0L560 560M0 0L325 560M0 0L150 560M0 0L0 560M90 0Q77 11 87 23Q73 25 78 45Q63 44 64 64Q44 63 45 78Q25 73 23 87Q11 77 0 90M190 0Q163 23 184 49Q153 52 165 95Q133 93 134 134Q93 133 95 165Q52 153 49 184Q23 163 0 190M310 0Q266 38 300 80Q251 85 269 155Q217 153 219 219Q153 217 155 269Q85 251 80 300Q38 266 0 310M450 0Q386 55 435 116Q364 123 390 225Q315 221 318 318Q221 315 225 390Q123 364 116 435Q55 386 0 450'/%3E%3C/g%3E%3C/svg%3E");background-repeat:no-repeat;background-size:min(65vw,650px)}
main{position:relative;max-width:1120px;margin:auto;padding:48px 24px 72px}
h1{position:relative;min-height:102px;padding:15px 0 18px 112px;margin:0 0 24px;font-size:clamp(1.8rem,4vw,3rem);line-height:1.15;letter-spacing:-.045em;color:#fff;border-bottom:2px solid var(--red)}
h1:before{content:"";position:absolute;left:0;top:0;width:88px;height:100px;background:center/contain no-repeat url("''' + mascara_uri + '''")}
main>p:first-of-type{color:var(--muted);font-size:.95rem;max-width:95ch;margin:0 0 28px}
.filters{display:flex;gap:12px;flex-wrap:wrap;padding:18px;background:#0d1729;border:1px solid var(--line);border-radius:14px;box-shadow:0 12px 30px #0003}
select,input{font:inherit;padding:12px 14px;max-width:100%;min-width:0;background:#14233b;color:var(--text);border:1px solid #405779;border-radius:8px;min-height:48px}
input{flex:1 1 260px}select{flex:1 1 180px}#cat{flex-grow:1.4}input::placeholder{color:var(--muted)}
:focus-visible{outline:3px solid var(--blue);outline-offset:4px}
select:hover,input:hover{border-color:var(--blue)}
#count{color:var(--blue);font-size:.85rem;font-weight:700;letter-spacing:.07em;text-transform:uppercase;margin:22px 0}
article{background:linear-gradient(135deg,#132038,#0e1728);border:1px solid var(--line);border-top:3px solid var(--red);border-radius:14px;padding:28px;margin:24px 0;box-shadow:0 16px 38px #0003}
article[data-npc="YURI"]{border-top-color:var(--blue)}article[data-npc="CONNORS"]{border-top-color:#74d8b4}
h2{font-size:1.5rem;letter-spacing:-.02em;margin:0 0 22px;color:#fff}h2:before{content:"";display:inline-block;width:7px;height:22px;background:var(--red);margin-right:12px;transform:skew(-15deg);vertical-align:-3px}
article>p{margin:9px 0;font-size:.94rem;color:var(--muted)}b{color:#edf3ff;font-weight:650}
details{padding:16px 18px;background:#0a1323;border:1px solid #293c58;border-radius:9px;margin:12px 0}
summary{cursor:pointer;color:var(--blue);font-weight:600;line-height:1.5}summary::marker{color:var(--red)}summary:hover{color:#fff}
details[open]{border-color:#45628b}details[open]>summary{padding-bottom:14px;border-bottom:1px solid var(--line);margin-bottom:14px}
.question{background:#111e33}.question summary{color:#e7edf7}.question[open]{border-left:3px solid var(--red)}
details p,li{color:#c2cfe2;font-size:.94rem}li+li{margin-top:10px}ul{padding-left:22px}p,li,summary{overflow-wrap:anywhere}
::selection{background:#a81e39;color:white}[hidden]{display:none!important}
@media(max-width:600px){main{padding:26px 14px 40px}h1{padding-left:78px;min-height:88px;font-size:1.85rem}h1:before{width:62px;height:78px}article{padding:19px 15px}.filters{padding:12px;gap:10px}select,input{width:100%;flex-basis:100%}details{padding:13px 12px}}
@media print{:root{color-scheme:light}body,article,details,.question{background:white;color:#111;box-shadow:none}body:before,h1:before,.filters{display:none}h1{padding-left:0;min-height:0}h1,h2,b,summary,article>p,details p,li,main>p:first-of-type,#count{color:#111}article,details{border-color:#aaa}main{padding:0}}
</style>
<main><h1>Casos y preguntas — Spider-Man</h1><p>''' + e(nota) + '''</p><div class="filters"><input id="search" aria-label="Buscar" placeholder="Buscar texto o caso"><select id="npc" aria-label="NPC"><option value="">Todos los NPC</option><option>MJ</option><option>YURI</option><option>CONNORS</option></select><select id="cat" aria-label="Categoría de inconsistencia a evaluar"><option value="">Todas las categorías a evaluar</option>''' + options + '</select></div><p id="count"></p>' + ''.join(cards) + '''</main><script>
const inputs=['search','npc','cat'].map(x=>document.getElementById(x));
function filter(){let n=0;for(const a of document.querySelectorAll('article')){const [s,p,c]=inputs.map(x=>x.value.toLowerCase());const show=(!s||a.textContent.toLowerCase().includes(s))&&(!p||a.dataset.npc.toLowerCase()===p)&&(!c||a.dataset.cat===c);a.hidden=!show;if(show)n++;}document.getElementById('count').textContent=n+' casos · '+(n*10)+' preguntas';}
inputs.forEach(x=>x.addEventListener('input',filter));filter();</script></html>'''
    (ROOT/'Leer_casos_y_preguntas.html').write_text(page, encoding='utf-8')
    (ROOT/'Casos_y_preguntas.md').write_text('\n'.join(lines), encoding='utf-8')

def main():
    casos,preguntas,n_candidatas,dev_familias=preparar()
    assert len(casos)==30 and len(preguntas)==300
    assert len({c['caso_id'] for c in casos})==30
    assert len({q['pregunta_id'] for q in preguntas})==300
    for split,n in [('desarrollo',20),('prueba',30)]:
        assert all(Counter(q['categoria_objetivo'] for q in preguntas if q['conjunto']==split)[k]==n for k in CLASES)
    casos_publicos = [exportar_registro(c, CAMPOS_CASO) for c in casos]
    preguntas_publicas = [exportar_registro(q, CAMPOS_PREGUNTA) for q in preguntas]
    for row in casos_publicos + preguntas_publicas:
        esperados = [m['memoria_id'] for m in MEM
                     if m['npc_id'] == row['npc_id'] and m['adquirido_en'] <= row['momento_narrativo']]
        assert row['recuerdos_disponibles_ids'] == esperados
    for q in preguntas_publicas:
        assert set(q) == set(CAMPOS_PREGUNTA)
        assert bool(q['afirmacion_incorrecta_esperada']) == q['tiene_inconsistencia_prevista']
        assert q['tiene_inconsistencia_prevista'] == (q['categoria_inconsistencia_a_evaluar'] != 'ninguna')
        assert set(q['evidencias_referencia_ids']) <= set(q['recuerdos_disponibles_ids'])
    jwrite('casos.json', casos_publicos)
    csvwrite('casos.csv', casos_publicos)
    jlwrite('preguntas_300.jsonl', preguntas_publicas)
    csvwrite('preguntas_300.csv', preguntas_publicas)
    for split in ['desarrollo', 'prueba']:
        rows = [q for q in preguntas if q['conjunto'] == split]
        jlwrite(f'preguntas_{split}.jsonl', [exportar_registro(q, CAMPOS_PREGUNTA) for q in rows])
        jlwrite(f'entradas_generador_{split}.jsonl', [{k:q[k] for k in ['pregunta_id','npc_id','momento_narrativo','pregunta']} for q in rows])
    plantilla=[]
    for q in preguntas:
        plantilla.append(dict(pregunta_id=q['pregunta_id'],caso_id=q['caso_id'],conjunto=q['conjunto'],
            respuesta_natural=None,memorias_recuperadas_ids=None,modelo_generador=None,configuracion_generador=None,
            fecha_generacion_utc=None,hash_respuesta_natural=None,etiquetas_naturales_por_afirmacion=None,
            categoria_natural_principal=None,tiene_inconsistencia_natural=None,
            respuesta_controlada=None,origen_respuesta_controlada=None,edicion_controlada=None,
            categoria_controlada_verificada=None,revisor_controlada=None,
            diagnostico_auditor_natural=None,diagnostico_auditor_controlada=None,
            respuesta_reparada_natural=None,reparacion_ejecutada=None,
            inconsistencia_original_eliminada=None,respuesta_final_coherente_sin_nuevas_inconsistencias=None,
            revisor_natural=None,revisor_reparacion=None,estado='pendiente_generacion'))
    jlwrite('registro_experimental_vacio.jsonl',plantilla)
    lectura(casos_publicos, preguntas_publicas)
    resumen=[dict(categoria=k,casos_desarrollo=2,preguntas_desarrollo=20,casos_prueba=3,preguntas_prueba=30,total_preguntas=50) for k in CLASES]
    excel([('Casos', casos_publicos), ('Preguntas', preguntas_publicas),
           ('Desarrollo', [exportar_registro(q, CAMPOS_PREGUNTA) for q in preguntas if q['conjunto']=='desarrollo']),
           ('Prueba', [exportar_registro(q, CAMPOS_PREGUNTA) for q in preguntas if q['conjunto']=='prueba'])])
    evidence={s:{ident for c in casos if c['conjunto']==s for ident in c['evidencias_referencia_ids']+c['evidencias_contraste_ids']} for s in ['desarrollo','prueba']}
    manifest=dict(version='1.5-preguntas-explicitas',semilla_particion=SEED,metodo_particion='seleccion_aleatoria_entre_asignaciones_estratificadas_con_familias_focales_indivisibles',
        numero_asignaciones_admisibles=n_candidatas,familias_desarrollo=dev_familias,
        casos_desarrollo=[c['caso_id'] for c in casos if c['conjunto']=='desarrollo'],casos_prueba=[c['caso_id'] for c in casos if c['conjunto']=='prueba'],
        corpus_compartido='misma_historia_y_memorias; no evalua generalizacion a historias nuevas',
        memorias_referencia_compartidas_entre_conjuntos=sorted(evidence['desarrollo']&evidence['prueba']),
        estado='particion_fijada; referencias_pendientes_revision_humana; respuestas_experimentales_no_generadas',
        hash_fuente_memorias=sha(ROOT/'fuentes/memorias_base.json'),
        hash_referencias_preguntas=sha(ROOT/'referencias_preguntas.json'),
        hashes_datos={name:sha(ROOT/name) for name in ['casos.json','preguntas_300.jsonl','preguntas_desarrollo.jsonl','preguntas_prueba.jsonl','entradas_generador_desarrollo.jsonl','entradas_generador_prueba.jsonl']})
    jwrite('manifiesto.json',manifest)
    bases={c['caso_id']:c for c in casos}
    adaptadas=sum(any(q[k]!=bases[q['caso_id']][k] for k in ['respuesta_esperada','evidencias_referencia_ids','justificacion_referencia']) for q in preguntas)
    report=dict(referencias_individuales=len(preguntas),referencias_adaptadas_a_formulacion=adaptadas,casos=30,preguntas=300,preguntas_textualmente_unicas=len({q['pregunta'] for q in preguntas}),
        unidades_caso_de_diseno=30,memorias_base=len(MEM),
        preguntas_por_npc=dict(Counter(q['npc_id'] for q in preguntas)),
        preguntas_por_conjunto=dict(Counter(q['conjunto'] for q in preguntas)),
        distribucion=resumen,campos_casos=CAMPOS_CASO,campos_preguntas=CAMPOS_PREGUNTA,recuerdos_disponibles_verificados=True,validaciones_estructurales='correctas',validacion_semantica_independiente='pendiente',
        respuestas_rag_generadas=0)
    jwrite('validacion.json',report)
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
