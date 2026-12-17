
import pygame

from nucleo.mundo import Mundo
from visualizaciones.representador import Representador
from configuracion import ajustes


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

    def procesar_eventos(self):
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                self.ejecutando = False

    def actualizar(self):
        pass

    def iniciar(self):
        while self.ejecutando:
            self.procesar_eventos()
            self.actualizar()

            self.representador.dibujar_mundo(self.mundo)

            pygame.display.flip()
            self.reloj.tick(ajustes.FPS)

        pygame.quit()
