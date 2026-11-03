"""Revisión humana y evaluación de propuestas, incluidos originales por fallo."""
from collections import Counter
import json
from pathlib import Path

from Agentes.evaluar_reparaciones import resumir, rutas
from Agentes.metricas import caso_de, resumen_abstencion
from Agentes.reparar_respuestas import TERMINADOS
from Herramientas.evaluar_con_fallos import por_identificador, verificar_huellas
from Herramientas.reparar_con_fallos import (
    VERSION, cargar_entradas, listo_para_revision, validar_registro,
)
from experimento import (
    argumentos, bloqueo, cargar_configuracion, carpeta_ejecucion, escribir_json,
    escribir_jsonl, huella, leer_jsonl, registrar_etapa, rutas_dataset, sha_archivo, validar_etiqueta,
)


def cargar_fuentes(config, tipo):
    carpeta = carpeta_ejecucion(config)
    referencia, fuente, _, _ = rutas(carpeta, tipo)
    referencias = leer_jsonl(referencia)
    originales, auditorias, fallos, memorias, archivos = cargar_entradas(config, tipo)
    originales = por_identificador(originales, "originales")
    refs = por_identificador(referencias, "referencias")
    reparaciones = leer_jsonl(fuente)
    reps = por_identificador(reparaciones, "reparaciones")
    if refs.keys() != originales.keys() or reps.keys() != refs.keys():
        raise ValueError("Referencias y registros de reparación deben cubrir todos los originales")
    for ident, ref in refs.items():
        validar_etiqueta(ref)
        if caso_de(ref) != caso_de(originales[ident]) or any(
                ref[k] != originales[ident][k] for k in ("npc", "pregunta", "respuesta", "momento_narrativo")):
            raise ValueError(f"Referencia alterada: {ident}")
        if not listo_para_revision(reps[ident]):
            raise ValueError(f"Reparación todavía pendiente o reanudable: {ident}")
        validar_registro(reps[ident], originales[ident], auditorias.get(ident), fallos.get(ident), memorias)
    manifiesto = carpeta / "manifiestos" / f"reparacion_con_fallos_{tipo}.json"
    datos = json.loads(manifiesto.read_text())["identidad"]["prompts"]
    if datos.get("manejo_fallos") != VERSION or json.loads(datos["parametros"])["max_intentos"] != 3:
        raise ValueError("La política de reparación no coincide con el manifiesto")
    archivos += [referencia, fuente, manifiesto]
    if config["conjunto"] == "prueba":
        archivos.append(verificar_huellas(carpeta, referencia))
    return referencias, reparaciones, memorias, archivos


def preparar_fila(original, reparacion, referencia_pregunta, memorias, tipo):
    sin_cambio = original["respuesta"] == reparacion["respuesta_final"]
    error = original["tiene_inconsistencia"]
    evidencia = [i for i in referencia_pregunta["evidencias_referencia_ids"]
                 if i in memorias and memorias[i]["npc_id"] == original["npc"]
                 and memorias[i]["adquirido_en"] <= original["momento_narrativo"]] if sin_cambio else []
    r = {k: original[k] for k in ("pregunta_id", "npc", "pregunta", "momento_narrativo")}
    r.update({"caso_id": caso_de(original), "respuesta_original": original["respuesta"],
              "respuesta_final": reparacion["respuesta_final"], "categoria_original": original["categoria"],
              "tiene_inconsistencia_final": error if sin_cambio else None,
              "categoria_final": original["categoria"] if sin_cambio else None,
              "inconsistencia_original_eliminada": False if sin_cambio and error else None,
              "sin_nuevas_inconsistencias": True if sin_cambio else None,
              "contenido_correcto_conservado": True if sin_cambio else None,
              "respuesta_suficiente": None, "evidencias_revision_ids": evidencia,
              "justificacion_revision": ("El texto final es idéntico al original; conserva su etiqueta de referencia. "
                                         + original.get("justificacion_etiqueta", "")) if sin_cambio else None,
              "revisor": "Felipe Rodriguez"})
    sin_referencia = not referencia_pregunta["evidencias_referencia_ids"]
    r["fundamento_revision"] = ("respaldo_positivo" if evidencia else
                                "ausencia_conocimiento" if sin_cambio and sin_referencia else None)
    if sin_cambio and sin_referencia:
        r["justificacion_revision"] += " " + referencia_pregunta["justificacion_referencia"]
    if tipo == "natural":
        r["evaluacion_abstencion_final"] = original.get("evaluacion_abstencion") if sin_cambio else None
        r["justificacion_abstencion_final"] = original.get("justificacion_abstencion") if sin_cambio else None
    return r


def preparar(config, tipo):
    carpeta = carpeta_ejecucion(config)
    with bloqueo(carpeta):
        referencias, reparaciones, memorias, archivos = cargar_fuentes(config, tipo)
        _, _, destino, _ = rutas(carpeta, tipo)
        if destino.exists():
            print(f"Se conserva la revisión existente: {destino}")
            return leer_jsonl(destino)
        _, referencia_preguntas = rutas_dataset(config)
        preguntas = json.loads(referencia_preguntas.read_text())
        corpus = {m["memoria_id"]: m for m in memorias}
        refs = {r["pregunta_id"]: r for r in referencias}
        preparados = [preparar_fila(refs[r["pregunta_id"]], r, preguntas[r["pregunta_id"]], corpus, tipo)
                      for r in reparaciones]
        registrar_etapa(config, f"preparar_revision_con_fallos_{tipo}",
                        [*archivos, referencia_preguntas, Path(__file__)])
        escribir_jsonl(destino, preparados)
        print(f"Guardadas {len(preparados)} referencias en {destino}. Completa las valoraciones pendientes.")
        return preparados


def resumir_con_fallos(referencias, reparaciones, revisiones, memorias, conjunto):
    # La fórmula de éxito se mantiene sobre la propuesta y la valoración humana.
    # Un fallo inicial no tiene intentos, conserva su etiqueta y nunca es un éxito.
    if any(not listo_para_revision(r) for r in reparaciones):
        raise ValueError("No se evalúan ciclos todavía pendientes o reanudables")
    resumen = resumir(referencias, reparaciones, revisiones, memorias, conjunto)
    errores = [r for r in reparaciones if r["estado"] == "error"]
    total = len(reparaciones)
    iniciales = [r for r in errores if r.get("error", {}).get("etapa") == "auditoria_inicial"]
    resumen["version_manejo_fallos"] = VERSION
    resumen["cobertura_ejecucion"] = {
        "total": total, "ciclos_terminados": sum(r["estado"] in TERMINADOS for r in reparaciones),
        "errores_ejecucion": len(errores),
        "fallos_auditoria_inicial_ids": [r["pregunta_id"] for r in iniciales],
        "fallos_durante_ciclo_ids": [r["pregunta_id"] for r in errores if r not in iniciales],
        "tasa_ciclos_terminados": sum(r["estado"] in TERMINADOS for r in reparaciones) / total,
        "salidas_jugador_pendientes": [r["pregunta_id"] for r in errores],
        "estados": dict(Counter(r["estado"] for r in reparaciones)),
    }
    resumen["criterio_fallos"] = (
        "Los fallos iniciales conservan el original, no tienen diagnóstico ni intentos y no son "
        "reparaciones exitosas. Sus errores originales permanecen en el denominador de eliminación. "
        "Si un fallo ocurre durante el ciclo, se evalúa manualmente la última propuesta conservada; "
        "su corrección no implica aceptación automática, ejecución terminada ni entrega al jugador. "
        "Las salidas de cualquier ejecución con error permanecen pendientes, sin texto."
    )
    return resumen


def evaluar(config, tipo):
    carpeta = carpeta_ejecucion(config)
    with bloqueo(carpeta):
        referencias, reparaciones, memorias, archivos = cargar_fuentes(config, tipo)
        _, _, revision, _ = rutas(carpeta, tipo)
        revisiones = leer_jsonl(revision)
        resumen = resumir_con_fallos(referencias, reparaciones, revisiones, memorias, config["conjunto"])
        if tipo == "natural":
            resumen["abstencion_final"] = resumen_abstencion([
                {"evaluacion_abstencion": r.get("evaluacion_abstencion_final"),
                 "justificacion_abstencion": r.get("justificacion_abstencion_final")} for r in revisiones])
        archivos += [revision, Path(__file__)]
        identidad = huella({str(p): sha_archivo(p) for p in archivos})[:12]
        registrar_etapa(config, f"evaluacion_reparacion_con_fallos_{tipo}_{identidad}", archivos)
        resumen["archivo_referencia"] = str(revision.relative_to(carpeta))
        resumen["huella_referencia"] = sha_archivo(revision)
        destino = carpeta / "metricas" / f"reparacion_{tipo}_con_fallos.json"
        escribir_json(destino, resumen)
        print(json.dumps({"archivo": str(destino), "total": resumen["total"],
                          "cobertura_ejecucion": resumen["cobertura_ejecucion"],
                          "reparacion_exitosa": resumen["reparacion_exitosa"]}, ensure_ascii=False, indent=2))
        return resumen


if __name__ == "__main__":
    parser = argumentos("Preparar o evaluar la revisión humana de propuestas con fallos registrados")
    parser.add_argument("accion", choices=["preparar", "evaluar"])
    parser.add_argument("--tipo", choices=["natural", "controlada"], default="natural")
    args = parser.parse_args()
    funcion = preparar if args.accion == "preparar" else evaluar
    funcion(cargar_configuracion(args.config), args.tipo)
