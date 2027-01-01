"""Zonas, nidos, eventos y remolinos: todo lo que no es un ser vivo."""

import math
import random

import pygame

from configuracion import ajustes
from visualizaciones.formas import color_vivo
from visualizaciones.leviatan import relampago
from visualizaciones.luz import atenuar, mezclar

BLANCO = (255, 255, 255)
VUELTA = math.tau
COLORES = {
    "oasis": ajustes.COLOR_OASIS, "desierto": ajustes.COLOR_DESIERTO,
    "toxica": ajustes.COLOR_TOXICA,
}
NOMBRES = {"oasis": "Oasis", "desierto": "Desierto", "toxica": "Zona tóxica"}
LADO = 360


def _punto(centro, angulo, distancia):
    return centro[0] + math.cos(angulo) * distancia, centro[1] + math.sin(angulo) * distancia


def _pintar_zona(tipo):
    """Mancha de luz con una textura propia de cada tipo de zona."""
    azar = random.Random(tipo)
    imagen = pygame.Surface((LADO, LADO))
    color, medio = COLORES[tipo], LADO // 2
    for r in range(medio, 0, -2):
        pygame.draw.circle(imagen, atenuar(color, 0.30 * (1 - r / medio) ** 0.8),
                           (medio, medio), r)
    trazo = atenuar(color, 0.42)
    if tipo == "oasis":
        for r in range(24, 170, 24):        # ondas en el agua
            for i in range(9):
                a = i * VUELTA / 9 + r
                pygame.draw.lines(imagen, atenuar(trazo, 1.1 - r / 180), False, [
                    _punto((medio, medio), a + k * 0.05, r + 3 * math.sin(k)) for k in range(9)], 2)
    elif tipo == "desierto":
        for y in range(30, LADO - 20, 22):  # dunas
            mitad = math.sqrt(max(0, 165 ** 2 - (y - medio) ** 2))
            linea = [(x, y + 7 * math.sin(x * 0.045 + y * 0.6))
                     for x in range(int(medio - mitad), int(medio + mitad), 8)]
            if len(linea) > 2:
                pygame.draw.lines(imagen, trazo, False, linea, 2)
    else:
        for _ in range(46):                 # burbujas
            lugar = _punto((medio, medio), azar.uniform(0, VUELTA), 160 * math.sqrt(azar.random()))
            radio = azar.randint(3, 15)
            pygame.draw.circle(imagen, trazo, lugar, radio, 2)
    return imagen


class Entorno:
    def __init__(self):
        self.zonas = {}
        self.listas = {}

    def manchas(self, mundo, camara):
        """Las zonas a medio tamano, para sumarlas junto al resplandor."""
        lista = []
        if len(self.listas) > 40:
            self.listas.clear()
        for zona in mundo.zonas.lista:
            if not camara.ve(zona.posicion, zona.radio * camara.zoom):
                continue
            lado = int(zona.radio * 1.1 * camara.zoom)
            clave = zona.tipo, lado
            if clave not in self.listas:
                if zona.tipo not in self.zonas:
                    self.zonas[zona.tipo] = _pintar_zona(zona.tipo)
                self.listas[clave] = pygame.transform.smoothscale(
                    self.zonas[zona.tipo], (lado, lado))
            x, y = camara.a_pantalla(*zona.posicion)
            lista.append((self.listas[clave], (x / 2 - lado / 2, y / 2 - lado / 2)))
        return lista

    # --- Nidos ---

    def dibujar_nidos(self, mundo, pantalla, luz, camara):
        z, tiempo = camara.zoom, mundo.ambiente.tiempo
        for nido in mundo.nidos.lista:
            if not camara.ve(nido.posicion, nido.radio * z):
                continue
            centro = camara.a_pantalla(*nido.posicion)
            color = color_vivo(nido.tono)
            aparece = min(1, nido.edad / 3)

            # Frontera del territorio: se enciende cuando echan a un intruso
            partes = 36
            tinte = _entero(mezclar(atenuar(color, 0.4 * aparece), color, nido.defensa * 0.6))
            for i in range(partes):
                a = i * VUELTA / partes + tiempo * 0.03
                pygame.draw.line(pantalla, tinte, _punto(centro, a, nido.radio * z),
                                 _punto(centro, a + 0.07, nido.radio * z),
                                 1)

            # El nido: poligonos que giran unos dentro de otros
            lados = nido.simetria
            for capa in range(4):
                radio = (34 - capa * 8) * z * aparece * (1 + 0.06 * math.sin(tiempo * 2 + capa))
                giro = tiempo * (0.25 if capa % 2 else -0.25) + capa * math.pi / lados
                puntos = [_punto(centro, giro + i * VUELTA / lados, radio) for i in range(lados)]
                pygame.draw.aalines(pantalla, atenuar(color, 0.85 - capa * 0.12), True, puntos)
                if capa == 0:
                    for punto in puntos:
                        luz.brillar(*punto, color, max(3, int(9 * z)), max(1, int(2 * z)))
            luz.brillar(*centro, atenuar(color, 0.7), int(60 * z), max(1, int(3 * z)))

    def dibujar_huevos(self, mundo, pantalla, luz, camara):
        z = camara.zoom
        for huevo in mundo.huevos:
            if not camara.ve(huevo.posicion):
                continue
            centro = camara.a_pantalla(*huevo.posicion)
            avance = 1 - huevo.espera / ajustes.SEGUNDOS_DE_INCUBACION
            tiempo = mundo.ambiente.tiempo
            latido = 1 + 0.1 * math.sin(tiempo * (3 + 9 * avance))
            for capa, lados in enumerate((8, 5, 3)):
                radio = (26 - capa * 7) * z * latido
                giro = tiempo * (1 if capa % 2 else -1) * (0.4 + avance)
                pygame.draw.aalines(pantalla, ajustes.COLOR_GIGANTE, True, [
                    _punto(centro, giro + i * VUELTA / lados, radio) for i in range(lados)])
            luz.brillar(*centro, mezclar(ajustes.COLOR_GIGANTE, BLANCO, avance * 0.6),
                        int(55 * z * latido), max(1, int(5 * z)))

    # --- Remolinos y eventos ---

    def dibujar_remolinos(self, mundo, pantalla, luz, camara):
        z = camara.zoom
        for remolino in mundo.remolinos:
            centro = camara.a_pantalla(*remolino.posicion)
            fuerza = min(1, remolino.edad * 2, remolino.espera)
            for brazo in range(6):
                puntos = []
                for k in range(16):
                    f = k / 15
                    a = remolino.edad * 4 + brazo * VUELTA / 6 - f * 3.2
                    puntos.append(_punto(centro, a, remolino.radio * z * (0.05 + 0.95 * f)))
                pygame.draw.aalines(pantalla, atenuar((60, 200, 255), 0.65 * fuerza),
                                    False, puntos)
            luz.brillar(*centro, atenuar((120, 220, 255), fuerza), int(70 * z), 2)

    def dibujar_eventos(self, mundo, pantalla, luz, camara):
        z, tiempo = camara.zoom, mundo.ambiente.tiempo
        for evento in mundo.eventos.activos:
            centro = camara.a_pantalla(*evento.posicion)
            radio = evento.radio * z
            if not camara.ve(evento.posicion, radio + 200):
                continue
            fuerza = min(1, evento.edad, (evento.duracion - evento.edad))
            if evento.tipo == "lluvia":
                for _ in range(45):
                    x, y = _punto(centro, random.uniform(0, VUELTA),
                                  radio * math.sqrt(random.random()))
                    largo = random.uniform(8, 26) * z
                    pygame.draw.line(pantalla, atenuar((90, 255, 170), 0.6 * fuerza),
                                     (x + largo * 0.25, y - largo), (x, y))
                luz.brillar(*centro, atenuar((20, 120, 70), 0.6 * fuerza), int(min(240, radio)))
            elif evento.tipo == "tormenta":
                for i in range(3):      # nubes de lineas que giran
                    a = tiempo * (0.5 + 0.2 * i) + i * 2
                    puntos = [_punto(centro, a + k * 0.25, radio * (0.55 + 0.15 * i)
                                     * (1 + 0.06 * math.sin(k * 1.7 + tiempo * 3)))
                              for k in range(18)]
                    pygame.draw.aalines(pantalla, atenuar((110, 120, 255), 0.45 * fuerza),
                                        False, puntos)
                if random.random() < 0.25:
                    a = random.uniform(0, VUELTA)
                    relampago(pantalla, _punto(centro, a, radio * 0.8),
                              _punto(centro, a + 0.7, radio * 0.8),
                              atenuar((150, 160, 255), 0.6 * fuerza))
            elif evento.tipo == "plaga":
                for i in range(3):
                    avance = (evento.edad * 0.5 + i / 3) % 1
                    pygame.draw.circle(
                        pantalla, atenuar(ajustes.COLOR_PLAGA, 0.6 * (1 - avance) * fuerza),
                        centro, radio * (0.2 + avance * 1.3), 2)
            else:
                self.dibujar_meteorito(evento, centro, radio, pantalla, luz, z)

        for rayo in mundo.eventos.rayos:
            if camara.ve(rayo.posicion, 350):
                puntos = [camara.a_pantalla(*punto) for punto in rayo.puntos]
                pygame.draw.lines(pantalla, atenuar((130, 140, 255), rayo.brillo),
                                  False, puntos, max(2, int(5 * z)))
                pygame.draw.lines(pantalla, atenuar(BLANCO, rayo.brillo), False, puntos, 2)
                luz.brillar(*puntos[-1], atenuar((190, 200, 255), rayo.brillo), int(80 * z))
        for posicion, edad, alcance, color in mundo.eventos.ondas:
            centro = camara.a_pantalla(*posicion)
            avance = edad / 1.6
            for retraso in (0, 0.08, 0.16):
                if avance > retraso:
                    pygame.draw.circle(
                        pantalla, atenuar(color, 1 - avance), centro,
                        alcance * z * (avance - retraso) ** 0.6, max(1, int(6 * z * (1 - avance))))
            luz.brillar(*centro, atenuar((255, 220, 170), 1.2 - avance * 1.6), int(150 * z))

    def dibujar_meteorito(self, evento, centro, radio, pantalla, luz, z):
        """Una mira avisa donde caera; despues llega la bola de fuego."""
        rojo = atenuar((255, 80, 40), 0.55 + 0.45 * math.sin(evento.edad * 14))
        pygame.draw.circle(pantalla, rojo, centro, radio, 1)
        pygame.draw.circle(pantalla, rojo, centro, radio * (1 - evento.avance), 2)
        for i in range(4):
            a = i * math.pi / 2 + evento.edad
            pygame.draw.line(pantalla, rojo, _punto(centro, a, radio * 0.85),
                             _punto(centro, a, radio * 1.15), 2)
        falta = evento.duracion - evento.edad
        if falta < 1.3:
            x, y = centro[0] + 700 * z * falta, centro[1] - 620 * z * falta
            for i in range(16):
                color = mezclar((255, 240, 190), (255, 40, 20), i / 15)
                luz.brillar(x + i * 11 * z, y - i * 10 * z, atenuar(color, 1 - i / 17),
                            int((42 - 2 * i) * z) + 1, max(1, int((13 - i * 0.7) * z)))


def _entero(color):
    return tuple(int(canal) for canal in color)
