"""Punto de entrada del análisis de SQL: lexer, autómata de pila y parser."""

from .lexer_sql import ErrorLexico
from .pda_sql import ErrorSintacticoPDA
from .parser_sql import analizar_sintaxis, ErrorSintactico


def analizar_sql(consulta):
    """
    Realiza el análisis léxico y sintáctico
    de una consulta SQL.

    Devuelve un diccionario con el resultado
    del análisis y el AST correspondiente.
    """

    try:

        # Ejecuta internamente el lexer,
        # el autómata de pila y el parser.
        ast = analizar_sintaxis(consulta)

        return {
            "valido": True,
            "tipo_error": None,
            "etapa": None,
            "mensaje": "análisis SQL correcto",
            "ast": ast
        }

    except ErrorLexico as error:

        return {
            "valido": False,
            "tipo_error": "lexico",
            "etapa": "lexer",
            "mensaje": str(error),
            "ast": None
        }

    except ErrorSintacticoPDA as error:

        return {
            "valido": False,
            "tipo_error": "sintactico",
            "etapa": "pda",
            "mensaje": str(error),
            "ast": None
        }

    except ErrorSintactico as error:

        return {
            "valido": False,
            "tipo_error": "sintactico",
            "etapa": "parser",
            "mensaje": str(error),
            "ast": None
        }
