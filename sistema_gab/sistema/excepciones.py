"""Excepciones propias del sistema. Cada una corresponde a una regla de negocio."""


class ErrorNegocio(Exception):
    """Base de todos los errores de reglas de negocio."""


class DatoInvalidoError(ErrorNegocio):
    """Un dato no cumple el formato o el rango esperado."""


class CantidadInvalidaError(DatoInvalidoError):
    """La cantidad no es un número positivo (RN-INV-01, RN-PRO-05)."""

    def __init__(self, cantidad):
        super().__init__(f"Cantidad inválida: {cantidad!r}; debe ser un número mayor que cero")
        self.cantidad = cantidad


class DuplicadoError(ErrorNegocio):
    """Ya existe un registro con ese identificador."""


class MaterialNoEncontradoError(ErrorNegocio):
    """La materia prima no existe en el inventario."""


class MaterialInsuficienteError(ErrorNegocio):
    """No alcanza al menos un material; no se descuenta ninguno (RN-PRO-02)."""

    def __init__(self, faltantes):
        self.faltantes = faltantes  # {materia_prima: (requerido, disponible)}
        detalle = ", ".join(f"{mp}: requiere {r:g}, hay {d:g}" for mp, (r, d) in faltantes.items())
        super().__init__(f"Material insuficiente ({detalle})")


class ProductoSinListaError(ErrorNegocio):
    """El producto no tiene lista de materiales."""


class ClienteNoEncontradoError(ErrorNegocio):
    """El cliente no existe (RN-PED-01)."""


class RutaNoEncontradaError(ErrorNegocio):
    """La ruta no existe (RN-PED-01)."""


class PedidoNoEncontradoError(ErrorNegocio):
    """El pedido no existe (RN-PRO-01)."""


class OrdenNoEncontradaError(ErrorNegocio):
    """La orden de producción no existe."""


class TransicionInvalidaError(ErrorNegocio):
    """El cambio de estado no está permitido (RN-PED-02, RN-ORD-01)."""

    def __init__(self, entidad, identificador, actual, nuevo):
        super().__init__(f"{entidad} {identificador}: no se permite pasar de {actual} a {nuevo}")
        self.actual, self.nuevo = actual, nuevo


class EnvioNoPermitidoError(ErrorNegocio):
    """El pedido no tiene una orden terminada que cubra su cantidad (RN-PRO-03)."""
