import math
import random

import pygame

from configuracion import ajustes
from visualizaciones.camara import Camara
from visualizaciones.efectos import Estelas, Particulas, Polvo
from visualizaciones.formas import CUADROS, Formas, color_de
from visualizaciones.luz import SUMAR, Luz, atenuar, color_de_tono, mezclar

BLANCO = (255, 255, 255)


class Representador:
    def __init__(self, pantalla):
        self.pantalla = pantalla
        self.fuente = pygame.font.Font(None, 20)
        self.luz = Luz(pantalla)
        self.formas = Formas()
        self.capa_sentidos = pygame.Surface(pantalla.get_size())
        self.camara = Camara(ajustes.ANCHO_MUNDO, ajustes.ALTO_MUNDO, pantalla.get_size())
        self.ver_sentidos = False
        self.limpiar()

    def limpiar(self):
        self.seleccionado = None
        self.siguiendo = False
        self.estelas = Estelas(self.pantalla.get_size())
        self.particulas = Particulas()
        self.polvo = Polvo()

    def cambiar_pantalla(self, pantalla):
        self.pantalla = pantalla
        self.luz.cambiar_pantalla(pantalla)
        self.capa_sentidos = pygame.Surface(pantalla.get_size())
        self.camara.cambiar_tamano(pantalla.get_size())
        self.estelas = Estelas(pantalla.get_size())

    def seleccionar(self, organismo):
        self.seleccionado = organismo
        self.siguiendo = organismo is not None

    # --- Escena ---

    def dibujar_mundo(self, mundo, dt=0):
        if self.seleccionado and not self.seleccionado.disponible:
            self.seleccionar(None)
        camara = self.camara
        if self.siguiendo:
            camara.seguir(self.seleccionado.posicion, dt)

        visibles = self.los_visibles(mundo.organismos + mundo.depredadores)
        self.estelas.acomodar(camara)
        if dt > 0:
            self.animar(mundo, visibles, dt)

        ambiente = mundo.ambiente
        fondo = mezclar(ajustes.COLOR_FONDO, ajustes.COLOR_DIA, ambiente.luz)
        self.pantalla.fill([int(canal) for canal in fondo])
        self.dibujar_borde()
        self.polvo.dibujar(self.luz, camara, ambiente, dt)
        self.dibujar_lazos(visibles)
        self.dibujar_plantas(mundo)
        for organismo in visibles:
            self.dibujar_organismo(organismo)
        self.particulas.dibujar(self.luz, camara)

        # De noche el neon resalta mas
        self.luz.resplandecer(
            ajustes.FUERZA_RESPLANDOR * (1.35 - 0.5 * ambiente.luz), self.estelas.capa)
        self.dibujar_sentidos(mundo, visibles)
        self.dibujar_textos(mundo)

    def los_visibles(self, objetos, margen=50):
        ox, oy = self.camara.origen()
        margen /= self.camara.zoom
        izquierda, arriba = ox - margen, oy - margen
        derecha = ox + self.camara.tamano[0] / self.camara.zoom + margen
        abajo = oy + self.camara.tamano[1] / self.camara.zoom + margen
        return [
            objeto for objeto in objetos
            if izquierda < objeto.posicion.x < derecha and arriba < objeto.posicion.y < abajo
        ]

    def animar(self, mundo, visibles, dt):
        self.estelas.actualizar(visibles, self.camara, dt)
        self.particulas.actualizar(mundo.ambiente, dt)
        for organismo in visibles:
            # Con miedo, hambre o prisa la figura gira mas rapido
            ritmo = 0.35 + 0.35 * organismo.impulso + 0.8 * organismo.miedo
            organismo.animacion = (organismo.animacion + ritmo * dt) % 1
        for _ in range(min(6, len(visibles) // 12)):
            organismo = random.choice(visibles)
            self.particulas.soltar(organismo.posicion, color_de(organismo), 1, 12, 1,
                                   organismo.radio * 0.8)

        for suceso in mundo.sucesos:
            organismo = suceso.organismo
            if not self.camara.ve(organismo.posicion):
                continue
            color = color_de(organismo)
            if suceso.tipo == "morir":
                # El cuerpo se deshace en particulas
                color = (color_de_tono(organismo.tono) if organismo.especie == "criatura"
                         else ajustes.COLOR_DEPREDADOR)
                self.particulas.soltar(organismo.posicion, color, 18, 16, 3.5, organismo.radio)
            elif suceso.tipo == "dividir":
                self.particulas.soltar(organismo.posicion, color, 8, 50, 1, 6)
            elif suceso.tipo == "cazar":
                presa = organismo.absorcion.alimento
                self.particulas.soltar(
                    presa.posicion, color_de_tono(presa.tono), 18, 80, 1.3, 6)

    def dibujar_borde(self):
        """El limite del mundo, por si la ventana muestra mas alla."""
        x, y = self.camara.a_pantalla(0, 0)
        zoom = self.camara.zoom
        pygame.draw.rect(self.pantalla, (0, 45, 60), (
            x, y, self.camara.ancho_mundo * zoom, self.camara.alto_mundo * zoom), 1)

    def dibujar_plantas(self, mundo):
        ox, oy = self.camara.origen()
        z = self.camara.zoom
        for abono in self.los_visibles(mundo.abonos):
            avance = 1 - abono.espera / ajustes.SEGUNDOS_PARA_ABONAR
            self.luz.brillar((abono.posicion.x - ox) * z, (abono.posicion.y - oy) * z,
                             atenuar(ajustes.COLOR_BROTE, 0.2 + 0.4 * avance),
                             int((12 + 20 * avance) * z))
        for planta in self.los_visibles(mundo.alimentos, 20):
            if planta.disponible:
                self.dibujar_planta(planta, (planta.posicion.x - ox) * z,
                                    (planta.posicion.y - oy) * z, planta.radio * z)

    def dibujar_planta(self, planta, x, y, radio, fuerza=1):
        madurez = round(planta.valor_energetico / planta.valor_maximo * 5)
        color = ajustes.COLOR_PLANTA if fuerza >= 1 else atenuar(
            ajustes.COLOR_PLANTA, max(1, round(fuerza * 4)) / 4)
        self.luz.poner(self.formas.imagen(
            "planta", planta.semilla % 5, madurez, radio, color), x, y)

    def dibujar_lazos(self, visibles):
        """Hilos de luz entre los que nadan en grupo: forman constelaciones."""
        ox, oy = self.camara.origen()
        z = self.camara.zoom
        ancho = 1 if z < 1 else 2
        for organismo in visibles:
            otro = organismo.pariente
            if otro and otro.disponible:
                pygame.draw.line(
                    self.pantalla, atenuar(color_de(organismo), 0.35),
                    ((organismo.posicion.x - ox) * z, (organismo.posicion.y - oy) * z),
                    ((otro.posicion.x - ox) * z, (otro.posicion.y - oy) * z), ancho)

    def dibujar_organismo(self, organismo):
        ox, oy = self.camara.origen()
        z = self.camara.zoom
        x = (organismo.posicion.x - ox) * z
        y = (organismo.posicion.y - oy) * z
        # Late al nadar y se hincha al comer
        radio = organismo.radio * z * (
            1 + 0.1 * math.sin(organismo.nado) + 0.35 * organismo.pulso)
        color = color_de(organismo)
        cuadro = int(organismo.animacion * CUADROS) % CUADROS

        if organismo.division is None:
            self.luz.poner(self.formas.imagen(
                organismo.forma, organismo.simetria, cuadro, radio, color), x, y)
        else:
            # Se desdobla: dos figuras iguales que se separan girando al reves
            avance = organismo.division
            radio *= 1 - 0.3 * avance
            angulo = organismo.direccion + math.pi / 2
            dx = math.cos(angulo) * organismo.radio * 0.9 * avance * z
            dy = math.sin(angulo) * organismo.radio * 0.9 * avance * z
            for lado, paso in ((1, cuadro), (-1, (CUADROS - cuadro) % CUADROS)):
                self.luz.poner(self.formas.imagen(
                    organismo.forma, organismo.simetria, paso, radio, color),
                    x + dx * lado, y + dy * lado)

        if organismo.absorcion:
            self.dibujar_absorcion(organismo, x, y, z)
        if organismo.alerta > 0:
            self.dibujar_alerta(organismo, x, y, z)

    def dibujar_absorcion(self, organismo, x, y, z):
        """El alimento se desliza al centro mientras se deshace."""
        absorcion = organismo.absorcion
        queda = 1 - absorcion.avance
        alimento = absorcion.alimento
        x += absorcion.desplazamiento.x * z
        y += absorcion.desplazamiento.y * z
        if alimento.especie == "planta":
            self.dibujar_planta(alimento, x, y, absorcion.radio * z * (0.4 + 0.6 * queda), queda)
        else:
            color = atenuar(color_de_tono(round(alimento.tono * 48) / 48),
                            max(1, round(queda * 4)) / 4)
            cuadro = int(absorcion.avance * 60) % CUADROS
            self.luz.poner(self.formas.imagen(
                alimento.forma, alimento.simetria, cuadro,
                absorcion.radio * z * (0.3 + 0.7 * queda), color), x, y)

    def dibujar_alerta(self, organismo, x, y, z):
        """Destello con el que una criatura avisa que hay peligro."""
        self.luz.brillar(x, y, atenuar(BLANCO, organismo.alerta * 0.6),
                         int(organismo.radio * 3 * z))
        radio = (organismo.radio + (1 - organismo.alerta) * 45) * z
        pygame.draw.circle(self.pantalla, atenuar(BLANCO, organismo.alerta * 0.5),
                           (x, y), radio, 1)

    # --- Sentidos ---

    def dibujar_sentidos(self, mundo, visibles):
        """Circulo = olfato. Cono = vista. Lineas = lo que esta detectando."""
        if self.seleccionado:
            elegidos = [self.seleccionado]
        elif self.ver_sentidos:
            # Con cientos seria una mancha: muestra los mas cercanos al centro
            centro = pygame.Vector2(self.camara.x, self.camara.y)
            elegidos = sorted(
                visibles, key=lambda o: centro.distance_squared_to(o.posicion))[:25]
        else:
            return

        capa = self.capa_sentidos
        capa.fill((0, 0, 0))
        zoom = self.camara.zoom
        for organismo in elegidos:
            fuerza = 1 if organismo is self.seleccionado else 0.5
            centro = pygame.Vector2(self.camara.a_pantalla(*organismo.posicion))
            vista = organismo.rango_visual * mundo.ambiente.alcance_visual() * zoom
            apertura = organismo.angulo_visual
            cono = [centro]
            for i in range(17):
                angulo = organismo.direccion - apertura / 2 + apertura * i / 16
                cono.append(centro + pygame.Vector2(math.cos(angulo), math.sin(angulo)) * vista)
            pygame.draw.polygon(capa, atenuar(ajustes.COLOR_VISTA, 0.13 * fuerza), cono)
            pygame.draw.aalines(capa, atenuar(ajustes.COLOR_VISTA, 0.4 * fuerza), True, cono)

            for i in range(48):
                angulo = i / 48 * math.tau
                punto = centro + pygame.Vector2(
                    math.cos(angulo), math.sin(angulo)) * organismo.rango_olfato * zoom
                pygame.draw.circle(capa, atenuar(ajustes.COLOR_PELIGRO, 0.8 * fuerza), punto, 1)

            if organismo is self.seleccionado:
                for lista, color in ((organismo.olidos, ajustes.COLOR_PELIGRO),
                                     (organismo.vistos, ajustes.COLOR_VISTA)):
                    for objeto in lista:
                        if objeto.disponible:
                            pygame.draw.aaline(capa, atenuar(color, 0.6), centro,
                                               self.camara.a_pantalla(*objeto.posicion))
        self.pantalla.blit(capa, (0, 0), special_flags=SUMAR)

    # --- Textos ---

    def escribir(self, texto, x, y, color=ajustes.COLOR_TEXTO):
        self.pantalla.blit(self.fuente.render(texto, True, color), (x, y))

    def dibujar_textos(self, mundo):
        ancho, alto = self.pantalla.get_size()
        # Franjas oscuras para que se lea sobre el brillo
        for y in (0, alto - 32):
            self.pantalla.fill((95, 95, 95), (0, y, ancho, 32),
                               special_flags=pygame.BLEND_RGB_MULT)
        self.escribir(
            f"Seres vivos: {mundo.seres_vivos()} / {ajustes.SERES_MAXIMOS}    "
            f"Criaturas: {len(mundo.organismos)}    Depredadores: {len(mundo.depredadores)}    "
            f"Plantas: {len(mundo.alimentos)}    Nacidos: {mundo.nacimientos}    "
            f"Muertos: {mundo.fallecidos}    Cazadas: {mundo.cazadas}", 12, 9)
        self.dibujar_reloj(mundo)
        self.escribir(
            "Rueda: zoom    Arrastrar o flechas: moverse    0: ver todo    "
            "Clic: seguir a un ser vivo    S: sentidos    M: sonido    "
            "Espacio: pausa    R: reiniciar", 12, alto - 22)

        organismo = self.seleccionado
        if not organismo:
            return
        self.pantalla.fill((80, 80, 80), (4, 36, 300, 150),
                           special_flags=pygame.BLEND_RGB_MULT)
        self.dibujar_barra("Vida", organismo.vida / ajustes.VIDA_MAXIMA,
                           ajustes.COLOR_PELIGRO, 44)
        self.dibujar_barra("Energía", organismo.energia / ajustes.ENERGIA_MAXIMA,
                           ajustes.COLOR_PLANTA, 64)
        self.dibujar_barra("Hambre", organismo.hambre, ajustes.COLOR_HAMBRE, 84)
        if organismo.especie == "depredador":
            self.dibujar_barra("Aliento", organismo.aliento, ajustes.COLOR_VISTA, 104)
        else:
            self.dibujar_barra("Miedo", organismo.miedo, BLANCO, 104)
        self.escribir(f"Olfato: {organismo.rango_olfato:.0f}    "
                      f"Vista: {organismo.rango_visual:.0f}    "
                      f"Generación: {organismo.generacion}", 12, 126)
        self.escribir(f"Forma: {organismo.forma} de {organismo.simetria}", 12, 146)
        self.escribir(f"Estado: {organismo.estado}", 12, 166)

    def dibujar_reloj(self, mundo):
        """Un sol que se apaga y se vuelve luna."""
        x, y = self.pantalla.get_width() - 22, 16
        claridad = mundo.ambiente.luz
        color = mezclar((120, 140, 255), (255, 200, 60), claridad)
        self.luz.brillar(x, y, color, 20)
        self.luz.volcar()
        pygame.draw.circle(self.pantalla, color, (x, y), 7)
        if claridad < 0.5:
            pygame.draw.circle(self.pantalla, (8, 10, 25), (x + 4, y - 2), 6)

    def dibujar_barra(self, nombre, fraccion, color, y):
        self.escribir(nombre, 12, y)
        pygame.draw.rect(self.pantalla, atenuar(color, 0.25), (72, y + 3, 100, 7))
        pygame.draw.rect(self.pantalla, color, (72, y + 3, 100 * fraccion, 7))
