"""Estelas, chispas y polvo: todo lo que flota y se deja llevar."""

import math
import random
from collections import deque

import pygame

from configuracion import ajustes
from visualizaciones.luz import atenuar, mezclar


class Estelas:
    """La luz que deja cada organismo. La corriente la arrastra y la curva."""

    PASO = 4        # pixeles entre un punto y el siguiente

    def __init__(self):
        self.rastros = {}       # organismo -> puntos [x, y, edad, color]

    def actualizar(self, mundo, color_de, dt):
        for organismo in mundo.organismos + mundo.depredadores:
            rastro = self.rastros.setdefault(organismo, deque())
            # Sale de la parte de atras del cuerpo
            atras = organismo.radio * 0.8
            x = organismo.posicion.x - math.cos(organismo.direccion) * atras
            y = organismo.posicion.y - math.sin(organismo.direccion) * atras
            if not rastro or math.hypot(x - rastro[-1][0], y - rastro[-1][1]) > self.PASO:
                rastro.append([x, y, 0, color_de(organismo)])

        for organismo, rastro in list(self.rastros.items()):
            for i, punto in enumerate(rastro):
                punto[2] += dt
                # Los puntos vecinos llevan casi la misma corriente
                if i % 5 == 0:
                    ax, ay = mundo.ambiente.corriente(punto[0], punto[1]) * dt
                punto[0] += ax
                punto[1] += ay
            while rastro and rastro[0][2] > ajustes.SEGUNDOS_DE_ESTELA:
                rastro.popleft()
            if not rastro:
                del self.rastros[organismo]

    def dibujar(self, luz, fondo):
        for organismo, rastro in self.rastros.items():
            anterior = None
            for i, (x, y, edad, color) in enumerate(rastro):
                fuerza = 1 - edad / ajustes.SEGUNDOS_DE_ESTELA
                if i % 2 == 0:
                    luz.brillar(x, y, atenuar(color, fuerza * 0.55),
                                4 + int(organismo.radio * fuerza))
                if anterior:
                    # La linea tapa lo que hay debajo: se le suma el fondo
                    brillo = atenuar(color, fuerza ** 1.5 * 0.8)
                    tinta = [min(255, a + b) for a, b in zip(brillo, fondo)]
                    pygame.draw.line(luz.pantalla, tinta,
                                     anterior, (x, y), 3 if fuerza > 0.6 else 2)
                anterior = (x, y)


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
            arrastre = ambiente.corriente(p[0], p[1])
            p[0] += (p[2] + arrastre.x) * dt
            p[1] += (p[3] + arrastre.y) * dt
            p[2] *= freno
            p[3] *= freno
            p[4] += dt
        self.lista = [p for p in self.lista if p[4] < p[5]]

    def dibujar(self, luz):
        for x, y, _, _, edad, duracion, color in self.lista:
            luz.brillar(x, y, atenuar(color, 1 - edad / duracion), 5, 1)


class Polvo:
    """Motas del fondo. Al moverse dejan ver por donde va la corriente."""

    def __init__(self, ancho, alto):
        self.ancho, self.alto = ancho, alto
        self.motas = [
            [random.uniform(0, ancho), random.uniform(0, alto), random.uniform(0, math.tau)]
            for _ in range(ancho * alto // 4000)
        ]

    def actualizar(self, ambiente, dt):
        for mota in self.motas:
            arrastre = ambiente.corriente(mota[0], mota[1]) * 1.5
            mota[0] = (mota[0] + arrastre.x * dt) % self.ancho
            mota[1] = (mota[1] + arrastre.y * dt) % self.alto

    def dibujar(self, luz, ambiente):
        color = mezclar(ajustes.COLOR_POLVO, (40, 110, 130), ambiente.luz * 0.7)
        for x, y, fase in self.motas:
            fuerza = 0.5 + 0.3 * math.sin(ambiente.tiempo * 0.8 + fase)
            luz.brillar(x, y, atenuar(color, fuerza), 4, 1)
