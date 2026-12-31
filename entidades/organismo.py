import math
import random

from pygame import Vector2

from configuracion import ajustes
from sistemas import sentidos


def _variar(valor):
    margen = ajustes.VARIACION_INDIVIDUAL
    return valor * random.uniform(1 - margen, 1 + margen)


class Organismo:
    """Una celula que busca plantas usando la vista y el olfato."""

    especie = "criatura"

    def __init__(self, posicion):
        self.posicion = Vector2(posicion)
        self.direccion = random.uniform(-math.pi, math.pi)
        self.velocidad = _variar(ajustes.VELOCIDAD_CRIATURA)
        self.radio = _variar(ajustes.RADIO_CRIATURA)

        self.vida = ajustes.VIDA_MAXIMA
        self.energia = random.uniform(50, 90)
        self.edad = 0

        self.rango_olfato = _variar(ajustes.RANGO_OLFATO)
        self.rango_visual = _variar(ajustes.RANGO_VISUAL)
        self.angulo_visual = math.radians(ajustes.ANGULO_VISUAL)

        # Lo que percibe ahora mismo: plantas y criaturas
        self.olidos = []
        self.vistos = []

        self.estado = "explorando"
        self.fase = random.uniform(0, math.tau)
        self.semilla = random.randrange(1_000_000)

    def esta_viva(self):
        return self.vida > 0

    def actualizar(self, dt, mundo):
        self.edad += dt
        self.percibir(mundo)

        planta = None
        if self.energia < ajustes.ENERGIA_CON_HAMBRE or self.estado == "comiendo":
            planta = self.planta_al_alcance()

        if planta and self.energia < ajustes.ENERGIA_SATISFECHA:
            self.estado = "comiendo"
            self.comer(planta, dt)
            esfuerzo = 0
        else:
            rumbo = self.decidir_rumbo()
            esfuerzo = self.moverse(rumbo, dt, mundo)

        self.consumir_energia(esfuerzo, dt)

    def percibir(self, mundo):
        objetos = mundo.alimentos + [o for o in mundo.organismos if o is not self]
        self.olidos = sentidos.oler(self, objetos)
        self.vistos = sentidos.ver(self, objetos)

    def planta_al_alcance(self):
        planta = sentidos.mas_cercano(self, self.olidos, "planta")
        if planta:
            distancia = self.posicion.distance_to(planta.posicion)
            if distancia < self.radio + planta.radio:
                return planta
        return None

    def decidir_rumbo(self):
        """Devuelve el angulo hacia el que quiere ir."""
        if self.energia < ajustes.ENERGIA_CON_HAMBRE:
            planta = sentidos.mas_cercano(self, self.vistos, "planta")
            if planta:
                self.estado = "viendo comida"
                return sentidos.angulo_hacia(self, planta)

            planta = sentidos.mas_cercano(self, self.olidos, "planta")
            if planta:
                # El olor da una idea aproximada, mas confusa cuanto mas lejos
                self.estado = "oliendo comida"
                lejania = self.posicion.distance_to(planta.posicion) / self.rango_olfato
                error = math.sin(self.edad * 3 + self.fase) * 0.7 * lejania
                return sentidos.angulo_hacia(self, planta) + error

        self.estado = "explorando"
        paseo = math.sin(self.edad * 0.9 + self.fase) + math.sin(self.edad * 0.37)
        return self.direccion + paseo * 0.5

    def moverse(self, rumbo, dt, mundo):
        """Gira hacia el rumbo y avanza. Devuelve el esfuerzo, de 0 a 1."""
        deseo = Vector2(math.cos(rumbo), math.sin(rumbo))

        # No amontonarse con las criaturas que percibe cerca
        for otro in {*self.olidos, *self.vistos}:
            if otro.especie == "criatura":
                separacion = self.posicion - otro.posicion
                espacio = (self.radio + otro.radio) * 1.5
                if 0 < separacion.length() < espacio:
                    deseo += separacion.normalize() * 1.5 * (1 - separacion.length() / espacio)

        # Alejarse de los bordes
        margen = 45
        if self.estado == "explorando":
            deseo.x += max(0, margen - self.posicion.x) / margen * 2
            deseo.x -= max(0, self.posicion.x - mundo.ancho + margen) / margen * 2
            deseo.y += max(0, margen - self.posicion.y) / margen * 2
            deseo.y -= max(0, self.posicion.y - mundo.alto + margen) / margen * 2

        diferencia = sentidos.normalizar_angulo(
            math.atan2(deseo.y, deseo.x) - self.direccion
        )
        giro = ajustes.GIRO_CRIATURA * dt
        self.direccion = sentidos.normalizar_angulo(
            self.direccion + max(-giro, min(giro, diferencia))
        )

        # Frena en las curvas cerradas para no quedarse dando vueltas
        esfuerzo = max(0.15, math.cos(diferencia))
        if self.estado == "explorando":
            esfuerzo *= 0.6
        avance = Vector2(math.cos(self.direccion), math.sin(self.direccion))
        self.posicion += avance * self.velocidad * esfuerzo * dt

        self.posicion.x = max(self.radio, min(mundo.ancho - self.radio, self.posicion.x))
        self.posicion.y = max(self.radio, min(mundo.alto - self.radio, self.posicion.y))
        return esfuerzo

    def comer(self, planta, dt):
        falta = ajustes.ENERGIA_MAXIMA - self.energia
        self.energia += planta.consumir(min(ajustes.MORDISCO * dt, falta))

    def consumir_energia(self, esfuerzo, dt):
        gasto = ajustes.GASTO_REPOSO + ajustes.GASTO_MOVIMIENTO * esfuerzo
        self.energia = max(0, self.energia - gasto * dt)

        if self.energia <= 0:
            self.vida = max(0, self.vida - ajustes.DANIO_POR_HAMBRE * dt)
            if self.vida <= 0:
                self.morir()
        elif self.energia > ajustes.ENERGIA_PARA_CURARSE:
            self.vida = min(ajustes.VIDA_MAXIMA, self.vida + ajustes.CURACION * dt)

    def morir(self):
        self.vida = 0
        self.estado = "muerta"
        self.olidos = []
        self.vistos = []
