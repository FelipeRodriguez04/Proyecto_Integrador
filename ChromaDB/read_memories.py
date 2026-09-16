import chromadb
for npc in ("MJ", "YURI", "CONNORS"):
    cliente = chromadb.PersistentClient(
        path=f"./ChromaDB/{npc}"
    )
    memorias = cliente.get_collection("memorias")
    datos = memorias.get(include=["documents"])

    print(f"\n--- {npc}: {len(datos['ids'])} recuerdos ---")

    for ident, contenido in zip(datos["ids"], datos["documents"]):
        print(f"\n{ident}\n{contenido}")