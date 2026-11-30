# Guardián de seguridad para un agente de IA

Proyecto 2 de Lenguajes Formales. El programa lee archivos con acciones que propone un agente de IA, una por línea, y decide para cada una si se permite, si hay que confirmarla o si se bloquea. Si la acción está mal escrita, la reporta como error léxico o sintáctico.

Cada línea tiene la forma `[origen] herramienta("argumento")`. Con `consultar_bd` el argumento se analiza como SQL y con `abrir_enlace` como URL. El archivo empieza con `# modo: normal` o `# modo: congelado`.

## Requisitos

Python 3.10 o más reciente y PLY:

```
pip install -r requirements.txt
```

## Cómo correrlo

Desde la carpeta del proyecto:

```
python main.py
```

Sin argumentos analiza todos los `.txt` de `inputs/txt/`. También se le puede pasar uno o varios archivos o carpetas:

```
python main.py inputs/txt/sesion_normal-1.txt
```

Para probar una acción nueva basta con escribirla en un `.txt` (con su encabezado de modo) y pasarlo como argumento.

## Pruebas

```
python -m unittest discover
```

En `pruebas/` hay además scripts del analizador de SQL que imprimen cada caso; se corren uno por uno, por ejemplo `python pruebas/pruebas_pda.py`.

## Organización

- `analizador_llamada/`: lexer y parser de la línea completa.
- `analizador_sql/`: lexer, autómata de pila para los paréntesis y parser de SQL.
- `src/`: lexer y parser de URL.
- `guardian/`: lectura del archivo, reglas R1 a R8, motor que combina el dictamen y reporte en consola.
- `constantes/`: tokens, palabras reservadas, precedencia y demás valores compartidos.
- `docs/`: notas sobre la gramática de URL y el motor semántico.
- `inputs/`: corpus semilla, corpus propio del equipo y la clave de resultados esperados.

`analizador_sql/parser.out` es la salida de depuración de yacc para la gramática de SQL; ahí se ven los conflictos que resuelve la tabla de precedencia.
