"""Ejecuta reparación y nueva auditoría, conservando los originales y cada intento."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import json
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Agentes.auditor import PROMPT_AUDITOR, auditar_respuesta, extraer_auditoria, validar_auditoria
from Agentes.metricas import caso_de
from Agentes.reparador import (
    MAX_INTENTOS, MAX_TOKENS_REPARADOR, PROMPT_REPARADOR, REINTENTOS_FORMATO,
    VERSION_REPARADOR, preparar_entrada_reparador, reparar_respuesta, validar_reparacion,
)
from experimento import (
    MEMORIAS, argumentos, bloqueo, cargar_configuracion, carpeta_ejecucion,
    escribir_jsonl, guardar_llamada, leer_jsonl, registrar_etapa, rutas_dataset,
)

TERMINADOS = {"sin_reparacion", "aceptada_por_auditor", "agotada"}
VERSION_SALIDA = "1"
ABSTENCION_CONTINGENCIA = "No puedo dar una respuesta fiable a esa pregunta con la información que tengo."


def salida_jugador(registro):
    """Decisión automática de entrega; no equivale a corrección humana."""
    estado = registro["estado"]
    if estado not in TERMINADOS:
        return {"version_politica": VERSION_SALIDA, "tipo": "pendiente", "respuesta": None}
    if estado == "agotada":
        return {"version_politica": VERSION_SALIDA, "tipo": "abstencion_por_agotamiento",
                "respuesta": ABSTENCION_CONTINGENCIA}
    return {"version_politica": VERSION_SALIDA, "tipo": estado,
            "respuesta": registro["respuesta_final"]}


def actualizar_estado(registro, max_intentos):
    """Deriva el estado de los resultados guardados; aceptación no es éxito manual."""
    respuesta = registro["respuesta_original"]
    auditoria = registro["auditoria_original"]
    for intento in registro["intentos"]:
        if "reparacion" in intento:
            respuesta = intento["reparacion"]["respuesta_reparada"]
            auditoria = intento.get("auditoria")
    registro["respuesta_final"] = respuesta
    registro["auditoria_final"] = auditoria
    registro["modificacion"] = respuesta != registro["respuesta_original"]
    if not registro["auditoria_original"]["tiene_inconsistencia"]:
        estado = "sin_reparacion"
    elif registro.get("error"):
        estado = "error"
    elif registro["intentos"] and auditoria is not None and not auditoria["tiene_inconsistencia"]:
        estado = "aceptada_por_auditor"
    elif (len(registro["intentos"]) == max_intentos
          and "auditoria" in registro["intentos"][-1]):
        estado = "agotada"
    else:
        estado = "en_proceso"
    registro["estado"] = estado
    registro["aceptada_por_auditor"] = (
        True if estado == "aceptada_por_auditor" else False if estado == "agotada" else None
    )
    registro["salida_jugador"] = salida_jugador(registro)


def validar_guardado(registro, original, auditoria, max_intentos, memorias):
    """Antes de reanudar comprueba identidad, cadena de intentos y contexto seguro."""
    for campo in ("pregunta_id", "npc", "pregunta", "momento_narrativo"):
        if registro.get(campo) != original[campo]:
            raise ValueError("La reparación guardada no corresponde a la entrada actual")
    if (registro.get("respuesta_original") != original["respuesta"]
            or registro.get("auditoria_original") != auditoria
            or registro.get("caso_id") != caso_de(original)
            or registro.get("version_reparador") != VERSION_REPARADOR):
        raise ValueError("Cambió el original, la auditoría o la versión de una reparación guardada")
    intentos = registro.get("intentos")
    if not isinstance(intentos, list) or len(intentos) > max_intentos:
        raise ValueError("Número de intentos guardados inválido")
    if intentos and not auditoria["tiene_inconsistencia"]:
        raise ValueError("Una respuesta sin error señalado no debe tener intentos de reparación")
    respuesta = original["respuesta"]
    for indice, intento in enumerate(intentos):
        if not isinstance(intento, dict) or intento.get("numero") != indice + 1 or not auditoria["tiene_inconsistencia"]:
            raise ValueError("La secuencia de intentos no es válida")
        entrada = preparar_entrada_reparador(
            original["npc"], original["pregunta"], respuesta, auditoria,
            original["momento_narrativo"], memorias,
        )
        if intento.get("entrada_reparador") != entrada:
            raise ValueError("El contexto guardado del reparador cambió")
        if "reparacion" not in intento:
            if indice != len(intentos) - 1 or "auditoria" in intento:
                raise ValueError("Intento incompleto en medio de la secuencia")
            break
        validar_reparacion(intento["reparacion"], respuesta)
        respuesta = intento["reparacion"]["respuesta_reparada"]
        if "auditoria" not in intento:
            if indice != len(intentos) - 1:
                raise ValueError("Falta una auditoría intermedia")
            break
        auditoria = intento["auditoria"]
        validar_auditoria(auditoria, respuesta, original["npc"], original["momento_narrativo"], memorias)
    esperado = deepcopy(registro)
    actualizar_estado(esperado, max_intentos)
    if any(registro.get(c) != esperado[c] for c in (
        "respuesta_final", "auditoria_final", "modificacion", "estado", "aceptada_por_auditor"
    )):
        raise ValueError("El resumen guardado no coincide con sus intentos")
    # Los registros históricos anteriores a esta política se conservan intactos.
    if "salida_jugador" in registro and registro["salida_jugador"] != esperado["salida_jugador"]:
        raise ValueError("La salida al jugador no coincide con la política de terminación")


def continuar_reparacion(r, config, max_intentos, memorias, guardar, registrar):
    """Ciclo compartido por los archivos experimentales y la consola.

    guardar persiste el registro actual; registrar conserva cada llamada al modelo.
    Los pasos ya guardados se reutilizan al reanudar.
    """
    r.pop("error", None)
    actualizar_estado(r, max_intentos)
    guardar()
    while r["estado"] not in TERMINADOS:
        intentos = r["intentos"]
        if not intentos or "auditoria" in intentos[-1]:
            intentos.append({"numero": len(intentos) + 1, "entrada_reparador": preparar_entrada_reparador(
                r["npc"], r["pregunta"], r["respuesta_final"], r["auditoria_final"],
                r["momento_narrativo"], memorias,
            )})
            guardar()
        intento = intentos[-1]
        fase = "reparador"
        try:
            if "reparacion" not in intento:
                datos = intento["entrada_reparador"]
                # El diagnóstico completo se usa para reconstruir el contexto seguro;
                # reparar_respuesta nunca lo entrega directamente al modelo.
                diagnostico = r["auditoria_original"] if intento["numero"] == 1 else intentos[-2]["auditoria"]
                reparacion = reparar_respuesta(
                    r["npc"], r["pregunta"], datos["respuesta_a_reparar"], diagnostico,
                    r["momento_narrativo"], config=config,
                    registrar=lambda mensaje: registrar(f"intento_{intento['numero']}", mensaje),
                )
                validar_reparacion(reparacion, datos["respuesta_a_reparar"])
                intento["reparacion"] = reparacion
                actualizar_estado(r, max_intentos)
                guardar()
            fase = "auditor"
            nueva_respuesta = intento["reparacion"]["respuesta_reparada"]
            auditoria = auditar_respuesta(
                r["npc"], r["pregunta"], nueva_respuesta, r["momento_narrativo"], config=config,
                registrar=lambda mensaje: registrar(f"revision_{intento['numero']}", mensaje),
            )
            validar_auditoria(auditoria, nueva_respuesta, r["npc"], r["momento_narrativo"], memorias)
            intento["auditoria"] = auditoria
        except (Exception, KeyboardInterrupt) as error:
            r["error"] = {"etapa": fase, "mensaje": str(error) or "Interrupción del usuario"}
            actualizar_estado(r, max_intentos)
            guardar()
            raise
        actualizar_estado(r, max_intentos)
        guardar()
    return r


def exportar_salidas(config, tipo):
    """Aplica la política actual a trazas completas sin ejecutar el modelo ni alterarlas."""
    from Agentes.evaluar_reparaciones import cargar_fuentes, rutas
    carpeta = carpeta_ejecucion(config)
    with bloqueo(carpeta):
        _, reparaciones = cargar_fuentes(carpeta, tipo)
        _, fuente, _, _ = rutas(carpeta, tipo)
        registros = [{"pregunta_id": r["pregunta_id"], "caso_id": caso_de(r),
                      "estado_ciclo": r["estado"], **salida_jugador(r)} for r in reparaciones]
        registrar_etapa(config, f"salidas_jugador_v{VERSION_SALIDA}_{tipo}", [fuente])
        destino = carpeta / "salidas_jugador" / f"respuestas_{tipo}.jsonl"
        escribir_jsonl(destino, registros)
        print(json.dumps({"archivo": str(destino), "total": len(registros),
                          "tipos": dict(Counter(r["tipo"] for r in registros))}, ensure_ascii=False))
    return registros


def reparar_archivo(config, tipo, max_intentos=MAX_INTENTOS, limite=None):
    if tipo not in {"natural", "controlada"}:
        raise ValueError("Tipo de respuesta desconocido")
    if type(max_intentos) is not int or not 1 <= max_intentos <= MAX_INTENTOS:
        raise ValueError("max_intentos debe estar entre 1 y 3")
    if config["conjunto"] == "prueba" and max_intentos != MAX_INTENTOS:
        raise ValueError("La evaluación final está definida con tres rondas de reparación")
    if limite is not None and (type(limite) is not int or limite < 1):
        raise ValueError("limite debe ser un entero positivo")
    carpeta = carpeta_ejecucion(config)
    fuente = carpeta / ("raw/respuestas_rag.jsonl" if tipo == "natural" else "controladas/respuestas_controladas.jsonl")
    fuente_auditoria = carpeta / "auditoria" / ("auditoria_rag.jsonl" if tipo == "natural" else "auditoria_auditor.jsonl")
    destino = carpeta / "reparacion" / f"respuestas_{tipo}.jsonl"
    etapa = f"reparacion_{tipo}"
    entrada, _ = rutas_dataset(config)
    memorias = json.loads(MEMORIAS.read_text(encoding="utf-8"))
    with bloqueo(carpeta):
        originales = leer_jsonl(fuente)
        preguntas = {p["pregunta_id"]: p for p in leer_jsonl(entrada)}
        auditorias = {a["pregunta_id"]: a for a in leer_jsonl(fuente_auditoria)}
        if {r["pregunta_id"] for r in originales} != set(preguntas) or set(auditorias) != set(preguntas):
            raise ValueError("Completa todas las respuestas y auditorías antes de reparar")
        for original in originales:
            p = preguntas[original["pregunta_id"]]
            a = auditorias[original["pregunta_id"]]
            if (original["npc"], original["pregunta"], original["momento_narrativo"]) != (
                p["npc_id"], p["pregunta"], p["momento_narrativo"]
            ) or caso_de(a) != caso_de(original) or any(
                a.get(c) != original[c] for c in ("npc", "pregunta", "respuesta", "momento_narrativo")
            ):
                raise ValueError(f"Respuesta o auditoría desalineada: {original['pregunta_id']}")
            validar_auditoria(extraer_auditoria(a), original["respuesta"], original["npc"], original["momento_narrativo"], memorias)
        registrar_etapa(config, etapa, [fuente, fuente_auditoria, entrada], {
            "reparador": PROMPT_REPARADOR, "auditor": PROMPT_AUDITOR,
            "parametros": json.dumps({"version": VERSION_REPARADOR, "max_intentos": max_intentos,
                                     "max_tokens": MAX_TOKENS_REPARADOR, "reintentos_formato": REINTENTOS_FORMATO}),
        })
        guardadas = leer_jsonl(destino) if destino.exists() else []
        por_id = {r["pregunta_id"]: r for r in originales}
        for r in guardadas:
            if r["pregunta_id"] not in por_id:
                raise ValueError("Reparación guardada ajena al conjunto")
            validar_guardado(r, por_id[r["pregunta_id"]], extraer_auditoria(auditorias[r["pregunta_id"]]), max_intentos, memorias)
        resultados = {r["pregunta_id"]: r for r in guardadas}
        procesadas = 0
        for original in originales:
            ident = original["pregunta_id"]
            r = resultados.get(ident)
            if r is not None and r["estado"] in TERMINADOS:
                continue
            if limite is not None and procesadas >= limite:
                break
            if r is None:
                r = {"pregunta_id": ident, "caso_id": caso_de(original), "npc": original["npc"],
                     "pregunta": original["pregunta"], "momento_narrativo": original["momento_narrativo"],
                     "respuesta_original": original["respuesta"],
                     "auditoria_original": extraer_auditoria(auditorias[ident]),
                     "version_reparador": VERSION_REPARADOR, "intentos": []}
                guardadas.append(r)
                resultados[ident] = r
            continuar_reparacion(
                r, config, max_intentos, memorias,
                guardar=lambda: escribir_jsonl(destino, guardadas),
                registrar=lambda paso, mensaje: guardar_llamada(carpeta, f"{etapa}_{paso}", ident, mensaje),
            )
            procesadas += 1
            print(f"{ident}: {r['estado']} ({len(r['intentos'])} intentos)")
        print(json.dumps({"guardadas": len(guardadas), "esperadas": len(originales),
                          "estados": dict(Counter(r["estado"] for r in guardadas))}, ensure_ascii=False))


if __name__ == "__main__":
    parser = argumentos("Reparar respuestas señaladas por el auditor y volver a auditarlas")
    parser.add_argument("--tipo", choices=["natural", "controlada"], default="natural")
    parser.add_argument("--max-intentos", type=int, default=MAX_INTENTOS, help="Máximo de rondas de reparación, entre 1 y 3")
    parser.add_argument("--limite", type=int, help="Procesar como máximo N respuestas pendientes en esta invocación")
    parser.add_argument("--exportar-salidas", action="store_true",
                        help="Aplicar la política de salida a trazas terminadas, sin llamadas al modelo")
    args = parser.parse_args()
    config = cargar_configuracion(args.config)
    if args.exportar_salidas:
        exportar_salidas(config, args.tipo)
    else:
        reparar_archivo(config, args.tipo, args.max_intentos, args.limite)
