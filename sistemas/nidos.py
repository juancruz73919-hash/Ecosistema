"""Nidos: cada familia puede fundar uno y defender el terreno que lo rodea."""

import random

from pygame import Vector2

from configuracion import ajustes


class Nido:
    def __init__(self, fundadora):
        self.posicion = Vector2(fundadora.posicion)
        self.tono = fundadora.tono
        self.simetria = fundadora.simetria
        self.miembros = 1
        self.vacio = 0          # segundos sin nadie
        self.edad = 0
        self.defensa = 0        # destello al echar a un intruso
        self.semilla = random.random() * 100

    @property
    def radio(self):
        return ajustes.RADIO_DE_NIDO + min(110, self.miembros * 3)

    def contiene(self, posicion):
        return self.posicion.distance_squared_to(posicion) < self.radio ** 2


class Nidos:
    def __init__(self):
        self.lista = []
        self.espera = 0

    def actualizar(self, dt, organismos):
        for nido in self.lista:
            nido.edad += dt
            nido.defensa = max(0, nido.defensa - dt)
        self.espera -= dt
        if self.espera > 0:
            return
        self.espera = 1
        for nido in self.lista:
            nido.miembros = 0
        for organismo in organismos:
            if organismo.nido:
                organismo.nido.miembros += 1
        for nido in self.lista:
            nido.vacio = 0 if nido.miembros else nido.vacio + 1
        self.lista = [nido for nido in self.lista if nido.vacio < 15]

    def buscar_o_fundar(self, organismo):
        """Se une al nido de su familia que tenga cerca, o funda uno."""
        lejos = True
        for nido in self.lista:
            distancia = nido.posicion.distance_to(organismo.posicion)
            if distancia < nido.radio * 1.8 and abs(
                    nido.tono - organismo.tono) < ajustes.PARENTESCO:
                return nido
            lejos = lejos and distancia > ajustes.DISTANCIA_ENTRE_NIDOS
        if (lejos and len(self.lista) < ajustes.NIDOS_MAXIMOS
                and organismo.edad > 15 and organismo.energia > 65
                and organismo.pariente and random.random() < 0.03):
            nido = Nido(organismo)
            self.lista.append(nido)
            return nido
        return None

    def ajeno_en(self, organismo):
        """El nido rival en cuyo territorio esta metido, si hay alguno."""
        for nido in self.lista:
            if (nido.contiene(organismo.posicion)
                    and abs(nido.tono - organismo.tono) > ajustes.DISTANCIA_DE_RIVAL):
                return nido
        return None
