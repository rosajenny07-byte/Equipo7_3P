"""Corrida de punta a punta: pedido PED-0101 desde el inventario hasta la entrega.

Copia la carpeta datos/ a corrida/ para no modificar los datos originales.
Uso:  python demo.py
"""
import shutil
from datetime import datetime
from pathlib import Path

from sistema import cargar_sistema
from sistema.excepciones import ErrorNegocio

BASE = Path(__file__).parent
CORRIDA = BASE / "corrida"


def titulo(texto):
    print(f"\n=== {texto} ===")


def inventario_actual(inv):
    for m in inv.listar():
        marca = "  BAJO MÍNIMO" if m["inventario_actual"] < m["stock_minimo"] else ""
        print(f"   {m['materia_prima']}: {m['inventario_actual']:g} {m['unidad']} (mín. {m['stock_minimo']:g}){marca}")


def main():
    if CORRIDA.exists():
        shutil.rmtree(CORRIDA)
    shutil.copytree(BASE / "datos", CORRIDA)
    inv, ped, prod = cargar_sistema(CORRIDA)
    print(f"Corrida: {datetime.now():%Y-%m-%d %H:%M:%S}")

    p = ped.obtener_pedido("PED-0101")
    titulo(f"1. Verificación del pedido {p['id_pedido']} ({p['cantidad']} x {p['producto']})")
    r = prod.verificar_pedido(p["cantidad"], p["producto"])
    for d in r["detalle"]:
        print(f"   {d['materia_prima']}: requiere {d['requerido']:g}, hay {d['disponible']:g}, "
              f"quedan {d['restante']:g} (mín. {d['stock_minimo']:g})")
    print(f"   ¿Alcanza? {'SÍ' if r['alcanza'] else 'NO'} · ¿Respeta mínimos? {'SÍ' if r['cumple_stock_minimo'] else 'NO'}")
    print(f"   Un gabinete a la vez: {r['minutos_secuencial']:g} min · flujo continuo: {r['minutos_flujo_continuo']:g} min")
    print("   Inspección en:", ", ".join(e["estacion"] for e in r["inspecciones"]))

    titulo("2. Capacidad de la línea")
    c = prod.analisis_capacidad()
    print(f"   Tiempo de ciclo: {c['tiempo_ciclo']:g} min · cuello de botella: {c['cuello_botella']}")
    print(f"   Capacidad: {c['gabinetes_por_hora']:g} gabinetes/h · eficiencia de balanceo: {c['eficiencia_balanceo']:.1%}")
    for est, u in c["utilizacion"].items():
        print(f"   {est}: {u:.1%}")

    titulo("3. Orden para PED-0101: crear, liberar y terminar")
    orden = prod.crear_orden(p["producto"], p["cantidad"], p["id_pedido"])
    print(f"   {orden['id_orden']} creada para {orden['id_pedido']}")
    prod.liberar_orden(orden["id_orden"])
    print(f"   {orden['id_orden']} liberada; pedido PED-0101: {ped.obtener_pedido('PED-0101')['estado']}")
    inventario_actual(inv)
    prod.terminar_orden(orden["id_orden"])
    print(f"   {orden['id_orden']} terminada; pedido PED-0101: {ped.obtener_pedido('PED-0101')['estado']}")

    titulo("4. Entrega por Rutas del Bajío")
    ped.cambiar_estado("PED-0101", "EN_RUTA")
    ped.cambiar_estado("PED-0101", "ENTREGADO")
    p = ped.obtener_pedido("PED-0101")
    ruta = ped.rutas[p["id_ruta"]]
    print(f"   PED-0101 {p['estado']} por {p['id_ruta']} ({ruta['origen']} → {ruta['destino']})")

    titulo("5. Regla de todo o nada: orden de 76 gabinetes")
    orden2 = prod.crear_orden("GAB-400", 76)
    try:
        prod.liberar_orden(orden2["id_orden"])
    except ErrorNegocio as e:
        print(f"   Rechazada: {e}")
    print(f"   {orden2['id_orden']} sigue {orden2['estado']}; inventario sin cambios:")
    inventario_actual(inv)

    titulo("6. Transición indebida")
    try:
        ped.cambiar_estado("PED-0102", "EN_RUTA")
    except ErrorNegocio as e:
        print(f"   Rechazada: {e}")

    titulo("7. Carga por lote de pedidos_lote.csv")
    aceptados, rechazados = ped.cargar_lote(CORRIDA / "pedidos_lote.csv")
    print(f"   Aceptados ({len(aceptados)}): {', '.join(aceptados)}")
    print(f"   Rechazados ({len(rechazados)}):")
    for linea, idp, motivo in rechazados:
        print(f"   línea {linea} {idp or '(sin id)'}: {motivo}")

    titulo("8. Materiales bajo mínimo al final de la corrida")
    for m in inv.bajo_minimo():
        print(f"   {m['materia_prima']} {m['descripcion']}: {m['inventario_actual']:g} < {m['stock_minimo']:g}")


if __name__ == "__main__":
    main()
