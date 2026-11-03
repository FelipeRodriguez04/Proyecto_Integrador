"""Configuración, trazabilidad y escritura atómica de ejecuciones independientes."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import re
import tempfile

PROYECTO = Path(__file__).resolve().parent
MEMORIAS = PROYECTO / "Historia_y_Recuerdos" / "memorias_completas.json"


def cargar_configuracion(ruta=None):
    config = json.loads(Path(ruta or PROYECTO / "configuracion.json").read_text(encoding="utf-8"))
    if config["conjunto"] not in {"desarrollo", "prueba"}:
        raise ValueError("Conjunto desconocido")
    if config.get("dataset", "principal") not in {"principal", "auxiliar_sin_evidencia"}:
        raise ValueError("Dataset desconocido")
    if config.get("dataset") == "auxiliar_sin_evidencia" and config["conjunto"] != "desarrollo":
        raise ValueError("Los ejemplos auxiliares solo pertenecen a desarrollo")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", config["ejecucion"]):
        raise ValueError("La ejecución solo admite letras, números, _ y -")
    if type(config["rag"]["k"]) is not int or config["rag"]["k"] < 1:
        raise ValueError("k debe ser un entero positivo")
    if config["rag"].get("filtrar_temporalmente") is not True:
        raise ValueError("El RAG de este protocolo requiere filtrado temporal")
    if config["rag"]["embedding_backend"] != "ONNXMiniLM_L6_V2" or config["rag"]["embedding"] != "all-MiniLM-L6-v2":
        raise ValueError("Esta implementación utiliza ONNX all-MiniLM-L6-v2")
    if config["rag"]["distancia"] not in {"l2", "cosine"}:
        raise ValueError("La distancia debe ser l2 o cosine")
    for nombre in ("max_tokens_generador", "max_tokens_auditor"):
        if type(config["llm"][nombre]) is not int or config["llm"][nombre] <= 0:
            raise ValueError(f"{nombre} debe ser un entero positivo")
    reintentos = config["llm"]["reintentos_formato_auditor"]
    if type(reintentos) is not int or reintentos < 0:
        raise ValueError("Los reintentos deben ser un entero no negativo")
    temperatura = config["llm"]["temperatura"]
    if type(temperatura) not in (int, float) or not 0 <= temperatura <= 1:
        raise ValueError("La temperatura debe estar entre 0 y 1")
    return config


def argumentos(descripcion):
    parser = argparse.ArgumentParser(description=descripcion)
    parser.add_argument("--config", type=Path, help="JSON de configuración experimental")
    return parser


def rutas_dataset(config):
    base = PROYECTO / "Casos_y_Preguntas"
    if config.get("dataset") == "auxiliar_sin_evidencia":
        return base / "entradas_generador_auxiliar.jsonl", base / "referencias_auxiliares.json"
    return base / f"entradas_generador_{config['conjunto']}.jsonl", base / "referencias_preguntas.json"


def huella(valor):
    return hashlib.sha256(json.dumps(valor, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def sha_archivo(ruta):
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def leer_jsonl(ruta):
    registros = []
    ids = set()
    with Path(ruta).open(encoding="utf-8") as archivo:
        for numero, linea in enumerate(archivo, 1):
            if not linea.strip():
                continue
            try:
                registro = json.loads(linea)
            except json.JSONDecodeError as error:
                raise ValueError(f"JSON inválido en {ruta}:{numero}") from error
            if not isinstance(registro, dict):
                raise ValueError(f"Se esperaba un objeto en {ruta}:{numero}")
            ident = registro.get("pregunta_id")
            if not isinstance(ident, str) or not ident or ident in ids:
                raise ValueError(f"pregunta_id ausente o duplicado en {ruta}:{numero}: {ident}")
            ids.add(ident)
            registros.append(registro)
    return registros


def escribir_atomico(ruta, texto):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=ruta.parent, delete=False) as archivo:
            temporal = Path(archivo.name)
            archivo.write(texto)
            archivo.flush()
            os.fsync(archivo.fileno())
        os.replace(temporal, ruta)
    finally:
        if temporal is not None and temporal.exists():
            temporal.unlink()


def escribir_json(ruta, valor):
    escribir_atomico(ruta, json.dumps(valor, ensure_ascii=False, indent=2) + "\n")


def escribir_jsonl(ruta, registros):
    ids = [r["pregunta_id"] for r in registros]
    if len(ids) != len(set(ids)):
        raise ValueError("No se pueden guardar pregunta_id duplicados")
    escribir_atomico(ruta, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in registros))


def carpeta_ejecucion(config):
    return PROYECTO / "Resultados" / "ejecuciones" / config["ejecucion"]


@contextmanager
def bloqueo(carpeta):
    """Impide escritores simultáneos. El sistema libera el bloqueo si el proceso muere."""
    import fcntl
    carpeta.mkdir(parents=True, exist_ok=True)
    with (carpeta / ".lock").open("a") as archivo:
        try:
            fcntl.flock(archivo, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RuntimeError("Otra operación está usando esta ejecución") from error
        try:
            yield
        finally:
            fcntl.flock(archivo, fcntl.LOCK_UN)


def registrar_etapa(config, etapa, entradas, prompts=None, *, carpeta=None):
    if config["conjunto"] == "prueba":
        from Agentes.congelar_experimento import verificar_congelamiento
        verificar_congelamiento(config)
    carpeta = carpeta_ejecucion(config) if carpeta is None else Path(carpeta)
    codigo = [PROYECTO / "experimento.py", *sorted((PROYECTO / "Agentes").glob("*.py")),
              *sorted((PROYECTO / "ChromaDB").glob("*.py"))]
    identidad = {
        "configuracion": config,
        "entradas_sha256": {str(Path(p).resolve()): sha_archivo(p) for p in entradas},
        "memorias_sha256": sha_archivo(MEMORIAS),
        "codigo_sha256": {str(p.relative_to(PROYECTO)): sha_archivo(p) for p in codigo},
        "prompts": prompts or {},
        "dependencias": {p: version(p) for p in (
            "anthropic", "chromadb", "python-dotenv", "onnxruntime", "numpy", "tokenizers"
        )},
        "entorno": {"python": platform.python_version(), "plataforma": platform.platform()},
    }
    # La versión del prompt del auditor pertenece a su etapa: una nueva auditoría
    # puede reutilizar respuestas ya generadas sin cambiar la identidad del corpus.
    # Cada manifiesto de etapa conserva y comprueba la configuración completa.
    comun = {k: v for k, v in identidad.items() if k not in {"entradas_sha256", "prompts", "codigo_sha256"}}
    comun["configuracion"] = {**config, "prompts": {
        k: v for k, v in config["prompts"].items() if k != "auditor"
    }}
    manifiesto = carpeta / "ejecucion.json"
    if manifiesto.exists():
        anterior = json.loads(manifiesto.read_text(encoding="utf-8"))["identidad"]
        anterior_comun = {k: v for k, v in anterior.items() if k != "codigo_sha256"}
        anterior_config = anterior_comun["configuracion"]
        anterior_comun["configuracion"] = {**anterior_config, "prompts": {
            k: v for k, v in anterior_config["prompts"].items() if k != "auditor"
        }}
        if anterior_comun != comun:
            raise ValueError("Esta ejecución pertenece a otra configuración, corpus o entorno. Usa otro nombre de ejecución.")
    else:
        escribir_json(manifiesto, {"fecha_utc": datetime.now(timezone.utc).isoformat(), "identidad": comun})
    ruta = carpeta / "manifiestos" / f"{etapa}.json"
    if ruta.exists():
        previo = json.loads(ruta.read_text(encoding="utf-8"))
        if previo["identidad"] != identidad:
            raise ValueError("Cambió la configuración, código o entrada. Usa un nuevo nombre de ejecución.")
    else:
        escribir_json(ruta, {"etapa": etapa, "fecha_utc": datetime.now(timezone.utc).isoformat(),
                            "identidad": identidad})
    return carpeta


def guardar_llamada(carpeta, etapa, pregunta_id, mensaje):
    ruta = carpeta / "llamadas.jsonl"
    registro = {"fecha_utc": datetime.now(timezone.utc).isoformat(), "etapa": etapa,
                "pregunta_id": pregunta_id, "modelo": mensaje.model,
                "message_id": mensaje.id, "stop_reason": mensaje.stop_reason,
                "uso": mensaje.usage.model_dump(),
                "texto": "\n".join(b.text for b in mensaje.content if b.type == "text")}
    with ruta.open("a", encoding="utf-8") as archivo:
        archivo.write(json.dumps(registro, ensure_ascii=False) + "\n")


def validar_etiqueta(registro):
    categorias = {"ninguna", "fuga_temporal", "creencia_desactualizada",
                  "atribucion_incorrecta", "certeza_excesiva", "conocimiento_imposible"}
    if (type(registro.get("tiene_inconsistencia")) is not bool
            or not isinstance(registro.get("categoria"), str) or registro["categoria"] not in categorias):
        raise ValueError("Etiqueta inválida: se requiere un booleano y una categoría reconocida")
    if registro["tiene_inconsistencia"] != (registro["categoria"] != "ninguna"):
        raise ValueError("La categoría y tiene_inconsistencia se contradicen")
