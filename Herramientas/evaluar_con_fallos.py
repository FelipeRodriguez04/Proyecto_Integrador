"""Evalúa la cobertura completa y las clasificaciones válidas por separado.

Ajuste de evaluación posterior al fallo observado en test. Reutiliza las
fórmulas y validadores congelados sin convertir un fallo en una predicción.
"""
from collections import Counter
import json
from pathlib import Path

from Agentes.evaluar import comparar
from Agentes.exportar_reportes import exportar_matrices
from Agentes.metricas import CATEGORIAS, caso_de, deteccion, resumen_abstencion
from experimento import (
    argumentos, bloqueo, cargar_configuracion, carpeta_ejecucion, escribir_atomico,
    escribir_json, huella, leer_jsonl, registrar_etapa, rutas_dataset, sha_archivo, validar_etiqueta,
)

VERSION = "1.0-con-fallos"


def por_identificador(registros, nombre):
    resultado = {}
    for r in registros:
        ident = r.get("pregunta_id")
        if not isinstance(ident, str) or not ident or ident in resultado:
            raise ValueError(f"ID ausente o duplicado en {nombre}")
        resultado[ident] = r
    return resultado


def comparar_con_fallos(referencias, auditorias, fallos, evaluar_abstencion=True):
    refs = por_identificador(referencias, "referencias")
    preds = por_identificador(auditorias, "auditorías")
    errores = por_identificador(fallos, "fallos")
    if not refs:
        raise ValueError("Las referencias no pueden estar vacías")
    if preds.keys() & errores.keys():
        raise ValueError("Una pregunta no puede tener simultáneamente auditoría válida y fallo")
    if preds.keys() | errores.keys() != refs.keys():
        raise ValueError("Cada referencia requiere una auditoría válida o un fallo explícito; no se omiten pendientes")
    for ref in referencias:
        validar_etiqueta(ref)
        caso_de(ref)
    for ident, fallo in errores.items():
        ref = refs[ident]
        if fallo.get("estado") != "error_validacion" or not isinstance(fallo.get("mensaje"), str) or not fallo["mensaje"].strip():
            raise ValueError(f"Estado o motivo de fallo inválido: {ident}")
        if "categoria" in fallo or "tiene_inconsistencia" in fallo:
            raise ValueError(f"Un fallo no debe contener una predicción de categoría: {ident}")
        if caso_de(fallo) != caso_de(ref) or any(
                fallo.get(k) != ref[k] for k in ("npc", "pregunta", "respuesta", "momento_narrativo")):
            raise ValueError(f"Fallo desalineado con la referencia: {ident}")
    validas = [r for r in referencias if r["pregunta_id"] in preds]
    # comparar exige igualdad de IDs y aplica los validadores y fórmulas originales.
    clasificacion = comparar(validas, auditorias, evaluar_abstencion=False) if validas else None
    n = len(referencias)
    resumen = {
        "version_evaluacion": VERSION,
        "total": n,
        "cobertura_auditoria": {
            "auditorias_validas": len(auditorias), "fallos_validacion": len(fallos),
            "pendientes": 0, "tasa_valida": len(auditorias) / n,
            "fallos_ids": [r["pregunta_id"] for r in fallos],
        },
        "criterio": (
            "El total incluye todas las referencias. Precisión, recall, F1, macro-F1, "
            "exactitud y matrices en clasificacion_sobre_salidas_validas son condicionales "
            "a obtener una auditoría válida. Los fallos se reportan en cobertura, sin "
            "asignarles ninguna ni otra categoría, TP, FP, FN o TN. No representan aciertos. "
            "No se presentan estas métricas condicionales como rendimiento completo sobre el total."
        ),
        "distribucion_referencia_total": dict(Counter(r["categoria"] for r in referencias)),
        "clasificacion_sobre_salidas_validas": clasificacion,
        "fallos": [{
            "pregunta_id": f["pregunta_id"], "caso_id": caso_de(f),
            "estado": f["estado"], "mensaje": f["mensaje"],
            "categoria_referencia": refs[f["pregunta_id"]]["categoria"],
        } for f in fallos],
        "fallos_por_categoria_referencia": {
            categoria: sum(refs[i]["categoria"] == categoria for i in errores)
            for categoria in CATEGORIAS
        },
        "cobertura_por_caso": [],
    }
    for caso in sorted({caso_de(r) for r in referencias}):
        ids = {r["pregunta_id"] for r in referencias if caso_de(r) == caso}
        resumen["cobertura_por_caso"].append({
            "caso_id": caso, "total": len(ids), "auditorias_validas": len(ids & preds.keys()),
            "fallos_validacion": len(ids & errores.keys()),
            "tasa_valida": len(ids & preds.keys()) / len(ids),
        })
    if evaluar_abstencion:
        # Esta valoración pertenece a las respuestas naturales y abarca todo el conjunto,
        # incluido el texto cuya auditoría falló.
        resumen["abstencion"] = resumen_abstencion(referencias)
    return resumen


def exportar_con_cobertura(carpeta, tipo, resumen, conjunto):
    clasificacion = resumen["clasificacion_sobre_salidas_validas"]
    datos_matriz = clasificacion or {
        "total": 0, "confusion_categorias": [], "deteccion": deteccion([]),
    }
    destinos = exportar_matrices(carpeta, tipo, datos_matriz, conjunto)
    md = destinos[-1]
    lineas = md.read_text().splitlines()
    cobertura = resumen["cobertura_auditoria"]
    lineas[2:3] = [
        f"Conjunto: **{conjunto}**. Total original: **{resumen['total']}**. "
        f"Auditorías válidas: **{cobertura['auditorias_validas']}**. "
        f"Fallos de validación: **{cobertura['fallos_validacion']}**.",
        "", "Las matrices incluyen exclusivamente auditorías válidas. Los fallos se "
        "cuentan en la cobertura y no se convierten en predicciones de ninguna categoría.",
        "Los CSV conservan las seis clases y sus conteos suman el número de auditorías válidas.",
    ]
    if not clasificacion:
        lineas += ["No hay clasificaciones evaluables; las métricas de clasificación son no aplicables.", ""]
    escribir_atomico(md, "\n".join(lineas) + "\n")
    return destinos


def verificar_huellas(carpeta, referencias):
    ruta = carpeta / "referencias_originales.sha256"
    registradas = {}
    for linea in ruta.read_text().splitlines():
        digest, archivo = linea.split("  ", 1)
        p = Path(archivo)
        if not p.is_absolute():
            # Las rutas del registro se generan desde la raíz del proyecto.
            from experimento import PROYECTO
            p = PROYECTO / p
        if sha_archivo(p) != digest:
            raise ValueError(f"Cambió una referencia fijada antes de auditar: {p}")
        registradas[p.resolve()] = digest
    if referencias.resolve() not in registradas:
        raise ValueError("La referencia evaluada no está en el registro de huellas")
    return ruta


def evaluar(config, tipo):
    carpeta = carpeta_ejecucion(config)
    etiquetas = carpeta / ("anotadas/respuestas_rag.jsonl" if tipo == "natural"
                           else "controladas/respuestas_controladas.jsonl")
    fuente = carpeta / "raw/respuestas_rag.jsonl" if tipo == "natural" else etiquetas
    salida = carpeta / "auditoria" / ("auditoria_rag.jsonl" if tipo == "natural"
                                      else "auditoria_auditor.jsonl")
    ruta_fallos = carpeta / "auditoria" / f"fallos_auditoria_{tipo}.jsonl"
    with bloqueo(carpeta):
        referencias = leer_jsonl(etiquetas)
        originales = por_identificador(leer_jsonl(fuente), "fuente")
        refs = por_identificador(referencias, "referencias")
        entrada, _ = rutas_dataset(config)
        preguntas = por_identificador(leer_jsonl(entrada), "preguntas")
        if refs.keys() != originales.keys() or refs.keys() != preguntas.keys():
            raise ValueError("Las referencias deben cubrir exactamente el conjunto configurado")
        for r in referencias:
            ident = r["pregunta_id"]
            original, p = originales[ident], preguntas[ident]
            if any(r[k] != original[k] for k in ("npc", "pregunta", "respuesta", "momento_narrativo")) or caso_de(r) != caso_de(original):
                raise ValueError(f"Referencia que alteró su original: {ident}")
            if (r["npc"], r["pregunta"], r["momento_narrativo"]) != (p["npc_id"], p["pregunta"], p["momento_narrativo"]):
                raise ValueError(f"Entrada desalineada con el dataset: {ident}")
        auditorias = leer_jsonl(salida) if salida.exists() else []
        fallos = leer_jsonl(ruta_fallos) if ruta_fallos.exists() else []
        resumen = comparar_con_fallos(referencias, auditorias, fallos, tipo == "natural")
        entradas = [etiquetas, fuente, entrada, Path(__file__)]
        entradas += [p for p in (salida, ruta_fallos) if p.exists()]
        if config["conjunto"] == "prueba":
            entradas.append(verificar_huellas(carpeta, etiquetas))
        identidad = huella({str(p): sha_archivo(p) for p in entradas})[:12]
        registrar_etapa(config, f"evaluacion_con_fallos_v1_{tipo}_{identidad}", entradas)
        resumen["trazabilidad"] = {
            "alcance": "Tratamiento de fallos añadido tras observar test; fórmulas y auditor congelados sin cambios.",
            "herramienta": "Herramientas/evaluar_con_fallos.py", "sha256_herramienta": sha_archivo(Path(__file__)),
            "entradas_sha256": {str(p): sha_archivo(p) for p in entradas},
        }
        destino = carpeta / "metricas" / f"auditor_{tipo}_con_fallos.json"
        escribir_json(destino, resumen)
        exportar_con_cobertura(carpeta, tipo, resumen, config["conjunto"])
    print(json.dumps({"archivo": str(destino), "total": resumen["total"], **resumen["cobertura_auditoria"]},
                     ensure_ascii=False, indent=2))
    return resumen


if __name__ == "__main__":
    parser = argumentos("Evaluar auditorías válidas y reportar fallos sin omitir preguntas")
    parser.add_argument("--tipo", choices=["natural", "controlada"], default="natural")
    args = parser.parse_args()
    evaluar(cargar_configuracion(args.config), args.tipo)
