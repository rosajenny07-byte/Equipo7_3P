"""Pruebas unitarias del módulo P1 (inventario)."""
import pytest

from sistema.excepciones import (CantidadInvalidaError, DuplicadoError, MaterialInsuficienteError,
                                 MaterialNoEncontradoError)
from sistema.inventario import GestorInventario


def test_retiro_igual_a_la_existencia_deja_cero(inv):  # RN-INV-01, valor límite
    assert inv.retirar("MP-001", 450) == 0


def test_retiro_mayor_a_la_existencia_se_rechaza_sin_cambios(inv):  # RN-INV-01, límite + 1
    with pytest.raises(MaterialInsuficienteError):
        inv.retirar("MP-001", 451)
    assert inv.obtener("MP-001")["inventario_actual"] == 450


@pytest.mark.parametrize("cantidad", [0, -1, "abc", True])
def test_retiro_con_cantidad_invalida(inv, cantidad):  # RN-INV-01, partición de equivalencia
    with pytest.raises(CantidadInvalidaError):
        inv.retirar("MP-001", cantidad)


def test_material_inexistente(inv):
    with pytest.raises(MaterialNoEncontradoError):
        inv.retirar("MP-999", 1)


def test_bajo_minimo_detecta_la_pintura(inv):  # RN-INV-02
    assert [m["materia_prima"] for m in inv.bajo_minimo()] == ["MP-003"]


def test_existencia_igual_al_minimo_no_es_bajo_minimo(inv):  # RN-INV-02, valor límite
    inv.retirar("MP-004", 150)  # queda 150 = mínimo
    assert "MP-004" not in [m["materia_prima"] for m in inv.bajo_minimo()]


def test_descuento_en_lote_es_todo_o_nada(inv):  # RN-PRO-02
    antes = {m["materia_prima"]: m["inventario_actual"] for m in inv.listar()}
    with pytest.raises(MaterialInsuficienteError) as error:
        inv.descontar_lote({"MP-001": 100, "MP-003": 81})
    assert set(error.value.faltantes) == {"MP-003"}
    assert {m["materia_prima"]: m["inventario_actual"] for m in inv.listar()} == antes


def test_los_cambios_persisten_en_el_csv(inv, carpeta):
    inv.retirar("MP-002", 320)
    assert GestorInventario(carpeta / "inventario.csv").obtener("MP-002")["inventario_actual"] == 11680


def test_registrar_material_duplicado(inv):
    with pytest.raises(DuplicadoError):
        inv.registrar_material("MP-001", "Repetido", 1, 1, "kg")
