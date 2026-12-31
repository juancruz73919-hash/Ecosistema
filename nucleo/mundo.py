import random

from pygame import Vector2

from configuracion import ajustes
from entidades.alimento import Alimento
from entidades.organismo import Organismo


class Mundo:
    def __init__(self, ancho, alto):
        self.ancho = ancho
        self.alto = alto
        self.organismos = []
        self.alimentos = []
        self.depredadores = []   # todavia no hay; las criaturas ya les huyen
        self.nacimientos = 0
        self.fallecidas = 0
        self.muertes = []        # (organismo, segundos desde que murio)
        self.tiempo_sin_brotar = 0

    def poblar(self):
        for _ in range(ajustes.CANTIDAD_CRIATURAS):
            self.organismos.append(Organismo(self.posicion_al_azar()))
        for _ in range(ajustes.PLANTAS_INICIALES):
            self.brotar_planta()

    def posicion_al_azar(self, margen=30):
        return Vector2(
            random.uniform(margen, self.ancho - margen),
            random.uniform(margen, self.alto - margen),
        )

    def brotar_planta(self):
        self.alimentos.append(
            Alimento(self.posicion_al_azar(), ajustes.ENERGIA_PLANTA)
        )

    def actualizar(self, dt):
        self.tiempo_sin_brotar += dt
        if self.tiempo_sin_brotar >= ajustes.SEGUNDOS_ENTRE_PLANTAS:
            self.tiempo_sin_brotar = 0
            if len(self.alimentos) < ajustes.PLANTAS_MAXIMAS:
                self.brotar_planta()

        for planta in self.alimentos:
            planta.actualizar(dt)

        # list(): durante el recorrido pueden nacer criaturas
        for organismo in list(self.organismos):
            organismo.actualizar(dt, self)

        muertas = [o for o in self.organismos if not o.esta_viva()]
        self.fallecidas += len(muertas)
        self.muertes = [(o, t + dt) for o, t in self.muertes if t + dt < 1.5]
        self.muertes += [(o, 0) for o in muertas]
        self.organismos = [o for o in self.organismos if o.esta_viva()]

    def hay_espacio_para_otra(self):
        return len(self.organismos) < ajustes.CRIATURAS_MAXIMAS

    def nacer(self, organismo):
        self.organismos.append(organismo)
        self.nacimientos += 1

    def organismo_en(self, punto):
        """La criatura que esta bajo un punto de la pantalla, si hay alguna."""
        for organismo in self.organismos:
            if organismo.posicion.distance_to(punto) <= organismo.radio + 8:
                return organismo
        return None
