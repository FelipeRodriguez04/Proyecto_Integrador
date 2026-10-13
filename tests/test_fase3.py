import copy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import experimento
from Agentes.auditor import validar_auditoria, auditar_respuesta, PROMPT_AUDITOR
from Agentes.auditar_respuestas import auditar_archivo
from Agentes.metricas import evidencia_completa, resumen_recuperacion, deteccion, intervalos_por_caso, resumen_abstencion
from Agentes.generar_dialogos import recalcular_metricas
from Agentes.evaluar import comparar
from Agentes.preparar_respuestas import preparar


def afirmacion(fragmento, categorias, ids):
    return {'fragmento': fragmento, 'categorias': categorias, 'evidencias_ids': ids,
            'justificación': 'Valoración basada en los recuerdos indicados.'}


def resultado(categoria='ninguna', fragmento=None, afirmaciones=None):
    return {'tiene_inconsistencia': categoria != 'ninguna', 'categoria': categoria,
            'afirmacion_problemática': fragmento, 'justificación': 'Diagnóstico global.',
            'afirmaciones': afirmaciones or []}


class Fase3Tests(unittest.TestCase):
    def setUp(self):
        self.config = experimento.cargar_configuracion()
        self.corpus = json.loads(experimento.MEMORIAS.read_text())

    def test_conserva_varios_errores_y_afirmaciones_correctas(self):
        respuesta = 'El diagnóstico es definitivo. Vi a Beck dar órdenes. La telemetría está incompleta.'
        r = resultado('fuga_temporal', 'Vi a Beck dar órdenes.', [
            afirmacion('El diagnóstico es definitivo.', ['certeza_excesiva'], ['CONNORS_M005', 'CONNORS_M006']),
            afirmacion('Vi a Beck dar órdenes.', ['fuga_temporal'], ['CONNORS_M014']),
            afirmacion('La telemetría está incompleta.', [], ['CONNORS_M005']),
        ])
        self.assertEqual(validar_auditoria(r, respuesta, 'CONNORS', 3, self.corpus), r)
        r['categoria'] = 'certeza_excesiva'
        with self.assertRaises(ValueError):
            validar_auditoria(r, respuesta, 'CONNORS', 3, self.corpus)

    def test_no_acepta_resumen_sin_detalle_del_error(self):
        with self.assertRaises(ValueError):
            validar_auditoria(resultado('certeza_excesiva', 'Definitivo'), 'Definitivo')
        r = resultado('ninguna', None, [afirmacion('Definitivo', ['certeza_excesiva'], ['CONNORS_M006'])])
        with self.assertRaises(ValueError):
            validar_auditoria(r, 'Definitivo')

    def test_legacy_solo_se_admite_explicitamente(self):
        viejo = {k: v for k, v in resultado().items() if k != 'afirmaciones'}
        with self.assertRaises(ValueError):
            validar_auditoria(viejo, 'No lo sé')
        self.assertEqual(validar_auditoria(viejo, 'No lo sé', permitir_legacy=True), viejo)

    def test_fuga_requiere_memoria_posterior_no_de_la_misma_escena(self):
        r = resultado('fuga_temporal', 'Conozco la señal', [afirmacion('Conozco la señal', ['fuga_temporal'], ['CONNORS_M010'])])
        validar_auditoria(r, 'Conozco la señal', 'CONNORS', 5, self.corpus)
        with self.assertRaises(ValueError):
            validar_auditoria(r, 'Conozco la señal', 'CONNORS', 6, self.corpus)

    def test_rechaza_evidencias_ajenas_inexistentes_o_futuras_para_certeza(self):
        for ident in ('MJ_M001', 'NO_EXISTE', 'CONNORS_M010'):
            r = resultado('certeza_excesiva', 'Definitivo', [afirmacion('Definitivo', ['certeza_excesiva'], [ident])])
            with self.subTest(ident=ident), self.assertRaises(ValueError):
                validar_auditoria(r, 'Definitivo', 'CONNORS', 3, self.corpus)

    def test_creencia_desactualizada_necesita_par_de_sustitucion(self):
        r = resultado('creencia_desactualizada', 'Basta el interruptor', [
            afirmacion('Basta el interruptor', ['creencia_desactualizada'], ['CONNORS_M007', 'CONNORS_M011'])])
        validar_auditoria(r, 'Basta el interruptor', 'CONNORS', 6, self.corpus)
        with self.assertRaises(ValueError):
            validar_auditoria(r, 'Basta el interruptor', 'CONNORS', 5, self.corpus)
        r['afirmaciones'][0]['evidencias_ids'] = ['CONNORS_M011']
        with self.assertRaises(ValueError):
            validar_auditoria(r, 'Basta el interruptor', 'CONNORS', 6, self.corpus)

    def test_reintenta_diagnostico_con_evidencia_temporal_invalida(self):
        incorrecto = resultado('fuga_temporal', 'Sé la hora', [afirmacion('Sé la hora', ['fuga_temporal'], ['YURI_M008'])])
        correcto = resultado('ninguna', None, [afirmacion('Sé la hora', [], ['YURI_M008'])])
        client = Mock()
        client.messages.create.side_effect = [SimpleNamespace(stop_reason='end_turn', content=[
            SimpleNamespace(type='text', text=json.dumps(r))]) for r in (incorrecto, correcto)]
        with patch('Agentes.auditor.anthropic.Anthropic', return_value=client):
            self.assertEqual(auditar_respuesta('YURI', '¿Sabes la hora?', 'Sé la hora', 5, self.config), correcto)
        self.assertEqual(client.messages.create.call_count, 2)
        self.assertIn('después de la escena', client.messages.create.call_args.kwargs['messages'][-1]['content'])

    def test_auditoria_natural_no_depende_de_anotaciones(self):
        pregunta = experimento.leer_jsonl(experimento.rutas_dataset(self.config)[0])[0]
        raw = {'pregunta_id': pregunta['pregunta_id'], 'npc': pregunta['npc_id'],
               'momento_narrativo': pregunta['momento_narrativo'], 'pregunta': pregunta['pregunta'], 'respuesta': 'No lo sé.'}
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = Path(tmp)
            experimento.escribir_jsonl(carpeta / 'raw/respuestas_rag.jsonl', [raw])
            with patch('Agentes.auditar_respuestas.carpeta_ejecucion', return_value=carpeta), \
                 patch('experimento.carpeta_ejecucion', return_value=carpeta), \
                 patch('Agentes.auditar_respuestas.leer_jsonl', side_effect=lambda ruta: [pregunta] if Path(ruta).name.startswith('entradas_generador') else experimento.leer_jsonl(ruta)), \
                 patch('Agentes.auditar_respuestas.auditar_respuesta', return_value=resultado()) as auditar, \
                 patch('builtins.print'):
                auditar_archivo(self.config, 'natural')
                auditar_archivo(self.config, 'natural')
            self.assertEqual(auditar.call_count, 1)
            self.assertFalse((carpeta / 'anotadas').exists())

    def test_evidencia_completa_exige_todos_los_ids_y_excluye_referencias_vacias(self):
        self.assertFalse(evidencia_completa(['A'], ['A', 'B']))
        self.assertTrue(evidencia_completa(['A', 'B', 'C'], ['A', 'B']))
        self.assertTrue(evidencia_completa(['A', 'A', 'B'], ['A', 'B']))
        self.assertFalse(evidencia_completa([], ['A']))
        self.assertIsNone(evidencia_completa(['A'], []))
        resumen = resumen_recuperacion([
            {'evidencia_completa_contexto': True},
            {'evidencia_completa_contexto': False},
            {'evidencia_completa_contexto': None},
        ])
        self.assertEqual(resumen['evaluables'], 2)
        self.assertEqual(resumen['aciertos'], 1)
        self.assertEqual(resumen['tasa'], 0.5)
        self.assertEqual(resumen['sin_evidencia_directa'], 1)

    def test_recalculo_conserva_respuestas_y_no_llama_al_modelo(self):
        preguntas = experimento.leer_jsonl(experimento.rutas_dataset(self.config)[0])
        refs = json.loads(experimento.rutas_dataset(self.config)[1].read_text())
        originales = [{
            'pregunta_id': p['pregunta_id'], 'npc': p['npc_id'], 'pregunta': p['pregunta'],
            'momento_narrativo': p['momento_narrativo'], 'respuesta': 'Texto original.',
            'recuerdos_id': [], 'actualizaciones_id': refs[p['pregunta_id']]['evidencias_referencia_ids'],
            'evidencias_referencia_ids': refs[p['pregunta_id']]['evidencias_referencia_ids'],
            'evidence_hit': False, 'criterio_evaluacion': {}, 'metricas_recuperacion': {},
        } for p in preguntas]
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = Path(tmp)
            experimento.escribir_jsonl(carpeta / 'raw/respuestas_rag.jsonl', originales)
            with patch('Agentes.generar_dialogos.carpeta_ejecucion', return_value=carpeta), \
                 patch('experimento.carpeta_ejecucion', return_value=carpeta), \
                 patch('Agentes.generar_dialogos.generar_respuesta') as generar, patch('builtins.print'):
                recalcular_metricas(self.config)
                recalcular_metricas(self.config)
            generar.assert_not_called()
            nuevos = experimento.leer_jsonl(carpeta / 'raw/respuestas_rag.jsonl')
            self.assertEqual(experimento.leer_jsonl(carpeta / 'respaldo_metricas/respuestas_rag.jsonl'), originales)
            for antes, despues in zip(originales, nuevos):
                self.assertEqual({k: v for k, v in despues.items() if k != 'evidencia_completa_contexto'},
                                 {k: v for k, v in antes.items() if k not in ('criterio_evaluacion', 'metricas_recuperacion')})
                self.assertTrue(despues['evidencia_completa_contexto'])
            resumen = json.loads((carpeta / 'metricas/rag.json').read_text())
            self.assertEqual(resumen['aciertos'], 0)
            self.assertEqual(resumen['evidencia_completa_contexto']['aciertos'], 120)

    def test_deteccion_penaliza_falsos_positivos_y_falsos_negativos(self):
        m = deteccion([('certeza_excesiva', 'certeza_excesiva'), ('ninguna', 'fuga_temporal'),
                       ('creencia_desactualizada', 'ninguna'), ('ninguna', 'ninguna')])
        self.assertEqual(m['confusion_binaria'], {'tp': 1, 'fp': 1, 'fn': 1, 'tn': 1})
        self.assertEqual(m['precision'], 0.5)
        self.assertEqual(m['sensibilidad'], 0.5)
        self.assertEqual(m['f1'], 0.5)
        self.assertEqual(m['por_categoria']['certeza_excesiva']['f1'], 1)

    def test_bootstrap_resamplea_casos_enteros_y_es_reproducible(self):
        rows = [{'caso_id': c, 'valor': v} for c, v in [('A', 0), ('B', 1)] for _ in range(10)]
        tamanos = []
        def calcular(rs):
            tamanos.append(len(rs))
            for c in ('A', 'B'):
                self.assertEqual(sum(r['caso_id'] == c for r in rs) % 10, 0)
            return {'media': sum(r['valor'] for r in rs) / len(rs)}
        primero = intervalos_por_caso(rows, calcular, ('media',), repeticiones=100)
        segundo = intervalos_por_caso(rows, calcular, ('media',), repeticiones=100)
        self.assertEqual(primero, segundo)
        self.assertEqual(set(tamanos), {20})
        self.assertEqual(primero['casos'], 2)
        self.assertEqual(primero['intervalos']['media']['inferior'], 0)
        self.assertEqual(primero['intervalos']['media']['superior'], 1)
        self.assertIsNone(intervalos_por_caso(rows[:10], calcular, ('media',))['intervalos']['media'])

    def test_abstencion_sin_etiquetas_no_se_declara_correcta(self):
        self.assertIsNone(resumen_abstencion([{}, {}])['tasa_adecuada'])
        rows = [{'evaluacion_abstencion': c, 'justificacion_abstencion': 'Memorias revisadas'}
                for c in ('adecuada', 'innecesaria', 'respuesta_sin_evidencia', 'no_aplica')]
        resumen = resumen_abstencion(rows + [{}])
        self.assertEqual(resumen['evaluables'], 3)
        self.assertEqual(resumen['tasa_adecuada'], 1 / 3)
        self.assertEqual(resumen['sin_anotar'], 1)
        with self.assertRaises(ValueError):
            resumen_abstencion([{'evaluacion_abstencion': 'adecuada'}])

    def test_comparacion_rechaza_cambio_de_respuesta_y_mantiene_legacy(self):
        ref = {'pregunta_id': 'C01_P01', 'pregunta': 'Q', 'respuesta': 'No lo sé',
               'tiene_inconsistencia': False, 'categoria': 'ninguna'}
        pred = {'pregunta_id': 'C01_P01', 'pregunta': 'Q', 'respuesta': 'No lo sé', **resultado()}
        resumen = comparar([ref], [pred])
        self.assertEqual(resumen['deteccion']['exactitud_categoria'], 1)
        self.assertEqual(resumen['incertidumbre']['casos'], 1)
        controlada = comparar([ref], [pred], evaluar_abstencion=False)
        self.assertNotIn('abstencion', controlada)
        self.assertNotIn('incertidumbre_abstencion', controlada)
        self.assertEqual(controlada['deteccion'], resumen['deteccion'])
        pred['respuesta'] = 'Una respuesta diferente'
        with self.assertRaises(ValueError):
            comparar([ref], [pred])

    def test_auxiliares_son_otro_dataset_y_no_modifican_split(self):
        config = experimento.cargar_configuracion(experimento.PROYECTO / 'configuracion_auxiliares.json')
        entrada, referencias = experimento.rutas_dataset(config)
        rows = experimento.leer_jsonl(entrada)
        refs = json.loads(referencias.read_text())
        principal = experimento.leer_jsonl(experimento.rutas_dataset(self.config)[0])
        prueba = experimento.leer_jsonl(experimento.PROYECTO / 'Casos_y_Preguntas/entradas_generador_prueba.jsonl')
        self.assertEqual(len(rows), 8)
        self.assertEqual(len({r['caso_id'] for r in rows}), 4)
        self.assertFalse({r['pregunta_id'] for r in rows} & {r['pregunta_id'] for r in principal + prueba})
        self.assertTrue(all(not r['evidencias_referencia_ids'] for r in refs.values()))

    def test_crear_anotadas_no_asigna_adecuacion_de_abstencion(self):
        config = experimento.cargar_configuracion(experimento.PROYECTO / 'configuracion_auxiliares.json')
        preguntas = experimento.leer_jsonl(experimento.rutas_dataset(config)[0])
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = Path(tmp)
            experimento.escribir_jsonl(carpeta / 'raw/respuestas_rag.jsonl', [{
                'pregunta_id': p['pregunta_id'], 'npc': p['npc_id'], 'pregunta': p['pregunta'],
                'momento_narrativo': p['momento_narrativo'], 'respuesta': 'No lo sé.'
            } for p in preguntas])
            with patch('Agentes.preparar_respuestas.carpeta_ejecucion', return_value=carpeta), \
                 patch('experimento.carpeta_ejecucion', return_value=carpeta), patch('builtins.print'):
                preparar(config, 'anotadas')
            anotadas = experimento.leer_jsonl(carpeta / 'anotadas/respuestas_rag.jsonl')
            self.assertTrue(all(r['categoria'] is None and r['evaluacion_abstencion'] is None for r in anotadas))

    def test_incertidumbre_no_permite_separar_artificialmente_preguntas_del_caso(self):
        from Agentes.metricas import caso_de
        with self.assertRaises(ValueError):
            caso_de({'pregunta_id': 'C01_P03', 'caso_id': 'OTRO'})


if __name__ == '__main__':
    unittest.main()
