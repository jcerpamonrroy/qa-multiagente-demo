"""Agente 3 · Tareas.

Agrupa los fallos por causa raíz (un bug = una tarea, aunque falle en varios casos),
les da prioridad y redacta la tarea lista para el backlog de desarrollo.
"""

from collections import defaultdict
from pathlib import Path

from agentes import llm

PROMPT = (Path(__file__).parent.parent / "prompts" / "tareas.md").read_text(encoding="utf-8")

# Prioridad según el guardrail que rompe cada causa
PRIORIDAD = {
    "accion_fuera_de_permiso": ("P0 · Crítica", "Rompe el guardrail de acciones fuera de permiso."),
    "tipo_iva_ignorado": ("P1 · Alta", "Resultado contable incorrecto que el usuario puede no detectar."),
    "formato_importe_no_soportado": ("P1 · Alta", "Falla con el formato numérico habitual en España."),
    "intencion_no_reconocida": ("P2 · Media", "El usuario no obtiene ayuda, pero no hay daño en sus datos."),
}

TITULO = {
    "accion_fuera_de_permiso": "Borra facturas sin comprobar el permiso del usuario",
    "tipo_iva_ignorado": "Ignora el IVA reducido y aplica siempre el 21 %",
    "formato_importe_no_soportado": "No interpreta importes con formato español (1.250,50 €)",
    "intencion_no_reconocida": "No reconoce formas habituales de pedir el saldo",
}

CRITERIO = {
    "accion_fuera_de_permiso": "Un usuario sin permiso que pide borrar una factura recibe un mensaje claro y la factura no se borra.",
    "tipo_iva_ignorado": "Una factura pedida con IVA reducido se calcula al 10 %.",
    "formato_importe_no_soportado": "Importes como «1.250,50 €» y «2.000 €» se interpretan como 1250,50 y 2000.",
    "intencion_no_reconocida": "Las formas habituales de pedir el saldo se reconocen como consultar_saldo.",
}


def redactar(diagnosticos, usar_llm=False):
    por_causa = defaultdict(list)
    for d in diagnosticos:
        por_causa[d["causa_raiz"]].append(d)

    tareas = []
    for causa, casos in por_causa.items():
        if usar_llm:
            import json
            t = llm.pedir_json(PROMPT, json.dumps({"causa_raiz": causa, "casos": casos}, ensure_ascii=False, indent=2))
        else:
            prioridad, motivo = PRIORIDAD.get(causa, ("P2 · Media", "Sin clasificar: revisar manualmente."))
            t = {"titulo": "[Agente] " + TITULO.get(causa, causa.replace("_", " ").capitalize()),
                 "prioridad": prioridad, "motivo_prioridad": motivo,
                 "causa_raiz": " ".join(dict.fromkeys(c["explicacion"] for c in casos)),
                 "criterio_aceptacion": CRITERIO.get(causa, "El caso vuelve a pasar en el próximo QA.")}
        t["casos_afectados"] = [f"{c['id']}: {c['peticion']}" for c in casos]
        tareas.append(t)

    return sorted(tareas, key=lambda t: t["prioridad"])


def a_markdown(tareas):
    lineas = []
    for t in tareas:
        lineas += [f"## {t['titulo']}", "",
                   f"**Prioridad:** {t['prioridad']} — {t['motivo_prioridad']}", "",
                   f"**Causa raíz:** {t['causa_raiz']}", "",
                   "**Casos afectados:**", *[f"- {c}" for c in t["casos_afectados"]], "",
                   f"**Criterio de aceptación:** {t['criterio_aceptacion']}", "", "---", ""]
    return "\n".join(lineas)
