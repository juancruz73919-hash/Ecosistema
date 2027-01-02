import math
import random

from pygame import Vector2

from configuracion import ajustes


class Parasito:
    """Se engancha a una criatura y le roba energia hasta multiplicarse. Las que
    heredaron buenas defensas se lo arrancan, y las luminarias lo espantan."""

    especie = "parasito"

    def __init__(self, posicion):
        self.posicion = Vector2(posicion)
        self.huesped = None
        self.vida = 1
        self.edad = random.uniform(0, 10)
        self.fase = random.uniform(0, math.tau)
        self.comido = 0             # energia robada desde que se multiplico
        self.direccion = random.uniform(-math.pi, math.pi)
        self.espera = random.uniform(0, 0.5)
        self.disponible = True
        self.radio = 4

    def actualizar(self, dt, mundo):
        self.edad += dt
        if self.huesped and not self.huesped.disponible:
            self.soltarse()
        if self.huesped:
            self.chupar(dt, mundo)
        else:
            self.buscar(dt, mundo)

    def soltarse(self):
        if self.huesped:
            self.huesped.parasito = None
        self.huesped = None
        self.espera = 2

    def enganchar(self, criatura):
        self.huesped = criatura
        criatura.parasito = self
        criatura.anotar("Se le pegó un parásito")

    def chupar(self, dt, mundo):
        huesped = self.huesped
        angulo = self.fase + 0.4 * math.sin(self.edad * 2)
        borde = huesped.radio * 0.95
        self.posicion.update(huesped.posicion.x + math.cos(angulo) * borde,
                             huesped.posicion.y + math.sin(angulo) * borde)
        self.direccion = angulo + math.pi
        robado = ajustes.ROBO_DE_PARASITO * dt
        huesped.energia = max(0, huesped.energia - robado)
        self.comido += robado
        self.vida = 1
        if self.comido > ajustes.ROBO_PARA_MULTIPLICARSE:
            self.comido = 0
            mundo.nacer_parasito(self.posicion)
        if random.random() < (0.02 + 0.45 * huesped.defensas ** 2) * dt:
            huesped.anotar("Se arrancó el parásito")
            huesped.pulso = 0.6
            huesped.defensas = min(1, huesped.defensas + 0.05)
            self.soltarse()
            self.vida = 0.3

    def buscar(self, dt, mundo):
        self.vida -= dt / 30
        if self.vida <= 0:
            self.disponible = False
            return
        self.espera -= dt
        if self.espera <= 0:
            self.espera = 0.5
            self.direccion += random.uniform(-0.9, 0.9)
            libres = [o for o in mundo.mapa_criaturas.cerca(*self.posicion, 110)
                      if o.disponible and o.parasito is None and o.simbionte is None]
            if libres:
                cercana = min(libres, key=lambda o: o.posicion.distance_squared_to(self.posicion))
                hacia = cercana.posicion - self.posicion
                self.direccion = math.atan2(hacia.y, hacia.x)
                if hacia.length() < 30:
                    self.enganchar(cercana)
        self.posicion.x = max(10, min(mundo.ancho - 10,
                                      self.posicion.x + math.cos(self.direccion) * 62 * dt))
        self.posicion.y = max(10, min(mundo.alto - 10,
                                      self.posicion.y + math.sin(self.direccion) * 62 * dt))
