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

from Agentes.evaluar_reparaciones import resumir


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

    def test_agotada_puede_ser_correcta(self):
        r = resumir(*self.datos(acepta=False))
        self.assertEqual(r["reparacion_exitosa"]["tasa"], 1)
        self.assertEqual(r["auditor"]["agotadas_consistentes_segun_referencia"], ["C01_P01"])

    def test_falso_positivo_no_cuenta_como_error_resuelto(self):
        r = resumir(*self.datos(original_error=False))
        self.assertEqual(r["cambios_por_falso_positivo"]["cantidad"], 1)
        self.assertIsNone(r["reparacion_exitosa"]["tasa"])
        self.assertEqual(r["errores_antes"]["cantidad"], 0)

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
