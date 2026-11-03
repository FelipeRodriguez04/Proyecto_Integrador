"""Pruebas del ajuste de evaluación, separadas de la suite congelada."""
import csv
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from Agentes.evaluar import comparar
from Herramientas.evaluar_con_fallos import comparar_con_fallos, exportar_con_cobertura


def referencia(ident, categoria="ninguna"):
    return {"pregunta_id": ident, "npc": "MJ", "momento_narrativo": 0,
            "pregunta": "¿Qué sabes?", "respuesta": "Un dato.",
            "categoria": categoria, "tiene_inconsistencia": categoria != "ninguna",
            "evaluacion_abstencion": "no_aplica", "justificacion_abstencion": None}


def auditoria(ref, categoria):
    error = categoria != "ninguna"
    return {**{k: ref[k] for k in ("pregunta_id", "npc", "momento_narrativo", "pregunta", "respuesta")},
            "categoria": categoria, "tiene_inconsistencia": error,
            "afirmacion_problemática": ref["respuesta"] if error else None,
            "justificación": "Diagnóstico de prueba.",
            "afirmaciones": [{"fragmento": ref["respuesta"],
                              "categorias": [categoria] if error else [],
                              "evidencias_ids": [], "justificación": "Fundamento de prueba."}]}


def fallo(ref):
    return {**{k: ref[k] for k in ("pregunta_id", "npc", "momento_narrativo", "pregunta", "respuesta")},
            "estado": "error_validacion", "mensaje": "Diagnóstico rechazado tras reintentar."}


class EvaluacionConFallosTests(unittest.TestCase):
    def setUp(self):
        self.refs = [referencia("A_P01", "conocimiento_imposible"), referencia("A_P02"),
                     referencia("B_P01", "conocimiento_imposible"), referencia("B_P02")]
        self.aud = [auditoria(self.refs[0], "conocimiento_imposible"),
                    auditoria(self.refs[1], "conocimiento_imposible"), auditoria(self.refs[2], "ninguna")]
        self.fallos = [fallo(self.refs[3])]

    def test_cobertura_y_metricas_condicionales_sin_inventar_prediccion(self):
        r = comparar_con_fallos(self.refs, self.aud, self.fallos)
        self.assertEqual(r["total"], 4)
        self.assertEqual(r["cobertura_auditoria"]["tasa_valida"], .75)
        c = r["clasificacion_sobre_salidas_validas"]
        self.assertEqual(c["total"], 3)
        self.assertEqual(c["deteccion"]["confusion_binaria"], {"tp": 1, "fp": 1, "fn": 1, "tn": 0})
        self.assertEqual(c["deteccion"]["f1"], .5)
        self.assertEqual(sum(x["n"] for x in c["confusion_categorias"]), 3)
        self.assertEqual(r["abstencion"]["total_anotadas"], 4)
        self.assertEqual(r["fallos_por_categoria_referencia"]["ninguna"], 1)
        self.assertEqual(r["cobertura_por_caso"][1]["tasa_valida"], .5)

    def test_sin_fallos_conserva_exactamente_las_formulas_previas(self):
        aud = [*self.aud, auditoria(self.refs[3], "ninguna")]
        r = comparar_con_fallos(self.refs, aud, [], False)
        self.assertEqual(r["clasificacion_sobre_salidas_validas"], comparar(self.refs, aud, False))
        self.assertEqual(r["cobertura_auditoria"]["tasa_valida"], 1)
        self.assertNotIn("abstencion", r)

    def test_no_omite_pendientes_ni_acepta_ids_ajenos(self):
        with self.assertRaisesRegex(ValueError, "fallo explícito"):
            comparar_con_fallos(self.refs, self.aud, [])
        ajeno = {**self.fallos[0], "pregunta_id": "OTRO_P01"}
        with self.assertRaisesRegex(ValueError, "fallo explícito"):
            comparar_con_fallos(self.refs, self.aud, [ajeno])

    def test_rechaza_solapamiento_y_duplicados(self):
        with self.assertRaisesRegex(ValueError, "simultáneamente"):
            comparar_con_fallos(self.refs, self.aud, [*self.fallos, fallo(self.refs[0])])
        with self.assertRaisesRegex(ValueError, "duplicado"):
            comparar_con_fallos(self.refs, self.aud, self.fallos * 2)

    def test_rechaza_fallo_alterado_o_con_prediccion_inventada(self):
        for campo, valor in (("respuesta", "Otra respuesta"), ("momento_narrativo", 1),
                             ("estado", "ninguna"), ("categoria", "ninguna")):
            with self.subTest(campo=campo), self.assertRaises(ValueError):
                comparar_con_fallos(self.refs, self.aud, [{**self.fallos[0], campo: valor}])

    def test_valida_incluso_la_etiqueta_del_caso_fallido(self):
        refs = deepcopy(self.refs)
        refs[3]["tiene_inconsistencia"] = True
        with self.assertRaises(ValueError):
            comparar_con_fallos(refs, self.aud, self.fallos)

    def test_todos_fallan_no_presenta_metricas_cero_como_si_hubiera_predicciones(self):
        r = comparar_con_fallos(self.refs, [], [fallo(x) for x in self.refs])
        self.assertIsNone(r["clasificacion_sobre_salidas_validas"])
        self.assertEqual(r["cobertura_auditoria"]["fallos_validacion"], 4)
        self.assertEqual(r["cobertura_auditoria"]["tasa_valida"], 0)

    def test_matrices_csv_excluyen_fallo_y_markdown_explica_denominadores(self):
        r = comparar_con_fallos(self.refs, self.aud, self.fallos)
        with tempfile.TemporaryDirectory() as td:
            destinos = exportar_con_cobertura(Path(td), "natural", r, "prueba")
            with destinos[0].open() as f:
                filas = list(csv.reader(f))
            self.assertEqual(sum(int(x) for fila in filas[1:] for x in fila[1:]), 3)
            texto = destinos[-1].read_text()
            self.assertIn("Total original: **4**", texto)
            self.assertIn("Fallos de validación: **1**", texto)
            self.assertIn("exclusivamente auditorías válidas", texto)
            vacio = comparar_con_fallos(self.refs, [], [fallo(x) for x in self.refs])
            exportar_con_cobertura(Path(td), "natural", vacio, "prueba")
            self.assertIn("métricas de clasificación son no aplicables", destinos[-1].read_text())


if __name__ == "__main__":
    unittest.main()
