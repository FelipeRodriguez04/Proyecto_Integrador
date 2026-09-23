from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import chromadb
from experimento import argumentos, cargar_configuracion
from ChromaDB.rag import NPCS, nombre_coleccion, ruta_indice


def main():
    args = argumentos("Leer las memorias de las tres bases de NPCs").parse_args()
    config = cargar_configuracion(args.config)
    for npc in NPCS:
        cliente = chromadb.PersistentClient(path=str(ruta_indice(npc)))
        memorias = cliente.get_collection(nombre_coleccion(config), embedding_function=None)
        datos = memorias.get(include=["documents", "metadatas"])
        print(f"\n--- {npc}: {len(datos['ids'])} recuerdos ---")
        for ident, contenido, metadata in zip(datos["ids"], datos["documents"], datos["metadatas"]):
            print(f"\n{ident} (adquirido_en={metadata['adquirido_en']})\n{contenido}")


if __name__ == "__main__":
    main()
