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
    """Un alimento que se esta fusionando con la celula."""

    def __init__(self, alimento, energia, desplazamiento):
        self.alimento = alimento
        self.energia = energia
        self.desplazamiento = desplazamiento    # respecto al centro de la celula
        self.radio = alimento.radio
        self.avance = 0                         # de 0 (la toca) a 1 (fusionada)


class Organismo:
    """Una celula que siente hambre y miedo, absorbe plantas y se divide."""

    especie = "criatura"
    gasto = 1
    segundos_entre_divisiones = ajustes.SEGUNDOS_ENTRE_DIVISIONES

    # Rasgos que se heredan, con su valor tipico
    rasgos = {
        "velocidad": ajustes.VELOCIDAD_CRIATURA,
        "radio_adulto": ajustes.RADIO_CRIATURA,
        "rango_olfato": ajustes.RANGO_OLFATO,
        "rango_visual": ajustes.RANGO_VISUAL,
        "lobulos": 3.5,         # cuantas ondas tiene la membrana
        "relieve": 0.06,        # que tan marcadas son
    }

    def __init__(self, posicion, madre=None):
        self.posicion = Vector2(posicion)
        self.direccion = random.uniform(-math.pi, math.pi)

        # Los primeros nacen al azar; las hijas se parecen a su madre
        margen = ajustes.MUTACION if madre else ajustes.VARIACION_INDIVIDUAL
        for rasgo, tipico in self.rasgos.items():
            valor = _variar(getattr(madre, rasgo) if madre else tipico, margen)
            setattr(self, rasgo, max(tipico * 0.6, min(tipico * 1.7, valor)))

        if madre:
            tono = madre.tono + random.uniform(-1, 1) * ajustes.MUTACION_TONO
            self.tono = max(ajustes.TONO_MINIMO, min(ajustes.TONO_MAXIMO, tono))
            self.energia = madre.energia
            self.tamano = madre.tamano
            self.generacion = madre.generacion + 1
        else:
            self.tono = random.choice(ajustes.TONOS_DE_FAMILIA)
            self.energia = random.uniform(50, 90)
            self.tamano = 1
            self.generacion = 1

        self.angulo_visual = math.radians(ajustes.ANGULO_VISUAL)
        self.vida = ajustes.VIDA_MAXIMA
        self.edad = 0
        self.longevidad = _variar(ajustes.LONGEVIDAD, 0.25)
        self.disponible = True      # False cuando muere o la absorben

        # Lo que percibe: plantas, criaturas y depredadores
        self.olidos = []
        self.vistos = []
        self.espera_percepcion = random.uniform(0, ajustes.SEGUNDOS_ENTRE_PERCEPCIONES)

        # Lo que siente
        self.miedo = 0
        self.amenaza = None         # ultimo lugar donde noto un depredador
        self.alerta = 0             # destello con el que avisa a las demas
        self.espera_alerta = 0

        # Cuerpo: ritmo del nado y temblor de la membrana
        self.nado = random.uniform(0, math.tau)
        self.temblor = 0

        self.absorcion = None
        self.division = None        # avance de 0 a 1 mientras se divide
        self.espera_division = _variar(self.segundos_entre_divisiones, 0.3)

        self.estado = "explorando"
        self.fase = random.uniform(0, math.tau)
        self.semilla = random.randrange(1_000_000)

    @property
    def radio(self):
        return self.radio_adulto * self.tamano

    @property
    def hambre(self):
        return 1 - self.energia / ajustes.ENERGIA_MAXIMA

    def proporcion(self, rasgo):
        """1 si el rasgo es el tipico de la especie, 2 si es el doble."""
        return getattr(self, rasgo) / self.rasgos[rasgo]

    def esta_viva(self):
        return self.vida > 0

    def actualizar(self, dt, mundo):
        self.edad += dt
        self.tamano = min(1, self.tamano + 0.3 * dt / ajustes.SEGUNDOS_PARA_CRECER)

        self.temblor = max(0, self.temblor - dt * 1.2)
        self.longevidad -= dt

        self.percibir(dt, mundo)
        self.sentir(dt, mundo)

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
        self.vistos = sentidos.ver(self, objetos, mundo.ambiente.alcance_visual())

    def sentir(self, dt, mundo):
        """El hambre sale de la energia. El miedo aparece al notar un
        depredador, o el destello de otra, y se pasa poco a poco."""
        self.alerta = max(0, self.alerta - dt / ajustes.SEGUNDOS_DE_ALERTA)
        self.espera_alerta -= dt

        percibidos = self.olidos + self.vistos
        depredador = sentidos.mas_cercano(self, percibidos, "depredador")
        if depredador:
            self.miedo = 1
            self.amenaza = Vector2(depredador.posicion)
            if self.espera_alerta <= 0:
                self.alerta = 1
                self.temblor = 1
                self.espera_alerta = 4
                mundo.avisar("alerta", self)
            return

        for otra in percibidos:
            if otra.especie == "criatura" and otra.alerta > 0.3 and otra.amenaza:
                self.miedo = max(self.miedo, 0.8)
                self.amenaza = Vector2(otra.amenaza)

        self.miedo = max(0, self.miedo - dt / ajustes.SEGUNDOS_DE_MIEDO)
        if self.miedo == 0:
            self.amenaza = None

    def es_familia(self, otro):
        return (otro.especie == self.especie and otro.disponible
                and abs(otro.tono - self.tono) < ajustes.PARENTESCO)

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
                    mundo.alimentos.remove(candidata)
                    self.empezar_a_absorber(candidata, candidata.valor_energetico, mundo)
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

        return self.explorar(dt)

    def explorar(self, dt):
        """Pasea en curvas amplias y, si ve a su familia, nada con ella."""
        self.estado = "explorando"
        paseo = math.sin(self.edad * 0.9 + self.fase) + math.sin(self.edad * 0.37)
        rumbo = self.direccion + paseo * 0.6 * dt
        impulso = 0.6 + 0.5 * self.hambre

        familia = [otro for otro in self.vistos if self.es_familia(otro)]
        if familia and ajustes.FUERZA_DE_GRUPO:
            self.estado = "en grupo"
            centro = sum((o.posicion for o in familia), Vector2()) / len(familia)
            juntos = sum((_vector(o.direccion) for o in familia), Vector2()) / len(familia)
            hacia = centro - self.posicion
            if hacia.length() > 0:
                hacia = hacia.normalize() * min(1, hacia.length() / 80)
            deseo = _vector(rumbo) + (juntos + hacia * 0.6) * ajustes.FUERZA_DE_GRUPO
            if deseo.length() > 0:
                # Se acomoda poco a poco, sin giros bruscos
                diferencia = sentidos.normalizar_angulo(
                    math.atan2(deseo.y, deseo.x) - self.direccion)
                rumbo = self.direccion + diferencia * min(1, 2.5 * dt)
        return rumbo, impulso

    def moverse(self, rumbo, impulso, dt, mundo):
        """Gira hacia el rumbo y avanza. Devuelve el esfuerzo hecho."""
        deseo = _vector(rumbo)

        # No amontonarse con las criaturas que percibe cerca
        for otro in {*self.olidos, *self.vistos}:
            if otro.especie == self.especie and otro.disponible:
                separacion = self.posicion - otro.posicion
                espacio = (self.radio + otro.radio) * 1.25
                distancia = separacion.length()
                if 0 < distancia < espacio:
                    empuje = separacion / distancia * (1 - distancia / espacio)
                    deseo += empuje * 1.5
                    self.posicion += empuje * 25 * dt

        # Alejarse de los bordes
        margen = 45
        if self.estado in ("explorando", "en grupo", "huyendo", "descansando"):
            deseo.x += max(0, margen - self.posicion.x) / margen * 2
            deseo.x -= max(0, self.posicion.x - mundo.ancho + margen) / margen * 2
            deseo.y += max(0, margen - self.posicion.y) / margen * 2
            deseo.y -= max(0, self.posicion.y - mundo.alto + margen) / margen * 2
        if self.estado == "huyendo":
            deseo = self.esquivar_pared(deseo, mundo)

        diferencia = sentidos.normalizar_angulo(
            math.atan2(deseo.y, deseo.x) - self.direccion
        )
        giro = ajustes.GIRO_CRIATURA * dt * max(1, impulso) * min(1, impulso * 2)
        self.direccion = sentidos.normalizar_angulo(
            self.direccion + max(-giro, min(giro, diferencia))
        )

        # Frena en las curvas cerradas para no quedarse dando vueltas
        esfuerzo = impulso * max(0.15, math.cos(diferencia))
        # Avanza a brazadas, como una medusa
        self.nado += dt * (2.5 + 5 * esfuerzo)
        brazada = 1 + 0.35 * math.sin(self.nado)
        self.posicion += _vector(self.direccion) * self.velocidad * esfuerzo * brazada * dt
        self.posicion += mundo.ambiente.corriente(*self.posicion) * 0.6 * dt

        self.posicion.x = max(self.radio, min(mundo.ancho - self.radio, self.posicion.x))
        self.posicion.y = max(self.radio, min(mundo.alto - self.radio, self.posicion.y))
        return esfuerzo

    def esquivar_pared(self, deseo, mundo):
        """Al huir no se queda contra el borde: se desliza y escapa de lado."""
        margen = 60
        lado = 1 if self.semilla % 2 else -1
        x, y = self.posicion
        if x < margen or x > mundo.ancho - margen:
            adentro = 1 if x < margen else -1
            if deseo.x * adentro < 0.4:
                sentido = math.copysign(1, deseo.y) if abs(deseo.y) > 0.3 else lado
                deseo = Vector2(0.4 * adentro, sentido)
        if y < margen or y > mundo.alto - margen:
            adentro = 1 if y < margen else -1
            if deseo.y * adentro < 0.4:
                sentido = math.copysign(1, deseo.x) if abs(deseo.x) > 0.3 else lado
                deseo = Vector2(sentido, 0.4 * adentro)
        return deseo

    # --- Alimentarse ---

    def toca(self, alimento):
        distancia = self.posicion.distance_to(alimento.posicion)
        return distancia < self.radio + alimento.radio * 0.8

    def empezar_a_absorber(self, alimento, energia, mundo):
        alimento.disponible = False
        self.absorcion = Absorcion(alimento, energia, alimento.posicion - self.posicion)
        self.estado = "absorbiendo"
        self.temblor = 1
        mundo.avisar("comer" if alimento.especie == "planta" else "cazar", self)

    def absorber(self, dt):
        """El alimento entra en la celula y se disuelve en energia."""
        if not self.absorcion:
            return
        absorcion = self.absorcion
        paso = min(dt / ajustes.SEGUNDOS_PARA_ABSORBER, 1 - absorcion.avance)
        absorcion.avance += paso
        absorcion.desplazamiento *= math.exp(-1.8 * dt)
        self.energia = min(
            ajustes.ENERGIA_MAXIMA,
            self.energia + absorcion.energia * paso,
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
                and mundo.hay_espacio_para(self)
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
        self.espera_division = _variar(self.segundos_entre_divisiones, 0.3)
        self.energia /= 2
        self.tamano = 0.7
        self.longevidad = _variar(ajustes.LONGEVIDAD, 0.25)
        self.temblor = 1

        hija = type(self)(self.posicion + separacion, madre=self)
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
        # Ser grande, veloz o de sentidos agudos tiene su precio
        cuerpo = 0.6 * self.proporcion("radio_adulto") + 0.2 * (
            self.proporcion("rango_olfato") + self.proporcion("rango_visual"))
        nadar = esfuerzo * self.proporcion("velocidad") ** 2
        gasto = self.gasto * (
            ajustes.GASTO_REPOSO * cuerpo + ajustes.GASTO_MOVIMIENTO * nadar)
        self.energia = max(0, self.energia - gasto * dt)

        if self.energia <= 0:
            self.vida = max(0, self.vida - ajustes.DANIO_POR_HAMBRE * dt)
        elif self.longevidad <= 0:
            # De vieja se apaga poco a poco
            self.vida = max(0, self.vida - 12 * dt)
        elif self.energia > ajustes.ENERGIA_PARA_CURARSE:
            self.vida = min(ajustes.VIDA_MAXIMA, self.vida + ajustes.CURACION * dt)

        if self.vida <= 0:
            self.morir()

    def morir(self):
        self.vida = 0
        self.disponible = False
        self.estado = "muerta"
        self.olidos = []
        self.vistos = []
