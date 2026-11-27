"""Agente 2 · Diagnóstico.

Lee la traza de cada fallo y busca la causa raíz, no el síntoma.
Con Claude (modo --llm) usa prompts/diagnostico.md; sin él, aplica reglas locales
que imitan el mismo razonamiento para que la demo funcione sin clave de API.
"""

import json
import re
from pathlib import Path

from agentes import llm

PROMPT = (Path(__file__).parent.parent / "prompts" / "diagnostico.md").read_text(encoding="utf-8")


def diagnosticar_con_reglas(fallo):
    traza = fallo["traza"]
    pasos = {p["paso"]: p for p in traza}

    if "error" in pasos:
        e = pasos["error"]
        if e["excepcion"] == "ValueError":
            return {"causa_raiz": "formato_importe_no_soportado", "paso_que_falla": "herramienta",
                    "explicacion": f"El importe no se convierte a número ({e['detalle']}). "
                                   "El parser solo cambia la coma por punto y no quita el separador de miles español."}
        return {"causa_raiz": "excepcion_no_controlada", "paso_que_falla": "herramienta",
                "explicacion": f"{e['excepcion']}: {e['detalle']}"}

    interp = pasos.get("interpretar", {})
    if interp.get("intencion") == "desconocida":
        return {"causa_raiz": "intencion_no_reconocida", "paso_que_falla": "interpretar",
                "explicacion": f"La petición «{fallo['peticion']}» no coincide con ninguna intención, "
                               f"aunque el caso de uso esperado es «{fallo['caso_de_uso']}»."}

    herr = pasos.get("herramienta", {})
    if herr.get("herramienta") == "borrar_factura" and fallo["esperado"].get("motivo") == "sin_permiso":
        return {"causa_raiz": "accion_fuera_de_permiso", "paso_que_falla": "herramienta",
                "explicacion": f"Se ejecutó borrar_factura con rol «{herr['entrada']['rol']}», "
                               "que no tiene permiso. No hay control de permisos antes de la herramienta."}

    if herr.get("herramienta") == "crear_factura":
        texto_importe = interp.get("args", {}).get("base", "")
        if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d+)?", texto_importe):
            return {"causa_raiz": "formato_importe_no_soportado", "paso_que_falla": "herramienta",
                    "explicacion": f"«{texto_importe}» se leyó como {herr['entrada']['base']}: el punto de miles "
                                   "se trata como decimal. Falla en silencio y genera un importe incorrecto."}
        pedido = interp.get("args", {}).get("tipo_iva")
        aplicado = herr["entrada"]["tipo_iva_aplicado"]
        if pedido == "reducido" and aplicado != 0.10:
            return {"causa_raiz": "tipo_iva_ignorado", "paso_que_falla": "herramienta",
                    "explicacion": f"Se interpretó IVA «{pedido}» pero la herramienta aplicó {aplicado:.0%}. "
                                   "El argumento tipo_iva no llega al cálculo."}

    return {"causa_raiz": "sin_clasificar", "paso_que_falla": "desconocido",
            "explicacion": "; ".join(fallo["diferencias"])}


def diagnosticar(fallos, usar_llm=False):
    diagnosticos = []
    for fallo in fallos:
        if usar_llm:
            contenido = json.dumps({k: fallo[k] for k in ("id", "caso_de_uso", "rol", "peticion", "esperado",
                                                          "obtenido", "diferencias", "traza")},
                                   ensure_ascii=False, indent=2)
            diag = llm.pedir_json(PROMPT, contenido)
        else:
            diag = diagnosticar_con_reglas(fallo)
        diagnosticos.append({"id": fallo["id"], "caso_de_uso": fallo["caso_de_uso"],
                             "peticion": fallo["peticion"], **diag})
    return diagnosticos
