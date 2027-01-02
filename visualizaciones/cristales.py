"""El relieve dibujado: muros de cristal y la penumbra de las cuevas."""

import math
import random

import pygame

from configuracion import ajustes
from visualizaciones.luz import ACLARAR, atenuar, color_de_tono, mezclar

BLANCO = (255, 255, 255)


class Cristales:
    """Se pinta por cuadros del mundo y se guarda: en cada cuadro de la animacion
    solo hay que copiarlos. Se rehacen al cambiar el zoom."""

    TROZO = 300         # lado de cada parte, en unidades del mundo
    BORDE = 30          # lo que un cristal puede salirse de su parte

    def __init__(self):
        self.clave = None
        self.trozos = {}

    def dibujar(self, mundo, pantalla, luz, camara):
        relieve = mundo.relieve
        clave = id(relieve), relieve.version, camara.zoom
        if clave != self.clave:
            self.clave = clave
            self.trozos = {}
        ox, oy = camara.origen()
        z, lado = camara.zoom, self.TROZO
        ancho, alto = camara.tamano
        cuevas = []
        for i in range(int(max(0, ox - self.BORDE) // lado), int((ox + ancho / z) // lado) + 1):
            for j in range(int(max(0, oy - self.BORDE) // lado), int((oy + alto / z) // lado) + 1):
                if (i, j) not in self.trozos:
                    self.trozos[i, j] = self.pintar(relieve, i, j, z)
                oscuro, brillante = self.trozos[i, j]
                lugar = ((i * lado - self.BORDE - ox) * z, (j * lado - self.BORDE - oy) * z)
                if oscuro:
                    cuevas.append((oscuro, lugar, None, pygame.BLEND_RGB_MULT))
                if brillante:
                    cuevas.append((brillante, lugar, None, ACLARAR))
        luz.volcar()
        pantalla.blits(cuevas, False)

        # Cada tanto un destello recorre los cristales
        tiempo = mundo.ambiente.tiempo
        for refugio in relieve.refugios:
            for boca in refugio.bocas:
                if camara.ve(boca, 60):
                    brillo = 0.16 + 0.08 * math.sin(tiempo * 1.6 + boca.x)
                    luz.brillar(*camara.a_pantalla(*boca), atenuar((60, 220, 200), brillo),
                                int(42 * z))

    def pintar(self, relieve, i, j, z):
        casilla, lado, borde = relieve.LADO, self.TROZO, self.BORDE
        por_trozo = lado // casilla
        tamano = math.ceil((lado + 2 * borde) * z)
        oscuro = brillante = None
        solidas, cuevas = [], []
        for fila in range(j * por_trozo, min(relieve.filas, (j + 1) * por_trozo)):
            for columna in range(i * por_trozo, min(relieve.columnas, (i + 1) * por_trozo)):
                indice = fila * relieve.columnas + columna
                x = ((columna + 0.5) * casilla - i * lado + borde) * z
                y = ((fila + 0.5) * casilla - j * lado + borde) * z
                if relieve.solido[indice]:
                    solidas.append((x, y, indice))
                elif relieve.cueva[indice]:
                    cuevas.append((x, y))
        if cuevas:
            oscuro = pygame.Surface((tamano, tamano))
            oscuro.fill(BLANCO)
            for x, y in cuevas:
                mitad = casilla * z / 2 + 1
                oscuro.fill((105, 125, 150), (x - mitad, y - mitad, mitad * 2, mitad * 2))
        if solidas:
            brillante = pygame.Surface((tamano, tamano))
            for x, y, indice in solidas:
                self.cristal(brillante, x, y, indice, casilla * z)
        return oscuro, brillante

    @staticmethod
    def cristal(capa, x, y, indice, lado):
        """Una punta tallada: cada casilla tiene la suya, siempre igual."""
        azar = random.Random(indice)
        color = mezclar(ajustes.COLOR_CRISTAL, color_de_tono(azar.uniform(0.5, 0.78)), 0.4)
        color = atenuar(color, 0.78)
        giro = azar.uniform(0, math.tau)
        caras = azar.randint(5, 6)
        puntos = []
        for k in range(caras):
            angulo = giro + k * math.tau / caras
            lejos = lado * azar.uniform(0.52, 0.78)
            puntos.append((x + math.cos(angulo) * lejos, y + math.sin(angulo) * lejos))
        centro = (x + azar.uniform(-0.15, 0.15) * lado, y + azar.uniform(-0.15, 0.15) * lado)
        for k in range(caras):      # cada cara refleja distinto
            pygame.draw.polygon(capa, atenuar(color, azar.uniform(0.1, 0.34)),
                                (centro, puntos[k], puntos[(k + 1) % caras]))
            if lado > 12:
                pygame.draw.aaline(capa, atenuar(color, 0.4), centro, puntos[k])
        pygame.draw.aalines(capa, atenuar(mezclar(color, BLANCO, 0.15), 0.8), True, puntos)
