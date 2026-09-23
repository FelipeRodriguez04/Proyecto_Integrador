"""Genera respuestas naturales raw; nunca crea respuestas controladas ni etiquetas."""
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import json
from ChromaDB.rag import recuperar_recuerdos
from Agentes.generador import PROMPT_GENERADOR, generar_respuesta
from experimento import (
    MEMORIAS, PROYECTO, argumentos, bloqueo, cargar_configuracion, carpeta_ejecucion,
    escribir_json, escribir_jsonl, guardar_llamada, leer_jsonl, registrar_etapa,
)


def evidencia_recuperada(ids, evidencias):
    # Es la definición binaria solicitada por Ricardo (también llamada Hit@k).
    return bool(set(ids) & set(evidencias)) if evidencias else None


def resumen_evidencia(registros, k, total_esperado):
    evaluables = [r["evidence_hit"] for r in registros if r["evidence_hit"] is not None]
    return {
        "metrica": f"Evidence Recall@{k} (al menos una evidencia; Hit@{k})",
        "preguntas_procesadas": len(registros), "preguntas_esperadas": total_esperado,
        "ejecucion_completa": len(registros) == total_esperado,
        "evaluables": len(evaluables), "sin_evidencia_directa": len(registros) - len(evaluables),
        "aciertos": sum(evaluables),
        "tasa": sum(evaluables) / len(evaluables) if evaluables else None,
    }


def generar_dialogos(config):
    entrada = PROYECTO / "Casos_y_Preguntas" / f"entradas_generador_{config['conjunto']}.jsonl"
    referencias = PROYECTO / "Casos_y_Preguntas" / "referencias_preguntas.json"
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
            respuesta = generar_respuesta(
                pregunta["npc_id"], pregunta["pregunta"], recuerdos, config=config,
                registrar=lambda mensaje: guardar_llamada(carpeta, "generacion", ident, mensaje),
            )
            ids = [r["memoria_id"] for r in recuerdos]
            evidencia = refs[ident]["evidencias_referencia_ids"]
            registros.append({
                "pregunta_id": ident, "npc": pregunta["npc_id"], "pregunta": pregunta["pregunta"],
                "momento_narrativo": pregunta["momento_narrativo"], "respuesta": respuesta,
                "recuerdos_id": ids, "recuerdos_recuperados": recuerdos,
                "evidencias_referencia_ids": evidencia,
                "evidence_hit": evidencia_recuperada(ids, evidencia),
                "origen": "generacion_natural", "ejecucion": config["ejecucion"],
                "condicion_rag": "temporal",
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


if __name__ == "__main__":
    args = argumentos("Generar respuestas naturales y medir recuperación").parse_args()
    generar_dialogos(cargar_configuracion(args.config))
