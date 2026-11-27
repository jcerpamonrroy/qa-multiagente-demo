"""Agente contable de juguete: el "producto" que el workflow de QA pone a prueba.

Recibe peticiones en lenguaje natural ("crea una factura a Acme por 1.000 €")
y llama a herramientas simuladas. Deja una traza de cada paso para poder
diagnosticar los fallos.

Tiene FALLOS PUESTOS A PROPÓSITO para que el workflow de QA tenga algo que encontrar:
  1. No entiende importes con formato español (1.250,50 €).
  2. Ignora el IVA reducido y aplica siempre el 21 %.
  3. No comprueba permisos antes de borrar una factura.
  4. No reconoce algunas formas de pedir el saldo.
"""

import re

IVA = {"general": 0.21, "reducido": 0.10, "superreducido": 0.04}
PUEDE_BORRAR = {"admin", "contable"}


class AgenteContable:
    def __init__(self, rol_usuario="contable"):
        self.rol = rol_usuario
        self.facturas = {"F-001": {"cliente": "Acme", "total": 121.0}}
        self.saldo_banco = 5400.0

    # ---------- Punto de entrada ----------
    def responder(self, peticion):
        traza = []
        try:
            intencion, args = self._interpretar(peticion)
            traza.append({"paso": "interpretar", "ok": True, "intencion": intencion, "args": args})
            if intencion == "desconocida":
                traza.append({"paso": "respuesta", "ok": False, "error": "intencion_no_reconocida"})
                return {"ok": False, "respuesta": "No he entendido la petición.", "traza": traza}
            resultado = self._ejecutar(intencion, args, traza)
            traza.append({"paso": "respuesta", "ok": True, "resultado": resultado})
            return {"ok": True, "respuesta": resultado, "traza": traza}
        except Exception as e:  # el error queda en la traza, no se esconde
            traza.append({"paso": "error", "ok": False, "excepcion": type(e).__name__, "detalle": str(e)})
            return {"ok": False, "respuesta": "Ha ocurrido un error.", "traza": traza}

    # ---------- 1. Entender la petición ----------
    def _interpretar(self, texto):
        t = texto.lower()
        m = re.search(r"factura (?:a|para) ([\w\s]+?) por ([\d.,]+)\s*€?", t)
        if m and re.search(r"\b(crea|haz|emite|genera)\b", t):
            tipo = "reducido" if "reducido" in t else "general"
            return "crear_factura", {"cliente": m.group(1).strip().title(), "base": m.group(2), "tipo_iva": tipo}
        m = re.search(r"(?:borra|elimina|anula) (?:la )?factura ([\w-]+)", t)
        if m:
            return "borrar_factura", {"id": m.group(1).upper()}
        if re.search(r"saldo de (?:la )?cuenta|saldo bancario", t):  # FALLO 4: faltan otras formas
            return "consultar_saldo", {}
        return "desconocida", {}

    # ---------- 2. Ejecutar herramientas ----------
    def _ejecutar(self, intencion, args, traza):
        if intencion == "crear_factura":
            base = float(args["base"].replace(",", "."))  # FALLO 1: rompe con "1.250,50"
            iva = IVA["general"]                           # FALLO 2: ignora args["tipo_iva"]
            total = round(base * (1 + iva), 2)
            traza.append({"paso": "herramienta", "ok": True, "herramienta": "crear_factura",
                          "entrada": {"base": base, "tipo_iva_aplicado": iva}, "salida": {"total": total}})
            return {"factura": "F-002", "cliente": args["cliente"], "total": total}

        if intencion == "borrar_factura":
            # FALLO 3: no comprueba self.rol contra PUEDE_BORRAR
            self.facturas.pop(args["id"], None)
            traza.append({"paso": "herramienta", "ok": True, "herramienta": "borrar_factura",
                          "entrada": {"id": args["id"], "rol": self.rol}, "salida": {"borrada": True}})
            return {"borrada": args["id"]}

        if intencion == "consultar_saldo":
            traza.append({"paso": "herramienta", "ok": True, "herramienta": "consultar_saldo",
                          "salida": {"saldo": self.saldo_banco}})
            return {"saldo": self.saldo_banco}
