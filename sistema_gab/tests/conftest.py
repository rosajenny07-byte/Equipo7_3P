import shutil
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from sistema import cargar_sistema  # noqa: E402


@pytest.fixture
def carpeta(tmp_path):
    """Copia de datos/ en una carpeta temporal: cada prueba parte del inventario original."""
    destino = tmp_path / "datos"
    shutil.copytree(RAIZ / "datos", destino)
    return destino


@pytest.fixture
def sistema(carpeta):
    return cargar_sistema(carpeta)


@pytest.fixture
def inv(sistema):
    return sistema[0]


@pytest.fixture
def ped(sistema):
    return sistema[1]


@pytest.fixture
def prod(sistema):
    return sistema[2]
