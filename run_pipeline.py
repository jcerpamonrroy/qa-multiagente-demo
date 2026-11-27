"""Ejecuta el workflow de QA completo: pruebas → diagnóstico → tareas.

Uso:
    python run_pipeline.py          # reglas locales, sin clave de API
    python run_pipeline.py --llm    # agentes 2 y 3 con Claude (requiere ANTHROPIC_API_KEY)
"""

import argparse
import json
from datetime import date
from pathlib import Path

from agentes import agente1_pruebas, agente2_diagnostico, agente3_tareas, llm

RAIZ = Path(__file__).parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--llm", action="store_true", help="usar Claude en los agentes 2 y 3")
    parser.add_argument("--salida", default=str(RAIZ / "salida" / date.today().isoformat()))
    args = parser.parse_args()

    usar_llm = args.llm and llm.disponible()
    if args.llm and not usar_llm:
        print("Aviso: falta ANTHROPIC_API_KEY o el paquete anthropic. Sigo con reglas locales.\n")

    salida = Path(args.salida)
    salida.mkdir(parents=True, exist_ok=True)

    # Agente 1 · Pruebas
    resultados = agente1_pruebas.ejecutar(RAIZ / "casos.json")
    fallos = [r for r in resultados if not r["paso"]]
    (salida / "1_resultados.json").write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Agente 1 · Pruebas: {len(resultados) - len(fallos)}/{len(resultados)} casos pasan.")

    # Agente 2 · Diagnóstico
    diagnosticos = agente2_diagnostico.diagnosticar(fallos, usar_llm)
    (salida / "2_diagnosticos.json").write_text(json.dumps(diagnosticos, ensure_ascii=False, indent=2), encoding="utf-8")
    causas = sorted({d["causa_raiz"] for d in diagnosticos})
    print(f"Agente 2 · Diagnóstico: {len(fallos)} fallos, {len(causas)} causas raíz: {', '.join(causas)}.")

    # Agente 3 · Tareas
    tareas = agente3_tareas.redactar(diagnosticos, usar_llm)
    (salida / "3_tareas.md").write_text("# Tareas para desarrollo\n\n" + agente3_tareas.a_markdown(tareas), encoding="utf-8")
    print(f"Agente 3 · Tareas: {len(tareas)} tareas en {salida / '3_tareas.md'}")


if __name__ == "__main__":
    main()
