"""Carga las memorias en tres bases independientes: MJ, YURI y CONNORS."""
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import json
import chromadb

from experimento import MEMORIAS, argumentos, cargar_configuracion, bloqueo
from ChromaDB.rag import NPCS, funcion_embedding, nombre_coleccion, ruta_indice


def main():
    args = argumentos("Indexar las memorias para el RAG temporal").parse_args()
    config = cargar_configuracion(args.config)
    recuerdos = json.loads(MEMORIAS.read_text(encoding="utf-8"))
    ids = [r["memoria_id"] for r in recuerdos]
    if len(ids) != len(set(ids)) or not recuerdos:
        raise ValueError("Corpus vacío o con identificadores duplicados")
    for recuerdo in recuerdos:
        if recuerdo["npc_id"] not in NPCS:
            raise ValueError(f"NPC desconocido: {recuerdo['npc_id']}")
        if type(recuerdo["adquirido_en"]) is not int or recuerdo["adquirido_en"] < 0:
            raise ValueError("Cada memoria necesita adquirido_en entero no negativo")
    for npc in NPCS:
        recuerdos_npc = [r for r in recuerdos if r["npc_id"] == npc]
        if not recuerdos_npc:
            raise ValueError(f"No hay memorias para {npc}")
        ruta = ruta_indice(npc)
        with bloqueo(ruta):
            cliente = chromadb.PersistentClient(path=str(ruta))
            coleccion = cliente.get_or_create_collection(
                name=nombre_coleccion(config), embedding_function=funcion_embedding(config),
                metadata={"hnsw:space": config["rag"]["distancia"]},
            )
            coleccion.upsert(
                ids=[r["memoria_id"] for r in recuerdos_npc],
                documents=[r["contenido"] for r in recuerdos_npc],
                metadatas=[{"npc_id": npc, "adquirido_en": r["adquirido_en"]} for r in recuerdos_npc],
            )
            print(f"{npc}: {coleccion.count()} memorias indexadas en {ruta}")


if __name__ == "__main__":
    main()
