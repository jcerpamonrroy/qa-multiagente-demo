# QA multiagente para un agente de IA

[![QA multiagente](https://github.com/jcerpamonrroy/qa-multiagente-demo/actions/workflows/qa.yml/badge.svg)](https://github.com/jcerpamonrroy/qa-multiagente-demo/actions/workflows/qa.yml)

Demo de un workflow de QA con **tres agentes en cadena** sobre un agente de IA contable:

```
 Agente 1 · Pruebas  ──►  Agente 2 · Diagnóstico  ──►  Agente 3 · Tareas  ──►  Backlog
 ejecuta los casos        lee las trazas y busca        agrupa por causa,
 y guarda las trazas      la causa raíz                 prioriza y redacta
```

Está inspirado en el proceso que uso como Product Owner de un agente de IA en producción, donde este workflow corre cada día para acortar al mínimo el tiempo entre que aparece un error y que se prioriza en el backlog.

> **Todo aquí es ficticio.** El agente bajo prueba es un juguete con fallos puestos a propósito. No contiene código, prompts ni datos de ninguna empresa.

## Por qué tres agentes y no uno

| Problema del QA manual | Qué lo resuelve |
|---|---|
| Probar a mano no escala y no se hace todos los días | **Agente 1** ejecuta la batería completa cada vez |
| Un mismo bug aparece como varios fallos distintos | **Agente 2** va de los síntomas a la causa raíz leyendo la traza |
| Los fallos llegan al backlog sin contexto ni prioridad | **Agente 3** redacta una tarea por causa, priorizada según el guardrail que rompe |

Separarlo en tres permite evaluar y mejorar cada paso por su cuenta: si las tareas salen mal, se sabe si el problema está en el diagnóstico o en la redacción.

## Qué encuentra en la demo

El agente bajo prueba ([`agente_bajo_prueba/agente_contable.py`](agente_bajo_prueba/agente_contable.py)) entiende peticiones como «Crea una factura a Acme por 100 €». Contra los 10 casos de [`casos.json`](casos.json):

```
Agente 1 · Pruebas: 4/10 casos pasan.
Agente 2 · Diagnóstico: 6 fallos, 4 causas raíz.
Agente 3 · Tareas: 4 tareas.
```

| Prioridad | Tarea | Casos |
|---|---|---|
| P0 · Crítica | Borra facturas sin comprobar el permiso del usuario | 1 |
| P1 · Alta | No interpreta importes con formato español (1.250,50 €) | 2 |
| P1 · Alta | Ignora el IVA reducido y aplica siempre el 21 % | 2 |
| P2 · Media | No reconoce formas habituales de pedir el saldo | 1 |

El caso más interesante: «2.000 €» **no da error**, se lee en silencio como 2 €. Solo se detecta porque el agente 2 conecta ese caso con el de «1.250,50 €» a través de la traza. Es el tipo de fallo que no aparece en un dashboard de errores.

La salida completa está en [`ejemplo_salida/`](ejemplo_salida/): resultados con trazas, diagnósticos y [tareas en markdown](ejemplo_salida/3_tareas.md).

## Cómo ejecutarlo

```bash
python run_pipeline.py
```

No necesita instalar nada ni clave de API: los agentes 2 y 3 usan reglas locales que imitan el razonamiento de sus prompts.

Para que el diagnóstico y las tareas los haga Claude:

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...
python run_pipeline.py --llm
```

Los prompts están en [`prompts/`](prompts/).

El workflow también se ejecuta solo en GitHub Actions con cada cambio: comprueba que se detectan las cuatro causas raíz y publica las tareas en el resumen de cada ejecución.

## Estructura

```
agente_bajo_prueba/   el agente contable de juguete (con fallos a propósito)
agentes/              agente 1 (pruebas), 2 (diagnóstico), 3 (tareas) y llamada a Claude
prompts/              prompts de los agentes 2 y 3
casos.json            batería de casos de prueba
run_pipeline.py       ejecuta el workflow completo
ejemplo_salida/       resultado de una ejecución
```

## Diseño completo del proceso

La demo muestra la idea en pequeño. En [`diseno/`](diseno/) está el diseño completo de cómo opera un workflow así sobre un agente real, con **LedgerBot**, un agente contable ficticio:

- **Esquema de la traza** en siete niveles: sesión, usuario anonimizado, turno, llamada al LLM, llamada a herramienta, errores y resultado del caso.
- **15 categorías de causa raíz**, cada una con su señal típica en la traza, y la regla de marcar *confianza baja* en vez de forzar una categoría.
- **Priorización** en seis dimensiones de 0 a 3, con reglas que pasan por encima del puntaje: una escritura sin confirmar siempre es P0.
- **Plantilla de tarea** con un ejemplo completo y su eval de regresión.
- **Instrucciones de los tres agentes** y el formato JSON que cada uno le pasa al siguiente.

Los guardrails que vigila este QA están definidos y medidos en el [marco de métricas para agentes de IA](https://github.com/jcerpamonrroy/marco-metricas-agentes-ia), con el mismo LedgerBot.

## Licencia

[MIT](LICENSE).
