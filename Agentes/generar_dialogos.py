"""Genera respuestas naturales raw; nunca crea respuestas controladas ni etiquetas."""
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import json
from ChromaDB.rag import recuperar_recuerdos
from Agentes.generador import PROMPT_GENERADOR, generar_respuesta, preparar_entrada_generador
from Agentes.metricas import caso_de, evidencia_completa, resumen_recuperacion
from experimento import (
    MEMORIAS, PROYECTO, argumentos, bloqueo, cargar_configuracion, carpeta_ejecucion,
    escribir_json, escribir_jsonl, guardar_llamada, leer_jsonl, registrar_etapa, rutas_dataset,
)


def evidencia_recuperada(ids, evidencias):
    # Evidence Hit@k: al menos una evidencia de referencia entre las recuperadas.
    return bool(set(ids) & set(evidencias)) if evidencias else None


def resumen_evidencia(registros, k, total_esperado):
    evaluables = [r["evidence_hit"] for r in registros if r["evidence_hit"] is not None]
    resumen = {
        "metrica": f"Evidence Hit@{k}",
        "preguntas_procesadas": len(registros), "preguntas_esperadas": total_esperado,
        "ejecucion_completa": len(registros) == total_esperado,
        "evaluables": len(evaluables), "sin_evidencia_directa": len(registros) - len(evaluables),
        "aciertos": sum(evaluables),
        "tasa": sum(evaluables) / len(evaluables) if evaluables else None,
    }
    resumen["evidencia_completa_contexto"] = resumen_recuperacion(registros)
    casos = sorted({caso_de(r) for r in registros})
    resumen["por_caso"] = [{"caso_id": c, **resumen_recuperacion([r for r in registros if caso_de(r) == c])} for c in casos]
    return resumen


def generar_dialogos(config):
    entrada, referencias = rutas_dataset(config)
    preguntas = leer_jsonl(entrada)
    refs = json.loads(referencias.read_text(encoding="utf-8"))
    memorias = {m["memoria_id"]: m for m in json.loads(MEMORIAS.read_text(encoding="utf-8"))}
    # Las evidencias sirven solo para diagnóstico; no se entregan al generador.
    for pregunta in preguntas:
        ref = refs[pregunta["pregunta_id"]]
        if pregunta["pregunta"] != ref["pregunta"]:
            raise ValueError("La referencia y la pregunta no coinciden")
        for ident in ref["evidencias_referencia_ids"]:
            if (ident not in memorias or memorias[ident]["npc_id"] != pregunta["npc_id"]
                    or memorias[ident]["adquirido_en"] > pregunta["momento_narrativo"]):
                raise ValueError(f"Evidencia no disponible para {pregunta['pregunta_id']}: {ident}")
    carpeta = carpeta_ejecucion(config)
    with bloqueo(carpeta):
        registrar_etapa(config, "generacion", [entrada, referencias],
                        {"generador": PROMPT_GENERADOR})
        destino = carpeta / "raw" / "respuestas_rag.jsonl"
        registros = leer_jsonl(destino) if destino.exists() else []
        procesadas = {r["pregunta_id"] for r in registros}
        if not procesadas <= {p["pregunta_id"] for p in preguntas}:
            raise ValueError("El archivo de salida contiene preguntas ajenas al conjunto")
        for pregunta in preguntas:
            ident = pregunta["pregunta_id"]
            if ident in procesadas:
                continue
            recuerdos = recuperar_recuerdos(
                pregunta["npc_id"], pregunta["pregunta"], pregunta["momento_narrativo"], config=config,
            )
            contexto = preparar_entrada_generador(
                pregunta["npc_id"], pregunta["pregunta"], recuerdos, pregunta["momento_narrativo"],
            )
            respuesta = generar_respuesta(
                pregunta["npc_id"], pregunta["pregunta"], recuerdos, pregunta["momento_narrativo"], config=config,
                registrar=lambda mensaje: guardar_llamada(carpeta, "generacion", ident, mensaje),
            )
            ids = [r["memoria_id"] for r in recuerdos]
            evidencia = refs[ident]["evidencias_referencia_ids"]
            ids_contexto = ids + [m["memoria_id"] for m in contexto["actualizaciones"]]
            registros.append({
                "pregunta_id": ident, "caso_id": caso_de(pregunta), "npc": pregunta["npc_id"], "pregunta": pregunta["pregunta"],
                "momento_narrativo": pregunta["momento_narrativo"], "respuesta": respuesta,
                "recuerdos_id": ids, "recuerdos_recuperados": recuerdos,
                "actualizaciones_id": [m["memoria_id"] for m in contexto["actualizaciones"]],
                "contexto_generador": contexto,
                "evidencias_referencia_ids": evidencia,
                "evidence_hit": evidencia_recuperada(ids, evidencia),
                "evidencia_completa_contexto": evidencia_completa(ids_contexto, evidencia),
                "origen": "generacion_natural", "ejecucion": config["ejecucion"],
                "condicion_rag": "temporal_con_vigencia",
            })
            escribir_jsonl(destino, registros)
            procesadas.add(ident)
            print(f"{ident}: guardada")
        resumen = resumen_evidencia(registros, config["rag"]["k"], len(preguntas))
        escribir_json(carpeta / "metricas" / "rag.json", resumen)
        print(json.dumps(resumen, ensure_ascii=False, indent=2))


def generar_dialogos_desarollo():
    config = cargar_configuracion()
    if config["conjunto"] != "desarrollo":
        raise ValueError("Esta función es solo para desarrollo; usa generar_dialogos(config)")
    generar_dialogos(config)


def recalcular_metricas(config):
    """Actualiza solo métricas de una ejecución completa, sin llamar al modelo.

    Conserva las salidas originales en respaldo_metricas y registra una etapa
    separada para no alterar el manifiesto de la generación original.
    """
    entrada, referencias = rutas_dataset(config)
    preguntas = {p["pregunta_id"]: p for p in leer_jsonl(entrada)}
    refs = json.loads(referencias.read_text(encoding="utf-8"))
    carpeta = carpeta_ejecucion(config)
    with bloqueo(carpeta):
        destino = carpeta / "raw/respuestas_rag.jsonl"
        registros = leer_jsonl(destino)
        if len(registros) != len(preguntas) or {r["pregunta_id"] for r in registros} != set(preguntas):
            raise ValueError("Completa la generación antes de recalcular sus métricas")
        for r in registros:
            p = preguntas[r["pregunta_id"]]
            if (r["npc"], r["pregunta"], r["momento_narrativo"]) != (
                p["npc_id"], p["pregunta"], p["momento_narrativo"]
            ) or r["evidencias_referencia_ids"] != refs[r["pregunta_id"]]["evidencias_referencia_ids"]:
                raise ValueError("La respuesta guardada no coincide con la pregunta o referencia")
        respaldo = carpeta / "respaldo_metricas"
        original = respaldo / "respuestas_rag.jsonl"
        if not original.exists():
            escribir_jsonl(original, registros)
        ruta_resumen = carpeta / "metricas/rag.json"
        if ruta_resumen.exists() and not (respaldo / "rag.json").exists():
            escribir_json(respaldo / "rag.json", json.loads(ruta_resumen.read_text(encoding="utf-8")))
        registrar_etapa(config, "metricas_recuperacion_simplificadas", [original, entrada, referencias])
        for r in registros:
            r.pop("criterio_evaluacion", None)
            r.pop("metricas_recuperacion", None)
            r["evidencia_completa_contexto"] = evidencia_completa(
                r["recuerdos_id"] + r.get("actualizaciones_id", []), r["evidencias_referencia_ids"],
            )
        escribir_jsonl(destino, registros)
        resumen = resumen_evidencia(registros, config["rag"]["k"], len(preguntas))
        escribir_json(ruta_resumen, resumen)
        print(json.dumps(resumen, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argumentos("Generar respuestas naturales y medir recuperación")
    parser.add_argument("--solo-metricas", action="store_true", help="Recalcular métricas de respuestas existentes sin llamar al modelo")
    args = parser.parse_args()
    config = cargar_configuracion(args.config)
    if args.solo_metricas:
        recalcular_metricas(config)
    else:
        generar_dialogos(config)
