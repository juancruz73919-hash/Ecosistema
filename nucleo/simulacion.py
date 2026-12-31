import pygame

from nucleo.mundo import Mundo
from sistemas.sonido import Sonido
from visualizaciones.representador import Representador
from configuracion import ajustes


class Simulacion:
    def __init__(self):
        pygame.init()

        self.pantalla = pygame.display.set_mode(
            (ajustes.ANCHO_VENTANA, ajustes.ALTO_VENTANA), pygame.RESIZABLE
        )

        pygame.display.set_caption(ajustes.TITULO)

        self.reloj = pygame.time.Clock()

        self.representador = Representador(self.pantalla)
        self.camara = self.representador.camara

        self.sonido = Sonido()

        self.ejecutando = True
        self.pausado = False
        self.arrastre = None        # cuanto se ha movido el raton con el boton
        self.reiniciar()

    def reiniciar(self):
        self.mundo = Mundo(ajustes.ANCHO_MUNDO, ajustes.ALTO_MUNDO)
        self.mundo.poblar()
        self.representador.limpiar()

    def procesar_eventos(self):
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                self.ejecutando = False
            elif evento.type == pygame.VIDEORESIZE:
                self.pantalla = pygame.display.get_surface()
                self.representador.cambiar_pantalla(self.pantalla)
            elif evento.type == pygame.MOUSEWHEEL:
                self.camara.acercar(1.15 ** evento.y, pygame.mouse.get_pos())
            elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                self.arrastre = 0
            elif evento.type == pygame.MOUSEMOTION and self.arrastre is not None:
                self.arrastrar(evento.rel)
            elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 1:
                # Si casi no se movio, fue un clic y no un arrastre
                if self.arrastre is not None and self.arrastre < 6:
                    punto = self.camara.a_mundo(*evento.pos)
                    self.representador.seleccionar(
                        self.mundo.organismo_en(punto, 8 / self.camara.zoom))
                self.arrastre = None
            elif evento.type == pygame.KEYDOWN:
                self.pulsar_tecla(evento.key)

    def arrastrar(self, movimiento):
        self.arrastre += abs(movimiento[0]) + abs(movimiento[1])
        if self.arrastre >= 6:
            self.representador.siguiendo = False
            self.camara.mover(-movimiento[0], -movimiento[1])

    def pulsar_tecla(self, tecla):
        if tecla == pygame.K_SPACE:
            self.pausado = not self.pausado
        elif tecla == pygame.K_s:
            self.representador.ver_sentidos = not self.representador.ver_sentidos
        elif tecla == pygame.K_m:
            self.sonido.silencio = not self.sonido.silencio
        elif tecla in (pygame.K_0, pygame.K_KP0):
            self.representador.siguiendo = False
            self.camara.ver_todo()
        elif tecla == pygame.K_r:
            self.reiniciar()

    def mover_con_flechas(self, dt):
        teclas = pygame.key.get_pressed()
        dx = teclas[pygame.K_RIGHT] - teclas[pygame.K_LEFT]
        dy = teclas[pygame.K_DOWN] - teclas[pygame.K_UP]
        if dx or dy:
            self.representador.siguiendo = False
            self.camara.mover(dx * 700 * dt, dy * 700 * dt)

    def actualizar(self, dt):
        if not self.pausado:
            self.mundo.actualizar(dt)
            # Solo suena lo que se ve
            cercanos = [s for s in self.mundo.sucesos if self.camara.ve(s.organismo.posicion)]
            self.sonido.actualizar(cercanos, dt)

    def iniciar(self):
        dt = 0
        while self.ejecutando:
            self.procesar_eventos()
            self.mover_con_flechas(dt)
            self.actualizar(dt)

            self.representador.dibujar_mundo(self.mundo, 0 if self.pausado else dt)
            self.mundo.sucesos.clear()

            pygame.display.flip()
            # Segundos desde el cuadro anterior, con tope por si se congela
            dt = min(self.reloj.tick(ajustes.FPS) / 1000, 0.05)

        pygame.quit()
