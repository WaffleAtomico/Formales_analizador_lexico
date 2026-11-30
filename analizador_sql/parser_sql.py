"""Analizador sintáctico del Lenguaje 2: consultas SQL, con PLY (yacc)."""

import ply.yacc as yacc

from constantes.sql import PRECEDENCIA, SIMBOLO_INICIAL, TOKENS as tokens

from .lexer_sql import tokenizar
from .pda_sql import validar_parentesis


# ==========================================
# 1. ERRORES SINTÁCTICOS
# ==========================================

class ErrorSintactico(Exception):
    pass


# ==========================================
# 2. SÍMBOLO INICIAL Y PRECEDENCIA
# ==========================================

start = SIMBOLO_INICIAL
precedence = PRECEDENCIA


# ==========================================
# 3. PROGRAMA Y MÚLTIPLES SENTENCIAS
# ==========================================

def p_programa(p):
    """programa : lista_sentencias fin_opcional"""
    p[0] = p[1]


def p_lista_sentencias(p):
    """lista_sentencias : sentencia
                        | lista_sentencias SEMICOLON sentencia"""

    if len(p) == 2:
        p[0] = [p[1]]
    else:
        p[0] = p[1] + [p[3]]


def p_fin_opcional(p):
    """fin_opcional : SEMICOLON
                    | vacio"""
    p[0] = None


def p_sentencia(p):
    """sentencia : consulta_select
                 | consulta_update
                 | consulta_delete
                 | consulta_drop"""
    p[0] = p[1]


# ==========================================
# 4. CONSULTAS SELECT Y UNION
# ==========================================

def p_consulta_select(p):
    """consulta_select : cadena_select order_opcional limit_opcional"""

    p[0] = {
        "tipo": "SELECT",
        "consultas": p[1],
        "order_by": p[2],
        "limit": p[3]
    }


def p_cadena_select(p):
    """cadena_select : select_base
                     | cadena_select UNION select_base"""

    if len(p) == 2:
        p[0] = [p[1]]
    else:
        p[0] = p[1] + [p[3]]


def p_select_base(p):
    """select_base : SELECT columnas FROM ID where_opcional"""

    p[0] = {
        "tabla": p[4],
        "columnas": p[2],
        "where": p[5]
    }


def p_columnas(p):
    """columnas : STAR
                | lista_columnas"""

    if p.slice[1].type == "STAR":
        p[0] = ["*"]
    else:
        p[0] = p[1]


def p_lista_columnas(p):
    """lista_columnas : ID
                      | lista_columnas COMMA ID"""

    if len(p) == 2:
        p[0] = [p[1]]
    else:
        p[0] = p[1] + [p[3]]


# ==========================================
# 5. CLÁUSULA WHERE
# ==========================================

def p_where_opcional(p):
    """where_opcional : WHERE condicion
                      | vacio"""

    if len(p) == 3:
        p[0] = p[2]
    else:
        p[0] = None


# ==========================================
# 6. CONDICIONES LÓGICAS
# ==========================================

def p_condicion_binaria(p):
    """condicion : condicion AND condicion
                 | condicion OR condicion"""

    p[0] = {
        "tipo": "logico",
        "operador": p[2],
        "izquierda": p[1],
        "derecha": p[3]
    }


def p_condicion_not(p):
    """condicion : NOT condicion"""

    p[0] = {
        "tipo": "logico",
        "operador": "NOT",
        "operando": p[2]
    }


def p_condicion_parentesis(p):
    """condicion : LPAREN condicion RPAREN"""
    p[0] = p[2]


def p_condicion_comparacion(p):
    """condicion : comparacion"""
    p[0] = p[1]


# ==========================================
# 7. COMPARACIONES Y VALORES
# ==========================================

def p_comparacion(p):
    """comparacion : valor operador valor"""

    p[0] = {
        "tipo": "comparacion",
        "operador": p[2],
        "izquierda": p[1],
        "derecha": p[3]
    }


def p_operador(p):
    """operador : EQ
                | NE
                | LT
                | GT
                | LE
                | GE"""

    p[0] = p[1]


def p_valor(p):
    """valor : ID
             | NUMBER
             | STRING"""

    tipos = {
        "ID": "identificador",
        "NUMBER": "numero",
        "STRING": "cadena"
    }

    p[0] = {
        "tipo": tipos[p.slice[1].type],
        "valor": p[1]
    }


# ==========================================
# 8. ORDER BY
# ==========================================

def p_order_opcional(p):
    """order_opcional : ORDER BY lista_orden
                      | vacio"""

    if len(p) == 4:
        p[0] = p[3]
    else:
        p[0] = []


def p_lista_orden(p):
    """lista_orden : elemento_orden
                   | lista_orden COMMA elemento_orden"""

    if len(p) == 2:
        p[0] = [p[1]]
    else:
        p[0] = p[1] + [p[3]]


def p_elemento_orden(p):
    """elemento_orden : ID direccion_opcional"""

    p[0] = {
        "columna": p[1],
        "direccion": p[2]
    }


def p_direccion_opcional(p):
    """direccion_opcional : ASC
                          | DESC
                          | vacio"""

    p[0] = p[1] if p[1] is not None else "ASC"


# ==========================================
# 9. LIMIT
# ==========================================

def p_limit_opcional(p):
    """limit_opcional : LIMIT NUMBER
                      | vacio"""

    if len(p) == 3:

        if not isinstance(p[2], int):
            raise ErrorSintactico(
                "LIMIT debe contener un número entero"
            )

        p[0] = p[2]

    else:
        p[0] = None


# ==========================================
# 10. CONSULTAS UPDATE
# ==========================================

def p_consulta_update(p):
    """consulta_update : UPDATE ID SET asignaciones where_opcional"""

    p[0] = {
        "tipo": "UPDATE",
        "tabla": p[2],
        "asignaciones": p[4],
        "where": p[5]
    }


def p_asignaciones(p):
    """asignaciones : asignacion
                    | asignaciones COMMA asignacion"""

    if len(p) == 2:
        p[0] = [p[1]]
    else:
        p[0] = p[1] + [p[3]]


def p_asignacion(p):
    """asignacion : ID EQ valor"""

    p[0] = {
        "columna": p[1],
        "valor": p[3]
    }


# ==========================================
# 11. CONSULTAS DELETE
# ==========================================

def p_consulta_delete(p):
    """consulta_delete : DELETE FROM ID where_opcional"""

    p[0] = {
        "tipo": "DELETE",
        "tabla": p[3],
        "where": p[4]
    }


# ==========================================
# 12. CONSULTAS DROP TABLE
# ==========================================

def p_consulta_drop(p):
    """consulta_drop : DROP TABLE ID"""

    p[0] = {
        "tipo": "DROP TABLE",
        "tabla": p[3]
    }


# ==========================================
# 13. PRODUCCIÓN VACÍA
# ==========================================

def p_vacio(p):
    """vacio :"""
    p[0] = None


# ==========================================
# 14. MANEJO DE ERRORES
# ==========================================

def p_error(p):

    if p is None:
        raise ErrorSintactico(
            "la consulta SQL termina antes de tiempo"
        )

    raise ErrorSintactico(
        f"símbolo inesperado {p.type} "
        f"({p.value!r}) "
        f"en la posición {p.lexpos}"
    )


# ==========================================
# 15. CONSTRUCCIÓN DEL PARSER
# ==========================================

parser = yacc.yacc(
    start=start,
    debug=False,
    write_tables=False
)


# ==========================================
# 16. FLUJO DE TOKENS PARA EL PARSER
# ==========================================

class FlujoTokens:

    def __init__(self, lista_tokens):
        self.tokens = iter(lista_tokens)

    def token(self):
        return next(self.tokens, None)


# ==========================================
# 17. FUNCIÓN PRINCIPAL DEL PARSER
# ==========================================

def analizar_sintaxis(consulta):

    # Primero: análisis léxico
    lista_tokens = tokenizar(consulta)

    # Segundo: autómata de pila
    validar_parentesis(lista_tokens)

    # Tercero: análisis sintáctico
    flujo = FlujoTokens(lista_tokens)

    return parser.parse(lexer=flujo)
