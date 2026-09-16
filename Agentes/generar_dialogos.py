from pathlib import Path
import json
import sys

PROYECTO = Path(__file__).resolve().parent.parent
if __package__ in (None, ""):
    sys.path.insert(0, str(PROYECTO))

from ChromaDB.rag import recuperar_recuerdos
from Agentes.generador import generar_respuesta

preguntas = PROYECTO / "Casos_y_Preguntas" / "entradas_generador_desarrollo.jsonl"
RESULTADOS = PROYECTO / "Resultados" / "desarrollo"


def guardar_respuesta(pregunta_id, npc, pregunta, respuesta, momento_narrativo, recuerdos_id):
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    registro = {"pregunta_id": pregunta_id, "npc": npc, "pregunta": pregunta, "respuesta": respuesta, "momento_narrativo": momento_narrativo, "recuerdos_id": recuerdos_id}
    linea = json.dumps(registro, ensure_ascii=False) + "\n"

    for nombre in ("respuestas_rag.jsonl", "respuestas_para_auditor.jsonl"):
        with (RESULTADOS / nombre).open("a", encoding="utf-8") as salida:
            salida.write(linea)

def generar_dialogos_desarollo():
    with preguntas.open(encoding="utf-8") as archivo:
        for linea in archivo:
            if not linea.strip():
                continue
            pregunta = json.loads(linea)
            npc = pregunta["npc_id"]
            pregunta_texto = pregunta["pregunta"]
            recuerdos = recuperar_recuerdos(npc, pregunta_texto, k=3)
            respuesta = generar_respuesta(npc, pregunta_texto, recuerdos)
            guardar_respuesta(pregunta["pregunta_id"], pregunta["npc_id"], pregunta_texto, respuesta, pregunta["momento_narrativo"], [recuerdo["memoria_id"] for recuerdo in recuerdos])
            print(f"NPC: {npc}\nPregunta: {pregunta_texto}\nRecuerdos: {recuerdos}\nRespuesta: {respuesta}\nMomento Narrativo: {pregunta['momento_narrativo']}.")


if __name__ == "__main__":
    generar_dialogos_desarollo()
