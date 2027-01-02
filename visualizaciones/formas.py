"""Figuras abstractas de luz. Cada una es una animacion que se repite.

Se dibujan una sola vez en grande y en blanco; despues se achican, se tinen del
color de cada ser vivo y se guardan. Asi dibujar uno cuesta casi nada, aunque
haya mil en pantalla."""

import colorsys
import math

import pygame

from configuracion import ajustes
from configuracion.especies import RAZAS
from visualizaciones.luz import SUMAR, atenuar, color_de_tono, mezclar

CUADROS = 20            # imagenes por animacion
LADO = 144              # tamano de la imagen maestra
CUERPO = 46             # radio de la figura dentro de ella
FINO = 2                # se dibuja al doble y se reduce, para suavizar bordes

VUELTA = math.tau
C = LADO * FINO / 2     # centro del lienzo
R = CUERPO * FINO       # radio en el lienzo


def _polar(angulo, distancia):
    return C + math.cos(angulo) * R * distancia, C + math.sin(angulo) * R * distancia


class Trazo:
    """Dos lienzos: lo que toma el color del ser vivo y lo que queda blanco."""

    def __init__(self):
        lado = LADO * FINO
        self.tinta = pygame.Surface((lado, lado))
        self.blanco = pygame.Surface((lado, lado))

    def linea(self, puntos, ancho=5, fuerza=1, cerrada=False):
        """Un tubo de neon: borde de color y un hilo blanco por dentro."""
        nivel = int(255 * fuerza)
        pygame.draw.lines(self.tinta, (nivel,) * 3, cerrada, puntos, ancho)
        for punto in puntos:
            pygame.draw.circle(self.tinta, (nivel,) * 3, punto, ancho / 2 - 0.5)
        if ancho >= 4:
            pygame.draw.lines(self.blanco, (int(nivel * 0.8),) * 3, cerrada, puntos, 2)

    def relleno(self, puntos, fuerza):
        pygame.draw.polygon(self.tinta, (int(255 * fuerza),) * 3, puntos)

    def punto(self, lugar, radio, blancura=1):
        pygame.draw.circle(self.tinta, (255, 255, 255), lugar, radio)
        pygame.draw.circle(self.blanco, (int(255 * blancura),) * 3, lugar, radio * 0.6)


# --- Criaturas ---
# `n` es la simetria heredada y `f` el avance de la animacion, de 0 a 1.
# Al llegar a 1 la figura coincide con la del 0, para que no se note el salto.

def poligonos(t, n, f):
    """Poligonos anidados que giran en sentidos opuestos."""
    for capa, tamano in enumerate((1, 0.66, 0.34)):
        giro = (f if capa % 2 == 0 else -f) * VUELTA / n
        puntos = [_polar(giro + i * VUELTA / n, tamano) for i in range(n)]
        if capa == 0:
            t.relleno(puntos, 0.05)
        t.linea(puntos, 5 - capa, 1 - capa * 0.12, True)
        if capa < 2:
            for punto in puntos:
                t.punto(punto, 8 - capa * 2)


def rosa(t, n, f):
    """Flor matematica cuyos petalos respiran."""
    aire = 0.10 * math.sin(f * VUELTA)
    giro = f * VUELTA / n
    for tamano, base, sentido in ((1, 0.30 + aire, 1), (0.5, 0.35 - aire, -1)):
        puntos = []
        for i in range(120):
            a = i / 120 * VUELTA
            petalo = base + (1 - base) * abs(math.cos(a * n / 2))
            puntos.append(_polar(a + giro * sentido, tamano * petalo))
        t.relleno(puntos, 0.12 if tamano == 1 else 0.3)
        t.linea(puntos, 5, 1, True)
    t.punto((C, C), 9)


def constelacion(t, n, f):
    """Estrellas unidas por hilos."""
    fuera = [_polar((i + f) * VUELTA / n, 1) for i in range(n)]
    dentro = [
        _polar((i + 0.5 - f) * VUELTA / n, 0.5 + 0.08 * math.sin(f * VUELTA)) for i in range(n)]
    for i in range(n):
        t.linea((fuera[i], fuera[(i + 1) % n]), 3, 0.6)
        t.linea((dentro[i], dentro[(i + 2) % n]), 3, 0.8)
        cerca = min(dentro, key=lambda p: math.dist(p, fuera[i]))
        t.linea((fuera[i], cerca), 3, 0.5)
    for punto in fuera:
        t.punto(punto, 10)
    for punto in dentro:
        t.punto(punto, 7)


def espiral(t, n, f):
    """Galaxia de puntos."""
    brazos = 2 + n % 4
    for brazo in range(brazos):
        for i in range(15):
            d = i / 14
            a = (brazo + f) * VUELTA / brazos - d * (2.2 + n * 0.22)
            t.punto(_polar(a, 0.12 + 0.88 * d), 9.5 - 5.5 * d, 1 - 0.5 * d)


def nudo(t, n, f):
    """Una sola linea que se cruza a si misma sin fin."""
    vueltas = 2 if n % 2 else 3
    petalos = n if n % vueltas else n + 1
    puntos = []
    for i in range(170):
        u = i / 170 * VUELTA * vueltas
        d = 0.62 + (0.33 + 0.05 * math.sin(f * VUELTA)) * math.cos(u * petalos / vueltas)
        puntos.append(_polar(u + f * VUELTA / petalos, d))
    t.linea(puntos, 5, 0.95, True)
    # Una chispa por petalo recorre el nudo
    for i in range(petalos):
        t.punto(puntos[int((i + f) * 170 / petalos) % 170], 6)


def anillos(t, n, f):
    """Arcos concentricos partidos, como un radar."""
    for capa, tamano in enumerate((1, 0.7, 0.4)):
        partes = max(2, n - capa)
        giro = (f if capa % 2 == 0 else -f) * VUELTA / partes
        for i in range(partes):
            inicio = giro + i * VUELTA / partes
            arco = VUELTA / partes * 0.62
            puntos = [_polar(inicio + arco * k / 9, tamano) for k in range(10)]
            t.linea(puntos, 7 - capa, 1)
            if capa == 0:
                t.punto(puntos[-1], 7)
    t.punto((C, C), 6 + 3 * math.sin(f * VUELTA) ** 2)


# --- Las especies que aparecen durante la partida ---

def mariposa(t, n, f):
    """Pares de alas que se abren y se cierran."""
    abre = 0.75 + 0.25 * math.cos(f * VUELTA)
    for lado in (1, -1):
        for base, largo in ((0.95, 1), (2.15, 0.72)):
            ala = []
            for k in range(22):
                u = k / 21 * VUELTA
                a = base * lado * abre + math.sin(u) * 0.42
                ala.append(_polar(a, largo * (0.1 + 0.45 * (1 - math.cos(u)))))
            t.relleno(ala, 0.16)
            t.linea(ala, 5, 1, True)
            t.punto(_polar(base * lado * abre, largo * 0.62), 5 + n * 0.5)
    t.linea([_polar(0, 0.5), (C, C), _polar(math.pi, 0.55)], 7)
    for lado in (0.35, -0.35):
        t.linea([_polar(0, 0.45), _polar(lado, 0.95)], 3, 0.7)


def helice(t, n, f):
    """Dos hebras trenzadas que corren sin parar."""
    for hebra in (0, math.pi):
        puntos = []
        for k in range(40):
            u = k / 39 * 2 - 1
            ola = math.sin(u * (2.5 + n * 0.3) - f * VUELTA + hebra)
            puntos.append((C + u * R, C + ola * R * 0.5 * (1 - 0.45 * u * u)))
        t.linea(puntos, 6, 1)
        t.punto(puntos[0], 8)
        t.punto(puntos[-1], 8)
    for k in range(4, 38, 5):
        u = k / 39 * 2 - 1
        ola = math.sin(u * (2.5 + n * 0.3) - f * VUELTA) * R * 0.5 * (1 - 0.45 * u * u)
        t.linea(((C + u * R, C + ola), (C + u * R, C - ola)), 3, 0.55)


def corona(t, n, f):
    """Un anillo de llamas alrededor de un vacio."""
    puntas = n + 3
    fuera = []
    for i in range(puntas * 8):
        a = i / (puntas * 8) * VUELTA
        filo = 1 - abs(math.sin(a * puntas / 2 + f * math.pi))
        fuera.append(_polar(a + 0.16 * filo, 0.56 + 0.44 * filo ** 1.6))
    t.linea(fuera, 5, 1, True)
    t.linea([_polar(i / 30 * VUELTA, 0.46) for i in range(30)], 6, 0.9, True)
    t.linea([_polar(-f * VUELTA / 3 + i * VUELTA / 3, 0.28) for i in range(3)], 5, 1, True)
    t.punto((C, C), 6)


def prisma(t, n, f):
    """Un cristal alambrico que da vueltas."""
    lados = 3 + n % 3
    giro = f * VUELTA / lados
    caras = []
    for altura, tamano in ((-0.62, 0.72), (0.62, 0.72)):
        cara = []
        for i in range(lados):
            a = giro + i * VUELTA / lados
            cara.append((C + math.cos(a) * R * tamano,
                         C + (altura + math.sin(a) * 0.26) * R))
        caras.append(cara)
        t.relleno(cara, 0.2)
        t.linea(cara, 5, 1, True)
    for arriba, abajo in zip(*caras):
        t.linea((arriba, abajo), 4, 0.8)
        t.punto(arriba, 6)
        t.punto(abajo, 6)
    t.punto((C, C), 10)


def medusa(t, n, f):
    """Una cupula que late y arrastra hilos."""
    late = 0.08 * math.sin(f * VUELTA)
    cupula = [_polar(-math.pi / 2 * 1.15 + k / 20 * math.pi * 1.15, 0.95 + late)
              for k in range(21)]
    cupula = [(x - R * 0.1, y) for x, y in cupula]
    t.relleno(cupula, 0.16)
    t.linea(cupula, 6, 1, True)
    for i in range(n):
        alto = (i / (n - 1) * 2 - 1) * 0.72
        hilo = []
        for k in range(9):
            g = k / 8
            ola = math.sin(g * 5 - f * VUELTA + i) * 0.09 * g
            hilo.append((C + R * (0.16 - 1.1 * g), C + R * (alto * (1 - 0.3 * g) + ola)))
        t.linea(hilo, 4, 0.75)
    for i in (-1, 0, 1):
        t.punto((C + R * 0.5, C + R * 0.3 * i), 7)


def copo(t, n, f):
    """Un copo de nieve que se ramifica."""
    for i in range(n):
        a = (i + f) * VUELTA / n
        t.linea(((C, C), _polar(a, 1)), 5, 1)
        for lejos, largo in ((0.45, 0.24), (0.72, 0.2)):
            x, y = _polar(a, lejos)
            for lado in (0.9, -0.9):
                t.linea(((x, y), (x + math.cos(a + lado) * R * largo,
                                  y + math.sin(a + lado) * R * largo)), 4, 0.85)
        t.punto(_polar(a, 1), 7)
    t.punto((C, C), 10)


# --- Depredadores: angulos y filos ---

def estrella(t, n, f):
    """Cristal de puntas largas que se abren y se cierran."""
    abre = 0.06 * math.sin(f * VUELTA)
    for tamano, hueco, sentido, ancho in ((1, 0.36 + abre, 1, 6), (0.62, 0.3 - abre, -1, 4)):
        giro = sentido * f * VUELTA / n
        puntos = []
        for i in range(n):
            puntos.append(_polar(giro + i * VUELTA / n, tamano))
            puntos.append(_polar(giro + (i + 0.5) * VUELTA / n, tamano * hueco))
        t.relleno(puntos, 0.22)
        t.linea(puntos, ancho, 1, True)
    for i in range(n):
        t.punto(_polar((i + f) * VUELTA / n, 1), 6)
    t.punto((C, C), 11)


def vortice(t, n, f):
    """Cuchillas curvas que giran alrededor de un ojo."""
    for i in range(n):
        a = (i + f) * VUELTA / n
        filo = [_polar(a + 0.95 * (k / 9) ** 1.4, 0.24 + 0.76 * k / 9) for k in range(10)]
        lomo = [_polar(a + 0.6 + 0.35 * (k / 9) ** 2, 0.24 + 0.76 * k / 9) for k in range(10)]
        cuchilla = filo + lomo[::-1]
        t.relleno(cuchilla, 0.28)
        t.linea(cuchilla, 4, 1, True)
        t.punto(filo[-1], 6)
    t.linea([_polar(i / 30 * VUELTA, 0.22) for i in range(30)], 5, 1, True)
    t.punto((C, C), 8 + 3 * math.sin(f * VUELTA) ** 2)


def fortaleza(t, n, f):
    """El coloso: placas gruesas que giran despacio alrededor de un nucleo."""
    for i in range(n):
        a = (i + f) * VUELTA / n
        medio = VUELTA / n * 0.42
        placa = [_polar(a - medio, 0.98), _polar(a, 1.06), _polar(a + medio, 0.98),
                 _polar(a + medio * 0.8, 0.74), _polar(a - medio * 0.8, 0.74)]
        t.relleno(placa, 0.4)
        t.linea(placa, 6, 1, True)
        t.punto(_polar(a, 0.9), 6)
    for tamano, sentido in ((0.6, -1), (0.34, 1)):
        giro = sentido * f * VUELTA / n
        puntos = [_polar(giro + i * VUELTA / n, tamano) for i in range(n)]
        t.relleno(puntos, 0.25)
        t.linea(puntos, 6, 1, True)
    t.punto((C, C), 12)


def rayo(t, n, f):
    """La centella: filos quebrados, finos como relampagos."""
    puntas = max(3, n // 2 + 1)
    for i in range(puntas):
        a = (i + f) * VUELTA / puntas
        quiebre = [_polar(a, 0.14), _polar(a + 0.42, 0.42), _polar(a + 0.1, 0.55),
                   _polar(a + 0.5, 1.05)]
        t.linea(quiebre, 6, 1)
        t.linea([_polar(a + 0.12, 0.2), _polar(a + 0.6, 0.45), _polar(a + 0.5, 1.05)], 3, 0.7)
    t.linea([_polar(i / 3 * VUELTA - f * VUELTA / 3, 0.26) for i in range(3)], 5, 1, True)
    t.punto((C, C), 8)


FIGURAS = {
    "poligonos": poligonos, "rosa": rosa, "constelacion": constelacion,
    "espiral": espiral, "nudo": nudo, "anillos": anillos,
    "mariposa": mariposa, "helice": helice, "corona": corona, "prisma": prisma,
    "medusa": medusa, "copo": copo,
    "estrella": estrella, "vortice": vortice, "fortaleza": fortaleza, "rayo": rayo,
}


# Estas tienen cabeza y cola: se giran hacia donde nadan
CON_FRENTE = {"mariposa", "helice", "medusa"}


# --- Plantas ---
# `variante` cambia un poco cada ejemplar y `madurez` va de 0 a 1

def racimo(t, variante, madurez):
    """Puntos en espiral, como una flor vista desde arriba."""
    for i in range(5 + int(16 * madurez)):
        d = math.sqrt(i / (5 + 16 * madurez))
        t.punto(_polar(variante * 1.3 + i * 2.39996, d), 9 - 3 * d, 0.35)


def helecho(t, variante, madurez):
    """Frondas que se ramifican, cada vez mas finas."""
    frondas = 5 + variante % 2
    for i in range(frondas):
        a = variante + i * VUELTA / frondas
        tallo = [_polar(a + 0.5 * (k / 8) ** 2, k / 8) for k in range(9)]
        t.linea(tallo, 4, 0.8)
        for k in range(2, 3 + int(6 * madurez)):
            x, y = tallo[min(8, k)]
            largo = R * 0.34 * (1.15 - k / 9)
            for lado in (1, -1):
                b = a + 0.6 * (k / 8) + lado * 0.95
                t.linea(((x, y), (x + math.cos(b) * largo, y + math.sin(b) * largo)), 3, 0.65)


def loto(t, variante, madurez):
    """Dos coronas de petalos que se abren al madurar."""
    for corona, (tamano, petalos) in enumerate(((1, 6), (0.58, 6))):
        tamano *= 0.6 + 0.4 * madurez
        for i in range(petalos):
            a = variante * 0.4 + (i + corona * 0.5) * VUELTA / petalos
            ancho = 0.3 * (0.5 + 0.5 * madurez)
            petalo = [_polar(a, 0.2), _polar(a - ancho, tamano * 0.6), _polar(a, tamano),
                      _polar(a + ancho, tamano * 0.6)]
            t.relleno(petalo, 0.1)
            t.linea(petalo, 3, 0.75, True)
    t.punto((C, C), 9)


def cactus(t, variante, madurez):
    """Estrella con costillas y espinas."""
    lados = 6 + variante % 3
    for capa in range(1, 2 + int(3 * madurez)):
        d = 0.24 * capa
        puntos = []
        for i in range(lados * 2):
            puntos.append(_polar(variante + i * math.pi / lados, d if i % 2 == 0 else d * 0.68))
        t.linea(puntos, 5, 1, True)
    for i in range(lados):
        a = variante + i * VUELTA / lados
        borde = 0.24 * (1 + int(3 * madurez))
        for abre in (-0.16, 0, 0.16):
            t.linea((_polar(a, borde * 0.92), _polar(a + abre, borde + 0.24)), 3, 0.75)
        t.punto(_polar(a, borde), 6)


def espora(t, variante, madurez):
    """Una capsula redonda rodeada de esporas con tallo."""
    t.linea([_polar(i / 28 * VUELTA, 0.4) for i in range(28)], 6, 1, True)
    cantidad = 5 + int(6 * madurez)
    for i in range(cantidad):
        a = variante + i * VUELTA / cantidad
        lejos = 0.72 + 0.25 * ((i * 7 + variante) % 3) / 2
        t.linea((_polar(a, 0.42), _polar(a, lejos)), 3, 0.6)
        t.punto(_polar(a, lejos), 9)
    for i in range(3):
        t.punto(_polar(variante * 2 + i * VUELTA / 3, 0.18), 8)


FIGURAS_DE_PLANTAS = {
    "racimo": racimo, "helecho": helecho, "loto": loto, "cactus": cactus, "espora": espora,
}


class Formas:
    MEMORIA = 90_000_000        # bytes de imagenes guardadas antes de limpiar

    def __init__(self):
        self.maestras = {}
        self.chicas = {}
        self.listas = {}
        self.degradados = {}
        self.memoria = 0

    def maestra(self, forma, n, cuadro):
        clave = forma, n, cuadro
        if clave not in self.maestras:
            trazo = Trazo()
            if forma in FIGURAS_DE_PLANTAS:
                FIGURAS_DE_PLANTAS[forma](trazo, n, cuadro / 5)
            else:
                FIGURAS[forma](trazo, n, cuadro / CUADROS)
            tinta = pygame.transform.smoothscale(trazo.tinta, (LADO, LADO))
            blanco = pygame.transform.smoothscale(trazo.blanco, (LADO, LADO))
            # Tres capas: nucleo casi blanco, borde de color y un halo que se
            # desvanece. El de las plantas es mas corto, para que no compitan
            es_planta = forma in FIGURAS_DE_PLANTAS
            nucleo = (150 if es_planta else 255,) * 3
            blanco.fill(nucleo, special_flags=pygame.BLEND_RGB_MULT)
            capas = ((6, 90),) if es_planta else ((5, 120), (10, 130), (18, 110))
            if forma == "poligonos":        # sus lineas juntas se empastan con mucho halo
                capas = ((5, 60), (12, 90))
            figura = tinta.copy()
            for reduccion, fuerza in capas:
                lado = LADO // reduccion
                halo = pygame.transform.smoothscale(figura, (lado, lado))
                halo = pygame.transform.smoothscale(halo, (LADO, LADO))
                halo.fill((fuerza,) * 3, special_flags=pygame.BLEND_RGB_MULT)
                tinta.blit(halo, (0, 0), special_flags=SUMAR)
            self.maestras[clave] = tinta, blanco
        return self.maestras[clave]

    def degradado(self, color, cuadro, lado, evolucion):
        """Colores que recorren el cuerpo: giran con la animacion. Cuanto mas
        evolucionado el linaje, mas tornasol."""
        clave = color, cuadro // 2, evolucion
        chico = self.degradados.get(clave)
        if chico is None:
            fuerza = max(color) / 255
            tono = colorsys.rgb_to_hsv(*color)[0]
            base = mezclar((0, 0, 0), color, 1 / max(fuerza, 0.01))     # a pleno brillo
            abanico = (0.035, 0.07, 0.14)[evolucion]
            chico = pygame.Surface((12, 12))
            for px in range(12):
                for py in range(12):
                    dx, dy = px - 5.5, py - 5.5
                    onda = math.sin(math.atan2(dy, dx) + math.hypot(dx, dy) * 0.45
                                    - cuadro // 2 * VUELTA / (CUADROS // 2))
                    vivo = color_vivo(tono + abanico * onda, 0.9 * evolucion * (onda > 0.55))
                    # Conserva la palidez del miedo y el color propio de la raza
                    chico.set_at((px, py), atenuar(mezclar(base, vivo, 0.75), fuerza))
            if len(self.degradados) > 3000:
                self.degradados.clear()
            self.degradados[clave] = chico
        return pygame.transform.smoothscale(chico, (lado, lado))

    def imagen(self, forma, n, cuadro, radio, color, evolucion=None):
        """La figura lista para dibujar, con `radio` en pixeles de pantalla.
        Con `evolucion` (de 0 a 2) su color es un degradado en movimiento."""
        # Escalones de tamano: 3, 4, 5... y mas separados al crecer
        if radio > 12:
            radio = round(radio / 2) * 2 if radio < 30 else round(radio / 5) * 5
        else:
            radio = max(2, round(radio))
            if radio < 8 and forma in FIGURAS:
                cuadro -= cuadro % 2    # de lejos no se nota la diferencia
        clave = forma, n, cuadro, radio, color, evolucion
        lista = self.listas.get(clave)
        if lista is None:
            if self.memoria > self.MEMORIA:
                self.listas.clear()
                self.chicas.clear()
                self.memoria = 0
            lado = max(6, int(LADO * radio / CUERPO))
            chica = self.chicas.get(clave[:4])
            if chica is None:
                tinta, blanco = self.maestra(forma, n, cuadro)
                chica = (pygame.transform.smoothscale(tinta, (lado, lado)),
                         pygame.transform.smoothscale(blanco, (lado, lado)))
                self.chicas[clave[:4]] = chica
                self.memoria += lado * lado * 8
            lista = chica[0].copy()
            if evolucion is None or radio < 5:
                lista.fill(color, special_flags=pygame.BLEND_RGB_MULT)
            else:
                lista.blit(self.degradado(color, cuadro, lado, evolucion), (0, 0),
                           special_flags=pygame.BLEND_RGB_MULT)
            # El nucleo se apaga junto con el color
            nucleo = chica[1]
            if max(color) < 230:
                nucleo = nucleo.copy()
                nucleo.fill((max(color),) * 3, special_flags=pygame.BLEND_RGB_MULT)
            lista.blit(nucleo, (0, 0), special_flags=SUMAR)
            self.listas[clave] = lista
            self.memoria += lado * lado * 4
        return lista

    PASO_DE_GIRO = 12       # grados entre una imagen girada y la siguiente

    def girada(self, forma, n, cuadro, radio, color, evolucion, direccion):
        """Como `imagen`, pero mirando hacia `direccion` si la figura tiene frente."""
        derecha = self.imagen(forma, n, cuadro, radio, color, evolucion)
        if forma not in CON_FRENTE:
            return derecha
        paso = round(math.degrees(direccion) / self.PASO_DE_GIRO) % (360 // self.PASO_DE_GIRO)
        clave = forma, n, cuadro // 2, derecha.get_width(), color, evolucion, paso
        giro = self.listas.get(clave)
        if giro is None:
            giro = pygame.transform.rotate(derecha, -paso * self.PASO_DE_GIRO)
            lado, sobra = derecha.get_width(), giro.get_width() - derecha.get_width()
            if sobra > 1:       # las esquinas quedan vacias al girar
                giro = giro.subsurface((sobra // 2, sobra // 2, lado, lado)).copy()
            self.listas[clave] = giro
            self.memoria += lado * lado * 4
        return giro


PALETA = {}
COLORES_DE_DEPREDADOR = {"coloso": ajustes.COLOR_DEPREDADOR, "centella": ajustes.COLOR_CENTELLA}


def color_de_raza(raza, familia=0):
    """El color tipico de una raza; las presas tienen dos familias."""
    if raza in COLORES_DE_DEPREDADOR:
        return COLORES_DE_DEPREDADOR[raza]
    minimo, maximo = RAZAS[raza].tonos
    return color_vivo(minimo + (maximo - minimo) * (0.75 if familia else 0.25))


def color_vivo(tono, miedo=0):
    """El azul puro se ve oscuro sobre negro: se aclara un poco."""
    azul = max(0, 1 - abs(tono - 0.66) / 0.1)
    return color_de_tono(tono, 1 - 0.3 * azul - 0.2 * miedo)


def color_de(organismo):
    """Cada familia tiene su color, que cambia poco a poco al heredarse.
    Se apaga y titila con el hambre, palidece con el miedo y destella al comer o
    dividirse."""
    if organismo.especie == "luminaria":
        return atenuar(ajustes.COLOR_LUMINARIA, max(1, round(organismo.vida * 4)) / 4)
    if organismo.especie == "superdepredador":
        return ajustes.COLOR_GIGANTE
    brillo = 0.35 + 0.65 * organismo.vida / 100
    if organismo.energia < 40:
        # Cada vez mas apagada, y titila despacio como una lampara sin aceite
        hambre = 1 - organismo.energia / 40
        brillo *= 1 - 0.45 * hambre + 0.2 * hambre * math.sin(organismo.edad * 4)
    brillo *= (ajustes.BRILLO_PRESAS if organismo.especie == "criatura"
               else ajustes.BRILLO_DEPREDADORES)
    brillo = max(brillo, organismo.pulso) * (1 - 0.8 * organismo.camuflaje)
    # Pocos niveles distintos, para reutilizar las imagenes ya tenidas
    nivel = max(1, min(5, round(brillo * 5)))
    if organismo.infeccion > 0:
        clave = -2, 0, nivel        # la plaga le roba su color
    elif organismo.especie == "depredador":
        clave = organismo.raza, 0, nivel
    else:
        clave = round(organismo.tono * 48), round(organismo.miedo * 2), nivel
    color = PALETA.get(clave)
    if color is None:
        tono, miedo, _ = clave
        if tono == -2:
            base = ajustes.COLOR_PLAGA
        else:
            base = COLORES_DE_DEPREDADOR.get(tono) or color_vivo(tono / 48, miedo / 2)
        color = PALETA[clave] = atenuar(base, nivel / 5)
    return color


def evolucion_de(organismo):
    """0, 1 o 2 segun las generaciones de su linaje."""
    return 2 if organismo.generacion >= 8 else 1 if organismo.generacion >= 4 else 0
