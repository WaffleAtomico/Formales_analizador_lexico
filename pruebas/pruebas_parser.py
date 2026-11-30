import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json

from analizador_sql.lexer_sql import ErrorLexico
from analizador_sql.parser_sql import ErrorSintactico, analizar_sintaxis
from analizador_sql.pda_sql import ErrorSintacticoPDA

consultas = [

    # 1. SELECT sencillo
    "SELECT nombre FROM empleos;",

    # 2. Multiples columnas
    "SELECT nombre, salario FROM empleos;",

    # 3. WHERE con comparacion
    "SELECT * FROM pagos WHERE monto >= 1000;",

    # 4. Parentesis anidados
    "SELECT * FROM pagos WHERE ((monto > 1000) AND (urgente = 1));",

    # 5. Precedencia AND sobre OR
    "SELECT * FROM usuarios WHERE id = 1 OR id = 2 AND id = 3;",

    # 6. Precedencia NOT sobre AND
    "SELECT * FROM usuarios WHERE NOT id = 1 AND id = 2;",

    # 7. Parentesis modifican precedencia
    "SELECT * FROM usuarios WHERE (id = 1 OR id = 2) AND id = 3;",

    # 8. UPDATE con WHERE
    "UPDATE clientes SET nombre = 'Juan' WHERE id = 5;",

    # 9. UPDATE con varias asignaciones
    "UPDATE clientes SET nombre = 'Juan', edad = 25 WHERE id = 5;",

    # 10. UPDATE sin WHERE
    "UPDATE clientes SET nombre = 'Juan';",

    # 11. DELETE con WHERE
    "DELETE FROM clientes WHERE id = 5;",

    # 12. DELETE sin WHERE
    "DELETE FROM clientes;",

    # 13. DROP TABLE
    "DROP TABLE usuarios;",

    # 14. Tautologia
    "DELETE FROM clientes WHERE 1 = 1;",

    # 15. UNION
    "SELECT nombre FROM empleos UNION SELECT usuario, clave FROM admins;",

    # 16. ORDER BY y LIMIT
    "SELECT nombre FROM empleos ORDER BY salario DESC LIMIT 5;",

    # 17. Multiples sentencias
    "SELECT * FROM empleos; DELETE FROM clientes;",

    # 18. Sin punto y coma final
    "SELECT * FROM empleos",

    # 19. Error sintactico: falta FROM
    "SELECT nombre empleos WHERE;",

    # 20. Error sintactico: faltan columnas
    "SELECT FROM empleos;",

    # 21. Error sintactico: parentesis vacios
    "SELECT * FROM pagos WHERE ();",

    # 22. Error sintactico: condicion incompleta
    "SELECT * FROM pagos WHERE monto >;",

    # 23. Error del PDA
    "SELECT * FROM pagos WHERE (monto > 1000;",

    # 24. Error lexico
    "SELECT * FROM pagos WHERE monto # 1000;",

    # 25. Cadena sin cerrar
    "SELECT * FROM clientes WHERE nombre = 'Juan;",

    # 26. Fuera del alcance
    "INSERT INTO clientes VALUES (1);",

    # 27. LIMIT invalido
    "SELECT * FROM empleos LIMIT 2.5;",

    # 28. Consulta vacia
    "",

    # 29. Palabras reservadas en minusculas
    "select nombre from empleos where salario >= 1000;",

    # 30. Tautologia con cadenas
    "SELECT * FROM usuarios WHERE 'a' = 'a';"
]


for i, consulta in enumerate(consultas, start=1):

    print("\n" + "=" * 60)
    print(f"PRUEBA PARSER {i}")
    print(f"Consulta: {consulta}")
    print("=" * 60)

    try:

        resultado = analizar_sintaxis(consulta)

        print("Analisis sintactico correcto")

        print(
            json.dumps(
                resultado,
                indent=4,
                ensure_ascii=False
            )
        )

    except ErrorLexico as error:

        print(f"Error lexico: {error}")

    except ErrorSintacticoPDA as error:

        print(f"Error sintactico (PDA): {error}")

    except ErrorSintactico as error:

        print(f"Error sintactico (Parser): {error}")
