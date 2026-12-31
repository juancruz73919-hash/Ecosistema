import math
import random

import pygame
from pygame import Vector2

from configuracion import ajustes
from entidades.depredador import Depredador
from entidades.organismo import Organismo
from entidades.superdepredador import Superdepredador
from nucleo.mundo import Mundo, Remolino
from sistemas import guardado
from sistemas.sonido import Sonido
from visualizaciones.interfaz import DESLIZADORES, PODERES
from visualizaciones.representador import Representador


class Simulacion:
    GIGANTES_A_MANO = 4         # tope al soltarlos con el raton

    def __init__(self):
        pygame.init()

        self.pantalla = pygame.display.set_mode(
            (ajustes.ANCHO_VENTANA, ajustes.ALTO_VENTANA), pygame.RESIZABLE
        )

        pygame.display.set_caption(ajustes.TITULO)

        self.reloj = pygame.time.Clock()

        self.representador = Representador(self.pantalla)
        self.camara = self.representador.camara
        self.panel = self.representador.panel

        self.sonido = Sonido()

        self.ejecutando = True
        self.pausado = False
        self.arrastre = None        # cuanto se ha movido el raton con el boton
        self.usando_poder = False
        self.espera_poder = 0
        self.reiniciar()

    def reiniciar(self):
        mundo = Mundo(ajustes.ANCHO_MUNDO, ajustes.ALTO_MUNDO)
        mundo.poblar()
        self.poner_mundo(mundo)

    def poner_mundo(self, mundo):
        self.mundo = mundo
        self.camara.ancho_mundo, self.camara.alto_mundo = mundo.ancho, mundo.alto
        self.camara.cambiar_tamano(self.camara.tamano)
        self.representador.limpiar()

    # --- Raton y teclado ---

    def procesar_eventos(self):
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                self.ejecutando = False
            elif evento.type == pygame.VIDEORESIZE:
                self.pantalla = pygame.display.get_surface()
                self.representador.cambiar_pantalla(self.pantalla)
            elif evento.type == pygame.MOUSEWHEEL:
                self.camara.acercar(1.15 ** evento.y, pygame.mouse.get_pos())
            elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button in (1, 2, 3):
                self.pulsar_raton(evento)
            elif evento.type == pygame.MOUSEMOTION:
                if self.panel.agarrado:
                    self.panel.agarrado.arrastrar(evento.pos[0])
                elif self.arrastre is not None:
                    self.arrastrar(evento.rel)
            elif evento.type == pygame.MOUSEBUTTONUP and evento.button in (1, 2, 3):
                self.soltar_raton(evento)
            elif evento.type == pygame.KEYDOWN:
                self.pulsar_tecla(evento.key)

    def pulsar_raton(self, evento):
        if self.panel.contiene(evento.pos):
            if evento.button == 1:
                self.hacer(self.panel.pulsar(evento.pos))
        elif evento.button == 1 and self.panel.herramienta != "mirar":
            self.usando_poder = True
            self.espera_poder = 0.25
            self.usar_poder(self.camara.a_mundo(*evento.pos))
        else:
            self.arrastre = 0       # el boton derecho siempre mueve la vista

    def soltar_raton(self, evento):
        self.panel.agarrado = None
        if evento.button == 1:
            self.usando_poder = False
            # Si casi no se movio, fue un clic y no un arrastre
            if self.arrastre is not None and self.arrastre < 6:
                punto = self.camara.a_mundo(*evento.pos)
                self.representador.seleccionar(
                    self.mundo.organismo_en(punto, 8 / self.camara.zoom))
        self.arrastre = None

    def arrastrar(self, movimiento):
        self.arrastre += abs(movimiento[0]) + abs(movimiento[1])
        if self.arrastre >= 6:
            self.representador.siguiendo = False
            self.camara.mover(-movimiento[0], -movimiento[1])

    def pulsar_tecla(self, tecla):
        if pygame.K_1 <= tecla <= pygame.K_9:
            self.panel.elegir(PODERES[tecla - pygame.K_1][0])
        elif tecla == pygame.K_ESCAPE:
            self.panel.herramienta = "mirar"
        elif tecla == pygame.K_p:
            self.panel.abierto = not self.panel.abierto
        elif tecla == pygame.K_s:
            self.representador.ver_sentidos = not self.representador.ver_sentidos
        elif tecla == pygame.K_m:
            self.sonido.silencio = not self.sonido.silencio
        elif tecla in (pygame.K_0, pygame.K_KP0):
            self.representador.siguiendo = False
            self.camara.ver_todo()
        else:
            self.hacer({
                pygame.K_SPACE: "pausa", pygame.K_r: "reiniciar", pygame.K_g: "graficas",
                pygame.K_b: "seguir", pygame.K_h: "guia", pygame.K_F5: "guardar", pygame.K_F9: "abrir",
            }.get(tecla))

    def hacer(self, accion):
        """Lo que piden los botones del panel y las teclas."""
        if accion == "pausa":
            self.pausado = not self.pausado
        elif accion == "reiniciar":
            self.reiniciar()
        elif accion == "graficas":
            self.representador.graficas.abiertas = not self.representador.graficas.abiertas
        elif accion == "guia":
            self.representador.guia.abierta = not self.representador.guia.abierta
        elif accion == "seguir":
            self.seguir_gigante()
        elif accion == "guardar":
            self.guardar()
        elif accion == "abrir":
            self.abrir()

    def seguir_gigante(self):
        """Cada vez que se pide, pasa al siguiente superdepredador."""
        gigantes = self.mundo.gigantes
        if not gigantes:
            self.representador.avisar("Ahora no hay ningún superdepredador")
            return
        actual = self.representador.seleccionado
        cual = gigantes.index(actual) + 1 if actual in gigantes else 0
        self.representador.seleccionar(gigantes[cual % len(gigantes)])

    # --- Guardar y abrir ---

    def guardar(self):
        try:
            guardado.guardar(self.mundo, {d.ajuste: d.valor for d in DESLIZADORES})
            self.representador.avisar("Mundo guardado")
        except OSError as error:
            self.representador.avisar(f"No se pudo guardar: {error}")

    def abrir(self):
        try:
            mundo, controles = guardado.abrir()
        except FileNotFoundError:
            self.representador.avisar("Todavía no has guardado ningún mundo")
            return
        except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as error:
            self.representador.avisar(f"No se pudo abrir el mundo guardado: {error}")
            return
        for deslizador in DESLIZADORES:
            if deslizador.ajuste in controles:
                deslizador.poner(controles[deslizador.ajuste])
        self.poner_mundo(mundo)
        self.representador.avisar("Mundo abierto")

    # --- Poderes ---

    def usar_poder(self, punto):
        mundo = self.mundo
        x = max(20, min(mundo.ancho - 20, punto[0]))
        y = max(20, min(mundo.alto - 20, punto[1]))
        lugar = Vector2(x, y)
        poder = self.panel.herramienta
        if poder == "plantas":
            for _ in range(8):
                mundo.brotar_planta(lugar + self.al_azar(40), self.panel.variante)
        elif poder == "remolino":
            mundo.remolinos.append(Remolino(lugar))
        elif poder in ("criaturas", "depredador", "gigante"):
            especie, cuantos = {"criaturas": (Organismo, 5), "depredador": (Depredador, 1),
                                "gigante": (Superdepredador, 1)}[poder]
            if poder == "gigante" and len(mundo.gigantes) >= self.GIGANTES_A_MANO:
                self.representador.avisar("Ya hay demasiados superdepredadores")
                return
            for _ in range(cuantos):
                if not mundo.hay_lugar():
                    self.representador.avisar("El mundo está lleno: sube el límite de seres")
                    return
                mundo.agregar(especie(lugar + self.al_azar(30), raza=self.panel.variante))
        else:
            mundo.eventos.provocar(mundo, poder, lugar)

    @staticmethod
    def al_azar(radio):
        return Vector2(radio * math.sqrt(random.random()), 0).rotate(random.uniform(0, 360))

    def repetir_poder(self, dt):
        """Con el boton apretado, plantas y criaturas salen como de un aerosol."""
        if not self.usando_poder or self.panel.herramienta not in ("plantas", "criaturas"):
            return
        self.espera_poder -= dt
        raton = pygame.mouse.get_pos()
        if self.espera_poder <= 0 and not self.panel.contiene(raton):
            self.espera_poder = 0.12
            self.usar_poder(self.camara.a_mundo(*raton))

    def mover_con_flechas(self, dt):
        teclas = pygame.key.get_pressed()
        dx = teclas[pygame.K_RIGHT] - teclas[pygame.K_LEFT]
        dy = teclas[pygame.K_DOWN] - teclas[pygame.K_UP]
        if dx or dy:
            self.representador.siguiendo = False
            self.camara.mover(dx * 700 * dt, dy * 700 * dt)

    def actualizar(self, dt):
        """Avanza el mundo. Si el tiempo va rapido, lo hace en varios pasos."""
        dt = 0 if self.pausado else dt * ajustes.VELOCIDAD_DEL_TIEMPO
        if dt > 0:
            pasos = math.ceil(dt / 0.051)
            for _ in range(pasos):
                self.mundo.actualizar(dt / pasos)
            # Solo suena lo que se ve
            cercanos = [s for s in self.mundo.sucesos if self.camara.ve(s.origen.posicion)]
            self.sonido.actualizar(cercanos, dt)
        return dt

    def iniciar(self):
        dt = 0
        while self.ejecutando:
            self.procesar_eventos()
            self.mover_con_flechas(dt)
            self.repetir_poder(dt)
            avance = self.actualizar(dt)

            self.representador.dibujar_mundo(self.mundo, avance, self.pausado)
            self.mundo.sucesos.clear()

            pygame.display.flip()
            # Segundos desde el cuadro anterior, con tope por si se congela
            dt = min(self.reloj.tick(ajustes.FPS) / 1000, 0.05)

        pygame.quit()
