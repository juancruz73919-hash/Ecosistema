import itertools
import math
import random

from pygame import Vector2

from configuracion import ajustes, especies
from sistemas import sentidos
from sistemas.cerebro import ENTRADAS_DE_PRESA, INSTINTOS_DE_PRESA, Cerebro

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


class Mando:
    """Lo que pide quien juega cuando maneja a un ser vivo."""

    def __init__(self):
        self.x = self.y = 0         # hacia donde, de -1 a 1
        self.correr = self.esconderse = False
        self.dividirse = self.llamar = False


class Organismo:
    """Un ser de luz que siente hambre y miedo, absorbe plantas y se divide.

    Piensa unas cinco veces por segundo (percibir, sentir y decidir) y se mueve
    en todos los cuadros. Asi pueden vivir cientos a la vez."""

    especie = "criatura"
    razas = tuple(especies.PRESAS)
    agilidad = 1                # que tan cerrado gira
    vuela = False               # si pasa por encima de los muros
    entradas = ENTRADAS_DE_PRESA
    instintos = INSTINTOS_DE_PRESA

    def __init__(self, posicion, madre=None, raza=None, padre=None):
        self.id = next(_siguiente_id)
        self.madre = madre.id if madre else None
        self.raza = madre.raza if madre else raza or random.choice(self.razas)
        tipo = self.tipo
        self.posicion = Vector2(posicion)
        self.direccion = random.uniform(-math.pi, math.pi)

        # Los primeros nacen al azar; las hijas se parecen a su madre
        margen = ajustes.MUTACION if madre else ajustes.VARIACION_INDIVIDUAL
        for rasgo, tipico in tipo.rasgos.items():
            # Con pareja, cada rasgo viene de una o de la otra
            origen = padre if padre and random.random() < 0.5 else madre
            valor = _variar(getattr(origen, rasgo) if origen else tipico, margen)
            setattr(self, rasgo, max(tipico * 0.6, min(tipico * 1.7, valor)))

        if madre:
            tono = madre.tono + random.uniform(-1, 1) * ajustes.MUTACION_TONO
            minimo, maximo = tipo.tonos
            if madre.linaje and madre.linaje.propia:
                minimo, maximo = madre.linaje.tono - 0.02, madre.linaje.tono + 0.02
            self.tono = max(minimo, min(maximo, tono))
            self.forma = madre.forma
            self.simetria = madre.simetria
            if random.random() < ajustes.MUTACION_DE_FORMA:
                self.simetria = max(3, min(8, self.simetria + random.choice((-1, 1))))
                if random.random() < 0.3 and self.forma in tipo.formas:
                    self.forma = random.choice(tipo.formas)
            self.energia = madre.energia
            self.tamano = madre.tamano
            self.generacion = madre.generacion + 1
            self.resistencia_toxica = self._heredar(madre.resistencia_toxica)
            self.resistencia_calor = self._heredar(madre.resistencia_calor)
            self.sigilo = self._heredar(madre.sigilo)
            self.defensas = self._heredar(madre.defensas)
            self.nido = madre.nido
            self.linaje = madre.linaje
            self.cerebro = madre.cerebro.heredar(self.instintos, padre and padre.cerebro)
            # Como es una mitad de su madre, recuerda lo mismo que ella
            self.lugar_comida = madre.lugar_comida and Vector2(madre.lugar_comida)
            self.lugar_peligro = madre.lugar_peligro and Vector2(madre.lugar_peligro)
            self.inmune_a = madre.inmune_a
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
            self.sigilo = random.uniform(0.1, 0.5)
            self.defensas = random.uniform(0.05, 0.45)
            self.nido = None
            self.linaje = None      # su especie; se la pone el mundo al agregarla
            self.cerebro = Cerebro(self.entradas, self.instintos)
            self.lugar_comida = self.lugar_peligro = None
            self.inmune_a = 0
        self.recuerdo_comida = self.recuerdo_peligro = 1    # se borran con el tiempo

        self.simbionte = None       # la luminaria que la acompana
        self.parasito = None
        self.cepa = 0               # de cual plaga se enfermo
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
        self.acecho = ""            # raza del cazador del que escapa
        self.amenaza = None         # ultimo lugar donde noto un depredador
        self.alerta = 0             # destello con el que avisa a los demas
        self.espera_alerta = 0
        self.senal = ""             # pulso de luz: "comida" o "pareja"
        self.fuerza_senal = 0
        self.llamando = 0           # segundos que lleva buscando pareja
        self.padre = None           # con quien mezclara sus rasgos
        self.camuflaje = 0          # de 0 a 1: cuanto se confunde con el fondo
        self.disfraz = 0            # de 0 a 1: cuanto parece una planta
        self.escondida = False
        self.en_cueva = False

        # Lo que decidio
        self.estado = "explorando"
        self.objetivo = None        # a quien se acerca
        self.pariente = None        # con quien nada en grupo
        self.rumbo = self.direccion
        self.impulso = 0.6          # 1 es su velocidad normal
        self.desvio = 0             # imprecision del olfato
        self.rodeo = 0              # cuanto se aparta para rodear un muro
        self.bloqueos = 0           # veces seguidas que choco buscando algo
        self.ignorado = None        # lo que dejo de perseguir por no poder llegar
        self.mando = None           # quien juega, si la esta manejando
        self.empuje = (0, 0)        # para no amontonarse
        self.corriente = (0, 0)     # como arrastra el agua donde esta
        self.esfuerzo = 0

        self.absorcion = None
        self.division = None        # avance de 0 a 1 mientras se divide
        self.espera_division = _variar(tipo.espera_division, 0.3)

        self.nado = random.uniform(0, math.tau)
        self.animacion = random.random()
        self.pulso = 0              # destello al comer o dividirse
        self.fase = random.uniform(0, math.tau)
        self.semilla = random.randrange(1_000_000)

        # Su historia, para contarla al seguirla
        self.hijas = self.comidas = self.escapes = 0
        self.historia = []
        self.anotar("Se separó de su madre" if madre else "Llegó al mundo")

        # Como se ve su inercia; lo calcula visualizaciones/detalles.py
        self.estira = self.ladeo = self.susto = 0
        self.rumbo_visto = self.direccion
        self.miedo_visto = 0

    @property
    def tipo(self):
        """Los datos de su raza."""
        return especies.RAZAS[self.raza]

    def anotar(self, texto):
        """Guarda sus ultimos momentos importantes."""
        self.historia.append([int(self.edad), texto])
        del self.historia[:-8]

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

        if self.mando:
            self.obedecer(mundo)
        elif self.objetivo:
            self.perseguir(mundo)
        self.moverse(dt, mundo)
        if self.absorcion:
            self.absorber(dt)
        self.reproducirse(dt, mundo)
        if self.vida <= 0:
            self.morir()

    # --- Pensar ---

    def pensar(self, dt, mundo):
        self.consumir_energia(dt)
        self.corriente = mundo.ambiente.corriente(*self.posicion)
        self.olidos, self.vistos = sentidos.percibir(
            self, self.que_le_interesa(mundo), self.alcance_visual(mundo),
            None if self.vuela else mundo.relieve)
        zona = self.vivir_en_zona(dt, mundo)
        if self.infeccion > 0 or self.inmunidad > 0:
            self.pasar_plaga(dt, mundo)
        self.sentir(dt, mundo)
        self.objetivo = self.pariente = None
        self.desvio = self.rodeo = 0
        self.en_cueva = not self.vuela and mundo.relieve.en_cueva(*self.posicion)
        self.fuerza_senal = max(0, self.fuerza_senal - dt / 1.2)
        self.olvidar(dt)
        self.escondida = False
        if self.mando:
            self.escondida = self.mando.esconderse
        else:
            self.decidir(mundo)
            if zona and zona.tipo == "toxica":
                self.salir_de_lo_toxico(zona)
            if not self.vuela and mundo.relieve.hay_cerca(*self.posicion):
                self.rodear_muros(mundo.relieve)
            else:
                self.bloqueos = 0
        self.camuflarse(dt)
        self.separarse()

    def olvidar(self, dt):
        """Los recuerdos se borran poco a poco."""
        paso = dt / ajustes.SEGUNDOS_DE_RECUERDO
        if self.lugar_comida:
            self.recuerdo_comida -= paso
            if self.recuerdo_comida <= 0:
                self.lugar_comida = None
        if self.lugar_peligro:
            self.recuerdo_peligro -= paso
            if self.recuerdo_peligro <= 0:
                self.lugar_peligro = None

    def camuflarse(self, dt):
        """Quieta, apaga su luz hasta confundirse con el fondo."""
        meta = 0.4 + 0.6 * self.sigilo if self.escondida else 0
        paso = dt * 1.6
        self.camuflaje += max(-paso * 2, min(paso, meta - self.camuflaje))

    def rodear_muros(self, relieve):
        """Si hay un muro adelante, prueba hacia los lados hasta ver un paso."""
        x, y = self.posicion
        grande = self.corpulento
        rumbo = self.rumbo
        if self.objetivo:
            rumbo = sentidos.angulo_hacia(self, self.objetivo) + self.desvio

        def libre(angulo):
            dx, dy = math.cos(angulo), math.sin(angulo)
            return not any(relieve.es_solido(x + dx * d, y + dy * d, grande) for d in (22, 42, 62))

        if libre(rumbo):
            self.bloqueos = max(0, self.bloqueos - 1)
            return
        self.bloqueos += 1
        if self.bloqueos > 14:      # no hay por donde: busca otra cosa
            self.bloqueos = 0
            self.ignorado, self.objetivo = self.objetivo, None
            self.semilla += 1
            self.lugar_comida = None
        lado = 1 if self.semilla % 2 else -1
        for giro in (0.6, -0.6, 1.1, -1.1, 1.7, -1.7, 2.4, -2.4):
            if libre(rumbo + giro * lado):
                break
        self.rodeo = giro * lado
        if not self.objetivo:
            self.rumbo += self.rodeo

    @property
    def corpulento(self):
        """No cabe por las bocas de las cuevas."""
        return self.radio_adulto > 19 and not self.vuela

    def alcance_visual(self, mundo):
        # Con una luminaria al lado, la noche no la afecta
        alcance = 1.1 if self.simbionte else mundo.ambiente.alcance_visual()
        return alcance * (0.75 if self.en_cueva else 1)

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

    def contagiar(self, cepa=1):
        """Las defensas heredadas frenan el contagio, y quien ya paso por esa
        plaga no se vuelve a enfermar."""
        if (self.infeccion > 0 or self.inmunidad > 0 or self.inmune_a == cepa
                or random.random() < self.defensas * 0.8):
            return False
        self.infeccion = ajustes.SEGUNDOS_DE_PLAGA
        self.cepa = cepa
        self.anotar("Se contagió de la plaga")
        return True

    def pasar_plaga(self, dt, mundo):
        self.inmunidad = max(0, self.inmunidad - dt)
        if self.infeccion <= 0:
            return
        self.infeccion -= dt
        self.herir(ajustes.DANIO_DE_PLAGA * (1.15 - self.defensas) * dt)
        if self.infeccion <= 0:
            self.inmunidad = 60         # quien sobrevive queda protegida
            self.inmune_a = self.cepa
            self.defensas = min(1, self.defensas + 0.1)
            self.anotar("Venció a la plaga: ahora es inmune")
        for otra in self.olidos:
            if (otra.especie == self.especie and random.random() < 0.3 * dt
                    and otra.posicion.distance_to(self.posicion) < 45):
                # A veces la plaga cambia, y las inmunes vuelven a estar en riesgo
                if otra.contagiar(self.cepa + (random.random() < 0.02)):
                    mundo.avisar("contagio", otra)

    def que_le_interesa(self, mundo):
        if (self.hambre > ajustes.HAMBRE_PARA_BUSCAR or self.mando) and not self.absorcion:
            return mundo.mapa_criaturas, mundo.mapa_depredadores, mundo.mapa_plantas
        return mundo.mapa_criaturas, mundo.mapa_depredadores

    def sentir(self, dt, mundo):
        """El hambre sale de la energia. El miedo aparece al notar un
        depredador, o el destello de otra, y se pasa poco a poco."""
        self.alerta = max(0, self.alerta - dt / ajustes.SEGUNDOS_DE_ALERTA)
        self.espera_alerta -= dt

        percibidos = self.olidos + self.vistos
        # Un cazador disfrazado parece una planta hasta tenerlo muy cerca
        peligros = [p for p in percibidos if p.especie == "depredador" and (
            p.disfraz < 0.6 or p.posicion.distance_squared_to(self.posicion) < 1600)]
        depredador = sentidos.mas_cercano(self, peligros, "depredador")
        if depredador:
            if not self.amenaza:
                self.acecho = depredador.tipo.nombre
            self.miedo = 1
            self.amenaza = Vector2(depredador.posicion)
            self.lugar_peligro = Vector2(depredador.posicion)
            self.recuerdo_peligro = 1
            if self.espera_alerta <= 0 and not self.escondida:
                self.alerta = 1
                self.espera_alerta = 4
                mundo.avisar("alerta", self)
            return

        for otra in percibidos:
            if otra.especie != "criatura":
                continue
            if otra.alerta > 0.3 and otra.amenaza:
                self.miedo = max(self.miedo, 0.8)
                self.amenaza = Vector2(otra.amenaza)
                break
            if (otra.senal == "comida" and otra.fuerza_senal > 0.3 and otra.raza == self.raza
                    and self.lugar_comida is None and otra.lugar_comida):
                self.lugar_comida = Vector2(otra.lugar_comida)     # le cuenta donde comer
                self.recuerdo_comida = 0.6

        self.miedo = max(0, self.miedo - dt / ajustes.SEGUNDOS_DE_MIEDO)
        if self.miedo == 0 and self.amenaza:
            self.amenaza = None
            if self.acecho:
                self.escapes += 1
                self.cerebro.aprender(0.5)      # lo que hizo la salvo
                self.anotar(f"Escapó de {'una' if self.acecho == 'Centella' else 'un'} "
                            f"{self.acecho.lower()}")
                self.acecho = ""

    def cercania(self, objeto, alcance):
        """1 si lo toca, 0 si esta en el limite de lo que percibe."""
        return max(0, 1 - self.posicion.distance_to(objeto) / alcance) if objeto else 0

    def decidir(self, mundo):
        """Su cerebro elige que hacer entre lo que ahora es posible."""
        if self.division is not None and not self.amenaza:
            self.quedarse("dividiéndose", 0.05)
            return
        if self.absorcion and not self.amenaza:
            self.quedarse("absorbiendo", 0.2)
            return
        comida, a_la_vista = self.elegir_comida()
        familia = [otro for otro in self.vistos if self.es_familia(otro)][:6]
        refugio = None
        posibles = {"explorar"}
        if self.amenaza:
            posibles = {"huir", "esconderse"}
            if self.acecho:         # por un simple aviso no corre a la cueva
                refugio = mundo.relieve.refugio_cercano(
                    self.posicion, ajustes.ALCANCE_DE_REFUGIO)
        if comida:
            posibles.add("comer")
        elif self.lugar_comida and self.hambre > ajustes.HAMBRE_PARA_BUSCAR:
            posibles.add("recordar")
        if familia:
            posibles.add("agruparse")
        accion = self.cerebro.decidir((
            1, self.hambre, self.miedo,
            self.cercania(comida and comida.posicion, self.rango_visual),
            self.cercania(self.amenaza, 200), len(familia) / 6,
            self.vida / ajustes.VIDA_MAXIMA, 1 - mundo.ambiente.luz,
            self.recuerdo_comida if self.lugar_comida else 0,
            1 if refugio else 0, self.sigilo), posibles)

        if accion == "huir":
            self.huir(mundo)
        elif accion == "esconderse":
            self.esconderse(mundo, refugio)
        elif accion == "comer":
            self.ir_a_comer(comida, a_la_vista)
        elif self.defender_nido():
            pass
        elif accion == "recordar":
            self.volver_donde_comio(mundo)
        else:
            self.explorar(mundo, familia if accion == "agruparse" else ())

    def huir(self, mundo):
        self.estado = "huyendo"
        self.rumbo = math.atan2(self.posicion.y - self.amenaza.y,
                                self.posicion.x - self.amenaza.x)
        self.impulso = 1 + (ajustes.IMPULSO_AL_HUIR - 1) * self.miedo
        self.buscar_refugio(mundo)
        self.esquivar_pared(mundo)

    def esconderse(self, mundo, refugio):
        """Corre a una cueva si hay una cerca; si no, se queda quieta y apaga su
        luz para que no la encuentren."""
        if self.en_cueva:
            self.quedarse("escondida en una cueva", 0.05)
            self.escondida = True
        elif refugio:
            boca, cueva = refugio
            destino = cueva.centro if boca.distance_to(self.posicion) < 45 else boca
            self.estado = "corriendo a una cueva"
            self.rumbo = math.atan2(destino.y - self.posicion.y, destino.x - self.posicion.x)
            self.impulso = ajustes.IMPULSO_AL_HUIR
        else:
            self.quedarse("camuflada", 0.03)
            self.escondida = True

    def volver_donde_comio(self, mundo):
        self.estado = "recordando dónde comió"
        hacia = self.lugar_comida - self.posicion
        if hacia.length_squared() < 50 ** 2:
            self.lugar_comida = None        # ya no hay nada: lo olvida
            self.cerebro.aprender(-0.3)
            return
        self.rumbo = math.atan2(hacia.y, hacia.x)
        self.impulso = 1 + ajustes.PRISA_POR_HAMBRE * self.hambre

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

    def elegir_comida(self):
        """La comida mas cercana, y si la esta viendo o solo oliendo."""
        if self.hambre <= ajustes.HAMBRE_PARA_BUSCAR or self.absorcion:
            return None, False
        dieta = self.tipo.dieta
        planta = sentidos.mas_cercano(self, self.vistos, "planta", dieta, self.ignorado)
        # Con hambre, un cazador disfrazado tambien parece comida
        trampas = [v for v in self.vistos if v.disfraz > 0.8]
        if trampas:
            trampa = sentidos.mas_cercano(self, trampas, "depredador")
            if not planta or (trampa and trampa.posicion.distance_squared_to(self.posicion)
                              < planta.posicion.distance_squared_to(self.posicion)):
                return trampa, True
        if planta:
            return planta, True
        return sentidos.mas_cercano(self, self.olidos, "planta", dieta, self.ignorado), False

    def ir_a_comer(self, planta, a_la_vista):
        self.impulso = 1 + ajustes.PRISA_POR_HAMBRE * self.hambre
        self.objetivo = planta
        self.estado = "viendo comida" if a_la_vista else "oliendo comida"
        if not a_la_vista:
            # El olor da una idea aproximada, mas confusa cuanto mas lejos
            lejania = self.posicion.distance_to(planta.posicion) / self.rango_olfato
            self.desvio = math.sin(self.edad * 3 + self.fase) * 0.7 * lejania

    def explorar(self, mundo, familia=()):
        """Pasea en curvas amplias. Si quiere compania, nada con su familia."""
        self.estado = "explorando"
        paseo = math.sin(self.edad * 0.9 + self.fase) + math.sin(self.edad * 0.37)
        self.rumbo = self.direccion + paseo * 0.35
        self.impulso = 0.6 + 0.5 * self.hambre
        self.nadar_en_grupo(familia)
        self.volver_al_nido(mundo)
        self.atender_llamadas()
        self.evitar_peligro()
        if self.en_cueva:
            self.salir_de_la_cueva(mundo)
        self.volver_adentro(mundo)

    def atender_llamadas(self):
        """Si otra de su especie busca pareja y tiene energia, va hacia ella."""
        if self.energia < ajustes.ENERGIA_PARA_SER_PAREJA or self.tamano < 1:
            return
        for otra in self.vistos:
            if otra.senal == "pareja" and otra.fuerza_senal > 0.2 and otra.linaje is self.linaje:
                self.estado = "acudiendo a una llamada"
                self.rumbo = sentidos.angulo_hacia(self, otra)
                self.impulso = 1.1
                return

    def evitar_peligro(self):
        """Recuerda donde casi la cazan y se aparta de ese lugar."""
        if self.lugar_peligro:
            dx = self.posicion.x - self.lugar_peligro.x
            dy = self.posicion.y - self.lugar_peligro.y
            distancia = math.hypot(dx, dy)
            if 1 < distancia < 200:
                fuerza = 1.2 * self.recuerdo_peligro / distancia
                self.rumbo = math.atan2(math.sin(self.rumbo) + dy * fuerza,
                                        math.cos(self.rumbo) + dx * fuerza)

    def salir_de_la_cueva(self, mundo):
        refugio = mundo.relieve.refugio_cercano(self.posicion, 400)
        if refugio:
            self.estado = "saliendo de la cueva"
            self.rumbo = math.atan2(refugio[0].y - self.posicion.y,
                                    refugio[0].x - self.posicion.x)

    def volver_al_nido(self, mundo):
        if self.nido and self.nido not in mundo.nidos.lista:
            self.nido = None
        if not self.nido:
            self.nido = mundo.nidos.buscar_o_fundar(self)
            if self.nido:
                self.anotar("Se unió a un nido" if self.nido.edad else "Fundó un nido")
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

    def nadar_en_grupo(self, familia):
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
        self.rumbo = math.atan2(dy, dx) + self.desvio + self.rodeo
        alcance = self.radio + objetivo.radio * 0.8
        if dx * dx + dy * dy < alcance * alcance:
            self.objetivo = None
            self.atrapar(objetivo, mundo)

    def obedecer(self, mundo):
        """La maneja quien juega: va hacia donde le piden y come lo que toca."""
        mando = self.mando
        self.objetivo = None
        if self.division is not None:
            self.quedarse("dividiéndose", 0.05)
            return
        if mando.x or mando.y:
            self.rumbo = math.atan2(mando.y, mando.x)
            self.estado = "corriendo" if mando.correr else "a tus órdenes"
            puede = self.energia > 3 and not getattr(self, "cansado", False)
            self.impulso = 1.9 if mando.correr and puede else 1.15
            if self.escondida:
                self.impulso = 0.35
            if self.absorcion:
                self.impulso *= 0.6
        else:
            self.quedarse("escondida" if self.escondida else "a tus órdenes", 0.05)
        if mando.llamar:
            mando.llamar = False
            self.emitir("comida" if self.lugar_comida else "pareja", mundo)
        if not self.absorcion and not self.escondida:
            for lista in (self.olidos, self.vistos):
                for objeto in lista:
                    if (objeto.disponible and self.se_come(objeto)
                            and objeto.posicion.distance_to(self.posicion)
                            < self.radio + objeto.radio):
                        self.atrapar(objeto, mundo)
                        return

    def se_come(self, objeto):
        return objeto.especie == "planta" and objeto.tipo in self.tipo.dieta

    def emitir(self, senal, mundo):
        """Un pulso de luz que las demas entienden."""
        self.senal = senal
        self.fuerza_senal = 1
        mundo.avisar("llamada", self)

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
        corriente_x, corriente_y = self.corriente

        x = self.posicion.x + dt * (
            math.cos(self.direccion) * avance + self.empuje[0] + corriente_x * 0.6)
        y = self.posicion.y + dt * (
            math.sin(self.direccion) * avance + self.empuje[1] + corriente_y * 0.6)
        if not self.vuela:
            x, y = mundo.relieve.frenar(
                self.posicion.x, self.posicion.y, x, y, self.corpulento)
        margen = self.radio_adulto
        self.posicion.x = max(margen, min(mundo.ancho - margen, x))
        self.posicion.y = max(margen, min(mundo.alto - margen, y))

    # --- Alimentarse ---

    def atrapar(self, planta, mundo):
        if planta.especie != "planta":      # era un cazador disfrazado
            self.espera_pensar = 0
            return
        self.comidas += 1
        self.lugar_comida = Vector2(planta.posicion)
        self.recuerdo_comida = 1
        # Si hay de sobra, avisa a las suyas con un pulso verde
        if self.fuerza_senal <= 0 and sum(self.se_come(v) for v in self.vistos) >= 3:
            self.emitir("comida", mundo)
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
            self.cerebro.aprender(0.6)      # comer le enseña que decidio bien

    # --- Reproducirse ---

    def encontrar_pareja(self, dt, mundo):
        """Llama con un pulso rosa. Si otra de su especie responde, la hija sale a
        las dos; si nadie viene a tiempo, se divide sola."""
        self.padre = None
        for otra in self.vistos + self.olidos:
            if (otra.especie == self.especie and otra.linaje is self.linaje and otra.disponible
                    and otra.tamano >= 1 and otra.energia > ajustes.ENERGIA_PARA_SER_PAREJA):
                self.padre = otra
                otra.pulso = max(otra.pulso, 0.5)
                return True
        if self.llamando == 0:
            self.emitir("pareja", mundo)
        self.llamando += dt
        return self.llamando > ajustes.SEGUNDOS_LLAMANDO

    def reproducirse(self, dt, mundo):
        """Se desdobla en dos figuras que se reparten la energia."""
        if self.division is None:
            self.espera_division -= dt
            if self.mando and not self.mando.dividirse:
                return
            if (
                self.espera_division <= 0
                and self.energia >= (ajustes.ENERGIA_PARA_SER_PAREJA if self.llamando
                                     else ajustes.ENERGIA_PARA_DIVIDIRSE)
                and self.tamano >= 1
                and not self.absorcion
                and not self.amenaza
            ):
                if not mundo.hay_espacio_para(self):
                    self.espera_division = 3
                elif self.encontrar_pareja(dt, mundo):
                    self.division = 0
                    self.llamando = 0
                    mundo.dividiendose += 1
            if self.mando:
                self.mando.dividirse = self.llamando > 0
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

        hija = type(self)(self.posicion + lado, madre=self, padre=self.padre)
        self.hijas += 1
        self.anotar("Tuvo una hija con su pareja" if self.padre else "Se dividió en dos")
        self.padre = None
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
            ajustes.GASTO_REPOSO * (cuerpo + 0.12 * (self.sigilo + self.defensas))
            + ajustes.GASTO_MOVIMIENTO * nadar)
        self.energia = max(0, self.energia - gasto * dt)

        if self.energia <= 0:
            self.herir(ajustes.DANIO_POR_HAMBRE * dt)
        elif self.longevidad <= 0:
            self.vida -= 12 * dt        # de viejo se apaga poco a poco
        elif self.energia > ajustes.ENERGIA_PARA_CURARSE:
            self.vida = min(ajustes.VIDA_MAXIMA, self.vida + ajustes.CURACION * dt)

    def morir(self):
        self.vida = 0
        self.disponible = False
        self.estado = "muerto"
