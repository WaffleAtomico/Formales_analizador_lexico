"""
Analizador léxico para el Lenguaje 3: enlaces (URL).

Basado en una versión simplificada del RFC 3986:
    esquema://[usuario@]host[:puerto][/ruta][?parámetros][#fragmento]

El lexer solo reconoce los símbolos de la URL. Decidir si están en un orden
válido es trabajo del parser (url_parser.py), y decidir si son peligrosos es
trabajo del análisis semántico (reglas R5-R7).
"""

import sys

import ply.lex as lex

# ---------------------------------------------------------------------------
# Palabras reservadas: los únicos esquemas permitidos.
# Se reconocen dentro de t_WORD para que el token de "palabra" no las absorba.
# Sin distinguir mayúsculas y minúsculas (HTTPS == https), como en el RFC.
# ---------------------------------------------------------------------------
reserved = {
    "http": "HTTP",
    "https": "HTTPS",
}

tokens = [
    "IPV4",      # 187.23.4.11          (el rango 0-255 lo valida el semántico)
    "PUNYCODE",  # xn--bcher-kva        (prefijo de dominio internacional)
    "PCT",       # %2F                  (codificación porcentual %XX)
    "NUMBER",    # 8081, 24             (solo dígitos)
    "WORD",      # www, acceso-seguro   (letras, dígitos, '-', '_', '~')
    "COLON",     # :
    "SLASH",     # /
    "AT",        # @
    "DOT",       # .
    "QUESTION",  # ?
    "AMP",       # &
    "EQUALS",    # =
    "HASH",      # #
] + list(reserved.values())

# Tokens de un solo carácter (expresiones regulares simples).
t_COLON = r":"
t_SLASH = r"/"
t_AT = r"@"
t_DOT = r"\."
t_QUESTION = r"\?"
t_AMP = r"&"
t_EQUALS = r"="
t_HASH = r"\#"

# Los espacios y tabuladores no forman parte de una URL: son error léxico.
t_ignore = ""


# Las funciones se prueban en el orden en que están definidas, por eso IPV4 va
# antes que NUMBER/WORD (si no, "187" se tomaría como NUMBER).
def t_IPV4(t):
    r"(?<![\w.\-~])\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}(?![\w.\-~])"
    return t


def t_PCT(t):
    r"%[0-9A-Fa-f]{2}"
    return t


def t_WORD(t):
    r"[A-Za-z0-9_~\-]+"
    lower = t.value.lower()
    if lower in reserved:
        t.type = reserved[lower]
    elif lower.startswith("xn--"):
        t.type = "PUNYCODE"
    elif t.value.isdigit():
        t.type = "NUMBER"
    return t


def t_error(t):
    ch = t.value[0]
    if ch == "%":
        msg = (f"codificación '%' inválida en la posición {t.lexpos}: "
               f"se esperaban dos dígitos hexadecimales (%XX)")
    elif ch in " \t":
        msg = f"espacio no permitido dentro de la URL (posición {t.lexpos})"
    else:
        msg = f"carácter no válido '{ch}' en la posición {t.lexpos}"
    t.lexer.errores.append({"tipo": "lexico", "mensaje": msg, "posicion": t.lexpos})
    t.lexer.skip(1)


def construir_lexer():
    """Crea una instancia nueva del lexer de URL con su lista de errores."""
    lexer = lex.lex(module=sys.modules[__name__])
    lexer.errores = []
    return lexer


def tokenizar(texto):
    """
    Devuelve (lista_de_tokens, errores_lexicos).
    Cada token es una tupla (tipo, valor, posicion).
    """
    lexer = construir_lexer()
    lexer.input(texto)
    toks = [(tok.type, tok.value, tok.lexpos) for tok in lexer]
    return toks, list(lexer.errores)
