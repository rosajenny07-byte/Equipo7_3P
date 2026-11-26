"""Pruebas del módulo P3 (producción y calidad)."""
import csv
from pathlib import Path

import pytest

from sistema import cargar_sistema
from sistema.excepciones import CantidadInvalidaError

CASOS = list(csv.DictReader(open(Path(__file__).resolve().parents[1] / "datos" / "casos_prueba.csv",
                                 encoding="utf-8")))


@pytest.mark.parametrize("caso", CASOS, ids=[c["caso"] for c in CASOS])
def test_casos_del_jefe_de_produccion(prod, caso):  # T01-T08 del cuaderno del P3
    r = prod.verificar_pedido(int(caso["cantidad_gabinetes"]))
    assert ("Sí" if r["alcanza"] else "No") == caso["alcanza_material"]
    assert ("Sí" if r["cumple_stock_minimo"] else "No") == caso["cumple_stock_minimo"]
    assert r["minutos_secuencial"] == int(caso["minutos_secuencial"])
    assert r["minutos_flujo_continuo"] == int(caso["minutos_flujo_continuo"])
    assert len(r["inspecciones"]) == int(caso["puntos_inspeccion"])


def test_cantidad_negativa_se_rechaza(prod):  # RN-PRO-05
    with pytest.raises(CantidadInvalidaError):
        prod.verificar_pedido(-5)


def test_analisis_de_capacidad(prod):
    c = prod.analisis_capacidad()
    assert (c["tiempo_ciclo"], c["cuello_botella"], c["gabinetes_por_hora"]) == (12, "EST-03", 5)
    assert c["eficiencia_balanceo"] == pytest.approx(50 / 72)


def test_segunda_soldadora_mueve_el_cuello_a_pintura(prod):
    next(e for e in prod.estaciones if e["estacion"] == "EST-03")["tiempo_min_unidad"] = 6
    c = prod.analisis_capacidad()
    assert (c["tiempo_ciclo"], c["cuello_botella"], c["gabinetes_por_hora"]) == (10, "EST-04", 6)


def test_takt_time_con_demanda(prod):
    c = prod.analisis_capacidad(tiempo_disponible_min=480, demanda=30)
    assert c["takt"] == 16 and c["capacidad_periodo"] == 40


def test_tiempo_de_estacion_con_decimales(carpeta):
    ruta = carpeta / "estaciones.csv"
    ruta.write_text(ruta.read_text(encoding="utf-8").replace(",9,No", ",9.5,No"), encoding="utf-8")
    _, _, prod = cargar_sistema(carpeta)
    assert prod.calcular_tiempos(1) == (50.5, 50.5)


def test_lista_de_materiales_se_filtra_por_producto(carpeta):
    with open(carpeta / "lista_materiales.csv", "a", encoding="utf-8") as f:
        f.write("GAB-600,MP-001,Lámina de acero calibre 20,9,kg\n")
    _, _, prod = cargar_sistema(carpeta)
    assert prod.requerimientos("GAB-400", 1)["MP-001"] == 6


@pytest.mark.parametrize("cantidad, alcanza", [(160, True), (161, False)])
def test_limite_exacto_de_pintura(carpeta, cantidad, alcanza):  # valor límite aislado
    ruta = carpeta / "inventario.csv"
    ruta.write_text(ruta.read_text(encoding="utf-8").replace("MP-001,Lámina de acero calibre 20,450",
                                                             "MP-001,Lámina de acero calibre 20,5000")
                    .replace(",300,150,", ",3000,150,"), encoding="utf-8")
    _, _, prod = cargar_sistema(carpeta)
    assert prod.verificar_pedido(cantidad)["alcanza"] is alcanza
