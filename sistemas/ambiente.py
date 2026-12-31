"""El entorno: dia y noche, y las corrientes del agua."""

import math

from pygame import Vector2

from configuracion import ajustes


class Ambiente:
    def __init__(self, ancho, alto):
        self.ancho = ancho
        self.alto = alto
        self.tiempo = 0

    def actualizar(self, dt):
        self.tiempo += dt

    @property
    def hora(self):
        """De 0 a 1. Empieza de dia; la noche cae alrededor de 0.6."""
        return (self.tiempo / ajustes.SEGUNDOS_POR_DIA + 0.12) % 1

    @property
    def luz(self):
        """1 a pleno dia, 0 en plena noche, con amanecer y atardecer suaves."""
        altura = math.sin(self.hora * math.tau) * 1.6 + 0.4
        return max(0, min(1, altura / 2 + 0.5))

    def alcance_visual(self):
        return ajustes.VISTA_DE_NOCHE + (1 - ajustes.VISTA_DE_NOCHE) * self.luz

    def corriente(self, x, y):
        """Remolinos lentos que nunca cruzan los bordes de la ventana."""
        vx = vy = 0
        px, py = math.pi * x / self.ancho, math.pi * y / self.alto
        t = self.tiempo
        for columnas, filas, peso in (
            (1, 2, math.sin(t * 0.07)),
            (2, 1, math.cos(t * 0.05)),
            (3, 2, math.sin(t * 0.11 + 1)),
        ):
            vx += peso * filas * math.sin(columnas * px) * math.cos(filas * py)
            vy -= peso * columnas * math.cos(columnas * px) * math.sin(filas * py)
        return Vector2(vx, vy) * (ajustes.FUERZA_CORRIENTE / 2)
