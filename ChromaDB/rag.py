import chromadb
from pathlib import Path

carpeta=Path(__file__).resolve().parent
def recuperar_recuerdos(npc, pregunta, k=3):

    cliente=chromadb.PersistentClient(path=carpeta/npc)
    coleccion=cliente.get_collection("memorias")
    resultado=coleccion.query(
        query_texts=[pregunta],
        n_results=k,
        include=["documents", "distances"])
    return [
          {
              "memoria_id": ident,
              "contenido": contenido,
              "distancia": distancia,
          }
          for ident, contenido, distancia in zip(
              resultado["ids"][0],
              resultado["documents"][0],
              resultado["distances"][0],
          )
      ]