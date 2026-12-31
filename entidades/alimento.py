import random

from configuracion import ajustes


class Alimento:
    """Una planta: crece hasta madurar y se encoge a medida que se la comen."""

    especie = "planta"

    def __init__(self, posicion, valor_energetico):
        self.posicion = posicion
        self.valor_maximo = valor_energetico
        self.valor_energetico = valor_energetico * 0.25
        self.semilla = random.randrange(1_000_000)
        self.edad = 0

    @property
    def radio(self):
        return 4 + 9 * self.valor_energetico / self.valor_maximo

    def actualizar(self, dt):
        self.edad += dt
        self.valor_energetico = min(
            self.valor_maximo,
            self.valor_energetico + ajustes.CRECIMIENTO_PLANTA * dt,
        )

    def consumir(self, cantidad):
        """Quita un mordisco y devuelve la energia que realmente dio."""
        mordisco = min(cantidad, self.valor_energetico)
        self.valor_energetico -= mordisco
        return mordisco

    def consumido(self):
        return self.valor_energetico <= 0
