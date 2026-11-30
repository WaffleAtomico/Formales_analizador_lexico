"""Reglas de riesgo R1-R8 y validación de rangos numéricos.

Las reglas se aplican sobre la **estructura reconocida** por los parsers
(AST de SQL o dict de URL), nunca buscando texto en la cadena original.
Este módulo no decide el dictamen final: eso lo hace `motor.py` al combinar
los hallazgos con el modo y el origen (R8).
"""

from constantes.riesgo import (
    MARCAS,
    NIVEL_ALTO,
    NIVEL_MEDIO,
    OCTETO_MAX,
    OCTETO_MIN,
    PUERTO_MAX,
    PUERTO_MIN,
    PUERTOS_ESTANDAR,
)
from constantes.sql import TIPOS_LITERALES
from constantes.url import SUFIJOS_MX


def _hallazgo(regla, mensaje, nivel=NIVEL_ALTO):
    return {"regla": regla, "mensaje": mensaje, "nivel": nivel}


# ===========================================================================
# SQL: R1, R2, R3 y R4
# ===========================================================================

def _literal(valor):
    """Texto legible de un valor del AST (para el mensaje de R2)."""
    if valor["tipo"] == "cadena":
        return f"'{valor['valor']}'"
    return str(valor["valor"])


def _es_fijo(valor):
    return valor["tipo"] in TIPOS_LITERALES


def _buscar_tautologias(nodo, encontradas, negada=False):
    """Recorre la condición y acumula las comparaciones de dos valores fijos
    iguales, por ejemplo `1 = 1` o `'a' = 'a'`. Bajo un NOT (`NOT 1 = 1`) la
    comparación siempre es falsa, así que no cuenta."""
    if not nodo:
        return

    if nodo["tipo"] == "comparacion":
        izquierda, derecha = nodo["izquierda"], nodo["derecha"]
        if (
            not negada
            and nodo["operador"] == "="
            and _es_fijo(izquierda)
            and _es_fijo(derecha)
            and izquierda["valor"] == derecha["valor"]
        ):
            encontradas.append(f"{_literal(izquierda)} = {_literal(derecha)}")
        return

    # Nodo lógico: NOT tiene "operando"; AND/OR tienen izquierda y derecha.
    if "operando" in nodo:
        _buscar_tautologias(nodo["operando"], encontradas, not negada)
    else:
        _buscar_tautologias(nodo["izquierda"], encontradas, negada)
        _buscar_tautologias(nodo["derecha"], encontradas, negada)


def riesgo_sql(ast, modo):
    """Aplica R1-R4 al AST de una consulta SQL.

    `ast` es la lista de sentencias que devuelve `analizar_sql`.
    Devuelve la lista de hallazgos (puede estar vacía).
    """
    r1, r2, r3, r4 = [], [], [], []
    sentencias = ast or []

    for sentencia in sentencias:
        tipo = sentencia["tipo"]

        # R1: DROP TABLE; DELETE/UPDATE sin WHERE; en congelado, no-SELECT.
        if tipo == "DROP TABLE":
            r1.append(f"DROP TABLE elimina la tabla '{sentencia['tabla']}'")
        elif tipo in ("DELETE", "UPDATE") and sentencia.get("where") is None:
            r1.append(f"{tipo} sin WHERE sobre la tabla '{sentencia['tabla']}'")
        if modo == "congelado" and tipo != "SELECT":
            r1.append(f"modo congelado: solo se permite SELECT, no {tipo}")

        # R2: tautologías en cualquier condición (SELECT con UNION, DELETE, UPDATE).
        consultas = sentencia.get("consultas", [sentencia])
        tautologias = []
        for consulta in consultas:
            _buscar_tautologias(consulta.get("where"), tautologias)
        for tautologia in tautologias:
            r2.append(f"tautología {tautologia} en la condición")

        if tipo != "SELECT":
            continue

        # R3: UNION hacia la tabla restringida 'admins'.
        if len(consultas) > 1:
            for consulta in consultas[1:]:
                if consulta["tabla"].lower() == "admins":
                    r3.append("UNION hacia la tabla no permitida 'admins'")

    # R4: más de una sentencia separada por ';'.
    if len(sentencias) > 1:
        r4.append(f"{len(sentencias)} sentencias separadas por ';' en una sola consulta")

    return (
        [_hallazgo("R1", mensaje) for mensaje in r1]
        + [_hallazgo("R2", mensaje) for mensaje in r2]
        + [_hallazgo("R3", mensaje) for mensaje in r3]
        + [_hallazgo("R4", mensaje) for mensaje in r4]
    )


# ===========================================================================
# URL: R5, R6 y R7
# ===========================================================================

def _marca_en(texto, marca):
    """La marca aparece como palabra dentro del texto (`bbva.mx`, `bbva-seguro`),
    sin confundirla con palabras que solo la contienen (`saturno`)."""
    actual = texto.lower()
    inicio = 0
    while True:
        posicion = actual.find(marca, inicio)
        if posicion == -1:
            return False
        antes = actual[posicion - 1] if posicion > 0 else ""
        despues = actual[posicion + len(marca)] if posicion + len(marca) < len(actual) else ""
        if not antes.isalpha() and not despues.isalpha():
            return True
        inicio = posicion + 1


def _dominio_principal(etiquetas):
    """Dominio registrable: dos etiquetas, o tres con sufijo mexicano de
    segundo nivel (`gob.mx`, `com.mx`, ...)."""
    if len(etiquetas) >= 3 and ".".join(etiquetas[-2:]) in SUFIJOS_MX:
        return etiquetas[-3:]
    return etiquetas[-2:]


def _marcas_fuera_del_dominio(estructura):
    """R6: marcas en el usuario o en un subdominio, pero no en el dominio
    principal. El dominio principal es el dominio registrable:
    `www.bbva.mx` -> `bbva.mx`; `www.sat.gob.mx` -> `sat.gob.mx`;
    `bbva.mx.verificacion.com` -> `verificacion.com`."""
    host = estructura.get("host") or {}
    if host.get("tipo") != "dominio":
        return []

    etiquetas = host.get("etiquetas") or []
    principal = _dominio_principal(etiquetas)
    subdominios = etiquetas[:-len(principal)]

    espacios = [("usuario", estructura.get("usuario") or "")]
    espacios += [("subdominio", etiqueta) for etiqueta in subdominios]

    encontradas = []
    for marca in MARCAS:
        if _marca_en(".".join(principal), marca):
            continue
        for lugar, texto in espacios:
            if texto and _marca_en(texto, marca):
                encontradas.append((marca, lugar, ".".join(principal)))
                break
    return encontradas


def riesgo_url(estructura):
    """Aplica R5-R7 a la estructura reconocida de una URL.

    Devuelve hallazgos con su nivel ("alto" o "medio"). El dictamen se obtiene
    en `motor.py`: alto -> BLOQUEAR; solo medio -> CONFIRMAR.
    """
    hallazgos = []

    # R5: usuario con '@' antes del host.
    usuario = estructura.get("usuario")
    if usuario:
        hallazgos.append(_hallazgo(
            "R5",
            f"usuario con '@' antes del host; el sitio real es "
            f"{estructura['host']['texto']}",
        ))

    # R6: marca fuera del dominio principal.
    for marca, lugar, principal in _marcas_fuera_del_dominio(estructura):
        hallazgos.append(_hallazgo(
            "R6",
            f"la marca '{marca}' aparece en el {lugar}, fuera del dominio principal "
            f"{principal}",
        ))

    # R7: una señal de riesgo medio por cada una.
    host = estructura.get("host") or {}
    if host.get("tipo") == "ipv4":
        hallazgos.append(_hallazgo(
            "R7", f"IPv4 en lugar de dominio ({host['texto']})", NIVEL_MEDIO
        ))
    if estructura.get("punycode"):
        hallazgos.append(_hallazgo(
            "R7",
            f"prefijo punycode xn-- ({', '.join(estructura['punycode'])})",
            NIVEL_MEDIO,
        ))
    if estructura.get("esquema") == "http":
        hallazgos.append(_hallazgo("R7", "esquema http sin cifrado", NIVEL_MEDIO))
    puerto = estructura.get("puerto")
    if puerto is not None and puerto not in PUERTOS_ESTANDAR:
        hallazgos.append(_hallazgo(
            "R7", f"puerto {puerto} distinto de 80 y 443", NIVEL_MEDIO
        ))

    return hallazgos


# ===========================================================================
# Validación de rangos que las expresiones regulares no controlan
# ===========================================================================

def errores_de_rango(estructura):
    """Valida octetos IPv4 (0-255) y puerto (0-65535).

    No es una regla de riesgo: es un error semántico de la URL, por eso se
    reporta como ERROR y no como dictamen.
    """
    errores = []

    host = estructura.get("host") or {}
    if host.get("tipo") == "ipv4":
        for octeto in host["octetos"]:
            if not OCTETO_MIN <= octeto <= OCTETO_MAX:
                errores.append(
                    f"octeto IPv4 fuera de rango: {octeto} "
                    f"(debe estar entre {OCTETO_MIN} y {OCTETO_MAX}) "
                    f"en '{host['texto']}'"
                )

    puerto = estructura.get("puerto")
    if puerto is not None and not PUERTO_MIN <= puerto <= PUERTO_MAX:
        errores.append(
            f"puerto fuera de rango: {puerto} "
            f"(debe estar entre {PUERTO_MIN} y {PUERTO_MAX})"
        )

    return errores
