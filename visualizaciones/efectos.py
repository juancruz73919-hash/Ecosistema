"""Estelas, chispas y polvo: todo lo que flota y se deja llevar."""

import math
import random
from collections import deque

import pygame

from configuracion import ajustes
from visualizaciones.luz import atenuar, color_de_tono, mezclar


class Estelas:
    """La luz que deja cada organismo. La corriente la arrastra y la curva."""

    PASO = 6        # pixeles entre un punto y el siguiente

    def __init__(self, tamano):
        # A mitad de tamano: es mas rapido y al ampliarla queda difusa
        self.capa = pygame.Surface((tamano[0] // 2, tamano[1] // 2))
        self.tamano = tamano
        self.imagen = None
        self.hilos = []
        self.cuadro = 0
        self.rastros = {}       # organismo -> puntos [x, y, edad, color]

    def actualizar(self, mundo, color_de, dt):
        self.cuadro += 1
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

    def dibujar(self, luz):
        """Se repinta un cuadro si y otro no; la capa se mueve muy poco."""
        if self.imagen is None or self.cuadro % 2 == 0:
            self.pintar()
        luz.pantalla.blit(self.imagen, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        for x, y, color in self.hilos:
            luz.brillar(x, y, color, 4, 1)

    def pintar(self):
        """Una cinta de luz que se afina, con dos hilos trenzados encima."""
        self.capa.fill((0, 0, 0))
        self.hilos = hilos = []
        for organismo, rastro in self.rastros.items():
            if len(rastro) < 3:
                continue
            puntos = list(rastro)
            cazador = organismo.especie == "depredador"
            lejano = (150, 0, 255) if cazador else color_de_tono((organismo.tono + 0.16) % 1)
            hacia_atras = len(puntos) - 1

            # Bordes de la cinta, perpendiculares al recorrido
            franjas = []
            for i, (x, y, edad, color) in enumerate(puntos):
                ax, ay = puntos[max(0, i - 1)][:2]
                bx, by = puntos[min(hacia_atras, i + 1)][:2]
                largo = math.hypot(bx - ax, by - ay) or 1
                fuerza = max(0, 1 - edad / ajustes.SEGUNDOS_DE_ESTELA)
                ancho = organismo.radio * 0.8 * fuerza ** 0.7
                ancho *= min(1, 0.45 + 0.2 * (hacia_atras - i))
                # Se tine de otro color a medida que envejece
                tinta = mezclar(color, atenuar(lejano, max(color) / 255), 1 - fuerza)
                franjas.append((x, y, -(by - ay) / largo * ancho,
                                (bx - ax) / largo * ancho, fuerza, tinta))

            for grosor, brillo in ((1, 0.16), (0.6, 0.32), (0.28, 0.7)):
                for (x1, y1, nx1, ny1, _, _), (x2, y2, nx2, ny2, f, tinta) in zip(
                        franjas, franjas[1:]):
                    pygame.draw.polygon(self.capa, atenuar(tinta, brillo * f), (
                        ((x1 + nx1 * grosor) / 2, (y1 + ny1 * grosor) / 2),
                        ((x2 + nx2 * grosor) / 2, (y2 + ny2 * grosor) / 2),
                        ((x2 - nx2 * grosor) / 2, (y2 - ny2 * grosor) / 2),
                        ((x1 - nx1 * grosor) / 2, (y1 - ny1 * grosor) / 2),
                    ))

            # Hilos: se cruzan una y otra vez a lo largo de la cinta
            for lado in (1, -1):
                for i, (x, y, nx, ny, f, tinta) in enumerate(franjas):
                    vaiven = lado * 0.6 * math.sin((x + y) * 0.06 + organismo.fase
                                                   + organismo.edad * 2)
                    hilos.append((x + nx * vaiven, y + ny * vaiven,
                                  atenuar(mezclar(tinta, (255, 255, 255), 0.35), f * 0.9)))

        self.imagen = pygame.transform.smoothscale(self.capa, self.tamano)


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
