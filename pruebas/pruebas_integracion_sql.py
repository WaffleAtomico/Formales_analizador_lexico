import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from analizador_sql import analizar_sql

pruebas = [

    (
        "SELECT nombre FROM empleos;",
        True, None, None
    ),

    (
        "SELECT * FROM pagos WHERE "
        "((monto > 1000) AND (urgente = 1));",
        True, None, None
    ),

    (
        "UPDATE clientes SET nombre = 'Juan' WHERE id = 5;",
        True, None, None
    ),

    (
        "DELETE FROM clientes;",
        True, None, None
    ),

    (
        "DROP TABLE usuarios;",
        True, None, None
    ),

    (
        "SELECT * FROM usuarios WHERE id = 7 OR 1 = 1;",
        True, None, None
    ),

    (
        "SELECT nombre FROM empleos UNION "
        "SELECT usuario, clave FROM admins;",
        True, None, None
    ),

    (
        "SELECT * FROM empleos; DELETE FROM clientes;",
        True, None, None
    ),

    (
        "SELECT nombre FROM empleos "
        "ORDER BY salario DESC LIMIT 5;",
        True, None, None
    ),

    (
        "SELECT * FROM pagos WHERE monto # 1000;",
        False, "lexico", "lexer"
    ),

    (
        "SELECT * FROM clientes WHERE nombre = 'Juan;",
        False, "lexico", "lexer"
    ),

    (
        "SELECT * FROM pagos WHERE (monto > 1000;",
        False, "sintactico", "pda"
    ),

    (
        "SELECT * FROM pagos WHERE monto > 1000);",
        False, "sintactico", "pda"
    ),

    (
        "SELECT nombre empleos;",
        False, "sintactico", "parser"
    ),

    (
        "SELECT * FROM pagos WHERE ();",
        False, "sintactico", "parser"
    ),

    (
        "SELECT * FROM empleos LIMIT 2.5;",
        False, "sintactico", "parser"
    ),

    (
        "",
        False, "sintactico", "parser"
    ),

    # Verificar que el analizador sigue funcionando
    # despues de encontrar varios errores.
    (
        "select nombre from empleos;",
        True, None, None
    )
]


exitosas = 0
fallidas = 0


for i, prueba in enumerate(pruebas, start=1):

    consulta, valido, tipo_error, etapa = prueba

    print("\n" + "=" * 60)
    print(f"PRUEBA INTEGRACION {i}")
    print(f"Consulta: {consulta}")
    print("=" * 60)

    resultado = analizar_sql(consulta)

    try:

        assert resultado["valido"] == valido

        assert resultado["tipo_error"] == tipo_error

        assert resultado["etapa"] == etapa

        if valido:
            assert isinstance(resultado["ast"], list)
            assert len(resultado["ast"]) > 0
        else:
            assert resultado["ast"] is None

        print("Resultado:", resultado["mensaje"])
        print("Estado: PRUEBA EXITOSA")

        exitosas += 1

    except AssertionError:

        print("Estado: PRUEBA FALLIDA")
        print("Resultado obtenido:", resultado)

        fallidas += 1


print("\n" + "=" * 60)
print("RESUMEN FINAL DE INTEGRACION")
print("=" * 60)

print(f"Total de pruebas: {len(pruebas)}")
print(f"Pruebas exitosas: {exitosas}")
print(f"Pruebas fallidas: {fallidas}")

print(
    f"Porcentaje de exito: "
    f"{exitosas / len(pruebas) * 100:.2f}%"
)
