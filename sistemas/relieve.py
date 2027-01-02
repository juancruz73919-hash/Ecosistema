"""El relieve: cuevas, tuneles y muros de cristal.

Es una tabla de casillas. Lo solido frena a los seres vivos y tapa la vista, pero
el olor lo atraviesa. Por las bocas de las cuevas no cabe un coloso."""

import math
import random

from pygame import Vector2

from configuracion import ajustes


class Refugio:
    """Una cueva o un tunel: sus bocas y un punto de adentro."""

    def __init__(self, centro, bocas):
        self.centro = Vector2(centro)
        self.bocas = [Vector2(boca) for boca in bocas]


class Relieve:
    LADO = 30
    CERCA = 7           # a cuantas casillas de un muro hay que tenerlo en cuenta

    def __init__(self, ancho, alto):
        self.columnas = math.ceil(ancho / self.LADO)
        self.filas = math.ceil(alto / self.LADO)
        self.refugios = []
        self.solido = bytearray(self.columnas * self.filas)
        self.cueva = bytearray(self.columnas * self.filas)
        self.version = 0        # cambia cuando hay que volver a dibujarlo
        self.calcular()

    # --- Consultas ---

    def casilla(self, x, y):
        columna = min(self.columnas - 1, max(0, int(x / self.LADO)))
        fila = min(self.filas - 1, max(0, int(y / self.LADO)))
        return fila * self.columnas + columna

    def es_solido(self, x, y, corpulento=False):
        return (self.estrecho if corpulento else self.solido)[self.casilla(x, y)]

    def hay_cerca(self, x, y):
        return self.cercano[self.casilla(x, y)]

    def en_cueva(self, x, y):
        return bool(self.cueva[self.casilla(x, y)])

    def frenar(self, x, y, nueva_x, nueva_y, corpulento=False):
        """Hasta donde puede avanzar: contra un muro se desliza de lado."""
        aqui = self.casilla(x, y)
        if not self.cercano[aqui]:
            return nueva_x, nueva_y
        tabla = self.estrecho if corpulento else self.solido
        if tabla[aqui] or not tabla[self.casilla(nueva_x, nueva_y)]:
            return nueva_x, nueva_y     # si quedo adentro, puede salir
        if not tabla[self.casilla(nueva_x, y)]:
            return nueva_x, y
        if not tabla[self.casilla(x, nueva_y)]:
            return x, nueva_y
        return x, y

    def tapa(self, x, y, otro_x, otro_y):
        """Si hay un muro entre dos puntos."""
        dx, dy = otro_x - x, otro_y - y
        pasos = int(math.hypot(dx, dy) / 20)
        solido, lado, columnas, filas = self.solido, self.LADO, self.columnas, self.filas
        for i in range(1, pasos):
            columna = int((x + dx * i / pasos) / lado)
            fila = int((y + dy * i / pasos) / lado)
            if 0 <= columna < columnas and 0 <= fila < filas and solido[fila * columnas + columna]:
                return True
        return False

    def refugio_cercano(self, posicion, alcance):
        """La boca mas cercana y el refugio al que lleva, o None."""
        mejor, menor = None, alcance * alcance
        for refugio in self.refugios:
            for boca in refugio.bocas:
                distancia = boca.distance_squared_to(posicion)
                if distancia < menor:
                    mejor, menor = (boca, refugio), distancia
        return mejor

    # --- Construir ---

    def calcular(self):
        """Prepara las tablas que hacen rapidas las consultas."""
        self.estrecho = self._ensanchar(1)
        self.cercano = self._ensanchar(self.CERCA)
        self.version += 1

    def _ensanchar(self, cuanto):
        tabla = bytearray(len(self.solido))
        for casilla, lleno in enumerate(self.solido):
            if lleno:
                fila, columna = divmod(casilla, self.columnas)
                desde, hasta = max(0, columna - cuanto), min(self.columnas, columna + cuanto + 1)
                for f in range(max(0, fila - cuanto), min(self.filas, fila + cuanto + 1)):
                    tabla[f * self.columnas + desde:f * self.columnas + hasta] = (
                        b"\x01" * (hasta - desde))
        return tabla

    def marcar(self, tabla, x, y, valor=1):
        columna, fila = int(x // self.LADO), int(y // self.LADO)
        if 1 <= columna < self.columnas - 1 and 1 <= fila < self.filas - 1:
            tabla[fila * self.columnas + columna] = valor

    def levantar(self, posicion):
        """Un bloque de cristal donde se pida."""
        for dx in (-10, 10):
            for dy in (-10, 10):
                self.marcar(self.solido, posicion.x + dx, posicion.y + dy)
        self.calcular()

    def generar(self, ancho, alto):
        """Reparte cuevas, tuneles y muros sin que se toquen."""
        ocupados = []
        for construir, cuantos, radio in (
                (self._cueva, ajustes.CANTIDAD_CUEVAS, 200),
                (self._tunel, ajustes.CANTIDAD_TUNELES, 260),
                (self._muro, ajustes.CANTIDAD_MUROS, 190)):
            for _ in range(cuantos):
                for _ in range(60):
                    lugar = Vector2(random.uniform(radio + 60, ancho - radio - 60),
                                    random.uniform(radio + 40, alto - radio - 40))
                    if all(lugar.distance_to(o) > radio + r + 40 for o, r in ocupados):
                        ocupados.append((lugar, radio))
                        construir(lugar)
                        break
        self.calcular()

    def _cueva(self, centro):
        """Un anillo irregular con dos bocas."""
        radio = random.uniform(125, 155)
        fase = random.uniform(0, math.tau)
        bocas = (fase, fase + math.pi + random.uniform(-0.6, 0.6))
        for i in range(160):
            angulo = i * math.tau / 160
            lejos = radio * (1 + 0.1 * math.sin(3 * angulo + fase))
            hacia = Vector2(1, 0).rotate_rad(angulo)
            for k in range(0, int(lejos), 15):
                punto = centro + hacia * k
                self.marcar(self.cueva, punto.x, punto.y)
            if all(abs((angulo - b + math.pi) % math.tau - math.pi) * lejos > 46 for b in bocas):
                punto = centro + hacia * lejos
                self.marcar(self.solido, punto.x, punto.y)
        self.refugios.append(Refugio(centro, [
            centro + Vector2(radio + 25, 0).rotate_rad(b) for b in bocas]))

    def _tunel(self, centro):
        """Dos paredes paralelas que serpentean."""
        rumbo = Vector2(1, 0).rotate(random.uniform(0, 180))
        lado = rumbo.rotate(90)
        fase = random.uniform(0, math.tau)
        for i in range(-44, 45):
            medio = centro + rumbo * i * 5 + lado * 26 * math.sin(i * 0.06 + fase)
            for ancho in range(-45, 46, 15):
                self.marcar(self.cueva, *(medio + lado * ancho))
            for pared in (-62, 62):
                self.marcar(self.solido, *(medio + lado * pared))
        extremos = [centro + rumbo * i * 5.6 + lado * 26 * math.sin(i * 0.06 + fase)
                    for i in (-44, 44)]
        self.refugios.append(Refugio(centro + lado * 26 * math.sin(fase), extremos))

    def _muro(self, centro):
        """Una barrera de cristal en zigzag."""
        rumbo = Vector2(1, 0).rotate(random.uniform(0, 360))
        punto = centro - rumbo * 130
        for tramo in range(3):
            giro = 32 if tramo % 2 else -32
            for _ in range(11):
                punto += rumbo.rotate(giro) * 9
                self.marcar(self.solido, punto.x, punto.y)

    # --- Guardar ---

    def a_datos(self):
        return {"solido": self.solido.hex(), "cueva": self.cueva.hex(),
                "refugios": [[[p.x, p.y] for p in (r.centro, *r.bocas)] for r in self.refugios]}

    def desde_datos(self, datos):
        solido, cueva = bytearray.fromhex(datos["solido"]), bytearray.fromhex(datos["cueva"])
        if len(solido) != len(self.solido) or len(cueva) != len(self.cueva):
            raise ValueError("relieve de otro tamaño")
        self.solido, self.cueva = solido, cueva
        self.refugios = [Refugio(puntos[0], puntos[1:]) for puntos in datos["refugios"]]
        self.calcular()
