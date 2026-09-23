from pathlib import Path
import json
import sys


PROYECTO = Path(__file__).resolve().parent.parent
if __package__ in (None, ""):
    sys.path.insert(0, str(PROYECTO))

from Agentes.auditor import auditar_respuesta

respuestas_rag = PROYECTO / "Resultados" / "desarrollo"/ "respuestas_rag.jsonl"
respuestas_auditor = PROYECTO / "Resultados" / "desarrollo"/ "respuestas_para_auditor.jsonl"

RESULTADOS = PROYECTO / "Resultados" / "desarrollo"/ "auditoria"


def guardar_respuesta(archivo, registro):
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    if archivo == respuestas_rag:
        nombre = "auditoria_rag.jsonl"
    elif archivo == respuestas_auditor:
        nombre = "auditoria_auditor.jsonl"
    with (RESULTADOS / nombre).open("a", encoding="utf-8") as salida:
        salida.write(json.dumps(registro, ensure_ascii=False) + "\n")

def auditar_respuestas_rag():
    with respuestas_rag.open(encoding="utf-8") as archivo:
        for linea in archivo:
            if not linea.strip():
                continue
            pregunta = json.loads(linea)
            npc = pregunta["npc"]
            pregunta_texto = pregunta["pregunta"]
            respuesta = pregunta["respuesta"]
            momento_narrativo = pregunta["momento_narrativo"]
            auditoria = auditar_respuesta(npc, pregunta_texto, respuesta, momento_narrativo)
            guardar_respuesta(respuestas_rag, {
                "pregunta_id": pregunta["pregunta_id"],
                "pregunta": pregunta_texto,
                **auditoria,
            })
            print(f"NPC: {npc}\nPregunta: {pregunta_texto}\nRespuesta: {respuesta}\nAuditoría: {auditoria}\nMomento Narrativo: {momento_narrativo}.")

def auditar_respuestas_auditor():
    with respuestas_auditor.open(encoding="utf-8") as archivo:
        for linea in archivo:
            if not linea.strip():
                continue
            pregunta = json.loads(linea)
            npc = pregunta["npc"]
            pregunta_texto = pregunta["pregunta"]
            respuesta = pregunta["respuesta"]
            momento_narrativo = pregunta["momento_narrativo"]
            auditoria = auditar_respuesta(npc, pregunta_texto, respuesta, momento_narrativo)
            guardar_respuesta(respuestas_auditor, {
                "pregunta_id": pregunta["pregunta_id"],
                "pregunta": pregunta_texto,
                **auditoria,
            })
            print(f"NPC: {npc}\nPregunta: {pregunta_texto}\nRespuesta: {respuesta}\nAuditoría: {auditoria}\nMomento Narrativo: {momento_narrativo}.")
if __name__ == "__main__":
    auditar_respuestas_rag()
    auditar_respuestas_auditor()
