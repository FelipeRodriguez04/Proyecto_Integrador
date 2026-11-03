"""Ejecución por archivos con fallos explícitos; reutiliza el ciclo congelado."""
from collections import Counter
import json
from pathlib import Path

from Agentes.auditor import PROMPT_AUDITOR, extraer_auditoria, validar_auditoria
from Agentes.metricas import caso_de
from Agentes.reparador import (
    MAX_INTENTOS, MAX_TOKENS_REPARADOR, PROMPT_REPARADOR, REINTENTOS_FORMATO, VERSION_REPARADOR,
)
from Agentes.reparar_respuestas import (
    TERMINADOS, actualizar_estado, continuar_reparacion, salida_jugador, validar_guardado,
)
from Herramientas.evaluar_con_fallos import por_identificador
from experimento import (
    MEMORIAS, argumentos, bloqueo, cargar_configuracion, carpeta_ejecucion, escribir_jsonl,
    guardar_llamada, leer_jsonl, registrar_etapa, rutas_dataset,
)

VERSION = "1.0-con-fallos"


def cargar_entradas(config, tipo):
    if tipo not in {"natural", "controlada"}:
        raise ValueError("Tipo de respuesta desconocido")
    carpeta = carpeta_ejecucion(config)
    fuente = carpeta / ("raw/respuestas_rag.jsonl" if tipo == "natural"
                        else "controladas/respuestas_controladas.jsonl")
    ruta_auditorias = carpeta / "auditoria" / ("auditoria_rag.jsonl" if tipo == "natural"
                                              else "auditoria_auditor.jsonl")
    ruta_fallos = carpeta / "auditoria" / f"fallos_auditoria_{tipo}.jsonl"
    entrada, _ = rutas_dataset(config)
    originales = leer_jsonl(fuente)
    por_id = por_identificador(originales, "originales")
    preguntas = por_identificador(leer_jsonl(entrada), "preguntas")
    auditorias = por_identificador(leer_jsonl(ruta_auditorias) if ruta_auditorias.exists() else [], "auditorías")
    fallos = por_identificador(leer_jsonl(ruta_fallos) if ruta_fallos.exists() else [], "fallos")
    if por_id.keys() != preguntas.keys() or auditorias.keys() | fallos.keys() != por_id.keys():
        raise ValueError("Cada pregunta debe tener respuesta y auditoría válida o fallo explícito")
    if auditorias.keys() & fallos.keys():
        raise ValueError("Una pregunta no puede tener auditoría válida y fallo a la vez")
    memorias = json.loads(MEMORIAS.read_text())
    for original in originales:
        ident = original["pregunta_id"]
        p = preguntas[ident]
        if (original["npc"], original["pregunta"], original["momento_narrativo"]) != (
                p["npc_id"], p["pregunta"], p["momento_narrativo"]):
            raise ValueError(f"Entrada desalineada: {ident}")
        registro = auditorias.get(ident, fallos.get(ident))
        if caso_de(registro) != caso_de(original) or any(
                registro.get(k) != original[k] for k in ("npc", "pregunta", "respuesta", "momento_narrativo")):
            raise ValueError(f"Auditoría o fallo desalineado: {ident}")
        if ident in auditorias:
            validar_auditoria(extraer_auditoria(registro), original["respuesta"],
                             original["npc"], original["momento_narrativo"], memorias)
        elif (registro.get("estado") != "error_validacion" or not isinstance(registro.get("mensaje"), str)
              or not registro["mensaje"].strip()
              or "categoria" in registro or "tiene_inconsistencia" in registro):
            raise ValueError(f"Registro de fallo inválido: {ident}")
    archivos = [fuente, entrada, *[p for p in (ruta_auditorias, ruta_fallos) if p.exists()]]
    return originales, auditorias, fallos, memorias, archivos


def crear_registro(original, auditoria=None, fallo=None):
    r = {k: original[k] for k in ("pregunta_id", "npc", "pregunta", "momento_narrativo")}
    r.update({"caso_id": caso_de(original), "respuesta_original": original["respuesta"],
              "auditoria_original": extraer_auditoria(auditoria) if auditoria is not None else None,
              "version_reparador": VERSION_REPARADOR, "intentos": []})
    if fallo is None:
        actualizar_estado(r, MAX_INTENTOS)
    else:
        r.update({"respuesta_final": original["respuesta"], "auditoria_final": None,
                  "modificacion": False, "estado": "error", "aceptada_por_auditor": None,
                  "error": {"etapa": "auditoria_inicial", "tipo": "validacion_agotada",
                            "mensaje": fallo["mensaje"]}})
        r["salida_jugador"] = salida_jugador(r)
    return r


def validar_registro(r, original, auditoria, fallo, memorias):
    if fallo is not None:
        if r != crear_registro(original, fallo=fallo):
            raise ValueError(f"Registro sin diagnóstico válido alterado: {original['pregunta_id']}")
        return
    validar_guardado(r, original, extraer_auditoria(auditoria), MAX_INTENTOS, memorias)


def fallo_terminal(r):
    return r["estado"] == "error" and r.get("error", {}).get("tipo") == "validacion_agotada"


def listo_para_revision(r):
    return r["estado"] in TERMINADOS or fallo_terminal(r)


def es_error_validacion(error):
    return isinstance(error, ValueError) and str(error).startswith((
        "El auditor devolvió un JSON inválido", "La salida del auditor se truncó",
        "La salida del reparador sigue siendo inválida", "La salida del reparador se truncó",
    ))


def guardar_salidas(carpeta, tipo, registros):
    salida = [{"pregunta_id": r["pregunta_id"], "caso_id": caso_de(r),
               "estado_ciclo": r["estado"], **salida_jugador(r)} for r in registros]
    escribir_jsonl(carpeta / "salidas_jugador" / f"respuestas_{tipo}.jsonl", salida)
    return salida


def reparar(config, tipo, limite=None, solo_validar=False, exportar=False):
    if limite is not None and (type(limite) is not int or limite < 1):
        raise ValueError("limite debe ser un entero positivo")
    carpeta = carpeta_ejecucion(config)
    destino = carpeta / "reparacion" / f"respuestas_{tipo}.jsonl"
    etapa = f"reparacion_con_fallos_{tipo}"
    with bloqueo(carpeta):
        originales, auditorias, fallos, memorias, archivos = cargar_entradas(config, tipo)
        por_id = {r["pregunta_id"]: r for r in originales}
        guardadas = leer_jsonl(destino) if destino.exists() else []
        resultados = por_identificador(guardadas, "reparaciones")
        for ident, r in resultados.items():
            if ident not in por_id:
                raise ValueError(f"Reparación ajena al conjunto: {ident}")
            validar_registro(r, por_id[ident], auditorias.get(ident), fallos.get(ident), memorias)
        # Registra la extensión operativa y verifica también el congelamiento original.
        registrar_etapa(config, etapa, [*archivos, Path(__file__)], {
            "reparador": PROMPT_REPARADOR, "auditor": PROMPT_AUDITOR,
            "parametros": json.dumps({"version": VERSION_REPARADOR, "max_intentos": MAX_INTENTOS,
                                     "max_tokens": MAX_TOKENS_REPARADOR, "reintentos_formato": REINTENTOS_FORMATO}),
            "manejo_fallos": VERSION,
        })
        if solo_validar:
            resumen = {"total": len(originales), "auditorias_validas": len(auditorias),
                       "fallos_auditoria_inicial": len(fallos),
                       "senaladas_para_reparar": sum(a["tiene_inconsistencia"] for a in auditorias.values()),
                       "reparaciones_guardadas": len(guardadas), "llamadas_nuevas": 0}
            print(json.dumps(resumen, ensure_ascii=False))
            return resumen
        if exportar:
            if resultados.keys() != por_id.keys() or any(not listo_para_revision(r) for r in guardadas):
                raise ValueError("Completa el recorrido de todos los IDs antes de exportar")
            guardar_salidas(carpeta, tipo, guardadas)
        else:
            procesadas = 0
            for original in originales:
                ident = original["pregunta_id"]
                r = resultados.get(ident)
                if r is not None and listo_para_revision(r):
                    continue
                if limite is not None and procesadas >= limite:
                    break
                if r is None:
                    r = crear_registro(original, auditorias.get(ident), fallos.get(ident))
                    guardadas.append(r)
                    resultados[ident] = r
                guardar = lambda: escribir_jsonl(destino, guardadas)
                try:
                    guardar()
                    if ident not in fallos:
                        continuar_reparacion(
                            r, config, MAX_INTENTOS, memorias, guardar,
                            registrar=lambda paso, mensaje: guardar_llamada(carpeta, f"{etapa}_{paso}", ident, mensaje),
                        )
                except Exception as error:
                    if not es_error_validacion(error):
                        raise
                    # El ciclo original conserva el intento y la propuesta recibida.
                    # No se resetean los reintentos ni se vuelve a pedir hasta acertar.
                    r["error"]["tipo"] = "validacion_agotada"
                    actualizar_estado(r, MAX_INTENTOS)
                    guardar()
                finally:
                    guardar_salidas(carpeta, tipo, guardadas)
                procesadas += 1
                print(f"{ident}: {r['estado']} ({len(r['intentos'])} intentos)")
        resumen = {"total": len(originales), "guardadas": len(guardadas),
                   "pendientes": len(originales) - sum(listo_para_revision(r) for r in guardadas),
                   "estados": dict(Counter(r["estado"] for r in guardadas)),
                   "fallos_auditoria_inicial": list(fallos),
                   "errores_ejecucion": [r["pregunta_id"] for r in guardadas if r["estado"] == "error"]}
        print(json.dumps(resumen, ensure_ascii=False))
        return resumen


if __name__ == "__main__":
    parser = argumentos("Reparar con el ciclo congelado conservando los fallos de ejecución")
    parser.add_argument("--tipo", choices=["natural", "controlada"], default="natural")
    parser.add_argument("--limite", type=int)
    parser.add_argument("--solo-validar", action="store_true", help="Validar las fuentes sin generar reparaciones ni llamar a la API")
    parser.add_argument("--exportar-salidas", action="store_true", help="Exportar salidas guardadas, sin API")
    args = parser.parse_args()
    reparar(cargar_configuracion(args.config), args.tipo, args.limite,
            args.solo_validar, args.exportar_salidas)
