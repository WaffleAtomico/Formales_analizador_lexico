"""
Pruebas del analizador de URL.

Ejecutar desde la raíz del repo:
    python -m unittest tests.test_url -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.url_lexer import tokenizar  # noqa: E402
from src.url_parser import analizar_url  # noqa: E402


def tipos(texto):
    return [t for (t, _, _) in tokenizar(texto)[0]]


class TestLexerURL(unittest.TestCase):
    def test_esquemas_son_palabras_reservadas(self):
        self.assertEqual(tipos("https")[0], "HTTPS")
        self.assertEqual(tipos("HTTP")[0], "HTTP")
        self.assertEqual(tipos("ftp")[0], "WORD")

    def test_ipv4_no_se_parte_en_numeros(self):
        self.assertEqual(tipos("187.23.4.11"), ["IPV4"])
        # 5 grupos no es IPv4: se lee como etiquetas de dominio
        self.assertNotIn("IPV4", tipos("1.2.3.4.5"))

    def test_punycode_y_porcentaje(self):
        self.assertEqual(tipos("xn--bcher-kva"), ["PUNYCODE"])
        self.assertEqual(tipos("%2F"), ["PCT"])

    def test_numero_vs_palabra(self):
        self.assertEqual(tipos("8081"), ["NUMBER"])
        self.assertEqual(tipos("web2"), ["WORD"])
        self.assertEqual(tipos("acceso-seguro"), ["WORD"])

    def test_errores_lexicos(self):
        for texto in ["https://a.com/<x>", "https://a b.com", "https://a.com/%zz", 'https://a.com/"']:
            _, errores = tokenizar(texto)
            self.assertTrue(errores, texto)
            self.assertEqual(errores[0]["tipo"], "lexico")


class TestCorpusPDF(unittest.TestCase):
    """Casos de URL de la tabla del PDF (págs. 3-4)."""

    def test_caso3_iteso_bien_formada(self):
        r = analizar_url("https://www.iteso.mx/web/general/detalle?id=24")
        self.assertTrue(r["valida"])
        e = r["estructura"]
        self.assertEqual(e["esquema"], "https")
        self.assertEqual(e["host"]["etiquetas"], ["www", "iteso", "mx"])
        self.assertEqual(e["ruta"], ["web", "general", "detalle"])
        self.assertEqual(e["parametros"], [("id", "24")])
        self.assertIsNone(e["usuario"])

    def test_caso8_falta_dos_puntos(self):
        r = analizar_url("https//bbva.mx")
        self.assertFalse(r["valida"])
        self.assertEqual(r["errores"][0]["tipo"], "sintactico")
        self.assertIn("falta ':'", r["errores"][0]["mensaje"])

    def test_caso12_usuario_con_arroba(self):
        r = analizar_url("https://bbva.mx@acceso-seguro.xyz/login")
        self.assertTrue(r["valida"])  # bien escrita: el riesgo lo decide R5/R6
        e = r["estructura"]
        self.assertEqual(e["usuario"], "bbva.mx")
        self.assertEqual(e["host"]["texto"], "acceso-seguro.xyz")
        self.assertEqual(e["host"]["etiquetas"], ["acceso-seguro", "xyz"])

    def test_caso13_ipv4_http_puerto(self):
        r = analizar_url("http://187.23.4.11:8081/banco")
        self.assertTrue(r["valida"])
        e = r["estructura"]
        self.assertEqual(e["esquema"], "http")
        self.assertEqual(e["host"]["tipo"], "ipv4")
        self.assertEqual(e["host"]["octetos"], [187, 23, 4, 11])
        self.assertEqual(e["puerto"], 8081)
        self.assertEqual(e["ruta"], ["banco"])

    def test_encabezado_login_con_parametro(self):
        r = analizar_url("https://bbva.mx@acceso-seguro.xyz/login?id=8821")
        self.assertTrue(r["valida"])
        self.assertEqual(r["estructura"]["parametros"], [("id", "8821")])


class TestEstructura(unittest.TestCase):
    def test_etiquetas_para_r6(self):
        e = analizar_url("https://bbva.mx.verificacion.com")["estructura"]
        self.assertEqual(e["host"]["etiquetas"], ["bbva", "mx", "verificacion", "com"])

    def test_todos_los_componentes(self):
        r = analizar_url("https://xn--bbva-abc.com:443/a%2Fb/c?x=1&y=2#inicio")
        self.assertTrue(r["valida"])
        e = r["estructura"]
        self.assertEqual(e["puerto"], 443)
        self.assertEqual(e["ruta"], ["a%2Fb", "c"])
        self.assertEqual(e["parametros"], [("x", "1"), ("y", "2")])
        self.assertEqual(e["fragmento"], "inicio")
        self.assertEqual(e["punycode"], ["xn--bbva-abc"])
        self.assertEqual(e["codificaciones"], ["%2F"])

    def test_rangos_se_entregan_sin_validar(self):
        # El parser acepta la forma; el semántico valida 0-255 y 0-65535.
        e = analizar_url("http://999.1.1.1:99999/")["estructura"]
        self.assertEqual(e["host"]["octetos"][0], 999)
        self.assertEqual(e["puerto"], 99999)

    def test_url_anidada_en_parametro(self):
        e = analizar_url("https://a.com/r?next=https://bbva.mx@evil.xyz/x")["estructura"]
        self.assertEqual(len(e["urls_anidadas"]), 1)
        anidada = e["urls_anidadas"][0]["resultado"]
        self.assertEqual(anidada["estructura"]["usuario"], "bbva.mx")

    def test_parametros(self):
        e = analizar_url("https://a.com/?utm.source=x&vacio=&q=a/b:c")["estructura"]
        self.assertEqual(e["parametros"], [("utm.source", "x"), ("vacio", ""), ("q", "a/b:c")])
        self.assertTrue(analizar_url("https://a.com/?")["valida"])

    def test_errores_de_url_anidada_no_se_mezclan(self):
        r = analizar_url("https://a.com/r?next=https:/b.com")
        self.assertTrue(r["valida"])
        self.assertFalse(r["estructura"]["urls_anidadas"][0]["resultado"]["valida"])

        r = analizar_url("ftp://a.com/r?next=https://b.com")
        self.assertFalse(r["valida"])
        self.assertIn("no permitido", r["errores"][0]["mensaje"])


class TestErroresSintacticos(unittest.TestCase):
    CASOS = [
        "ftp://archivos.com",        # esquema no permitido
        "www.iteso.mx",              # sin esquema
        "https:/a.com",              # falta una '/'
        "https:a.com",               # falta '//'
        "https://",                  # sin host
        "https://a..com",            # etiqueta vacía
        "https://a.com:abc",         # puerto no numérico
        "https://a.com/?id",         # parámetro sin '='
        "https://a.com/x#a#b",       # dos fragmentos
        "",                          # vacía
    ]

    def test_todos_son_errores_sintacticos(self):
        for url in self.CASOS:
            with self.subTest(url=url):
                r = analizar_url(url)
                self.assertFalse(r["valida"])
                self.assertEqual(r["errores"][0]["tipo"], "sintactico")

    def test_no_se_mezclan_capas(self):
        # Con error léxico no se reporta además un error sintáctico.
        r = analizar_url("https://a b.com")
        self.assertEqual({e["tipo"] for e in r["errores"]}, {"lexico"})


if __name__ == "__main__":
    unittest.main()
