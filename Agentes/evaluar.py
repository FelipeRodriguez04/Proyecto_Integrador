"""Acuerdo del auditor con etiquetas revisadas; no evalúa reparación."""
from collections import Counter
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import json
from Agentes.auditor import validar_auditoria
from experimento import (
    argumentos, bloqueo, cargar_configuracion, carpeta_ejecucion, escribir_json,
    leer_jsonl, registrar_etapa, validar_etiqueta,
)


def comparar(referencias, auditorias):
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
        validar_auditoria({k: pred[k] for k in (
            "tiene_inconsistencia", "categoria", "afirmacion_problemática", "justificación"
        )}, ref["respuesta"])
        booleano = ref["tiene_inconsistencia"] == pred["tiene_inconsistencia"]
        categoria = ref["categoria"] == pred["categoria"]
        coincide_booleano += booleano
        coincide_categoria += categoria
        coincide_ambos += booleano and categoria
        confusion[(ref["categoria"], pred["categoria"])] += 1
        if not (booleano and categoria):
            diferencias.append({"pregunta_id": ident, "referencia": ref["categoria"], "auditor": pred["categoria"]})
    n = len(originales)
    return {
        "total": n,
        "coinciden_inconsistencia": coincide_booleano, "tasa_inconsistencia": coincide_booleano / n,
        "coinciden_categoria": coincide_categoria, "tasa_categoria": coincide_categoria / n,
        "coinciden_ambos": coincide_ambos,
        "confusion_categorias": [{"referencia": a, "auditor": b, "n": c}
                                 for (a, b), c in sorted(confusion.items())],
        "distribucion_referencia": dict(Counter(r["categoria"] for r in referencias)),
        "diferencias": diferencias,
    }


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
            for campo in ("npc", "pregunta", "respuesta", "momento_narrativo"):
                if ref[campo] != originales[ref["pregunta_id"]][campo]:
                    raise ValueError("Las anotaciones alteraron la respuesta o su contexto original")
        for auditoria in auditorias:
            ident = auditoria["pregunta_id"]
            if ident not in referencias_por_id or auditoria["respuesta"] != referencias_por_id[ident]["respuesta"]:
                raise ValueError(f"La respuesta auditada no coincide con la anotada: {ident}")
        resumen = comparar(referencias, auditorias)
        registrar_etapa(config, f"evaluacion_{tipo}", [etiquetas, salida, fuente])
        escribir_json(carpeta / "metricas" / f"auditor_{tipo}.json", resumen)
        print(json.dumps(resumen, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argumentos("Comparar auditorías y etiquetas humanas revisadas")
    parser.add_argument("--tipo", choices=["natural", "controlada"], default="natural")
    args = parser.parse_args()
    evaluar(cargar_configuracion(args.config), args.tipo)
