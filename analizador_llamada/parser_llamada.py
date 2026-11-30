"""
Analizador sintáctico del Lenguaje 1: la llamada a herramienta, con PLY (yacc).

    linea  → ENCABEZADO | accion
    accion → ORIGEN HERRAMIENTA LPAREN ARGUMENTO RPAREN

El archivo completo es `archivo → ENCABEZADO lineas`, `lineas → lineas accion |
accion`; esa repetición la hace el lector (guardian/lector.py), que analiza cada
línea por separado para que un error en una acción no detenga las demás.
"""

import sys

import ply.yacc as yacc

from constantes.llamada import SIMBOLO_INICIAL
from .lexer_llamada import tokens, construir_lexer, tokenizar  # noqa: F401  (yacc necesita 'tokens')

FORMA_ESPERADA = 'se esperaba [origen] herramienta("...")'


class _ErrorSintactico(Exception):
    pass


def p_linea_encabezado(p):
    "linea : ENCABEZADO"
    p[0] = {"tipo": "encabezado", "modo": p[1]}


def p_linea_accion(p):
    "linea : accion"
    p[0] = p[1]


def p_accion(p):
    "accion : ORIGEN HERRAMIENTA LPAREN ARGUMENTO RPAREN"
    p[0] = {"tipo": "accion", "origen": p[1], "herramienta": p[2], "argumento": p[4]}


def p_error(tok):
    if tok is None:
        detalle = "la línea termina antes de tiempo"
    else:
        detalle = f"símbolo inesperado '{tok.value}' en la posición {tok.lexpos}"
    _parser.errores.append({
        "tipo": "sintactico",
        "mensaje": f"llamada mal formada: {detalle}; {FORMA_ESPERADA}",
    })
    raise _ErrorSintactico(detalle)


_parser = yacc.yacc(
    module=sys.modules[__name__],
    start=SIMBOLO_INICIAL,
    write_tables=False,
    debug=False,
    errorlog=yacc.NullLogger(),
)


def analizar_linea(texto):
    """
    Analiza una línea del archivo.

    Devuelve {"valida": bool, "tokens": [...], "errores": [...], "estructura": dict | None}.
    `estructura` es {"tipo": "encabezado", "modo"} o
    {"tipo": "accion", "origen", "herramienta", "argumento"}.
    Si hay errores léxicos no se ejecuta el parser.
    """
    toks, errores = tokenizar(texto)
    resultado = {"valida": False, "tokens": toks, "errores": errores, "estructura": None}
    if errores:
        return resultado
    if not toks:
        resultado["errores"] = [{"tipo": "sintactico", "mensaje": f"línea vacía; {FORMA_ESPERADA}"}]
        return resultado

    _parser.errores = []
    try:
        resultado["estructura"] = _parser.parse(texto, lexer=construir_lexer())
    except _ErrorSintactico:
        pass
    resultado["errores"] = list(_parser.errores)
    resultado["valida"] = resultado["estructura"] is not None and not resultado["errores"]
    return resultado
