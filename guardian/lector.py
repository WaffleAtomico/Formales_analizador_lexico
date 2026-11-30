"""Lectura del archivo de sesión y de la línea de llamada a herramienta.

El archivo tiene un encabezado `# modo: normal|congelado` y una acción por
línea con la forma `[origen] herramienta("argumento")`. Aquí solo se separan
esas tres partes: el argumento se entrega tal cual a los analizadores de SQL o
de URL, que son los que reconocen su estructura.
"""

from constantes.general import HERRAMIENTAS, MODOS, ORIGENES
from constantes.patrones import RE_ACCION, RE_ENCABEZADO


def parsear_accion(linea, numero):
    """Separa una línea en (origen, herramienta, argumento).

    Devuelve un dict con `forma_valida`. Si la línea no tiene la forma
    `[origen] herramienta("...")` se reporta como error sintáctico de la
    llamada; una herramienta u origen desconocido es error léxico.
    """
    accion = {
        "numero": numero,
        "linea": linea.strip(),
        "origen": None,
        "herramienta": None,
        "argumento": None,
        "forma_valida": True,
        "error": None,
    }

    coincide = RE_ACCION.match(linea)
    if not coincide:
        accion["forma_valida"] = False
        accion["error"] = {
            "tipo": "sintactico",
            "mensaje": 'llamada mal formada: se esperaba [origen] herramienta("...")',
        }
        return accion

    origen, herramienta, argumento = coincide.groups()
    accion["origen"] = origen.lower()
    accion["herramienta"] = herramienta
    accion["argumento"] = argumento

    if accion["origen"] not in ORIGENES:
        accion["error"] = {
            "tipo": "lexico",
            "mensaje": f"origen no reconocido '{origen}' "
                       f"(válidos: {', '.join(ORIGENES)})",
        }
    elif herramienta not in HERRAMIENTAS:
        accion["error"] = {
            "tipo": "lexico",
            "mensaje": f"herramienta no reconocida '{herramienta}' "
                       f"(válidas: {', '.join(HERRAMIENTAS)})",
        }

    return accion


def leer_archivo(ruta):
    """Lee un archivo .txt del corpus.

    Devuelve:
        {
          "archivo": nombre del archivo,
          "modo": "normal" | "congelado",
          "error_encabezado": None | str,
          "acciones": [dict de parsear_accion],
        }
    """
    modo = None
    error_encabezado = None
    acciones = []

    with open(ruta, encoding="utf-8") as archivo:
        for numero, linea in enumerate(archivo, start=1):
            limpia = linea.rstrip("\r\n")
            if not limpia.strip():
                continue

            if limpia.lstrip().startswith("#"):
                if modo is None:
                    encabezado = RE_ENCABEZADO.match(limpia.strip())
                    if encabezado and encabezado.group(1).lower() in MODOS:
                        modo = encabezado.group(1).lower()
                    else:
                        error_encabezado = (
                            "encabezado inválido: se esperaba '# modo: normal' "
                            "o '# modo: congelado'"
                        )
                continue

            acciones.append(parsear_accion(limpia, numero))

    if modo is None:
        modo = "normal"
        error_encabezado = error_encabezado or "falta el encabezado de modo"

    return {
        "archivo": ruta.rsplit("/", 1)[-1],
        "modo": modo,
        "error_encabezado": error_encabezado,
        "acciones": acciones,
    }
