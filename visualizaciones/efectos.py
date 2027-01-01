"""Estelas, chispas y polvo."""

import math
import random

import pygame

from configuracion import ajustes
from visualizaciones.luz import atenuar, color_de_tono, mezclar


class Estelas:
    """La luz que deja cada ser vivo. Es una sola capa que se apaga poco a poco,
    asi que cuesta lo mismo con diez que con mil."""

    def __init__(self, tamano):
        # A mitad de tamano: es mas rapido y al ampliarla queda difusa
        self.capa = pygame.Surface((tamano[0] // 2, tamano[1] // 2))
        self.anteriores = {}        # ser vivo -> su ultimo punto y cuantos trazos lleva
        self.vista = None
        self.resto = (0, 0)
        self.espera_resta = 0
        self.tintas = {}
        self.tenue = 1
        self.cuadro = 0

    def acomodar(self, camara):
        """Si la camara se mueve, la luz ya dibujada se mueve con el mundo."""
        vista = camara.x, camara.y, camara.zoom
        if self.vista and vista != self.vista:
            if camara.zoom != self.vista[2]:
                proporcion = camara.zoom / self.vista[2]
                ancho, alto = self.capa.get_size()
                # Recorta lo que se seguira viendo y lo ajusta al zoom nuevo
                dx = (camara.x - self.vista[0]) * self.vista[2] / 2
                dy = (camara.y - self.vista[1]) * self.vista[2] / 2
                nueva = pygame.transform.smoothscale(
                    self.capa, (max(1, int(ancho * proporcion)), max(1, int(alto * proporcion)))
                ) if proporcion < 2 else None
                self.capa.fill((0, 0, 0))
                if nueva:
                    self.capa.blit(nueva, (
                        ancho / 2 - (ancho / 2 + dx) * proporcion,
                        alto / 2 - (alto / 2 + dy) * proporcion))
                self.resto = (0, 0)
            else:
                dx = (self.vista[0] - camara.x) * camara.zoom / 2 + self.resto[0]
                dy = (self.vista[1] - camara.y) * camara.zoom / 2 + self.resto[1]
                entero = round(dx), round(dy)
                self.resto = dx - entero[0], dy - entero[1]
                if entero != (0, 0):
                    copia = self.capa.copy()
                    self.capa.fill((0, 0, 0))
                    self.capa.blit(copia, entero)
        self.vista = vista

    def actualizar(self, visibles, camara, dt):
        queda = int(255 * math.exp(-dt * 2.2 / ajustes.SEGUNDOS_DE_ESTELA))
        self.capa.fill((queda, queda, queda), special_flags=pygame.BLEND_RGB_MULT)
        # Multiplicar redondea y nunca llega a negro; restar lo termina
        self.espera_resta += dt
        if self.espera_resta >= 0.035:
            self.espera_resta = 0
            self.capa.fill((1, 1, 1), special_flags=pygame.BLEND_RGB_SUB)

        # Cada tanto se difumina: la estela se abre como humo de luz
        self.cuadro += 1
        if self.cuadro % 9 == 0 and camara.zoom > 0.6:
            ancho, alto = self.capa.get_size()
            chica = pygame.transform.smoothscale(self.capa, (ancho // 2, alto // 2))
            pygame.transform.smoothscale(chica, (ancho, alto), self.capa)

        ox, oy = camara.origen()
        z = camara.zoom / 2
        # De lejos las estelas se atenuan, para que se distinga quien las deja
        tenue = min(1, 0.35 + 0.75 * camara.zoom)
        if tenue != self.tenue:
            self.tenue = tenue
            self.tintas.clear()
        anteriores, nuevos = self.anteriores, {}
        for organismo in visibles:
            x, y = organismo.posicion
            antes = anteriores.get(organismo)
            if antes is None:
                nuevos[organismo] = x, y, 0
                continue
            ax, ay, trazos = antes
            raza = getattr(organismo, "raza", None)
            # Espera a avanzar un poco: cada estela tiene su propio ritmo
            if abs(x - ax) + abs(y - ay) < self.PASOS.get(raza, 2):
                nuevos[organismo] = antes
                continue
            nuevos[organismo] = x, y, trazos + 1
            color = organismo.color
            if color not in self.tintas:
                self.tintas[color] = (
                    atenuar(color, 0.38 * tenue),
                    atenuar(mezclar(color, (255, 255, 255), 0.15), tenue))
            suave, viva = self.tintas[color]
            self.ESTILOS.get(raza, Estelas.cinta)(
                self, ((ax - ox) * z, (ay - oy) * z), ((x - ox) * z, (y - oy) * z),
                organismo.radio * z, suave, viva, trazos)
        self.anteriores = nuevos

    # --- Una estela por raza, para reconocerlas de lejos ---

    def cinta(self, desde, hasta, ancho, suave, viva, trazos):
        """Errante: una cinta ancha con un hilo vivo en el centro."""
        linea = pygame.draw.line
        if ancho > 2:
            linea(self.capa, suave, desde, hasta, int(ancho))
            if ancho > 5:
                pygame.draw.circle(self.capa, suave, hasta, ancho / 2)
        linea(self.capa, viva, desde, hasta, max(1, int(ancho * 0.3)))

    def polvo(self, desde, hasta, ancho, suave, viva, trazos):
        """Versatil: polvo de estrellas que se dispersa."""
        pygame.draw.line(self.capa, atenuar(suave, 0.6), desde, hasta, 1)
        for _ in range(3 if ancho > 3 else 1):
            lugar = (hasta[0] + random.gauss(0, ancho * 0.55),
                     hasta[1] + random.gauss(0, ancho * 0.55))
            pygame.draw.circle(self.capa, viva, lugar, max(1, ancho * random.uniform(0.05, 0.2)))

    def anillos(self, desde, hasta, ancho, suave, viva, trazos):
        """Devota: una cadena de anillos, como burbujas."""
        pygame.draw.line(self.capa, suave, desde, hasta, 1)
        pygame.draw.circle(self.capa, viva, hasta,
                           max(1.5, ancho * (0.55 if trazos % 2 else 0.34)),
                           max(1, int(ancho * 0.14)))

    def surcos(self, desde, hasta, ancho, suave, viva, trazos):
        """Coloso: dos surcos pesados, con brasas en medio."""
        dx, dy = hasta[0] - desde[0], hasta[1] - desde[1]
        largo = math.hypot(dx, dy) or 1
        nx, ny = -dy / largo * ancho * 0.6, dx / largo * ancho * 0.6
        for lado in (1, -1):
            pygame.draw.line(self.capa, viva, (desde[0] + nx * lado, desde[1] + ny * lado),
                             (hasta[0] + nx * lado, hasta[1] + ny * lado),
                             max(1, int(ancho * 0.22)))
        if trazos % 4 == 0:
            f = random.uniform(-0.5, 0.5)
            pygame.draw.circle(self.capa, suave, (hasta[0] + nx * f, hasta[1] + ny * f),
                               max(1, ancho * 0.2))

    def rayo(self, desde, hasta, ancho, suave, viva, trazos):
        """Centella: un relampago en zigzag."""
        dx, dy = hasta[0] - desde[0], hasta[1] - desde[1]
        largo = math.hypot(dx, dy) or 1
        lado = (1 if trazos % 2 else -1) * max(1.5, ancho * 0.55)
        medio = ((desde[0] + hasta[0]) / 2 - dy / largo * lado,
                 (desde[1] + hasta[1]) / 2 + dx / largo * lado)
        pygame.draw.lines(self.capa, viva, False, (desde, medio, hasta), max(1, int(ancho * 0.2)))
        if trazos % 3 == 0:
            pygame.draw.line(self.capa, suave, medio, (
                medio[0] - dy / largo * lado * 1.6, medio[1] + dx / largo * lado * 1.6), 1)

    PASOS = {"versatil": 6, "devota": 15, "coloso": 3, "centella": 11}
    ESTILOS = {"versatil": polvo, "devota": anillos, "coloso": surcos, "centella": rayo}


class Fragmentos:
    """Pedazos de la figura que salen girando cuando alguien muere."""

    MAXIMO = 260

    def __init__(self):
        self.lista = []     # [x, y, vx, vy, angulo, giro, edad, duracion, tamano, puntas, color]

    def estallar(self, ser, color):
        cantidad = min(6 + ser.simetria, self.MAXIMO - len(self.lista))
        for i in range(cantidad):
            a = i / max(1, cantidad) * math.tau + random.uniform(-0.3, 0.3)
            rapidez = random.uniform(25, 75)
            self.lista.append([
                ser.posicion.x + math.cos(a) * ser.radio * 0.6,
                ser.posicion.y + math.sin(a) * ser.radio * 0.6,
                math.cos(a) * rapidez, math.sin(a) * rapidez, a, random.uniform(-6, 6),
                0, random.uniform(1, 2.2), ser.radio * random.uniform(0.3, 0.65),
                random.choice((2, 2, 3, 4)), color])

    def actualizar(self, dt):
        freno = math.exp(-1.3 * dt)
        for f in self.lista:
            f[0] += f[2] * dt
            f[1] += f[3] * dt
            f[2] *= freno
            f[3] *= freno
            f[4] += f[5] * dt
            f[6] += dt
        self.lista = [f for f in self.lista if f[6] < f[7]]

    def dibujar(self, pantalla, luz, camara):
        ox, oy = camara.origen()
        z = camara.zoom
        for x, y, _, _, angulo, _, edad, duracion, tamano, puntas, color in self.lista:
            x, y, queda = (x - ox) * z, (y - oy) * z, 1 - edad / duracion
            radio = tamano * z * (0.4 + 0.6 * queda)
            if not (-60 < x < camara.tamano[0] + 60 and -60 < y < camara.tamano[1] + 60):
                continue
            tinte = mezclar(atenuar(color, queda), (255, 255, 255), 0.5 * queda * queda)
            figura = [(x + math.cos(angulo + k * math.tau / puntas) * radio,
                       y + math.sin(angulo + k * math.tau / puntas) * radio)
                      for k in range(puntas)]
            pygame.draw.lines(pantalla, tinte, puntas > 2, figura, 2 if radio > 8 else 1)
            luz.brillar(x, y, atenuar(color, queda * 0.5), max(3, int(radio * 1.5)))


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
            ax, ay = ambiente.corriente(p[0], p[1])
            p[0] += (p[2] + ax) * dt
            p[1] += (p[3] + ay) * dt
            p[2] *= freno
            p[3] *= freno
            p[4] += dt
        self.lista = [p for p in self.lista if p[4] < p[5]]

    def dibujar(self, luz, camara):
        ox, oy = camara.origen()
        z = camara.zoom
        radio = max(2, min(7, round(5 * z)))
        for x, y, _, _, edad, duracion, color in self.lista:
            luz.brillar((x - ox) * z, (y - oy) * z, atenuar(color, 1 - edad / duracion),
                        radio, 1)


class Polvo:
    """Motas del fondo. Al moverse dejan ver por donde va la corriente, y al
    mover la camara se desplazan menos que lo demas: dan profundidad."""

    CANTIDAD = 170

    def __init__(self):
        self.motas = [
            [random.random() * 2000, random.random() * 2000, random.uniform(0, math.tau),
             random.uniform(0.3, 0.8)]
            for _ in range(self.CANTIDAD)
        ]

    def dibujar(self, luz, camara, ambiente, dt):
        ancho, alto = camara.tamano
        ox, oy = camara.origen()
        cerca = color_de_tono(0.95)
        color = mezclar(atenuar(cerca, 0.55), (40, 110, 130), ambiente.luz * 0.7)
        for mota in self.motas:
            lejania = mota[3]
            x = (mota[0] - ox * camara.zoom * lejania) % ancho
            y = (mota[1] - oy * camara.zoom * lejania) % alto
            ax, ay = ambiente.corriente(ox + x / camara.zoom, oy + y / camara.zoom)
            mota[0] += ax * dt * 1.5
            mota[1] += ay * dt * 1.5
            fuerza = lejania * (0.8 + 0.4 * math.sin(ambiente.tiempo * 0.8 + mota[2]))
            luz.brillar(x, y, atenuar(color, fuerza), 4, 1)
