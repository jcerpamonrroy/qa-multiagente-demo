"""Llamada opcional a Claude. Si no hay SDK o clave, los agentes usan sus reglas locales."""

import json
import os

MODELO = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5")


def disponible():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return False
    try:
        import anthropic  # noqa: F401
        return True
    except ImportError:
        return False


def pedir_json(prompt_sistema, contenido):
    """Envía el prompt y devuelve la respuesta del modelo como dict (JSON)."""
    import anthropic

    cliente = anthropic.Anthropic()
    msg = cliente.messages.create(
        model=MODELO,
        max_tokens=1024,
        system=prompt_sistema,
        messages=[{"role": "user", "content": contenido}],
    )
    texto = msg.content[0].text.strip()
    inicio, fin = texto.find("{"), texto.rfind("}")
    return json.loads(texto[inicio : fin + 1])
