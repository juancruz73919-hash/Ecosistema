"""Guia de campo: como reconocer cada planta y cada raza."""

import pygame
from pygame import Vector2

from configuracion.especies import DEPREDADORES, LEVIATAN, PLANTAS, PRESAS
from entidades.superdepredador import Superdepredador
from visualizaciones import leviatan
from visualizaciones.formas import CUADROS, color_de_raza

CLARO, TENUE = (235, 245, 250), (150, 175, 185)


class Guia:
    def __init__(self):
        self.abierta = False
        self.modelo = Superdepredador((0, 0))
        self.modelo.direccion = 0
        self.modelo.cuerpo = [Vector2(-22 * (i + 1), 0) for i in range(len(self.modelo.cuerpo))]

    def dibujar(self, pantalla, formas, escribir, luz):
        if not self.abierta:
            return
        ancho, alto = 700, 520
        x = (pantalla.get_width() - ancho) // 2
        y = max(36, (pantalla.get_height() - alto) // 2)
        zona = pygame.Rect(x, y, ancho, alto)
        pantalla.fill((22, 22, 26), zona, special_flags=pygame.BLEND_RGB_MULT)
        pygame.draw.rect(pantalla, (0, 110, 140), zona, 1, 8)
        escribir("Guía de especies", x + 20, y + 14, CLARO)
        escribir("H: cerrar", zona.right - 20, y + 14, TENUE, derecha=True)
        cuadro = pygame.time.get_ticks() // 120 % CUADROS

        escribir("Plantas", x + 20, y + 44, TENUE)
        for i, (tipo, planta) in enumerate(PLANTAS.items()):
            centro = x + 78 + i * 136
            luz.poner(formas.imagen(tipo, 0, 5, 20, planta.color), centro, y + 88)
            escribir(planta.nombre, centro, y + 118, CLARO, centro=True)
            quienes = ", ".join(
                raza.nombre for raza in PRESAS.values() if tipo in raza.dieta)
            escribir(quienes if len(quienes) < 20 else "todas", centro, y + 136,
                     TENUE, centro=True)

        fila = y + 172
        for titulo, razas in (("Presas", PRESAS), ("Depredadores", DEPREDADORES)):
            escribir(titulo, x + 20, fila, TENUE)
            fila += 22
            for clave, raza in razas.items():
                for i, forma in enumerate(raza.formas):
                    color = color_de_raza(clave, i)
                    luz.poner(formas.imagen(forma, 5, cuadro, 17, color),
                              x + 50 + i * 54, fila + 18)
                escribir(raza.nombre, x + 150, fila + 2, CLARO)
                escribir(raza.descripcion, x + 150, fila + 20, TENUE)
                fila += 48
            fila += 4
        escribir(LEVIATAN.nombre, x + 150, fila + 6, CLARO)
        escribir(LEVIATAN.descripcion, x + 150, fila + 24, TENUE)
        self.centro = x + 112, fila + 20
        luz.volcar()
        leviatan.dibujar(self.modelo, pantalla, luz, self, pygame.time.get_ticks() / 1000)
        luz.volcar()

    # El modelo se dibuja como si la guia fuera una camara pequena
    zoom = 0.135

    def a_pantalla(self, x, y):
        return self.centro[0] + x * self.zoom, self.centro[1] + y * self.zoom
