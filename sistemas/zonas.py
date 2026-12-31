"""Regiones del mundo donde vivir es mas facil o mas dificil."""

import math
import random

from pygame import Vector2

from configuracion import ajustes


class Zona:
    def __init__(self, tipo, posicion, radio):
        self.tipo = tipo            # "oasis", "desierto" o "toxica"
        self.posicion = Vector2(posicion)
        self.radio = radio

    def punto_al_azar(self):
        distancia = self.radio * 0.9 * math.sqrt(random.random())
        return self.posicion + Vector2(distancia, 0).rotate(random.uniform(0, 360))


class Zonas:
    LADO = 40

    def __init__(self, ancho, alto):
        self.ancho, self.alto = ancho, alto
        self.lista = []
        tipos = (["oasis"] * ajustes.CANTIDAD_OASIS + ["desierto"] * ajustes.CANTIDAD_DESIERTOS
                 + ["toxica"] * ajustes.CANTIDAD_TOXICAS)
        for tipo in tipos:
            self.colocar(tipo)
        self.calcular_tabla()

    def colocar(self, tipo):
        radio = random.uniform(190, 280)
        for _ in range(60):
            lugar = Vector2(random.uniform(radio * 0.7, self.ancho - radio * 0.7),
                            random.uniform(radio * 0.7, self.alto - radio * 0.7))
            if all(lugar.distance_to(z.posicion) > radio + z.radio + 40 for z in self.lista):
                self.lista.append(Zona(tipo, lugar, radio))
                return

    def calcular_tabla(self):
        """Saber en que zona esta un punto cuesta una sola consulta."""
        self.tabla = {}
        for zona in self.lista:
            alcance = int(zona.radio // self.LADO) + 1
            cx, cy = int(zona.posicion.x // self.LADO), int(zona.posicion.y // self.LADO)
            for x in range(cx - alcance, cx + alcance + 1):
                for y in range(cy - alcance, cy + alcance + 1):
                    centro = Vector2((x + 0.5) * self.LADO, (y + 0.5) * self.LADO)
                    if centro.distance_to(zona.posicion) < zona.radio:
                        self.tabla[x, y] = zona

    def en(self, x, y):
        return self.tabla.get((int(x // self.LADO), int(y // self.LADO)))

    def lugar_para_brotar(self):
        """Los oasis reciben muchas mas plantas; los desiertos, casi ninguna.
        En lo toxico tambien abundan: es el premio de quien lo resiste."""
        azar = random.random()
        for tipo, limite in (("oasis", 0.3), ("toxica", 0.42)):
            zonas = [z for z in self.lista if z.tipo == tipo]
            if azar < limite and zonas:
                return random.choice(zonas).punto_al_azar()
        for _ in range(4):
            lugar = Vector2(random.uniform(30, self.ancho - 30), random.uniform(30, self.alto - 30))
            zona = self.en(*lugar)
            if not zona or zona.tipo != "desierto" or random.random() < 0.12:
                break
        return lugar
