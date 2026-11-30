"""
Analizador sintáctico para el Lenguaje 3: enlaces (URL), con PLY (yacc).

Reconoce esquema://[usuario@]host[:puerto][/ruta][?parámetros][#fragmento]
(versión simplificada del RFC 3986). Cada producción está en el docstring de
su función p_*; la gramática formal completa está en docs/url.md.

Tres producciones reconocen los errores de escritura más comunes del inicio
de la URL para dar un mensaje claro, por ejemplo "https//bbva.mx":
    url -> esquema SLASH SLASH autoridad ...   (falta ':')
    url -> esquema COLON SLASH autoridad ...   (falta una '/')
    url -> esquema COLON autoridad ...         (falta '//')

El parser no aplica reglas de riesgo: solo construye la estructura (un dict)
sobre la que el análisis semántico aplica R5, R6, R7 y la validación de rangos.
"""

import sys

from ply import yacc

from constantes.url import ESQUEMAS_PERMITIDOS, TOKENS as tokens  # noqa: F401  (yacc lee 'tokens')

from .url_lexer import construir_lexer, tokenizar


class _ErrorSintactico(Exception):
    pass


def _agregar_error(parser, mensaje, posicion):
    parser.errores.append({"tipo": "sintactico", "mensaje": mensaje, "posicion": posicion})


# ---------------------------------------------------------------------------
# URL completa
# ---------------------------------------------------------------------------
def _armar_url(p, esquema, autoridad, ruta, consulta, fragmento):
    if esquema not in ESQUEMAS_PERMITIDOS:
        _agregar_error(p.parser, f"esquema '{esquema}' no permitido (solo http y https)", 0)
    usuario, host, puerto = autoridad
    p[0] = {
        "esquema": esquema,
        "usuario": usuario,
        "host": host,
        "puerto": puerto,
        "ruta": ruta,
        "parametros": consulta,
        "fragmento": fragmento,
    }


def p_url(p):
    "url : esquema COLON SLASH SLASH autoridad ruta_opt consulta_opt fragmento_opt"
    _armar_url(p, p[1], p[5], p[6], p[7], p[8])


def p_url_falta_dos_puntos(p):
    "url : esquema SLASH SLASH autoridad ruta_opt consulta_opt fragmento_opt"
    _agregar_error(p.parser, f"falta ':' después del esquema '{p[1]}' (se esperaba '{p[1]}://')", p.lexpos(2))
    _armar_url(p, p[1], p[4], p[5], p[6], p[7])


def p_url_falta_una_diagonal(p):
    "url : esquema COLON SLASH autoridad ruta_opt consulta_opt fragmento_opt"
    _agregar_error(p.parser, f"falta una '/' después de '{p[1]}:' (se esperaba '{p[1]}://')", p.lexpos(3))
    _armar_url(p, p[1], p[4], p[5], p[6], p[7])


def p_url_falta_diagonales(p):
    "url : esquema COLON autoridad ruta_opt consulta_opt fragmento_opt"
    _agregar_error(p.parser, f"falta '//' después de '{p[1]}:' (se esperaba '{p[1]}://')", p.lexpos(2))
    _armar_url(p, p[1], p[3], p[4], p[5], p[6])


def p_esquema(p):
    """esquema : HTTP
               | HTTPS
               | WORD"""
    p[0] = p[1].lower()


# ---------------------------------------------------------------------------
# Autoridad: [usuario@]host[:puerto]
# ---------------------------------------------------------------------------
def p_autoridad(p):
    """autoridad : host puerto_opt
                 | host AT host puerto_opt"""
    if len(p) == 3:
        p[0] = (None, p[1], p[2])
    else:
        # Todo lo que va antes de '@' es el usuario (RFC 3986, 3.2.1).
        p[0] = (p[1]["texto"], p[3], p[4])


def p_host_dominio(p):
    "host : dominio"
    p[0] = {"tipo": "dominio", "texto": ".".join(p[1]), "etiquetas": p[1], "octetos": None}


def p_host_ipv4(p):
    "host : IPV4"
    # El lexer garantiza 4 grupos de 1-3 dígitos; el rango 0-255 lo valida el
    # análisis semántico (las expresiones regulares no lo controlan).
    p[0] = {"tipo": "ipv4", "texto": p[1], "etiquetas": None,
            "octetos": [int(o) for o in p[1].split(".")]}


def p_dominio(p):
    """dominio : etiqueta
               | dominio DOT etiqueta"""
    p[0] = [p[1]] if len(p) == 2 else p[1] + [p[3]]


def p_puerto_opt(p):
    """puerto_opt : COLON NUMBER
                  |"""
    p[0] = int(p[2]) if len(p) == 3 else None


# ---------------------------------------------------------------------------
# Ruta: /seg/seg/...
# ---------------------------------------------------------------------------
def p_ruta_opt(p):
    """ruta_opt : ruta_opt SLASH segmento
                |"""
    p[0] = p[1] + [p[3]] if len(p) == 4 else []


# ---------------------------------------------------------------------------
# Parámetros: ?clave=valor&clave=valor
# ---------------------------------------------------------------------------
def p_consulta_opt(p):
    """consulta_opt : QUESTION parametros
                    | QUESTION
                    |"""
    p[0] = p[2] if len(p) == 3 else []


def p_parametros(p):
    """parametros : parametro
                  | parametros AMP parametro"""
    p[0] = [p[1]] if len(p) == 2 else p[1] + [p[3]]


def p_parametro(p):
    "parametro : dominio EQUALS valor"
    p[0] = (".".join(p[1]), p[3])   # la clave tiene la misma forma que un dominio


# ---------------------------------------------------------------------------
# Fragmento: #texto
# ---------------------------------------------------------------------------
def p_fragmento_opt(p):
    """fragmento_opt : HASH texto_frag
                     |"""
    p[0] = p[2] if len(p) == 3 else None


# ---------------------------------------------------------------------------
# Secuencias de símbolos que forman etiquetas, segmentos, valores y fragmentos.
# Cada conjunto amplía al anterior con los símbolos que ese componente admite.
# ---------------------------------------------------------------------------
def p_etiqueta(p):
    """etiqueta : parte
                | etiqueta parte"""
    p[0] = p[1] if len(p) == 2 else p[1] + p[2]


def p_segmento(p):
    """segmento : segmento item_ruta
                |"""
    p[0] = p[1] + p[2] if len(p) == 3 else ""


def p_valor(p):
    """valor : valor item_valor
             |"""
    p[0] = p[1] + p[2] if len(p) == 3 else ""


def p_texto_frag(p):
    """texto_frag : texto_frag item_frag
                  |"""
    p[0] = p[1] + p[2] if len(p) == 3 else ""


def p_parte(p):
    """parte : WORD
             | NUMBER
             | PUNYCODE
             | PCT
             | HTTP
             | HTTPS"""
    p[0] = p[1]


def p_item_ruta(p):
    """item_ruta : parte
                 | IPV4
                 | DOT
                 | COLON
                 | AT
                 | EQUALS"""
    p[0] = p[1]


def p_item_valor(p):
    """item_valor : item_ruta
                  | SLASH"""
    p[0] = p[1]


def p_item_frag(p):
    """item_frag : item_valor
                 | QUESTION
                 | AMP"""
    p[0] = p[1]


# ---------------------------------------------------------------------------
# Manejo de errores
# ---------------------------------------------------------------------------
def p_error(tok):
    parser = _parser_actual
    if tok is None:
        mensaje = "la URL termina antes de tiempo: está incompleta"
        pos = len(parser.texto)
    else:
        mensaje = f"símbolo inesperado '{tok.value}' en la posición {tok.lexpos}"
        pos = tok.lexpos
    _agregar_error(parser, mensaje, pos)
    # Solo se reporta el primer error: es el que mejor explica la falla.
    raise _ErrorSintactico(mensaje)


_parser_actual = yacc.yacc(
    module=sys.modules[__name__],
    start="url",
    write_tables=False,   # sin parsetab.py: varios parsers PLY pueden convivir en el proyecto
    debug=False,
    errorlog=yacc.NullLogger(),
)


# ---------------------------------------------------------------------------
# API pública del módulo
# ---------------------------------------------------------------------------
def analizar_url(texto):
    """
    Analiza léxica y sintácticamente una URL (argumento de abrir_enlace).

    Devuelve un dict:
        {
          "valida":     bool,                 # True si no hubo errores
          "texto":      str,                  # la URL original
          "tokens":     [(tipo, valor, pos)], # salida del lexer
          "errores":    [{"tipo": "lexico"|"sintactico", "mensaje": str, "posicion": int}],
          "estructura": dict | None,          # ver docs/url.md
        }
    Si hay errores léxicos no se intenta el análisis sintáctico.
    """
    toks, errores_lexicos = tokenizar(texto)
    resultado = {"valida": False, "texto": texto, "tokens": toks, "errores": errores_lexicos,
                 "estructura": None}
    if errores_lexicos:
        return resultado
    if not texto:
        resultado["errores"] = [{"tipo": "sintactico", "mensaje": "la URL está vacía", "posicion": 0}]
        return resultado

    _parser_actual.errores = []
    _parser_actual.texto = texto
    try:
        estructura = _parser_actual.parse(texto, lexer=construir_lexer())
    except _ErrorSintactico:
        estructura = None
    resultado["errores"] = list(_parser_actual.errores)  # antes de analizar URLs anidadas

    if estructura is not None:
        estructura["punycode"] = [v for (t, v, _) in toks if t == "PUNYCODE"]
        estructura["codificaciones"] = [v for (t, v, _) in toks if t == "PCT"]
        # Una URL dentro de un parámetro (?next=https://...) también se analiza.
        estructura["urls_anidadas"] = [
            {"parametro": clave, "resultado": analizar_url(valor)}
            for clave, valor in estructura["parametros"]
            if valor.lower().startswith(("http:", "https:"))
        ]

    resultado["estructura"] = estructura
    resultado["valida"] = estructura is not None and not resultado["errores"]
    return resultado


def formatear_url(resultado):
    """Representación legible del resultado: tokens, errores y estructura."""
    lineas = [f"URL: {resultado['texto']}", "Tokens:"]
    for tipo, valor, pos in resultado["tokens"]:
        lineas.append(f"  {pos:>4}  {tipo:<9} {valor}")
    for e in resultado["errores"]:
        etiqueta = "Error léxico" if e["tipo"] == "lexico" else "Error sintáctico"
        lineas.append(f"{etiqueta}: {e['mensaje']}")
    est = resultado["estructura"]
    if est:
        lineas.append("Estructura:")
        lineas.append(f"  esquema     : {est['esquema']}")
        lineas.append(f"  usuario     : {est['usuario']}")
        h = est["host"]
        lineas.append(f"  host        : {h['texto']} ({h['tipo']})")
        if h["tipo"] == "dominio":
            lineas.append(f"  etiquetas   : {h['etiquetas']}")
        else:
            lineas.append(f"  octetos     : {h['octetos']}")
        lineas.append(f"  puerto      : {est['puerto']}")
        lineas.append(f"  ruta        : {est['ruta']}")
        lineas.append(f"  parámetros  : {est['parametros']}")
        lineas.append(f"  fragmento   : {est['fragmento']}")
        if est["punycode"]:
            lineas.append(f"  punycode    : {est['punycode']}")
        if est["codificaciones"]:
            lineas.append(f"  %XX         : {est['codificaciones']}")
        for a in est["urls_anidadas"]:
            lineas.append(f"  URL anidada en '{a['parametro']}': {a['resultado']['texto']}")
    return "\n".join(lineas)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(formatear_url(analizar_url(sys.argv[1])))
    else:
        print("Uso: python -m src.url_parser \"https://www.iteso.mx/web/general/detalle?id=24\"")
