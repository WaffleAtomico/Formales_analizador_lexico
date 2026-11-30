"""
Pruebas del analizador de la llamada a herramienta.

Ejecutar desde la raíz del repo:
    python -m unittest tests.test_llamada -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from analizador_llamada import analizar_linea  # noqa: E402
from analizador_llamada.lexer_llamada import tokenizar  # noqa: E402


def tipos(texto):
    return [t for (t, _, _) in tokenizar(texto)[0]]


class TestLexerLlamada(unittest.TestCase):
    def test_tokens_de_una_accion(self):
        self.assertEqual(
            tipos('[usuario] consultar_bd("SELECT * FROM pagos;")'),
            ["ORIGEN", "HERRAMIENTA", "LPAREN", "ARGUMENTO", "RPAREN"],
        )

    def test_encabezado(self):
        toks, errores = tokenizar("# modo: congelado")
        self.assertEqual(toks, [("ENCABEZADO", "congelado", 0)])
        self.assertEqual(errores, [])

    def test_espacios_y_tabuladores_se_ignoran(self):
        self.assertEqual(
            tipos('[mensaje]\tabrir_enlace ( "https://a.com" )'),
            ["ORIGEN", "HERRAMIENTA", "LPAREN", "ARGUMENTO", "RPAREN"],
        )

    def test_errores_lexicos(self):
        casos = {
            '[admin] consultar_bd("SELECT a FROM b;")': "origen no reconocido",
            '[usuario] borrar_bd("DROP TABLE clientes;")': "herramienta no reconocida",
            '[usuario] consultar_bd("SELECT a FROM b;)': "argumento sin cerrar",
            '[usuario] consultar_bd("x") $': "carácter no válido",
        }
        for linea, mensaje in casos.items():
            with self.subTest(linea=linea):
                _, errores = tokenizar(linea)
                self.assertEqual(errores[0]["tipo"], "lexico")
                self.assertIn(mensaje, errores[0]["mensaje"])


class TestParserLlamada(unittest.TestCase):
    def test_accion_valida(self):
        r = analizar_linea('[documento] abrir_enlace("https://www.iteso.mx")')
        self.assertTrue(r["valida"])
        self.assertEqual(r["estructura"], {
            "tipo": "accion", "origen": "documento",
            "herramienta": "abrir_enlace", "argumento": "https://www.iteso.mx",
        })

    def test_encabezado_valido(self):
        r = analizar_linea("# modo: normal")
        self.assertEqual(r["estructura"], {"tipo": "encabezado", "modo": "normal"})

    def test_errores_sintacticos(self):
        for linea in (
            '[usuario] consultar_bd("SELECT a FROM b;"',               # falta ')'
            'consultar_bd("SELECT a FROM b;")',                        # falta el origen
            '[usuario] ("SELECT a FROM b;")',                          # falta la herramienta
            '[usuario] consultar_bd(abrir_enlace("https://a.com"))',   # llamada anidada
            '[usuario] consultar_bd()',                                # sin argumento
        ):
            with self.subTest(linea=linea):
                r = analizar_linea(linea)
                self.assertFalse(r["valida"])
                self.assertEqual(r["errores"][0]["tipo"], "sintactico")
                self.assertIn("llamada mal formada", r["errores"][0]["mensaje"])

    def test_error_lexico_no_llega_al_parser(self):
        r = analizar_linea('[robot] consultar_bd("x"')
        self.assertEqual({e["tipo"] for e in r["errores"]}, {"lexico"})


if __name__ == "__main__":
    unittest.main()
