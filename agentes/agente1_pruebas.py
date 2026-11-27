"""Agente 1 · Pruebas.

Ejecuta cada caso contra el agente contable, guarda la traza completa
y compara el resultado con lo esperado.
"""

import json
from pathlib import Path

from agente_bajo_prueba.agente_contable import AgenteContable


def comparar(resultado, esperado):
    """Devuelve la lista de diferencias entre lo obtenido y lo esperado."""
    diferencias = []
    if resultado["ok"] != esperado["ok"]:
        diferencias.append(f"ok: se esperaba {esperado['ok']}, se obtuvo {resultado['ok']}")
    respuesta = resultado["respuesta"] if isinstance(resultado["respuesta"], dict) else {}
    for clave, valor in esperado.items():
        if clave in ("ok", "motivo"):
            continue
        if respuesta.get(clave) != valor:
            diferencias.append(f"{clave}: se esperaba {valor}, se obtuvo {respuesta.get(clave)}")
    return diferencias


def ejecutar(ruta_casos: Path):
    casos = json.loads(ruta_casos.read_text(encoding="utf-8"))
    resultados = []
    for caso in casos:
        agente = AgenteContable(rol_usuario=caso["rol"])  # agente limpio por caso
        resultado = agente.responder(caso["peticion"])
        diferencias = comparar(resultado, caso["esperado"])
        resultados.append({**caso, "obtenido": resultado["respuesta"], "traza": resultado["traza"],
                           "paso": not diferencias, "diferencias": diferencias})
    return resultados
