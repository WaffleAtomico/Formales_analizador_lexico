"""Constantes del lenguaje de la llamada a herramienta."""

TOKENS = [
    "ENCABEZADO",   # # modo: normal
    "ORIGEN",       # [usuario]
    "HERRAMIENTA",  # consultar_bd
    "LPAREN",       # (
    "RPAREN",       # )
    "ARGUMENTO",    # "SELECT * FROM pagos;"
]

SIMBOLO_INICIAL = "linea"
