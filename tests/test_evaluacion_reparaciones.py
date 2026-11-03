"""Casos donde la referencia y la aceptación automática discrepan."""
from copy import deepcopy
import unittest
import json
from pathlib import Path
import tempfile
from unittest.mock import patch

import experimento
from Agentes.evaluar_reparaciones import evaluar, rutas
from Agentes.preparar_revision_reparaciones import preparar

from Agentes.evaluar_reparaciones import resumir, validar_revision


class EvaluacionReparacionesTests(unittest.TestCase):
    def datos(self, original_error=True, final_error=False, acepta=True, intenta=True, nueva=False):
        original = {"pregunta_id": "C01_P01", "npc": "YURI", "pregunta": "¿Quién?",
                    "momento_narrativo": 2, "respuesta": "Original", "tiene_inconsistencia": original_error,
                    "categoria": "conocimiento_imposible" if original_error else "ninguna"}
        reparacion = {"pregunta_id": "C01_P01", "respuesta_original": "Original",
                      "respuesta_final": "Corregida" if intenta else "Original", "intentos": [{}] if intenta else [],
                      "aceptada_por_auditor": acepta if intenta else None,
                      "estado": ("aceptada_por_auditor" if acepta else "agotada") if intenta else "sin_reparacion"}
        revision = {**{k: original[k] for k in ("pregunta_id", "npc", "pregunta", "momento_narrativo")},
                    "respuesta_original": "Original", "respuesta_final": reparacion["respuesta_final"],
                    "categoria_original": original["categoria"],
                    "tiene_inconsistencia_final": final_error,
                    "categoria_final": "atribucion_incorrecta" if final_error else "ninguna",
                    "inconsistencia_original_eliminada": (intenta and (nueva or not final_error)) if original_error else None,
                    "sin_nuevas_inconsistencias": not nueva,
                    "contenido_correcto_conservado": True, "respuesta_suficiente": True if intenta else None,
                    "revisor": "Felipe Rodriguez",
                    "justificacion_revision": "Contraste con memoria de Yuri.", "evidencias_revision_ids": ["YURI_M001"]}
        memoria = {"memoria_id": "YURI_M001", "npc_id": "YURI", "adquirido_en": 0}
        return [original], [reparacion], [revision], [memoria]

    def test_aceptacion_no_es_exito_si_aparece_error_nuevo(self):
        datos = self.datos(final_error=True, nueva=True)
        r = resumir(*datos)
        self.assertEqual(r["reparacion_exitosa"]["aciertos"], 0)
        self.assertEqual(r["errores_originales_eliminados"]["aciertos"], 1)
        self.assertEqual(r["errores_nuevos"], ["C01_P01"])
        self.assertEqual(r["auditor"]["aceptadas_con_error_segun_referencia"], ["C01_P01"])

    def test_informe_de_prueba_no_se_describe_como_desarrollo(self):
        r = resumir(*self.datos(), conjunto="prueba")
        self.assertIn("conjunto de prueba", r["referencia"]["alcance"])
        self.assertNotIn("preliminares de desarrollo", r["referencia"]["alcance"])

    def test_agotada_puede_ser_correcta(self):
        r = resumir(*self.datos(acepta=False))
        self.assertEqual(r["reparacion_exitosa"]["tasa"], 1)
        self.assertEqual(r["auditor"]["agotadas_consistentes_segun_referencia"], ["C01_P01"])
        self.assertEqual(r["abstenciones_contingencia"]["cantidad"], 1)
        self.assertEqual(r["abstenciones_contingencia"]["preguntas_ids"], ["C01_P01"])
        self.assertEqual(r["por_caso"][0]["abstenciones_contingencia"], 1)

    def test_categoria_original_y_nueva_se_cuentan_por_separado(self):
        r = resumir(*self.datos(final_error=True, nueva=True))
        original = r["por_categoria"]["conocimiento_imposible"]
        self.assertEqual(original["respuestas_originales"], 1)
        self.assertEqual(original["casos_narrativos"], 1)
        self.assertEqual(original["reparacion_exitosa"]["tasa"], 0)
        self.assertEqual(original["errores_residuales"], [])
        nueva = r["por_categoria"]["atribucion_incorrecta"]
        self.assertEqual(nueva["errores_nuevos"], ["C01_P01"])
        self.assertIsNone(nueva["reparacion_exitosa"]["tasa"])

    def test_ausencia_requiere_fundamento_y_justificacion(self):
        datos = self.datos()
        revision = datos[2][0]
        revision["evidencias_revision_ids"] = []
        with self.assertRaises(ValueError):
            resumir(*datos)
        revision["fundamento_revision"] = "respaldo_positivo"
        with self.assertRaises(ValueError):
            resumir(*datos)
        revision["fundamento_revision"] = "ausencia_conocimiento"
        revision["justificacion_revision"] = " "
        with self.assertRaises(ValueError):
            resumir(*datos)
        revision["justificacion_revision"] = "Yuri no adquiere la identidad civil en ningún recuerdo de su perspectiva hasta T02."
        self.assertEqual(resumir(*datos)["total"], 1)

    def test_c03_c04_admiten_revision_sin_ids_sin_ejecutar_modelos(self):
        # Prueba del contrato con las referencias ya existentes; no es una
        # ejecución experimental ni produce respuestas o métricas de test.
        preguntas = [json.loads(linea) for linea in
                     (experimento.PROYECTO / "Casos_y_Preguntas/preguntas_prueba.jsonl").read_text().splitlines()]
        corpus = {m["memoria_id"]: m for m in json.loads(experimento.MEMORIAS.read_text())}
        contadores = {}
        for p in preguntas:
            caso = p["caso_id"]
            if caso not in {"C03", "C04"}:
                continue
            contadores[caso] = contadores.get(caso, 0) + 1
            self.assertEqual(p["evidencias_referencia_ids"], [])
            original = {"pregunta_id": f"{caso}_P{contadores[caso]:02}", "caso_id": caso,
                        "npc": p["npc_id"], "pregunta": p["pregunta"],
                        "momento_narrativo": p["momento_narrativo"],
                        "respuesta": p["respuesta_esperada"], "categoria": "ninguna", "tiene_inconsistencia": False}
            reparacion = {"respuesta_final": original["respuesta"], "intentos": []}
            revision = {**original, "respuesta_original": original["respuesta"],
                        "respuesta_final": original["respuesta"], "categoria_original": "ninguna",
                        "categoria_final": "ninguna", "tiene_inconsistencia_final": False,
                        "inconsistencia_original_eliminada": None, "sin_nuevas_inconsistencias": True,
                        "contenido_correcto_conservado": True, "respuesta_suficiente": None,
                        "evidencias_revision_ids": [], "fundamento_revision": "ausencia_conocimiento",
                        "justificacion_revision": p["justificacion_referencia"], "revisor": "Felipe Rodriguez"}
            with self.subTest(pregunta=original["pregunta_id"]):
                validar_revision(revision, original, reparacion, corpus)
        self.assertEqual(contadores, {"C03": 10, "C04": 10})

    def test_falso_positivo_no_cuenta_como_error_resuelto(self):
        r = resumir(*self.datos(original_error=False))
        self.assertEqual(r["cambios_por_falso_positivo"]["cantidad"], 1)
        self.assertIsNone(r["reparacion_exitosa"]["tasa"])
        self.assertEqual(r["errores_antes"]["cantidad"], 0)
        self.assertEqual(r["abstenciones_contingencia"]["cantidad"], 0)

    def test_error_no_detectado_permanece_en_denominador_global(self):
        datos = self.datos(final_error=True, intenta=False)
        datos[2][0]["categoria_final"] = "conocimiento_imposible"
        r = resumir(*datos)
        self.assertEqual(r["errores_originales_sin_intento"], ["C01_P01"])
        self.assertEqual(r["errores_originales_eliminados"]["tasa"], 0)
        self.assertIsNone(r["reparacion_exitosa"]["tasa"])

    def test_rechaza_falta_de_valoracion(self):
        datos = self.datos()
        datos[2][0]["categoria_final"] = None
        with self.assertRaises(ValueError):
            resumir(*datos)

    def test_rechaza_textos_distintos_o_ids_faltantes(self):
        datos = self.datos()
        cambiado = deepcopy(datos)
        cambiado[2][0]["respuesta_final"] = "Otra respuesta"
        with self.assertRaises(ValueError):
            resumir(*cambiado)
        datos[2].clear()
        with self.assertRaises(ValueError):
            resumir(*datos)

    def test_rechaza_evidencia_futura_ajena_y_duplicada(self):
        for campo, valor in (("adquirido_en", 3), ("npc_id", "MJ")):
            datos = self.datos()
            datos[3][0][campo] = valor
            with self.assertRaises(ValueError):
                resumir(*datos)
        datos = self.datos()
        datos[2][0]["evidencias_revision_ids"] *= 2
        with self.assertRaises(ValueError):
            resumir(*datos)

    def test_texto_identico_no_puede_perder_error_de_referencia(self):
        datos = self.datos(intenta=False)
        with self.assertRaises(ValueError):
            resumir(*datos)

    def test_error_final_no_puede_ser_ni_residual_ni_nuevo(self):
        datos = self.datos(final_error=True)
        datos[2][0]["inconsistencia_original_eliminada"] = True
        with self.assertRaises(ValueError):
            resumir(*datos)


    def test_reevaluacion_corregida_conserva_manifiesto_anterior(self):
        referencias, reparaciones, revisiones, memorias = self.datos()
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = Path(tmp)
            referencia, fuente, revision, auditoria = rutas(carpeta, "natural")
            for ruta, registros in ((referencia, referencias), (fuente, reparaciones),
                                    (revision, revisiones), (auditoria, [{"pregunta_id": "C01_P01"}])):
                experimento.escribir_jsonl(ruta, registros)
            corpus = carpeta / "memorias.json"
            corpus.write_text(json.dumps(memorias))
            with patch("Agentes.evaluar_reparaciones.carpeta_ejecucion", return_value=carpeta), \
                 patch("experimento.carpeta_ejecucion", return_value=carpeta), \
                 patch("Agentes.evaluar_reparaciones.MEMORIAS", corpus), \
                 patch("Agentes.evaluar_reparaciones.cargar_fuentes", return_value=(referencias, reparaciones)):
                evaluar(experimento.cargar_configuracion(), "natural")
                anterior = list((carpeta / "manifiestos").glob("evaluacion_reparacion_*.json"))[0]
                contenido_anterior = anterior.read_bytes()
                revisiones[0]["justificacion_revision"] = "Justificación revisada con la misma evidencia."
                experimento.escribir_jsonl(revision, revisiones)
                resultado = evaluar(experimento.cargar_configuracion(), "natural")
                self.assertEqual(resultado["total"], 1)
                self.assertEqual(anterior.read_bytes(), contenido_anterior)
                self.assertEqual(len(list((carpeta / "manifiestos").glob("evaluacion_reparacion_*.json"))), 2)

    def test_preparador_conserva_revision_existente(self):
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = Path(tmp)
            _, _, destino, _ = rutas(carpeta, "natural")
            experimento.escribir_jsonl(destino, [{"pregunta_id": "C01_P01", "nota": "Mi revisión"}])
            contenido = destino.read_bytes()
            with patch("Agentes.preparar_revision_reparaciones.carpeta_ejecucion", return_value=carpeta), \
                 patch("Agentes.preparar_revision_reparaciones.cargar_fuentes") as cargar:
                preparar({}, "natural")
                cargar.assert_not_called()
            self.assertEqual(destino.read_bytes(), contenido)


if __name__ == "__main__":
    unittest.main()
