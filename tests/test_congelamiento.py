from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from Agentes.congelar_experimento import (crear_congelamiento, inventario_archivos,
                                         verificar_congelamiento)
from Agentes.reparar_respuestas import reparar_archivo
from experimento import PROYECTO, cargar_configuracion, registrar_etapa


class CongelamientoTests(unittest.TestCase):
    def setUp(self):
        self.config = cargar_configuracion(PROYECTO / "configuracion_prueba.json")
        # Crear registros temporales de prueba no debe depender de que la
        # evaluación final ya tenga resultados en la carpeta del usuario.
        self.config["ejecucion"] = "prueba_unittest_" + uuid4().hex

    def test_registro_identifica_archivos_prompts_y_split_sin_ejecutar_test(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "registro.json"
            r = crear_congelamiento(self.config, ruta)
            self.assertEqual(verificar_congelamiento(self.config, ruta), r)
            self.assertEqual(r["identidad"]["dataset"]["prueba"]["preguntas"], 180)
            self.assertEqual(r["identidad"]["dataset"]["prueba"]["referencias_vacias"], 20)
            self.assertEqual(r["identidad"]["reparacion"]["max_intentos"], 3)
            self.assertEqual(len(r["identidad"]["prompts"]), 3)
            self.assertTrue(all(len(v["sha256"]) == 64 for v in r["identidad"]["prompts"].values()))
            self.assertFalse(any(p.startswith("Resultados/") or p.startswith(".env")
                                 for p in r["identidad"]["archivos_sha256"]))
            with self.assertRaises(ValueError):
                crear_congelamiento(self.config, ruta)

    def test_cambio_de_codigo_datos_archivos_o_configuracion_se_rechaza(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "registro.json"
            crear_congelamiento(self.config, ruta)
            for nombre in ("Agentes/generador.py", "Casos_y_Preguntas/referencias_preguntas.json", "Agentes/nuevo.py"):
                alterados = inventario_archivos()
                alterados[nombre] = "0" * 64
                with self.subTest(archivo=nombre), patch("Agentes.congelar_experimento.inventario_archivos", return_value=alterados):
                    with self.assertRaises(ValueError):
                        verificar_congelamiento(self.config, ruta)
            cambiada = deepcopy(self.config)
            cambiada["llm"]["temperatura"] = 0.5
            with self.assertRaises(ValueError):
                verificar_congelamiento(cambiada, ruta)

    def test_registro_alterado_o_ausente_se_rechaza(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "registro.json"
            with self.assertRaises(ValueError):
                verificar_congelamiento(self.config, ruta)
            r = crear_congelamiento(self.config, ruta)
            r["identidad"]["reparacion"]["max_intentos"] = 1
            ruta.write_text(json.dumps(r))
            with self.assertRaises(ValueError):
                verificar_congelamiento(self.config, ruta)

    def test_etapa_de_prueba_verifica_congelamiento_antes_de_escribir(self):
        with patch("Agentes.congelar_experimento.verificar_congelamiento", side_effect=ValueError("Versión distinta")) as verificar, \
             patch("experimento.carpeta_ejecucion") as carpeta:
            with self.assertRaises(ValueError):
                registrar_etapa(self.config, "generacion", [])
            verificar.assert_called_once_with(self.config)
            carpeta.assert_not_called()

    def test_no_se_reducen_las_tres_rondas_del_experimento_final(self):
        with patch("Agentes.reparar_respuestas.carpeta_ejecucion") as carpeta:
            with self.assertRaises(ValueError):
                reparar_archivo(self.config, "natural", max_intentos=1)
            carpeta.assert_not_called()
