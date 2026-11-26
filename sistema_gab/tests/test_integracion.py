"""Pruebas de integración: casos D01-D08 y flujo de punta a punta."""
import pytest

from sistema import cargar_sistema
from sistema.excepciones import (CantidadInvalidaError, EnvioNoPermitidoError, MaterialInsuficienteError,
                                 PedidoNoEncontradoError, TransicionInvalidaError)


def existencias(inv):
    return {m["materia_prima"]: m["inventario_actual"] for m in inv.listar()}


def test_d01_liberar_20_descuenta_la_lista_completa(inv, ped, prod):
    orden = prod.crear_orden("GAB-400", 20, "PED-0101")
    prod.liberar_orden(orden["id_orden"])
    assert existencias(inv) == {"MP-001": 330, "MP-002": 11680, "MP-003": 70, "MP-004": 240}
    assert ped.obtener_pedido("PED-0101")["estado"] == "EN_PRODUCCION"


def test_d02_liberar_76_no_descuenta_nada(inv, prod):
    antes = existencias(inv)
    orden = prod.crear_orden("GAB-400", 76)
    with pytest.raises(MaterialInsuficienteError) as error:
        prod.liberar_orden(orden["id_orden"])
    assert list(error.value.faltantes) == ["MP-001"]
    assert existencias(inv) == antes and orden["estado"] == "CREADA"


def test_d03_liberar_75_deja_la_lamina_en_cero(inv, prod):
    prod.liberar_orden(prod.crear_orden("GAB-400", 75)["id_orden"])
    assert existencias(inv)["MP-001"] == 0


def test_d04_dos_ordenes_de_40_solo_pasa_la_primera(inv, prod):
    prod.liberar_orden(prod.crear_orden("GAB-400", 40)["id_orden"])
    despues_primera = existencias(inv)
    segunda = prod.crear_orden("GAB-400", 40)
    with pytest.raises(MaterialInsuficienteError):
        prod.liberar_orden(segunda["id_orden"])
    assert despues_primera["MP-001"] == 210 and existencias(inv) == despues_primera


def test_d05_orden_vinculada_a_pedido_existente(prod):
    assert prod.crear_orden("GAB-400", 20, "PED-0101")["id_pedido"] == "PED-0101"


def test_d06_orden_con_pedido_inexistente(prod):
    with pytest.raises(PedidoNoEncontradoError):
        prod.crear_orden("GAB-400", 5, "PED-9999")
    assert prod.ordenes == {}


def test_d07_orden_para_inventario(prod):
    assert prod.crear_orden("GAB-400", 5)["id_pedido"] == ""


def test_d08_cantidad_negativa(inv, prod):
    antes = existencias(inv)
    with pytest.raises(CantidadInvalidaError):
        prod.crear_orden("GAB-400", -5)
    assert existencias(inv) == antes


def test_no_se_envia_sin_orden_terminada(ped, prod):  # RN-PRO-03
    ped.cambiar_estado("PED-0102", "EN_PRODUCCION")
    with pytest.raises(EnvioNoPermitidoError):
        ped.cambiar_estado("PED-0102", "LISTO_PARA_ENVIO")


def test_una_orden_no_se_libera_dos_veces(prod):  # RN-ORD-01
    orden = prod.crear_orden("GAB-400", 1)
    prod.liberar_orden(orden["id_orden"])
    with pytest.raises(TransicionInvalidaError):
        prod.liberar_orden(orden["id_orden"])


def test_no_se_termina_una_orden_sin_liberar(prod):  # RN-ORD-01
    orden = prod.crear_orden("GAB-400", 1)
    with pytest.raises(TransicionInvalidaError):
        prod.terminar_orden(orden["id_orden"])


def test_flujo_completo_ped_0101_y_persistencia(carpeta, ped, prod):  # sistema, de punta a punta
    orden = prod.crear_orden("GAB-400", 20, "PED-0101")
    prod.liberar_orden(orden["id_orden"])
    prod.terminar_orden(orden["id_orden"])
    ped.cambiar_estado("PED-0101", "EN_RUTA")
    ped.cambiar_estado("PED-0101", "ENTREGADO")
    inv2, ped2, prod2 = cargar_sistema(carpeta)  # se relee todo desde los CSV
    assert ped2.obtener_pedido("PED-0101")["estado"] == "ENTREGADO"
    assert prod2.obtener_orden(orden["id_orden"])["estado"] == "TERMINADA"
    assert inv2.obtener("MP-001")["inventario_actual"] == 330
