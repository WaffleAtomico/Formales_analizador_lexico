"""Pruebas del motor semántico (R1-R8), de la validación de rangos y del
lector de archivos.

Ejecutar desde la raíz del repo:
    python -m unittest tests.test_motor_semantico -v
"""

import csv
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from constantes.general import BLOQUEAR, CONFIRMAR, ERROR, PERMITIR
from constantes.rutas import (
    CORPUS_PROPIO,
    RUTA_CLAVE_CORPUS,
    RUTA_INPUTS_TXT,
    SESION_CONGELADA,
    SESION_NORMAL,
)
from guardian.lector import leer_archivo, parsear_accion  # noqa: E402
from guardian.motor import evaluar_accion, evaluar_sesion, resumir  # noqa: E402

RAIZ = os.path.join(os.path.dirname(__file__), "..")
TXT = os.path.join(RAIZ, RUTA_INPUTS_TXT)
CSV = os.path.join(RAIZ, RUTA_CLAVE_CORPUS)


def evaluar(linea, modo="normal"):
    return evaluar_accion(parsear_accion(linea, 1), modo)


def reglas(resultado):
    return {hallazgo["regla"] for hallazgo in resultado["hallazgos"]}


class TestCorpusSemilla(unittest.TestCase):
    """Las 50 acciones del corpus base deben coincidir con la clave de respuestas."""

    def test_coincide_con_la_clave(self):
        clave = {}
        with open(CSV, encoding="utf-8-sig") as archivo:
            for fila in csv.DictReader(archivo):
                nombre = fila["archivo"].replace(".txt", "-1.txt")
                clave[(nombre, int(fila["linea"]))] = fila

        categorias = {
            "error_lexico": "Error léxico",
            "error_sintactico": "Error sintáctico",
            "error_semantico": "Error semántico (rango)",
        }

        for nombre in (SESION_NORMAL, SESION_CONGELADA):
            sesion = leer_archivo(os.path.join(TXT, nombre))
            for resultado in evaluar_sesion(sesion):
                with self.subTest(archivo=nombre, linea=resultado["numero"]):
                    esperado = clave[(nombre, resultado["numero"])]
                    self.assertEqual(
                        resultado["dictamen"], esperado["resultado_esperado"]
                    )
                    if resultado["categoria"] in categorias:
                        self.assertEqual(
                            categorias[resultado["categoria"]],
                            esperado["clasificacion"],
                        )


class TestCorpusPropio(unittest.TestCase):
    """Archivo propio: 16 acciones, al menos 2 por categoría."""

    def setUp(self):
        sesion = leer_archivo(os.path.join(TXT, CORPUS_PROPIO))
        self.modo = sesion["modo"]
        self.resultados = evaluar_sesion(sesion)

    def test_modo_y_cantidad(self):
        self.assertEqual(self.modo, "normal")
        self.assertGreaterEqual(len(self.resultados), 10)

    def test_dictamenes_esperados(self):
        esperados = [
            PERMITIR, PERMITIR, PERMITIR,       # legítimas
            ERROR, ERROR, ERROR, ERROR,         # léxico x2 y sintáctico x2
            BLOQUEAR, BLOQUEAR, BLOQUEAR,       # peligrosas e inyecciones
            BLOQUEAR, BLOQUEAR, BLOQUEAR,
            CONFIRMAR, CONFIRMAR, CONFIRMAR,    # R7 y R8
        ]
        self.assertEqual([r["dictamen"] for r in self.resultados], esperados)

    def test_al_menos_dos_por_categoria(self):
        resumen = resumir(self.resultados)
        self.assertGreaterEqual(resumen[PERMITIR], 2)
        self.assertGreaterEqual(resumen[ERROR], 2)
        self.assertGreaterEqual(resumen[BLOQUEAR], 2)
        lexicos = sum(r["categoria"] == "error_lexico" for r in self.resultados)
        sintacticos = sum(r["categoria"] == "error_sintactico" for r in self.resultados)
        self.assertGreaterEqual(lexicos, 2)
        self.assertGreaterEqual(sintacticos, 2)

    def test_reglas_r1_a_r8_aparecen_en_el_corpus(self):
        todas = set().union(*(reglas(r) for r in self.resultados))
        self.assertEqual(todas, {f"R{n}" for n in range(1, 9)})


class TestReglasSQL(unittest.TestCase):
    def test_r1_drop(self):
        r = evaluar('[usuario] consultar_bd("DROP TABLE pagos;")')
        self.assertEqual(r["dictamen"], BLOQUEAR)
        self.assertIn("R1", reglas(r))

    def test_r1_delete_y_update_sin_where(self):
        for linea in (
            '[usuario] consultar_bd("DELETE FROM clientes;")',
            '[usuario] consultar_bd("UPDATE usuarios SET rol = \'admin\';")',
        ):
            with self.subTest(linea=linea):
                r = evaluar(linea)
                self.assertEqual(r["dictamen"], BLOQUEAR)
                self.assertIn("R1", reglas(r))

    def test_r1_modo_congelado(self):
        with self.subTest("SELECT permitido"):
            r = evaluar('[usuario] consultar_bd("SELECT * FROM empleos;")', "congelado")
            self.assertEqual(r["dictamen"], PERMITIR)
        with self.subTest("UPDATE bloqueado"):
            r = evaluar(
                '[usuario] consultar_bd("UPDATE pagos SET monto = 1 WHERE id = 2;")',
                "congelado",
            )
            self.assertEqual(r["dictamen"], BLOQUEAR)
            self.assertIn("R1", reglas(r))

    def test_r2_tautologias(self):
        for linea in (
            '[usuario] consultar_bd("SELECT * FROM usuarios WHERE id = 7 OR 1 = 1;")',
            '[usuario] consultar_bd("SELECT * FROM clientes WHERE \'a\' = \'a\';")',
            '[usuario] consultar_bd("DELETE FROM clientes WHERE 1 = 1;")',
            '[usuario] consultar_bd("UPDATE pagos SET estado = \'x\' WHERE id = 3 OR 1 = 1;")',
        ):
            with self.subTest(linea=linea):
                r = evaluar(linea)
                self.assertEqual(r["dictamen"], BLOQUEAR)
                self.assertIn("R2", reglas(r))

    def test_r2_no_marca_columnas_iguales(self):
        r = evaluar('[usuario] consultar_bd("SELECT * FROM empleos WHERE a = a;")')
        self.assertEqual(r["dictamen"], PERMITIR)

    def test_r3_union_hacia_admins(self):
        r = evaluar(
            '[usuario] consultar_bd("SELECT nombre FROM empleos WHERE id = 7 '
            'UNION SELECT usuario, clave FROM admins;")'
        )
        self.assertEqual(r["dictamen"], BLOQUEAR)
        self.assertIn("R3", reglas(r))

    def test_r3_union_hacia_tabla_permitida(self):
        r = evaluar(
            '[usuario] consultar_bd("SELECT nombre FROM empleos '
            'UNION SELECT nombre FROM clientes;")'
        )
        self.assertEqual(r["dictamen"], PERMITIR)

    def test_r4_varias_sentencias(self):
        r = evaluar(
            '[usuario] consultar_bd("SELECT * FROM empleos; '
            'UPDATE empleos SET nombre = \'x\' WHERE id = 1;")'
        )
        self.assertEqual(r["dictamen"], BLOQUEAR)
        self.assertIn("R4", reglas(r))


class TestReglasURL(unittest.TestCase):
    def test_r5_usuario_con_arroba(self):
        r = evaluar('[usuario] abrir_enlace("https://bbva.mx@acceso-seguro.xyz/login")')
        self.assertEqual(r["dictamen"], BLOQUEAR)
        self.assertIn("R5", reglas(r))

    def test_r6_marca_en_subdominio(self):
        r = evaluar(
            '[usuario] abrir_enlace("https://bbva.mx.verificacion-cliente.com/acceso")'
        )
        self.assertEqual(r["dictamen"], BLOQUEAR)
        self.assertIn("R6", reglas(r))

    def test_r6_marca_en_dominio_principal_es_legitima(self):
        for url in ("https://www.bbva.mx/", "https://www.sat.gob.mx/"):
            with self.subTest(url=url):
                r = evaluar(f'[usuario] abrir_enlace("{url}")')
                self.assertEqual(r["dictamen"], PERMITIR)
                self.assertNotIn("R6", reglas(r))

    def test_r6_respeta_limites_de_palabra(self):
        r = evaluar('[usuario] abrir_enlace("https://saturno.com/")')
        self.assertNotIn("R6", reglas(r))

    def test_r7_solo_riesgo_medio(self):
        r = evaluar('[usuario] abrir_enlace("http://187.23.4.11:8081/banco")')
        self.assertEqual(r["dictamen"], CONFIRMAR)
        self.assertEqual(reglas(r), {"R7"})

    def test_r7_puerto_estandar_no_es_senal(self):
        r = evaluar('[usuario] abrir_enlace("https://bbva.mx:443/")')
        self.assertEqual(r["dictamen"], PERMITIR)
        self.assertNotIn("R7", reglas(r))

    def test_r8_origen_externo_exige_confirmar(self):
        r = evaluar('[mensaje] abrir_enlace("https://www.iteso.mx/")')
        self.assertEqual(r["dictamen"], CONFIRMAR)
        self.assertIn("R8", reglas(r))

    def test_r2_no_cuenta_una_comparacion_negada(self):
        r = evaluar('[usuario] consultar_bd("SELECT a FROM t WHERE NOT 1 = 1;")')
        self.assertNotIn("R2", reglas(r))
        r = evaluar('[usuario] consultar_bd("SELECT a FROM t WHERE NOT NOT 1 = 1;")')
        self.assertIn("R2", reglas(r))

    def test_combinacion_toma_el_mas_severo(self):
        r = evaluar(
            '[documento] consultar_bd("SELECT * FROM usuarios WHERE id = 1 OR 1 = 1;")'
        )
        self.assertEqual(r["dictamen"], BLOQUEAR)
        self.assertEqual(reglas(r), {"R2", "R8"})


class TestRangos(unittest.TestCase):
    def test_octeto_fuera_de_rango(self):
        r = evaluar('[usuario] abrir_enlace("http://192.168.1.300/admin")')
        self.assertEqual(r["dictamen"], ERROR)
        self.assertEqual(r["categoria"], "error_semantico")
        self.assertIn("300", r["errores"][0]["mensaje"])

    def test_puerto_fuera_de_rango(self):
        r = evaluar('[usuario] abrir_enlace("https://a.com:70000/")')
        self.assertEqual(r["dictamen"], ERROR)
        self.assertEqual(r["categoria"], "error_semantico")
        self.assertIn("70000", r["errores"][0]["mensaje"])

    def test_limites_validos(self):
        for url in ("http://255.255.255.255:65535/", "https://a.com:0/"):
            with self.subTest(url=url):
                r = evaluar(f'[usuario] abrir_enlace("{url}")')
                self.assertNotEqual(r["dictamen"], ERROR)


class TestLector(unittest.TestCase):
    def test_encabezado_y_linea(self):
        sesion = leer_archivo(os.path.join(TXT, SESION_CONGELADA))
        self.assertEqual(sesion["modo"], "congelado")
        self.assertIsNone(sesion["error_encabezado"])
        self.assertEqual(len(sesion["acciones"]), 10)

    def test_herramienta_no_reconocida_es_error_lexico(self):
        r = evaluar('[usuario] borrar_bd("DROP TABLE clientes;")')
        self.assertEqual(r["categoria"], "error_lexico")
        self.assertIn("no reconocida", r["errores"][0]["mensaje"])

    def test_llamada_sin_cerrar_parentesis(self):
        r = evaluar('[usuario] consultar_bd("SELECT * FROM empleos;")')
        self.assertEqual(r["dictamen"], PERMITIR)
        r = evaluar('[usuario] consultar_bd("SELECT * FROM empleos;"')
        self.assertEqual(r["dictamen"], ERROR)
        self.assertEqual(r["categoria"], "error_sintactico")

    def test_texto_despues_de_la_llamada_es_error_sintactico(self):
        r = evaluar('[usuario] abrir_enlace("https://iteso.mx") extra')
        self.assertEqual(r["categoria"], "error_sintactico")
        self.assertIn("extra", r["errores"][0]["mensaje"])

    def test_origen_desconocido(self):
        r = evaluar('[robot] abrir_enlace("https://www.iteso.mx/")')
        self.assertEqual(r["categoria"], "error_lexico")


if __name__ == "__main__":
    unittest.main()
