import sys
from pathlib import Path

from constantes.general import DICTAMENES
from constantes.rutas import RUTA_INPUTS_TXT
from guardian.reporte import formatear_resumen, ejecutar_archivo


def _archivos_de(rutas):
    archivos = []
    for ruta in rutas:
        camino = Path(ruta)
        if camino.is_dir():
            archivos.extend(sorted(camino.glob("*.txt")))
        elif camino.is_file():
            archivos.append(camino)
        else:
            print(f"No existe: {ruta}", file=sys.stderr)
    return archivos


def main(argumentos):
    rutas = argumentos or [RUTA_INPUTS_TXT]
    archivos = _archivos_de(rutas)
    if not archivos:
        print("No se encontraron archivos .txt para analizar.", file=sys.stderr)
        return 2

    totales = {dictamen: 0 for dictamen in DICTAMENES}
    for archivo in archivos:
        ejecucion = ejecutar_archivo(str(archivo))
        print(ejecucion["texto"])
        print()
        for dictamen, cantidad in ejecucion["resumen"].items():
            totales[dictamen] += cantidad

    if len(archivos) > 1:
        print(formatear_resumen(totales))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
