"""El entorno: dia y noche, y las corrientes del agua."""

import math

from configuracion import ajustes


class Ambiente:
    COLUMNAS, FILAS = 40, 24

    def __init__(self, ancho, alto):
        self.ancho = ancho
        self.alto = alto
        self.tiempo = 0
        self.espera = 1
        self.calcular_corrientes()

    def actualizar(self, dt):
        self.tiempo += dt
        self.espera -= dt
        if self.espera <= 0:
            self.espera = 1
            self.calcular_corrientes()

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
        """Velocidad del agua en un punto."""
        columna = min(self.COLUMNAS - 1, max(0, int(x / self.ancho * self.COLUMNAS)))
        fila = min(self.FILAS - 1, max(0, int(y / self.alto * self.FILAS)))
        return self.tabla[fila][columna]

    def calcular_corrientes(self):
        """Remolinos lentos que nunca cruzan los bordes del mundo. Cambian tan
        despacio que basta con calcularlos una vez por segundo."""
        t = self.tiempo
        remolinos = (
            (3, 2, math.sin(t * 0.07)),
            (4, 3, math.cos(t * 0.05)),
            (6, 3, math.sin(t * 0.11 + 1)),
        )
        self.tabla = []
        for fila in range(self.FILAS):
            self.tabla.append([])
            for columna in range(self.COLUMNAS):
                px = math.pi * (columna + 0.5) / self.COLUMNAS
                py = math.pi * (fila + 0.5) / self.FILAS
                vx = vy = 0
                for a, b, peso in remolinos:
                    vx += peso * b * math.sin(a * px) * math.cos(b * py)
                    vy -= peso * a * math.cos(a * px) * math.sin(b * py)
                self.tabla[fila].append(
                    (vx * ajustes.FUERZA_CORRIENTE / 4, vy * ajustes.FUERZA_CORRIENTE / 4))
