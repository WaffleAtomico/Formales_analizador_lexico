import ply.lex as lex


# ==========================================
# 1. PALABRAS RESERVADAS
# ==========================================

reserved = {
    palabra.lower(): palabra
    for palabra in (
        "SELECT", "FROM", "WHERE",
        "UPDATE", "SET", "DELETE",
        "DROP", "TABLE", "UNION",
        "ORDER", "BY", "ASC", "DESC",
        "LIMIT", "AND", "OR", "NOT"
    )
}


# ==========================================
# 2. LISTA DE TOKENS
# ==========================================

tokens = [
    "ID",
    "NUMBER",
    "STRING",
    "EQ",
    "NE",
    "LT",
    "GT",
    "LE",
    "GE",
    "STAR",
    "COMMA",
    "LPAREN",
    "RPAREN",
    "SEMICOLON"
] + list(reserved.values())


# ==========================================
# 3. OPERADORES Y DELIMITADORES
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
# 4. IDENTIFICADORES Y PALABRAS RESERVADAS
# ==========================================

def t_ID(t):
    r'[a-zA-Z_][a-zA-Z_0-9]*'

    t.type = reserved.get(t.value.lower(), "ID")

    if t.type != "ID":
        t.value = t.value.upper()

    return t


# ==========================================
# 5. NUMEROS
# ==========================================

def t_NUMBER(t):
    r'[0-9]+(\.[0-9]+)?'

    if '.' in t.value:
        t.value = float(t.value)
    else:
        t.value = int(t.value)

    return t


# ==========================================
# 6. CADENAS DE TEXTO
# ==========================================

def t_STRING(t):
    r"'[^'\r\n]*'"

    # Eliminar las comillas simples
    t.value = t.value[1:-1]

    return t


# ==========================================
# 7. SALTOS DE LINEA
# ==========================================

def t_newline(t):
    r'\n+'

    t.lexer.lineno += len(t.value)


# ==========================================
# 8. MANEJO DE ERRORES LEXICOS
# ==========================================

class ErrorLexico(Exception):
    pass


def t_error(t):

    caracter = t.value[0]
    posicion = t.lexpos + 1

    if caracter == "'":
        raise ErrorLexico(
            f"Cadena sin cerrar en la posicion {posicion}"
        )

    raise ErrorLexico(
        f"Caracter invalido '{caracter}' "
        f"en la posicion {posicion}"
    )


# ==========================================
# 9. CONSTRUCCION DEL LEXER
# ==========================================

lexer = lex.lex()


# ==========================================
# 10. FUNCION PARA ANALIZAR CONSULTAS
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
