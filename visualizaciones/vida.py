"""Hongos, parasitos, pulsos de luz y disfraces."""

import math

import pygame

from configuracion import ajustes
from visualizaciones.luz import atenuar, mezclar

BLANCO = (255, 255, 255)
VUELTA = math.tau
COLORES_DE_SENAL = {"comida": (90, 255, 120), "pareja": (255, 120, 200)}


def _en(x, y, angulo, distancia):
    return x + math.cos(angulo) * distancia, y + math.sin(angulo) * distancia


def dibujar_hongo(hongo, pantalla, luz, camara):
    """Un sombrero visto desde arriba, con laminas, y los hilos que llegan a los
    restos que esta descomponiendo."""
    x, y = camara.a_pantalla(*hongo.posicion)
    z, t = camara.zoom, hongo.edad
    color = ajustes.COLOR_HONGO
    fuerza = 0.45 + 0.4 * hongo.energia
    for resto in hongo.comiendo:
        fin_x, fin_y = camara.a_pantalla(*resto.posicion)
        puntos = []
        for k in range(7):
            f = k / 6
            ola = math.sin(f * 7 + hongo.semilla) * math.sin(f * math.pi) * 9 * z
            puntos.append((x + (fin_x - x) * f + ola, y + (fin_y - y) * f - ola))
        pygame.draw.aalines(pantalla, atenuar(color, 0.45), False, puntos)
        # Los nutrientes viajan por el hilo
        f = (t * 0.7 + resto.posicion.x) % 1
        cual = puntos[min(6, int((1 - f) * 6))]
        luz.brillar(*cual, atenuar(ajustes.COLOR_BROTE, 0.8), max(3, int(7 * z)), max(1, int(2 * z)))
    radio = hongo.radio * z
    if radio < 2:
        luz.brillar(x, y, atenuar(color, fuerza), 3, 1)
        return
    lados = 7 + hongo.semilla % 4
    for capa, tamano in enumerate((1, 0.6)):
        borde = [_en(x, y, i * VUELTA / 24 + hongo.semilla,
                     radio * tamano * (1 + 0.07 * math.cos(i * VUELTA / 24 * lados)))
                 for i in range(24)]
        if capa == 0:
            pygame.draw.polygon(pantalla, atenuar(color, 0.16), borde)
        pygame.draw.aalines(pantalla, atenuar(color, fuerza), True, borde)
    for i in range(lados):
        a = i * VUELTA / lados + hongo.semilla
        pygame.draw.aaline(pantalla, atenuar(color, 0.35 * fuerza + 0.1),
                           _en(x, y, a, radio * 0.6), _en(x, y, a, radio))
        if i % 2 == 0 and radio > 5:
            pygame.draw.circle(pantalla, mezclar(color, BLANCO, 0.4),
                               _en(x, y, a + 0.4, radio * 0.78), max(1, radio * 0.09))
    luz.brillar(x, y, atenuar(color, 0.5 * fuerza), int(radio * 2.2) + 2, max(1, int(radio * 0.16)))


def dibujar_parasito(parasito, pantalla, luz, camara):
    """Un gusanito acido que ondula, con dos ganchos en la cabeza."""
    x, y = camara.a_pantalla(*parasito.posicion)
    z, t = camara.zoom, parasito.edad
    color = atenuar(ajustes.COLOR_PARASITO, 0.35 + 0.65 * parasito.vida)
    if z < 0.55:
        luz.brillar(x, y, color, 3, 1)
        return
    atras = parasito.direccion + math.pi
    cola = []
    for k in range(6):
        ola = math.sin(t * 9 - k * 1.1) * 2.2 * z * k / 5
        px, py = _en(x, y, atras, k * 2.7 * z)
        cola.append(_en(px, py, atras + math.pi / 2, ola))
    pygame.draw.lines(pantalla, color, False, cola, max(1, int(1.8 * z)))
    for lado in (0.5, -0.5):
        pygame.draw.aaline(pantalla, color, (x, y), _en(x, y, parasito.direccion + lado, 5 * z))
    luz.brillar(x, y, color, max(4, int(11 * z)), max(1, int(1.6 * z)))


def dibujar_senal(ser, pantalla, luz, x, y, z):
    """Dos ondas del color del mensaje: verde es comida, rosa es pareja."""
    color = COLORES_DE_SENAL[ser.senal]
    avance = 1 - ser.fuerza_senal
    for retraso in (0, 0.25):
        if avance > retraso:
            pygame.draw.circle(pantalla, atenuar(color, 0.8 * ser.fuerza_senal), (x, y),
                               (ser.radio + 60 * (avance - retraso)) * z, 1)
    luz.brillar(x, y, atenuar(color, 0.5 * ser.fuerza_senal), int(ser.radio * 2.6 * z) + 2)


def dibujar_pareja(ser, pantalla, luz, camara):
    """Una doble helice de luz entre quienes mezclan sus rasgos."""
    ax, ay = camara.a_pantalla(*ser.posicion)
    bx, by = camara.a_pantalla(*ser.padre.posicion)
    largo = math.hypot(bx - ax, by - ay)
    if not 1 < largo < 260 * camara.zoom:
        return
    nx, ny = -(by - ay) / largo, (bx - ax) / largo
    for lado, color in ((1, ser.color), (-1, ser.padre.color if hasattr(ser.padre, "color")
                                         else ser.color)):
        puntos = []
        for k in range(17):
            f = k / 16
            ola = math.sin(f * 12 - ser.edad * 6) * 6 * camara.zoom * lado
            puntos.append((ax + (bx - ax) * f + nx * ola, ay + (by - ay) * f + ny * ola))
        pygame.draw.aalines(pantalla, atenuar(color, 0.8), False, puntos)
