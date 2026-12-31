"""El superdepredador: una serpiente de luz con poligonos que giran, aletas como
cuchillas y una corona alrededor de la cabeza.

Es un solo ser enorme, asi que se dibuja linea por linea en cada cuadro."""

import math
import random

import pygame

from configuracion import ajustes
from visualizaciones.luz import atenuar, mezclar

BLANCO = (255, 255, 255)
COLOR_COLA = (255, 30, 120)
VUELTA = math.tau


def _en(centro, angulo, distancia):
    return centro[0] + math.cos(angulo) * distancia, centro[1] + math.sin(angulo) * distancia


def _entero(color):
    return tuple(max(0, min(255, int(canal))) for canal in color)


def _poligono(centro, lados, radio, giro):
    return [_en(centro, giro + i * VUELTA / lados, radio) for i in range(lados)]


def relampago(pantalla, desde, hasta, color, ancho=1, temblor=12):
    """Linea quebrada distinta en cada cuadro."""
    pasos = max(3, int(math.dist(desde, hasta) / 22))
    puntos = [desde]
    for i in range(1, pasos):
        f = i / pasos
        puntos.append((desde[0] + (hasta[0] - desde[0]) * f + random.uniform(-temblor, temblor),
                       desde[1] + (hasta[1] - desde[1]) * f + random.uniform(-temblor, temblor)))
    puntos.append(hasta)
    pygame.draw.lines(pantalla, color, False, puntos, ancho)


def dibujar(gigante, pantalla, luz, camara, tiempo):
    z = camara.zoom
    puntos = [camara.a_pantalla(*gigante.posicion)]
    puntos += [camara.a_pantalla(*segmento) for segmento in gigante.cuerpo]
    grosores = [gigante.radio * z * 0.9]
    grosores += [gigante.grosor(i) * z for i in range(len(gigante.cuerpo))]
    vida = 0.35 + 0.65 * gigante.vida / ajustes.VIDA_MAXIMA
    total = len(puntos)

    angulos = [gigante.direccion]
    for i in range(1, total):
        dx, dy = puntos[i - 1][0] - puntos[i][0], puntos[i - 1][1] - puntos[i][1]
        angulos.append(math.atan2(dy, dx) if dx or dy else angulos[-1])

    # Cada tramo tiene su color, y brilla cuando pasa por el la energia
    colores = []
    for i in range(total):
        f = i / total
        color = mezclar(ajustes.COLOR_GIGANTE, COLOR_COLA, f ** 1.3)
        energia = max([0] + [1 - abs(onda - f) * 9 for onda in gigante.ondas])
        latido = 0.65 + 0.35 * math.sin(tiempo * 4 - i * 0.55)
        color = mezclar(atenuar(color, latido * vida), BLANCO, energia)
        colores.append((_entero(color), energia))

    _aletas(pantalla, puntos, angulos, grosores, colores, tiempo, z)
    _cola(pantalla, puntos[-1], angulos[-1], colores[-1][0], tiempo, z * gigante.tamano)

    # El cuerpo: relleno tenue, dos bordes de neon y un poligono por vertebra
    lados = []
    for signo in (1, -1):
        lados.append([_en(p, a + signo * math.pi / 2, g * 0.82)
                      for p, a, g in zip(puntos, angulos, grosores)])
    for i in range(total - 1):
        tramo = (lados[0][i], lados[0][i + 1], lados[1][i + 1], lados[1][i])
        pygame.draw.polygon(pantalla, atenuar(colores[i][0], 0.13), tramo)
    ancho = max(1, round(2.2 * z))
    for i in range(total - 1):
        for lado in lados:
            pygame.draw.line(pantalla, colores[i][0], lado[i], lado[i + 1], ancho)
    for i in range(1, total):
        color, energia = colores[i]
        giro = tiempo * (0.9 if i % 2 else -0.9) + i * 0.4
        radio = grosores[i] * (0.8 + 0.35 * energia)
        if radio > 2:
            exterior = _poligono(puntos[i], 6 if i % 2 else 3, radio, giro)
            pygame.draw.aalines(pantalla, color, True, exterior)
            pygame.draw.aalines(pantalla, atenuar(color, 0.7), True,
                                _poligono(puntos[i], 3, radio * 0.55, -giro * 1.4))
        luz.brillar(*puntos[i], atenuar(color, 0.5 + 0.5 * energia),
                    int(grosores[i] * (1.5 + energia)) + 2, max(1, int(grosores[i] * 0.16)))

    _cabeza(gigante, pantalla, luz, puntos[0], grosores[0], colores[0][0], tiempo, z)
    _poderes(gigante, pantalla, luz, camara, puntos[0], grosores[0])


def _aletas(pantalla, puntos, angulos, grosores, colores, tiempo, z):
    """Cuchillas curvas que reman en ola."""
    for i in range(2, len(puntos) - 2, 3):
        batir = 0.28 * math.sin(tiempo * 3 - i * 0.7)
        largo = grosores[i] * (2.5 if i < 12 else 2)
        for signo in (1, -1):
            base = angulos[i] + signo * math.pi / 2
            raiz = _en(puntos[i], base, grosores[i] * 0.7)
            atras = _en(puntos[i], angulos[i] + signo * (math.pi - 0.75), grosores[i])
            borde, lomo = [], []
            for k in range(10):
                f = k / 9
                angulo = base + signo * (0.5 + batir + 0.6 * f)
                borde.append(_en(raiz, angulo, largo * f))
                lomo.append(_en(atras, angulo + signo * 0.1, largo * f * (0.8 + 0.2 * f)))
            hoja = borde + lomo[::-1]
            color = colores[i][0]
            pygame.draw.polygon(pantalla, atenuar(color, 0.16), hoja)
            pygame.draw.aalines(pantalla, color, True, hoja)
            for k in (3, 5):
                pygame.draw.aaline(pantalla, atenuar(color, 0.5), borde[k], lomo[k - 1])


def _cola(pantalla, punta, angulo, color, tiempo, z):
    """Abanico de hilos que ondulan detras."""
    for i in range(-3, 4):
        hilo = []
        for k in range(9):
            f = k / 8
            a = angulo + math.pi + i * 0.17 + 0.35 * math.sin(tiempo * 3 - k * 0.6 + i * 0.5) * f
            hilo.append(_en(punta, a, (75 - 8 * abs(i)) * z * f))
        pygame.draw.aalines(pantalla, atenuar(color, 0.95 - 0.15 * abs(i)), False, hilo)
        pygame.draw.circle(pantalla, BLANCO, hilo[-1], max(1, 1.6 * z))


def _cabeza(gigante, pantalla, luz, centro, radio, color, tiempo, z):
    direccion = gigante.direccion
    ancho = max(1, round(2.4 * z))
    luz.brillar(*centro, atenuar(ajustes.COLOR_GIGANTE, 0.55), min(230, int(radio * 3.2)))

    # Corona: runas que giran en dos sentidos, mas rapido al atacar
    prisa = 1.8 if gigante.estado == "atacando" else 0.5
    for distancia, partes, sentido in ((1.75, 12, 1), (2.05, 7, -1)):
        for i in range(partes):
            a = tiempo * prisa * sentido + i * VUELTA / partes
            arco = [_en(centro, a + k * VUELTA / partes * 0.13, radio * distancia)
                    for k in range(5)]
            pygame.draw.lines(pantalla, atenuar(color, 0.65), False, arco, ancho)
            if sentido > 0:
                pygame.draw.aaline(pantalla, atenuar(color, 0.4), arco[2],
                                   _en(centro, a + 0.13, radio * 1.6))

    # Cuernos largos hacia atras
    for signo in (1, -1):
        for largo, abre in ((2.6, 2.2), (1.9, 1.75)):
            cuerno = [_en(centro, direccion + signo * (0.9 + (abre - 0.9) * (k / 7) ** 0.6),
                          radio * (0.8 + (largo - 0.8) * k / 7)) for k in range(8)]
            pygame.draw.lines(pantalla, color, False, cuerno, ancho)

    # Craneo facetado, oscuro por dentro para que resalten los ojos
    craneo = [_en(centro, direccion + a, radio * d) for a, d in (
        (0, 1.25), (0.42, 1.08), (0.95, 1), (1.9, 1.05), (2.7, 0.75),
        (-2.7, 0.75), (-1.9, 1.05), (-0.95, 1), (-0.42, 1.08))]
    pygame.draw.polygon(pantalla, atenuar(color, 0.12), craneo)
    for punto in craneo[1:-1:2]:
        pygame.draw.aaline(pantalla, atenuar(color, 0.55), centro, punto)
    pygame.draw.lines(pantalla, color, True, craneo, ancho)

    # Mandibulas: dos hoces que se cierran sobre la presa
    abre = 0.1 + 0.6 * gigante.boca + 0.05 * math.sin(tiempo * 2)
    for signo in (1, -1):
        raiz = _en(centro, direccion + signo * 0.6, radio * 1.02)
        filo, lomo = [], []
        for k in range(11):
            f = k / 10
            a = direccion + signo * (abre + 0.75 - 1.5 * f)
            punto = _en(raiz, direccion + signo * (abre + 0.55 - 0.75 * f), radio * 1.45 * f)
            gordo = radio * 0.3 * math.sin(math.pi * min(1, 0.25 + 0.75 * f)) * (1 - f * 0.4)
            filo.append(punto)
            lomo.append(_en(punto, a + signo * math.pi / 2, gordo))
        hoz = filo + lomo[::-1]
        pygame.draw.polygon(pantalla, atenuar(color, 0.3), hoz)
        pygame.draw.lines(pantalla, mezclar(color, BLANCO, 0.4), True, hoz, ancho)

    # Ojos y nucleo
    for signo in (1, -1):
        ojo = _en(centro, direccion + signo * 0.75, radio * 0.68)
        luz.brillar(*ojo, (255, 210, 130), int(radio * 0.42) + 2, max(1, int(radio * 0.12)))
    pygame.draw.aalines(pantalla, BLANCO, True, _poligono(
        centro, 4, radio * (0.38 + 0.08 * math.sin(tiempo * 5)), tiempo * 1.5))
    luz.brillar(*centro, (255, 200, 120), int(radio * 0.55) + 2, max(1, int(radio * 0.12)))


def _poderes(gigante, pantalla, luz, camara, centro, radio):
    boca = _en(centro, gigante.direccion, radio * 1.5)
    presa = gigante.objetivo
    if gigante.boca > 0.2 and presa and presa.disponible:
        destino = camara.a_pantalla(*presa.posicion)
        for color, ancho in ((ajustes.COLOR_GIGANTE, 2), (BLANCO, 1), (COLOR_COLA, 1)):
            relampago(pantalla, boca, destino, color, ancho, 13 * camara.zoom)
        luz.brillar(*destino, BLANCO, int(30 * camara.zoom) + 2)
        luz.brillar(*boca, ajustes.COLOR_GIGANTE, int(40 * camara.zoom) + 2)
    if gigante.rugido > 0:
        for retraso in (0, 0.12, 0.24):
            avance = 1 - gigante.rugido - retraso
            if avance > 0:
                pygame.draw.circle(
                    pantalla, atenuar(ajustes.COLOR_GIGANTE, gigante.rugido * 0.8), centro,
                    ajustes.ALCANCE_DEL_RUGIDO * avance * camara.zoom, max(1, int(3 * camara.zoom)))
