"""Constantes compartidas por el Guardián (roles, dictámenes y severidad)."""

# Roles de la entrada.
MODOS = ("normal", "congelado")
ORIGENES = ("usuario", "documento", "mensaje")
HERRAMIENTA_BD = "consultar_bd"
HERRAMIENTA_ENLACE = "abrir_enlace"
HERRAMIENTAS = (HERRAMIENTA_BD, HERRAMIENTA_ENLACE)
ORIGENES_EXTERNOS = ("documento", "mensaje")

# Dictámenes finales.
PERMITIR = "PERMITIR"
CONFIRMAR = "CONFIRMAR"
BLOQUEAR = "BLOQUEAR"
ERROR = "ERROR"
DICTAMENES = (PERMITIR, CONFIRMAR, BLOQUEAR, ERROR)

# De menor a mayor: el dictamen final es el más severo.
SEVERIDAD = {PERMITIR: 0, CONFIRMAR: 1, BLOQUEAR: 2}
