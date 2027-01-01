import itertools
import math
import random

from pygame import Vector2

from configuracion import ajustes, especies
from sistemas import sentidos

_siguiente_id = itertools.count(1)


def continuar_numeracion(desde):
    """Al abrir un mundo guardado, para no repetir identidades."""
    global _siguiente_id
    _siguiente_id = itertools.count(desde)


def _variar(valor, margen):
    return valor * random.uniform(1 - margen, 1 + margen)


class Absorcion:
    """Un alimento que se esta fusionando con quien lo comio."""

    def __init__(self, alimento, energia, desplazamiento):
        self.alimento = alimento
        self.energia = energia
        self.desplazamiento = desplazamiento    # respecto al centro del cuerpo
        self.radio = alimento.radio
        self.avance = 0                         # de 0 (lo toca) a 1 (fusionado)


class Organismo:
    """Un ser de luz que siente hambre y miedo, absorbe plantas y se divide.

    Piensa unas cinco veces por segundo (percibir, sentir y decidir) y se mueve
    en todos los cuadros. Asi pueden vivir cientos a la vez."""

    especie = "criatura"
    razas = tuple(especies.PRESAS)
    agilidad = 1                # que tan cerrado gira

    def __init__(self, posicion, madre=None, raza=None):
        self.id = next(_siguiente_id)
        self.madre = madre.id if madre else None
        self.raza = madre.raza if madre else raza or random.choice(self.razas)
        tipo = self.tipo
        self.posicion = Vector2(posicion)
        self.direccion = random.uniform(-math.pi, math.pi)

        # Los primeros nacen al azar; las hijas se parecen a su madre
        margen = ajustes.MUTACION if madre else ajustes.VARIACION_INDIVIDUAL
        for rasgo, tipico in tipo.rasgos.items():
            valor = _variar(getattr(madre, rasgo) if madre else tipico, margen)
            setattr(self, rasgo, max(tipico * 0.6, min(tipico * 1.7, valor)))

        if madre:
            tono = madre.tono + random.uniform(-1, 1) * ajustes.MUTACION_TONO
            self.tono = max(tipo.tonos[0], min(tipo.tonos[1], tono))
            self.forma = madre.forma
            self.simetria = madre.simetria
            if random.random() < ajustes.MUTACION_DE_FORMA:
                self.simetria = max(3, min(8, self.simetria + random.choice((-1, 1))))
                if random.random() < 0.3:
                    self.forma = random.choice(tipo.formas)
            self.energia = madre.energia
            self.tamano = madre.tamano
            self.generacion = madre.generacion + 1
            self.resistencia_toxica = self._heredar(madre.resistencia_toxica)
            self.resistencia_calor = self._heredar(madre.resistencia_calor)
            self.nido = madre.nido
        else:
            # Cada raza empieza con dos familias de colores vecinos
            minimo, maximo = tipo.tonos
            self.tono = minimo + (maximo - minimo) * random.choice((0.25, 0.75))
            self.forma = random.choice(tipo.formas)
            self.simetria = random.randint(3, 8)
            self.energia = random.uniform(50, 90)
            self.tamano = 1
            self.generacion = 1
            self.resistencia_toxica = tipo.aguante + random.uniform(0, 0.35)
            self.resistencia_calor = tipo.aguante + random.uniform(0, 0.35)
            self.nido = None

        self.simbionte = None       # la luminaria que la acompana
        self.infeccion = 0          # segundos que le quedan de plaga
        self.inmunidad = 0
        self.gasto_zona = 1

        self.angulo_visual = math.radians(ajustes.ANGULO_VISUAL)
        self.vida = ajustes.VIDA_MAXIMA
        self.edad = 0
        self.longevidad = _variar(ajustes.LONGEVIDAD, 0.25)
        self.disponible = True      # False cuando muere o lo absorben

        # Lo que percibe: plantas, criaturas y depredadores
        self.olidos = []
        self.vistos = []
        self.espera_pensar = random.uniform(0, ajustes.SEGUNDOS_ENTRE_PERCEPCIONES)

        # Lo que siente
        self.miedo = 0
        self.amenaza = None         # ultimo lugar donde noto un depredador
        self.alerta = 0             # destello con el que avisa a los demas
        self.espera_alerta = 0

        # Lo que decidio
        self.estado = "explorando"
        self.objetivo = None        # a quien se acerca
        self.pariente = None        # con quien nada en grupo
        self.rumbo = self.direccion
        self.impulso = 0.6          # 1 es su velocidad normal
        self.desvio = 0             # imprecision del olfato
        self.empuje = (0, 0)        # para no amontonarse

        self.absorcion = None
        self.division = None        # avance de 0 a 1 mientras se divide
        self.espera_division = _variar(tipo.espera_division, 0.3)

        self.nado = random.uniform(0, math.tau)
        self.animacion = random.random()
        self.pulso = 0              # destello al comer o dividirse
        self.fase = random.uniform(0, math.tau)
        self.semilla = random.randrange(1_000_000)

        # Como se ve su inercia; lo calcula visualizaciones/detalles.py
        self.estira = self.ladeo = self.susto = 0
        self.rumbo_visto = self.direccion
        self.miedo_visto = 0

    @property
    def tipo(self):
        """Los datos de su raza."""
        return especies.RAZAS[self.raza]

    def herir(self, danio):
        """Las razas resistentes pierden menos vida con el mismo golpe."""
        self.vida -= danio / self.tipo.resistencia

    @staticmethod
    def _heredar(resistencia):
        return max(0, min(1, resistencia + random.uniform(-0.1, 0.1)))

    @property
    def radio(self):
        return self.radio_adulto * self.tamano

    @property
    def hambre(self):
        return 1 - self.energia / ajustes.ENERGIA_MAXIMA

    def proporcion(self, rasgo):
        """1 si el rasgo es el tipico de la especie, 2 si es el doble."""
        return getattr(self, rasgo) / especies.RASGOS[self.raza][rasgo]

    def esta_vivo(self):
        return self.vida > 0

    def actualizar(self, dt, mundo):
        self.edad += dt
        self.longevidad -= dt
        if self.tamano < 1:
            self.tamano = min(1, self.tamano + 0.3 * dt / ajustes.SEGUNDOS_PARA_CRECER)
        if self.pulso > 0:
            self.pulso = max(0, self.pulso - 1.2 * dt)

        self.espera_pensar -= dt
        if self.espera_pensar <= 0:
            self.pensar(ajustes.SEGUNDOS_ENTRE_PERCEPCIONES - self.espera_pensar, mundo)
            self.espera_pensar = ajustes.SEGUNDOS_ENTRE_PERCEPCIONES

        if self.objetivo:
            self.perseguir(mundo)
        self.moverse(dt, mundo)
        if self.absorcion:
            self.absorber(dt)
        self.reproducirse(dt, mundo)
        self.consumir_energia(dt)

    # --- Pensar ---

    def pensar(self, dt, mundo):
        self.olidos, self.vistos = sentidos.percibir(
            self, self.que_le_interesa(mundo), self.alcance_visual(mundo))
        zona = self.vivir_en_zona(dt, mundo)
        if self.infeccion > 0 or self.inmunidad > 0:
            self.pasar_plaga(dt)
        self.sentir(dt, mundo)
        self.objetivo = self.pariente = None
        self.desvio = 0
        self.decidir(mundo)
        if zona and zona.tipo == "toxica":
            self.salir_de_lo_toxico(zona)
        self.separarse()

    def alcance_visual(self, mundo):
        # Con una luminaria al lado, la noche no la afecta
        return 1.1 if self.simbionte else mundo.ambiente.alcance_visual()

    def vivir_en_zona(self, dt, mundo):
        """Los desiertos cansan y lo toxico hiere, salvo a quien heredo
        resistencia. Asi cada familia se adapta al lugar donde vive."""
        zona = mundo.zonas.en(self.posicion.x, self.posicion.y)
        self.gasto_zona = 1
        if zona:
            if zona.tipo == "desierto":
                self.gasto_zona += ajustes.CALOR_DEL_DESIERTO * (1 - self.resistencia_calor)
            elif zona.tipo == "toxica":
                self.herir(ajustes.DANIO_TOXICO * (1 - self.resistencia_toxica) ** 2 * dt)
        return zona

    def salir_de_lo_toxico(self, zona):
        if self.resistencia_toxica < 0.6 and self.vida < 85 and not self.absorcion:
            self.estado = "escapando del veneno"
            self.objetivo = None
            self.rumbo = math.atan2(self.posicion.y - zona.posicion.y,
                                    self.posicion.x - zona.posicion.x)
            self.impulso = max(self.impulso, 1.2)

    def contagiar(self):
        if self.infeccion <= 0 and self.inmunidad <= 0:
            self.infeccion = ajustes.SEGUNDOS_DE_PLAGA

    def pasar_plaga(self, dt):
        self.inmunidad = max(0, self.inmunidad - dt)
        if self.infeccion <= 0:
            return
        self.infeccion -= dt
        self.herir(ajustes.DANIO_DE_PLAGA * dt)
        if self.infeccion <= 0:
            self.inmunidad = 60         # quien sobrevive queda protegida
        for otra in self.olidos:
            if (otra.especie == self.especie and random.random() < 0.3 * dt
                    and otra.posicion.distance_to(self.posicion) < 45):
                otra.contagiar()

    def que_le_interesa(self, mundo):
        if self.hambre > ajustes.HAMBRE_PARA_BUSCAR and not self.absorcion:
            return mundo.mapa_criaturas, mundo.mapa_depredadores, mundo.mapa_plantas
        return mundo.mapa_criaturas, mundo.mapa_depredadores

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
                self.espera_alerta = 4
                mundo.avisar("alerta", self)
            return

        for otra in percibidos:
            if otra.especie == "criatura" and otra.alerta > 0.3 and otra.amenaza:
                self.miedo = max(self.miedo, 0.8)
                self.amenaza = Vector2(otra.amenaza)
                break

        self.miedo = max(0, self.miedo - dt / ajustes.SEGUNDOS_DE_MIEDO)
        if self.miedo == 0:
            self.amenaza = None

    def decidir(self, mundo):
        """Elige hacia donde ir y con cuanto impulso."""
        if self.amenaza:
            self.estado = "huyendo"
            self.rumbo = math.atan2(self.posicion.y - self.amenaza.y,
                                    self.posicion.x - self.amenaza.x)
            self.impulso = 1 + (ajustes.IMPULSO_AL_HUIR - 1) * self.miedo
            self.buscar_refugio(mundo)
            self.esquivar_pared(mundo)
        elif self.division is not None:
            self.quedarse("dividiéndose", 0.05)
        elif self.absorcion:
            self.quedarse("absorbiendo", 0.2)
        elif not self.buscar_comida() and not self.defender_nido():
            self.explorar(mundo)

    def buscar_refugio(self, mundo):
        """El superdepredador no come criaturas: huyen hacia el, porque asusta
        a quien las persigue."""
        for gigante in mundo.gigantes:
            hacia = gigante.posicion - self.posicion
            if 90 < hacia.length() < 420:
                self.estado = "buscando refugio"
                self.rumbo = math.atan2(
                    math.sin(self.rumbo) + hacia.y / hacia.length() * 1.1,
                    math.cos(self.rumbo) + hacia.x / hacia.length() * 1.1)
                return

    def defender_nido(self):
        """Echa de su territorio a las criaturas de otras familias."""
        nido = self.nido
        if not nido or self.energia < 45 or not nido.contiene(self.posicion):
            return False
        for otra in self.vistos:
            if (otra.especie == "criatura" and otra.disponible
                    and abs(otra.tono - self.tono) > ajustes.DISTANCIA_DE_RIVAL
                    and nido.contiene(otra.posicion)):
                self.estado = "defendiendo su nido"
                self.rumbo = sentidos.angulo_hacia(self, otra)
                self.impulso = 1.4
                distancia = self.posicion.distance_to(otra.posicion)
                if distancia < self.radio + otra.radio + 14 and otra.miedo < 0.4:
                    otra.miedo = 0.7
                    otra.amenaza = Vector2(self.posicion)
                    otra.energia = max(0, otra.energia - 3)
                    nido.defensa = 1
                    self.pulso = 0.6
                return True
        return False

    def quedarse(self, estado, impulso):
        self.estado = estado
        self.rumbo = self.direccion
        self.impulso = impulso

    def buscar_comida(self):
        if self.hambre <= ajustes.HAMBRE_PARA_BUSCAR:
            return False
        self.impulso = 1 + ajustes.PRISA_POR_HAMBRE * self.hambre
        dieta = self.tipo.dieta
        planta = sentidos.mas_cercano(self, self.vistos, "planta", dieta)
        if planta:
            self.estado = "viendo comida"
            self.objetivo = planta
            return True
        planta = sentidos.mas_cercano(self, self.olidos, "planta", dieta)
        if planta:
            # El olor da una idea aproximada, mas confusa cuanto mas lejos
            self.estado = "oliendo comida"
            self.objetivo = planta
            lejania = self.posicion.distance_to(planta.posicion) / self.rango_olfato
            self.desvio = math.sin(self.edad * 3 + self.fase) * 0.7 * lejania
            return True
        return False

    def explorar(self, mundo):
        """Pasea en curvas amplias y, si ve a su familia, nada con ella."""
        self.estado = "explorando"
        paseo = math.sin(self.edad * 0.9 + self.fase) + math.sin(self.edad * 0.37)
        self.rumbo = self.direccion + paseo * 0.35
        self.impulso = 0.6 + 0.5 * self.hambre
        self.nadar_en_grupo()
        self.volver_al_nido(mundo)
        self.volver_adentro(mundo)

    def volver_al_nido(self, mundo):
        if self.nido and self.nido not in mundo.nidos.lista:
            self.nido = None
        if not self.nido:
            self.nido = mundo.nidos.buscar_o_fundar(self)
            return
        hacia = self.nido.posicion - self.posicion
        distancia = hacia.length()
        if distancia > 700 or abs(self.nido.tono - self.tono) > ajustes.PARENTESCO * 1.5:
            self.nido = None        # se fue muy lejos, o su linaje ya cambio
        elif distancia > self.nido.radio * 0.8:
            self.estado = "volviendo al nido"
            self.rumbo = math.atan2(
                math.sin(self.rumbo) + hacia.y / distancia * 0.9,
                math.cos(self.rumbo) + hacia.x / distancia * 0.9)

    def es_familia(self, otro):
        return (otro.especie == self.especie and otro.raza == self.raza
                and abs(otro.tono - self.tono) < ajustes.PARENTESCO)

    def nadar_en_grupo(self):
        familia = [otro for otro in self.vistos if self.es_familia(otro)][:6]
        if not familia or not ajustes.FUERZA_DE_GRUPO:
            return
        self.estado = "en grupo"
        self.pariente = sentidos.mas_cercano(self, familia, self.especie)
        x = y = dx = dy = 0
        for otro in familia:
            x += otro.posicion.x - self.posicion.x
            y += otro.posicion.y - self.posicion.y
            dx += math.cos(otro.direccion)
            dy += math.sin(otro.direccion)
        cuantos = len(familia)
        fuerza = ajustes.FUERZA_DE_GRUPO / cuantos
        self.rumbo = math.atan2(
            math.sin(self.rumbo) + (dy + y / 130) * fuerza,
            math.cos(self.rumbo) + (dx + x / 130) * fuerza,
        )

    def volver_adentro(self, mundo):
        """Da la vuelta con calma antes de llegar al borde."""
        margen = 70
        x, y = self.posicion
        if margen < x < mundo.ancho - margen and margen < y < mundo.alto - margen:
            return
        dx, dy = math.cos(self.rumbo), math.sin(self.rumbo)
        dx += max(0, margen - x) / margen * 2 - max(0, x - mundo.ancho + margen) / margen * 2
        dy += max(0, margen - y) / margen * 2 - max(0, y - mundo.alto + margen) / margen * 2
        self.rumbo = math.atan2(dy, dx)

    def esquivar_pared(self, mundo):
        """Al huir no se queda contra el borde: se desliza y escapa de lado."""
        margen = 60
        x, y = self.posicion
        lado = 1 if self.semilla % 2 else -1
        dx, dy = math.cos(self.rumbo), math.sin(self.rumbo)
        if x < margen or x > mundo.ancho - margen:
            adentro = 1 if x < margen else -1
            if dx * adentro < 0.4:
                dx, dy = 0.4 * adentro, math.copysign(1, dy) if abs(dy) > 0.3 else lado
        if y < margen or y > mundo.alto - margen:
            adentro = 1 if y < margen else -1
            if dy * adentro < 0.4:
                dx, dy = math.copysign(1, dx) if abs(dx) > 0.3 else lado, 0.4 * adentro
        self.rumbo = math.atan2(dy, dx)

    def separarse(self):
        """Calcula el empuje que lo aleja de los suyos cuando estan muy juntos."""
        x = y = 0
        for otro in self.olidos:
            if otro.especie == self.especie:
                dx = self.posicion.x - otro.posicion.x
                dy = self.posicion.y - otro.posicion.y
                espacio = (self.radio + otro.radio) * 1.4
                distancia = math.hypot(dx, dy)
                if 0 < distancia < espacio:
                    fuerza = (1 / distancia - 1 / espacio) * 45
                    x += dx * fuerza
                    y += dy * fuerza
        largo = math.hypot(x, y)
        if largo > 45:
            x, y = x / largo * 45, y / largo * 45
        self.empuje = (x, y)

    # --- Moverse ---

    def perseguir(self, mundo):
        objetivo = self.objetivo
        if not objetivo.disponible:
            self.objetivo = None
            self.espera_pensar = 0
            return
        dx = objetivo.posicion.x - self.posicion.x
        dy = objetivo.posicion.y - self.posicion.y
        self.rumbo = math.atan2(dy, dx) + self.desvio
        alcance = self.radio + objetivo.radio * 0.8
        if dx * dx + dy * dy < alcance * alcance:
            self.objetivo = None
            self.atrapar(objetivo, mundo)

    def moverse(self, dt, mundo):
        """Gira hacia el rumbo y avanza a brazadas, como una medusa."""
        impulso = self.impulso
        diferencia = (self.rumbo - self.direccion + math.pi) % math.tau - math.pi
        giro = self.agilidad * ajustes.GIRO_CRIATURA * dt * max(1, impulso) * min(1, impulso * 2)
        self.direccion += max(-giro, min(giro, diferencia))

        # Frena en las curvas cerradas para no quedarse dando vueltas
        self.esfuerzo = impulso * max(0.15, math.cos(diferencia))
        self.nado += dt * (2.5 + 5 * self.esfuerzo)
        avance = self.velocidad * self.esfuerzo * (1 + 0.35 * math.sin(self.nado))
        corriente_x, corriente_y = mundo.ambiente.corriente(self.posicion.x, self.posicion.y)

        x = self.posicion.x + dt * (
            math.cos(self.direccion) * avance + self.empuje[0] + corriente_x * 0.6)
        y = self.posicion.y + dt * (
            math.sin(self.direccion) * avance + self.empuje[1] + corriente_y * 0.6)
        margen = self.radio_adulto
        self.posicion.x = max(margen, min(mundo.ancho - margen, x))
        self.posicion.y = max(margen, min(mundo.alto - margen, y))

    # --- Alimentarse ---

    def atrapar(self, planta, mundo):
        self.empezar_a_absorber(planta, planta.valor_energetico * self.tipo.provecho, mundo)

    def empezar_a_absorber(self, alimento, energia, mundo):
        alimento.disponible = False
        self.absorcion = Absorcion(alimento, energia, alimento.posicion - self.posicion)
        self.pulso = 1
        self.quedarse("absorbiendo", 0.2)
        mundo.avisar("comer" if alimento.especie == "planta" else "cazar", self)

    def absorber(self, dt):
        """El alimento entra en el cuerpo y se disuelve en energia."""
        absorcion = self.absorcion
        paso = min(dt / ajustes.SEGUNDOS_PARA_ABSORBER, 1 - absorcion.avance)
        absorcion.avance += paso
        absorcion.desplazamiento *= math.exp(-1.8 * dt)
        self.energia = min(ajustes.ENERGIA_MAXIMA, self.energia + absorcion.energia * paso)
        if absorcion.avance >= 1:
            if absorcion.alimento.especie == "planta" and self.tipo.curacion:
                # Cuanto mas madura la planta, mas la recupera
                madurez = absorcion.alimento.valor_energetico / absorcion.alimento.valor_maximo
                self.vida = min(ajustes.VIDA_MAXIMA, self.vida + self.tipo.curacion * madurez)
                self.pulso = max(self.pulso, self.tipo.curacion / 70)
            self.absorcion = None

    # --- Reproducirse ---

    def reproducirse(self, dt, mundo):
        """Se desdobla en dos figuras que se reparten la energia."""
        if self.division is None:
            self.espera_division -= dt
            if (
                self.espera_division <= 0
                and self.energia >= ajustes.ENERGIA_PARA_DIVIDIRSE
                and self.tamano >= 1
                and not self.absorcion
                and not self.amenaza
            ):
                if mundo.hay_espacio_para(self):
                    self.division = 0
                    mundo.dividiendose += 1
                else:
                    self.espera_division = 3
            return

        self.division += dt / ajustes.SEGUNDOS_DIVIDIENDOSE
        if self.division < 1:
            return

        lado = Vector2(self.radio * 0.9, 0).rotate_rad(self.direccion + math.pi / 2)
        self.division = None
        mundo.dividiendose -= 1
        self.espera_division = _variar(self.tipo.espera_division, 0.3)
        self.energia /= 2
        self.tamano = 0.7
        self.longevidad = _variar(ajustes.LONGEVIDAD, 0.25)
        self.pulso = 1

        hija = type(self)(self.posicion + lado, madre=self)
        self.posicion -= lado
        hija.direccion = self.direccion + 0.8
        self.direccion -= 0.8
        hija.pulso = 1
        mundo.nacer(hija)

    # --- Energia y muerte ---

    def consumir_energia(self, dt):
        # Ser grande, veloz o de sentidos agudos tiene su precio
        cuerpo = 0.6 * self.proporcion("radio_adulto") + 0.2 * (
            self.proporcion("rango_olfato") + self.proporcion("rango_visual"))
        nadar = self.esfuerzo * self.proporcion("velocidad") ** 2
        gasto = self.tipo.gasto * self.gasto_zona * (
            ajustes.GASTO_REPOSO * cuerpo + ajustes.GASTO_MOVIMIENTO * nadar)
        self.energia = max(0, self.energia - gasto * dt)

        if self.energia <= 0:
            self.herir(ajustes.DANIO_POR_HAMBRE * dt)
        elif self.longevidad <= 0:
            self.vida -= 12 * dt        # de viejo se apaga poco a poco
        elif self.energia > ajustes.ENERGIA_PARA_CURARSE:
            self.vida = min(ajustes.VIDA_MAXIMA, self.vida + ajustes.CURACION * dt)

        if self.vida <= 0:
            self.morir()

    def morir(self):
        self.vida = 0
        self.disponible = False
        self.estado = "muerto"
