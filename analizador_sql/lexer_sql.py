"""Analizador léxico del Lenguaje 2: consultas SQL."""

import ply.lex as lex

from constantes.sql import PALABRAS_RESERVADAS, TOKENS


# ==========================================
# 1. LISTA DE TOKENS (las palabras reservadas están en constantes/sql.py)
# ==========================================

tokens = TOKENS


# ==========================================
# 2. OPERADORES Y DELIMITADORES
# ==========================================

t_EQ = r'='
t_NE = r'<>'
t_LE = r'<='
t_GE = r'>='
t_LT = r'<'
t_GT = r'>'
t_STAR = r'\*'
t_COMMA = r','
t_LPAREN = r'\('
t_RPAREN = r'\)'
t_SEMICOLON = r';'


# Ignorar espacios y tabuladores
t_ignore = ' \t\r'


# ==========================================
# 3. IDENTIFICADORES Y PALABRAS RESERVADAS
# ==========================================

def t_ID(t):
    r'[a-zA-Z_][a-zA-Z_0-9]*'

    t.type = PALABRAS_RESERVADAS.get(t.value.lower(), "ID")

    if t.type != "ID":
        t.value = t.value.upper()

    return t


# ==========================================
# 4. NÚMEROS
# ==========================================

def t_NUMBER(t):
    r'[0-9]+(\.[0-9]+)?'

    if '.' in t.value:
        t.value = float(t.value)
    else:
        t.value = int(t.value)

    return t


# ==========================================
# 5. CADENAS DE TEXTO
# ==========================================

def t_STRING(t):
    r"'[^'\r\n]*'"

    # Eliminar las comillas simples
    t.value = t.value[1:-1]

    return t


# ==========================================
# 6. SALTOS DE LÍNEA
# ==========================================

def t_newline(t):
    r'\n+'

    t.lexer.lineno += len(t.value)


# ==========================================
# 7. MANEJO DE ERRORES LÉXICOS
# ==========================================

class ErrorLexico(Exception):
    pass


def t_error(t):

    caracter = t.value[0]
    posicion = t.lexpos

    if caracter == "'":
        raise ErrorLexico(
            f"cadena sin cerrar en la posición {posicion}"
        )

    raise ErrorLexico(
        f"carácter no válido '{caracter}' "
        f"en la posición {posicion}"
    )


# ==========================================
# 8. CONSTRUCCIÓN DEL LEXER
# ==========================================

lexer = lex.lex()


# ==========================================
# 9. FUNCIÓN PARA ANALIZAR CONSULTAS
# ==========================================

def tokenizar(consulta):

    analizador = lexer.clone()
    analizador.lineno = 1
    analizador.input(consulta)

    resultado = []

    while True:
        token = analizador.token()

        if token is None:
            break

        resultado.append(token)

    return resultado
