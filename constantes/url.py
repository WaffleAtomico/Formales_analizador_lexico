"""Constantes del lenguaje de URL."""

ESQUEMAS_PERMITIDOS = ("http", "https")

# Palabras reservadas del lexer (los únicos esquemas del alcance).
PALABRAS_RESERVADAS = {
    "http": "HTTP",
    "https": "HTTPS",
}

TOKENS = [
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
] + list(PALABRAS_RESERVADAS.values())

# Sufijos mexicanos de segundo nivel: `www.sat.gob.mx` tiene como dominio
# registrable `sat.gob.mx`, no `gob.mx`.
SUFIJOS_MX = ("com.mx", "gob.mx", "org.mx", "edu.mx", "net.mx")
