"""Acuerdo del auditor con etiquetas revisadas; no evalúa reparación."""
from collections import Counter
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import json
from Agentes.auditor import validar_auditoria, extraer_auditoria
from Agentes.metricas import caso_de, deteccion, intervalos_por_caso, resumen_abstencion
from experimento import (
    argumentos, bloqueo, cargar_configuracion, carpeta_ejecucion, escribir_json,
    leer_jsonl, registrar_etapa, validar_etiqueta,
)


def comparar(referencias, auditorias, evaluar_abstencion=True):
    originales = {r["pregunta_id"]: r for r in referencias}
    predicciones = {r["pregunta_id"]: r for r in auditorias}
    if len(originales) != len(referencias) or len(predicciones) != len(auditorias):
        raise ValueError("Identificadores duplicados")
    if not originales or originales.keys() != predicciones.keys():
        raise ValueError("Las etiquetas y auditorías deben tener los mismos IDs y no estar vacías")
    coincide_booleano = coincide_categoria = coincide_ambos = 0
    confusion = Counter()
    diferencias = []
    for ident, ref in originales.items():
        validar_etiqueta(ref)
        pred = predicciones[ident]
        if pred["pregunta"] != ref["pregunta"]:
            raise ValueError(f"Preguntas desalineadas: {ident}")
        if "respuesta" in pred and pred["respuesta"] != ref["respuesta"]:
            raise ValueError(f"Respuestas desalineadas: {ident}")
        if caso_de(ref) != caso_de(pred) or any(
            campo in pred and campo in ref and pred[campo] != ref[campo]
            for campo in ("npc", "momento_narrativo")
        ):
            raise ValueError(f"Contexto o caso desalineado: {ident}")
        validar_auditoria(extraer_auditoria(pred), ref["respuesta"],
                         ref.get("npc"), ref.get("momento_narrativo"), permitir_legacy=True)
        booleano = ref["tiene_inconsistencia"] == pred["tiene_inconsistencia"]
        categoria = ref["categoria"] == pred["categoria"]
        coincide_booleano += booleano
        coincide_categoria += categoria
        coincide_ambos += booleano and categoria
        confusion[(ref["categoria"], pred["categoria"])] += 1
        if not (booleano and categoria):
            diferencias.append({"pregunta_id": ident, "referencia": ref["categoria"], "auditor": pred["categoria"]})
    n = len(originales)
    registros = [{"pregunta_id": ident, "caso_id": caso_de(ref),
                  "referencia": ref["categoria"], "prediccion": predicciones[ident]["categoria"]}
                 for ident, ref in originales.items()]
    metricas = deteccion([(r["referencia"], r["prediccion"]) for r in registros])
    def calcular(rs):
        return deteccion([(r["referencia"], r["prediccion"]) for r in rs], metricas["clases_macro_f1"])
    grupos = sorted({r["caso_id"] for r in registros})
    afirmaciones = [a for p in auditorias for a in p.get("afirmaciones", [])]
    resumen = {
        "total": n,
        "coinciden_inconsistencia": coincide_booleano, "tasa_inconsistencia": coincide_booleano / n,
        "coinciden_categoria": coincide_categoria, "tasa_categoria": coincide_categoria / n,
        "coinciden_ambos": coincide_ambos,
        "confusion_categorias": [{"referencia": a, "auditor": b, "n": c}
                                 for (a, b), c in sorted(confusion.items())],
        "distribucion_referencia": dict(Counter(r["categoria"] for r in referencias)),
        "diferencias": diferencias,
        "deteccion": metricas,
        "baseline_siempre_ninguna": sum(r["categoria"] == "ninguna" for r in referencias) / n,
        "por_caso": [{"caso_id": c, "preguntas": sum(r["caso_id"] == c for r in registros),
                      **calcular([r for r in registros if r["caso_id"] == c])} for c in grupos],
        "incertidumbre": intervalos_por_caso(registros, calcular, (
            "exactitud_categoria", "exactitud_binaria", "precision", "sensibilidad", "f1", "macro_f1"
        )),
        "detalle_afirmaciones": {
            "respuestas_con_detalle": sum("afirmaciones" in p for p in auditorias),
            "total_afirmaciones": len(afirmaciones),
            "afirmaciones_con_error": sum(bool(a["categorias"]) for a in afirmaciones),
            "categorias_detectadas": dict(Counter(c for a in afirmaciones for c in a["categorias"])),
            "alcance": "Conteos del auditor; no miden corrección por afirmación sin etiquetas humanas por afirmación",
        },
    }
    if evaluar_abstencion:
        resumen["abstencion"] = resumen_abstencion(referencias)
        def tasa_abstencion(rs):
            clases = [r.get("evaluacion_abstencion") for r in rs]
            evaluables = sum(c in ("adecuada", "innecesaria", "respuesta_sin_evidencia") for c in clases)
            return {"tasa_adecuada": clases.count("adecuada") / evaluables if evaluables else None}
        resumen["incertidumbre_abstencion"] = intervalos_por_caso(referencias, tasa_abstencion, ("tasa_adecuada",))
    return resumen


def evaluar(config, tipo):
    carpeta = carpeta_ejecucion(config)
    etiquetas = carpeta / ("anotadas/respuestas_rag.jsonl" if tipo == "natural" else "controladas/respuestas_controladas.jsonl")
    salida = carpeta / "auditoria" / ("auditoria_rag.jsonl" if tipo == "natural" else "auditoria_auditor.jsonl")
    fuente = carpeta / "raw/respuestas_rag.jsonl" if tipo == "natural" else etiquetas
    with bloqueo(carpeta):
        referencias = leer_jsonl(etiquetas)
        referencias_por_id = {r["pregunta_id"]: r for r in referencias}
        auditorias = leer_jsonl(salida)
        originales = {r["pregunta_id"]: r for r in leer_jsonl(fuente)}
        if {r["pregunta_id"] for r in referencias} != set(originales):
            raise ValueError("Las anotaciones no cubren exactamente la fuente")
        for ref in referencias:
            if caso_de(ref) != caso_de(originales[ref["pregunta_id"]]):
                raise ValueError("Las anotaciones alteraron el caso de análisis")
            for campo in ("npc", "pregunta", "respuesta", "momento_narrativo"):
                if ref[campo] != originales[ref["pregunta_id"]][campo]:
                    raise ValueError("Las anotaciones alteraron la respuesta o su contexto original")
        for auditoria in auditorias:
            ident = auditoria["pregunta_id"]
            if ident not in referencias_por_id or auditoria["respuesta"] != referencias_por_id[ident]["respuesta"]:
                raise ValueError(f"La respuesta auditada no coincide con la anotada: {ident}")
        resumen = comparar(referencias, auditorias, evaluar_abstencion=tipo == "natural")
        registrar_etapa(config, f"evaluacion_{tipo}", [etiquetas, salida, fuente])
        escribir_json(carpeta / "metricas" / f"auditor_{tipo}.json", resumen)
        print(json.dumps(resumen, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argumentos("Comparar auditorías y etiquetas humanas revisadas")
    parser.add_argument("--tipo", choices=["natural", "controlada"], default="natural")
    args = parser.parse_args()
    evaluar(cargar_configuracion(args.config), args.tipo)
