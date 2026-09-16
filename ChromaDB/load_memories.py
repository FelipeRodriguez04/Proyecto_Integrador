from pathlib import Path
import chromadb
import json


def main():
    carpeta = Path(__file__).resolve().parent
    archivo = (
      carpeta.parent
      / "Historia_y_Recuerdos"
      / "memorias_completas.json"
  )
    recuerdos = json.loads(archivo.read_text(encoding="utf-8"))

    for npc in ("MJ", "YURI", "CONNORS"):
        ruta = carpeta / npc
        cliente = chromadb.PersistentClient(path=str(ruta))
        memorias = cliente.get_or_create_collection(name="memorias")
        recuerdos_npc = [r for r in recuerdos if r["npc_id"] == npc]
        if recuerdos_npc:
              memorias.upsert(
                ids=[r["memoria_id"] for r in recuerdos_npc],
                documents=[r["contenido"] for r in recuerdos_npc],
              )
        print(f"{npc}: {ruta} — {memorias.count()} recuerdos")


if __name__ == "__main__":
    main()
