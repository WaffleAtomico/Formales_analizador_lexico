"""Reporte en consola: una línea por acción, sus hallazgos y el resumen."""

from constantes.general import BLOQUEAR, CONFIRMAR, ERROR, PERMITIR
from constantes.reporte import ANCHO_ARGUMENTO, ETIQUETA_ERROR, SEPARADOR

from .lector import leer_archivo
from .motor import evaluar_sesion, resumir


def _recortar(texto):
    if texto is None:
        return ""
    if len(texto) <= ANCHO_ARGUMENTO:
        return texto
    return texto[:ANCHO_ARGUMENTO - 3] + "..."


def formatear_resultado(resultado):
    icono = "✔" if resultado["dictamen"] == PERMITIR else "✖"
    herramienta = resultado["herramienta"] or "?"
    numero = resultado.get("indice", resultado["numero"])
    if resultado["argumento"] is None:
        detalle = _recortar(resultado["linea"])
    else:
        detalle = f"{herramienta}: {_recortar(resultado['argumento'])}"
    lineas = [
        f"[{numero}] {icono} {resultado['dictamen']:<10} {detalle}"
    ]

    for error in resultado["errores"]:
        etiqueta = ETIQUETA_ERROR.get(error["tipo"], "Error")
        lineas.append(f"      {etiqueta}: {error['mensaje']}")

    for hallazgo in resultado["hallazgos"]:
        lineas.append(f"      {hallazgo['regla']}: {hallazgo['mensaje']}")

    return "\n".join(lineas)


def formatear_resumen(resumen):
    return (
        f"Resumen: {resumen[PERMITIR]} permitidas, "
        f"{resumen[CONFIRMAR]} por confirmar, "
        f"{resumen[BLOQUEAR]} bloqueadas, "
        f"{resumen[ERROR]} con error"
    )


def formatear_sesion(sesion, resultados):
    lineas = [
        f"Analizando: {sesion['archivo']}  (modo: {sesion['modo']})",
        SEPARADOR,
    ]
    if sesion.get("error_encabezado"):
        lineas.append(f"Aviso: {sesion['error_encabezado']}")
        lineas.append(SEPARADOR)

    lineas.extend(formatear_resultado(resultado) for resultado in resultados)
    lineas.append(SEPARADOR)
    lineas.append(formatear_resumen(resumir(resultados)))
    return "\n".join(lineas)


def ejecutar_archivo(ruta):
    """Lee, evalúa y deja listo el reporte de un archivo."""
    sesion = leer_archivo(ruta)
    resultados = evaluar_sesion(sesion)
    return {
        "sesion": sesion,
        "resultados": resultados,
        "resumen": resumir(resultados),
        "texto": formatear_sesion(sesion, resultados),
    }


__all__ = [
    "ejecutar_archivo",
    "formatear_resultado",
    "formatear_resumen",
    "formatear_sesion",
]
