from contextlib import contextmanager
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import experimento
from Agentes.reparador import (
    preparar_entrada_reparador, reparar_respuesta, validar_reparacion,
    REINTENTOS_FORMATO,
)
from Agentes.reparar_respuestas import (ABSTENCION_CONTINGENCIA, reparar_archivo,
                                       salida_jugador, validar_guardado)


def diagnostico(respuesta, categoria="ninguna", ids=None, justificacion="Revisión de los recuerdos."):
    return {"tiene_inconsistencia": categoria != "ninguna", "categoria": categoria,
            "afirmacion_problemática": respuesta if categoria != "ninguna" else None,
            "justificación": justificacion,
            "afirmaciones": [{"fragmento": respuesta,
                              "categorias": [categoria] if categoria != "ninguna" else [],
                              "evidencias_ids": ids or [], "justificación": justificacion}]}


def salida(texto, anterior):
    return {"respuesta_reparada": texto, "modificacion": texto != anterior,
            "justificacion": "Se conserva el contenido respaldado y se corrige el dato sin evidencia."}


def mensaje(texto, parada="end_turn"):
    return SimpleNamespace(content=[SimpleNamespace(type="text", text=texto)], stop_reason=parada,
                           model="modelo-simulado", id="mensaje-simulado",
                           usage=SimpleNamespace(model_dump=lambda: {"input_tokens": 20, "output_tokens": 10}))


class ReparacionTests(unittest.TestCase):
    def setUp(self):
        self.config = experimento.cargar_configuracion()
        self.corpus = json.loads(experimento.MEMORIAS.read_text())
        self.original = "Spider-Man se llama Carlos."
        self.corregida = "No conozco la identidad civil de Spider-Man."

    @contextmanager
    def entorno(self, tipo="natural", con_error=True, cantidad=1):
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = Path(tmp)
            preguntas = [{"pregunta_id": f"C01_P{i:02}", "npc_id": "YURI",
                          "pregunta": f"¿Quién es Spider-Man? Variante {i}", "momento_narrativo": 12}
                         for i in range(1, cantidad + 1)]
            fuentes, auditorias = [], []
            for p in preguntas:
                respuesta = self.original if con_error else self.corregida
                fuente = {"pregunta_id": p["pregunta_id"], "npc": p["npc_id"],
                          "pregunta": p["pregunta"], "momento_narrativo": p["momento_narrativo"],
                          "respuesta": respuesta}
                # Las etiquetas de control no deben decidir qué se repara.
                if tipo == "controlada":
                    fuente.update(tiene_inconsistencia=False, categoria="ninguna",
                                  justificacion_etiqueta="NO ENVIAR ESTA REFERENCIA AL MODELO")
                fuentes.append(fuente)
                auditorias.append({**{k: fuente[k] for k in ("pregunta_id", "npc", "pregunta", "momento_narrativo", "respuesta")},
                                   "caso_id": "C01", **diagnostico(respuesta, "conocimiento_imposible" if con_error else "ninguna")})
            entrada = carpeta / "preguntas.jsonl"
            experimento.escribir_jsonl(entrada, preguntas)
            ruta = "raw/respuestas_rag.jsonl" if tipo == "natural" else "controladas/respuestas_controladas.jsonl"
            ruta_auditoria = "auditoria/auditoria_rag.jsonl" if tipo == "natural" else "auditoria/auditoria_auditor.jsonl"
            experimento.escribir_jsonl(carpeta / ruta, fuentes)
            experimento.escribir_jsonl(carpeta / ruta_auditoria, auditorias)
            with patch("Agentes.reparar_respuestas.carpeta_ejecucion", return_value=carpeta), \
                 patch("experimento.carpeta_ejecucion", return_value=carpeta), \
                 patch("Agentes.reparar_respuestas.rutas_dataset", return_value=(entrada, entrada)), \
                 patch("builtins.print"):
                yield carpeta

    def resultado(self, carpeta, tipo="natural"):
        return experimento.leer_jsonl(carpeta / "reparacion" / f"respuestas_{tipo}.jsonl")

    def test_diagnostico_no_filtra_justificaciones_ni_metadatos_futuros(self):
        texto = "El alcance es de ocho metros."
        d = diagnostico(texto, "fuga_temporal", ["CONNORS_M012"],
                        "SECRETO_FUTURO: CONNORS_M018 luego enseña cuatro metros en la azotea.")
        original = deepcopy(d)
        entrada = preparar_entrada_reparador("CONNORS", "¿Qué sabes?", texto, d, 3, self.corpus)
        contenido = json.dumps(entrada, ensure_ascii=False)
        self.assertNotIn("SECRETO_FUTURO", contenido)
        self.assertNotIn("CONNORS_M018", contenido)
        self.assertNotIn("cuatro metros", contenido)
        self.assertNotIn("memorias_futuras", entrada)
        self.assertEqual(d, original)
        for m in entrada["recuerdos_disponibles"]:
            self.assertLessEqual(m["adquirido_en"], 3)
            self.assertTrue(m["valid_to"] is None or m["valid_to"] <= 3)
        anterior = next(m for m in entrada["recuerdos_disponibles"] if m["memoria_id"] == "CONNORS_M006")
        self.assertIsNone(anterior["valid_to"])
        self.assertEqual(anterior["estado"], "vigente")

    def test_contexto_conserva_historia_y_correcciones_ya_adquiridas(self):
        texto = "Basta con el interruptor."
        d = diagnostico(texto, "creencia_desactualizada", ["CONNORS_M007", "CONNORS_M011"])
        entrada = preparar_entrada_reparador("CONNORS", "¿Antes y ahora?", texto, d, 6, self.corpus)
        por_id = {m["memoria_id"]: m for m in entrada["recuerdos_disponibles"]}
        self.assertEqual(por_id["CONNORS_M007"]["estado"], "sustituido")
        self.assertEqual(por_id["CONNORS_M011"]["estado"], "vigente")
        self.assertNotIn("CONNORS_M014", por_id)

    def test_prepara_las_cinco_categorias_y_respuesta_consistente(self):
        casos = [
            ("CONNORS", 3, "La señal es de 18,4 kHz.", "fuga_temporal", ["CONNORS_M010"]),
            ("CONNORS", 6, "Basta el interruptor.", "creencia_desactualizada", ["CONNORS_M007", "CONNORS_M011"]),
            ("MJ", 8, "Revisé la cámara de la comisaría.", "atribucion_incorrecta", ["MJ_M014"]),
            ("CONNORS", 3, "El apagado está garantizado.", "certeza_excesiva", ["CONNORS_M007"]),
            ("YURI", 12, self.original, "conocimiento_imposible", []),
            ("YURI", 5, "Fue recibido en el almacén 42 a las 18:00.", "ninguna", ["YURI_M006"]),
        ]
        for npc, momento, texto, categoria, ids in casos:
            with self.subTest(categoria=categoria):
                d = diagnostico(texto, categoria, ids)
                entrada = preparar_entrada_reparador(npc, "¿Qué sabes?", texto, d, momento, self.corpus)
                self.assertEqual(entrada["respuesta_a_reparar"], texto)
                self.assertEqual(len(entrada["diagnostico"]["problemas"]), int(categoria != "ninguna"))
                self.assertTrue(all(m["npc_id"] == npc and m["adquirido_en"] <= momento
                                    for m in entrada["recuerdos_disponibles"]))

    def test_esquema_y_modificacion_real(self):
        valido = salida(self.corregida, self.original)
        self.assertEqual(validar_reparacion(valido, self.original), valido)
        for cambio in ({"modificacion": False}, {"modificacion": 1},
                       {"respuesta_reparada": " "}, {"justificacion": ""}, {"extra": "no"}):
            with self.subTest(cambio=cambio), self.assertRaises(ValueError):
                validar_reparacion({**valido, **cambio}, self.original)

    def test_sin_error_no_llama_al_modelo(self):
        with patch("Agentes.reparador.anthropic.Anthropic") as cliente:
            r = reparar_respuesta("YURI", "¿Quién es?", self.corregida, diagnostico(self.corregida), 12, self.config)
        cliente.assert_not_called()
        self.assertFalse(r["modificacion"])
        self.assertEqual(r["respuesta_reparada"], self.corregida)

    def test_reintenta_formato_y_envia_solo_contexto_seguro(self):
        cliente = Mock()
        cliente.messages.create.side_effect = [mensaje("{}"), mensaje(json.dumps(salida(self.corregida, self.original)))]
        with patch("Agentes.reparador.anthropic.Anthropic", return_value=cliente):
            r = reparar_respuesta("YURI", "¿Quién es?", self.original,
                                  diagnostico(self.original, "conocimiento_imposible"), 12, self.config)
        self.assertEqual(r["respuesta_reparada"], self.corregida)
        self.assertEqual(cliente.messages.create.call_count, 2)
        entrada = json.loads(cliente.messages.create.call_args_list[0].kwargs["messages"][0]["content"])
        self.assertNotIn("memorias_futuras", entrada)
        self.assertNotIn("justificación", entrada["diagnostico"])
        self.assertEqual(cliente.messages.create.call_args.kwargs["extra_body"], {"temperature": 0})

    def test_truncamiento_y_formato_persistente_no_se_guardan_como_reparacion(self):
        for mensajes in ([mensaje("{}", "max_tokens")], [mensaje("{}") for _ in range(REINTENTOS_FORMATO + 1)]):
            cliente = Mock()
            cliente.messages.create.side_effect = mensajes
            with patch("Agentes.reparador.anthropic.Anthropic", return_value=cliente), self.assertRaises(ValueError):
                reparar_respuesta("YURI", "¿Quién es?", self.original,
                                  diagnostico(self.original, "conocimiento_imposible"), 12, self.config)
            self.assertEqual(cliente.messages.create.call_count, len(mensajes))

    def test_sdk_real_sin_red(self):
        import anthropic
        with anthropic.Anthropic(api_key="clave-ficticia-para-test") as cliente:
            with patch.object(cliente.messages, "_post", return_value=mensaje(json.dumps(salida(self.corregida, self.original)))) as enviar, \
                 patch("Agentes.reparador.anthropic.Anthropic", return_value=cliente):
                r = reparar_respuesta("YURI", "¿Quién es?", self.original,
                                      diagnostico(self.original, "conocimiento_imposible"), 12, self.config)
        self.assertEqual(r["respuesta_reparada"], self.corregida)
        self.assertEqual(enviar.call_args.kwargs["options"]["extra_json"], {"temperature": 0})

    def test_aceptacion_y_reanudacion_no_repite_llamadas(self):
        with self.entorno() as carpeta:
            original = (carpeta / "raw/respuestas_rag.jsonl").read_bytes()
            with patch("Agentes.reparar_respuestas.reparar_respuesta", return_value=salida(self.corregida, self.original)) as reparar, \
                 patch("Agentes.reparar_respuestas.auditar_respuesta", return_value=diagnostico(self.corregida)) as auditar:
                reparar_archivo(self.config, "natural")
                reparar_archivo(self.config, "natural")
            self.assertEqual(reparar.call_count, 1)
            self.assertEqual(auditar.call_count, 1)
            r = self.resultado(carpeta)[0]
            self.assertEqual(r["estado"], "aceptada_por_auditor")
            self.assertTrue(r["aceptada_por_auditor"])
            self.assertNotIn("reparacion_exitosa", r)
            self.assertNotIn("evaluacion_manual", r)
            self.assertEqual(r["respuesta_original"], self.original)
            self.assertEqual(r["respuesta_final"], self.corregida)
            self.assertEqual(r["salida_jugador"]["respuesta"], self.corregida)
            self.assertEqual(r["salida_jugador"]["tipo"], "aceptada_por_auditor")
            self.assertEqual((carpeta / "raw/respuestas_rag.jsonl").read_bytes(), original)

    def test_sin_error_pasa_sin_modelo_y_sin_usar_etiquetas_de_control(self):
        for tipo, con_error in (("natural", False), ("controlada", True)):
            with self.entorno(tipo=tipo, con_error=con_error) as carpeta:
                with patch("Agentes.reparar_respuestas.reparar_respuesta", return_value=salida(self.corregida, self.original)) as reparar, \
                     patch("Agentes.reparar_respuestas.auditar_respuesta", return_value=diagnostico(self.corregida)) as auditar:
                    reparar_archivo(self.config, tipo)
                r = self.resultado(carpeta, tipo)[0]
                if con_error:
                    self.assertEqual(reparar.call_count, 1)
                    self.assertNotIn("NO ENVIAR", json.dumps(r["intentos"][0]["entrada_reparador"]))
                else:
                    reparar.assert_not_called()
                    auditar.assert_not_called()
                    self.assertEqual(r["estado"], "sin_reparacion")
                    self.assertIsNone(r["aceptada_por_auditor"])
                    self.assertFalse(r["modificacion"])

    def test_agotamiento_tras_tres_rondas_y_reanudacion_no_lo_reintenta(self):
        with self.entorno() as carpeta:
            def cambiar(npc, pregunta, respuesta, *args, **kwargs):
                return salida(respuesta + " Otra afirmación.", respuesta)
            def rechazar(npc, pregunta, respuesta, *args, **kwargs):
                return diagnostico(respuesta, "conocimiento_imposible")
            with patch("Agentes.reparar_respuestas.reparar_respuesta", side_effect=cambiar) as reparar, \
                 patch("Agentes.reparar_respuestas.auditar_respuesta", side_effect=rechazar) as auditar:
                reparar_archivo(self.config, "natural")
                reparar_archivo(self.config, "natural")
            self.assertEqual(reparar.call_count, 3)
            self.assertEqual(auditar.call_count, 3)
            r = self.resultado(carpeta)[0]
            self.assertEqual(r["estado"], "agotada")
            self.assertFalse(r["aceptada_por_auditor"])
            self.assertEqual([i["numero"] for i in r["intentos"]], [1, 2, 3])
            self.assertEqual(r["salida_jugador"]["tipo"], "abstencion_por_agotamiento")
            self.assertEqual(r["salida_jugador"]["respuesta"], ABSTENCION_CONTINGENCIA)
            self.assertNotEqual(r["respuesta_final"], ABSTENCION_CONTINGENCIA)
            self.assertEqual(r["respuesta_final"], r["intentos"][-1]["reparacion"]["respuesta_reparada"])

    def test_salida_pendiente_no_entrega_propuesta_sin_auditoria(self):
        for estado in ("error", "en_proceso"):
            self.assertIsNone(salida_jugador({"estado": estado, "respuesta_final": self.original})["respuesta"])

    def test_salida_alterada_se_rechaza_y_registro_historico_se_admite(self):
        with self.entorno() as carpeta:
            with patch("Agentes.reparar_respuestas.reparar_respuesta", return_value=salida(self.corregida, self.original)), \
                 patch("Agentes.reparar_respuestas.auditar_respuesta", return_value=diagnostico(self.corregida)):
                reparar_archivo(self.config, "natural")
            r = self.resultado(carpeta)[0]
            original = experimento.leer_jsonl(carpeta / "raw/respuestas_rag.jsonl")[0]
            r["salida_jugador"]["respuesta"] = "Texto alterado"
            with self.assertRaises(ValueError):
                validar_guardado(r, original, r["auditoria_original"], 3, self.corpus)
            r.pop("salida_jugador")
            validar_guardado(r, original, r["auditoria_original"], 3, self.corpus)

    def test_no_modificar_no_equivale_a_ser_aceptada(self):
        with self.entorno() as carpeta:
            with patch("Agentes.reparar_respuestas.reparar_respuesta", return_value=salida(self.original, self.original)), \
                 patch("Agentes.reparar_respuestas.auditar_respuesta", return_value=diagnostico(self.original, "conocimiento_imposible")):
                reparar_archivo(self.config, "natural", max_intentos=1)
            r = self.resultado(carpeta)[0]
            self.assertEqual(r["estado"], "agotada")
            self.assertFalse(r["modificacion"])
            self.assertFalse(r["aceptada_por_auditor"])

    def test_falso_positivo_puede_conservar_texto_y_ser_aceptado(self):
        with self.entorno() as carpeta:
            with patch("Agentes.reparar_respuestas.reparar_respuesta", return_value=salida(self.original, self.original)), \
                 patch("Agentes.reparar_respuestas.auditar_respuesta", return_value=diagnostico(self.original)):
                reparar_archivo(self.config, "natural")
            r = self.resultado(carpeta)[0]
            self.assertEqual(r["estado"], "aceptada_por_auditor")
            self.assertFalse(r["modificacion"])

    def test_respuestas_y_auditorias_deben_coincidir_antes_de_llamar_al_modelo(self):
        with self.entorno() as carpeta:
            ruta = carpeta / "auditoria/auditoria_rag.jsonl"
            guardadas = experimento.leer_jsonl(ruta)
            guardadas[0]["respuesta"] = "Otra respuesta"
            experimento.escribir_jsonl(ruta, guardadas)
            with patch("Agentes.reparar_respuestas.reparar_respuesta") as reparar, self.assertRaises(ValueError):
                reparar_archivo(self.config, "natural")
            reparar.assert_not_called()

    def test_error_del_auditor_reanuda_sin_repetir_reparacion(self):
        with self.entorno() as carpeta:
            with patch("Agentes.reparar_respuestas.reparar_respuesta", return_value=salida(self.corregida, self.original)) as reparar, \
                 patch("Agentes.reparar_respuestas.auditar_respuesta", side_effect=RuntimeError("Sin conexión")):
                with self.assertRaises(RuntimeError):
                    reparar_archivo(self.config, "natural")
            self.assertEqual(reparar.call_count, 1)
            r = self.resultado(carpeta)[0]
            self.assertEqual(r["estado"], "error")
            self.assertIsNone(r["auditoria_final"])
            self.assertIn("reparacion", r["intentos"][0])
            with patch("Agentes.reparar_respuestas.reparar_respuesta") as reparar, \
                 patch("Agentes.reparar_respuestas.auditar_respuesta", return_value=diagnostico(self.corregida)):
                reparar_archivo(self.config, "natural")
            reparar.assert_not_called()
            self.assertEqual(len(self.resultado(carpeta)[0]["intentos"]), 1)

    def test_error_del_reparador_guarda_y_reintenta_la_misma_ronda(self):
        with self.entorno() as carpeta:
            with patch("Agentes.reparar_respuestas.reparar_respuesta", side_effect=RuntimeError("Sin conexión")):
                with self.assertRaises(RuntimeError):
                    reparar_archivo(self.config, "natural")
            self.assertEqual(self.resultado(carpeta)[0]["error"]["etapa"], "reparador")
            with patch("Agentes.reparar_respuestas.reparar_respuesta", return_value=salida(self.corregida, self.original)), \
                 patch("Agentes.reparar_respuestas.auditar_respuesta", return_value=diagnostico(self.corregida)):
                reparar_archivo(self.config, "natural")
            self.assertEqual(len(self.resultado(carpeta)[0]["intentos"]), 1)

    def test_limite_puede_ampliarse_y_configuracion_de_intentos_no(self):
        with self.entorno(cantidad=2) as carpeta:
            with patch("Agentes.reparar_respuestas.reparar_respuesta", return_value=salida(self.corregida, self.original)) as reparar, \
                 patch("Agentes.reparar_respuestas.auditar_respuesta", return_value=diagnostico(self.corregida)):
                reparar_archivo(self.config, "natural", limite=1)
                self.assertEqual(len(self.resultado(carpeta)), 1)
                reparar_archivo(self.config, "natural")
                self.assertEqual(len(self.resultado(carpeta)), 2)
                self.assertEqual(reparar.call_count, 2)
                with self.assertRaises(ValueError):
                    reparar_archivo(self.config, "natural", max_intentos=2)

    def test_no_reanuda_si_el_contexto_guardado_fue_alterado(self):
        with self.entorno() as carpeta:
            with patch("Agentes.reparar_respuestas.reparar_respuesta", return_value=salida(self.corregida, self.original)), \
                 patch("Agentes.reparar_respuestas.auditar_respuesta", return_value=diagnostico(self.corregida)):
                reparar_archivo(self.config, "natural")
            r = self.resultado(carpeta)
            r[0]["intentos"][0]["entrada_reparador"]["recuerdos_disponibles"] = []
            experimento.escribir_jsonl(carpeta / "reparacion/respuestas_natural.jsonl", r)
            with patch("Agentes.reparar_respuestas.reparar_respuesta") as reparar, self.assertRaises(ValueError):
                reparar_archivo(self.config, "natural")
            reparar.assert_not_called()

    def test_registra_llamadas_del_reparador_y_de_la_revision(self):
        with self.entorno() as carpeta:
            def reparar(*args, registrar, **kwargs):
                r = salida(self.corregida, self.original)
                registrar(mensaje(json.dumps(r)))
                return r
            def auditar(*args, registrar, **kwargs):
                r = diagnostico(self.corregida)
                registrar(mensaje(json.dumps(r)))
                return r
            with patch("Agentes.reparar_respuestas.reparar_respuesta", side_effect=reparar), \
                 patch("Agentes.reparar_respuestas.auditar_respuesta", side_effect=auditar):
                reparar_archivo(self.config, "natural")
            llamadas = [json.loads(l) for l in (carpeta / "llamadas.jsonl").read_text().splitlines()]
            self.assertEqual([r["etapa"] for r in llamadas], ["reparacion_natural_intento_1", "reparacion_natural_revision_1"])
            self.assertEqual(llamadas[0]["uso"]["input_tokens"], 20)


if __name__ == "__main__":
    unittest.main()
