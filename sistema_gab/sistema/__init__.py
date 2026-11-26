"""Sistema integrado de Gabinetes Eléctricos del Bajío: inventario (P1), pedidos (P2) y producción (P3)."""
from pathlib import Path

from .inventario import GestorInventario
from .pedidos import GestorPedidos
from .produccion import GestorProduccion


def cargar_sistema(carpeta="datos"):
    carpeta = Path(carpeta)
    inventario = GestorInventario(carpeta / "inventario.csv")
    pedidos = GestorPedidos(carpeta)
    produccion = GestorProduccion(carpeta, inventario, pedidos)
    return inventario, pedidos, produccion
