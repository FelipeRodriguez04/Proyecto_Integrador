"""Contratos del manejo de fallos sin llamadas a la API."""
from contextlib import contextmanager, ExitStack
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from Agentes.reparar_respuestas import ABSTENCION_CONTINGENCIA
from Herramientas.reparar_con_fallos import reparar, cargar_entradas
from Herramientas.revision_reparaciones_con_fallos import preparar, evaluar
from experimento import cargar_configuracion, escribir_json, escribir_jsonl, leer_jsonl


def diagnostico(texto, error=False):
    return {"tiene_inconsistencia": error, "categoria": "conocimiento_imposible" if error else "ninguna",
            "afirmacion_problemática": texto if error else None, "justificación": "Diagnóstico de prueba.",
            "afirmaciones": [{"fragmento": texto, "categorias": ["conocimiento_imposible"] if error else [],
                              "evidencias_ids": [], "justificación": "Fundamento de prueba."}]}


def correccion(*args, **kwargs):
    return {"respuesta_reparada": "No conozco la identidad civil de Spider-Man.",
            "modificacion": len(args) < 3 or args[2] != "No conozco la identidad civil de Spider-Man.",
            "justificacion": "Yuri no conoce esa identidad."}


class ReparacionConFallosTests(unittest.TestCase):
    @contextmanager
    def entorno(self, tipo="natural"):
        with tempfile.TemporaryDirectory() as td, ExitStack() as patches:
            b = Path(td)
            config = deepcopy(cargar_configuracion())
            config.update(conjunto="desarrollo", ejecucion="prueba_local_sin_api")
            originales, referencias, auditorias, preguntas = [], [], [], []
            for i in range(1, 5):
                error = i != 2
                texto = "Spider-Man se llama Carlos." if error else "No conozco la identidad civil de Spider-Man."
                r = {"pregunta_id": f"X_P{i:02}", "npc": "YURI", "momento_narrativo": 12,
                     "pregunta": f"¿Quién es Spider-Man? Variante {i}", "respuesta": texto}
                ref = {**r, "tiene_inconsistencia": error,
                       "categoria": "conocimiento_imposible" if error else "ninguna",
                       "justificacion_etiqueta": "Yuri desconoce la identidad civil.",
                       "evaluacion_abstencion": "no_aplica", "justificacion_abstencion": None}
                originales.append(ref if tipo == "controlada" else r)
                referencias.append(ref)
                preguntas.append({"pregunta_id": r["pregunta_id"], "npc_id": "YURI",
                                  "pregunta": r["pregunta"], "momento_narrativo": 12})
                if i != 3:
                    auditorias.append({**r, **diagnostico(texto, error)})
            fallo = {**{k: referencias[2][k] for k in ("pregunta_id", "npc", "momento_narrativo", "pregunta", "respuesta")},
                     "estado": "error_validacion", "mensaje": "Fallo previo del auditor."}
            fuente = b / ("raw/respuestas_rag.jsonl" if tipo == "natural" else "controladas/respuestas_controladas.jsonl")
            audits = b / "auditoria" / ("auditoria_rag.jsonl" if tipo == "natural" else "auditoria_auditor.jsonl")
            escribir_jsonl(fuente, originales)
            escribir_jsonl(audits, auditorias)
            escribir_jsonl(b / "auditoria" / f"fallos_auditoria_{tipo}.jsonl", [fallo])
            if tipo == "natural":
                escribir_jsonl(b / "anotadas/respuestas_rag.jsonl", referencias)
            entrada = b / "preguntas.jsonl"
            escribir_jsonl(entrada, preguntas)
            refs_preguntas = b / "referencias_preguntas.json"
            escribir_json(refs_preguntas, {r["pregunta_id"]: {
                "evidencias_referencia_ids": ["YURI_M001"],
                "justificacion_referencia": "Yuri no conoce la identidad civil."} for r in referencias})

            def registrar(config, etapa, archivos, prompts=None):
                escribir_json(b / "manifiestos" / f"{etapa}.json", {"identidad": {"prompts": prompts or {}}})
            for modulo in ("Herramientas.reparar_con_fallos", "Herramientas.revision_reparaciones_con_fallos"):
                patches.enter_context(patch(modulo + ".carpeta_ejecucion", return_value=b))
                patches.enter_context(patch(modulo + ".rutas_dataset", return_value=(entrada, refs_preguntas)))
                patches.enter_context(patch(modulo + ".registrar_etapa", side_effect=registrar))
            patches.enter_context(patch("builtins.print"))
            yield b, config, referencias

    def ejecutar_correcto(self, config, tipo="natural"):
        with patch("Agentes.reparar_respuestas.reparar_respuesta", side_effect=correccion) as rep, \
             patch("Agentes.reparar_respuestas.auditar_respuesta", return_value=diagnostico(correccion()["respuesta_reparada"])) as aud:
            resumen = reparar(config, tipo)
        return resumen, rep.call_count, aud.call_count

    def test_fallo_inicial_no_tiene_diagnostico_ni_intentos_y_resto_continua(self):
        with self.entorno() as (b, config, _):
            resumen, rep, aud = self.ejecutar_correcto(config)
            self.assertEqual((rep, aud), (2, 2))
            self.assertEqual(resumen["estados"], {"aceptada_por_auditor": 2, "sin_reparacion": 1, "error": 1})
            self.assertEqual(resumen["pendientes"], 0)
            rs = {r["pregunta_id"]: r for r in leer_jsonl(b / "reparacion/respuestas_natural.jsonl")}
            r = rs["X_P03"]
            self.assertIsNone(r["auditoria_original"])
            self.assertIsNone(r["auditoria_final"])
            self.assertEqual(r["intentos"], [])
            self.assertEqual(r["respuesta_final"], r["respuesta_original"])
            self.assertEqual(r["salida_jugador"]["tipo"], "pendiente")
            self.assertIsNone(r["salida_jugador"]["respuesta"])

    def test_reanudacion_no_repite_terminados_ni_fallo_inicial(self):
        with self.entorno() as (b, config, _):
            self.ejecutar_correcto(config)
            antes = (b / "reparacion/respuestas_natural.jsonl").read_bytes()
            with patch("Agentes.reparar_respuestas.reparar_respuesta") as rep, \
                 patch("Agentes.reparar_respuestas.auditar_respuesta") as aud:
                reparar(config, "natural")
                rep.assert_not_called(); aud.assert_not_called()
            self.assertEqual(antes, (b / "reparacion/respuestas_natural.jsonl").read_bytes())

    def test_agotamiento_conserva_ultima_propuesta_y_entrega_abstencion(self):
        with self.entorno() as (b, config, _):
            with patch("Agentes.reparar_respuestas.reparar_respuesta", side_effect=correccion), \
                 patch("Agentes.reparar_respuestas.auditar_respuesta", return_value=diagnostico(correccion()["respuesta_reparada"], True)):
                reparar(config, "natural")
            rs = leer_jsonl(b / "reparacion/respuestas_natural.jsonl")
            r = next(r for r in rs if r["pregunta_id"] == "X_P01")
            self.assertEqual(r["estado"], "agotada")
            self.assertEqual(len(r["intentos"]), 3)
            self.assertEqual(r["respuesta_final"], correccion()["respuesta_reparada"])
            self.assertEqual(r["salida_jugador"]["respuesta"], ABSTENCION_CONTINGENCIA)

    def test_fallo_formato_reparador_no_se_reintenta_al_reanudar(self):
        with self.entorno() as (b, config, _):
            with patch("Agentes.reparar_respuestas.reparar_respuesta", side_effect=ValueError("La salida del reparador sigue siendo inválida: formato")) as rep:
                reparar(config, "natural")
                self.assertEqual(rep.call_count, 2)
                reparar(config, "natural")
                self.assertEqual(rep.call_count, 2)
            r = leer_jsonl(b / "reparacion/respuestas_natural.jsonl")[0]
            self.assertEqual(r["estado"], "error")
            self.assertEqual(r["error"]["etapa"], "reparador")
            self.assertIsNone(r["salida_jugador"]["respuesta"])

    def test_fallo_reauditoria_conserva_propuesta_sin_aceptarla(self):
        with self.entorno() as (b, config, _):
            with patch("Agentes.reparar_respuestas.reparar_respuesta", side_effect=correccion), \
                 patch("Agentes.reparar_respuestas.auditar_respuesta", side_effect=ValueError("El auditor devolvió un JSON inválido incluso tras reintentar: formato")):
                reparar(config, "natural")
            r = leer_jsonl(b / "reparacion/respuestas_natural.jsonl")[0]
            self.assertEqual(r["estado"], "error")
            self.assertEqual(r["respuesta_final"], correccion()["respuesta_reparada"])
            self.assertIsNone(r["auditoria_final"])
            self.assertIsNone(r["aceptada_por_auditor"])
            self.assertNotIn("auditoria", r["intentos"][-1])
            self.assertIsNone(r["salida_jugador"]["respuesta"])

    def test_error_de_red_es_reanudable_sin_repetir_reparacion(self):
        with self.entorno() as (b, config, _):
            with patch("Agentes.reparar_respuestas.reparar_respuesta", side_effect=correccion), \
                 patch("Agentes.reparar_respuestas.auditar_respuesta", side_effect=RuntimeError("red")):
                with self.assertRaisesRegex(RuntimeError, "red"):
                    reparar(config, "natural")
            with patch("Agentes.reparar_respuestas.reparar_respuesta", side_effect=correccion) as rep, \
                 patch("Agentes.reparar_respuestas.auditar_respuesta", return_value=diagnostico(correccion()["respuesta_reparada"])):
                reparar(config, "natural")
                # X_P01 reutiliza la propuesta guardada; solo X_P04 pide otra reparación.
                self.assertEqual(rep.call_count, 1)

    def test_preparacion_y_evaluacion_incluyen_error_inicial_sin_exito_ficticio(self):
        with self.entorno() as (b, config, refs):
            self.ejecutar_correcto(config)
            filas = preparar(config, "natural")
            fallo = next(r for r in filas if r["pregunta_id"] == "X_P03")
            self.assertTrue(fallo["tiene_inconsistencia_final"])
            self.assertFalse(fallo["inconsistencia_original_eliminada"])
            self.assertNotIn("auditoria_original", fallo)
            self.assertNotIn("aceptada_por_auditor", fallo)
            for r in filas:
                if r["respuesta_final"] != r["respuesta_original"]:
                    r.update(tiene_inconsistencia_final=False, categoria_final="ninguna",
                             inconsistencia_original_eliminada=True, sin_nuevas_inconsistencias=True,
                             contenido_correcto_conservado=True, respuesta_suficiente=True,
                             evidencias_revision_ids=["YURI_M001"], fundamento_revision="respaldo_positivo",
                             justificacion_revision="Yuri reconoce el límite de su conocimiento.",
                             evaluacion_abstencion_final="adecuada", justificacion_abstencion_final="No conoce la identidad.")
            escribir_jsonl(b / "revision_reparacion/respuestas_natural.jsonl", filas)
            resumen = evaluar(config, "natural")
            self.assertEqual(resumen["total"], 4)
            self.assertEqual(resumen["errores_antes"]["cantidad"], 3)
            self.assertEqual(resumen["errores_despues"]["cantidad"], 1)
            self.assertEqual(resumen["errores_originales_eliminados"]["evaluables"], 3)
            self.assertEqual(resumen["errores_originales_eliminados"]["aciertos"], 2)
            self.assertEqual(resumen["reparacion_exitosa"]["evaluables"], 2)
            self.assertEqual(resumen["errores_residuales"], ["X_P03"])
            self.assertEqual(resumen["cobertura_ejecucion"]["errores_ejecucion"], 1)
            self.assertEqual(resumen["cobertura_ejecucion"]["salidas_jugador_pendientes"], ["X_P03"])

    def test_controladas_funcionan_y_etiquetas_no_deciden_reparacion(self):
        with self.entorno("controlada") as (b, config, _):
            p = b / "controladas/respuestas_controladas.jsonl"
            filas = leer_jsonl(p)
            for r in filas:
                r["categoria"] = "ninguna"; r["tiene_inconsistencia"] = False
            escribir_jsonl(p, filas)
            _, rep, _ = self.ejecutar_correcto(config, "controlada")
            self.assertEqual(rep, 2)

    def test_solo_validar_no_crea_reparaciones_ni_llama_modelos(self):
        with self.entorno() as (b, config, _):
            with patch("Agentes.reparar_respuestas.reparar_respuesta") as rep:
                r = reparar(config, "natural", solo_validar=True)
                rep.assert_not_called()
            self.assertEqual(r["fallos_auditoria_inicial"], 1)
            self.assertFalse((b / "reparacion").exists())

    def test_preparacion_no_sobrescribe_la_revision_humana(self):
        with self.entorno() as (b, config, _):
            self.ejecutar_correcto(config)
            filas = preparar(config, "natural")
            filas[0]["justificacion_revision"] = "Texto editado por el revisor."
            p = b / "revision_reparacion/respuestas_natural.jsonl"
            escribir_jsonl(p, filas)
            antes = p.read_bytes()
            preparar(config, "natural")
            self.assertEqual(antes, p.read_bytes())

    def test_rechaza_pendientes_y_datos_alterados(self):
        with self.entorno() as (b, config, _):
            with patch("Agentes.reparar_respuestas.reparar_respuesta", side_effect=correccion), \
                 patch("Agentes.reparar_respuestas.auditar_respuesta", return_value=diagnostico(correccion()["respuesta_reparada"])):
                reparar(config, "natural", limite=1)
            with self.assertRaisesRegex(ValueError, "todos los originales"):
                preparar(config, "natural")
            p = b / "auditoria/fallos_auditoria_natural.jsonl"
            filas = leer_jsonl(p);filas[0]["respuesta"] = "Alterada"
            escribir_jsonl(p, filas)
            with self.assertRaisesRegex(ValueError, "desalineado"):
                cargar_entradas(config, "natural")


if __name__ == "__main__":
    unittest.main()
