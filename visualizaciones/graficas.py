"""Graficas en vivo: poblacion, especies dominantes y arbol genealogico."""

import pygame

from configuracion.especies import PRESAS
from visualizaciones.formas import color_de_raza, color_vivo
from visualizaciones.luz import atenuar, color_de_tono

ANCHO = 300
TEXTO, TENUE, CLARO = (165, 195, 205), (110, 135, 145), (235, 245, 250)
REJILLA = (24, 40, 48)
COLORES = {
    "Errantes": color_de_raza("errante"), "Versátiles": color_de_raza("versatil"),
    "Devotas": color_de_raza("devota"), "Colosos": color_de_raza("coloso"),
    "Centellas": color_de_raza("centella"), "Plantas": (120, 220, 30),
}


class Graficas:
    def __init__(self):
        self.abiertas = False
        self.capa_arbol = None
        self.clave_arbol = None

    def dibujar(self, pantalla, mundo, escribir, elegido):
        if not self.abiertas:
            return
        arriba = 218
        alto = pantalla.get_height() - arriba - 38
        if alto < 190:
            return
        self.zona = pygame.Rect(4, arriba, ANCHO, alto)
        pantalla.fill((42, 42, 46), self.zona, special_flags=pygame.BLEND_RGB_MULT)
        pygame.draw.rect(pantalla, (0, 70, 90), self.zona, 1, 6)

        # Cada especie en su propia grafica: sus cantidades no son comparables
        for i, (nombre, serie) in enumerate(mundo.estadisticas.series.items()):
            zona = pygame.Rect(12 + i % 2 * 146, arriba + 8 + i // 2 * 58, 138, 54)
            self.dibujar_serie(pantalla, escribir, zona, nombre, serie)
        y = arriba + 186
        if alto >= 310:
            self.dibujar_especies(pantalla, escribir, mundo, y)
            y += 116
        if self.zona.bottom - y > 80:
            self.dibujar_arbol(pantalla, escribir, mundo, elegido,
                               pygame.Rect(12, y, ANCHO - 16, self.zona.bottom - y - 6))

    def dibujar_serie(self, pantalla, escribir, zona, nombre, serie):
        escribir(nombre, zona.x, zona.y)
        if not serie:
            return
        plano = pygame.Rect(zona.x, zona.y + 18, zona.width - 4, zona.height - 22)
        tope = max(max(serie), 1) * 1.1
        puntos = [
            (plano.x + i * plano.width / (serie.maxlen - 1),
             plano.bottom - valor / tope * plano.height) for i, valor in enumerate(serie)]
        pygame.draw.line(pantalla, REJILLA, plano.bottomleft, plano.bottomright)
        color = COLORES[nombre]
        if len(puntos) > 1:
            pygame.draw.lines(pantalla, color, False, puntos, 2)
        raton = pygame.mouse.get_pos()
        cual = len(serie) - 1
        if zona.collidepoint(raton):        # el valor que habia en ese momento
            cual = max(0, min(cual, round(
                (raton[0] - plano.x) / plano.width * (serie.maxlen - 1))))
            pygame.draw.line(pantalla, TENUE, (puntos[cual][0], plano.y),
                             (puntos[cual][0], plano.bottom))
            hace = len(serie) - 1 - cual
            texto = f"{serie[cual]} hace {hace} s" if hace else str(serie[cual])
            pantalla.fill((6, 12, 16), (zona.x, zona.y, zona.width, 16))
            escribir(texto, zona.right - 4, zona.y, CLARO, derecha=True)
        else:
            escribir(str(serie[-1]), zona.right - 4, zona.y, CLARO, derecha=True)
        pygame.draw.circle(pantalla, color, puntos[cual], 4)

    def dibujar_especies(self, pantalla, escribir, mundo, y):
        escribir("Especies dominantes", 12, y)
        linajes = sorted((l for l in mundo.especiacion.vivas() if l.raza in PRESAS),
                         key=lambda l: -l.vivos)[:6]
        tope = max([linaje.vivos for linaje in linajes] + [1])
        for i, linaje in enumerate(linajes):
            fila = y + 18 + i * 15
            escribir(linaje.nombre, 12, fila, TENUE)
            largo = 150 * linaje.vivos / tope
            if largo >= 1:
                pygame.draw.rect(pantalla, atenuar(color_vivo(linaje.tono), 0.8),
                                 (96, fila + 2, max(3, largo), 9), 0,
                                 border_top_right_radius=4, border_bottom_right_radius=4)
            escribir(str(linaje.vivos), 102 + largo, fila, CLARO)

    # --- Arbol genealogico ---

    def dibujar_arbol(self, pantalla, escribir, mundo, elegido, zona):
        identidad = elegido.id if elegido and elegido.especie == "criatura" else None
        clave = (id(mundo), identidad, int(mundo.ambiente.tiempo / 2), zona.size)
        if clave != self.clave_arbol:
            self.clave_arbol = clave
            self.capa_arbol, self.titulo = self.pintar_arbol(mundo, identidad, zona.size)
        escribir(self.titulo, zona.x, zona.y)
        if self.capa_arbol:
            pantalla.blit(self.capa_arbol, (zona.x, zona.y + 18),
                          special_flags=pygame.BLEND_RGB_ADD)
            escribir("antes", zona.x, zona.bottom - 14, TENUE)
            escribir("ahora", zona.right - 4, zona.bottom - 14, TENUE, derecha=True)

    def pintar_arbol(self, mundo, identidad, tamano):
        """De izquierda a derecha pasa el tiempo; cada union es una division."""
        ancho, alto = tamano[0], tamano[1] - 34
        arbol = mundo.genealogia.arbol(mundo.organismos, identidad, max(6, alto // 6))
        if not arbol:
            return None, "Árbol genealógico"
        raiz, nodos, hijos, vivos, hojas = arbol
        registro = mundo.genealogia.registro

        # Recorre el arbol sin recursion: puede tener cientos de generaciones
        orden, pila = [], [raiz]
        while pila:
            nodo = pila.pop()
            orden.append(nodo)
            pila.extend(hijos.get(nodo, ()))
        # Cada hoja viva tiene su fila; las madres quedan en medio de sus hijas
        filas, siguiente = {}, 0
        terminales = [n for n in orden if n in hojas or n not in hijos]
        paso = (alto - 6) / max(1, len(terminales) - 1)
        for nodo in reversed(orden):
            ramas = [filas[h] for h in hijos.get(nodo, ())]
            if nodo in hojas or not ramas:
                ramas.append(3 + siguiente * paso if len(terminales) > 1 else alto / 2)
                siguiente += 1
            filas[nodo] = sum(ramas) / len(ramas)

        ahora = mundo.ambiente.tiempo
        inicio = registro[raiz][5]
        largo = max(1, ahora - inicio)

        def equis(momento):
            return 3 + (momento - inicio) / largo * (ancho - 14)

        linaje = set(mundo.genealogia.antepasados(identidad)) if identidad else None
        capa = pygame.Surface((ancho, alto))
        for nodo in orden:
            color = color_de_tono(registro[nodo][1])
            fuerte = linaje is None or nodo in linaje
            tinte = atenuar(color, 0.85 if fuerte else 0.35)
            x, y = equis(registro[nodo][5]), filas[nodo]
            fin = x
            for hija in hijos.get(nodo, ()):
                corte = equis(registro[hija][5])
                fin = max(fin, corte)
                pygame.draw.line(capa, tinte, (corte, y), (corte, filas[hija]))
            if nodo in hojas:
                fin = equis(ahora)
            pygame.draw.line(capa, tinte, (x, y), (fin, y), 2 if fuerte and linaje else 1)
            if nodo in hojas:
                pygame.draw.circle(capa, color, (fin, y), 5 if nodo == identidad else 3)
                if nodo == identidad:
                    pygame.draw.circle(capa, (255, 255, 255), (fin, y), 2)
        quien = "Su linaje" if linaje else "Árbol del linaje mayor"
        return capa, f"{quien}: {vivos} con vida"
