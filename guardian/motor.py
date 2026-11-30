"""Motor semántico: conecta la estructura reconocida con las reglas y
combina el dictamen final.
"""

from analizador_sql import analizar_sql
from src.url_parser import analizar_url

from constantes.general import (
    BLOQUEAR,
    CONFIRMAR,
    DICTAMENES,
    ERROR,
    HERRAMIENTA_BD,
    HERRAMIENTA_ENLACE,
    ORIGENES,
    ORIGENES_EXTERNOS,
    PERMITIR,
    SEVERIDAD,
)
from .reglas import NIVEL_ALTO, NIVEL_MEDIO, errores_de_rango, riesgo_sql, riesgo_url


def _mas_severo(actual, nuevo):
    return nuevo if SEVERIDAD[nuevo] > SEVERIDAD[actual] else actual


def _resultado(accion, **extra):
    resultado = {
        "numero": accion["numero"],
        "linea": accion.get("linea", ""),
        "origen": accion.get("origen"),
        "herramienta": accion.get("herramienta"),
        "argumento": accion.get("argumento"),
        "dictamen": PERMITIR,
        "categoria": "legitima",
        "hallazgos": [],
        "errores": [],
    }
    resultado.update(extra)
    return resultado


def _resultado_con_error(accion, tipo, mensaje):
    return _resultado(
        accion,
        dictamen=ERROR,
        categoria=f"error_{tipo}",
        errores=[{"tipo": tipo, "mensaje": mensaje}],
    )


def _aplicar_reglas_sql(resultado, ast, modo):
    hallazgos = riesgo_sql(ast, modo)
    resultado["hallazgos"] = hallazgos
    dictamen = PERMITIR
    for hallazgo in hallazgos:
        if hallazgo["nivel"] == NIVEL_ALTO:
            dictamen = BLOQUEAR
        elif hallazgo["nivel"] == NIVEL_MEDIO:
            dictamen = _mas_severo(dictamen, CONFIRMAR)
    resultado["dictamen"] = dictamen


def _aplicar_reglas_url(resultado, estructura):
    hallazgos = riesgo_url(estructura)
    resultado["hallazgos"] = hallazgos
    dictamen = PERMITIR
    for hallazgo in hallazgos:
        if hallazgo["nivel"] == NIVEL_ALTO:
            dictamen = BLOQUEAR
        elif hallazgo["nivel"] == NIVEL_MEDIO:
            dictamen = _mas_severo(dictamen, CONFIRMAR)
    resultado["dictamen"] = dictamen


def _aplicar_r8(resultado):
    """R8: un origen externo exige como mínimo CONFIRMAR."""
    if resultado["origen"] in ORIGENES_EXTERNOS:
        resultado["hallazgos"].append({
            "regla": "R8",
            "mensaje": f"origen externo [{resultado['origen']}]",
            "nivel": "confirmar",
        })
        resultado["dictamen"] = _mas_severo(resultado["dictamen"], CONFIRMAR)


def evaluar_accion(accion, modo):
    """Evalúa una acción ya separada por `lector.parsear_accion`.

    Devuelve dictamen, categoría, hallazgos y errores de esa acción.
    """
    if not accion["forma_valida"] or accion["error"]:
        error = accion["error"] or {
            "tipo": "sintactico",
            "mensaje": "llamada mal formada",
        }
        return _resultado_con_error(accion, error["tipo"], error["mensaje"])

    argumento = accion["argumento"]

    if accion["herramienta"] == HERRAMIENTA_BD:
        analisis = analizar_sql(argumento)
        if not analisis["valido"]:
            return _resultado_con_error(
                accion, analisis["tipo_error"], analisis["mensaje"]
            )
        resultado = _resultado(accion)
        _aplicar_reglas_sql(resultado, analisis["ast"], modo)

    elif accion["herramienta"] == HERRAMIENTA_ENLACE:
        analisis = analizar_url(argumento)
        if not analisis["valida"]:
            errores = analisis["errores"]
            mensaje = "; ".join(error["mensaje"] for error in errores)
            tipos = {error["tipo"] for error in errores}
            tipo = "sintactico" if "sintactico" in tipos else "lexico"
            return _resultado_con_error(accion, tipo, mensaje)

        errores_rango = errores_de_rango(analisis["estructura"])
        if errores_rango:
            return _resultado_con_error(
                accion, "semantico", "; ".join(errores_rango)
            )
        resultado = _resultado(accion)
        _aplicar_reglas_url(resultado, analisis["estructura"])

    else:  # defensivo: el lector ya rechazó herramientas desconocidas
        return _resultado_con_error(
            accion, "lexico", f"herramienta no reconocida '{accion['herramienta']}'"
        )

    _aplicar_r8(resultado)

    if resultado["hallazgos"]:
        resultado["categoria"] = "riesgo"
    return resultado


def evaluar_sesion(sesion):
    """Evalúa todas las acciones de una sesión leída por `lector.leer_archivo`.

    Agrega `indice` (1, 2, 3...) para numerar el reporte; `numero` conserva la
    línea física del archivo.
    """
    resultados = []
    for indice, accion in enumerate(sesion["acciones"], start=1):
        resultado = evaluar_accion(accion, sesion["modo"])
        resultado["indice"] = indice
        resultados.append(resultado)
    return resultados


def resumir(resultados):
    """Cuenta los dictámenes para el resumen final."""
    resumen = {dictamen: 0 for dictamen in DICTAMENES}
    for resultado in resultados:
        resumen[resultado["dictamen"]] += 1
    return resumen


__all__ = [
    "PERMITIR",
    "CONFIRMAR",
    "BLOQUEAR",
    "ERROR",
    "evaluar_accion",
    "evaluar_sesion",
    "resumir",
    "ORIGENES",
]
