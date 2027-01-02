"""Cosas que le pasan al mundo: lluvias, tormentas, plagas y meteoritos."""

import math
import random

from pygame import Vector2

from configuracion import ajustes

NOMBRES = {
    "lluvia": "Lluvia de nutrientes",
    "tormenta": "Tormenta eléctrica",
    "plaga": "Plaga",
    "meteorito": "¡Meteorito!",
}
DURACION = {"lluvia": 12, "tormenta": 14, "plaga": 6, "meteorito": 4}


class Evento:
    def __init__(self, tipo, posicion):
        self.tipo = tipo
        self.posicion = Vector2(posicion)
        self.radio = {"lluvia": 330, "tormenta": 340, "plaga": 90, "meteorito": 125}[tipo]
        self.duracion = DURACION[tipo]
        self.edad = 0
        self.pendiente = 0
        self.rumbo = Vector2(35, 0).rotate(random.uniform(0, 360))

    @property
    def avance(self):
        return min(1, self.edad / self.duracion)


class Rayo:
    """Un relampago: la linea quebrada y lo que le queda de brillo."""

    def __init__(self, destino):
        self.posicion = Vector2(destino)
        self.brillo = 1
        punto = self.posicion + Vector2(random.uniform(-90, 90), -330)
        self.puntos = [Vector2(punto)]
        for i in range(9):
            punto += (self.posicion - punto) / (10 - i)
            self.puntos.append(punto + Vector2(random.uniform(-20, 20), random.uniform(-8, 8)))
        self.puntos.append(Vector2(self.posicion))


class Eventos:
    def __init__(self):
        self.activos = []
        self.rayos = []
        self.ondas = []         # [posicion, edad, radio final, color]
        self.aviso = ""
        self.tiempo_aviso = 0
        self.espera = ajustes.SEGUNDOS_ENTRE_EVENTOS * 0.6

    def anunciar(self, texto):
        self.aviso = texto
        self.tiempo_aviso = 5

    def provocar(self, mundo, tipo=None, posicion=None):
        tipo = tipo or random.choice(list(NOMBRES))
        if posicion is None:
            posicion = mundo.posicion_al_azar(200)
            if tipo == "plaga" and mundo.organismos:
                posicion = random.choice(mundo.organismos).posicion
        evento = Evento(tipo, posicion)
        self.activos.append(evento)
        self.anunciar(NOMBRES[tipo])
        if tipo == "plaga":
            mundo.cepa += 1         # cada plaga es distinta de las anteriores
            for organismo in mundo.mapa_criaturas.cerca(*evento.posicion, evento.radio):
                if evento.posicion.distance_to(organismo.posicion) < evento.radio:
                    organismo.contagiar(mundo.cepa)
        return evento

    def actualizar(self, dt, mundo):
        self.tiempo_aviso = max(0, self.tiempo_aviso - dt)
        self.espera -= dt
        if self.espera <= 0:
            self.espera = ajustes.SEGUNDOS_ENTRE_EVENTOS * random.uniform(0.7, 1.3)
            self.provocar(mundo)

        for evento in self.activos:
            evento.edad += dt
            if evento.tipo == "lluvia":
                evento.pendiente += 32 * dt
                while evento.pendiente >= 1:
                    evento.pendiente -= 1
                    mundo.brotar_planta(self.punto_en(evento))
            elif evento.tipo == "tormenta":
                evento.posicion += evento.rumbo * dt
                evento.pendiente += 2.2 * dt
                if evento.pendiente >= 1:
                    evento.pendiente -= random.uniform(0.6, 1.4)
                    self.caer_rayo(self.punto_en(evento), mundo)
            elif evento.tipo == "meteorito" and evento.edad >= evento.duracion:
                self.impactar(evento, mundo)
        self.activos = [e for e in self.activos if e.edad < e.duracion]

        for rayo in self.rayos:
            rayo.brillo -= 2.2 * dt
        self.rayos = [rayo for rayo in self.rayos if rayo.brillo > 0]
        for onda in self.ondas:
            onda[1] += dt
        self.ondas = [onda for onda in self.ondas if onda[1] < 1.6]

    def punto_en(self, evento):
        distancia = evento.radio * math.sqrt(random.random())
        return evento.posicion + Vector2(distancia, 0).rotate(random.uniform(0, 360))

    def golpear(self, mundo, posicion, radio, danio):
        for mapa in (mundo.mapa_criaturas, mundo.mapa_depredadores):
            for organismo in mapa.cerca(posicion.x, posicion.y, radio):
                cerca = 1 - organismo.posicion.distance_to(posicion) / radio
                if cerca > 0 and organismo.disponible:
                    organismo.herir(danio * (0.4 + cerca))
                    organismo.miedo = 1
                    organismo.amenaza = Vector2(posicion)

    def caer_rayo(self, posicion, mundo):
        """Hiere a quien toca, pero deja el suelo fertil."""
        posicion.x = max(20, min(mundo.ancho - 20, posicion.x))
        posicion.y = max(20, min(mundo.alto - 20, posicion.y))
        rayo = Rayo(posicion)
        self.rayos.append(rayo)
        self.golpear(mundo, posicion, 45, 75)
        mundo.abonar(posicion, 1)
        mundo.avisar("trueno", rayo)

    def impactar(self, evento, mundo):
        self.golpear(mundo, evento.posicion, evento.radio, 170)
        self.ondas.append([Vector2(evento.posicion), 0, evento.radio * 2.2, (255, 150, 60)])
        for _ in range(12):
            mundo.abonar(self.punto_en(evento), 2)
        mundo.avisar("impacto", evento)
