# Motor semántico y lectura del corpus (Integrante 4)

## Flujo

```
inputs/txt/*.txt
   │  guardian/lector.py      separa encabezado + [origen] herramienta("argumento")
   ▼
acción
   │  guardian/motor.py       elige el analizador según la herramienta
   ├─ consultar_bd → analizador_sql.analizar_sql()   → AST (R1-R4)
   └─ abrir_enlace → src.url_parser.analizar_url()    → estructura (R5-R7)
   ▼
guardian/reglas.py           errores de rango, R1-R8 sobre la estructura
   ▼
guardian/motor.py            combina dictámenes + R8 (origen) + modo
   ▼
guardian/reporte.py          reporte por acción y resumen
```

<i>Un error en una acción se guarda en su resultado y no detiene las demás.</i>

## Archivos

| Archivo | Responsabilidad |
|---|---|
| `guardian/lector.py` | Lee `# modo: normal\|congelado` y una acción por línea. Una herramienta u origen desconocido es error léxico; una llamada sin la forma `[origen] herramienta("...")` es error sintáctico. |
| `guardian/reglas.py` | R1-R4 sobre el AST de SQL; R5-R7 sobre el dict de URL; validación de octetos IPv4 (0-255) y puerto (0-65535). No busca texto en la cadena original. |
| `guardian/motor.py` | Ejecuta el análisis léxico/sintáctico, aplica las reglas y combina el dictamen final con R8 y el modo. |
| `guardian/reporte.py` | Reporte en consola con el formato del PDF y resumen de conteos. |
| `constantes/` | Constantes por rol: `general`, `sql`, `url`, `riesgo`, `reporte`, `patrones`, `rutas`. |
| `main.py` | CLI: un archivo, una carpeta o `inputs/txt` por omisión. |
| `pruebas/` | Scripts manuales de demostración de SQL, parser, PDA e integración. |
| `tests/` | Pruebas automáticas (`unittest`). |

## Cómo se combinan los dictámenes

Severidad: `PERMITIR < CONFIRMAR < BLOQUEAR`.

* **R1-R4** producen riesgo alto → `BLOQUEAR`.
* **R5 y R6** producen riesgo alto → `BLOQUEAR`.
* **R7** produce un riesgo medio por señal: sin señales `PERMITIR`; solo medios `CONFIRMAR`.
* **R8** no baja nada: si el origen es `[documento]` o `[mensaje]`, el mínimo es `CONFIRMAR`. Se aplica al final con el más severo.
* Un error léxico, sintáctico o de rango produce `ERROR`, no un dictamen de riesgo.

## Reglas implementadas

| Regla | Fuente | Cómo se detecta en la estructura |
|---|---|---|
| R1 | SQL | Sentencia `DROP TABLE`, `DELETE`/`UPDATE` con `where is None`, o en modo congelado cualquier `tipo != SELECT`. |
| R2 | SQL | Recorre el árbol de la condición: `comparacion` con operador `=`, ambos lados literales (`numero` o `cadena`) e iguales. |
| R3 | SQL | Cadena `UNION` (`len(consultas) > 1`) con una consulta posterior cuya `tabla == admins`. |
| R4 | SQL | La lista de sentencias del AST tiene más de un elemento. |
| R5 | URL | `estructura["usuario"]` no es `None`. |
| R6 | URL | Una marca de `MARCAS` aparece en el usuario o en un subdominio, pero no en el dominio registrable. |
| R7 | URL | Host `ipv4`, etiquetas en `punycode`, `esquema == http`, o puerto fuera de 80/443. |
| R8 | General | `origen` es `documento` o `mensaje`. |

Para R6 el dominio registrable son las dos últimas etiquetas; si terminan en
`com.mx`, `gob.mx`, `org.mx`, `edu.mx` o `net.mx`, son las tres últimas. Así
`www.bbva.mx` y `www.sat.gob.mx` son legítimos, mientras que
`bbva.mx.verificacion-cliente.com` no.

## Rangos

El lexer de URL reconoce la *forma* de una IPv4 y de un puerto, pero no sus
límites. `guardian.reglas.errores_de_rango()` revisa:

* cada octeto IPv4 en `[0, 255]`;
* el puerto en `[0, 65535]`.

Si falla, la acción es `ERROR` semántico (ejemplo del corpus:
`http://192.168.1.300/admin`).

## Pruebas

```
python main.py inputs/txt
python main.py inputs/txt/equipo4_motor_semantico.txt
python -m unittest tests.test_motor_semantico -v

# Scripts manuales (desde la raíz del repo)
python pruebas/pruebas_integracion_sql.py
python pruebas/pruebas_pda.py
```

`inputs/txt/equipo4_motor_semantico.txt` tiene 16 acciones propias: 3
legítimas, 2 errores léxicos, 2 errores sintácticos, 6 peligrosas/inyección y 3
casos de R7/R8. `tests/test_motor_semantico.py` también verifica las 50
acciones del corpus semilla contra
`inputs/csv/clave_corpus_semilla.csv`.

## Límites conocidos

* La llamada a herramienta se separa con una expresión regular porque su forma
  es fija; las reglas de riesgo nunca se aplican con regex sobre el texto crudo.
* Una acción debe ocupar una sola línea.
* La URL anidada en un parámetro se analiza en el módulo de URL.
