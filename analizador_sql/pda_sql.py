# ==========================================
# AUTOMATA DE PILA PARA SQL
# ==========================================


class ErrorSintacticoPDA(Exception):
    pass


def validar_parentesis(tokens, mostrar_traza=False):

    # Estados del automata
    estado = "q0"

    # Simbolo inicial de la pila
    pila = ["Z0"]

    # Posiciones de los parentesis abiertos
    posiciones = []

    # Transicion al estado de procesamiento
    estado = "q1"

    if mostrar_traza:
        print(f"Estado: {estado} | Pila: {pila}")

    # Recorrer los tokens generados por el lexer
    for token in tokens:

        # ----------------------------------
        # PARENTESIS DE APERTURA: PUSH
        # ----------------------------------

        if token.type == "LPAREN":

            pila.append("X")
            posiciones.append(token.lexpos + 1)

            if mostrar_traza:
                print(
                    f"Estado: {estado} | "
                    f"Entrada: ( | "
                    f"Operacion: PUSH | "
                    f"Pila: {pila}"
                )

        # ----------------------------------
        # PARENTESIS DE CIERRE: POP
        # ----------------------------------

        elif token.type == "RPAREN":

            # No existe un parentesis abierto
            if pila[-1] == "Z0":

                estado = "qe"

                if mostrar_traza:
                    print(
                        f"Estado: {estado} | "
                        f"Entrada: ) | "
                        f"Pila: {pila}"
                    )

                raise ErrorSintacticoPDA(
                    f"Parentesis de cierre inesperado "
                    f"en la posicion {token.lexpos + 1}"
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

        # ----------------------------------
        # OTROS TOKENS: NO MODIFICAR PILA
        # ----------------------------------

        else:
            continue

    # ======================================
    # VALIDACION FINAL
    # ======================================

    # Existen parentesis que no se cerraron
    if pila[-1] != "Z0":

        estado = "qe"

        if mostrar_traza:
            print(f"Estado: {estado} | Pila: {pila}")

        raise ErrorSintacticoPDA(
            f"Parentesis de apertura sin cerrar "
            f"en la posicion {posiciones[-1]}. "
            f"Total pendientes: {len(posiciones)}"
        )

    # Estado de aceptacion
    estado = "qf"

    if mostrar_traza:
        print(f"Estado: {estado} | Pila: {pila}")

    return True
