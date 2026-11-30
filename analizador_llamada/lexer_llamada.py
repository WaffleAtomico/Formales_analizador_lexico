"""
Analizador léxico del Lenguaje 1: la llamada a herramienta.

Cada línea del archivo es un encabezado `# modo: normal|congelado` o una
acción `[origen] herramienta("argumento")`. El argumento es una cadena de otro
lenguaje (SQL o URL): aquí solo se reconoce como un token, sin analizarlo.
"""

import re
import sys

import ply.lex as lex

from constantes.general import HERRAMIENTAS, ORIGENES
from constantes.llamada import TOKENS

tokens = TOKENS

t_LPAREN = r"\("

# Los espacios y tabuladores entre elementos se ignoran.
t_ignore = " \t"


# El encabezado va primero para que "modo" no se lea como HERRAMIENTA.
def t_ENCABEZADO(t):
    r"\#[ \t]*modo[ \t]*:[ \t]*[A-Za-z_]+"
    t.value = t.value.split(":", 1)[1].strip().lower()
    return t


def t_ORIGEN(t):
    r"\[[A-Za-z_]+\]"
    t.value = t.value[1:-1].lower()
    if t.value not in ORIGENES:
        _error(t.lexer, f"origen no reconocido '{t.value}' (válidos: {', '.join(ORIGENES)})", t.lexpos)
    return t


def t_RPAREN(t):
    r"\)"
    t.lexer.llamada_cerrada = True
    return t


def t_HERRAMIENTA(t):
    r"[A-Za-z_][A-Za-z0-9_]*"
    # Una palabra después de cerrar la llamada no se compara con el catálogo:
    # sobra en la línea, y eso lo reporta el parser como error sintáctico.
    if t.value not in HERRAMIENTAS and not t.lexer.llamada_cerrada:
        _error(t.lexer, f"herramienta no reconocida '{t.value}' (válidas: {', '.join(HERRAMIENTAS)})", t.lexpos)
    return t


def t_ARGUMENTO(t):
    r'"[^"\n]*"'
    t.value = t.value[1:-1]
    return t


def t_error(t):
    if t.value[0] == '"':
        _error(t.lexer, f"argumento sin cerrar: falta la comilla doble final (posición {t.lexpos})", t.lexpos)
        t.lexer.skip(len(t.value))
        return
    _error(t.lexer, f"carácter no válido '{t.value[0]}' en la posición {t.lexpos}", t.lexpos)
    t.lexer.skip(1)


def _error(lexer, mensaje, posicion):
    lexer.errores.append({"tipo": "lexico", "mensaje": mensaje, "posicion": posicion})


def construir_lexer():
    """Crea una instancia nueva del lexer con su lista de errores."""
    lexer = lex.lex(module=sys.modules[__name__], reflags=re.IGNORECASE | re.VERBOSE)
    lexer.errores = []
    lexer.llamada_cerrada = False
    return lexer


def tokenizar(texto):
    """Devuelve (lista_de_tokens, errores_lexicos); cada token es (tipo, valor, posicion)."""
    lexer = construir_lexer()
    lexer.input(texto)
    toks = [(tok.type, tok.value, tok.lexpos) for tok in lexer]
    return toks, list(lexer.errores)
