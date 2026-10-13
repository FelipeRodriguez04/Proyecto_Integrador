"""Perspectiva del NPC al final de una escena, sin revelar anotaciones futuras."""
from copy import deepcopy
import json

from experimento import MEMORIAS


def construir_perspectiva(npc, momento_narrativo, memorias=None):
    """Separa el corpus para auditoría y construye recuerdos seguros para generación.

    La vigencia usa [valid_from, valid_to). Una sustitución solo tiene efecto
    cuando su recuerdo nuevo ya fue adquirido. El estado final del corpus y las
    fechas de cierre futuras nunca se copian a la perspectiva del personaje.
    """
    if type(momento_narrativo) is not int or momento_narrativo < 0:
        raise ValueError("El momento narrativo debe ser un entero no negativo")
    if memorias is None:
        memorias = json.loads(MEMORIAS.read_text(encoding="utf-8"))
    propias = [m for m in memorias if m["npc_id"] == npc]
    if not propias:
        raise ValueError(f"No hay memorias para el NPC {npc!r}")
    por_id = {m["memoria_id"]: m for m in propias}
    if len(por_id) != len(propias):
        raise ValueError("Identificadores de memoria duplicados")
    for memoria in propias:
        adquisicion = memoria["adquirido_en"]
        inicio, fin = memoria["valid_from"], memoria["valid_to"]
        if any(type(t) is not int or t < 0 for t in (adquisicion, inicio)):
            raise ValueError("Adquisición e inicio de vigencia deben ser enteros no negativos")
        if fin is not None and (type(fin) is not int or fin < inicio):
            raise ValueError("Intervalo de vigencia inválido")
        for anterior in memoria["supersedes"]:
            if anterior not in por_id or por_id[anterior]["adquirido_en"] > adquisicion:
                raise ValueError("Una sustitución debe referirse a una memoria previa del mismo NPC")
            if anterior == memoria["memoria_id"]:
                raise ValueError("Una memoria no puede sustituirse a sí misma")

    disponibles = [m for m in propias if m["adquirido_en"] <= momento_narrativo]
    futuras = [m for m in propias if m["adquirido_en"] > momento_narrativo]
    reemplazos = {ident: [] for ident in por_id}
    for memoria in disponibles:
        for anterior in memoria["supersedes"]:
            reemplazos[anterior].append(memoria)

    seguros = []
    for memoria in disponibles:
        ident = memoria["memoria_id"]
        conocidos = sorted(reemplazos[ident], key=lambda m: (m["adquirido_en"], m["memoria_id"]))
        inicio, fin = memoria["valid_from"], memoria["valid_to"]
        # Si el cierre corresponde a una sustitución aún no adquirida, no puede
        # utilizarse para cambiar la creencia del personaje ni revelarle su fecha.
        tiene_sustituta = any(ident in m["supersedes"] for m in propias)
        fin_conocido = fin if fin is not None and fin <= momento_narrativo and (
            not tiene_sustituta or conocidos
        ) else None
        if conocidos:
            cierre_sustitucion = min(m["adquirido_en"] for m in conocidos)
            fin_conocido = min(fin_conocido, cierre_sustitucion) if fin_conocido is not None else cierre_sustitucion
        estado = "sustituido" if conocidos else "vigente"
        seguros.append({
            "memoria_id": ident,
            "npc_id": npc,
            "tema": memoria["tema"],
            "contenido": memoria["contenido"],
            "procedencia": deepcopy(memoria["procedencia"]),
            "certeza": memoria["certeza"],
            "adquirido_en": memoria["adquirido_en"],
            "momento_hecho": memoria["momento_hecho"],
            "valid_from": inicio if inicio <= momento_narrativo else None,
            "valid_to": fin_conocido,
            "estado": estado,
            "supersedes": list(memoria["supersedes"]),
            "actualizaciones_ids": [m["memoria_id"] for m in conocidos],
        })
    return {
        "memorias_disponibles": deepcopy(disponibles),
        "memorias_futuras": deepcopy(futuras),
        "recuerdos_disponibles": seguros,
    }


def construir_contexto(npc, momento_narrativo, recuperados, memorias=None):
    """Conserva el top-k y añade su cadena de sustituciones ya adquiridas.

    Las actualizaciones no son vecinos semánticos adicionales ni participan en
    Evidence Hit@k. El contexto se reconstruye desde el corpus autoritativo.
    """
    perspectiva = construir_perspectiva(npc, momento_narrativo, memorias)
    disponibles = {m["memoria_id"]: m for m in perspectiva["recuerdos_disponibles"]}
    ids = [m["memoria_id"] for m in recuperados]
    if len(ids) != len(set(ids)):
        raise ValueError("Recuerdos recuperados duplicados")
    if any(ident not in disponibles for ident in ids):
        raise ValueError("El contexto contiene memorias futuras, ajenas o desconocidas")
    seleccionados = [deepcopy(disponibles[ident]) for ident in ids]
    visitados = set(ids)
    pendientes = list(ids)
    actualizaciones = []
    for ident in pendientes:
        for nuevo in disponibles[ident]["actualizaciones_ids"]:
            if nuevo not in visitados:
                visitados.add(nuevo)
                pendientes.append(nuevo)
                actualizaciones.append(deepcopy(disponibles[nuevo]))
    return {"recuerdos_semanticos": seleccionados, "actualizaciones": actualizaciones}
