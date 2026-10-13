import copy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import experimento
from Agentes.auditor import auditar_respuesta, validar_auditoria
from Agentes.generador import generar_respuesta
from Agentes.generar_dialogos import evidencia_recuperada, generar_dialogos, resumen_evidencia
from Agentes.auditar_respuestas import auditar_archivo
from Agentes.evaluar import comparar
from Agentes.preparar_respuestas import preparar
from ChromaDB.rag import recuperar_recuerdos, ruta_indice
from ChromaDB.load_memories import main as cargar_memorias


VALIDA = {"tiene_inconsistencia": False, "categoria": "ninguna",
          "afirmacion_problemática": None, "justificación": "No hay error.", "afirmaciones": []}


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.config = experimento.cargar_configuracion()

    def test_esquema_y_cita_literal(self):
        self.assertEqual(validar_auditoria(VALIDA, "No lo sé."), VALIDA)
        for cambios in ({"tiene_inconsistencia": "false"}, {"tiene_inconsistencia": 0},
                        {"categoria": "otra"}, {"categoria": []}, {"justificación": ""},
                        {"categoria": "fuga_temporal"}, {"campo_extra": 1},
                        {"afirmacion_problemática": "algo"}):
            with self.subTest(cambios=cambios), self.assertRaises(ValueError):
                validar_auditoria({**VALIDA, **cambios}, "No lo sé.")
        error = {**VALIDA, "tiene_inconsistencia": True, "categoria": "fuga_temporal",
                 "afirmacion_problemática": "Peter", "afirmaciones": [{
                     "fragmento": "Peter", "categorias": ["fuga_temporal"],
                     "evidencias_ids": [], "justificación": "Ejemplo de esquema sin validar corpus",
                 }]}
        validar_auditoria(error, "Peter es Spider-Man.")
        with self.assertRaises(ValueError):
            validar_auditoria(error, "No lo sé.")

    def test_reintento_no_acepta_json_invalido(self):
        def mensaje(texto):
            return SimpleNamespace(stop_reason="end_turn", content=[SimpleNamespace(type="text", text=texto)])
        client = Mock()
        client.messages.create.side_effect = [mensaje(json.dumps(VALIDA) + " extra"), mensaje(json.dumps(VALIDA))]
        with patch("Agentes.auditor.anthropic.Anthropic", return_value=client):
            self.assertEqual(auditar_respuesta("YURI", "Q", "R", 12, self.config), VALIDA)
        self.assertEqual(client.messages.create.call_count, 2)
        client.messages.create.side_effect = [mensaje("[]")] * (self.config["llm"]["reintentos_formato_auditor"] + 1)
        with patch("Agentes.auditor.anthropic.Anthropic", return_value=client), self.assertRaises(ValueError):
            auditar_respuesta("YURI", "Q", "R", 12, self.config)

    def test_auditor_recibe_linea_completa_separada_por_momento(self):
        corpus = json.loads(experimento.MEMORIAS.read_text())
        client = Mock()
        client.messages.create.return_value = SimpleNamespace(
            stop_reason="end_turn", content=[SimpleNamespace(type="text", text=json.dumps(VALIDA))])
        for npc, momento, memoria, disponible in (
            ("YURI", 4, "YURI_M008", False),
            ("YURI", 5, "YURI_M008", True),
            ("CONNORS", 5, "CONNORS_M010", False),
            ("CONNORS", 6, "CONNORS_M010", True),
        ):
            with self.subTest(npc=npc, momento=momento), \
                 patch("Agentes.auditor.anthropic.Anthropic", return_value=client):
                auditar_respuesta(npc, "Q", "R", momento, self.config)
                datos = json.loads(client.messages.create.call_args.kwargs["messages"][0]["content"])
                actuales = datos["memorias_disponibles"]
                futuras = datos["memorias_futuras"]
                self.assertEqual(memoria in {r["memoria_id"] for r in actuales}, disponible)
                self.assertEqual(memoria in {r["memoria_id"] for r in futuras}, not disponible)
                self.assertTrue(all(r["adquirido_en"] <= momento for r in actuales))
                self.assertTrue(all(r["adquirido_en"] > momento for r in futuras))
                self.assertCountEqual(actuales + futuras, [r for r in corpus if r["npc_id"] == npc])
                self.assertNotIn("recuerdos", datos)

    def test_compatibilidad_sdk_real_sin_red(self):
        import anthropic
        # Usa el método real del SDK y simula solo el envío HTTP.
        with anthropic.Anthropic(api_key="clave-ficticia-para-test") as client:
            mensaje = SimpleNamespace(stop_reason="end_turn", content=[
                SimpleNamespace(type="text", text="No lo sé.")
            ])
            with patch.object(client.messages, "_post", return_value=mensaje) as enviar, \
                 patch("Agentes.generador.anthropic.Anthropic", return_value=client):
                self.assertEqual(generar_respuesta("YURI", "Q", [], 12, self.config), "No lo sé.")
                self.assertEqual(enviar.call_args.kwargs["options"]["extra_json"], {"temperature": 0})
            mensaje.content[0].text = json.dumps(VALIDA)
            with patch.object(client.messages, "_post", return_value=mensaje) as enviar, \
                 patch("Agentes.auditor.anthropic.Anthropic", return_value=client):
                self.assertEqual(auditar_respuesta("YURI", "Q", "R", 12, self.config), VALIDA)
                self.assertEqual(enviar.call_args.kwargs["options"]["extra_json"], {"temperature": 0})

    def test_filtro_antes_de_busqueda(self):
        coleccion = Mock()
        corpus = json.loads(experimento.MEMORIAS.read_text())
        memoria = next(r for r in corpus if r["memoria_id"] == "YURI_M001")
        coleccion.count.return_value = sum(r["npc_id"] == "YURI" for r in corpus)
        coleccion.get.return_value = {"ids": ["YURI_M001", "YURI_M002"]}
        coleccion.query.return_value = {"ids": [["YURI_M001"]], "documents": [[memoria["contenido"]]],
                                       "distances": [[0.1]], "metadatas": [[{"adquirido_en": 0}]]}
        with patch("ChromaDB.rag._coleccion", return_value=coleccion) as abrir:
            resultado = recuperar_recuerdos("YURI", "Q", 3, config=self.config)
        self.assertEqual(abrir.call_args.args[0], str(experimento.PROYECTO / "ChromaDB" / "YURI"))
        self.assertEqual(resultado[0]["memoria_id"], "YURI_M001")
        self.assertEqual(resultado[0]["procedencia"], memoria["procedencia"])
        self.assertEqual(resultado[0]["certeza"], memoria["certeza"])
        where = {"$and": [{"npc_id": "YURI"}, {"adquirido_en": {"$lte": 3}}]}
        self.assertEqual(coleccion.query.call_args.kwargs["where"], where)
        self.assertEqual(coleccion.query.call_args.kwargs["n_results"], 2)
        self.assertEqual(coleccion.get.call_args.kwargs["where"], where)
        coleccion.reset_mock()
        coleccion.get.return_value = {"ids": []}
        with patch("ChromaDB.rag._coleccion", return_value=coleccion):
            self.assertEqual(recuperar_recuerdos("YURI", "Q", 0, config=self.config), [])
        coleccion.query.assert_not_called()

    def test_no_se_admite_rag_sin_filtro(self):
        self.config["rag"]["filtrar_temporalmente"] = False
        with self.assertRaises(ValueError):
            with patch("experimento.Path.read_text", return_value=json.dumps(self.config)):
                experimento.cargar_configuracion()
        coleccion = Mock()
        coleccion.count.return_value = sum(r["npc_id"] == "YURI" for r in json.loads(experimento.MEMORIAS.read_text()))
        coleccion.get.return_value = {"ids": []}
        with patch("ChromaDB.rag._coleccion", return_value=coleccion):
            recuperar_recuerdos("YURI", "Q", 3, config=self.config)
        self.assertEqual(coleccion.get.call_args.kwargs["where"],
                         {"$and": [{"npc_id": "YURI"}, {"adquirido_en": {"$lte": 3}}]})

    def test_carga_en_tres_bases_sin_mezclar_personajes(self):
        from contextlib import nullcontext
        clientes = [Mock(), Mock(), Mock()]
        corpus = json.loads(experimento.MEMORIAS.read_text())
        with patch("sys.argv", ["load_memories"]), \
             patch("ChromaDB.load_memories.chromadb.PersistentClient", side_effect=clientes) as abrir, \
             patch("ChromaDB.load_memories.funcion_embedding"), \
             patch("ChromaDB.load_memories.bloqueo", side_effect=lambda ruta: nullcontext()), \
             patch("builtins.print"):
            cargar_memorias()
        self.assertEqual(abrir.call_count, 3)
        for npc, cliente, llamada in zip(("MJ", "YURI", "CONNORS"), clientes, abrir.call_args_list):
            self.assertEqual(llamada.kwargs["path"], str(ruta_indice(npc)))
            datos = cliente.get_or_create_collection.return_value.upsert.call_args.kwargs
            self.assertEqual(set(datos["ids"]), {r["memoria_id"] for r in corpus if r["npc_id"] == npc})
            self.assertTrue(all(m["npc_id"] == npc and "adquirido_en" in m for m in datos["metadatas"]))

    def test_evidencia_vacia_y_denominador(self):
        self.assertIsNone(evidencia_recuperada(["M1"], []))
        self.assertTrue(evidencia_recuperada(["M1", "M2"], ["M2", "M3"]))
        self.assertFalse(evidencia_recuperada([], ["M2"]))
        resumen = resumen_evidencia([{"evidence_hit": True}, {"evidence_hit": False}, {"evidence_hit": None}], 3, 4)
        self.assertEqual(resumen["tasa"], 0.5)
        self.assertEqual(resumen["sin_evidencia_directa"], 1)
        self.assertFalse(resumen["ejecucion_completa"])

    def test_no_duplicar_ni_mezclar_configuraciones(self):
        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp)
            with patch("Agentes.generar_dialogos.carpeta_ejecucion", return_value=destino), \
                 patch("experimento.carpeta_ejecucion", return_value=destino), \
                 patch("Agentes.generar_dialogos.recuperar_recuerdos", return_value=[]), \
                 patch("Agentes.generar_dialogos.generar_respuesta", return_value="No lo sé.") as generar, \
                 patch("builtins.print"):
                generar_dialogos(self.config)
                generar_dialogos(self.config)
                self.assertEqual(generar.call_count, 120)
                self.assertEqual(len(experimento.leer_jsonl(destino / "raw/respuestas_rag.jsonl")), 120)
                self.assertFalse((destino / "controladas").exists())
                cambiada = copy.deepcopy(self.config)
                cambiada["rag"]["k"] = 2
                with self.assertRaises(ValueError):
                    generar_dialogos(cambiada)
            with patch("Agentes.preparar_respuestas.carpeta_ejecucion", return_value=destino), \
                 patch("experimento.carpeta_ejecucion", return_value=destino), patch("builtins.print"):
                preparar(self.config, "anotadas")
                ruta = destino / "anotadas/respuestas_rag.jsonl"
                etiquetas = experimento.leer_jsonl(ruta)
                self.assertIsNone(etiquetas[0]["categoria"])
                etiquetas[0]["revisor"] = "Revisor de prueba"
                etiquetas[0]["respuesta"] = "Respuesta cambiada en anotadas"
                experimento.escribir_jsonl(ruta, etiquetas)
                preparar(self.config, "anotadas")
                self.assertEqual(experimento.leer_jsonl(ruta)[0]["revisor"], "Revisor de prueba")
                fuente_controladas = destino / "controladas_de_prueba.jsonl"
                experimento.escribir_jsonl(fuente_controladas, [
                    {**r, "tiene_inconsistencia": False, "categoria": "ninguna"}
                    for r in experimento.leer_jsonl(destino / "raw/respuestas_rag.jsonl")
                ])
                preparar(self.config, "controladas", fuente_controladas)
                controladas = experimento.leer_jsonl(destino / "controladas/respuestas_controladas.jsonl")
                self.assertEqual(len(controladas), 120)
                self.assertNotIn("recuerdos_id", controladas[0])
                self.assertEqual(set(controladas[0]), {
                    "pregunta_id", "npc", "pregunta", "momento_narrativo", "respuesta",
                    "tiene_inconsistencia", "categoria",
                })
            with patch("Agentes.auditar_respuestas.carpeta_ejecucion", return_value=destino), \
                 patch("experimento.carpeta_ejecucion", return_value=destino), \
                 patch("Agentes.auditar_respuestas.auditar_respuesta", return_value=VALIDA) as auditar, \
                 patch("builtins.print"):
                auditar_archivo(self.config, "natural")
                auditar_archivo(self.config, "natural")
                self.assertEqual(auditar.call_count, 120)
                self.assertEqual(auditar.call_args_list[0].args[2], "No lo sé.")
                self.assertNotIn("tiene_inconsistencia", auditar.call_args_list[0].kwargs)
                salidas = experimento.leer_jsonl(destino / "auditoria/auditoria_rag.jsonl")
                self.assertEqual(salidas[0]["respuesta"], "No lo sé.")
                self.assertTrue(all("entrada_sha256" not in r for r in salidas))

    def test_nueva_version_auditor_reutiliza_ejecucion_sin_cambiar_otras_etapas(self):
        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp)
            entrada = destino / "entrada.jsonl"
            experimento.escribir_jsonl(entrada, [{"pregunta_id": "P1"}])
            anterior = copy.deepcopy(self.config)
            anterior["prompts"]["auditor"] = "version-anterior"
            with patch("experimento.carpeta_ejecucion", return_value=destino):
                experimento.registrar_etapa(anterior, "generacion", [entrada])
                experimento.registrar_etapa(self.config, "auditoria_nueva", [entrada])
                with self.assertRaises(ValueError):
                    cambiada = copy.deepcopy(self.config)
                    cambiada["rag"]["k"] += 1
                    experimento.registrar_etapa(cambiada, "auditoria_otra", [entrada])
                with self.assertRaises(ValueError):
                    experimento.registrar_etapa(anterior, "auditoria_nueva", [entrada])

    def test_filtro_real_chroma_incluye_limite_excluye_futuro_y_otro_npc(self):
        import chromadb
        import uuid
        cliente = chromadb.EphemeralClient()
        coleccion = cliente.create_collection("test_" + uuid.uuid4().hex, embedding_function=None)
        coleccion.add(ids=["pasado", "limite", "futuro", "otro"],
                      embeddings=[[0.1, 1.0], [0.2, 1.0], [1.0, 0.0], [1.0, 0.0]],
                      documents=["A", "B", "C", "D"],
                      metadatas=[{"npc_id": "YURI", "adquirido_en": 0},
                                 {"npc_id": "YURI", "adquirido_en": 3},
                                 {"npc_id": "YURI", "adquirido_en": 4},
                                 {"npc_id": "MJ", "adquirido_en": 0}])
        where = {"$and": [{"npc_id": "YURI"}, {"adquirido_en": {"$lte": 3}}]}
        self.assertEqual(set(coleccion.get(where=where, include=[])["ids"]), {"pasado", "limite"})
        resultado = coleccion.query(query_embeddings=[[1.0, 0.0]], n_results=2, where=where)
        self.assertEqual(set(resultado["ids"][0]), {"pasado", "limite"})

    def test_archivo_duplicado_rechazado(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "datos.jsonl"
            with self.assertRaises(ValueError):
                experimento.escribir_jsonl(ruta, [{"pregunta_id": "P1"}, {"pregunta_id": "P1"}])
            self.assertFalse(ruta.exists())

    def test_comparacion_requiere_revision_y_cuenta(self):
        ref = {"pregunta_id": "P1", "pregunta": "Q", "respuesta": "R", "revisor": "Revisor de prueba",
               "justificacion_etiqueta": "Evidencia revisada", **VALIDA}
        pred = {"pregunta_id": "P1", "pregunta": "Q", **VALIDA}
        self.assertEqual(comparar([ref], [pred])["coinciden_ambos"], 1)
        self.assertEqual(comparar([{k: v for k, v in ref.items() if k not in ("revisor", "justificacion_etiqueta")}], [pred])["coinciden_ambos"], 1)


if __name__ == "__main__":
    unittest.main()
