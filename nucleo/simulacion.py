import math
import random

import pygame
from pygame import Vector2

from configuracion import ajustes
from entidades.depredador import Depredador
from entidades.organismo import Mando, Organismo
from entidades.superdepredador import Superdepredador
from nucleo.mundo import Mundo, Remolino
from sistemas import guardado
from sistemas.retos import RETOS
from sistemas.sonido import Sonido
from visualizaciones.interfaz import DESLIZADORES, PODERES
from visualizaciones.representador import Representador


class Simulacion:
    GIGANTES_A_MANO = 4         # tope al soltarlos con el raton
    PROHIBIDOS = {"criaturas", "depredador", "gigante", "disenada"}     # en los retos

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
        self.guiando = False
        self.espera_poder = 0
        self.reto = None
        self.mundo_propio = None    # el que espera mientras se juega un reto
        self.jugador = None         # el ser vivo que se esta manejando
        self.heredera = None        # la hija con la que se puede seguir
        self.reiniciar()

    def reiniciar(self):
        if self.reto:
            self.empezar_reto(type(self.reto))
            return
        mundo = Mundo(ajustes.ANCHO_MUNDO, ajustes.ALTO_MUNDO)
        mundo.poblar()
        self.poner_mundo(mundo)

    def poner_mundo(self, mundo):
        self.soltar_control()
        self.heredera = None
        self.mundo = mundo
        self.camara.ancho_mundo, self.camara.alto_mundo = mundo.ancho, mundo.alto
        self.camara.cambiar_tamano(self.camara.tamano)
        self.representador.limpiar()

    # --- Retos ---

    def empezar_reto(self, clase):
        if not self.reto:
            self.soltar_control()
            self.mundo_propio = self.mundo
        self.reto = None
        reto = clase()
        self.poner_mundo(reto.crear_mundo())
        self.reto = self.representador.reto = reto
        self.representador.alternar(None)
        self.panel.herramienta = "mirar"
        self.pausado = False
        self.camara.zoom = max(self.camara.zoom_minimo(), 0.75)
        self.camara.x, self.camara.y = reto.foco
        self.camara.limitar()
        if reto.protagonista:
            self.controlar(reto.protagonista)

    def salir_del_reto(self):
        self.reto = self.representador.reto = None
        self.poner_mundo(self.mundo_propio)
        self.mundo_propio = None
        self.representador.avisar("De vuelta en tu mundo")

    # --- Manejar un ser vivo ---

    def controlar(self, ser):
        self.soltar_control()
        self.jugador = ser
        self.heredera = None
        ser.mando = Mando()
        self.representador.seleccionar(ser)
        self.camara.zoom = max(self.camara.zoom, 1.25)
        self.camara.limitar()

    def soltar_control(self):
        if self.jugador:
            self.jugador.mando = None
        self.jugador = None

    def alternar_control(self):
        """Maneja al elegido; si no hay ninguno, al mas cercano al centro."""
        if self.jugador:
            self.soltar_control()
            return
        elegido = self.representador.seleccionado or self.heredera
        if not (elegido and elegido.disponible):
            centro = Vector2(self.camara.x, self.camara.y)
            seres = self.mundo.organismos + self.mundo.depredadores
            if not seres:
                self.representador.avisar("No queda nadie a quien controlar")
                return
            elegido = min(seres, key=lambda o: centro.distance_squared_to(o.posicion))
        self.controlar(elegido)

    def manejar(self):
        """Pasa a la criatura lo que piden el teclado y el raton."""
        ser = self.jugador
        if not ser:
            return
        if not ser.disponible:
            self.despedir(ser)
            return
        teclas, mando = pygame.key.get_pressed(), ser.mando
        mando.x = (teclas[pygame.K_RIGHT] or teclas[pygame.K_d]) - (
            teclas[pygame.K_LEFT] or teclas[pygame.K_a])
        mando.y = (teclas[pygame.K_DOWN] or teclas[pygame.K_s]) - (
            teclas[pygame.K_UP] or teclas[pygame.K_w])
        mando.correr = bool(teclas[pygame.K_LSHIFT] or teclas[pygame.K_RSHIFT])
        mando.esconderse = bool(teclas[pygame.K_x])
        if self.guiando:
            hacia = Vector2(self.camara.a_mundo(*pygame.mouse.get_pos())) - ser.posicion
            if hacia.length() > ser.radio:
                mando.x, mando.y = hacia.normalize()

    def despedir(self, ser):
        """Al morir cuenta su vida y ofrece seguir con una descendiente."""
        self.jugador = None
        ser.mando = None
        familia = [o for o in self.mundo.lista_de(ser)
                   if ser.id in self.mundo.genealogia.antepasados(o.id)]
        self.heredera = max(familia, key=lambda o: o.vida, default=None)
        texto = (f"Viviste {ser.edad:.0f} s, comiste {ser.comidas} veces y tuviste "
                 f"{ser.hijas} {'hija' if ser.hijas == 1 else 'hijas'}.")
        self.representador.avisar(
            texto + (" C: seguir con una descendiente" if self.heredera else ""), 420)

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
                if self.representador.editor.agarrado:
                    self.representador.editor.mover(evento.pos[0])
                elif self.panel.agarrado:
                    self.panel.agarrado.arrastrar(evento.pos[0])
                elif self.arrastre is not None:
                    self.arrastrar(evento.rel)
            elif evento.type == pygame.MOUSEBUTTONUP and evento.button in (1, 2, 3):
                self.soltar_raton(evento)
            elif evento.type == pygame.KEYDOWN:
                self.pulsar_tecla(evento.key)

    def pulsar_ventana(self, ventana, punto):
        respuesta = ventana.pulsar(punto) if hasattr(ventana, "pulsar") else None
        if respuesta == "soltar":
            self.representador.alternar(None)
            self.panel.herramienta = "disenada"
            self.representador.avisar("Haz clic en el mundo para soltar tu criatura")
        elif respuesta:
            self.empezar_reto(next(reto for reto in RETOS if reto.clave == respuesta))

    def pulsar_raton(self, evento):
        ventana = self.representador.ventana_en(evento.pos)
        if ventana:
            if evento.button == 1:
                self.pulsar_ventana(ventana, evento.pos)
        elif self.panel.contiene(evento.pos):
            if evento.button == 1:
                self.hacer(self.panel.pulsar(evento.pos))
        elif evento.button == 1 and self.panel.herramienta != "mirar":
            self.usando_poder = True
            self.espera_poder = 0.25
            self.usar_poder(self.camara.a_mundo(*evento.pos))
        elif evento.button == 1 and self.jugador:
            self.guiando = True     # nada hacia el raton
        else:
            self.arrastre = 0       # el boton derecho siempre mueve la vista

    def soltar_raton(self, evento):
        self.panel.agarrado = self.representador.editor.agarrado = None
        if evento.button == 1:
            self.usando_poder = self.guiando = False
            # Si casi no se movio, fue un clic y no un arrastre
            if self.arrastre is not None and self.arrastre < 6:
                punto = self.camara.a_mundo(*evento.pos)
                self.representador.seleccionar(
                    self.mundo.organismo_en(punto, 8 / self.camara.zoom))
        self.arrastre = None

    def arrastrar(self, movimiento):
        self.arrastre += abs(movimiento[0]) + abs(movimiento[1])
        if self.arrastre >= 6 and not self.jugador:
            self.representador.siguiendo = False
            self.camara.mover(-movimiento[0], -movimiento[1])

    def pulsar_tecla(self, tecla):
        if self.jugador and tecla in (
                pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d, pygame.K_x,
                pygame.K_q, pygame.K_f):
            if tecla == pygame.K_q:
                self.jugador.mando.llamar = True
            elif tecla == pygame.K_f:
                if self.representador.puede_dividirse(self.jugador):
                    self.jugador.mando.dividirse = True
                elif self.jugador.especie != "superdepredador":
                    self.representador.avisar(
                        "Te falta energía para dividirte" if self.jugador.energia
                        < ajustes.ENERGIA_PARA_DIVIDIRSE else "Todavía es muy pronto para dividirte")
        elif pygame.K_1 <= tecla <= pygame.K_9:
            self.panel.elegir(PODERES[tecla - pygame.K_1][0])
        elif tecla == pygame.K_ESCAPE:
            # Cierra de a una cosa: ventana, poder, y por ultimo el reto
            if any(v.abierta for v in self.representador.ventanas.values()):
                self.representador.alternar(None)
            elif self.panel.herramienta != "mirar":
                self.panel.herramienta = "mirar"
            elif self.reto:
                self.salir_del_reto()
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
                pygame.K_b: "seguir", pygame.K_h: "guia",
                pygame.K_e: "arbol", pygame.K_n: "editor", pygame.K_t: "retos",
                pygame.K_c: "controlar", pygame.K_F5: "guardar", pygame.K_F9: "abrir",
            }.get(tecla))

    def hacer(self, accion):
        """Lo que piden los botones del panel y las teclas."""
        if accion == "pausa":
            self.pausado = not self.pausado
        elif accion == "reiniciar":
            self.reiniciar()
        elif accion == "graficas":
            self.representador.graficas.abiertas = not self.representador.graficas.abiertas
        elif accion in self.representador.ventanas:
            self.representador.alternar(accion)
        elif accion == "controlar":
            self.alternar_control()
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
        self.soltar_control()
        self.representador.seleccionar(gigantes[cual % len(gigantes)])

    # --- Guardar y abrir ---

    def guardar(self):
        if self.reto:
            self.representador.avisar("Los retos no se guardan. Esc: volver a tu mundo")
            return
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
        self.reto = self.representador.reto = self.mundo_propio = None
        self.poner_mundo(mundo)
        self.representador.avisar("Mundo abierto")

    # --- Poderes ---

    def usar_poder(self, punto):
        mundo = self.mundo
        x = max(20, min(mundo.ancho - 20, punto[0]))
        y = max(20, min(mundo.alto - 20, punto[1]))
        lugar = Vector2(x, y)
        poder = self.panel.herramienta
        if self.reto and poder in self.PROHIBIDOS:
            self.representador.avisar("En un reto no puedes soltar seres vivos")
            return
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
        elif poder == "cristal":
            mundo.relieve.levantar(lugar)
        elif poder == "disenada":
            if not mundo.hay_lugar():
                self.representador.avisar("El mundo está lleno: sube el límite de seres")
                return
            cuantos = 5 if self.representador.editor.diseno.raza in Organismo.razas else 1
            for _ in range(cuantos):
                mundo.agregar(self.representador.editor.diseno.crear(
                    lugar + self.al_azar(30), mundo))
        else:
            mundo.eventos.provocar(mundo, poder, lugar)

    @staticmethod
    def al_azar(radio):
        return Vector2(radio * math.sqrt(random.random()), 0).rotate(random.uniform(0, 360))

    def repetir_poder(self, dt):
        """Con el boton apretado, plantas y criaturas salen como de un aerosol."""
        if not self.usando_poder or self.panel.herramienta not in (
                "plantas", "criaturas", "cristal"):
            return
        self.espera_poder -= dt
        raton = pygame.mouse.get_pos()
        if self.espera_poder <= 0 and not self.panel.contiene(raton):
            self.espera_poder = 0.05 if self.panel.herramienta == "cristal" else 0.12
            self.usar_poder(self.camara.a_mundo(*raton))

    def mover_con_flechas(self, dt):
        teclas = pygame.key.get_pressed()
        dx = teclas[pygame.K_RIGHT] - teclas[pygame.K_LEFT]
        dy = teclas[pygame.K_DOWN] - teclas[pygame.K_UP]
        if (dx or dy) and not self.jugador:
            self.representador.siguiendo = False
            self.camara.mover(dx * 700 * dt, dy * 700 * dt)

    def actualizar(self, dt):
        """Avanza el mundo. Si el tiempo va rapido, lo hace en varios pasos."""
        dt = 0 if self.pausado else dt * ajustes.VELOCIDAD_DEL_TIEMPO
        if dt > 0:
            pasos = math.ceil(dt / 0.051)
            for _ in range(pasos):
                self.mundo.actualizar(dt / pasos)
            if self.reto:
                antes = self.reto.resultado
                self.reto.actualizar(dt, self.mundo)
                if self.reto.resultado == "ganado" != antes:
                    self.representador.menu_retos.superados.add(self.reto.clave)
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
            self.manejar()
            avance = self.actualizar(dt)

            self.representador.dibujar_mundo(self.mundo, avance, self.pausado)
            self.mundo.sucesos.clear()

            pygame.display.flip()
            # Segundos desde el cuadro anterior, con tope por si se congela
            dt = min(self.reloj.tick(ajustes.FPS) / 1000, 0.05)

        pygame.quit()
