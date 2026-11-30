"""Autómata de pila que valida los paréntesis de una consulta SQL."""

from constantes.sql import (
    PDA_ESTADO_ACEPTACION,
    PDA_ESTADO_ERROR,
    PDA_ESTADO_INICIAL,
    PDA_ESTADO_PROCESANDO,
    PDA_SIMBOLO_FONDO,
    PDA_SIMBOLO_PARENTESIS,
)


class ErrorSintacticoPDA(Exception):
    pass


def validar_parentesis(tokens, mostrar_traza=False):

    # Configuración inicial: q0 con Z0 en la pila.
    estado = PDA_ESTADO_INICIAL
    pila = [PDA_SIMBOLO_FONDO]

    # Posiciones de los paréntesis abiertos (para el mensaje de error).
    posiciones = []

    if mostrar_traza:
        print(f"Estado: {estado} | Pila: {pila}")

    # Transición de q0 a q1 sin consumir entrada.
    estado = PDA_ESTADO_PROCESANDO

    # Recorrer los tokens generados por el lexer
    for token in tokens:

        # ----------------------------------
        # PARÉNTESIS DE APERTURA: PUSH
        # ----------------------------------

        if token.type == "LPAREN":

            pila.append(PDA_SIMBOLO_PARENTESIS)
            posiciones.append(token.lexpos)

            if mostrar_traza:
                print(
                    f"Estado: {estado} | "
                    f"Entrada: ( | "
                    f"Operacion: PUSH | "
                    f"Pila: {pila}"
                )

        # ----------------------------------
        # PARÉNTESIS DE CIERRE: POP
        # ----------------------------------

        elif token.type == "RPAREN":

            # No hay un paréntesis abierto que cerrar
            if pila[-1] == PDA_SIMBOLO_FONDO:

                estado = PDA_ESTADO_ERROR

                if mostrar_traza:
                    print(
                        f"Estado: {estado} | "
                        f"Entrada: ) | "
                        f"Pila: {pila}"
                    )

                raise ErrorSintacticoPDA(
                    f"paréntesis de cierre inesperado "
                    f"en la posición {token.lexpos}"
                )

            pila.pop()
            posiciones.pop()

            if mostrar_traza:
                print(
                    f"Estado: {estado} | "
                    f"Entrada: ) | "
                    f"Operacion: POP | "
                    f"Pila: {pila}"
                )

        # Los demás tokens no modifican la pila.

    # ======================================
    # VALIDACIÓN FINAL
    # ======================================

    # Quedaron paréntesis sin cerrar
    if pila[-1] != PDA_SIMBOLO_FONDO:

        estado = PDA_ESTADO_ERROR

        if mostrar_traza:
            print(f"Estado: {estado} | Pila: {pila}")

        raise ErrorSintacticoPDA(
            f"paréntesis de apertura sin cerrar "
            f"en la posición {posiciones[-1]} "
            f"({len(posiciones)} pendiente(s))"
        )

    # Estado de aceptación
    estado = PDA_ESTADO_ACEPTACION

    if mostrar_traza:
        print(f"Estado: {estado} | Pila: {pila}")

    return True
