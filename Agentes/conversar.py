"""Consola para ejecutar una interacción completa sin utilizar el dataset de prueba."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from time import perf_counter
from uuid import uuid4

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Agentes.auditor import PROMPT_AUDITOR, auditar_respuesta, validar_auditoria
from Agentes.generador import PROMPT_GENERADOR, generar_respuesta, preparar_entrada_generador
from Agentes.metricas import caso_de
from Agentes.reparador import (MAX_INTENTOS, MAX_TOKENS_REPARADOR, PROMPT_REPARADOR,
                              REINTENTOS_FORMATO, VERSION_REPARADOR)
from Agentes.reparar_respuestas import (TERMINADOS, continuar_reparacion,
                                      salida_jugador, validar_guardado)
from ChromaDB.rag import NPCS, recuperar_recuerdos
from experimento import (MEMORIAS, PROYECTO, argumentos, bloqueo, cargar_configuracion,
                         carpeta_ejecucion, escribir_json, guardar_llamada, leer_jsonl,
                         registrar_etapa, rutas_dataset, sha_archivo)


def nueva_carpeta():
    fecha = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return PROYECTO / "Resultados" / "demostraciones" / f"{fecha}_{uuid4().hex[:12]}"


def validar_entrada(npc, pregunta, momento):
    if npc not in NPCS:
        raise ValueError("Selecciona MJ, YURI o CONNORS")
    if type(momento) is not int or not 0 <= momento <= 12:
        raise ValueError("El momento debe estar entre T00 y T12")
    if not isinstance(pregunta, str) or not pregunta.strip():
        raise ValueError("La pregunta no puede estar vacía")


def validar_registro(registro, entrada, memorias):
    for campo in ("pregunta_id", "npc", "pregunta", "momento_narrativo"):
        if registro.get(campo) != entrada[campo]:
            raise ValueError("El registro no corresponde a la interacción original")
    if "respuesta_original" in registro:
        if not isinstance(registro["respuesta_original"], str) or not registro["respuesta_original"].strip():
            raise ValueError("La respuesta original guardada es inválida")
        if entrada.get("controlada") is not None:
            if registro["respuesta_original"] != entrada["controlada"]["respuesta"]:
                raise ValueError("La respuesta controlada original cambió")
            if "contexto_generador" in registro or "recuerdos_recuperados" in registro:
                raise ValueError("Una respuesta controlada no debe atribuirse al generador")
        elif "contexto_generador" not in registro:
            raise ValueError("Falta el contexto de la respuesta original")
    if "recuerdos_recuperados" in registro:
        esperado = preparar_entrada_generador(entrada["npc"], entrada["pregunta"],
            registro["recuerdos_recuperados"], entrada["momento_narrativo"])
        if registro.get("contexto_generador") != esperado:
            raise ValueError("El contexto guardado del generador cambió")
    if "auditoria_original" in registro:
        if "respuesta_original" not in registro:
            raise ValueError("La auditoría no tiene respuesta original")
        validar_auditoria(registro["auditoria_original"], registro["respuesta_original"],
                          entrada["npc"], entrada["momento_narrativo"], memorias)
        original = {**entrada, "respuesta": registro["respuesta_original"]}
        validar_guardado(registro, original, registro["auditoria_original"], MAX_INTENTOS, memorias)
    elif registro.get("intentos"):
        raise ValueError("Hay intentos sin auditoría original")


def cargar_controlada(ident, config):
    """Selecciona un ejemplo de desarrollo, sin trasladar su etiqueta humana."""
    if config["conjunto"] != "desarrollo":
        raise ValueError("Esta demostración solo utiliza respuestas controladas de desarrollo")
    fuente = carpeta_ejecucion(config) / "controladas/respuestas_controladas.jsonl"
    preguntas = {p["pregunta_id"]: p for p in leer_jsonl(rutas_dataset(config)[0])}
    registros = {r["pregunta_id"]: r for r in leer_jsonl(fuente)}
    if ident not in preguntas or ident not in registros:
        raise ValueError(f"Ejemplo de desarrollo no disponible: {ident}")
    r, p = registros[ident], preguntas[ident]
    if (r["npc"], r["pregunta"], r["momento_narrativo"]) != (
        p["npc_id"], p["pregunta"], p["momento_narrativo"]
    ):
        raise ValueError("La respuesta controlada no coincide con la pregunta de desarrollo")
    return {"npc": r["npc"], "pregunta": r["pregunta"], "momento_narrativo": r["momento_narrativo"],
            "controlada": {"pregunta_id_origen": ident, "archivo_origen": str(fuente),
                           "sha256_origen": sha_archivo(fuente), "respuesta": r["respuesta"]}}


def ejecutar_interaccion(npc, pregunta, momento_narrativo, config=None, carpeta=None, *, controlada=None):
    """Guarda cada paso y permite continuar con la misma entrada y carpeta.

    Las funciones de los agentes son las mismas que en los experimentos.
    El modo natural no consulta preguntas ni referencias del dataset. El modo
    controlado utiliza un texto de desarrollo ya preparado, nunca su etiqueta.
    """
    inicio = perf_counter()
    recibida_en = datetime.now(timezone.utc)
    validar_entrada(npc, pregunta, momento_narrativo)
    if controlada is not None and (not isinstance(controlada, dict) or
            not isinstance(controlada.get("respuesta"), str) or not controlada["respuesta"].strip()):
        raise ValueError("La respuesta controlada debe ser un texto no vacío")
    pregunta = pregunta.strip()
    config = config or cargar_configuracion()
    carpeta = Path(carpeta) if carpeta is not None else nueva_carpeta()
    memorias = json.loads(MEMORIAS.read_text(encoding="utf-8"))
    with bloqueo(carpeta):
        ruta_entrada = carpeta / "entrada.json"
        destino = carpeta / "interaccion.json"
        reanudando = ruta_entrada.exists()
        if ruta_entrada.exists():
            entrada = json.loads(ruta_entrada.read_text(encoding="utf-8"))
            if (entrada["npc"], entrada["pregunta"], entrada["momento_narrativo"]) != (
                npc, pregunta, momento_narrativo
            ):
                raise ValueError("Para otra pregunta, NPC o momento utiliza una carpeta nueva")
            if entrada.get("controlada") != controlada:
                raise ValueError("Cambió la condición o la respuesta controlada de la interacción")
        else:
            if destino.exists():
                raise ValueError("Falta la entrada original de la interacción guardada")
            entrada = {"pregunta_id": f"DEMO_{uuid4().hex}_P01", "npc": npc,
                       "pregunta": pregunta, "momento_narrativo": momento_narrativo,
                       "pregunta_recibida_en": recibida_en.isoformat()}
            if controlada is not None:
                entrada["controlada"] = dict(controlada)
            escribir_json(ruta_entrada, entrada)
        registrar_etapa(config, "conversacion", [ruta_entrada, MEMORIAS], {
            "generador": PROMPT_GENERADOR, "auditor": PROMPT_AUDITOR, "reparador": PROMPT_REPARADOR,
            "parametros": json.dumps({"max_intentos": MAX_INTENTOS,
                "max_tokens_reparador": MAX_TOKENS_REPARADOR,
                "reintentos_formato_reparador": REINTENTOS_FORMATO,
                "version_reparador": VERSION_REPARADOR}),
        }, carpeta=carpeta)
        r = json.loads(destino.read_text(encoding="utf-8")) if destino.exists() else {
            **entrada, "caso_id": caso_de(entrada),
            "origen": "demostracion_controlada" if controlada is not None else "demostracion_consola",
            "version_reparador": VERSION_REPARADOR, "intentos": [],
            "estado": "en_proceso", "etapa": "auditoria" if controlada is not None else "recuperacion",
            "tiempo_respuesta_segundos": None,
        }
        validar_registro(r, entrada, memorias)
        if r["estado"] in TERMINADOS:
            return r
        r.pop("error", None)
        r["estado"] = "en_proceso"
        r["salida_jugador"] = salida_jugador(r)

        def guardar():
            escribir_json(destino, r)

        def registrar(paso, mensaje):
            guardar_llamada(carpeta, paso, entrada["pregunta_id"], mensaje)

        guardar()
        try:
            if controlada is not None and "respuesta_original" not in r:
                r["respuesta_original"] = controlada["respuesta"]
                guardar()
            if controlada is None and "recuerdos_recuperados" not in r:
                r["etapa"] = "recuperacion"
                guardar()
                recuerdos = recuperar_recuerdos(npc, pregunta, momento_narrativo, config=config)
                contexto = preparar_entrada_generador(npc, pregunta, recuerdos, momento_narrativo)
                r.update(recuerdos_recuperados=recuerdos,
                         recuerdos_id=[m["memoria_id"] for m in recuerdos],
                         actualizaciones_id=[m["memoria_id"] for m in contexto["actualizaciones"]],
                         contexto_generador=contexto)
                guardar()
            if controlada is None and "respuesta_original" not in r:
                r["etapa"] = "generacion"
                guardar()
                respuesta = generar_respuesta(npc, pregunta, r["recuerdos_recuperados"],
                    momento_narrativo, config=config, registrar=lambda m: registrar("generacion", m))
                if not isinstance(respuesta, str) or not respuesta.strip():
                    raise ValueError("El generador devolvió una respuesta vacía")
                r["respuesta_original"] = respuesta
                guardar()
            if "auditoria_original" not in r:
                r["etapa"] = "auditoria"
                guardar()
                auditoria = auditar_respuesta(npc, pregunta, r["respuesta_original"],
                    momento_narrativo, config=config, registrar=lambda m: registrar("auditoria", m))
                validar_auditoria(auditoria, r["respuesta_original"], npc, momento_narrativo, memorias)
                r["auditoria_original"] = auditoria
            r["etapa"] = "reparacion"
            continuar_reparacion(r, config, MAX_INTENTOS, memorias, guardar, registrar)
            r["etapa"] = "terminada"
            # En una ejecución continua se utiliza un reloj monotónico. Si se
            # reanuda, el total incluye la espera desde la pregunta original.
            if reanudando:
                origen = datetime.fromisoformat(entrada["pregunta_recibida_en"])
                segundos = (datetime.now(timezone.utc) - origen).total_seconds()
            else:
                segundos = perf_counter() - inicio
            r["tiempo_respuesta_segundos"] = round(max(0.0, segundos), 3)
            guardar()
        except (Exception, KeyboardInterrupt) as error:
            if "error" not in r:
                r["error"] = {"etapa": r["etapa"],
                              "mensaje": str(error) or "Interrupción del usuario"}
            r["estado"] = "error"
            r["salida_jugador"] = salida_jugador(r)
            guardar()
            raise
        return r


def reanudar_interaccion(carpeta, config=None):
    carpeta = Path(carpeta)
    entrada = json.loads((carpeta / "entrada.json").read_text(encoding="utf-8"))
    return ejecutar_interaccion(entrada["npc"], entrada["pregunta"], entrada["momento_narrativo"],
                               config=config, carpeta=carpeta, controlada=entrada.get("controlada"))


def pedir_entrada():
    """La salida del menú no crea registros ni llama al modelo."""
    nombres = {"1": "MJ", "2": "YURI", "3": "CONNORS", **{npc: npc for npc in NPCS}}
    while True:
        seleccion = input("\nNPC: 1 MJ · 2 Yuri · 3 Connors (o salir): ").strip().upper()
        if seleccion == "SALIR":
            return None
        if seleccion in nombres:
            npc = nombres[seleccion]
            break
        print("Selecciona 1, 2, 3 o el nombre del NPC.")
    while True:
        escena = input("Momento narrativo (T00–T12, o salir): ").strip().upper()
        if escena == "SALIR":
            return None
        try:
            momento = int(escena.removeprefix("T"))
            if not 0 <= momento <= 12:
                raise ValueError
            break
        except ValueError:
            print("Escribe un momento entre T00 y T12.")
    while True:
        pregunta = input("Pregunta (o salir): ").strip()
        if pregunta.lower() == "salir":
            return None
        if pregunta:
            return npc, pregunta, momento
        print("Escribe una pregunta.")


def main():
    parser = argumentos("Conversar con los NPC mediante recuperación, auditoría y reparación")
    parser.add_argument("--npc", choices=NPCS)
    parser.add_argument("--momento", type=int, choices=range(13), metavar="0–12")
    parser.add_argument("--pregunta")
    parser.add_argument("--reanudar", type=Path, help="Carpeta de una interacción anterior")
    parser.add_argument("--controlada", metavar="PREGUNTA_ID",
                        help="Auditar y reparar una respuesta controlada de desarrollo, por ejemplo C18_P01")
    args = parser.parse_args()
    campos = (args.npc, args.pregunta, args.momento)
    directo = any(c is not None for c in campos)
    if sum((bool(args.reanudar), bool(args.controlada), directo)) > 1:
        parser.error("Usa un solo modo: pregunta, --reanudar o --controlada")
    if directo and not all(c is not None for c in campos):
        parser.error("Usa juntos --npc, --momento y --pregunta")
    if directo:
        try:
            validar_entrada(*campos)
        except ValueError as error:
            parser.error(str(error))
    config = cargar_configuracion(args.config)
    ejemplo = None
    if args.controlada:
        try:
            ejemplo = cargar_controlada(args.controlada, config)
        except (ValueError, FileNotFoundError) as error:
            parser.error(str(error))
        print(f"Prueba controlada de desarrollo: {args.controlada}. Se utiliza un texto preparado, no una respuesta natural nueva.")
        print(f"\nPregunta: {ejemplo['pregunta']}\nRespuesta controlada: {ejemplo['controlada']['respuesta']}")
    if not directo and not args.reanudar and not args.controlada:
        print("HELIOS · Conversaciones con MJ, Yuri y Connors")
    try:
        while True:
            entrada = campos if directo else None if args.reanudar or args.controlada else pedir_entrada()
            if entrada is None and not args.reanudar and not args.controlada:
                return 0
            carpeta = args.reanudar or nueva_carpeta()
            print("Procesando…")
            try:
                if args.reanudar:
                    r = reanudar_interaccion(carpeta, config)
                elif args.controlada:
                    r = ejecutar_interaccion(**ejemplo, config=config, carpeta=carpeta)
                else:
                    r = ejecutar_interaccion(*entrada, config=config, carpeta=carpeta)
            except (Exception, KeyboardInterrupt):
                print(f"\nNo se completó la interacción. Registro: {carpeta}", file=sys.stderr)
                print('Para continuar: python -m Agentes.conversar --reanudar "'
                      + str(carpeta) + '"' + (f' --config "{args.config}"' if args.config else ''), file=sys.stderr)
                return 1
            print(f"\n{r['npc']} · T{r['momento_narrativo']:02}\n{r['salida_jugador']['respuesta']}")
            if args.controlada:
                print(f"\nDiagnóstico inicial: {r['auditoria_original']['categoria']}"
                      f"\nIntentos de reparación: {len(r['intentos'])}\nEstado: {r['estado']}")
            if r.get("tiempo_respuesta_segundos") is not None:
                print(f"\nTiempo total: {r['tiempo_respuesta_segundos']:.2f} segundos")
            print(f"\nRegistro: {carpeta}")
            if directo or args.reanudar or args.controlada or input("\n¿Otra interacción? [s/N]: ").strip().lower() != "s":
                return 0
    except (EOFError, KeyboardInterrupt):
        print("\nConversación terminada.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
