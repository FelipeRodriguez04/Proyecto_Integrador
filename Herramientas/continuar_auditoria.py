"""Continuación operativa posterior al congelamiento: conserva y cuenta fallos.

No modifica el auditor ni acepta diagnósticos rechazados por sus validadores.
Los fallos quedan fuera del JSONL de auditorías válidas y deben reportarse al
evaluar la cobertura; no son predicciones de la categoría ninguna.
"""
import json
from collections import defaultdict
from pathlib import Path

from Agentes.auditor import (
    PROMPT_AUDITOR, auditar_respuesta, completar_evidencias_sustitucion,
    extraer_auditoria, restaurar_citas_literales, validar_auditoria,
)
from experimento import (
    MEMORIAS, argumentos, bloqueo, cargar_configuracion, carpeta_ejecucion,
    escribir_jsonl, guardar_llamada, leer_jsonl, registrar_etapa, rutas_dataset,
)


def comprobar_salida(llamada, original, memorias):
    if llamada.get("stop_reason") == "max_tokens":
        raise ValueError("La salida del auditor se truncó por el límite de tokens.")
    texto = llamada["texto"].strip()
    lineas = texto.splitlines()
    if len(lineas) >= 2 and lineas[0].lower() in {"```json", "```"} and lineas[-1] == "```":
        texto = "\n".join(lineas[1:-1])
    auditoria = restaurar_citas_literales(json.loads(texto), original["respuesta"])
    auditoria = completar_evidencias_sustitucion(
        auditoria, original["npc"], original["momento_narrativo"], memorias,
    )
    validar_auditoria(auditoria, original["respuesta"], original["npc"],
                     original["momento_narrativo"], memorias)


def fallo_anterior(original, llamadas, cantidad, memorias):
    """Reconoce agotamiento registrado; nunca elige una clasificación favorable."""
    if len(llamadas) < cantidad:
        return None
    errores = []
    for llamada in llamadas[-cantidad:]:
        try:
            comprobar_salida(llamada, original, memorias)
        except ValueError as error:
            errores.append(str(error))
        else:
            return None
    return {
        "pregunta_id": original["pregunta_id"], "estado": "error_validacion",
        "respuesta": original["respuesta"], "npc": original["npc"],
        "pregunta": original["pregunta"], "momento_narrativo": original["momento_narrativo"],
        "mensaje": errores[-1], "llamadas_registradas": len(llamadas),
        "ultimas_llamadas": [c.get("message_id") for c in llamadas[-cantidad:]],
        "errores_ultimas_llamadas": errores,
    }


def continuar(config, tipo, solo_validar=False):
    carpeta = carpeta_ejecucion(config)
    fuente = carpeta / ("raw/respuestas_rag.jsonl" if tipo == "natural"
                        else "controladas/respuestas_controladas.jsonl")
    destino = carpeta / "auditoria" / ("auditoria_rag.jsonl" if tipo == "natural"
                                      else "auditoria_auditor.jsonl")
    fallos_ruta = carpeta / "auditoria" / f"fallos_auditoria_{tipo}.jsonl"
    entrada, _ = rutas_dataset(config)
    etapa = f"auditoria_{tipo}_con_respuesta"
    with bloqueo(carpeta):
        originales = leer_jsonl(fuente)
        por_id = {r["pregunta_id"]: r for r in originales}
        preguntas = {p["pregunta_id"]: p for p in leer_jsonl(entrada)}
        if por_id.keys() != preguntas.keys():
            raise ValueError("La fuente debe cubrir exactamente las preguntas del conjunto")
        for r in originales:
            p = preguntas[r["pregunta_id"]]
            if (r["npc"], r["pregunta"], r["momento_narrativo"]) != (
                    p["npc_id"], p["pregunta"], p["momento_narrativo"]):
                raise ValueError(f"Entrada desalineada: {r['pregunta_id']}")
        # Conserva la identidad original y documenta aparte el nuevo manejo de fallos.
        registrar_etapa(config, etapa, [fuente, entrada], {"auditor": PROMPT_AUDITOR})
        registrar_etapa(config, f"continuacion_con_fallos_{tipo}",
                        [fuente, entrada, Path(__file__)], {"auditor": PROMPT_AUDITOR})
        guardadas = leer_jsonl(destino) if destino.exists() else []
        fallos = leer_jsonl(fallos_ruta) if fallos_ruta.exists() else []
        memorias = json.loads(MEMORIAS.read_text())
        procesadas = set()
        for previa in guardadas:
            ident = previa["pregunta_id"]
            if ident not in por_id:
                raise ValueError(f"Auditoría ajena al conjunto: {ident}")
            original = por_id[ident]
            if any(previa[k] != original[k] for k in ("respuesta", "pregunta", "npc", "momento_narrativo")):
                raise ValueError(f"Cambió el original auditado: {ident}")
            validar_auditoria(extraer_auditoria(previa), original["respuesta"],
                             original["npc"], original["momento_narrativo"], memorias)
            procesadas.add(ident)
        fallidos = set()
        for fallo in fallos:
            ident = fallo["pregunta_id"]
            if ident not in por_id or ident in procesadas or any(
                    fallo[k] != por_id[ident][k] for k in ("respuesta", "pregunta", "npc", "momento_narrativo")):
                raise ValueError(f"Fallo guardado desalineado: {ident}")
            fallidos.add(ident)
        llamadas = defaultdict(list)
        ruta_llamadas = carpeta / "llamadas.jsonl"
        if ruta_llamadas.exists():
            for linea in ruta_llamadas.read_text().splitlines():
                llamada = json.loads(linea)
                if llamada.get("etapa") == etapa:
                    llamadas[llamada["pregunta_id"]].append(llamada)
        cantidad = config["llm"]["reintentos_formato_auditor"] + 1
        for original in originales:
            ident = original["pregunta_id"]
            if ident in procesadas or ident in fallidos:
                continue
            fallo = fallo_anterior(original, llamadas[ident], cantidad, memorias)
            if fallo is not None:
                fallos.append(fallo)
                fallidos.add(ident)
                escribir_jsonl(fallos_ruta, fallos)
                print(f"{ident}: fallo de validación registrado; no se vuelve a solicitar")
                continue
            if solo_validar:
                continue
            try:
                auditoria = auditar_respuesta(
                    original["npc"], original["pregunta"], original["respuesta"],
                    original["momento_narrativo"], config=config,
                    registrar=lambda mensaje: guardar_llamada(carpeta, etapa, ident, mensaje),
                )
            except ValueError as error:
                if not str(error).startswith(("El auditor devolvió un JSON inválido", "La salida del auditor se truncó")):
                    raise
                # Se conserva el fallo terminal y se avanza; errores de red siguen propagándose.
                fallo = {"pregunta_id": ident, "estado": "error_validacion",
                         **{k: original[k] for k in ("respuesta", "npc", "pregunta", "momento_narrativo")},
                         "mensaje": str(error)}
                fallos.append(fallo)
                fallidos.add(ident)
                escribir_jsonl(fallos_ruta, fallos)
                print(f"{ident}: fallo de validación registrado")
                continue
            guardadas.append({"pregunta_id": ident, "caso_id": ident.rsplit("_P", 1)[0],
                              **{k: original[k] for k in ("pregunta", "npc", "momento_narrativo", "respuesta")},
                              **auditoria})
            escribir_jsonl(destino, guardadas)
            procesadas.add(ident)
            print(f"{ident}: {auditoria['categoria']}")
        resumen = {"esperadas": len(originales), "auditorias_validas": len(procesadas),
                   "fallos_validacion": len(fallidos),
                   "pendientes": len(por_id.keys() - procesadas - fallidos)}
        print(json.dumps(resumen, ensure_ascii=False))
        return resumen


if __name__ == "__main__":
    parser = argumentos("Continuar con el auditor congelado, conservando los fallos por separado")
    parser.add_argument("--tipo", choices=["natural", "controlada"], default="natural")
    parser.add_argument("--solo-validar", action="store_true", help="Comprobar guardados y registrar fallos previos sin llamar a la API")
    args = parser.parse_args()
    continuar(cargar_configuracion(args.config), args.tipo, args.solo_validar)
