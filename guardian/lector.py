"""Lectura del archivo de sesión.

El archivo tiene un encabezado `# modo: normal|congelado` y una acción por
línea con la forma `[origen] herramienta("argumento")`. Cada línea se analiza
por separado con el lexer y el parser de la llamada (analizador_llamada/); el
argumento se entrega tal cual a los analizadores de SQL o de URL.
"""

from pathlib import Path

from analizador_llamada import analizar_linea
from constantes.general import MODOS


def parsear_accion(linea, numero):
    """Separa una línea en (origen, herramienta, argumento).

    Devuelve un dict con `forma_valida`. Un origen o herramienta desconocidos,
    o un carácter fuera del lenguaje, son error léxico; una línea que no tiene
    la forma `[origen] herramienta("...")` es error sintáctico.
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

    analisis = analizar_linea(linea)

    # Aunque haya error, se conservan las partes reconocidas para el reporte.
    for tipo, valor, _ in analisis["tokens"]:
        campo = {"ORIGEN": "origen", "HERRAMIENTA": "herramienta", "ARGUMENTO": "argumento"}.get(tipo)
        if campo and accion[campo] is None:
            accion[campo] = valor

    estructura = analisis["estructura"]
    if analisis["valida"] and estructura["tipo"] != "accion":
        analisis["errores"] = [{"tipo": "sintactico", "mensaje": "se esperaba una acción y no un encabezado"}]

    if analisis["errores"] or not analisis["valida"]:
        errores = analisis["errores"]
        accion["forma_valida"] = False
        accion["error"] = {
            "tipo": errores[0]["tipo"],
            "mensaje": "; ".join(error["mensaje"] for error in errores),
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
                    encabezado = analizar_linea(limpia)["estructura"]
                    if encabezado and encabezado["tipo"] == "encabezado" and encabezado["modo"] in MODOS:
                        modo = encabezado["modo"]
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
        "archivo": Path(ruta).name,
        "modo": modo,
        "error_encabezado": error_encabezado,
        "acciones": acciones,
    }
