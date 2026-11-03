"""Identifica y verifica la versión experimental mediante SHA-256, sin ejecutar test."""
from collections import Counter
from datetime import datetime, timezone
from importlib.metadata import version
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Agentes.auditor import PROMPT_AUDITOR
from Agentes.generador import PROMPT_GENERADOR
from Agentes.metricas import CATEGORIAS, caso_de
from Agentes.reparador import (MAX_INTENTOS, MAX_TOKENS_REPARADOR, PROMPT_REPARADOR,
                              REINTENTOS_FORMATO, VERSION_REPARADOR)
from Agentes.reparar_respuestas import ABSTENCION_CONTINGENCIA, VERSION_SALIDA
from experimento import (PROYECTO, argumentos, cargar_configuracion, escribir_json,
                         huella, leer_jsonl, sha_archivo)

REGISTRO = PROYECTO / "Documentacion/CONGELAMIENTO_PRUEBA_FINAL_V1.json"
DEPENDENCIAS = ("anthropic", "chromadb", "python-dotenv", "onnxruntime", "numpy", "tokenizers")


def inventario_archivos():
    archivos = [PROYECTO / nombre for nombre in (
        "experimento.py", "requirements.txt", "configuracion.json", "configuracion_auxiliares.json",
        "configuracion_prueba.json", "Documentacion/PROTOCOLO_EVALUACION_FINAL.md")]
    for carpeta, patrones in (("Agentes", ("*.py",)), ("ChromaDB", ("*.py",)),
                              ("tests", ("test_*.py",)), ("Historia_y_Recuerdos", ("*.json", "*.md")),
                              ("Casos_y_Preguntas", ("*.json", "*.jsonl")),
                              ("Casos_y_Preguntas/fuentes", ("*.json", "*.md"))):
        for patron in patrones:
            archivos.extend((PROYECTO / carpeta).glob(patron))
    return {str(p.relative_to(PROYECTO)): sha_archivo(p) for p in sorted(set(archivos))}


def metadatos_dataset():
    base = PROYECTO / "Casos_y_Preguntas"
    grupos = {nombre: leer_jsonl(base / f"entradas_generador_{nombre}.jsonl")
              for nombre in ("desarrollo", "prueba")}
    casos = {c["caso_id"]: c for c in json.loads((base / "casos.json").read_text())}
    referencias = json.loads((base / "referencias_preguntas.json").read_text())
    conjuntos = {nombre: {caso_de(p) for p in preguntas} for nombre, preguntas in grupos.items()}
    if conjuntos["desarrollo"] & conjuntos["prueba"]:
        raise ValueError("Desarrollo y prueba comparten casos")
    resumen = {}
    for nombre, preguntas in grupos.items():
        cantidad = 120 if nombre == "desarrollo" else 180
        if len(preguntas) != cantidad or any(n != 10 for n in Counter(caso_de(p) for p in preguntas).values()):
            raise ValueError("El tamaño o la agrupación del dataset cambió")
        resumen[nombre] = {"preguntas": len(preguntas), "casos": sorted(conjuntos[nombre]),
            "ids": sorted(p["pregunta_id"] for p in preguntas),
            "preguntas_por_categoria_del_caso": dict(Counter(
                casos[caso_de(p)]["categoria_inconsistencia_a_evaluar"] for p in preguntas)),
            "referencias_vacias": sum(not referencias[p["pregunta_id"]]["evidencias_referencia_ids"] for p in preguntas)}
        balance = resumen[nombre]["preguntas_por_categoria_del_caso"]
        if set(balance) != set(CATEGORIAS) or any(n != cantidad // 6 for n in balance.values()):
            raise ValueError("La distribución de categorías del dataset cambió")
    return resumen


def crear_congelamiento(config=None, destino=None):
    config = config or cargar_configuracion(PROYECTO / "configuracion_prueba.json")
    destino = Path(destino) if destino is not None else REGISTRO
    if config["conjunto"] != "prueba":
        raise ValueError("El congelamiento corresponde al conjunto de prueba")
    if destino.exists():
        raise ValueError("El congelamiento ya existe; se conserva sin sobrescribir")
    ejecucion = PROYECTO / "Resultados/ejecuciones" / config["ejecucion"]
    if any(ejecucion.rglob("*.jsonl")):
        raise ValueError("La ejecución ya contiene respuestas; no puede registrarse como congelada antes de test")
    identidad = {
        "configuracion": config, "archivos_sha256": inventario_archivos(),
        "python": platform.python_version(), "dependencias": {p: version(p) for p in DEPENDENCIAS},
        "prompts": {nombre: {"version": version_prompt, "sha256": hashlib.sha256(texto.encode("utf-8")).hexdigest()}
                    for nombre, version_prompt, texto in (
                        ("generador", config["prompts"]["generador"], PROMPT_GENERADOR),
                        ("auditor", config["prompts"]["auditor"], PROMPT_AUDITOR),
                        ("reparador", VERSION_REPARADOR, PROMPT_REPARADOR))},
        "reparacion": {"max_intentos": MAX_INTENTOS, "max_tokens": MAX_TOKENS_REPARADOR,
                       "reintentos_adicionales_formato": REINTENTOS_FORMATO},
        "salida": {"version": VERSION_SALIDA, "abstencion": ABSTENCION_CONTINGENCIA},
        "prioridad_categorias": list(CATEGORIAS[:-1]), "dataset": metadatos_dataset(),
    }
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=PROYECTO, text=True).strip()
    estado_git = subprocess.check_output(["git", "status", "--short"], cwd=PROYECTO, text=True).splitlines()
    registro = {"fecha_utc": datetime.now(timezone.utc).isoformat(), "estado": "congelado",
        "identificador": config["ejecucion"], "commit_base": commit,
        "identificacion": "Huellas de los archivos exactos y commit base; no implica un commit nuevo",
        "estado_git_al_registrar": estado_git, "plataforma": platform.platform(),
        "huella_version": huella(identidad), "identidad": identidad,
        "exclusiones": "Credenciales, índices reconstruibles, archivos de resultados y anotaciones futuras. No se ejecutaron preguntas de test."}
    escribir_json(destino, registro)
    return registro


def verificar_congelamiento(config=None, ruta=None):
    config = config or cargar_configuracion(PROYECTO / "configuracion_prueba.json")
    ruta = Path(ruta) if ruta is not None else REGISTRO
    if not ruta.exists():
        raise ValueError("Falta el registro de congelamiento de prueba; completa el punto 4 antes de ejecutar test")
    registro = json.loads(ruta.read_text(encoding="utf-8"))
    identidad = registro["identidad"]
    if huella(identidad) != registro["huella_version"]:
        raise ValueError("El registro de congelamiento fue alterado")
    if config != identidad["configuracion"]:
        raise ValueError("La configuración no coincide con la versión congelada")
    actual = inventario_archivos()
    esperado = identidad["archivos_sha256"]
    cambios = [p for p in sorted(actual.keys() | esperado.keys()) if actual.get(p) != esperado.get(p)]
    if cambios:
        raise ValueError("Cambió la versión congelada: " + ", ".join(cambios))
    if platform.python_version() != identidad["python"] or {p: version(p) for p in DEPENDENCIAS} != identidad["dependencias"]:
        raise ValueError("El entorno no coincide con las versiones congeladas")
    return registro


if __name__ == "__main__":
    parser = argumentos("Registrar o verificar la versión congelada, sin API ni experimentos")
    modo = parser.add_mutually_exclusive_group()
    modo.add_argument("--crear", action="store_true", help="Crear el registro una única vez")
    modo.add_argument("--verificar", action="store_true", help="Comprobar archivos y parámetros congelados")
    args = parser.parse_args()
    config = cargar_configuracion(args.config or PROYECTO / "configuracion_prueba.json")
    registro = crear_congelamiento(config) if args.crear else verificar_congelamiento(config)
    print(json.dumps({"estado": "creado" if args.crear else "verificado", "ejecucion": registro["identificador"],
                      "huella_version": registro["huella_version"], "archivo": str(REGISTRO)}, ensure_ascii=False, indent=2))
