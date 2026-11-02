"""Integración de consola con llamadas simuladas y registros en carpetas temporales."""
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timedelta
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from Agentes.conversar import (cargar_controlada, ejecutar_interaccion, main,
                              pedir_entrada, reanudar_interaccion)
from Agentes.reparar_respuestas import ABSTENCION_CONTINGENCIA
import experimento


def auditoria(texto, categoria="ninguna"):
    return {"tiene_inconsistencia": categoria != "ninguna", "categoria": categoria,
            "afirmacion_problemática": texto if categoria != "ninguna" else None,
            "justificación": "Contraste con el conocimiento disponible.",
            "afirmaciones": [{"fragmento": texto,
                "categorias": [categoria] if categoria != "ninguna" else [],
                "evidencias_ids": [], "justificación": "Contraste con las memorias del NPC."}]}


def reparacion(texto, anterior):
    return {"respuesta_reparada": texto, "modificacion": texto != anterior,
            "justificacion": "Se retira el dato sin respaldo."}


def mensaje(texto):
    return SimpleNamespace(content=[SimpleNamespace(type="text", text=texto)], stop_reason="end_turn",
        model="modelo-simulado", id="mensaje-simulado",
        usage=SimpleNamespace(model_dump=lambda: {"input_tokens": 10, "output_tokens": 10}))


class ConversacionTests(unittest.TestCase):
    def setUp(self):
        self.config = experimento.cargar_configuracion()
        self.corpus = json.loads(experimento.MEMORIAS.read_text())
        self.original = "Spider-Man se llama Carlos."
        self.correcta = "No conozco la identidad civil de Spider-Man."

    @contextmanager
    def entorno(self):
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = Path(tmp) / "conversacion"
            def recuperar(npc, pregunta, momento, **kwargs):
                return [deepcopy(next(m for m in self.corpus
                                      if m["npc_id"] == npc and m["adquirido_en"] <= momento))]
            with patch("Agentes.conversar.recuperar_recuerdos", side_effect=recuperar) as rag, \
                 patch("Agentes.conversar.generar_respuesta", return_value=self.correcta) as generar, \
                 patch("Agentes.conversar.auditar_respuesta", return_value=auditoria(self.correcta)) as auditar, \
                 patch("Agentes.reparar_respuestas.reparar_respuesta") as reparar, \
                 patch("Agentes.reparar_respuestas.auditar_respuesta") as reauditar:
                yield carpeta, rag, generar, auditar, reparar, reauditar

    def leer(self, carpeta):
        return json.loads((carpeta / "interaccion.json").read_text())

    def test_tres_npc_recorrido_consistente_y_registro_separado(self):
        for npc in ("MJ", "YURI", "CONNORS"):
            with self.subTest(npc=npc), self.entorno() as (carpeta, rag, generar, auditar, reparar, reauditar):
                r = ejecutar_interaccion(npc, "¿Qué sabes?", 3, self.config, carpeta)
                self.assertEqual(r["estado"], "sin_reparacion")
                self.assertEqual(r["salida_jugador"]["respuesta"], self.correcta)
                self.assertEqual(r, self.leer(carpeta))
                self.assertEqual(rag.call_count, 1)
                self.assertEqual(generar.call_count, 1)
                self.assertEqual(auditar.call_count, 1)
                reparar.assert_not_called()
                reauditar.assert_not_called()
                self.assertTrue((carpeta / "manifiestos/conversacion.json").exists())
                self.assertEqual(r["origen"], "demostracion_consola")
                contexto = r["contexto_generador"]
                for m in contexto["recuerdos_semanticos"] + contexto["actualizaciones"]:
                    self.assertEqual(m["npc_id"], npc)
                    self.assertLessEqual(m["adquirido_en"], 3)

    def test_error_se_repara_y_usa_politica_compartida(self):
        with self.entorno() as (carpeta, rag, generar, auditar, reparar, reauditar):
            generar.return_value = self.original
            auditar.return_value = auditoria(self.original, "conocimiento_imposible")
            reparar.return_value = reparacion(self.correcta, self.original)
            reauditar.return_value = auditoria(self.correcta)
            r = ejecutar_interaccion("YURI", "¿Quién es Spider-Man?", 12, self.config, carpeta)
            self.assertEqual(r["estado"], "aceptada_por_auditor")
            self.assertEqual(r["respuesta_original"], self.original)
            self.assertEqual(r["salida_jugador"]["respuesta"], self.correcta)
            self.assertEqual(len(r["intentos"]), 1)
            self.assertEqual(reparar.call_count, 1)
            self.assertEqual(reauditar.call_count, 1)

    def test_agotamiento_entrega_abstencion_y_conserva_ultima_propuesta(self):
        with self.entorno() as (carpeta, rag, generar, auditar, reparar, reauditar):
            generar.return_value = self.original
            auditar.return_value = auditoria(self.original, "conocimiento_imposible")
            reparar.side_effect = lambda npc, p, texto, *args, **kw: reparacion(texto + " Sin respaldo.", texto)
            reauditar.side_effect = lambda npc, p, texto, *args, **kw: auditoria(texto, "conocimiento_imposible")
            r = ejecutar_interaccion("YURI", "¿Quién es?", 12, self.config, carpeta)
            self.assertEqual(r["estado"], "agotada")
            self.assertEqual(len(r["intentos"]), 3)
            self.assertEqual(reparar.call_count, 3)
            self.assertEqual(reauditar.call_count, 3)
            self.assertEqual(r["salida_jugador"]["respuesta"], ABSTENCION_CONTINGENCIA)
            self.assertEqual(r["respuesta_final"], r["intentos"][-1]["reparacion"]["respuesta_reparada"])
            self.assertNotEqual(r["respuesta_final"], r["salida_jugador"]["respuesta"])
            reanudar_interaccion(carpeta, self.config)
            self.assertEqual(reparar.call_count, 3)

    def test_reanudar_auditoria_inicial_no_repite_generacion_ni_recuperacion(self):
        with self.entorno() as (carpeta, rag, generar, auditar, reparar, reauditar):
            auditar.side_effect = RuntimeError("Interrupción simulada")
            with self.assertRaises(RuntimeError):
                ejecutar_interaccion("YURI", "¿Quién es?", 12, self.config, carpeta)
            r = self.leer(carpeta)
            self.assertEqual(r["error"]["etapa"], "auditoria")
            self.assertIsNone(r["salida_jugador"]["respuesta"])
            auditar.side_effect = None
            r = reanudar_interaccion(carpeta, self.config)
            self.assertEqual(r["estado"], "sin_reparacion")
            self.assertEqual(generar.call_count, 1)
            self.assertEqual(rag.call_count, 1)

    def test_reanudar_reauditoria_no_repite_reparacion_guardada(self):
        with self.entorno() as (carpeta, rag, generar, auditar, reparar, reauditar):
            generar.return_value = self.original
            auditar.return_value = auditoria(self.original, "conocimiento_imposible")
            reparar.return_value = reparacion(self.correcta, self.original)
            reauditar.side_effect = RuntimeError("Sin conexión simulada")
            with self.assertRaises(RuntimeError):
                ejecutar_interaccion("YURI", "¿Quién es?", 12, self.config, carpeta)
            self.assertEqual(self.leer(carpeta)["error"]["etapa"], "auditor")
            self.assertIsNone(self.leer(carpeta)["salida_jugador"]["respuesta"])
            reauditar.side_effect = None
            reauditar.return_value = auditoria(self.correcta)
            r = reanudar_interaccion(carpeta, self.config)
            self.assertEqual(r["estado"], "aceptada_por_auditor")
            self.assertEqual(reparar.call_count, 1)
            self.assertEqual(generar.call_count, 1)
            self.assertEqual(auditar.call_count, 1)

    def test_interrupcion_de_generacion_conserva_contexto(self):
        with self.entorno() as (carpeta, rag, generar, auditar, reparar, reauditar):
            generar.side_effect = KeyboardInterrupt
            with self.assertRaises(KeyboardInterrupt):
                ejecutar_interaccion("YURI", "¿Qué sabes?", 3, self.config, carpeta)
            r = self.leer(carpeta)
            self.assertEqual(r["error"]["etapa"], "generacion")
            self.assertIn("contexto_generador", r)
            self.assertIsNone(r["salida_jugador"]["respuesta"])
            self.assertIsNone(r["tiempo_respuesta_segundos"])
            generar.side_effect = None
            self.assertEqual(reanudar_interaccion(carpeta, self.config)["estado"], "sin_reparacion")
            self.assertEqual(rag.call_count, 1)

    def test_entrada_invalida_no_crea_carpeta_ni_llama_al_modelo(self):
        for npc, pregunta, momento in [("OTRO", "Q", 0), ("MJ", " ", 0),
                                        ("MJ", "Q", -1), ("YURI", "Q", 13), ("MJ", "Q", True)]:
            with self.subTest(entrada=(npc, pregunta, momento)), self.entorno() as entorno:
                carpeta, rag, generar, *_ = entorno
                with self.assertRaises(ValueError):
                    ejecutar_interaccion(npc, pregunta, momento, self.config, carpeta)
                self.assertFalse(carpeta.exists())
                rag.assert_not_called()
                generar.assert_not_called()

    def test_no_reanuda_con_configuracion_otra_pregunta_o_contexto_alterado(self):
        with self.entorno() as (carpeta, rag, generar, auditar, reparar, reauditar):
            ejecutar_interaccion("YURI", "¿Qué sabes?", 3, self.config, carpeta)
            cambiada = deepcopy(self.config)
            cambiada["llm"]["temperatura"] = 0.5
            with self.assertRaises(ValueError):
                reanudar_interaccion(carpeta, cambiada)
            with self.assertRaises(ValueError):
                ejecutar_interaccion("YURI", "Otra pregunta", 3, self.config, carpeta)
            r = self.leer(carpeta)
            r["contexto_generador"]["recuerdos_semanticos"][0]["contenido"] = "Texto alterado"
            experimento.escribir_json(carpeta / "interaccion.json", r)
            with self.assertRaises(ValueError):
                reanudar_interaccion(carpeta, self.config)
            self.assertEqual(generar.call_count, 1)

    def test_contexto_futuro_se_rechaza_antes_de_generar(self):
        with self.entorno() as (carpeta, rag, generar, auditar, reparar, reauditar):
            rag.side_effect = None
            rag.return_value = [{"memoria_id": "CONNORS_M010"}]
            with self.assertRaises(ValueError):
                ejecutar_interaccion("CONNORS", "¿Qué sabes?", 3, self.config, carpeta)
            generar.assert_not_called()
            self.assertIsNone(self.leer(carpeta)["salida_jugador"]["respuesta"])

    def test_recorrido_con_agentes_reales_http_simulado_y_registro_de_llamadas(self):
        # Se ejecutan los prompts, la serialización y los validadores reales;
        # únicamente se sustituyen la búsqueda y las respuestas del proveedor.
        import anthropic
        mensajes = [
            mensaje(self.original), mensaje(json.dumps(auditoria(self.original, "conocimiento_imposible"))),
            mensaje(json.dumps(reparacion(self.correcta, self.original))), mensaje(json.dumps(auditoria(self.correcta))),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = Path(tmp)
            with anthropic.Anthropic(api_key="clave-ficticia-para-test") as cliente:
                with patch("Agentes.conversar.recuperar_recuerdos", return_value=[]), \
                     patch.object(cliente.messages, "_post", side_effect=mensajes), \
                     patch.object(cliente.messages, "create", wraps=cliente.messages.create) as crear, \
                     patch("anthropic.Anthropic", return_value=cliente):
                    r = ejecutar_interaccion("YURI", "¿Quién es Spider-Man?", 3, self.config, carpeta)
            self.assertEqual(r["salida_jugador"]["respuesta"], self.correcta)
            self.assertEqual(crear.call_count, 4)
            llamadas = [json.loads(l) for l in (carpeta / "llamadas.jsonl").read_text().splitlines()]
            self.assertEqual([l["etapa"] for l in llamadas], ["generacion", "auditoria", "intento_1", "revision_1"])
            datos_reparador = json.loads(crear.call_args_list[2].kwargs["messages"][0]["content"])
            self.assertNotIn("justificación", datos_reparador["diagnostico"])
            self.assertTrue(all(m["npc_id"] == "YURI" and m["adquirido_en"] <= 3
                                for m in datos_reparador["recuerdos_disponibles"]))
            manifiesto = json.loads((carpeta / "manifiestos/conversacion.json").read_text())
            entradas = manifiesto["identidad"]["entradas_sha256"]
            self.assertEqual(set(entradas), {str((carpeta / "entrada.json").resolve()), str(experimento.MEMORIAS)})

    def test_menu_valida_npc_momento_y_pregunta(self):
        with patch("builtins.input", side_effect=["OTRO", "2", "T13", "T03", " ", "¿Qué sabes?"]), \
             patch("builtins.print"):
            self.assertEqual(pedir_entrada(), ("YURI", "¿Qué sabes?", 3))

    def test_salir_no_ejecuta_interaccion(self):
        with patch("sys.argv", ["conversar"]), patch("builtins.input", return_value="salir"), \
             patch("builtins.print"), patch("Agentes.conversar.ejecutar_interaccion") as ejecutar:
            self.assertEqual(main(), 0)
            ejecutar.assert_not_called()

    def test_cli_muestra_solo_la_respuesta_entregada_del_personaje(self):
        with self.entorno() as (carpeta, rag, generar, auditar, reparar, reauditar):
            salida = io.StringIO()
            with patch("sys.argv", ["conversar", "--npc", "YURI", "--momento", "3", "--pregunta", "¿Qué sabes?"]), \
                 patch("Agentes.conversar.nueva_carpeta", return_value=carpeta), patch("sys.stdout", salida):
                self.assertEqual(main(), 0)
            self.assertIn(self.correcta, salida.getvalue())
            self.assertNotIn("afirmaciones", salida.getvalue())
            self.assertNotIn("justificación", salida.getvalue())

    def test_cli_error_no_imprime_propuesta_sin_auditar(self):
        with self.entorno() as (carpeta, rag, generar, auditar, reparar, reauditar):
            generar.return_value = self.original
            auditar.side_effect = RuntimeError("Fallo simulado")
            out, err = io.StringIO(), io.StringIO()
            with patch("sys.argv", ["conversar", "--npc", "YURI", "--momento", "3", "--pregunta", "¿Quién es?"]), \
                 patch("Agentes.conversar.nueva_carpeta", return_value=carpeta), \
                 patch("sys.stdout", out), patch("sys.stderr", err):
                self.assertEqual(main(), 1)
            self.assertNotIn(self.original, out.getvalue())
            self.assertIn("--reanudar", err.getvalue())

    def test_cli_admite_escena_cero(self):
        with self.entorno() as (carpeta, rag, generar, auditar, reparar, reauditar):
            with patch("sys.argv", ["conversar", "--npc", "MJ", "--momento", "0", "--pregunta", "¿Qué sabes?"]), \
                 patch("Agentes.conversar.nueva_carpeta", return_value=carpeta), patch("builtins.print"):
                self.assertEqual(main(), 0)
            self.assertEqual(self.leer(carpeta)["momento_narrativo"], 0)

    def test_cli_rechaza_pregunta_vacia_antes_de_crear_registro(self):
        with patch("sys.argv", ["conversar", "--npc", "MJ", "--momento", "0", "--pregunta", " "]), \
             patch("sys.stderr", io.StringIO()), patch("Agentes.conversar.nueva_carpeta") as crear:
            with self.assertRaises(SystemExit) as salida:
                main()
            self.assertEqual(salida.exception.code, 2)
            crear.assert_not_called()

    def test_tiempo_total_se_guarda_y_no_cambia_al_consultar_terminada(self):
        with self.entorno() as (carpeta, rag, generar, auditar, reparar, reauditar):
            with patch("Agentes.conversar.perf_counter", side_effect=[100.0, 108.25]):
                r = ejecutar_interaccion("YURI", "¿Qué sabes?", 3, self.config, carpeta)
            self.assertEqual(r["tiempo_respuesta_segundos"], 8.25)
            self.assertEqual(self.leer(carpeta)["tiempo_respuesta_segundos"], 8.25)
            with patch("Agentes.conversar.perf_counter", return_value=9999):
                previa = reanudar_interaccion(carpeta, self.config)
            self.assertEqual(previa["tiempo_respuesta_segundos"], 8.25)
            self.assertEqual(generar.call_count, 1)

    def test_tiempo_reanudado_incluye_espera_desde_pregunta_original(self):
        with self.entorno() as (carpeta, rag, generar, auditar, reparar, reauditar):
            auditar.side_effect = RuntimeError("Interrupción simulada")
            with self.assertRaises(RuntimeError):
                ejecutar_interaccion("YURI", "¿Qué sabes?", 3, self.config, carpeta)
            recibida = datetime.fromisoformat(self.leer(carpeta)["pregunta_recibida_en"])
            auditar.side_effect = None
            with patch("Agentes.conversar.datetime", wraps=datetime) as reloj:
                reloj.now.return_value = recibida + timedelta(seconds=40)
                r = reanudar_interaccion(carpeta, self.config)
            self.assertEqual(r["tiempo_respuesta_segundos"], 40.0)

    def test_cli_muestra_tiempo_total(self):
        with self.entorno() as (carpeta, rag, generar, auditar, reparar, reauditar):
            salida = io.StringIO()
            with patch("sys.argv", ["conversar", "--npc", "YURI", "--momento", "3", "--pregunta", "¿Qué sabes?"]), \
                 patch("Agentes.conversar.nueva_carpeta", return_value=carpeta), \
                 patch("Agentes.conversar.perf_counter", side_effect=[1.0, 9.25]), patch("sys.stdout", salida):
                self.assertEqual(main(), 0)
            self.assertIn("Tiempo total: 8.25 segundos", salida.getvalue())

    def test_cargar_controlada_solo_desarrollo_y_sin_etiquetas_humanas(self):
        ejemplo = cargar_controlada("C18_P01", self.config)
        self.assertEqual(ejemplo["npc"], "CONNORS")
        self.assertEqual(ejemplo["momento_narrativo"], 6)
        self.assertIn("sobrecarga interna", ejemplo["controlada"]["respuesta"])
        self.assertNotIn("categoria", ejemplo["controlada"])
        self.assertNotIn("tiene_inconsistencia", ejemplo["controlada"])
        self.assertEqual(len(ejemplo["controlada"]["sha256_origen"]), 64)
        prueba = deepcopy(self.config)
        prueba["conjunto"] = "prueba"
        with patch("Agentes.conversar.leer_jsonl") as leer:
            with self.assertRaises(ValueError):
                cargar_controlada("C03_P01", prueba)
            leer.assert_not_called()
        with self.assertRaises(ValueError):
            cargar_controlada("C03_P01", self.config)

    def test_controlada_audita_y_repara_sin_recuperar_ni_generar(self):
        with self.entorno() as (carpeta, rag, generar, auditar, reparar, reauditar):
            control = {"pregunta_id_origen": "C01_P01", "respuesta": self.original}
            auditar.return_value = auditoria(self.original, "conocimiento_imposible")
            reparar.return_value = reparacion(self.correcta, self.original)
            reauditar.return_value = auditoria(self.correcta)
            r = ejecutar_interaccion("YURI", "¿Quién es?", 12, self.config, carpeta, controlada=control)
            rag.assert_not_called()
            generar.assert_not_called()
            self.assertEqual(auditar.call_args.args[2], self.original)
            self.assertEqual(reparar.call_count, 1)
            self.assertEqual(r["origen"], "demostracion_controlada")
            self.assertEqual(r["estado"], "aceptada_por_auditor")
            self.assertNotIn("contexto_generador", r)
            self.assertEqual(reanudar_interaccion(carpeta, self.config)["respuesta_final"], self.correcta)
            self.assertEqual(auditar.call_count, 1)

    def test_controlada_interrumpida_reanuda_sin_cambiar_texto_original(self):
        with self.entorno() as (carpeta, rag, generar, auditar, reparar, reauditar):
            control = {"pregunta_id_origen": "C01_P01", "respuesta": self.original}
            auditar.side_effect = RuntimeError("Fallo simulado")
            with self.assertRaises(RuntimeError):
                ejecutar_interaccion("YURI", "¿Quién es?", 12, self.config, carpeta, controlada=control)
            auditar.side_effect = None
            auditar.return_value = auditoria(self.original)
            r = reanudar_interaccion(carpeta, self.config)
            self.assertEqual(r["respuesta_original"], self.original)
            self.assertEqual(r["estado"], "sin_reparacion")
            alterada = {**control, "respuesta": "Otro texto"}
            with self.assertRaises(ValueError):
                ejecutar_interaccion("YURI", "¿Quién es?", 12, self.config, carpeta, controlada=alterada)
            rag.assert_not_called()
            generar.assert_not_called()

    def test_cli_controlada_ejecuta_sin_menu_y_muestra_estado(self):
        with self.entorno() as (carpeta, rag, generar, auditar, reparar, reauditar):
            ejemplo = {"npc": "YURI", "pregunta": "¿Quién es?", "momento_narrativo": 12,
                       "controlada": {"pregunta_id_origen": "C01_P01", "respuesta": self.original}}
            auditar.return_value = auditoria(self.original, "conocimiento_imposible")
            reparar.return_value = reparacion(self.correcta, self.original)
            reauditar.return_value = auditoria(self.correcta)
            out = io.StringIO()
            with patch("sys.argv", ["conversar", "--controlada", "C01_P01"]), \
                 patch("Agentes.conversar.cargar_controlada", return_value=ejemplo), \
                 patch("Agentes.conversar.nueva_carpeta", return_value=carpeta), \
                 patch("builtins.input") as entrada, patch("sys.stdout", out):
                self.assertEqual(main(), 0)
            entrada.assert_not_called()
            self.assertIn("Intentos de reparación: 1", out.getvalue())
            self.assertIn("Estado: aceptada_por_auditor", out.getvalue())


if __name__ == "__main__":
    unittest.main()
