import pygame

from visualizaciones.representador import Representador
from configuracion import ajustes


class Mundo:
    def __init__(self, ancho, alto):
        self.ancho = ancho
        self.alto = alto
        self.organismos = []
        self.alimentos = []


class Simulacion:
    def __init__(self):
        pygame.init()

        self.pantalla = pygame.display.set_mode(
            (ajustes.ANCHO_VENTANA, ajustes.ALTO_VENTANA)
        )

        pygame.display.set_caption(ajustes.TITULO)

        self.reloj = pygame.time.Clock()

        self.mundo = Mundo(
            ajustes.ANCHO_VENTANA,
            ajustes.ALTO_VENTANA
        )

        self.representador = Representador(self.pantalla)

        self.ejecutando = True
