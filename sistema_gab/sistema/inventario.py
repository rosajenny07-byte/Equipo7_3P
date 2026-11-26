"""Módulo P1: inventario de materia prima."""
from pathlib import Path

from .excepciones import DuplicadoError, MaterialInsuficienteError, MaterialNoEncontradoError
from .persistencia import escribir_csv, formato, leer_csv, numero_positivo

COLUMNAS = ["materia_prima", "descripcion", "inventario_actual", "stock_minimo", "unidad"]


class GestorInventario:
    def __init__(self, ruta):
        self.ruta = Path(ruta)
        self.materiales = {}
        for fila in leer_csv(self.ruta):
            fila["inventario_actual"] = float(fila["inventario_actual"])
            fila["stock_minimo"] = float(fila["stock_minimo"])
            self.materiales[fila["materia_prima"]] = fila

    # ---- consulta ----
    def obtener(self, mp):
        try:
            return self.materiales[mp]
        except KeyError:
            raise MaterialNoEncontradoError(f"No existe la materia prima {mp}") from None

    def listar(self):
        return list(self.materiales.values())

    def bajo_minimo(self):
        """RN-INV-02: materiales cuya existencia está por debajo del stock mínimo."""
        return [m for m in self.materiales.values() if m["inventario_actual"] < m["stock_minimo"]]

    # ---- altas y movimientos ----
    def registrar_material(self, mp, descripcion, inventario_actual, stock_minimo, unidad):
        if mp in self.materiales:
            raise DuplicadoError(f"La materia prima {mp} ya existe")
        self.materiales[mp] = {
            "materia_prima": mp, "descripcion": descripcion,
            "inventario_actual": numero_positivo(inventario_actual, permitir_cero=True),
            "stock_minimo": numero_positivo(stock_minimo, permitir_cero=True), "unidad": unidad,
        }
        self.guardar()

    def recibir(self, mp, cantidad):
        material = self.obtener(mp)
        material["inventario_actual"] += numero_positivo(cantidad)
        self.guardar()
        return material["inventario_actual"]

    def retirar(self, mp, cantidad):
        """RN-INV-01: un retiro no puede dejar la existencia en negativo."""
        self.descontar_lote({mp: cantidad})
        return self.obtener(mp)["inventario_actual"]

    def verificar(self, requerimientos):
        """Compara lo requerido con lo disponible, sin modificar nada."""
        detalle = []
        for mp, cantidad in requerimientos.items():
            m = self.obtener(mp)
            restante = m["inventario_actual"] - cantidad
            detalle.append({"materia_prima": mp, "descripcion": m["descripcion"], "unidad": m["unidad"],
                            "requerido": cantidad, "disponible": m["inventario_actual"], "restante": restante,
                            "stock_minimo": m["stock_minimo"], "alcanza": restante >= 0,
                            "sobre_minimo": restante >= m["stock_minimo"]})
        return detalle

    def descontar_lote(self, requerimientos):
        """RN-PRO-02: descuenta todos los materiales o ninguno."""
        requerimientos = {mp: numero_positivo(c) for mp, c in requerimientos.items()}
        detalle = self.verificar(requerimientos)
        faltantes = {d["materia_prima"]: (d["requerido"], d["disponible"])
                     for d in detalle if not d["alcanza"]}
        if faltantes:
            raise MaterialInsuficienteError(faltantes)
        for d in detalle:
            self.materiales[d["materia_prima"]]["inventario_actual"] = d["restante"]
        self.guardar()
        return detalle

    def guardar(self):
        filas = [{**m, "inventario_actual": formato(m["inventario_actual"]),
                  "stock_minimo": formato(m["stock_minimo"])} for m in self.materiales.values()]
        escribir_csv(self.ruta, filas, COLUMNAS)
