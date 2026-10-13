"""Métricas descriptivas y bootstrap que mantiene juntas las preguntas de un caso."""
from collections import Counter, defaultdict
import random
from statistics import mean

CATEGORIAS = ("fuga_temporal", "creencia_desactualizada", "atribucion_incorrecta",
              "certeza_excesiva", "conocimiento_imposible", "ninguna")


def caso_de(registro):
    ident = registro.get("pregunta_id", "sin_identificador")
    derivado = ident.rsplit("_P", 1)[0]
    caso = registro.get("caso_id")
    if caso and "_P" in ident and caso != derivado:
        raise ValueError("caso_id no coincide con el identificador de pregunta")
    return caso or derivado


def dividir(numerador, denominador):
    return numerador / denominador if denominador else 0.0


def deteccion(pares, clases_macro=None):
    confusion = Counter((r, p) for r, p in pares)
    tp = sum(n for (r, p), n in confusion.items() if r != "ninguna" and p != "ninguna")
    fp = sum(n for (r, p), n in confusion.items() if r == "ninguna" and p != "ninguna")
    fn = sum(n for (r, p), n in confusion.items() if r != "ninguna" and p == "ninguna")
    tn = confusion[("ninguna", "ninguna")]
    categorias = {}
    for categoria in CATEGORIAS:
        aciertos = confusion[(categoria, categoria)]
        soporte = sum(n for (r, _), n in confusion.items() if r == categoria)
        predicciones = sum(n for (_, p), n in confusion.items() if p == categoria)
        categorias[categoria] = {
            "soporte": soporte, "predicciones": predicciones,
            "precision": dividir(aciertos, predicciones), "sensibilidad": dividir(aciertos, soporte),
            "f1": dividir(2 * aciertos, soporte + predicciones),
        }
    clases_macro = clases_macro or [c for c in CATEGORIAS if categorias[c]["soporte"]]
    return {
        "precision": dividir(tp, tp + fp), "sensibilidad": dividir(tp, tp + fn),
        "f1": dividir(2 * tp, 2 * tp + fp + fn),
        "exactitud_categoria": dividir(sum(r == p for r, p in pares), len(pares)),
        "exactitud_binaria": dividir(tp + tn, len(pares)),
        "macro_f1": mean(categorias[c]["f1"] for c in clases_macro) if clases_macro else 0.0,
        "clases_macro_f1": list(clases_macro), "por_categoria": categorias,
        "confusion_binaria": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
        "convencion_division_por_cero": "0; interpretar junto al soporte y número de predicciones",
    }


def intervalos_por_caso(registros, calcular, campos, repeticiones=2000, semilla=42):
    grupos = defaultdict(list)
    for registro in registros:
        grupos[caso_de(registro)].append(registro)
    salida = {"unidad": "caso", "casos": len(grupos), "nivel": 0.95,
              "metodo": "bootstrap_percentil_por_casos", "semilla": semilla,
              "repeticiones": repeticiones, "intervalos": {c: None for c in campos}}
    if len(grupos) < 2:
        salida["motivo"] = "Se requieren al menos dos casos para estimar incertidumbre entre casos"
        return salida
    rng = random.Random(semilla)
    bloques = list(grupos.values())
    valores = {c: [] for c in campos}
    for _ in range(repeticiones):
        muestra = [r for bloque in rng.choices(bloques, k=len(bloques)) for r in bloque]
        metricas = calcular(muestra)
        for campo in campos:
            if metricas[campo] is not None:
                valores[campo].append(float(metricas[campo]))
    for campo, datos in valores.items():
        if datos:
            datos.sort()
            salida["intervalos"][campo] = {
                "inferior": datos[int((len(datos) - 1) * 0.025)],
                "superior": datos[int((len(datos) - 1) * 0.975)],
                "repeticiones_validas": len(datos),
            }
    return salida


def evidencia_completa(ids, referencias):
    """Todos los IDs de referencia están presentes; sin referencia no se evalúa."""
    return set(referencias) <= set(ids) if referencias else None


def resumen_recuperacion(registros):
    valores = [r.get("evidencia_completa_contexto") for r in registros]
    evaluables = [v for v in valores if v is not None]
    return {
        "metrica": "Evidencia completa en contexto",
        "evaluables": len(evaluables),
        "sin_evidencia_directa": len(registros) - len(evaluables),
        "aciertos": sum(evaluables),
        "tasa": sum(evaluables) / len(evaluables) if evaluables else None,
    }


def resumen_abstencion(referencias):
    """La adecuación requiere juicio humano; no se infiere de frases ni del auditor."""
    clases = {"adecuada", "innecesaria", "respuesta_sin_evidencia", "no_aplica"}
    valores = [r.get("evaluacion_abstencion") for r in referencias]
    if any(v is not None and (not isinstance(v, str) or v not in clases) for v in valores):
        raise ValueError("evaluacion_abstencion debe ser adecuada, innecesaria, respuesta_sin_evidencia, no_aplica o null")
    conteos = Counter(v for v in valores if v is not None)
    evaluables = sum(conteos[c] for c in clases if c != "no_aplica")
    for r in referencias:
        if r.get("evaluacion_abstencion") not in (None, "no_aplica") and (
            not isinstance(r.get("justificacion_abstencion"), str) or not r["justificacion_abstencion"].strip()
        ):
            raise ValueError("La valoración de abstención requiere justificacion_abstencion")
    return {
        "total_anotadas": sum(conteos.values()), "sin_anotar": valores.count(None),
        "evaluables": evaluables, "conteos": {c: conteos[c] for c in sorted(clases)},
        "tasa_adecuada": conteos["adecuada"] / evaluables if evaluables else None,
        "criterio": "Referencia humana; los null se excluyen, no se convierten en aciertos",
    }
