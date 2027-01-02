"""Guia de campo: como reconocer cada planta y cada raza."""

import pygame
from pygame import Vector2

from configuracion import ajustes
from configuracion.especies import DEPREDADORES, LEVIATAN, PLANTAS, PRESAS
from entidades.superdepredador import Superdepredador
from visualizaciones import leviatan
from visualizaciones.formas import CUADROS, color_de_raza
from visualizaciones.ventana import CLARO, TENUE, Ventana


class Guia(Ventana):
    titulo, tecla = "Guía de especies", "H"

    def __init__(self):
        super().__init__()
        self.modelo = Superdepredador((0, 0))
        self.modelo.direccion = 0
        self.modelo.cuerpo = [Vector2(-22 * (i + 1), 0) for i in range(len(self.modelo.cuerpo))]

    def dibujar(self, pantalla, formas, escribir, luz):
        if not self.abierta:
            return
        x, y = self.marco(pantalla, escribir)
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
        for i, (texto, color) in enumerate((
                ("Luminaria: da energía a quien la cuida", ajustes.COLOR_LUMINARIA),
                ("Hongo: vuelve los restos plantas", ajustes.COLOR_HONGO),
                ("Parásito: le roba energía a su huésped", ajustes.COLOR_PARASITO))):
            luz.brillar(x + 424, fila + 6 + i * 20, color, 12, 3)
            escribir(texto, x + 436, fila - 1 + i * 20, TENUE)
        luz.volcar()
        leviatan.dibujar(self.modelo, pantalla, luz, self, pygame.time.get_ticks() / 1000)
        luz.volcar()

    # El modelo se dibuja como si la guia fuera una camara pequena
    zoom = 0.135

    def a_pantalla(self, x, y):
        return self.centro[0] + x * self.zoom, self.centro[1] + y * self.zoom
