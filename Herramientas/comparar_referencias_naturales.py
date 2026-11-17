"""Reproduce el efecto de tres cambios de referencia con auditorías guardadas."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil

from Agentes.metricas import deteccion


PROYECTO = Path(__file__).resolve().parent.parent
EJECUCION = PROYECTO / "Resultados/ejecuciones/prueba_final_v1"
HISTORICO = PROYECTO / "Resultados/verificacion_tecnica/2026-11-03"
DESTINO = EJECUCION / "revision_etiquetas"


def leer_jsonl(ruta):
    return [json.loads(linea) for linea in ruta.read_text(encoding="utf-8").splitlines() if linea.strip()]


def escribir_json(ruta, datos):
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def calcular(referencias, auditorias):
    pares = [(r["categoria"], auditorias[r["pregunta_id"]]["categoria"])
             for r in referencias if r["pregunta_id"] in auditorias]
    return deteccion(pares)


def comparar():
    anotadas = EJECUCION / "anotadas/respuestas_rag.jsonl"
    raw = EJECUCION / "raw/respuestas_rag.jsonl"
    auditoria = EJECUCION / "auditoria/auditoria_rag.jsonl"
    fallos = EJECUCION / "auditoria/fallos_auditoria_natural.jsonl"
    historial = HISTORICO / "preclasificacion_naturales_prueba_final_v1.json"
    revision = HISTORICO / "revision_auditorias_naturales_prueba_final_v1.json"
    metricas = EJECUCION / "metricas/auditor_natural_con_fallos.json"
    registro = json.loads(historial.read_text(encoding="utf-8"))
    evidencia_anterior = json.loads(revision.read_text(encoding="utf-8"))
    actuales = leer_jsonl(anotadas)
    anteriores = deepcopy(actuales)
    originales = {r["pregunta_id"]: r for r in leer_jsonl(raw)}
    preds = {r["pregunta_id"]: r for r in leer_jsonl(auditoria)}
    errores = leer_jsonl(fallos)
    ids = {"C05_P08", "C08_P06", "C30_P07"}
    cambios = {r["pregunta_id"]: r for r in registro["correcciones_posteriores"]
               if r["pregunta_id"] in ids}
    motivos_anteriores = {r["pregunta_id"]: r for r in registro["detalle_revision_prioritaria"]}
    refs = {r["pregunta_id"]: r for r in actuales}
    assert len(actuales) == len(refs) == 180
    assert len(preds) == 179 and len(errores) == 1
    assert set(preds).isdisjoint(r["pregunta_id"] for r in errores)
    assert set(preds) | {r["pregunta_id"] for r in errores} == set(refs)
    assert set(cambios) == ids
    for r in actuales:
        for campo in ("respuesta", "pregunta", "npc", "momento_narrativo"):
            assert r[campo] == originales[r["pregunta_id"]][campo]
        if r["pregunta_id"] in preds:
            assert r["respuesta"] == preds[r["pregunta_id"]]["respuesta"]
    for nombre in (auditoria, fallos):
        assert sha256(nombre) == evidencia_anterior["archivos_sha256"][str(nombre.relative_to(PROYECTO))]
    detalle = []
    for r in anteriores:
        ident = r["pregunta_id"]
        if ident in cambios:
            cambio = cambios[ident]
            assert r["categoria"] == cambio["categoria"] == "ninguna"
            assert preds[ident]["categoria"] == "ninguna"
            r["categoria"] = cambio["categoria_anterior"]
            r["tiene_inconsistencia"] = True
            r["justificacion_etiqueta"] = motivos_anteriores[ident]["justificacion_etiqueta"]
            detalle.append({**cambio, "prediccion_guardada": preds[ident]["categoria"],
                            "efecto_binario": "falso negativo pasa a verdadero negativo"})
    antes = calcular(anteriores, preds)
    despues = calcular(actuales, preds)
    assert antes == evidencia_anterior["comparacion_solo_salidas_validas"]["deteccion"]
    assert despues == json.loads(metricas.read_text(encoding="utf-8"))["clasificacion_sobre_salidas_validas"]["deteccion"]
    DESTINO.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(anotadas, DESTINO / "referencias_actuales.jsonl")
    (DESTINO / "referencias_anteriores_reconstruidas.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in anteriores), encoding="utf-8")
    escribir_json(DESTINO / "metricas_anteriores.json", {
        "referencia": "Reconstrucción de etiquetas anteriores a los tres cambios",
        "total_original": 180, "auditorias_validas": 179, "fallos": 1,
        "coincide_con_metricas_historicas": True, "deteccion": antes,
    })
    shutil.copyfile(metricas, DESTINO / "metricas_actuales.json")
    escribir_json(DESTINO / "comparacion.json", {
        "total_por_version": 180, "auditorias_validas_por_version": 179,
        "fallos_excluidos_de_clasificacion": [r["pregunta_id"] for r in errores],
        "cambios": detalle, "antes": antes, "despues": despues,
        "diferencias": {k: despues[k] - antes[k] for k in (
            "precision", "sensibilidad", "f1", "exactitud_binaria", "exactitud_categoria", "macro_f1")},
        "procedencia": "Las etiquetas anteriores se reconstruyen revirtiendo solo los tres cambios registrados. "
                       "Las métricas resultantes coinciden exactamente con la evaluación histórica conservada. "
                       "La reconstrucción no acredita identidad byte a byte con el archivo histórico.",
    })
    fuentes = [anotadas, raw, auditoria, fallos, historial, revision, metricas,
               Path(__file__).resolve(), PROYECTO / "Agentes/metricas.py",
               PROYECTO / "Historia_y_Recuerdos/Historia.md",
               PROYECTO / "Historia_y_Recuerdos/memorias_mj.json",
               PROYECTO / "Historia_y_Recuerdos/memorias_connors.json"]
    productos = [DESTINO / nombre for nombre in (
        "referencias_actuales.jsonl", "referencias_anteriores_reconstruidas.jsonl",
        "metricas_anteriores.json", "metricas_actuales.json", "comparacion.json")]
    informe = DESTINO / "CAMBIOS_ETIQUETAS.md"
    if informe.exists():
        productos.append(informe)
    escribir_json(DESTINO / "manifiesto.json", {
        "generado_utc": datetime.now(timezone.utc).isoformat(),
        "comando": "python -m Herramientas.comparar_referencias_naturales",
        "fecha_cambios_originales": "2026-11-03",
        "alcance": "Comparación documental posterior a la entrega, con predicciones guardadas",
        "sha256_referencia_historica_registrada": evidencia_anterior["archivos_sha256"][str(anotadas.relative_to(PROYECTO))],
        "sha256_fuentes": {str(p.relative_to(PROYECTO)): sha256(p) for p in fuentes},
        "sha256_productos": {str(p.relative_to(PROYECTO)): sha256(p) for p in productos},
    })
    print(json.dumps({"destino": str(DESTINO), "antes": antes["confusion_binaria"],
                      "despues": despues["confusion_binaria"],
                      "recall": [antes["sensibilidad"], despues["sensibilidad"]],
                      "f1": [antes["f1"], despues["f1"]]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    comparar()
