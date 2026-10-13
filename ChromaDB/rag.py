"""Recuperación semántica sobre memorias temporalmente elegibles."""
from functools import lru_cache
import json

import chromadb
from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2

from experimento import MEMORIAS, PROYECTO, cargar_configuracion, huella, sha_archivo
from Agentes.memoria_temporal import construir_perspectiva


def funcion_embedding(config):
    embedding = ONNXMiniLM_L6_V2(preferred_providers=["CPUExecutionProvider"])
    if embedding.MODEL_NAME != config["rag"]["embedding"] or embedding._MODEL_SHA256 != config["rag"]["embedding_sha256"]:
        raise ValueError("El modelo de embeddings instalado no coincide con la configuración")
    return embedding


NPCS = ("MJ", "YURI", "CONNORS")


def ruta_indice(npc):
    if npc not in NPCS:
        raise ValueError(f"NPC desconocido: {npc}")
    return PROYECTO / "ChromaDB" / npc


def nombre_coleccion(config):
    # Versiona la colección dentro de cada base sin sobrescribir las memorias antiguas.
    identidad = {"corpus": sha_archivo(MEMORIAS), "embedding": config["rag"]["embedding"],
                 "sha256": config["rag"]["embedding_sha256"], "distancia": config["rag"]["distancia"]}
    return "memorias_temporales_" + huella(identidad)


@lru_cache(maxsize=4)
def _coleccion(ruta, configuracion_json):
    config = json.loads(configuracion_json)
    cliente = chromadb.PersistentClient(path=ruta)
    try:
        return cliente.get_collection(nombre_coleccion(config), embedding_function=funcion_embedding(config))
    except chromadb.errors.NotFoundError as error:
        raise RuntimeError("Falta el índice. Ejecuta python -m ChromaDB.load_memories con la misma configuración.") from error


def recuperar_recuerdos(npc, pregunta, momento_narrativo, k=None, config=None):
    config = config or cargar_configuracion()
    k = config["rag"]["k"] if k is None else k
    if type(k) is not int or k < 1 or type(momento_narrativo) is not int or momento_narrativo < 0:
        raise ValueError("k debe ser positivo y momento_narrativo un entero no negativo")
    coleccion = _coleccion(str(ruta_indice(npc)), json.dumps(config, sort_keys=True))
    corpus = json.loads(MEMORIAS.read_text(encoding="utf-8"))
    perspectiva = construir_perspectiva(npc, momento_narrativo, corpus)
    disponibles = {m["memoria_id"]: m for m in perspectiva["recuerdos_disponibles"]}
    total_esperado = sum(r["npc_id"] == npc for r in corpus)
    if coleccion.count() != total_esperado:
        raise RuntimeError("El índice está incompleto. Vuelve a ejecutar ChromaDB.load_memories.")
    where = {"$and": [{"npc_id": npc}, {"adquirido_en": {"$lte": momento_narrativo}}]}
    # El filtro se aplica ANTES de ordenar por similitud, no al top-k ya recuperado.
    elegibles = coleccion.get(where=where, include=[])["ids"]
    if not elegibles:
        return []
    resultado = coleccion.query(
        query_texts=[pregunta], n_results=min(k, len(elegibles)), where=where,
        include=["documents", "distances", "metadatas"],
    )
    recuperados = []
    for ident, contenido, distancia, metadata in zip(
            resultado["ids"][0], resultado["documents"][0],
            resultado["distances"][0], resultado["metadatas"][0],
    ):
        memoria = disponibles.get(ident)
        if memoria is None or contenido != memoria["contenido"] or metadata["adquirido_en"] != memoria["adquirido_en"]:
            raise RuntimeError("El índice no coincide con el corpus temporal. Vuelve a cargar las memorias.")
        recuperados.append({**memoria, "distancia": distancia})
    return recuperados
