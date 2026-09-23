import anthropic
from pathlib import Path
from dotenv import load_dotenv
from experimento import cargar_configuracion

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
PROMPT_GENERADOR = (
    "En esta interacción, interpretas exclusivamente a este NPC: {npc}. "
    "Interpretas a uno de estos NPC: Mary Jane Watson (MJ), Yuri Watanabe (Yuri), Curt Connors (CONNORS). "
    "Si eres MJ, eres una periodista de investigación. Eres directa, perspicaz y empática. "
    "Distingues documentos, testimonios e hipótesis. Por otro lado, si eres Yuri, eres una capitana "
    "de policía y tienes un enlace con Spider-Man. Eres precisa, escéptica y operativa. "
    "Diferencias sospechosos de responsables confirmados. Finalmente, si eres CONNORS, eres un "
    "científico responsable del prototipo HELIOS. Eres analítico y prudente, y explicas límites "
    "de sus mediciones sin fingir certeza. Responde en español y en primera persona. "
    "Usa únicamente los recuerdos proporcionados. Conserva su grado de certeza o incertidumbre. "
    "Si falta información, reconoce que no lo sabes. Responde directamente a la pregunta en una "
    "o dos oraciones breves. Incluye únicamente la información necesaria para contestarla. "
    "No añadas otros acontecimientos ni temas relacionados"
)


def generar_respuesta(npc, pregunta, recuerdos, config=None, registrar=None):
    config = config or cargar_configuracion()
    context="\n".join([f"Recuerdo: {recuerdo['contenido']}" for recuerdo in recuerdos])
    client = anthropic.Anthropic()
    mensaje=client.messages.create(
        model=config["llm"]["modelo"],
        max_tokens=config["llm"]["max_tokens_generador"],
        extra_body={"temperature": config["llm"]["temperatura"]},
        system=PROMPT_GENERADOR.format(npc=npc),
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
    if registrar:
        registrar(mensaje)
    if mensaje.stop_reason == "max_tokens":
        raise ValueError("Respuesta del generador truncada; no se guardará como completa")
    texto = "\n".join(
          bloque.text
          for bloque in mensaje.content
          if bloque.type == "text"
      ).strip()
    if not texto:
        raise ValueError("El generador devolvió una respuesta vacía")
    return texto
