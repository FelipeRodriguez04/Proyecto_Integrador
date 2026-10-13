"""Audita respuestas naturales o controladas sin mezclar etiquetas y predicciones."""
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Agentes.auditor import PROMPT_AUDITOR, auditar_respuesta, validar_auditoria, extraer_auditoria
from experimento import (
    PROYECTO, argumentos, bloqueo, cargar_configuracion, carpeta_ejecucion,
    escribir_jsonl, guardar_llamada, leer_jsonl, registrar_etapa, rutas_dataset,
)


def auditar_archivo(config, tipo):
    carpeta = carpeta_ejecucion(config)
    fuente = carpeta / ("raw/respuestas_rag.jsonl" if tipo == "natural" else "controladas/respuestas_controladas.jsonl")
    destino = carpeta / "auditoria" / ("auditoria_rag.jsonl" if tipo == "natural" else "auditoria_auditor.jsonl")
    etapa = f"auditoria_{tipo}_con_respuesta"
    entrada, _ = rutas_dataset(config)
    preguntas = {p["pregunta_id"]: p for p in leer_jsonl(entrada)}
    with bloqueo(carpeta):
        registros = leer_jsonl(fuente)
        if {r["pregunta_id"] for r in registros} != set(preguntas):
            raise ValueError("Completa la fuente antes de auditar; debe contener todo el conjunto")
        for registro in registros:
            p = preguntas[registro["pregunta_id"]]
            if (registro["npc"] != p["npc_id"] or registro["pregunta"] != p["pregunta"]
                    or registro["momento_narrativo"] != p["momento_narrativo"]):
                raise ValueError(f"Entrada desalineada: {registro['pregunta_id']}")
        registrar_etapa(config, etapa, [fuente, entrada], {"auditor": PROMPT_AUDITOR})
        guardadas = leer_jsonl(destino) if destino.exists() else []
        por_id = {r["pregunta_id"]: r for r in registros}
        for previa in guardadas:
            ident = previa["pregunta_id"]
            if ident not in por_id:
                raise ValueError(f"Auditoría ajena al conjunto: {ident}")
            origen = por_id[ident]
            if previa["pregunta"] != origen["pregunta"]:
                raise ValueError(f"La pregunta auditada cambió: {ident}")
            if previa.get("respuesta") != origen["respuesta"]:
                raise ValueError(f"La respuesta auditada cambió: {ident}")
            validar_auditoria(extraer_auditoria(previa), origen["respuesta"],
                             origen["npc"], origen["momento_narrativo"])
        procesadas = {r["pregunta_id"] for r in guardadas}
        for registro in registros:
            ident = registro["pregunta_id"]
            if ident in procesadas:
                continue
            # Nunca se envían etiquetas de referencia, categorías objetivo ni justificaciones humanas.
            auditoria = auditar_respuesta(
                registro["npc"], registro["pregunta"], registro["respuesta"],
                registro["momento_narrativo"], config=config,
                registrar=lambda mensaje: guardar_llamada(carpeta, etapa, ident, mensaje),
            )
            guardadas.append({"pregunta_id": ident, "pregunta": registro["pregunta"],
                              "caso_id": registro.get("caso_id", ident.rsplit("_P", 1)[0]),
                              "npc": registro["npc"], "momento_narrativo": registro["momento_narrativo"],
                              "respuesta": registro["respuesta"], **auditoria})
            escribir_jsonl(destino, guardadas)
            procesadas.add(ident)
            print(f"{ident}: {auditoria['categoria']}")
        print(f"{len(guardadas)} auditorías completas en {destino}")


def auditar_respuestas_rag():
    auditar_archivo(cargar_configuracion(), "natural")


def auditar_respuestas_auditor():
    auditar_archivo(cargar_configuracion(), "controlada")


if __name__ == "__main__":
    parser = argumentos("Auditar un conjunto de respuestas")
    parser.add_argument("--tipo", choices=["natural", "controlada"], default="natural")
    args = parser.parse_args()
    auditar_archivo(cargar_configuracion(args.config), args.tipo)
