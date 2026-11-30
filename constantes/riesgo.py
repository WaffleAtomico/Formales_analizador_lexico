"""Constantes de las reglas de riesgo y de la validación de rangos."""

# Marcas de la regla R6 (PDF, sección 5).
MARCAS = ("bbva", "banorte", "santander", "banamex", "iteso", "sat", "imss")

# Niveles de riesgo de las reglas R5-R7.
NIVEL_ALTO = "alto"
NIVEL_MEDIO = "medio"

# R7: puertos que no se consideran señal.
PUERTOS_ESTANDAR = (80, 443)

# Rangos que la expresión regular de URL no controla.
OCTETO_MIN = 0
OCTETO_MAX = 255
PUERTO_MIN = 0
PUERTO_MAX = 65535
