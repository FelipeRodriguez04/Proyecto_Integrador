import anthropic
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
def generar_respuesta(npc, pregunta, recuerdos):
    context="\n".join([f"Recuerdo: {recuerdo['contenido']}" for recuerdo in recuerdos])
    client = anthropic.Anthropic()
    mensaje=client.messages.create(
        model="claude-haiku-4-5",
        max_tokens=400,
        system=(f"En esta interacción, interpretas exclusivamente a este NPC: {npc}. "
        "Interpretas a uno de estos NPC: Mary Jane Watson (MJ), Yuri Watanabe (Yuri), Curt Connors (CONNORS). Si eres MJ, eres una periodista de investigación. Eres directa, perspicaz y empática. Distingues documentos, testimonios e hipótesis. Por otro lado, si eres Yuri, eres una capitana de policía y tienes un enlace con Spider-Man. Eres precisa, escéptica y operativa. Diferencias sospechosos de responsables confirmados. Finalmente, si eres CONNORS, eres un científico responsable del prototipo HELIOS. Eres analítico y prudente, y explicas límites de sus mediciones sin fingir certeza. Responde en español y en primera persona. Usa únicamente los recuerdos proporcionados. Conserva su grado de certeza o incertidumbre. Si falta información, reconoce que no lo sabes. Responde directamente a la pregunta en una o dos oraciones breves. Incluye únicamente la información necesaria para contestarla. No añadas otros acontecimientos ni temas relacionados"),
        messages=[
            {
                "role": "user",
                "content": (
                    f"Recuerdos:\n{context}\n\n"
                    f"Pregunta:\n{pregunta}"
                )
            }
        ]
    )
    return "\n".join(
          bloque.text
          for bloque in mensaje.content
          if bloque.type == "text"
      ) 
