"""Pruebas unitarias del módulo P2 (pedidos y logística)."""
import pytest

from sistema.excepciones import (ClienteNoEncontradoError, DuplicadoError, RutaNoEncontradaError,
                                 TransicionInvalidaError)


def test_crear_pedido_valido(ped):
    p = ped.crear_pedido("PED-0200", "CLI-002", "RUT-02", "GAB-400", 4, "2026-11-25")
    assert p["estado"] == "REGISTRADO"


@pytest.mark.parametrize("cliente, ruta, error", [
    ("CLI-999", "RUT-01", ClienteNoEncontradoError),
    ("CLI-001", "RUT-99", RutaNoEncontradaError),
])
def test_llaves_foraneas_del_pedido(ped, cliente, ruta, error):  # RN-PED-01
    with pytest.raises(error):
        ped.crear_pedido("PED-0201", cliente, ruta, "GAB-400", 1, "2026-11-25")


def test_pedido_duplicado(ped):
    with pytest.raises(DuplicadoError):
        ped.crear_pedido("PED-0101", "CLI-001", "RUT-01", "GAB-400", 1, "2026-11-25")


def test_transiciones_validas_hasta_produccion(ped):  # RN-PED-02
    assert ped.cambiar_estado("PED-0102", "EN_PRODUCCION")["estado"] == "EN_PRODUCCION"


def test_cancelar_pedido_registrado(ped):  # RN-PED-02
    assert ped.cambiar_estado("PED-0103", "CANCELADO")["estado"] == "CANCELADO"


@pytest.mark.parametrize("nuevo", ["EN_RUTA", "ENTREGADO", "LISTO_PARA_ENVIO", "REGISTRADO", "INVENTADO"])
def test_transiciones_invalidas_desde_registrado(ped, nuevo):  # RN-PED-02, transición de estados
    with pytest.raises(TransicionInvalidaError):
        ped.cambiar_estado("PED-0101", nuevo)
    assert ped.obtener_pedido("PED-0101")["estado"] == "REGISTRADO"


def test_pedido_cancelado_no_puede_reactivarse(ped):
    ped.cambiar_estado("PED-0103", "CANCELADO")
    with pytest.raises(TransicionInvalidaError):
        ped.cambiar_estado("PED-0103", "EN_PRODUCCION")


def test_carga_por_lote_limpia_y_rechaza(ped, carpeta):  # RN-PED-03
    aceptados, rechazados = ped.cargar_lote(carpeta / "pedidos_lote.csv")
    assert aceptados == ["PED-0104", "PED-0105", "PED-0111"]
    assert [r[1] for r in rechazados] == ["PED-0106", "PED-0107", "PED-0108", "PED-0109",
                                          "PED-0104", "PED-0101", "PED-0110"]
    limpio = ped.obtener_pedido("PED-0105")  # venía con espacios y minúsculas
    assert (limpio["id_cliente"], limpio["id_ruta"], limpio["cantidad"]) == ("CLI-002", "RUT-02", 12)
