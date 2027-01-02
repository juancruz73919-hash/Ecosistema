import random

from pygame import Vector2

from configuracion import ajustes


class Hongo:
    """Descompone los cuerpos: los convierte en nutrientes y brotan mas plantas.
    Sus hilos alcanzan los restos cercanos. Sin nada que comer, se seca."""

    especie = "hongo"

    def __init__(self, posicion):
        self.posicion = Vector2(posicion)
        self.energia = 0.5          # de 0 a 1
        self.edad = 0
        self.semilla = random.randrange(1_000_000)
        self.disponible = True
        self.comiendo = []          # restos a los que llegan sus hilos

    @property
    def radio(self):
        return (4 + 11 * self.energia) * min(1, 0.2 + self.edad / 4)

    def actualizar(self, dt, mundo):
        self.edad += dt
        alcance = ajustes.ALCANCE_DE_HONGO ** 2
        self.comiendo = [
            abono for abono in mundo.abonos
            if abono.posicion.distance_squared_to(self.posicion) < alcance][:5]
        for abono in self.comiendo:
            abono.descomponer(dt)
        if self.comiendo:
            self.energia = min(1, self.energia + 0.05 * dt * len(self.comiendo))
        else:
            self.energia -= dt / ajustes.SEGUNDOS_DE_HONGO
        if self.energia <= 0:
            self.disponible = False
        elif self.energia >= 1:
            self.energia = 0.55     # suelta una espora que cae cerca
            mundo.nacer_hongo(self.posicion + Vector2(
                random.uniform(50, 120), 0).rotate(random.uniform(0, 360)))
