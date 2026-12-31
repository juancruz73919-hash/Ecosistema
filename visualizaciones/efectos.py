"""Estelas, chispas y polvo."""

import math
import random

import pygame

from configuracion import ajustes
from visualizaciones.formas import color_de
from visualizaciones.luz import atenuar, color_de_tono, mezclar


class Estelas:
    """La luz que deja cada ser vivo. Es una sola capa que se apaga poco a poco,
    asi que cuesta lo mismo con diez que con mil."""

    def __init__(self, tamano):
        # A mitad de tamano: es mas rapido y al ampliarla queda difusa
        self.capa = pygame.Surface((tamano[0] // 2, tamano[1] // 2))
        self.anteriores = {}        # ser vivo -> su ultimo punto en el mundo
        self.vista = None
        self.resto = (0, 0)
        self.espera_resta = 0
        self.tintas = {}
        self.cuadro = 0

    def acomodar(self, camara):
        """Si la camara se mueve, la luz ya dibujada se mueve con el mundo."""
        vista = camara.x, camara.y, camara.zoom
        if self.vista and vista != self.vista:
            if camara.zoom != self.vista[2]:
                proporcion = camara.zoom / self.vista[2]
                ancho, alto = self.capa.get_size()
                # Recorta lo que se seguira viendo y lo ajusta al zoom nuevo
                dx = (camara.x - self.vista[0]) * self.vista[2] / 2
                dy = (camara.y - self.vista[1]) * self.vista[2] / 2
                nueva = pygame.transform.smoothscale(
                    self.capa, (max(1, int(ancho * proporcion)), max(1, int(alto * proporcion)))
                ) if proporcion < 2 else None
                self.capa.fill((0, 0, 0))
                if nueva:
                    self.capa.blit(nueva, (
                        ancho / 2 - (ancho / 2 + dx) * proporcion,
                        alto / 2 - (alto / 2 + dy) * proporcion))
                self.resto = (0, 0)
            else:
                dx = (self.vista[0] - camara.x) * camara.zoom / 2 + self.resto[0]
                dy = (self.vista[1] - camara.y) * camara.zoom / 2 + self.resto[1]
                entero = round(dx), round(dy)
                self.resto = dx - entero[0], dy - entero[1]
                if entero != (0, 0):
                    copia = self.capa.copy()
                    self.capa.fill((0, 0, 0))
                    self.capa.blit(copia, entero)
        self.vista = vista

    def actualizar(self, visibles, camara, dt):
        queda = int(255 * math.exp(-dt * 2.2 / ajustes.SEGUNDOS_DE_ESTELA))
        self.capa.fill((queda, queda, queda), special_flags=pygame.BLEND_RGB_MULT)
        # Multiplicar redondea y nunca llega a negro; restar lo termina
        self.espera_resta += dt
        if self.espera_resta >= 0.035:
            self.espera_resta = 0
            self.capa.fill((1, 1, 1), special_flags=pygame.BLEND_RGB_SUB)

        # Cada tanto se difumina: la estela se abre como humo de luz
        self.cuadro += 1
        if self.cuadro % 4 == 0 and camara.zoom > 0.6:
            ancho, alto = self.capa.get_size()
            chica = pygame.transform.smoothscale(self.capa, (ancho // 2, alto // 2))
            pygame.transform.smoothscale(chica, (ancho, alto), self.capa)

        ox, oy = camara.origen()
        z = camara.zoom / 2
        anteriores, nuevos = self.anteriores, {}
        linea = pygame.draw.line
        for organismo in visibles:
            x, y = organismo.posicion
            antes = anteriores.get(organismo)
            if antes is None:
                nuevos[organismo] = x, y
                continue
            ax, ay = antes
            # Espera a avanzar un poco: trazos mas largos y menos dibujo
            if abs(x - ax) + abs(y - ay) < 2:
                nuevos[organismo] = antes
                continue
            nuevos[organismo] = x, y
            desde = (ax - ox) * z, (ay - oy) * z
            hasta = (x - ox) * z, (y - oy) * z
            color = color_de(organismo)
            if color not in self.tintas:
                self.tintas[color] = atenuar(color, 0.42), mezclar(color, (255, 255, 255), 0.12)
            suave, viva = self.tintas[color]
            ancho = organismo.radio * z
            if ancho > 2:
                linea(self.capa, suave, desde, hasta, int(ancho))
                if ancho > 5:
                    pygame.draw.circle(self.capa, suave, hasta, ancho / 2)
            fino = max(1, int(ancho * 0.35))
            linea(self.capa, viva, desde, hasta, fino)
            if fino > 2:
                pygame.draw.circle(self.capa, viva, hasta, fino / 2)
        self.anteriores = nuevos


class Particulas:
    MAXIMO = 500

    def __init__(self):
        self.lista = []     # [x, y, vx, vy, edad, duracion, color]

    def soltar(self, posicion, color, cantidad, rapidez, duracion, radio=0):
        for _ in range(min(cantidad, self.MAXIMO - len(self.lista))):
            angulo = random.uniform(0, math.tau)
            fuerza = rapidez * random.uniform(0.2, 1)
            self.lista.append([
                posicion[0] + math.cos(angulo) * radio,
                posicion[1] + math.sin(angulo) * radio,
                math.cos(angulo) * fuerza, math.sin(angulo) * fuerza,
                0, duracion * random.uniform(0.6, 1.2), color,
            ])

    def actualizar(self, ambiente, dt):
        freno = math.exp(-1.6 * dt)
        for p in self.lista:
            ax, ay = ambiente.corriente(p[0], p[1])
            p[0] += (p[2] + ax) * dt
            p[1] += (p[3] + ay) * dt
            p[2] *= freno
            p[3] *= freno
            p[4] += dt
        self.lista = [p for p in self.lista if p[4] < p[5]]

    def dibujar(self, luz, camara):
        ox, oy = camara.origen()
        z = camara.zoom
        radio = max(2, min(7, round(5 * z)))
        for x, y, _, _, edad, duracion, color in self.lista:
            luz.brillar((x - ox) * z, (y - oy) * z, atenuar(color, 1 - edad / duracion),
                        radio, 1)


class Polvo:
    """Motas del fondo. Al moverse dejan ver por donde va la corriente, y al
    mover la camara se desplazan menos que lo demas: dan profundidad."""

    CANTIDAD = 170

    def __init__(self):
        self.motas = [
            [random.random() * 2000, random.random() * 2000, random.uniform(0, math.tau),
             random.uniform(0.3, 0.8)]
            for _ in range(self.CANTIDAD)
        ]

    def dibujar(self, luz, camara, ambiente, dt):
        ancho, alto = camara.tamano
        ox, oy = camara.origen()
        cerca = color_de_tono(0.95)
        color = mezclar(atenuar(cerca, 0.55), (40, 110, 130), ambiente.luz * 0.7)
        for mota in self.motas:
            lejania = mota[3]
            x = (mota[0] - ox * camara.zoom * lejania) % ancho
            y = (mota[1] - oy * camara.zoom * lejania) % alto
            ax, ay = ambiente.corriente(ox + x / camara.zoom, oy + y / camara.zoom)
            mota[0] += ax * dt * 1.5
            mota[1] += ay * dt * 1.5
            fuerza = lejania * (0.8 + 0.4 * math.sin(ambiente.tiempo * 0.8 + mota[2]))
            luz.brillar(x, y, atenuar(color, fuerza), 4, 1)
