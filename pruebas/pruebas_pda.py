
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from analizador_sql.lexer_sql import ErrorLexico, tokenizar
from analizador_sql.pda_sql import ErrorSintacticoPDA, validar_parentesis

consultas = [

    # 1. Consulta sin parentesis
    "SELECT nombre FROM empleos;",

    # 2. Parentesis correctamente balanceados
    "SELECT * FROM pagos WHERE (monto > 1000);",

    # 3. Parentesis anidados
    "SELECT * FROM pagos WHERE ((monto > 1000) AND (urgente = 1));",

    # 4. Varios grupos de parentesis
    "SELECT * FROM pagos WHERE (monto > 1000) OR (urgente = 1);",

    # 5. Parentesis de apertura sin cerrar
    "SELECT * FROM pagos WHERE (monto > 1000;",

    # 6. Parentesis de cierre inesperado
    "SELECT * FROM pagos WHERE monto > 1000);",

    # 7. Parentesis anidados incompletos
    "SELECT * FROM pagos WHERE ((monto > 1000);",

    # 8. Parentesis dentro de una cadena
    "SELECT * FROM clientes WHERE nombre = 'Juan (Perez';",

    # 9. Parentesis vacios
    "SELECT * FROM pagos WHERE ();",

    # 10. Error lexico antes del PDA
    "SELECT * FROM pagos WHERE (monto # 1000);",

    # 11. Cierre antes de apertura
    "SELECT * FROM pagos WHERE )(monto > 1000;"
]


for i, consulta in enumerate(consultas, start=1):

    print("\n" + "=" * 60)
    print(f"PRUEBA PDA {i}")
    print(f"Consulta: {consulta}")
    print("=" * 60)

    try:

        # Primero se ejecuta el lexer
        tokens = tokenizar(consulta)

        # Despues se ejecuta el PDA
        validar_parentesis(
            tokens,
            mostrar_traza=True
        )

        print("\nPDA: Cadena aceptada")

    except ErrorLexico as error:

        print(f"\nError lexico: {error}")

    except ErrorSintacticoPDA as error:

        print(f"\nError sintactico (PDA): {error}")

