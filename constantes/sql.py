"""Constantes del lenguaje SQL y de su autómata de pila."""

PALABRAS_RESERVADAS = {
    palabra.lower(): palabra
    for palabra in (
        "SELECT", "FROM", "WHERE",
        "UPDATE", "SET", "DELETE",
        "DROP", "TABLE", "UNION",
        "ORDER", "BY", "ASC", "DESC",
        "LIMIT", "AND", "OR", "NOT",
    )
}

TOKENS = [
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
    "SEMICOLON",
] + list(PALABRAS_RESERVADAS.values())

SIMBOLO_INICIAL = "programa"

# PLY ordena la precedencia de menor a mayor: NOT > AND > OR.
PRECEDENCIA = (
    ("left", "OR"),
    ("left", "AND"),
    ("right", "NOT"),
)

# Tipos de valor que el AST considera literales fijos (para R2).
TIPOS_LITERALES = ("numero", "cadena")

# Estados y símbolos del autómata de pila.
PDA_ESTADO_INICIAL = "q0"
PDA_ESTADO_PROCESANDO = "q1"
PDA_ESTADO_ERROR = "qe"
PDA_ESTADO_ACEPTACION = "qf"
PDA_SIMBOLO_FONDO = "Z0"
PDA_SIMBOLO_PARENTESIS = "X"
