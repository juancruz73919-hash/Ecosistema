
import pygame

from nucleo.mundo import Mundo
from sistemas.sonido import Sonido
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

        self.representador = Representador(self.pantalla)

        self.sonido = Sonido()

        self.ejecutando = True
        self.pausado = False
        self.reiniciar()

    def reiniciar(self):
        self.mundo = Mundo(
            ajustes.ANCHO_VENTANA,
            ajustes.ALTO_VENTANA
        )
        self.mundo.poblar()
        self.representador.limpiar()

    def procesar_eventos(self):
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                self.ejecutando = False
            elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                self.representador.seleccionado = self.mundo.organismo_en(evento.pos)
            elif evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_SPACE:
                    self.pausado = not self.pausado
                elif evento.key == pygame.K_s:
                    self.representador.ver_sentidos = not self.representador.ver_sentidos
                elif evento.key == pygame.K_m:
                    self.sonido.silencio = not self.sonido.silencio
                elif evento.key == pygame.K_r:
                    self.reiniciar()

    def actualizar(self, dt):
        if not self.pausado:
            self.mundo.actualizar(dt)
            self.sonido.actualizar(self.mundo.sucesos, dt)

    def iniciar(self):
        dt = 0
        while self.ejecutando:
            self.procesar_eventos()
            self.actualizar(dt)

            self.representador.dibujar_mundo(self.mundo, 0 if self.pausado else dt)
            self.mundo.sucesos.clear()

            pygame.display.flip()
            # Segundos desde el cuadro anterior, con tope por si se congela
            dt = min(self.reloj.tick(ajustes.FPS) / 1000, 0.05)

        pygame.quit()
