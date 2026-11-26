"""Módulo P3: estaciones, lista de materiales, órdenes de producción y capacidad."""
from pathlib import Path

from .excepciones import (DatoInvalidoError, OrdenNoEncontradaError, ProductoSinListaError,
                          TransicionInvalidaError)
from .persistencia import escribir_csv, leer_csv, numero_positivo

COLUMNAS_ORDEN = ["id_orden", "producto", "cantidad", "id_pedido", "estado"]

# RN-ORD-01: transiciones permitidas de la orden de producción
TRANSICIONES_ORDEN = {
    "CREADA": {"LIBERADA", "CANCELADA"},
    "LIBERADA": {"TERMINADA"},
    "TERMINADA": set(),
    "CANCELADA": set(),
}


class GestorProduccion:
    def __init__(self, carpeta, inventario, pedidos):
        self.carpeta = Path(carpeta)
        self.inventario, self.pedidos = inventario, pedidos
        self.estaciones = sorted(leer_csv(self.carpeta / "estaciones.csv"), key=lambda e: int(e["secuencia"]))
        for e in self.estaciones:
            e["tiempo_min_unidad"] = float(e["tiempo_min_unidad"])
        self.bom = leer_csv(self.carpeta / "lista_materiales.csv")
        self.ordenes = {}
        for o in leer_csv(self.carpeta / "ordenes.csv"):
            o["cantidad"] = int(o["cantidad"])
            self.ordenes[o["id_orden"]] = o
        pedidos.condicion_envio = self.pedido_terminado  # inyección: Pedidos no depende de Producción

    # ---- lista de materiales ----
    def requerimientos(self, producto, cantidad):
        filas = [r for r in self.bom if r["producto"] == producto]  # filtra por producto
        if not filas:
            raise ProductoSinListaError(f"El producto {producto} no tiene lista de materiales")
        return {r["materia_prima"]: float(r["cantidad_por_gabinete"]) * cantidad for r in filas}

    # ---- tiempos, calidad y capacidad ----
    def calcular_tiempos(self, cantidad):
        """RN-PRO-04 y RN-PRO-05: minutos un gabinete a la vez y en flujo continuo."""
        if cantidad == 0:
            return 0, 0
        cantidad = numero_positivo(cantidad, entero=True)
        tiempos = [e["tiempo_min_unidad"] for e in self.estaciones]
        return sum(tiempos) * cantidad, sum(tiempos) + (cantidad - 1) * max(tiempos)

    def puntos_inspeccion(self):
        """RN-CAL-01: estaciones donde se revisa la calidad."""
        return [e for e in self.estaciones if e["requiere_inspeccion"].strip().lower() in ("sí", "si")]

    def analisis_capacidad(self, tiempo_disponible_min=None, demanda=None):
        tiempos = {e["estacion"]: e["tiempo_min_unidad"] for e in self.estaciones}
        tc = max(tiempos.values())
        resultado = {
            "tiempo_ciclo": tc,
            "cuello_botella": max(tiempos, key=tiempos.get),
            "utilizacion": {k: t / tc for k, t in tiempos.items()},
            "eficiencia_balanceo": sum(tiempos.values()) / (len(tiempos) * tc),
            "gabinetes_por_hora": 60 / tc,
        }
        if tiempo_disponible_min and demanda:
            resultado["takt"] = tiempo_disponible_min / demanda
            resultado["capacidad_periodo"] = int(tiempo_disponible_min // tc)
        return resultado

    def verificar_pedido(self, cantidad, producto="GAB-400"):
        """Responde las tres preguntas del jefe de producción sin modificar nada."""
        secuencial, continuo = self.calcular_tiempos(cantidad)  # valida la cantidad primero
        detalle = self.inventario.verificar(self.requerimientos(producto, cantidad))
        return {"alcanza": all(d["alcanza"] for d in detalle),
                "cumple_stock_minimo": all(d["sobre_minimo"] for d in detalle), "detalle": detalle,
                "minutos_secuencial": secuencial, "minutos_flujo_continuo": continuo,
                "inspecciones": self.puntos_inspeccion()}

    # ---- órdenes de producción ----
    def obtener_orden(self, id_orden):
        try:
            return self.ordenes[id_orden]
        except KeyError:
            raise OrdenNoEncontradaError(f"No existe la orden {id_orden}") from None

    def crear_orden(self, producto, cantidad, id_pedido=None):
        cantidad = numero_positivo(cantidad, entero=True)
        self.requerimientos(producto, cantidad)  # valida que el producto tenga lista
        if id_pedido:  # RN-PRO-01: id_pedido existente o vacío
            pedido = self.pedidos.obtener_pedido(id_pedido)
            if pedido["producto"] != producto:
                raise DatoInvalidoError(f"El pedido {id_pedido} es de {pedido['producto']}, no de {producto}")
        id_orden = f"ORD-{len(self.ordenes) + 1:04d}"
        orden = {"id_orden": id_orden, "producto": producto, "cantidad": cantidad,
                 "id_pedido": id_pedido or "", "estado": "CREADA"}
        self.ordenes[id_orden] = orden
        self.guardar()
        return orden

    def _cambiar_estado(self, orden, nuevo):
        if nuevo not in TRANSICIONES_ORDEN[orden["estado"]]:
            raise TransicionInvalidaError("Orden", orden["id_orden"], orden["estado"], nuevo)
        orden["estado"] = nuevo

    def liberar_orden(self, id_orden):
        """RN-PRO-02: descuenta toda la lista de materiales o nada."""
        orden = self.obtener_orden(id_orden)
        if "LIBERADA" not in TRANSICIONES_ORDEN[orden["estado"]]:
            raise TransicionInvalidaError("Orden", id_orden, orden["estado"], "LIBERADA")
        self.inventario.descontar_lote(
            self.requerimientos(orden["producto"], orden["cantidad"]))
        self._cambiar_estado(orden, "LIBERADA")
        self.guardar()
        if orden["id_pedido"] and \
                self.pedidos.obtener_pedido(orden["id_pedido"])["estado"] == "REGISTRADO":
            self.pedidos.cambiar_estado(orden["id_pedido"], "EN_PRODUCCION")
        return orden

    def terminar_orden(self, id_orden):
        """RN-PRO-03: al terminar, el pedido vinculado queda listo para envío."""
        orden = self.obtener_orden(id_orden)
        self._cambiar_estado(orden, "TERMINADA")
        self.guardar()
        if orden["id_pedido"] and self.pedido_terminado(orden["id_pedido"]):
            self.pedidos.cambiar_estado(orden["id_pedido"], "LISTO_PARA_ENVIO")
        return orden

    def cancelar_orden(self, id_orden):
        orden = self.obtener_orden(id_orden)
        self._cambiar_estado(orden, "CANCELADA")
        self.guardar()
        return orden

    def pedido_terminado(self, id_pedido):
        """Verdadero si las órdenes terminadas del pedido cubren la cantidad pedida."""
        pedido = self.pedidos.obtener_pedido(id_pedido)
        hechos = sum(o["cantidad"] for o in self.ordenes.values()
                     if o["id_pedido"] == id_pedido and o["estado"] == "TERMINADA")
        return hechos >= pedido["cantidad"]

    def guardar(self):
        escribir_csv(self.carpeta / "ordenes.csv", list(self.ordenes.values()), COLUMNAS_ORDEN)

