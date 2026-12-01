"""Maquina de estados de la mision del AMR (logica pura, sin ROS, para poder probarla).

Ciclo: IDLE -> A_ESTACION -> ACOPLAR -> ESPERAR_PIEZA -> A_DESTINO -> REGRESAR -> IDLE
Cualquier falla lleva a ERROR; desde ERROR solo 'reiniciar' vuelve a IDLE.
Cada transicion devuelve la accion que el nodo debe ejecutar.
"""
from enum import Enum, auto


class S(Enum):
    IDLE = auto()
    A_ESTACION = auto()
    ACOPLAR = auto()
    ESPERAR_PIEZA = auto()
    A_DESTINO = auto()
    REGRESAR = auto()
    ERROR = auto()


# (estado, evento) -> (estado nuevo, accion)
T = {
    (S.IDLE, "iniciar"): (S.A_ESTACION, "nav:estacion"),
    (S.A_ESTACION, "llegada"): (S.ACOPLAR, "dock:start"),
    (S.ACOPLAR, "acoplado"): (S.ESPERAR_PIEZA, "esperar:pieza"),
    (S.ESPERAR_PIEZA, "pieza_lista"): (S.A_DESTINO, "nav:destino"),
    (S.A_DESTINO, "llegada"): (S.REGRESAR, "nav:inicio"),
    (S.REGRESAR, "llegada"): (S.IDLE, "fin"),
}

FALLAS = {"fallo_nav", "fallo_dock", "timeout", "paro"}


class Mision:
    def __init__(self):
        self.estado = S.IDLE
        self.historial = [S.IDLE]
        self.reintentos = 0
        self.max_reintentos = 1

    def evento(self, ev: str) -> str:
        """Procesa un evento; devuelve la accion ('' si no hay)."""
        if ev == "paro":
            return self._ir(S.ERROR, "detener")
        if ev == "reiniciar":
            if self.estado is S.ERROR:
                self.reintentos = 0
                return self._ir(S.IDLE, "")
            return ""
        if ev in FALLAS:
            # un reintento de navegacion antes de rendirse
            if ev == "fallo_nav" and self.reintentos < self.max_reintentos:
                reintento = {S.A_ESTACION: "nav:estacion", S.A_DESTINO: "nav:destino",
                             S.REGRESAR: "nav:inicio"}.get(self.estado)
                if reintento:
                    self.reintentos += 1
                    return reintento
            return self._ir(S.ERROR, "detener")
        nxt = T.get((self.estado, ev))
        if nxt is None:
            return ""                      # evento fuera de contexto: se ignora
        self.reintentos = 0
        return self._ir(*nxt)

    def _ir(self, estado, accion):
        self.estado = estado
        self.historial.append(estado)
        return accion
