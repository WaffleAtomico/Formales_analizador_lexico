import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from analizador_sql.lexer_sql import tokenizar, ErrorLexico


consultas = [
    # Consulta SELECT
    "SELECT nombre FROM empleos;",

    # Palabras reservadas en minusculas
    "select nombre from empleos;",

    # Identificadores parecidos a palabras reservadas
    "SELECT selectores FROM from_tabla;",

    # Numeros decimales y operadores
    "SELECT * FROM pagos WHERE monto >= 12.5;",

    # Condiciones y parentesis
    "SELECT * FROM pagos WHERE (monto > 1000 AND estado = 'pendiente') OR urgente = 1;",

    # UPDATE
    "UPDATE clientes SET nombre = 'Juan' WHERE id = 5;",

    # DELETE
    "DELETE FROM clientes;",

    # DROP TABLE
    "DROP TABLE usuarios;",

    # UNION
    "SELECT nombre FROM empleos UNION SELECT usuario FROM admins;",

    # ORDER BY y LIMIT
    "SELECT nombre FROM empleos ORDER BY salario DESC LIMIT 5;",

    # Multiples sentencias
    "SELECT * FROM empleos; DELETE FROM clientes;",

    # Error lexico: caracter invalido
    "SELECT nombre FROM empleos WHERE ciudad # 'GDL';",

    # Error lexico: cadena sin cerrar
    "SELECT nombre FROM empleos WHERE ciudad = 'GDL;",

    # Error sintactico, pero lexicamente valido
    "SELECT nombre empleos WHERE;"
]


for i, consulta in enumerate(consultas, start=1):

    print("\n" + "=" * 60)
    print(f"PRUEBA {i}")
    print(f"Consulta: {consulta}")
    print("=" * 60)

    try:
        tokens = tokenizar(consulta)

        for token in tokens:
            print(f"{token.type:<12} {token.value}")

        print("\nAnalisis lexico correcto")

    except ErrorLexico as error:
        print(f"\nError lexico: {error}")

