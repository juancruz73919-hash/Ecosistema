import math
import random

from pygame import Vector2

from configuracion import ajustes


class Luminaria:
    """Una chispa viva que hace simbiosis con las criaturas. Ella les da luz para
    ver de noche y energia de dia; la criatura la protege. Sola, se apaga."""

    especie = "luminaria"

    def __init__(self, posicion):
        self.posicion = Vector2(posicion)
        self.anfitriona = None
        self.vida = 1               # de 0 a 1
        self.edad = random.uniform(0, 10)
        self.fase = random.uniform(0, math.tau)
        self.unida = 0              # segundos con su anfitriona
        self.direccion = random.uniform(-math.pi, math.pi)
        self.espera = random.uniform(0, 0.5)
        self.disponible = True
        self.radio = 4

    def actualizar(self, dt, mundo):
        self.edad += dt
        if self.anfitriona and not self.anfitriona.disponible:
            self.soltarse()
        if self.anfitriona:
            self.acompanar(dt, mundo)
        else:
            self.buscar(dt, mundo)

    def soltarse(self):
        if self.anfitriona:
            self.anfitriona.simbionte = None
        self.anfitriona = None
        self.unida = 0

    def acompanar(self, dt, mundo):
        """Gira a su alrededor. El vinculo alimenta a las dos."""
        anfitriona = self.anfitriona
        angulo = self.edad * 2.4 + self.fase
        distancia = anfitriona.radio * 1.7
        destino_x = anfitriona.posicion.x + math.cos(angulo) * distancia
        destino_y = anfitriona.posicion.y + math.sin(angulo) * distancia
        paso = min(1, 7 * dt)
        self.posicion.x += (destino_x - self.posicion.x) * paso
        self.posicion.y += (destino_y - self.posicion.y) * paso

        anfitriona.energia = min(
            ajustes.ENERGIA_MAXIMA,
            anfitriona.energia + ajustes.ENERGIA_DE_LUMINARIA * mundo.ambiente.luz * dt)
        self.vida = min(1, self.vida + 0.05 * dt)
        self.unida += dt
        if self.unida > ajustes.SEGUNDOS_PARA_MULTIPLICARSE:
            self.unida = 0
            mundo.nacer_luminaria(self.posicion)

    def buscar(self, dt, mundo):
        self.vida -= dt / 45
        if self.vida <= 0:
            self.disponible = False
            return
        self.espera -= dt
        if self.espera <= 0:
            self.espera = 0.5
            self.direccion += random.uniform(-0.8, 0.8)
            x, y = self.posicion
            libres = [
                o for o in mundo.mapa_criaturas.cerca(x, y, 130)
                if o.disponible and o.simbionte is None and o.parasito is None
            ]
            if libres:
                cercana = min(libres, key=lambda o: o.posicion.distance_squared_to(self.posicion))
                hacia = cercana.posicion - self.posicion
                self.direccion = math.atan2(hacia.y, hacia.x)
                if hacia.length() < 30:
                    self.anfitriona = cercana
                    cercana.simbionte = self
                    cercana.anotar("Se unió a una luminaria")
        self.posicion.x += math.cos(self.direccion) * 70 * dt
        self.posicion.y += math.sin(self.direccion) * 70 * dt
        if not (10 < self.posicion.x < mundo.ancho - 10
                and 10 < self.posicion.y < mundo.alto - 10):
            self.direccion += math.pi
            self.posicion.x = max(10, min(mundo.ancho - 10, self.posicion.x))
            self.posicion.y = max(10, min(mundo.alto - 10, self.posicion.y))
