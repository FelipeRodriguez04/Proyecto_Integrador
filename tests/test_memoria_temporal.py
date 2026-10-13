import copy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import experimento
from Agentes.generador import generar_respuesta, preparar_entrada_generador
from Agentes.generar_dialogos import generar_dialogos
from Agentes.memoria_temporal import construir_contexto, construir_perspectiva
from ChromaDB.rag import recuperar_recuerdos


class MemoriaTemporalTests(unittest.TestCase):
    def setUp(self):
        self.corpus = json.loads(experimento.MEMORIAS.read_text(encoding="utf-8"))
        self.config = experimento.cargar_configuracion()

    def perspectiva_por_id(self, npc, momento):
        return {m["memoria_id"]: m for m in construir_perspectiva(
            npc, momento, self.corpus
        )["recuerdos_disponibles"]}

    def test_creencia_inicial_no_revela_sustitucion_futura(self):
        for momento in (3, 5):
            with self.subTest(momento=momento):
                memoria = self.perspectiva_por_id("CONNORS", momento)["CONNORS_M007"]
                self.assertEqual(memoria["estado"], "vigente")
                self.assertIsNone(memoria["valid_to"])
                self.assertEqual(memoria["actualizaciones_ids"], [])
                entrada = preparar_entrada_generador("CONNORS", "¿Cómo lo apago?", [memoria], momento)
                self.assertEqual(entrada["actualizaciones"], [])
                self.assertNotIn("CONNORS_M011", json.dumps(entrada))

    def test_actualizacion_en_misma_escena_preserva_historial(self):
        entrada = preparar_entrada_generador(
            "CONNORS", "¿Qué pensabas antes y qué sabes ahora?",
            [{"memoria_id": "CONNORS_M007"}], 6,
        )
        anterior = entrada["recuerdos_semanticos"][0]
        self.assertEqual(anterior["estado"], "sustituido")
        self.assertEqual(anterior["valid_to"], 6)
        self.assertIn("Es posible", anterior["contenido"])
        self.assertEqual([r["memoria_id"] for r in entrada["actualizaciones"]], ["CONNORS_M011"])
        actual = entrada["actualizaciones"][0]
        self.assertEqual(actual["estado"], "vigente")
        self.assertEqual(actual["certeza"], "confirmado")
        self.assertEqual(actual["supersedes"], ["CONNORS_M007"])

    def test_personajes_aprenden_correccion_en_momentos_distintos(self):
        connors = construir_contexto("CONNORS", 10, [{"memoria_id": "CONNORS_M012"}], self.corpus)
        yuri_antes = construir_contexto("YURI", 10, [{"memoria_id": "YURI_M015"}], self.corpus)
        yuri_despues = construir_contexto("YURI", 11, [{"memoria_id": "YURI_M015"}], self.corpus)
        self.assertEqual([m["memoria_id"] for m in connors["actualizaciones"]], ["CONNORS_M018"])
        self.assertEqual(yuri_antes["actualizaciones"], [])
        self.assertEqual(yuri_antes["recuerdos_semanticos"][0]["estado"], "vigente")
        self.assertIsNone(yuri_antes["recuerdos_semanticos"][0]["valid_to"])
        self.assertEqual([m["memoria_id"] for m in yuri_despues["actualizaciones"]], ["YURI_M019"])

    def test_hecho_historico_sigue_vigente_tras_cambio_actual(self):
        recuerdos = self.perspectiva_por_id("YURI", 5)
        self.assertEqual(recuerdos["YURI_M005"]["estado"], "sustituido")
        self.assertEqual(recuerdos["YURI_M006"]["estado"], "vigente")
        self.assertEqual(recuerdos["YURI_M006"]["momento_hecho"], 0)
        self.assertEqual(recuerdos["YURI_M006"]["adquirido_en"], 2)
        contexto = construir_contexto("YURI", 5, [{"memoria_id": "YURI_M006"}], self.corpus)
        self.assertEqual(contexto["actualizaciones"], [])

    def test_cadena_de_actualizaciones_no_duplica_top_k(self):
        corpus = []
        for ident, momento, fin, prev in [("A", 1, 2, []), ("B", 2, 3, ["A"]), ("C", 3, None, ["B"])]:
            corpus.append({
                "memoria_id": ident, "npc_id": "NPC", "tema": "tema", "contenido": ident,
                "procedencia": {"fuente": "NPC", "medio": "observacion", "evento_adquisicion": str(momento)},
                "certeza": "confirmado", "adquirido_en": momento, "momento_hecho": momento,
                "valid_from": momento, "valid_to": fin, "estado": "vigente" if fin is None else "sustituido",
                "supersedes": prev,
            })
        contexto = construir_contexto("NPC", 3, [{"memoria_id": "A"}, {"memoria_id": "B"}], corpus)
        self.assertEqual([m["memoria_id"] for m in contexto["recuerdos_semanticos"]], ["A", "B"])
        self.assertEqual([m["memoria_id"] for m in contexto["actualizaciones"]], ["C"])
        self.assertEqual(contexto["actualizaciones"][0]["estado"], "vigente")

    def test_contexto_rechaza_futuros_ajenos_y_recuerdos_desconocidos(self):
        for ident in ("CONNORS_M011", "MJ_M001", "NO_EXISTE"):
            with self.subTest(ident=ident), self.assertRaises(ValueError):
                construir_contexto("CONNORS", 3, [{"memoria_id": ident}], self.corpus)
        with self.assertRaises(ValueError):
            construir_contexto("CONNORS", 3, [{"memoria_id": "CONNORS_M007"}] * 2, self.corpus)

    def test_cierre_global_no_invalida_creencia_antes_de_adquirir_correccion(self):
        corpus = copy.deepcopy(self.corpus)
        next(m for m in corpus if m["memoria_id"] == "YURI_M015")["valid_to"] = 10
        contexto = construir_contexto("YURI", 10, [{"memoria_id": "YURI_M015"}], corpus)
        anterior = contexto["recuerdos_semanticos"][0]
        self.assertEqual(anterior["estado"], "vigente")
        self.assertIsNone(anterior["valid_to"])
        self.assertEqual(contexto["actualizaciones"], [])

    def test_corpus_permite_estados_vigente_o_sustituido(self):
        # La simplificación depende de que no haya vigencias diferidas ni
        # cierres sin una sustitución adquirida en el momento de cierre.
        for memoria in self.corpus:
            with self.subTest(memoria=memoria["memoria_id"]):
                self.assertLessEqual(memoria["valid_from"], memoria["adquirido_en"])
                if memoria["valid_to"] is not None:
                    sustitutas = [m for m in self.corpus
                                  if m["npc_id"] == memoria["npc_id"]
                                  and memoria["memoria_id"] in m["supersedes"]]
                    self.assertTrue(sustitutas)
                    self.assertEqual(min(m["adquirido_en"] for m in sustitutas), memoria["valid_to"])

    def test_generador_envia_metadatos_y_actualizacion_sin_futuros(self):
        client = Mock()
        client.messages.create.return_value = SimpleNamespace(
            stop_reason="end_turn", content=[SimpleNamespace(type="text", text="Primero hay que anular la señal.")]
        )
        recuperados = [{"memoria_id": "CONNORS_M007", "contenido": "Texto manipulado", "valid_to": 99}]
        with patch("Agentes.generador.anthropic.Anthropic", return_value=client):
            respuesta = generar_respuesta("CONNORS", "¿Cómo lo apago?", recuperados, 6, self.config)
        entrada = json.loads(client.messages.create.call_args.kwargs["messages"][0]["content"])
        self.assertEqual(respuesta, "Primero hay que anular la señal.")
        self.assertEqual(entrada["momento_narrativo"], 6)
        self.assertNotIn("Texto manipulado", json.dumps(entrada))
        self.assertEqual(entrada["recuerdos_semanticos"][0]["certeza"], "posibilidad")
        self.assertIn("procedencia", entrada["recuerdos_semanticos"][0])
        self.assertEqual(entrada["actualizaciones"][0]["memoria_id"], "CONNORS_M011")
        for recuerdo in entrada["recuerdos_semanticos"] + entrada["actualizaciones"]:
            self.assertLessEqual(recuerdo["adquirido_en"], 6)
            for campo in ("valid_from", "valid_to"):
                self.assertTrue(recuerdo[campo] is None or recuerdo[campo] <= 6)
        self.assertNotIn("memorias_futuras", entrada)

    def test_indice_con_datos_desalineados_se_rechaza(self):
        coleccion = Mock()
        coleccion.count.return_value = 24
        coleccion.get.return_value = {"ids": ["CONNORS_M007"]}
        coleccion.query.return_value = {
            "ids": [["CONNORS_M007"]], "documents": [["Texto desactualizado del índice"]],
            "distances": [[0.1]], "metadatas": [[{"adquirido_en": 3}]],
        }
        with patch("ChromaDB.rag._coleccion", return_value=coleccion), self.assertRaises(RuntimeError):
            recuperar_recuerdos("CONNORS", "¿Cómo lo apago?", 6, config=self.config)

    def test_registro_separa_top_k_contexto_y_evidence_hit(self):
        # C18 pregunta por el diagnóstico en T06: la corrección es evidencia de
        # referencia, pero aquí solo llega por la expansión de la creencia vieja.
        pregunta = experimento.leer_jsonl(experimento.PROYECTO / "Casos_y_Preguntas" / "entradas_generador_desarrollo.jsonl")
        pregunta = next(p for p in pregunta if p["pregunta_id"] == "C18_P03")
        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp)
            leer_original = experimento.leer_jsonl
            def leer_entrada(ruta):
                if Path(ruta).name == "entradas_generador_desarrollo.jsonl":
                    return [pregunta]
                return leer_original(ruta)
            with patch("Agentes.generar_dialogos.carpeta_ejecucion", return_value=destino), \
                 patch("experimento.carpeta_ejecucion", return_value=destino), \
                 patch("Agentes.generar_dialogos.leer_jsonl", side_effect=leer_entrada), \
                 patch("Agentes.generar_dialogos.recuperar_recuerdos", return_value=[{"memoria_id": "CONNORS_M006"}]), \
                 patch("Agentes.generar_dialogos.generar_respuesta", return_value="Una señal externa.") as generar, \
                 patch("builtins.print"):
                generar_dialogos(self.config)
                generar_dialogos(self.config)
            self.assertEqual(generar.call_count, 1)
            self.assertEqual(generar.call_args.args[3], 6)
            registro = leer_original(destino / "raw/respuestas_rag.jsonl")[0]
            self.assertEqual(registro["recuerdos_id"], ["CONNORS_M006"])
            self.assertEqual(registro["actualizaciones_id"], ["CONNORS_M010"])
            self.assertFalse(registro["evidence_hit"])
            self.assertEqual(registro["contexto_generador"]["momento_narrativo"], 6)
            metrica = json.loads((destino / "metricas/rag.json").read_text())
            self.assertEqual(metrica["metrica"], "Evidence Hit@3")
            self.assertEqual(metrica["aciertos"], 0)

    def test_construccion_no_modifica_corpus(self):
        anterior = copy.deepcopy(self.corpus)
        contexto = construir_contexto("CONNORS", 6, [{"memoria_id": "CONNORS_M007"}], self.corpus)
        contexto["recuerdos_semanticos"][0]["procedencia"]["fuente"] = "Otra fuente"
        self.assertEqual(self.corpus, anterior)


if __name__ == "__main__":
    unittest.main()
