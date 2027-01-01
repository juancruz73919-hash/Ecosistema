"""El superdepredador: un dragon de luz que nada ondulando.

Lleva por dentro una doble helice de energia; por fuera, escamas en punta de
flecha, dos alas de manto y una cresta. De la cola sale una aurora y a su
alrededor orbitan cristales. Es un solo ser enorme, asi que se dibuja linea por
linea en cada cuadro."""

import math
import random

import pygame

from configuracion import ajustes
from visualizaciones.luz import atenuar, mezclar

BLANCO = (255, 255, 255)
MAGENTA = (255, 30, 130)
VIOLETA = (130, 50, 255)
VUELTA = math.tau


def _en(centro, angulo, distancia):
    return centro[0] + math.cos(angulo) * distancia, centro[1] + math.sin(angulo) * distancia


def _entero(color):
    return tuple(max(0, min(255, int(canal))) for canal in color)


def _iris(f):
    """Oro en la cabeza, magenta en el medio y violeta en la cola."""
    if f < 0.5:
        return mezclar(ajustes.COLOR_GIGANTE, MAGENTA, (f * 2) ** 1.4)
    return mezclar(MAGENTA, VIOLETA, f * 2 - 1)


def color_de_tramo(f):
    """La luz que arroja cada parte del cuerpo sobre lo que la rodea."""
    return _entero(_iris(f))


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


class Cuerpo:
    """El recorrido del cuerpo en pantalla: puntos, angulos, grosor y color."""

    def __init__(self, gigante, camara, tiempo):
        self.z = z = camara.zoom
        huesos = [camara.a_pantalla(*gigante.posicion)]
        huesos += [camara.a_pantalla(*segmento) for segmento in gigante.cuerpo]
        gruesos = [gigante.grosor(0) * z * 0.9]
        gruesos += [gigante.grosor(i) * z for i in range(len(gigante.cuerpo))]
        vida = 0.35 + 0.65 * gigante.vida / ajustes.VIDA_MAXIMA

        # Un punto extra entre cada par de vertebras suaviza las curvas
        puntos, self.grosores = [], []
        for i, hueso in enumerate(huesos):
            puntos.append(hueso)
            self.grosores.append(gruesos[i])
            if i + 1 < len(huesos):
                a, d = huesos[max(0, i - 1)], huesos[min(len(huesos) - 1, i + 2)]
                b = huesos[i + 1]
                puntos.append(tuple(
                    (9 * (hueso[k] + b[k]) - a[k] - d[k]) / 16 for k in (0, 1)))
                self.grosores.append((gruesos[i] + gruesos[i + 1]) / 2)
        self.total = len(puntos)
        angulos = self._angulos(puntos, gigante.direccion)

        # Ondula al nadar: casi nada en el cuello y mucho en la cola
        brio = 0.7 + 0.3 * min(2, gigante.impulso)
        self.puntos = []
        for i, (punto, angulo) in enumerate(zip(puntos, angulos)):
            f = i / self.total
            onda = math.sin(tiempo * 2.6 * brio - i * 0.24) * f ** 1.2 * gigante.radio * 0.8 * z
            self.puntos.append(_en(punto, angulo + math.pi / 2, onda))
        self.angulos = self._angulos(self.puntos, gigante.direccion)

        self.colores, self.energias = [], []
        for i in range(self.total):
            f = i / self.total
            energia = max([0] + [1 - abs(onda - f) * 8 for onda in gigante.ondas])
            latido = 0.72 + 0.28 * math.sin(tiempo * 4 - i * 0.3)
            color = mezclar(atenuar(_iris(f), latido * vida), BLANCO, energia * 0.6)
            self.colores.append(_entero(color))
            self.energias.append(energia)

    @staticmethod
    def _angulos(puntos, primero):
        angulos = [primero]
        for antes, punto in zip(puntos, puntos[1:]):
            dx, dy = antes[0] - punto[0], antes[1] - punto[1]
            angulos.append(math.atan2(dy, dx) if dx or dy else angulos[-1])
        return angulos

    def borde(self, i, signo, cuanto=1):
        return _en(self.puntos[i], self.angulos[i] + signo * math.pi / 2,
                   self.grosores[i] * cuanto)


def dibujar(gigante, pantalla, luz, camara, tiempo):
    cuerpo = Cuerpo(gigante, camara, tiempo)
    _aurora(gigante, pantalla, luz, cuerpo, tiempo)
    _alas(gigante, pantalla, luz, cuerpo, tiempo)
    _aletas(pantalla, cuerpo, tiempo)
    _tronco(pantalla, luz, cuerpo, tiempo)
    _cristales(pantalla, luz, cuerpo, tiempo)
    _cabeza(gigante, pantalla, luz, cuerpo, tiempo)
    _poderes(gigante, pantalla, luz, camara, cuerpo)


def _aurora(gigante, pantalla, luz, cuerpo, tiempo):
    """Cintas de luz que ondean desde la cola."""
    z = cuerpo.z * gigante.tamano
    punta, angulo = cuerpo.puntos[-1], cuerpo.angulos[-1] + math.pi
    for cinta in range(5):
        lado = cinta - 2
        borde, otro = [], []
        for k in range(15):
            f = k / 14
            giro = angulo + lado * 0.2 + math.sin(tiempo * 2.2 - k * 0.42 + cinta) * 0.5 * f
            centro = _en(punta, giro, (190 - 26 * abs(lado)) * z * f)
            ancho = 11 * z * math.sin(math.pi * min(1, f + 0.12)) * (1 - 0.6 * f)
            vuelta = math.cos(tiempo * 1.7 + k * 0.5 + cinta * 2)     # se retuerce
            borde.append(_en(centro, giro + math.pi / 2, ancho * vuelta))
            otro.append(_en(centro, giro - math.pi / 2, ancho * vuelta))
        color = _entero(mezclar(VIOLETA, MAGENTA if cinta % 2 else (60, 160, 255), 0.55))
        pygame.draw.polygon(pantalla, atenuar(color, 0.28), borde + otro[::-1])
        pygame.draw.aalines(pantalla, color, False, borde)
        pygame.draw.aalines(pantalla, atenuar(color, 0.6), False, otro)
        luz.brillar(*borde[-1], color, int(10 * z) + 2, max(1, int(1.6 * z)))


def _alas(gigante, pantalla, luz, cuerpo, tiempo):
    """Dos alas de manto con nervios, que baten despacio."""
    prisa = 5 if gigante.estado == "atacando" else 2
    batir = math.sin(tiempo * prisa)
    raiz = 9
    largo = gigante.radio * cuerpo.z * 3.5
    color = _entero(mezclar(cuerpo.colores[raiz], ajustes.COLOR_GIGANTE, 0.3))
    for signo in (1, -1):
        hombro = cuerpo.borde(raiz, signo, 0.8)
        dedos = []
        for dedo in range(6):
            f = dedo / 5
            abre = 0.95 + 0.22 * batir + f * (1.25 - 0.12 * batir)
            alcance = largo * (1 - 0.62 * f ** 1.3) * (1 + 0.05 * math.sin(tiempo * 3 + dedo))
            nervio = []
            for k in range(7):
                g = k / 6
                curva = abre + 0.38 * g * g
                nervio.append(_en(hombro, cuerpo.angulos[raiz] + signo * curva, alcance * g))
            dedos.append(nervio)

        # La membrana cuelga entre las puntas, como la de un murcielago
        contorno = list(dedos[0])
        for uno, otro in zip(dedos, dedos[1:]):
            medio = ((uno[-1][0] + otro[-1][0]) / 2, (uno[-1][1] + otro[-1][1]) / 2)
            hundido = (medio[0] + (hombro[0] - medio[0]) * 0.2,
                       medio[1] + (hombro[1] - medio[1]) * 0.2)
            contorno += [hundido, otro[-1]]
        contorno.append(cuerpo.borde(raiz + 9, signo, 0.8))
        pygame.draw.polygon(pantalla, atenuar(color, 0.15), contorno)
        # Tramas paralelas al borde, cada vez mas tenues hacia el cuerpo
        for capa in (0.8, 0.6, 0.4):
            trama = [(hombro[0] + (x - hombro[0]) * capa, hombro[1] + (y - hombro[1]) * capa)
                     for x, y in contorno[6:-1]]
            brillo = 0.2 + 0.25 * max(0, math.sin(tiempo * 3 - capa * 7))
            pygame.draw.aalines(pantalla, atenuar(color, brillo), False, trama)
        for i, nervio in enumerate(dedos):
            pygame.draw.aalines(pantalla, atenuar(color, 0.95 if i == 0 else 0.55), False, nervio)
            luz.brillar(*nervio[-1], color, int(13 * cuerpo.z) + 2, max(1, int(2 * cuerpo.z)))
        pygame.draw.lines(pantalla, color, False, contorno, max(1, round(1.6 * cuerpo.z)))


def _aletas(pantalla, cuerpo, tiempo):
    """Filos cortos a los lados, que reman en ola."""
    for i in range(20, cuerpo.total - 4, 4):
        batir = 0.3 * math.sin(tiempo * 3.4 - i * 0.35)
        largo = cuerpo.grosores[i] * 1.7 + 7 * cuerpo.z
        color = cuerpo.colores[i]
        for signo in (1, -1):
            angulo = cuerpo.angulos[i] + signo * (2.15 + batir)
            hoja = [cuerpo.borde(i - 1, signo, 0.75),
                    _en(cuerpo.borde(i, signo, 0.9), angulo - signo * 0.35, largo * 0.55),
                    _en(cuerpo.borde(i, signo, 0.9), angulo, largo),
                    cuerpo.borde(min(cuerpo.total - 1, i + 2), signo, 0.75)]
            pygame.draw.polygon(pantalla, atenuar(color, 0.22), hoja)
            pygame.draw.aalines(pantalla, color, False, hoja)


def _tronco(pantalla, luz, cuerpo, tiempo):
    total, z = cuerpo.total, cuerpo.z
    puntos, grosores, colores = cuerpo.puntos, cuerpo.grosores, cuerpo.colores
    lados = [[cuerpo.borde(i, signo) for i in range(total)] for signo in (1, -1)]
    for i in range(total - 1):
        pygame.draw.polygon(pantalla, atenuar(colores[i], 0.14), (
            lados[0][i], lados[0][i + 1], lados[1][i + 1], lados[1][i]))

    # Escamas en punta de flecha, una encima de otra
    for i in range(total - 2, 1, -1):
        g = grosores[i]
        if g < 3:
            continue
        a = cuerpo.angulos[i]
        punta = _en(puntos[i], a + math.pi, g * 0.75)
        for signo in (1, -1):
            escama = (cuerpo.borde(i, signo, 0.97), _en(punta, a + signo * math.pi / 2, g * 0.38),
                      punta)
            pygame.draw.aalines(pantalla, atenuar(colores[i], 0.42 + 0.5 * cuerpo.energias[i]),
                                False, escama)

    # La doble helice que corre por dentro
    for fase, tinte in ((0, BLANCO), (math.pi, (120, 230, 255))):
        helice = []
        for i in range(total):
            vaiven = math.sin(tiempo * 5 - i * 0.55 + fase) * grosores[i] * 0.48
            helice.append(_en(puntos[i], cuerpo.angulos[i] + math.pi / 2, vaiven))
        for i in range(total - 1):
            cerca = 0.35 + 0.3 * math.cos(tiempo * 5 - i * 0.55 + fase)
            pygame.draw.aaline(pantalla, _entero(mezclar(
                atenuar(tinte, cerca), BLANCO, cuerpo.energias[i] * 0.7)), helice[i], helice[i + 1])

    # Bordes de neon: un tubo de color con un hilo claro
    ancho = max(1, round(2.6 * z))
    for lado in lados:
        for i in range(total - 1):
            pygame.draw.line(pantalla, colores[i], lado[i], lado[i + 1], ancho)
            if ancho > 2:
                pygame.draw.aaline(pantalla, mezclar(colores[i], BLANCO, 0.6),
                                   lado[i], lado[i + 1])

    # Nucleos: corazones de luz a lo largo de la espalda
    for i in range(4, total, 4):
        energia = cuerpo.energias[i]
        luz.brillar(*puntos[i], atenuar(colores[i], 0.45),
                    int(grosores[i] * (1.4 + 0.5 * energia)) + 3,
                    max(1, int(grosores[i] * 0.13)))


def _cristales(pantalla, luz, cuerpo, tiempo):
    """Fragmentos que orbitan el cuerpo: pasan por delante y por detras."""
    for k in range(12):
        i = int(6 + k * (cuerpo.total - 12) / 12)
        orbita = tiempo * (1.1 + 0.13 * (k % 4)) + k * 2.4
        lejos = cuerpo.grosores[i] + 26 * cuerpo.z
        centro = _en(cuerpo.puntos[i], cuerpo.angulos[i] + math.pi / 2, math.sin(orbita) * lejos)
        cerca = 0.5 + 0.5 * math.cos(orbita)
        tamano = (3 + 4 * cerca) * cuerpo.z
        color = atenuar(mezclar(cuerpo.colores[i], BLANCO, 0.35), 0.35 + 0.65 * cerca)
        rombo = [_en(centro, tiempo * 2 + k + j * math.pi / 2, tamano * (1.5 if j % 2 else 0.7))
                 for j in range(4)]
        pygame.draw.polygon(pantalla, color, rombo)
        luz.brillar(*centro, atenuar(color, 0.6), int(tamano * 2.5) + 2)


def _cabeza(gigante, pantalla, luz, cuerpo, tiempo):
    centro, z = cuerpo.puntos[0], cuerpo.z
    radio = gigante.radio * z * 0.9
    direccion = gigante.direccion
    color = cuerpo.colores[0]
    claro = _entero(mezclar(color, BLANCO, 0.45))
    ancho = max(1, round(2.4 * z))
    furia = gigante.estado == "atacando"
    luz.brillar(*centro, atenuar(ajustes.COLOR_GIGANTE, 0.28), min(230, int(radio * 3.4)))

    def lugar(adelante, lado):
        """Punto de la cabeza: hacia el hocico y hacia un costado."""
        return (centro[0] + (math.cos(direccion) * adelante - math.sin(direccion) * lado) * radio,
                centro[1] + (math.sin(direccion) * adelante + math.cos(direccion) * lado) * radio)

    # Halo de runas detras de la cabeza
    halo = lugar(-0.5, 0)
    for distancia, partes, sentido in ((2.0, 16, 1), (2.35, 9, -1)):
        for i in range(partes):
            a = tiempo * (1.7 if furia else 0.45) * sentido + i * VUELTA / partes
            arco = [_en(halo, a + k * VUELTA / partes * 0.14, radio * distancia)
                    for k in range(5)]
            pygame.draw.lines(pantalla, atenuar(color, 0.5), False, arco, ancho)
            if sentido > 0 and i % 2 == 0:
                pygame.draw.aalines(pantalla, atenuar(color, 0.6), True,
                                    _poligono(_en(halo, a, radio * 2.17), 3, radio * 0.12, a))

    # Cresta: cinco cuernos que se abren hacia atras
    for signo in (1, -1):
        for n, (largo, abre) in enumerate(((2.7, 0.42), (2.1, 0.8), (1.45, 1.2))):
            filo, lomo = [], []
            for k in range(9):
                f = k / 8
                adelante = -0.35 - largo * f + 0.25 * n
                lado = signo * (0.55 + abre * math.sin(f * 2.2) + 0.1 * n)
                filo.append(lugar(adelante, lado))
                lomo.append(lugar(adelante + 0.05, lado - signo * 0.24 * (1 - f)))
            cuerno = filo + lomo[::-1]
            pygame.draw.polygon(pantalla, atenuar(color, 0.3), cuerno)
            pygame.draw.aalines(pantalla, claro if n == 0 else color, True, cuerno)
            luz.brillar(*filo[-1], ajustes.COLOR_GIGANTE, int(radio * 0.3) + 2,
                        max(1, int(1.5 * z)))

    # Mandibulas con dientes, que se abren para tragar
    abre = 0.1 + 0.55 * gigante.boca + 0.03 * math.sin(tiempo * 2)
    for signo in (1, -1):
        fuera = [lugar(0.1, signo * 0.8), lugar(0.75, signo * (0.72 + abre * 0.7)),
                 lugar(1.35, signo * (0.5 + abre)), lugar(1.95, signo * (0.1 + abre * 0.75))]
        dentro = [lugar(1.4, signo * (0.2 + abre * 0.8)), lugar(0.85, signo * (0.22 + abre * 0.55)),
                  lugar(0.45, signo * 0.2)]
        pygame.draw.polygon(pantalla, atenuar(color, 0.26), fuera + dentro)
        pygame.draw.lines(pantalla, claro, True, fuera + dentro, ancho)
        for k in range(4):
            f = 0.62 + k * 0.28
            base = 0.21 + abre * (0.4 + 0.13 * k)
            diente = (lugar(f - 0.08, signo * base), lugar(f + 0.05, signo * (base - 0.2)),
                      lugar(f + 0.1, signo * base))
            pygame.draw.polygon(pantalla, BLANCO, diente)

    # Craneo facetado
    contorno = [lugar(x, y) for x, y in (
        (0.95, 0.16), (0.7, 0.45), (0.2, 0.82), (-0.35, 0.92), (-0.85, 0.55), (-0.7, 0),
        (-0.85, -0.55), (-0.35, -0.92), (0.2, -0.82), (0.7, -0.45), (0.95, -0.16))]
    pygame.draw.polygon(pantalla, atenuar(color, 0.17), contorno)
    frente = lugar(0.35, 0)
    for i in (1, 3, 5, 7, 9):
        pygame.draw.aaline(pantalla, atenuar(color, 0.6), frente, contorno[i])
    pygame.draw.lines(pantalla, color, True, contorno, ancho)
    pygame.draw.aalines(pantalla, claro, True, [lugar(x, y) for x, y in (
        (0.6, 0), (0.1, 0.2), (-0.6, 0), (0.1, -0.2))])

    # Tres pares de ojos rasgados; con furia arden
    mirada = (255, 90, 60) if furia else (140, 240, 255)
    for signo in (1, -1):
        for x, y, tamano in ((0.42, 0.42, 1), (0.08, 0.6, 0.7), (-0.24, 0.68, 0.5)):
            ojo = [lugar(x + 0.2 * tamano, signo * (y - 0.09 * tamano)),
                   lugar(x, signo * (y + 0.08 * tamano)),
                   lugar(x - 0.17 * tamano, signo * (y + 0.05 * tamano)),
                   lugar(x, signo * (y - 0.07 * tamano))]
            pygame.draw.polygon(pantalla, BLANCO, ojo)
            luz.brillar(*lugar(x, signo * y), atenuar(mirada, 0.7), int(radio * 0.36 * tamano) + 2)

    # Bigotes largos que flotan
    for signo in (1, -1):
        bigote = []
        for k in range(16):
            f = k / 15
            ola = 0.35 * math.sin(tiempo * 2.4 - k * 0.45 + signo) * f
            bigote.append(lugar(0.95 + 0.5 * math.sin(f * 2.6) - 3.2 * f * f,
                                signo * (0.3 + 1.9 * f ** 0.8 + ola)))
        pygame.draw.aalines(pantalla, atenuar(claro, 0.8), False, bigote)
        luz.brillar(*bigote[-1], (140, 240, 255), int(radio * 0.3) + 2, max(1, int(2 * z)))


def _poderes(gigante, pantalla, luz, camara, cuerpo):
    centro = cuerpo.puntos[0]
    boca = _en(centro, gigante.direccion, gigante.radio * camara.zoom * 1.2)
    presa = gigante.objetivo
    if gigante.boca > 0.2 and presa and presa.disponible:
        destino = camara.a_pantalla(*presa.posicion)
        for color, ancho in ((ajustes.COLOR_GIGANTE, 2), (BLANCO, 1), (MAGENTA, 1)):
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
