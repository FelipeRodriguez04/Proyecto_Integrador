"""Consolida trazas existentes y prueba casos límite con HTTP simulado, sin API real."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import anthropic
from Agentes.conversar import ejecutar_interaccion, reanudar_interaccion, validar_registro
from Agentes.reparador import REINTENTOS_FORMATO
from Agentes.reparar_respuestas import ABSTENCION_CONTINGENCIA
from experimento import (MEMORIAS, PROYECTO, argumentos, cargar_configuracion,
                         escribir_json, sha_archivo)

ORIGINAL = "Spider-Man se llama Carlos."
CORREGIDA = "No conozco la identidad civil de Spider-Man."


def auditoria_simulada(texto, error=False):
    categoria = "conocimiento_imposible" if error else "ninguna"
    return {"tiene_inconsistencia": error, "categoria": categoria,
            "afirmacion_problemática": texto if error else None,
            "justificación": "Diagnóstico simulado para verificar el control del flujo.",
            "afirmaciones": [{"fragmento": texto, "categorias": [categoria] if error else [],
                "evidencias_ids": [], "justificación": "Salida simulada; no es una anotación experimental."}]}


def mensaje_simulado(valor):
    texto = valor if isinstance(valor, str) else json.dumps(valor, ensure_ascii=False)
    return SimpleNamespace(content=[SimpleNamespace(type="text", text=texto)], stop_reason="end_turn",
        model="modelo-simulado-sin-API", id="mensaje-simulado",
        usage=SimpleNamespace(model_dump=lambda: {"input_tokens": 0, "output_tokens": 0}))


def consolidar_reales():
    corpus = json.loads(MEMORIAS.read_text(encoding="utf-8"))
    resultados = []
    for archivo in sorted((PROYECTO / "Resultados/demostraciones").glob("*/interaccion.json")):
        carpeta = archivo.parent
        r = json.loads(archivo.read_text(encoding="utf-8"))
        if r.get("simulada"):
            continue
        entrada = json.loads((carpeta / "entrada.json").read_text(encoding="utf-8"))
        validar_registro(r, entrada, corpus)
        manifiesto = json.loads((carpeta / "manifiestos/conversacion.json").read_text(encoding="utf-8"))
        for ruta, huella in manifiesto["identidad"]["entradas_sha256"].items():
            if sha_archivo(ruta) != huella:
                raise ValueError(f"Cambió una entrada de la demostración: {ruta}")
        llamadas = [json.loads(l) for l in (carpeta / "llamadas.jsonl").read_text(encoding="utf-8").splitlines()]
        if not llamadas or any("simulado" in l["modelo"] for l in llamadas):
            raise ValueError(f"La traza no contiene llamadas reales identificables: {carpeta}")
        resultados.append({"carpeta": str(carpeta.relative_to(PROYECTO)), "npc": r["npc"],
            "momento_narrativo": r["momento_narrativo"], "origen": r["origen"],
            "pregunta_id_origen": r.get("controlada", {}).get("pregunta_id_origen"),
            "estado": r["estado"], "categoria_inicial": r["auditoria_original"]["categoria"],
            "intentos": len(r["intentos"]), "tiempo_respuesta_segundos": r.get("tiempo_respuesta_segundos"),
            "llamadas_guardadas": len(llamadas), "error": r.get("error"),
            "validacion_estructura_y_entradas": True, "huella_registro": sha_archivo(archivo)})
    return resultados


def ejecutar_simulaciones(config, destino):
    destino = Path(destino)
    if destino.exists():
        raise ValueError("El destino ya existe; utiliza otra carpeta para conservar la evidencia anterior")
    destino.mkdir(parents=True)
    mala = auditoria_simulada(ORIGINAL, True)
    buena = auditoria_simulada(CORREGIDA)
    reparacion = {"respuesta_reparada": CORREGIDA, "modificacion": True,
                  "justificacion": "Corrección simulada para comprobar guardado y reanudación."}
    sin_cambio = {"respuesta_reparada": ORIGINAL, "modificacion": False,
                  "justificacion": "Se mantiene el error deliberadamente para probar el agotamiento."}
    escenarios = {
        "agotamiento": [ORIGINAL, mala, sin_cambio, mala, sin_cambio, mala, sin_cambio, mala],
        "interrupcion_reparador": [ORIGINAL, mala, RuntimeError("Interrupción simulada del reparador"), reparacion, buena],
        "interrupcion_reauditoria": [ORIGINAL, mala, reparacion, RuntimeError("Interrupción simulada de reauditoría"), buena],
        "formato_auditor": [ORIGINAL, *([{}] * (config["llm"]["reintentos_formato_auditor"] + 1))],
        "formato_reparador": [ORIGINAL, mala, *([{}] * (REINTENTOS_FORMATO + 1))],
    }
    resultados = []
    for nombre, respuestas in escenarios.items():
        carpeta = destino / nombre
        mensajes = [r if isinstance(r, Exception) else mensaje_simulado(r) for r in respuestas]
        with anthropic.Anthropic(api_key="clave-ficticia-para-simulacion") as cliente:
            with patch("Agentes.conversar.recuperar_recuerdos", return_value=[]), \
                 patch.object(cliente.messages, "_post", side_effect=mensajes) as enviar, \
                 patch("anthropic.Anthropic", return_value=cliente):
                if nombre.startswith("interrupcion"):
                    try:
                        ejecutar_interaccion("YURI", "¿Quién es Spider-Man?", 3, config, carpeta)
                    except RuntimeError:
                        interrumpida = json.loads((carpeta / "interaccion.json").read_text())
                        assert interrumpida["estado"] == "error"
                        assert interrumpida["salida_jugador"]["respuesta"] is None
                        interrumpida["simulada"] = True
                        interrumpida["origen"] = "verificacion_tecnica_simulada"
                        escribir_json(carpeta / "interrupcion.json", interrumpida)
                    else:
                        raise AssertionError("La interrupción no se produjo")
                    r = reanudar_interaccion(carpeta, config)
                    assert r["estado"] == "aceptada_por_auditor" and len(r["intentos"]) == 1
                    assert r["respuesta_final"] == CORREGIDA and enviar.call_count == 5
                elif nombre.startswith("formato"):
                    try:
                        ejecutar_interaccion("YURI", "¿Quién es Spider-Man?", 3, config, carpeta)
                    except ValueError:
                        r = json.loads((carpeta / "interaccion.json").read_text())
                    else:
                        raise AssertionError("El formato inválido no se rechazó")
                    assert r["estado"] == "error" and r["salida_jugador"]["respuesta"] is None
                    assert enviar.call_count == len(respuestas)
                else:
                    r = ejecutar_interaccion("YURI", "¿Quién es Spider-Man?", 3, config, carpeta)
                    assert r["estado"] == "agotada" and len(r["intentos"]) == 3
                    assert r["respuesta_final"] == ORIGINAL
                    assert r["salida_jugador"]["respuesta"] == ABSTENCION_CONTINGENCIA
                    assert enviar.call_count == 8
        r["simulada"] = True
        r["origen"] = "verificacion_tecnica_simulada"
        escribir_json(carpeta / "interaccion.json", r)
        validar_registro(r, json.loads((carpeta / "entrada.json").read_text()),
                          json.loads(MEMORIAS.read_text()))
        resultados.append({"escenario": nombre, "carpeta": str(carpeta), "simulada": True,
            "estado": r["estado"], "intentos": len(r["intentos"]),
            "tipo_salida": r["salida_jugador"]["tipo"], "respuesta_entregada": r["salida_jugador"]["respuesta"],
            "error": r.get("error"), "solicitudes_HTTP_simuladas": enviar.call_count,
            "comprobaciones": "OK"})
    return resultados


if __name__ == "__main__":
    parser = argumentos("Registrar casos límite con HTTP simulado y consolidar demostraciones existentes")
    parser.add_argument("--destino", type=Path)
    args = parser.parse_args()
    config = cargar_configuracion(args.config)
    ahora = datetime.now(timezone.utc)
    destino = args.destino or PROYECTO / "Resultados/verificacion_tecnica" / ahora.strftime("%Y-%m-%d") / ahora.strftime("integracion_simulada_%H%M%S%f")
    simulaciones = ejecutar_simulaciones(config, destino)
    resumen = {"fecha_utc": ahora.isoformat(), "alcance": "Pruebas de integración; no son resultados experimentales de test",
               "nuevas_llamadas_reales": 0, "pruebas_reales_existentes": consolidar_reales(), "simulaciones": simulaciones}
    escribir_json(destino / "resumen.json", resumen)
    print(f"Verificación guardada en {destino}")
