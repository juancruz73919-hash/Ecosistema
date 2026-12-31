import math
import random

from pygame import Vector2

from configuracion import ajustes
from sistemas import sentidos


def _variar(valor, margen):
    return valor * random.uniform(1 - margen, 1 + margen)


def _vector(angulo):
    return Vector2(math.cos(angulo), math.sin(angulo))


class Absorcion:
    """Una planta que se esta fusionando con la celula."""

    def __init__(self, planta, desplazamiento):
        self.planta = planta
        self.desplazamiento = desplazamiento    # respecto al centro de la celula
        self.radio = planta.radio
        self.avance = 0                         # de 0 (la toca) a 1 (fusionada)


class Organismo:
    """Una celula que siente hambre y miedo, absorbe plantas y se divide."""

    especie = "criatura"

    def __init__(self, posicion, madre=None):
        self.posicion = Vector2(posicion)
        self.direccion = random.uniform(-math.pi, math.pi)

        # Las primeras nacen al azar; las hijas se parecen a su madre
        if madre:
            margen = ajustes.MUTACION
            self.velocidad = _variar(madre.velocidad, margen)
            self.radio_adulto = _variar(madre.radio_adulto, margen)
            self.rango_olfato = _variar(madre.rango_olfato, margen)
            self.rango_visual = _variar(madre.rango_visual, margen)
            self.energia = madre.energia
            self.tamano = madre.tamano
            self.generacion = madre.generacion + 1
        else:
            margen = ajustes.VARIACION_INDIVIDUAL
            self.velocidad = _variar(ajustes.VELOCIDAD_CRIATURA, margen)
            self.radio_adulto = _variar(ajustes.RADIO_CRIATURA, margen)
            self.rango_olfato = _variar(ajustes.RANGO_OLFATO, margen)
            self.rango_visual = _variar(ajustes.RANGO_VISUAL, margen)
            self.energia = random.uniform(50, 90)
            self.tamano = 1
            self.generacion = 1

        self.angulo_visual = math.radians(ajustes.ANGULO_VISUAL)
        self.vida = ajustes.VIDA_MAXIMA
        self.edad = 0

        # Lo que percibe: plantas, criaturas y depredadores
        self.olidos = []
        self.vistos = []
        self.espera_percepcion = random.uniform(0, ajustes.SEGUNDOS_ENTRE_PERCEPCIONES)

        # Lo que siente
        self.miedo = 0
        self.amenaza = None         # ultimo lugar donde noto un depredador

        self.absorcion = None
        self.division = None        # avance de 0 a 1 mientras se divide
        self.espera_division = _variar(ajustes.SEGUNDOS_ENTRE_DIVISIONES, 0.3)

        self.estado = "explorando"
        self.fase = random.uniform(0, math.tau)
        self.semilla = random.randrange(1_000_000)

    @property
    def radio(self):
        return self.radio_adulto * self.tamano

    @property
    def hambre(self):
        return 1 - self.energia / ajustes.ENERGIA_MAXIMA

    def esta_viva(self):
        return self.vida > 0

    def actualizar(self, dt, mundo):
        self.edad += dt
        self.tamano = min(1, self.tamano + 0.3 * dt / ajustes.SEGUNDOS_PARA_CRECER)

        self.percibir(dt, mundo)
        self.sentir(dt)

        rumbo, impulso = self.decidir(dt, mundo)
        esfuerzo = self.moverse(rumbo, impulso, dt, mundo)

        self.absorber(dt)
        self.reproducirse(dt, mundo)
        self.consumir_energia(esfuerzo, dt)

    # --- Percibir y sentir ---

    def percibir(self, dt, mundo):
        self.espera_percepcion -= dt
        if self.espera_percepcion > 0:
            return
        self.espera_percepcion += ajustes.SEGUNDOS_ENTRE_PERCEPCIONES
        objetos = mundo.alimentos + mundo.depredadores
        objetos += [o for o in mundo.organismos if o is not self]
        self.olidos = sentidos.oler(self, objetos)
        self.vistos = sentidos.ver(self, objetos)

    def sentir(self, dt):
        """El hambre sale de la energia. El miedo aparece al notar un
        depredador y se pasa poco a poco cuando deja de percibirlo."""
        depredador = sentidos.mas_cercano(self, self.olidos + self.vistos, "depredador")
        if depredador:
            self.miedo = 1
            self.amenaza = Vector2(depredador.posicion)
        else:
            self.miedo = max(0, self.miedo - dt / ajustes.SEGUNDOS_DE_MIEDO)
            if self.miedo == 0:
                self.amenaza = None

    # --- Decidir y moverse ---

    def decidir(self, dt, mundo):
        """Devuelve hacia donde ir y con cuanto impulso (1 es lo normal)."""
        if self.amenaza:
            self.estado = "huyendo"
            huida = self.posicion - self.amenaza
            rumbo = math.atan2(huida.y, huida.x)
            return rumbo, 1 + (ajustes.IMPULSO_AL_HUIR - 1) * self.miedo

        if self.division is not None:
            self.estado = "dividiéndose"
            return self.direccion, 0.05

        if self.absorcion:
            self.estado = "absorbiendo"
            return self.direccion, 0.15

        if self.hambre > ajustes.HAMBRE_PARA_BUSCAR:
            prisa = 1 + ajustes.PRISA_POR_HAMBRE * self.hambre
            planta = sentidos.mas_cercano(self, self.vistos, "planta")
            olida = sentidos.mas_cercano(self, self.olidos, "planta")

            for candidata in (olida, planta):
                if candidata and self.toca(candidata):
                    self.empezar_a_absorber(candidata, mundo)
                    return self.direccion, 0.15

            if planta:
                self.estado = "viendo comida"
                return sentidos.angulo_hacia(self, planta), prisa
            if olida:
                # El olor da una idea aproximada, mas confusa cuanto mas lejos
                self.estado = "oliendo comida"
                lejania = self.posicion.distance_to(olida.posicion) / self.rango_olfato
                error = math.sin(self.edad * 3 + self.fase) * 0.7 * lejania
                return sentidos.angulo_hacia(self, olida) + error, prisa

        self.estado = "explorando"
        paseo = math.sin(self.edad * 0.9 + self.fase) + math.sin(self.edad * 0.37)
        # Curvas amplias: como mucho 1.2 radianes por segundo
        return self.direccion + paseo * 0.6 * dt, 0.6 + 0.5 * self.hambre

    def moverse(self, rumbo, impulso, dt, mundo):
        """Gira hacia el rumbo y avanza. Devuelve el esfuerzo hecho."""
        deseo = _vector(rumbo)

        # No amontonarse con las criaturas que percibe cerca
        for otro in {*self.olidos, *self.vistos}:
            if otro.especie == "criatura":
                separacion = self.posicion - otro.posicion
                espacio = (self.radio + otro.radio) * 1.5
                distancia = separacion.length()
                if 0 < distancia < espacio:
                    empuje = separacion / distancia * (1 - distancia / espacio)
                    deseo += empuje * 1.5
                    self.posicion += empuje * 25 * dt

        # Alejarse de los bordes
        margen = 45
        if self.estado in ("explorando", "huyendo"):
            deseo.x += max(0, margen - self.posicion.x) / margen * 2
            deseo.x -= max(0, self.posicion.x - mundo.ancho + margen) / margen * 2
            deseo.y += max(0, margen - self.posicion.y) / margen * 2
            deseo.y -= max(0, self.posicion.y - mundo.alto + margen) / margen * 2

        diferencia = sentidos.normalizar_angulo(
            math.atan2(deseo.y, deseo.x) - self.direccion
        )
        giro = ajustes.GIRO_CRIATURA * dt * max(1, impulso) * min(1, impulso * 2)
        self.direccion = sentidos.normalizar_angulo(
            self.direccion + max(-giro, min(giro, diferencia))
        )

        # Frena en las curvas cerradas para no quedarse dando vueltas
        esfuerzo = impulso * max(0.15, math.cos(diferencia))
        self.posicion += _vector(self.direccion) * self.velocidad * esfuerzo * dt

        self.posicion.x = max(self.radio, min(mundo.ancho - self.radio, self.posicion.x))
        self.posicion.y = max(self.radio, min(mundo.alto - self.radio, self.posicion.y))
        return esfuerzo

    # --- Alimentarse ---

    def toca(self, planta):
        distancia = self.posicion.distance_to(planta.posicion)
        return distancia < self.radio + planta.radio * 0.8

    def empezar_a_absorber(self, planta, mundo):
        planta.absorbida = True
        mundo.alimentos.remove(planta)
        self.absorcion = Absorcion(planta, planta.posicion - self.posicion)
        self.estado = "absorbiendo"

    def absorber(self, dt):
        """La planta entra en la celula y se disuelve en energia."""
        if not self.absorcion:
            return
        absorcion = self.absorcion
        paso = min(dt / ajustes.SEGUNDOS_PARA_ABSORBER, 1 - absorcion.avance)
        absorcion.avance += paso
        absorcion.desplazamiento *= math.exp(-1.8 * dt)
        self.energia = min(
            ajustes.ENERGIA_MAXIMA,
            self.energia + absorcion.planta.valor_energetico * paso,
        )
        if absorcion.avance >= 1:
            self.absorcion = None

    # --- Reproducirse ---

    def reproducirse(self, dt, mundo):
        """Division celular: se estira, se estrecha y se separa en dos."""
        if self.division is None:
            self.espera_division -= dt
            lista = (
                self.espera_division <= 0
                and self.energia >= ajustes.ENERGIA_PARA_DIVIDIRSE
                and self.tamano >= 1
                and not self.absorcion
                and not self.amenaza
                and mundo.hay_espacio_para_otra()
            )
            if lista:
                self.division = 0
            return

        self.division += dt / ajustes.SEGUNDOS_DIVIDIENDOSE
        if self.division < 1:
            return

        # Las dos mitades salen hacia los lados
        lado = _vector(self.direccion + math.pi / 2)
        separacion = lado * self.separacion_al_dividirse(1)
        self.division = None
        self.espera_division = _variar(ajustes.SEGUNDOS_ENTRE_DIVISIONES, 0.3)
        self.energia /= 2
        self.tamano = 0.7

        hija = Organismo(self.posicion + separacion, madre=self)
        self.posicion -= separacion
        hija.direccion = self.direccion + 0.8
        self.direccion -= 0.8
        mundo.nacer(hija)

    def radio_al_dividirse(self, avance):
        return self.radio * (1 - 0.3 * avance)

    def separacion_al_dividirse(self, avance):
        return self.radio_al_dividirse(avance) * 0.97 * avance

    # --- Energia y muerte ---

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
