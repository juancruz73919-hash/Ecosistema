"""El entorno: dia y noche, estaciones y corrientes del agua."""

import math

from configuracion import ajustes


# Nombre, cuanta comida crece y color de las plantas
ESTACIONES = (
    ("Primavera", 1.35, (110, 255, 60)),
    ("Verano", 1.05, (150, 255, 20)),
    ("Otoño", 0.8, (255, 170, 0)),
    ("Invierno", 0.5, (150, 235, 190)),
)


class Ambiente:
    COLUMNAS, FILAS = 40, 24

    def __init__(self, ancho, alto):
        self.ancho = ancho
        self.alto = alto
        self.tiempo = 0
        self.dias = 0.12            # empieza de manana
        self.estaciones = 0
        self.espera = 1
        self.calcular_corrientes()

    def actualizar(self, dt):
        self.tiempo += dt
        self.dias += dt / ajustes.SEGUNDOS_POR_DIA
        self.estaciones += dt / ajustes.SEGUNDOS_POR_ESTACION
        self.espera -= dt
        if self.espera <= 0:
            self.espera = 1
            self.calcular_corrientes()

    @property
    def hora(self):
        """De 0 a 1. Empieza de dia; la noche cae alrededor de 0.6."""
        return self.dias % 1

    @property
    def luz(self):
        """1 a pleno dia, 0 en plena noche, con amanecer y atardecer suaves."""
        altura = math.sin(self.hora * math.tau) * 1.6 + 0.4
        return max(0, min(1, altura / 2 + 0.5))

    @property
    def estacion(self):
        return ESTACIONES[int(self.estaciones) % 4][0]

    def _entre_estaciones(self):
        """La estacion actual, la siguiente y cuanto falta para el cambio."""
        actual = int(self.estaciones)
        avance = max(0, (self.estaciones - actual - 0.75) * 4)
        return ESTACIONES[actual % 4], ESTACIONES[(actual + 1) % 4], avance

    def abundancia(self):
        actual, siguiente, avance = self._entre_estaciones()
        return actual[1] + (siguiente[1] - actual[1]) * avance

    def color_de_plantas(self):
        actual, siguiente, avance = self._entre_estaciones()
        avance = round(avance * 5) / 5      # pocos tonos, para reutilizar imagenes
        return tuple(int(a + (b - a) * avance) for a, b in zip(actual[2], siguiente[2]))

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
