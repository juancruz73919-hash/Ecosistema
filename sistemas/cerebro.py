"""El cerebro de cada ser: una red neuronal diminuta que elige que hacer.

Recibe lo que siente el cuerpo (entradas) y le pone un puntaje a cada accion.
Nace con instintos, aprende de lo que le sale bien o mal y, al dividirse, deja una
copia con pequenos cambios. Nadie le ensena: sobreviven los que deciden mejor."""

import math
import random
from operator import mul

from configuracion import ajustes

OCULTAS = 5
TOPE = 4                    # ningun peso crece mas que esto

# Lo que sabe una presa. Cada valor va de 0 a 1
ENTRADAS_DE_PRESA = ("siempre", "hambre", "miedo", "comida", "peligro", "familia",
                     "vida", "noche", "recuerdo", "refugio", "sigilo")
INSTINTOS_DE_PRESA = {
    "comer": {"siempre": 0.2, "hambre": 2.2, "miedo": -1.6, "comida": 0.8},
    "huir": {"siempre": -0.4, "miedo": 2.8, "peligro": 1},
    "esconderse": {"siempre": -0.8, "miedo": 1.7, "peligro": -0.5, "noche": 0.3,
                   "refugio": 1.3, "sigilo": 1.5},
    "agruparse": {"siempre": 0.1, "hambre": -0.5, "miedo": -1, "familia": 1},
    "recordar": {"siempre": -0.3, "hambre": 1.9, "miedo": -1, "recuerdo": 0.9},
    "explorar": {"siempre": 0.5, "hambre": 0.3, "miedo": -1},
}

ENTRADAS_DE_CAZADOR = ("siempre", "hambre", "miedo", "presa", "aliento", "noche",
                       "recuerdo", "vida")
INSTINTOS_DE_CAZADOR = {
    "cazar": {"siempre": 0.8, "hambre": 1, "presa": 1.2, "miedo": -2},
    "emboscar": {"siempre": 1.1, "hambre": 0.7, "presa": -1, "noche": 0.5,
                 "aliento": -0.3, "miedo": -2},
    "recordar": {"siempre": -0.2, "hambre": 1.1, "recuerdo": 0.5, "miedo": -2},
    "explorar": {"siempre": 0.7, "miedo": -2},
    "huir": {"siempre": -0.4, "miedo": 3},
}


class Cerebro:
    __slots__ = ("entradas", "acciones", "capa", "salida", "directo",
                 "sentido", "activas", "puntajes", "elegida")

    def __init__(self, entradas, instintos, pesos=None):
        self.entradas = entradas
        self.acciones = tuple(instintos)
        if pesos:
            self.capa, self.salida, self.directo = pesos
        else:
            azar = random.gauss
            self.capa = [[azar(0, 0.6) for _ in entradas] for _ in range(OCULTAS)]
            self.salida = [[azar(0, 0.25) for _ in range(OCULTAS)] for _ in instintos]
            # Las conexiones directas son los instintos, distintos en cada quien
            self.directo = [[instinto.get(e, 0) + azar(0, 0.2) for e in entradas]
                            for instinto in instintos.values()]
        self.sentido = [0] * len(entradas)
        self.activas = [0] * OCULTAS
        self.puntajes = [0] * len(self.acciones)
        self.elegida = 0

    def decidir(self, sentido, posibles):
        """La accion con mejor puntaje entre las que ahora se pueden hacer."""
        self.sentido = sentido
        activas = self.activas = [math.tanh(sum(map(mul, fila, sentido))) for fila in self.capa]
        puntajes = self.puntajes = [
            sum(map(mul, fila, sentido)) + sum(map(mul, pesos, activas))
            for fila, pesos in zip(self.directo, self.salida)]
        # Cambiar de idea a cada instante no sirve: la accion actual tiene ventaja
        puntajes[self.elegida] += 0.25
        mejor, cual = -math.inf, 0
        for i, puntaje in enumerate(puntajes):
            if puntaje > mejor and self.acciones[i] in posibles:
                mejor, cual = puntaje, i
        self.elegida = cual
        return self.acciones[cual]

    def aprender(self, premio):
        """Refuerza (o debilita) lo que la llevo a su ultima decision."""
        paso = ajustes.APRENDIZAJE * premio
        for pesos, senales in ((self.directo[self.elegida], self.sentido),
                               (self.salida[self.elegida], self.activas)):
            for i, senal in enumerate(senales):
                pesos[i] = max(-TOPE, min(TOPE, pesos[i] + paso * senal))

    def heredar(self, instintos, otro=None):
        """Una copia con mutaciones. Con pareja, cada neurona viene de una u otra."""
        def copiar(mias, suyas):
            filas = []
            for mia, suya in zip(mias, suyas):
                fila = list(mia if otro is None or random.random() < 0.5 else suya)
                for i in range(len(fila)):
                    if random.random() < 0.15:
                        fila[i] = max(-TOPE, min(TOPE, fila[i] + random.gauss(
                            0, ajustes.MUTACION * 3)))
                filas.append(fila)
            return filas

        padre = otro or self
        return Cerebro(self.entradas, instintos, (
            copiar(self.capa, padre.capa), copiar(self.salida, padre.salida),
            copiar(self.directo, padre.directo)))

    def pesos(self):
        """Para guardarlo en un archivo."""
        return [[[round(p, 3) for p in fila] for fila in parte]
                for parte in (self.capa, self.salida, self.directo)]

    def poner_pesos(self, pesos):
        """Solo acepta pesos con la misma estructura."""
        for nuevos, actuales in zip(pesos, (self.capa, self.salida, self.directo), strict=True):
            for nueva, fila in zip(nuevos, actuales, strict=True):
                if len(nueva) != len(fila):
                    raise ValueError("cerebro de otro tamaño")
                fila[:] = [max(-TOPE, min(TOPE, float(p))) for p in nueva]
