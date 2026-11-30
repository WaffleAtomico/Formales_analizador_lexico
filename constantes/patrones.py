"""Expresiones regulares del formato del archivo de entrada."""

import re

RE_ENCABEZADO = re.compile(r"^#\s*modo\s*:\s*(\w+)\s*$", re.IGNORECASE)
RE_ACCION = re.compile(
    r'^\s*\[([A-Za-z_]+)\]\s+([A-Za-z_]\w*)\s*\(\s*"(.*)"\s*\)\s*$'
)
