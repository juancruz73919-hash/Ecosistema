import random

from configuracion import ajustes, especies


class Alimento:
    """Una planta: crece hasta madurar y luego puede ser absorbida."""

    especie = "planta"
    camuflaje = disfraz = 0
    en_cueva = False
    senal = ""

    def __init__(self, posicion, tipo="racimo"):
        self.tipo = tipo
        valor_energetico = ajustes.ENERGIA_PLANTA * especies.PLANTAS[tipo].energia
        self.posicion = posicion
        self.valor_maximo = valor_energetico
        self.valor_energetico = valor_energetico * 0.25
        self.semilla = random.randrange(1_000_000)
        self.edad = 0
        self.disponible = True      # False cuando ya esta dentro de una celula

    @property
    def radio(self):
        return 3 + 6 * self.valor_energetico / self.valor_maximo

    def actualizar(self, dt, mundo):
        self.edad += dt
        self.valor_energetico = min(
            self.valor_maximo,
            self.valor_energetico + ajustes.CRECIMIENTO_PLANTA * mundo.fertilidad() * dt,
        )
        # Flota con la corriente
        vx, vy = mundo.ambiente.corriente(*self.posicion)
        x, y = self.posicion
        self.posicion.update(mundo.relieve.frenar(
            x, y, max(8, min(mundo.ancho - 8, x + vx * dt)),
            max(8, min(mundo.alto - 8, y + vy * dt))))
