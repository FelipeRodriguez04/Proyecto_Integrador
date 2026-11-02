"""Exporta matrices de conteos existentes, sin generar predicciones ni llamar al LLM."""
from collections import Counter
import csv
import io
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Agentes.metricas import CATEGORIAS
from experimento import (argumentos, bloqueo, cargar_configuracion, carpeta_ejecucion,
                         escribir_atomico, registrar_etapa, sha_archivo)

NOMBRES = ("Fuga temporal", "Creencia desactualizada", "Atribución incorrecta",
           "Certeza excesiva", "Conocimiento imposible", "Sin inconsistencia")


def matrices_confusion(resumen):
    """Filas = referencia; columnas = auditor. Conserva las seis clases."""
    posiciones = {c: i for i, c in enumerate(CATEGORIAS)}
    categorias = [[0] * len(CATEGORIAS) for _ in CATEGORIAS]
    for fila in resumen["confusion_categorias"]:
        n = fila["n"]
        if type(n) is not int or n < 0 or fila["referencia"] not in posiciones or fila["auditor"] not in posiciones:
            raise ValueError("Conteo o categoría de confusión inválido")
        categorias[posiciones[fila["referencia"]]][posiciones[fila["auditor"]]] += n
    if sum(map(sum, categorias)) != resumen["total"]:
        raise ValueError("La matriz multiclase no coincide con el total")
    conteos = Counter()
    for i, referencia in enumerate(CATEGORIAS):
        for j, prediccion in enumerate(CATEGORIAS):
            if referencia == "ninguna":
                clave = "tn" if prediccion == "ninguna" else "fp"
            else:
                clave = "fn" if prediccion == "ninguna" else "tp"
            conteos[clave] += categorias[i][j]
    if dict(conteos) != resumen["deteccion"]["confusion_binaria"]:
        raise ValueError("Las confusiones binaria y multiclase no coinciden")
    binaria = [[conteos["tn"], conteos["fp"]], [conteos["fn"], conteos["tp"]]]
    return binaria, categorias


def exportar_matrices(carpeta, tipo, resumen, conjunto):
    if tipo not in {"natural", "controlada"}:
        raise ValueError("Tipo desconocido")
    binaria, categorias = matrices_confusion(resumen)
    grupos = [("binaria", ("Sin inconsistencia", "Con inconsistencia"), binaria),
              ("categorias", NOMBRES, categorias)]
    lineas = [f"# Matrices del auditor — {tipo}", "", f"Conjunto: **{conjunto}**. Respuestas: **{resumen['total']}**.",
              "", "Filas: referencia humana. Columnas: predicción del auditor. Los valores son conteos de respuestas.", ""]
    destinos = []
    for nombre, etiquetas, matriz in grupos:
        contenido = io.StringIO()
        writer = csv.writer(contenido, lineterminator="\n")
        writer.writerow(["Referencia / Auditor", *etiquetas])
        writer.writerows([[etiqueta, *fila] for etiqueta, fila in zip(etiquetas, matriz)])
        destino = Path(carpeta) / "metricas" / f"matriz_{nombre}_{tipo}.csv"
        escribir_atomico(destino, contenido.getvalue())
        destinos.append(destino)
        lineas += [f"## {'Detección binaria' if nombre == 'binaria' else 'Clasificación en seis categorías'}", "",
                   "| Referencia / Auditor | " + " | ".join(etiquetas) + " |",
                   "| --- | " + " | ".join("---:" for _ in etiquetas) + " |"]
        lineas += ["| " + etiqueta + " | " + " | ".join(map(str, fila)) + " |"
                   for etiqueta, fila in zip(etiquetas, matriz)]
        lineas.append("")
    lineas += ["En detección binaria, confundir dos categorías de error sigue contando como detectar una inconsistencia.",
               "En clasificación multiclase, esa misma confusión queda fuera de la diagonal.", "",
               "Las preguntas de un mismo caso comparten contexto; estos conteos no implican observaciones independientes.", ""]
    destino = Path(carpeta) / "metricas" / f"matrices_{tipo}.md"
    escribir_atomico(destino, "\n".join(lineas))
    return [*destinos, destino]


def exportar(config, tipo):
    carpeta = carpeta_ejecucion(config)
    with bloqueo(carpeta):
        fuente = carpeta / "metricas" / f"auditor_{tipo}.json"
        resumen = json.loads(fuente.read_text(encoding="utf-8"))
        matrices_confusion(resumen)
        registrar_etapa(config, f"reportes_matrices_v1_{tipo}_{sha_archivo(fuente)[:12]}", [fuente])
        destinos = exportar_matrices(carpeta, tipo, resumen, config["conjunto"])
    print("\n".join(str(p) for p in destinos))
    return destinos


if __name__ == "__main__":
    parser = argumentos("Exportar matrices de confusión existentes a CSV y Markdown, sin API")
    parser.add_argument("--tipo", choices=["natural", "controlada", "ambas"], default="ambas")
    args = parser.parse_args()
    config = cargar_configuracion(args.config)
    for tipo in ("natural", "controlada") if args.tipo == "ambas" else (args.tipo,):
        exportar(config, tipo)
