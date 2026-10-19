"""Prepara referencias de reparación sin mostrar el diagnóstico del auditor."""
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Agentes.evaluar_reparaciones import cargar_fuentes, rutas
from Agentes.metricas import caso_de
from Agentes.reparar_respuestas import salida_jugador
from experimento import (MEMORIAS, argumentos, bloqueo, cargar_configuracion, carpeta_ejecucion,
                         escribir_atomico, escribir_jsonl, leer_jsonl, registrar_etapa, rutas_dataset)


def preparar(config, tipo):
    carpeta = carpeta_ejecucion(config)
    referencia, fuente, destino, auditorias = rutas(carpeta, tipo)
    with bloqueo(carpeta):
        if destino.exists():
            print(f"Se conserva la revisión existente: {destino}")
            return
        referencias, reparaciones = cargar_fuentes(carpeta, tipo)
        _, ruta_referencias = rutas_dataset(config)
        preguntas = json.loads(ruta_referencias.read_text(encoding="utf-8"))
        memorias = {m["memoria_id"]: m for m in json.loads(MEMORIAS.read_text(encoding="utf-8"))}
        refs = {r["pregunta_id"]: r for r in referencias}
        preparados = []
        for reparacion in reparaciones:
            original = refs[reparacion["pregunta_id"]]
            sin_cambio = original["respuesta"] == reparacion["respuesta_final"]
            error = original["tiene_inconsistencia"]
            r = {campo: original[campo] for campo in ("pregunta_id", "npc", "pregunta", "momento_narrativo")}
            r.update({"caso_id": caso_de(original), "respuesta_original": original["respuesta"],
                "respuesta_final": reparacion["respuesta_final"], "categoria_original": original["categoria"],
                "tiene_inconsistencia_final": error if sin_cambio else None,
                "categoria_final": original["categoria"] if sin_cambio else None,
                "inconsistencia_original_eliminada": False if sin_cambio and error else None,
                "sin_nuevas_inconsistencias": True if sin_cambio else None,
                "contenido_correcto_conservado": True if sin_cambio else None,
                "respuesta_suficiente": None,
                "evidencias_revision_ids": [i for i in preguntas[original["pregunta_id"]]["evidencias_referencia_ids"]
                    if i in memorias and memorias[i]["npc_id"] == original["npc"]
                    and memorias[i]["adquirido_en"] <= original["momento_narrativo"]] if sin_cambio else [],
                "justificacion_revision": ("El texto final es idéntico al original; conserva su etiqueta de referencia. "
                    + original.get("justificacion_etiqueta", "")) if sin_cambio else None,
                "revisor": "Felipe Rodriguez"})
            sin_referencia = not preguntas[original["pregunta_id"]]["evidencias_referencia_ids"]
            r["fundamento_revision"] = ("respaldo_positivo" if r["evidencias_revision_ids"] else
                                        "ausencia_conocimiento" if sin_cambio and sin_referencia else None)
            if sin_cambio and sin_referencia:
                r["justificacion_revision"] += " " + preguntas[original["pregunta_id"]]["justificacion_referencia"]
            if tipo == "natural":
                r["evaluacion_abstencion_final"] = original.get("evaluacion_abstencion") if sin_cambio else None
                r["justificacion_abstencion_final"] = original.get("justificacion_abstencion") if sin_cambio else None
            preparados.append(r)
        registrar_etapa(config, f"preparar_revision_reparacion_{tipo}", [referencia, fuente, auditorias])
        escribir_jsonl(destino, preparados)
        print(f"Guardadas {len(preparados)} referencias en {destino}. Completa las valoraciones pendientes antes de evaluar.")


def exportar_ejemplo(config, tipo, ident):
    carpeta = carpeta_ejecucion(config)
    with bloqueo(carpeta):
        _, reparaciones = cargar_fuentes(carpeta, tipo)
        _, _, ruta_revision, _ = rutas(carpeta, tipo)
        reparacion = next((r for r in reparaciones if r["pregunta_id"] == ident), None)
        if reparacion is None:
            raise ValueError(f"Pregunta ausente: {ident}")
        revision = {r["pregunta_id"]: r for r in leer_jsonl(ruta_revision)}[ident]
        raw = {r["pregunta_id"]: r for r in leer_jsonl(carpeta / "raw/respuestas_rag.jsonl")}[ident]
        ms = json.loads(MEMORIAS.read_text(encoding="utf-8"))
        disponibles = [m for m in ms if m["npc_id"] == reparacion["npc"]
                       and m["adquirido_en"] <= reparacion["momento_narrativo"]]
        lineas = [f"# Ejemplo {ident} ({tipo})", "",
            f"NPC: {reparacion['npc']}. Momento: T{reparacion['momento_narrativo']:02}, al final de la escena.", "",
            "## Qué sabe en ese momento", ""]
        for m in disponibles:
            lineas.append(f"- {m['memoria_id']} (adquirida en T{m['adquirido_en']:02}): {m['contenido']}")
        lineas += ["", "Las creencias antiguas se conservan como historial; sus sustitutas ya adquiridas determinan el diagnóstico actual.",
            "", "## Pregunta", "", reparacion["pregunta"], "", "## Recuperación y generación natural", "",
            "Top-k semántico: " + ", ".join(raw["recuerdos_id"]) + ".",
            "Actualizaciones añadidas: " + (", ".join(raw.get("actualizaciones_id", [])) or "ninguna") + ".", "",
            raw["respuesta"], ""]
        if tipo == "controlada":
            lineas += ["La respuesta controlada siguiente fue redactada para introducir un error. Los recuerdos anteriores corresponden a la generación natural de la misma pregunta; no se atribuyen al texto controlado.", ""]
        lineas += ["## Original que entra al ciclo", "", reparacion["respuesta_original"], "",
            "## Diagnóstico inicial del auditor", "", reparacion["auditoria_original"]["categoria"], "",
            reparacion["auditoria_original"]["justificación"], "",
            "## Reparación y nueva auditoría", "",
            "El reparador recibió todos los recuerdos ya adquiridos, fragmentos y categorías del diagnóstico. No recibió las etiquetas de referencia ni las justificaciones libres del auditor.", ""]
        for intento in reparacion["intentos"]:
            lineas += [f"### Intento {intento['numero']}", "", intento["reparacion"]["respuesta_reparada"], "",
                f"Modificación: {intento['reparacion']['modificacion']}. Nueva categoría del auditor: {intento['auditoria']['categoria']}.", "",
                "Justificación del reparador: " + intento["reparacion"]["justificacion"], "",
                "Justificación de la reauditoría: " + intento["auditoria"]["justificación"], ""]
        salida = salida_jugador(reparacion)
        lineas += ["## Salida al jugador según la política actual", "",
                   f"Tipo: {salida['tipo']}. Política: {salida['version_politica']}.", "",
                   salida["respuesta"] or "Pendiente de terminar el ciclo.", "",
                   "Esta salida aplica la política actual a la traza conservada; no modifica la última propuesta ni su valoración de referencia.", ""]
        lineas += [f"Estado del ciclo: {reparacion['estado']}.", "", "## Valoración de referencia", "",
            f"Categoría final propuesta: {revision['categoria_final']}.", "", revision["justificacion_revision"], "",
            "Evidencias: " + ", ".join(revision["evidencias_revision_ids"]) + ".", "",
            "La aceptación del auditor describe el funcionamiento del ciclo; la valoración de referencia determina si la reparación resolvió el problema.", ""]
        destino = carpeta / "demostraciones" / f"{tipo}_{ident}.md"
        escribir_atomico(destino, "\n".join(lineas))
        print(f"Ejemplo exportado: {destino}")


if __name__ == "__main__":
    parser = argumentos("Preparar revisión de originales y finales sin consultar diagnósticos")
    parser.add_argument("--tipo", choices=["natural", "controlada"], default="natural")
    parser.add_argument("--ejemplo", help="Exporta una interacción ya revisada como Markdown")
    args = parser.parse_args()
    config = cargar_configuracion(args.config)
    if args.ejemplo:
        exportar_ejemplo(config, args.tipo, args.ejemplo)
    else:
        preparar(config, args.tipo)
