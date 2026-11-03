"""Evalúa originales y finales contra una referencia separada de las auditorías."""
from collections import Counter
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Agentes.metricas import CATEGORIAS, caso_de, resumen_abstencion
from Agentes.reparar_respuestas import TERMINADOS, validar_guardado
from Agentes.auditor import extraer_auditoria
from experimento import (MEMORIAS, argumentos, bloqueo, cargar_configuracion,
    carpeta_ejecucion, escribir_json, leer_jsonl, registrar_etapa, sha_archivo, validar_etiqueta)

CALIDAD = ("inconsistencia_original_eliminada", "sin_nuevas_inconsistencias",
           "contenido_correcto_conservado", "respuesta_suficiente")
ABSTENCIONES = {"adecuada", "innecesaria", "respuesta_sin_evidencia", "no_aplica"}
VERSION_EVALUACION = "3"


def rutas(carpeta, tipo):
    if tipo not in {"natural", "controlada"}:
        raise ValueError("Tipo desconocido")
    referencia = carpeta / ("anotadas/respuestas_rag.jsonl" if tipo == "natural"
                            else "controladas/respuestas_controladas.jsonl")
    auditorias = carpeta / "auditoria" / ("auditoria_rag.jsonl" if tipo == "natural"
                                         else "auditoria_auditor.jsonl")
    return (referencia, carpeta / "reparacion" / f"respuestas_{tipo}.jsonl",
            carpeta / "revision_reparacion" / f"respuestas_{tipo}.jsonl", auditorias)


def cargar_fuentes(carpeta, tipo):
    referencia, fuente, _, auditorias = rutas(carpeta, tipo)
    referencias, reparaciones = leer_jsonl(referencia), leer_jsonl(fuente)
    refs = {r["pregunta_id"]: r for r in referencias}
    audits = {r["pregunta_id"]: r for r in leer_jsonl(auditorias)}
    if not refs or refs.keys() != {r["pregunta_id"] for r in reparaciones} or refs.keys() != audits.keys():
        raise ValueError("Referencias, reparaciones y auditorías deben cubrir los mismos IDs")
    manifiesto = carpeta / "manifiestos" / f"reparacion_{tipo}.json"
    parametros = json.loads(manifiesto.read_text())["identidad"]["prompts"]
    max_intentos = json.loads(parametros["parametros"])["max_intentos"]
    memorias = json.loads(MEMORIAS.read_text(encoding="utf-8"))
    for reparacion in reparaciones:
        ident = reparacion["pregunta_id"]
        validar_etiqueta(refs[ident])
        if reparacion["estado"] not in TERMINADOS or reparacion.get("error"):
            raise ValueError(f"Reparación incompleta: {ident}")
        validar_guardado(reparacion, refs[ident], extraer_auditoria(audits[ident]), max_intentos, memorias)
    return referencias, reparaciones


def validar_revision(revision, original, reparacion, memorias):
    ident = original["pregunta_id"]
    for campo in ("pregunta_id", "npc", "pregunta", "momento_narrativo"):
        if revision.get(campo) != original[campo]:
            raise ValueError(f"Contexto de revisión desalineado: {ident}")
    if caso_de(revision) != caso_de(original):
        raise ValueError(f"Caso de revisión desalineado: {ident}")
    for campo, valor in (("respuesta_original", original["respuesta"]),
                         ("respuesta_final", reparacion["respuesta_final"]),
                         ("categoria_original", original["categoria"])):
        if revision.get(campo) != valor:
            raise ValueError(f"Texto o etiqueta original alterados en la revisión: {ident}")
    validar_etiqueta({"categoria": revision.get("categoria_final"),
                      "tiene_inconsistencia": revision.get("tiene_inconsistencia_final")})
    if not isinstance(revision.get("revisor"), str) or not revision["revisor"].strip():
        raise ValueError("La revisión requiere revisor")
    if not isinstance(revision.get("justificacion_revision"), str) or not revision["justificacion_revision"].strip():
        raise ValueError("Falta justificar la revisión")
    error_inicial = original["tiene_inconsistencia"]
    for campo in CALIDAD:
        valor = revision.get(campo)
        nullable = campo == "inconsistencia_original_eliminada" and not error_inicial
        nullable |= campo == "respuesta_suficiente" and not reparacion["intentos"]
        if nullable and valor is None:
            continue
        if type(valor) is not bool:
            raise ValueError(f"Valoración pendiente o inválida: {ident}: {campo}")
    if not error_inicial and revision["inconsistencia_original_eliminada"] is not None:
        raise ValueError("Sin error original, su eliminación no aplica")
    if not revision["tiene_inconsistencia_final"]:
        if not revision["sin_nuevas_inconsistencias"] or error_inicial and not revision["inconsistencia_original_eliminada"]:
            raise ValueError("Un final consistente no puede conservar ni introducir errores")
    if revision["tiene_inconsistencia_final"] and error_inicial and revision["inconsistencia_original_eliminada"] and revision["sin_nuevas_inconsistencias"]:
        raise ValueError("Un error final debe ser residual o nuevo")
    if not error_inicial and revision["tiene_inconsistencia_final"] and revision["sin_nuevas_inconsistencias"]:
        raise ValueError("El error final de un original correcto es nuevo")
    if original["respuesta"] == reparacion["respuesta_final"]:
        if (revision["categoria_final"] != original["categoria"]
                or not revision["sin_nuevas_inconsistencias"]
                or not revision["contenido_correcto_conservado"]
                or error_inicial and revision["inconsistencia_original_eliminada"]):
            raise ValueError("Un texto idéntico debe conservar su referencia y contenido")
    ids = revision.get("evidencias_revision_ids")
    if not isinstance(ids, list) or any(not isinstance(i, str) for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("Cita IDs de evidencia únicos para justificar la revisión")
    fundamento = revision.get("fundamento_revision")
    if fundamento is not None and (not isinstance(fundamento, str) or
                                   fundamento not in {"respaldo_positivo", "ausencia_conocimiento"}):
        raise ValueError("Fundamento de revisión desconocido")
    if not ids:
        if fundamento != "ausencia_conocimiento":
            raise ValueError("Sin IDs, declara ausencia_conocimiento y justifica qué dato falta en la perspectiva del NPC")
        if not any(m["npc_id"] == original["npc"] for m in memorias.values()):
            raise ValueError("No se puede comprobar ausencia sin el corpus del NPC")
        # La ausencia es un juicio humano sobre la perspectiva completa, no una
        # inferencia automática a partir de una lista vacía o del top-k.
    for ident_memoria in ids:
        m = memorias.get(ident_memoria)
        if m is None or m["npc_id"] != original["npc"] or m["adquirido_en"] > original["momento_narrativo"]:
            raise ValueError(f"Evidencia de revisión desconocida, ajena o futura: {ident_memoria}")
    abstencion = revision.get("evaluacion_abstencion_final")
    if abstencion is not None and (not isinstance(abstencion, str) or abstencion not in ABSTENCIONES):
        raise ValueError("Valoración de abstención inválida")
    if abstencion not in {None, "no_aplica"} and not revision.get("justificacion_abstencion_final"):
        raise ValueError("Justifica la valoración de abstención")


def proporcion(aciertos, evaluables):
    return {"aciertos": aciertos, "evaluables": evaluables,
            "tasa": aciertos / evaluables if evaluables else None}


def resumir(referencias, reparaciones, revisiones, memorias, conjunto="desarrollo"):
    if conjunto not in {"desarrollo", "prueba"}:
        raise ValueError("Conjunto de evaluación desconocido")
    refs = {r["pregunta_id"]: r for r in referencias}
    reps = {r["pregunta_id"]: r for r in reparaciones}
    revs = {r["pregunta_id"]: r for r in revisiones}
    if any(len(d) != len(rs) for d, rs in ((refs, referencias), (reps, reparaciones), (revs, revisiones))):
        raise ValueError("IDs duplicados")
    if not refs or refs.keys() != reps.keys() or refs.keys() != revs.keys():
        raise ValueError("La revisión debe cubrir exactamente todos los originales y finales")
    corpus = {m["memoria_id"]: m for m in memorias}
    for ident in refs:
        validar_etiqueta(refs[ident])
        validar_revision(revs[ident], refs[ident], reps[ident], corpus)
    n = len(refs)
    intentadas = [i for i in refs if reps[i]["intentos"]]
    errores = [i for i in refs if refs[i]["tiene_inconsistencia"]]
    abordados = [i for i in intentadas if i in errores]
    exitosas = [i for i in abordados if revs[i]["inconsistencia_original_eliminada"]
                and revs[i]["sin_nuevas_inconsistencias"] and not revs[i]["tiene_inconsistencia_final"]]
    finales = sum(r["tiene_inconsistencia_final"] for r in revisiones)
    aceptadas = [i for i in intentadas if reps[i]["aceptada_por_auditor"]]
    agotadas = [i for i in intentadas if reps[i]["estado"] == "agotada"]
    calidad = {}
    for campo in ("contenido_correcto_conservado", "respuesta_suficiente"):
        valores = [revs[i][campo] for i in intentadas if revs[i][campo] is not None]
        calidad[campo] = proporcion(sum(valores), len(valores))
    por_categoria = {}
    for categoria in CATEGORIAS[:-1]:
        originales = [i for i in errores if refs[i]["categoria"] == categoria]
        tratados = [i for i in abordados if i in originales]
        por_categoria[categoria] = {
            "respuestas_originales": len(originales),
            "casos_narrativos": len({caso_de(refs[i]) for i in originales}),
            "respuestas_con_intentos": len(tratados),
            "reparacion_exitosa": proporcion(sum(i in exitosas for i in tratados), len(tratados)),
            "errores_residuales": [i for i in originales if not revs[i]["inconsistencia_original_eliminada"]],
            # Los nuevos se agrupan por su categoría FINAL, no por la original.
            "errores_nuevos": [i for i in refs if not revs[i]["sin_nuevas_inconsistencias"]
                               and revs[i]["categoria_final"] == categoria],
        }
    return {
        "version_evaluacion": VERSION_EVALUACION,
        "objeto_evaluado": "Última propuesta del ciclo (respuesta_final); la salida de contingencia al jugador se registra aparte",
        "total": n, "referencia": {
            "alcance": "Valoraciones de referencia separadas de la aceptación del auditor. Los textos idénticos reutilizan su etiqueta original. "
                       + ("Resultados preliminares de desarrollo; no hubo segundo evaluador ni revisión ciega."
                          if conjunto == "desarrollo" else "Resultados del conjunto de prueba; referencia del autor, sin segundo evaluador ni revisión ciega independiente.")},
        "respuestas_con_intentos": len(intentadas),
        "respuestas_modificadas": sum(r["respuesta_original"] != r["respuesta_final"] for r in reparaciones),
        "errores_antes": {"cantidad": len(errores), "total": n, "tasa": len(errores)/n},
        "errores_despues": {"cantidad": finales, "total": n, "tasa": finales/n},
        "errores_originales_eliminados": proporcion(sum(revs[i]["inconsistencia_original_eliminada"] for i in errores), len(errores)),
        "reparacion_exitosa": {**proporcion(len(exitosas), len(abordados)),
            "denominador": "Respuestas originalmente incorrectas que tuvieron al menos un intento",
            "criterio": "Error original eliminado y final consistente sin errores nuevos"},
        "errores_originales_sin_intento": [i for i in errores if i not in intentadas],
        "errores_residuales": [i for i in errores if not revs[i]["inconsistencia_original_eliminada"]],
        "errores_nuevos": [i for i in refs if not revs[i]["sin_nuevas_inconsistencias"]],
        "cambios_por_falso_positivo": {"cantidad": sum(i not in errores for i in intentadas),
            "finales_con_error": sum(i not in errores and revs[i]["tiene_inconsistencia_final"] for i in intentadas)},
        **calidad,
        "auditor": {"estados": dict(Counter(r["estado"] for r in reparaciones)),
            "aceptadas_con_error_segun_referencia": [i for i in aceptadas if revs[i]["tiene_inconsistencia_final"]],
            "agotadas_consistentes_segun_referencia": [i for i in agotadas if not revs[i]["tiene_inconsistencia_final"]]},
        "abstenciones_contingencia": {"cantidad": len(agotadas), "preguntas_ids": agotadas,
            "criterio": "Salida fija por agotamiento; no equivale a reparación exitosa ni a abstención adecuada"},
        "intentos_por_respuesta": dict(sorted(Counter(str(len(r["intentos"])) for r in reparaciones).items())),
        "por_categoria": por_categoria,
        "por_caso": [{"caso_id": caso, "total": sum(caso_de(r) == caso for r in referencias),
            "errores_antes": sum(caso_de(refs[i]) == caso for i in errores),
            "abstenciones_contingencia": sum(caso_de(reps[i]) == caso for i in agotadas),
            "errores_despues": sum(caso_de(r) == caso and r["tiene_inconsistencia_final"] for r in revisiones)}
            for caso in sorted({caso_de(r) for r in referencias})],
    }


def evaluar(config, tipo):
    carpeta = carpeta_ejecucion(config)
    referencia, fuente, revision, auditorias = rutas(carpeta, tipo)
    with bloqueo(carpeta):
        referencias, reparaciones = cargar_fuentes(carpeta, tipo)
        revisiones = leer_jsonl(revision)
        resumen = resumir(referencias, reparaciones, revisiones,
                          json.loads(MEMORIAS.read_text(encoding="utf-8")), conjunto=config["conjunto"])
        if tipo == "natural":
            resumen["abstencion_final"] = resumen_abstencion([
                {"evaluacion_abstencion": r.get("evaluacion_abstencion_final"),
                 "justificacion_abstencion": r.get("justificacion_abstencion_final")}
                for r in revisiones])
        resumen["archivo_referencia"] = str(revision.relative_to(carpeta))
        resumen["huella_referencia"] = sha_archivo(revision)
        # Una revisión corregida es una evaluación nueva. No se
        # sobrescribe el manifiesto de la valoración preliminar anterior.
        registrar_etapa(config, f"evaluacion_reparacion_v{VERSION_EVALUACION}_{tipo}_{resumen['huella_referencia'][:12]}",
                        [referencia, fuente, revision, auditorias])
        destino = carpeta / "metricas" / f"reparacion_{tipo}.json"
        escribir_json(destino, resumen)
        print(json.dumps({"archivo": str(destino), "total": resumen["total"],
                          "referencia": resumen["referencia"], "reparacion_exitosa": resumen["reparacion_exitosa"]}, ensure_ascii=False, indent=2))
    return resumen


if __name__ == "__main__":
    parser = argumentos("Evaluar reparaciones contra la revisión de referencia, sin llamadas al LLM")
    parser.add_argument("--tipo", choices=["natural", "controlada"], default="natural")
    args = parser.parse_args()
    evaluar(cargar_configuracion(args.config), args.tipo)
