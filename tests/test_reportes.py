from collections import Counter
from copy import deepcopy
import csv
import json
from pathlib import Path
import tempfile
import unittest

from Agentes.exportar_reportes import exportar_matrices, matrices_confusion
from Agentes.metricas import CATEGORIAS, deteccion
from Agentes.verificar_integracion import ejecutar_simulaciones
from experimento import cargar_configuracion


class ReportesTests(unittest.TestCase):
    def resumen(self):
        pares = [("ninguna", "ninguna"), ("ninguna", "fuga_temporal"),
                 ("fuga_temporal", "ninguna"), ("fuga_temporal", "certeza_excesiva"),
                 ("conocimiento_imposible", "conocimiento_imposible")]
        return {"total": len(pares), "deteccion": deteccion(pares),
                "confusion_categorias": [{"referencia": r, "auditor": p, "n": n}
                                         for (r, p), n in Counter(pares).items()]}

    def test_orientacion_y_confusion_de_categoria_sin_error_binario(self):
        binaria, categorias = matrices_confusion(self.resumen())
        self.assertEqual(binaria, [[1, 1], [1, 2]])
        self.assertEqual(len(categorias), 6)
        self.assertTrue(all(len(fila) == 6 for fila in categorias))
        self.assertEqual(categorias[CATEGORIAS.index("fuga_temporal")][CATEGORIAS.index("certeza_excesiva")], 1)
        self.assertEqual(sum(map(sum, categorias)), 5)

    def test_rechaza_matrices_incoherentes_o_categorias_desconocidas(self):
        for cambio in ("binaria", "total", "categoria", "negativo"):
            r = deepcopy(self.resumen())
            if cambio == "binaria":
                r["deteccion"]["confusion_binaria"]["tp"] += 1
            elif cambio == "total":
                r["total"] += 1
            elif cambio == "categoria":
                r["confusion_categorias"][0]["auditor"] = "otra"
            else:
                r["confusion_categorias"][0]["n"] = -1
            with self.subTest(cambio=cambio), self.assertRaises(ValueError):
                matrices_confusion(r)

    def test_csv_y_markdown_conservan_conteos_y_seis_clases(self):
        with tempfile.TemporaryDirectory() as tmp:
            rutas = exportar_matrices(Path(tmp), "natural", self.resumen(), "desarrollo")
            self.assertEqual(len(rutas), 3)
            with rutas[0].open() as f:
                filas = list(csv.reader(f))
            self.assertEqual(filas[1], ["Sin inconsistencia", "1", "1"])
            self.assertEqual(filas[2], ["Con inconsistencia", "1", "2"])
            with rutas[1].open() as f:
                self.assertEqual(len(list(csv.reader(f))), 7)
            texto = rutas[2].read_text()
            self.assertIn("Filas: referencia humana", texto)
            self.assertIn("desarrollo", texto)

    def test_simulaciones_registran_agotamiento_reanudacion_y_fallos_de_formato(self):
        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp) / "simulaciones"
            resultados = ejecutar_simulaciones(cargar_configuracion(), destino)
            por_nombre = {r["escenario"]: r for r in resultados}
            self.assertEqual(len(resultados), 5)
            self.assertEqual(por_nombre["agotamiento"]["estado"], "agotada")
            self.assertEqual(por_nombre["agotamiento"]["intentos"], 3)
            for nombre in ("interrupcion_reparador", "interrupcion_reauditoria"):
                self.assertEqual(por_nombre[nombre]["estado"], "aceptada_por_auditor")
                self.assertTrue((destino / nombre / "interrupcion.json").exists())
            for nombre in ("formato_auditor", "formato_reparador"):
                self.assertEqual(por_nombre[nombre]["estado"], "error")
                self.assertIsNone(por_nombre[nombre]["respuesta_entregada"])
            for r in resultados:
                traza = json.loads((Path(r["carpeta"]) / "interaccion.json").read_text())
                self.assertTrue(traza["simulada"])
                self.assertEqual(traza["origen"], "verificacion_tecnica_simulada")
            with self.assertRaises(ValueError):
                ejecutar_simulaciones(cargar_configuracion(), destino)
