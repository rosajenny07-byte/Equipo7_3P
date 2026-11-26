"""Módulo P2: clientes, rutas y pedidos de Rutas del Bajío."""
from pathlib import Path

from .excepciones import (ClienteNoEncontradoError, DatoInvalidoError, DuplicadoError, EnvioNoPermitidoError,
                          PedidoNoEncontradoError, RutaNoEncontradaError, TransicionInvalidaError)
from .persistencia import escribir_csv, leer_csv, numero_positivo

COLUMNAS = ["id_pedido", "id_cliente", "id_ruta", "producto", "cantidad", "fecha_pedido", "estado"]

# RN-PED-02: transiciones permitidas del ciclo de vida del pedido
TRANSICIONES = {
    "REGISTRADO": {"EN_PRODUCCION", "CANCELADO"},
    "EN_PRODUCCION": {"LISTO_PARA_ENVIO"},
    "LISTO_PARA_ENVIO": {"EN_RUTA"},
    "EN_RUTA": {"ENTREGADO"},
    "ENTREGADO": set(),
    "CANCELADO": set(),
}


class GestorPedidos:
    def __init__(self, carpeta):
        self.carpeta = Path(carpeta)
        self.clientes = {c["id_cliente"]: c for c in leer_csv(self.carpeta / "clientes.csv")}
        self.rutas = {r["id_ruta"]: r for r in leer_csv(self.carpeta / "rutas.csv")}
        self.pedidos = {}
        for p in leer_csv(self.carpeta / "pedidos.csv"):
            p["cantidad"] = int(p["cantidad"])
            self.pedidos[p["id_pedido"]] = p
        # Producción registra aquí su condición para habilitar el envío (RN-PRO-03).
        # Así Pedidos no importa ni conoce al módulo de Producción.
        self.condicion_envio = None

    # ---- consulta ----
    def obtener_pedido(self, id_pedido):
        try:
            return self.pedidos[id_pedido]
        except KeyError:
            raise PedidoNoEncontradoError(f"No existe el pedido {id_pedido}") from None

    def listar(self, estado=None):
        return [p for p in self.pedidos.values() if estado is None or p["estado"] == estado]

    # ---- alta ----
    def crear_pedido(self, id_pedido, id_cliente, id_ruta, producto, cantidad, fecha_pedido, guardar=True):
        if not all([id_pedido, id_cliente, id_ruta, producto, fecha_pedido]):
            raise DatoInvalidoError("Faltan campos obligatorios")
        if id_pedido in self.pedidos:
            raise DuplicadoError(f"El pedido {id_pedido} ya existe")
        if id_cliente not in self.clientes:  # RN-PED-01
            raise ClienteNoEncontradoError(f"No existe el cliente {id_cliente}")
        if id_ruta not in self.rutas:  # RN-PED-01
            raise RutaNoEncontradaError(f"No existe la ruta {id_ruta}")
        pedido = {"id_pedido": id_pedido, "id_cliente": id_cliente, "id_ruta": id_ruta, "producto": producto,
                  "cantidad": numero_positivo(cantidad, entero=True), "fecha_pedido": fecha_pedido,
                  "estado": "REGISTRADO"}
        self.pedidos[id_pedido] = pedido
        if guardar:
            self.guardar()
        return pedido

    # ---- ciclo de vida ----
    def cambiar_estado(self, id_pedido, nuevo):
        pedido = self.obtener_pedido(id_pedido)
        if nuevo not in TRANSICIONES.get(pedido["estado"], set()):  # RN-PED-02
            raise TransicionInvalidaError("Pedido", id_pedido, pedido["estado"], nuevo)
        if nuevo == "LISTO_PARA_ENVIO" and self.condicion_envio \
                and not self.condicion_envio(id_pedido):  # RN-PRO-03
            raise EnvioNoPermitidoError(f"El pedido {id_pedido} no tiene una orden terminada")
        pedido["estado"] = nuevo
        self.guardar()
        return pedido

    # ---- carga por lote con limpieza (RN-PED-03) ----
    def cargar_lote(self, ruta_csv):
        aceptados, rechazados = [], []
        for linea, fila in enumerate(leer_csv(ruta_csv), start=2):
            limpio = {k.strip(): (v or "").strip() for k, v in fila.items()}
            for campo in ("id_pedido", "id_cliente", "id_ruta", "producto"):
                limpio[campo] = limpio.get(campo, "").upper()
            try:
                p = self.crear_pedido(limpio["id_pedido"], limpio["id_cliente"],
                                      limpio["id_ruta"], limpio["producto"],
                                      limpio.get("cantidad", ""),
                                      limpio.get("fecha_pedido", ""), guardar=False)
                aceptados.append(p["id_pedido"])
            except (DatoInvalidoError, DuplicadoError, ClienteNoEncontradoError,
                    RutaNoEncontradaError) as e:
                rechazados.append((linea, limpio.get("id_pedido", ""), str(e)))
        if aceptados:
            self.guardar()
        return aceptados, rechazados

    def guardar(self):
        escribir_csv(self.carpeta / "pedidos.csv", list(self.pedidos.values()), COLUMNAS)
