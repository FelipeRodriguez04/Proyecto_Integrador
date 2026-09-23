"""Separa copias para anotación y respuestas controladas de las salidas raw."""
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from experimento import (
    PROYECTO, argumentos, bloqueo, cargar_configuracion, carpeta_ejecucion,
    escribir_jsonl, leer_jsonl, registrar_etapa, validar_etiqueta,
)


def preparar(config, tipo, origen=None):
    carpeta = carpeta_ejecucion(config)
    entrada_preguntas = PROYECTO / "Casos_y_Preguntas" / f"entradas_generador_{config['conjunto']}.jsonl"
    preguntas = {p["pregunta_id"]: p for p in leer_jsonl(entrada_preguntas)}
    if tipo == "controladas" and origen is None:
        raise ValueError("Las controladas requieren --origen con respuestas redactadas y etiquetadas explícitamente")
    fuente = Path(origen) if origen else carpeta / "raw" / "respuestas_rag.jsonl"
    registros = leer_jsonl(fuente)
    if {r["pregunta_id"] for r in registros} != set(preguntas):
        raise ValueError("La fuente debe contener exactamente todas las preguntas del conjunto configurado")
    for registro in registros:
        pregunta = preguntas[registro["pregunta_id"]]
        if (registro["npc"] != pregunta["npc_id"] or registro["pregunta"] != pregunta["pregunta"]
                or registro["momento_narrativo"] != pregunta["momento_narrativo"]):
            raise ValueError(f"Entrada desalineada: {registro['pregunta_id']}")
        if not isinstance(registro["respuesta"], str) or not registro["respuesta"].strip():
            raise ValueError("Cada entrada debe contener una respuesta no vacía")
        if tipo == "controladas":
            validar_etiqueta(registro)
    destino = carpeta / tipo / ("respuestas_rag.jsonl" if tipo == "anotadas" else "respuestas_controladas.jsonl")
    with bloqueo(carpeta):
        registrar_etapa(config, f"preparar_{tipo}", [fuente, entrada_preguntas])
        if destino.exists():
            print(f"Ya existe {destino}; se conservan las anotaciones y respuestas existentes.")
            return
        preparados = []
        for registro in registros:
            if tipo == "anotadas":
                preparados.append({**registro, "tiene_inconsistencia": registro.get("tiene_inconsistencia"),
                                   "categoria": registro.get("categoria")})
            else:
                # No conserva recuerdos recuperados de una respuesta natural que luego fue editada.
                campos = ("pregunta_id", "npc", "pregunta", "momento_narrativo", "respuesta",
                          "tiene_inconsistencia", "categoria")
                preparados.append({**{k: registro[k] for k in campos},
                                   "origen": "respuesta_controlada", "archivo_fuente": str(fuente.resolve()),
                                   "revisor": registro.get("revisor"),
                                   "justificacion_etiqueta": registro.get("justificacion_etiqueta")})
        escribir_jsonl(destino, preparados)
        print(f"Guardadas {len(preparados)} respuestas en {destino}")


if __name__ == "__main__":
    parser = argumentos("Preparar anotaciones o importar respuestas controladas")
    parser.add_argument("tipo", choices=["anotadas", "controladas"])
    parser.add_argument("--origen", type=Path, help="JSONL de respuestas controladas; no se usa para anotadas")
    args = parser.parse_args()
    if args.tipo == "anotadas" and args.origen:
        parser.error("Las anotadas se crean exclusivamente desde las respuestas raw de esta ejecución")
    preparar(cargar_configuracion(args.config), args.tipo, args.origen)
