"""Lectura y escritura de CSV. La escritura es atómica: primero un archivo
temporal y después os.replace, para que una interrupción no deje un CSV a medias."""
import csv
import os
import tempfile
from pathlib import Path

from .excepciones import CantidadInvalidaError


def leer_csv(ruta):
    with open(ruta, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def escribir_csv(ruta, filas, columnas):
    ruta = Path(ruta)
    fd, temporal = tempfile.mkstemp(dir=ruta.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
            escritor = csv.DictWriter(f, fieldnames=columnas)
            escritor.writeheader()
            escritor.writerows({c: fila[c] for c in columnas} for fila in filas)
        os.replace(temporal, ruta)
    except BaseException:
        if os.path.exists(temporal):
            os.remove(temporal)
        raise


def numero_positivo(valor, entero=False, permitir_cero=False):
    """Convierte y valida una cantidad. Rechaza texto, booleanos, negativos y, si se pide, cero o decimales."""
    if isinstance(valor, bool):
        raise CantidadInvalidaError(valor)
    try:
        n = float(str(valor).strip())
    except ValueError:
        raise CantidadInvalidaError(valor) from None
    if n < 0 or (n == 0 and not permitir_cero) or (entero and n != int(n)):
        raise CantidadInvalidaError(valor)
    return int(n) if entero else n


def formato(n):
    """Escribe 450.0 como 450 y 0.5 como 0.5 al guardar."""
    return f"{n:g}"
