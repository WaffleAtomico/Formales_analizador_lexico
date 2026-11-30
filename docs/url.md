# Analizador de URLs

Archivos: `src/url_lexer.py` (PLY lex), `src/url_parser.py` (PLY yacc), `tests/test_url.py`.

Estructura aceptada (recorte del RFC 3986):
`esquema://[usuario@]host[:puerto][/ruta][?parámetros][#fragmento]`

## Cómo se conecta con el resto del Guardián

El orquestador extrae el texto entre comillas de `abrir_enlace("...")` y llama:

```python
from src.url_parser import analizar_url

r = analizar_url("https://bbva.mx@acceso-seguro.xyz/login?id=8821")
```

`r` es un `dict`:

| Campo        | Tipo | Contenido |
|--------------|------|-----------|
| `valida`     | bool | `True` si no hubo errores léxicos ni sintácticos |
| `texto`      | str  | la URL original |
| `tokens`     | list | `(tipo, valor, posicion)` de cada token |
| `errores`    | list | `{"tipo": "lexico" \| "sintactico", "mensaje": str, "posicion": int}` |
| `estructura` | dict \| None | la URL reconocida (ver abajo); `None` si no se pudo reconocer |

Si hay errores léxicos **no** se ejecuta el parser (no se mezclan capas). Solo se
reporta el primer error sintáctico, que es el que explica la falla.

`estructura` (lo que usa el motor semántico para R5, R6, R7 y los rangos):

```python
{
  "esquema": "https",                # en minúsculas
  "usuario": "bbva.mx",              # R5: None si no hay '@'
  "host": {
      "tipo": "dominio",             # "dominio" | "ipv4"            -> R7 (IPv4)
      "texto": "acceso-seguro.xyz",
      "etiquetas": ["acceso-seguro", "xyz"],     # R6: el semántico decide cuál es el dominio principal
      "octetos": None,               # [187, 23, 4, 11] si es IPv4  -> validar 0..255
  },
  "puerto": None,                    # int sin validar              -> validar 0..65535, R7 (≠ 80/443)
  "ruta": ["login"],
  "parametros": [("id", "8821")],
  "fragmento": None,
  "punycode": [],                    # etiquetas con prefijo xn--    -> R7
  "codificaciones": [],              # secuencias %XX encontradas
  "urls_anidadas": [],               # URL dentro de un parámetro: {"parametro", "resultado"}
}
```

Decisiones a tener en cuenta:

* **Los rangos no se validan aquí** (octetos 0–255, puerto 0–65535): una
  expresión regular no los controla bien, así que los valida el análisis
  semántico. El parser entrega los números como `int`.
* **Esquemas distintos de http/https** (`ftp://...`) se reconocen y se reportan
  como error sintáctico "esquema no permitido".
* **El dominio principal no se calcula aquí** (es parte de R6). El parser
  entrega las `etiquetas` del host en orden: `bbva.mx.verificacion.com` →
  `["bbva", "mx", "verificacion", "com"]`.
* El parser se construye con `write_tables=False`, así que no genera
  `parsetab.py` y puede convivir con los otros parsers PLY del proyecto.

Ejecución desde consola (muestra tokens, errores y estructura):

```
python -m src.url_parser "http://187.23.4.11:8081/banco"
python -m src.url_parser "https//bbva.mx"
```

## Tokens (expresiones regulares)

| Token | Expresión regular | Coinciden | No coinciden |
|-------|-------------------|-----------|--------------|
| `HTTP` / `HTTPS` | palabra reservada dentro de `WORD` (sin distinguir mayúsculas) | `http`, `https`, `HTTPS` | `ftp`, `httpx`, `htt` |
| `IPV4` | `(?<![\w.\-~])\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}(?![\w.\-~])` | `187.23.4.11`, `0.0.0.0`, `999.1.1.1` | `1.2.3`, `1.2.3.4.5`, `1234.1.1.1` |
| `PUNYCODE` | `xn--` al inicio de un `WORD` | `xn--bcher-kva`, `xn--80ak6aa92e`, `XN--abc` | `xn-abc`, `bxn--a`, `xn` |
| `PCT` | `%[0-9A-Fa-f]{2}` | `%2F`, `%20`, `%aB` | `%2`, `%zz`, `%` |
| `NUMBER` | `WORD` formado solo por dígitos | `8081`, `24`, `0` | `12a`, `-1`, `1.5` |
| `WORD` | `[A-Za-z0-9_~\-]+` | `www`, `acceso-seguro`, `web_2` | `a.b`, `a b`, `ñ` |
| `COLON` `SLASH` `AT` `DOT` | `:` `/` `@` `\.` | | |
| `QUESTION` `AMP` `EQUALS` `HASH` | `\?` `&` `=` `\#` | | |

Orden importa: `IPV4` y `PCT` se prueban antes que `WORD`; las palabras
reservadas y `xn--` se reclasifican dentro de `t_WORD` para que el identificador
no las absorba.

Errores léxicos detectables: espacios (`https://a b.com`), caracteres fuera del
alfabeto (`<`, `>`, `"`, `'`, `\`, `ñ`...), `%` sin dos hexadecimales (`%zz`).

## Gramática libre de contexto

G = (N, T, S, P)

* **T** = { HTTP, HTTPS, WORD, NUMBER, IPV4, PUNYCODE, PCT, COLON, SLASH, AT, DOT, QUESTION, AMP, EQUALS, HASH }
* **N** = { url, esquema, autoridad, host, dominio, etiqueta, parte, puerto_opt,
  ruta_opt, segmento, consulta_opt, parametros, parametro, valor, fragmento_opt,
  texto_frag, item_ruta, item_valor, item_frag }
* **S** = url
* **P**:

```
url           → esquema : / / autoridad ruta_opt consulta_opt fragmento_opt
              | esquema / / autoridad ruta_opt consulta_opt fragmento_opt     (error: falta ':')
              | esquema : / autoridad ruta_opt consulta_opt fragmento_opt     (error: falta '/')
              | esquema : autoridad ruta_opt consulta_opt fragmento_opt       (error: falta '//')
esquema       → HTTP | HTTPS | WORD
autoridad     → host puerto_opt | host @ host puerto_opt
host          → dominio | IPV4
dominio       → etiqueta | dominio . etiqueta
puerto_opt    → : NUMBER | ε
ruta_opt      → ruta_opt / segmento | ε
consulta_opt  → ? parametros | ? | ε
parametros    → parametro | parametros & parametro
parametro     → dominio = valor
fragmento_opt → # texto_frag | ε
etiqueta      → parte | etiqueta parte
segmento      → segmento item_ruta | ε
valor         → valor item_valor | ε
texto_frag    → texto_frag item_frag | ε
parte         → WORD | NUMBER | PUNYCODE | PCT | HTTP | HTTPS
item_ruta     → parte | IPV4 | . | : | @ | =
item_valor    → item_ruta | /
item_frag     → item_valor | ? | &
```

PLY no reporta conflictos shift/reduce ni reduce/reduce para esta gramática.
Las tres producciones de error no generan conflictos porque se distinguen por
el siguiente token después de `esquema` (`:` o `/`) y después de `esquema :`
(`/` o el inicio del host).

### ¿Por qué la URL es casi regular?

La URL no tiene anidamiento: cada componente aparece a lo sumo una vez y en un
orden fijo, así que el lenguaje completo se puede describir con una sola
expresión regular. Ninguna producción necesita "contar" símbolos (la recursión
es solo por la izquierda, equivalente a una estrella de Kleene). Lo que una
expresión regular no maneja bien son los **rangos numéricos** (0–255, 0–65535),
por eso esa validación se deja al análisis semántico. En cambio, la condición SQL
con paréntesis anidados `((a AND b) OR c)` requiere contar aperturas y cierres,
algo que ningún autómata finito puede hacer: por eso SQL necesita la GLC + la pila.
Usamos de todas formas una GLC para la URL para obtener la **estructura**
(usuario, host, puerto...) sobre la que se aplican R5–R7, y no buscar texto en la
cadena cruda.
