import math
import random
from collections import Counter, namedtuple

from pygame import Vector2

from configuracion import ajustes, especies
from entidades.alimento import Alimento
from entidades.depredador import Depredador
from entidades.hongo import Hongo
from entidades.luminaria import Luminaria
from entidades.organismo import Organismo
from entidades.parasito import Parasito
from entidades.superdepredador import Superdepredador
from sistemas.ambiente import Ambiente
from sistemas.cuadricula import Cuadricula
from sistemas.especiacion import Especiacion
from sistemas.eventos import Eventos
from sistemas.genealogia import Estadisticas, Genealogia
from sistemas.nidos import Nidos
from sistemas.relieve import Relieve
from sistemas.zonas import Zonas

# Algo que acaba de pasar y que se puede ver u oir. `origen` tiene posicion.
Suceso = namedtuple("Suceso", "tipo origen")


class Abono:
    """Restos de un cuerpo en el suelo: de aqui brotaran plantas."""

    def __init__(self, posicion, plantas):
        self.posicion = Vector2(posicion)
        self.plantas = plantas
        self.espera = ajustes.SEGUNDOS_PARA_ABONAR
        self.con_hongos = False

    def descomponer(self, dt):
        """Un hongo lo deshace mas rapido y deja mas nutrientes."""
        self.espera -= 4 * dt
        if not self.con_hongos:
            self.con_hongos = True
            self.plantas += 1


class Huevo:
    """De aqui sale un nuevo superdepredador."""

    def __init__(self, posicion, madre):
        self.posicion = Vector2(posicion)
        self.madre = madre
        self.espera = ajustes.SEGUNDOS_DE_INCUBACION


class Remolino:
    """Hace girar todo lo que tiene cerca durante unos segundos."""

    def __init__(self, posicion):
        self.posicion = Vector2(posicion)
        self.radio = 210
        self.espera = 7
        self.edad = 0


class Mundo:
    # Las plantas cambian despacio: cada una se actualiza uno de cada 10 cuadros
    TURNOS_DE_PLANTAS = 10

    def __init__(self, ancho, alto):
        self.ancho = ancho
        self.alto = alto
        self.ambiente = Ambiente(ancho, alto)
        self.zonas = Zonas(ancho, alto)
        self.nidos = Nidos()
        self.eventos = Eventos()
        self.genealogia = Genealogia()
        self.especiacion = Especiacion()
        self.relieve = Relieve(ancho, alto)
        self.estadisticas = Estadisticas()

        self.organismos = []
        self.depredadores = []
        self.gigantes = []
        self.luminarias = []
        self.hongos = []
        self.parasitos = []
        self.alimentos = []
        self.abonos = []
        self.huevos = []
        self.remolinos = []
        self.sucesos = []        # quien los usa debe vaciar la lista

        self.mapa_criaturas = Cuadricula()
        self.mapa_depredadores = Cuadricula()
        self.mapa_gigantes = Cuadricula()
        self.mapa_plantas = Cuadricula()

        self.plantas_por_tipo = Counter()
        self.nacimientos = 0
        self.fallecidos = 0
        self.cazadas = 0
        self.devorados = 0
        self.dividiendose = 0
        self.cepa = 0               # cuantas plagas distintas ha habido
        self.cuadro = 0
        self.brotes_pendientes = 0
        self.espera_migracion = ajustes.SEGUNDOS_PARA_MIGRAR
        self.espera_gigante = 4
        self.espera_olvido = 15
        self.espera_parasitos = 60
        self.migraciones = True     # los retos las apagan

    def poblar(self):
        self.relieve.generar(self.ancho, self.alto)
        # Las razas empiezan parejas
        for especie, cuantos in ((Organismo, ajustes.CANTIDAD_CRIATURAS),
                                 (Depredador, ajustes.CANTIDAD_DEPREDADORES)):
            for i in range(cuantos):
                raza = especie.razas[i % len(especie.razas)]
                self.agregar(especie(self.posicion_al_azar(), raza=raza))
        for _ in range(ajustes.CANTIDAD_LUMINARIAS):
            self.luminarias.append(Luminaria(self.posicion_al_azar()))
        for _ in range(ajustes.CANTIDAD_PARASITOS):
            self.parasitos.append(Parasito(self.posicion_al_azar()))
        for _ in range(ajustes.CANTIDAD_HONGOS):
            self.nacer_hongo(self.posicion_al_azar())
        for _ in range(ajustes.PLANTAS_INICIALES):
            self.brotar_planta(self.zonas.lugar_para_brotar())

    def posicion_al_azar(self, margen=30):
        for _ in range(20):
            lugar = Vector2(random.uniform(margen, self.ancho - margen),
                            random.uniform(margen, self.alto - margen))
            if not self.relieve.es_solido(lugar.x, lugar.y, corpulento=True):
                break
        return lugar

    def avisar(self, tipo, origen):
        self.sucesos.append(Suceso(tipo, origen))

    def actualizar(self, dt):
        self.cuadro += 1
        self.ambiente.actualizar(dt)
        self.eventos.actualizar(dt, self)
        self.actualizar_plantas(dt)

        if self.cuadro % 3 == 1:
            self.mapa_criaturas.rehacer(self.organismos)
            self.mapa_depredadores.rehacer(self.depredadores)
            self.mapa_gigantes.rehacer(self.gigantes)
        self.girar_remolinos(dt)

        # Copia de la lista: durante el recorrido unos nacen y otros son cazados
        for organismo in self.organismos + self.depredadores + self.gigantes:
            if organismo.disponible:
                organismo.actualizar(dt, self)
        for lista in (self.luminarias, self.parasitos, self.hongos):
            for ser in tuple(lista):
                ser.actualizar(dt, self)

        self.retirar_ausentes()
        self.nidos.actualizar(dt, self.organismos)
        self.recibir_migrantes(dt)
        self.incubar(dt)
        self.estadisticas.actualizar(dt, self)
        self.especiacion.actualizar(dt, self)
        self.espera_olvido -= dt
        if self.espera_olvido <= 0:
            self.espera_olvido = 15
            self.genealogia.olvidar(self.organismos + self.depredadores + self.gigantes)

    # --- Plantas ---

    def fertilidad(self):
        """Depende de la hora y de la estacion."""
        return (0.4 + 0.9 * self.ambiente.luz) * self.ambiente.abundancia()

    def brotar_planta(self, posicion, tipo=None):
        """Si no se pide un tipo, brota uno propio de esa zona. Cada tipo tiene
        un cupo, para que los que nadie come no ocupen todo."""
        if tipo is None:
            zona = self.zonas.en(posicion.x, posicion.y)
            opciones = especies.BROTES[zona.tipo if zona else ""]
            tipo = random.choices(tuple(opciones), tuple(opciones.values()))[0]
        cupo = especies.PLANTAS[tipo].cupo * ajustes.PLANTAS_MAXIMAS
        if len(self.alimentos) < ajustes.PLANTAS_MAXIMAS and self.plantas_por_tipo[tipo] < cupo:
            posicion.x = max(15, min(self.ancho - 15, posicion.x))
            posicion.y = max(15, min(self.alto - 15, posicion.y))
            if self.relieve.es_solido(*posicion):
                return
            self.plantas_por_tipo[tipo] += 1
            planta = Alimento(posicion, tipo)
            self.alimentos.append(planta)
            self.mapa_plantas.agregar(planta)

    def abonar(self, posicion, plantas):
        self.abonos.append(Abono(posicion, plantas))

    def actualizar_plantas(self, dt):
        self.brotes_pendientes += dt * self.fertilidad() * ajustes.PLANTAS_POR_SEGUNDO
        while self.brotes_pendientes >= 1:
            self.brotes_pendientes -= 1
            self.brotar_planta(self.zonas.lugar_para_brotar())

        turno = self.cuadro % self.TURNOS_DE_PLANTAS
        if turno == 0:
            self.alimentos = [planta for planta in self.alimentos if planta.disponible]
            self.mapa_plantas.rehacer(self.alimentos)
            self.plantas_por_tipo = Counter(planta.tipo for planta in self.alimentos)
        for planta in self.alimentos[turno::self.TURNOS_DE_PLANTAS]:
            planta.actualizar(dt * self.TURNOS_DE_PLANTAS, self)

        for abono in self.abonos:
            abono.espera -= dt
            if abono.espera <= 0:
                for _ in range(abono.plantas):
                    lugar = Vector2(random.gauss(0, 18), random.gauss(0, 18))
                    self.brotar_planta(abono.posicion + lugar)
        self.abonos = [abono for abono in self.abonos if abono.espera > 0]

    # --- Remolinos ---

    def girar_remolinos(self, dt):
        for remolino in self.remolinos:
            remolino.edad += dt
            remolino.espera -= dt
            cx, cy = remolino.posicion
            for mapa in (self.mapa_criaturas, self.mapa_depredadores, self.mapa_plantas):
                for objeto in mapa.cerca(cx, cy, remolino.radio):
                    dx, dy = objeto.posicion.x - cx, objeto.posicion.y - cy
                    distancia = math.hypot(dx, dy)
                    if 5 < distancia < remolino.radio:
                        fuerza = 170 * (1 - distancia / remolino.radio) ** 0.5 * dt / distancia
                        objeto.posicion.x += (-dy - dx * 0.25) * fuerza
                        objeto.posicion.y += (dx - dy * 0.25) * fuerza
        self.remolinos = [r for r in self.remolinos if r.espera > 0]

    # --- Nacer, morir y migrar ---

    def seres_vivos(self):
        return (len(self.organismos) + len(self.depredadores)
                + len(self.gigantes) + len(self.luminarias) + len(self.parasitos))

    def contar_razas(self):
        return Counter(ser.raza for ser in self.organismos + self.depredadores)

    def hay_lugar(self):
        # Cuenta tambien las divisiones que ya empezaron
        return self.seres_vivos() + self.dividiendose < ajustes.SERES_MAXIMOS

    def hay_espacio_para(self, organismo):
        if not self.hay_lugar():
            return False
        if organismo.especie == "criatura":
            return True
        cantidad = len(self.depredadores) + sum(
            otro.division is not None for otro in self.depredadores)
        return (cantidad < ajustes.DEPREDADORES_MAXIMOS
                and len(self.organismos) >= ajustes.PRESAS_POR_DEPREDADOR * (cantidad + 1))

    def lista_de(self, organismo):
        return {"criatura": self.organismos, "depredador": self.depredadores,
                "superdepredador": self.gigantes}[organismo.especie]

    def agregar(self, organismo):
        if organismo.linaje is None:
            organismo.linaje = self.especiacion.original(organismo.raza)
        self.lista_de(organismo).append(organismo)
        self.genealogia.anotar(organismo, self.ambiente.tiempo)

    def nacer(self, organismo):
        self.agregar(organismo)
        self.nacimientos += 1
        self.avisar("dividir", organismo)

    def nacer_luminaria(self, posicion):
        if len(self.luminarias) < ajustes.LUMINARIAS_MAXIMAS and self.hay_lugar():
            self.luminarias.append(Luminaria(posicion))
            self.nacimientos += 1

    def nacer_hongo(self, posicion):
        x = max(20, min(self.ancho - 20, posicion.x))
        y = max(20, min(self.alto - 20, posicion.y))
        if len(self.hongos) < ajustes.HONGOS_MAXIMOS and not self.relieve.es_solido(x, y):
            self.hongos.append(Hongo((x, y)))

    def nacer_parasito(self, posicion):
        if len(self.parasitos) < ajustes.PARASITOS_MAXIMOS and self.hay_lugar():
            self.parasitos.append(Parasito(posicion))

    def poner_huevo(self, posicion, madre):
        self.huevos.append(Huevo(posicion, madre))
        self.eventos.anunciar("El superdepredador puso un huevo")

    def incubar(self, dt):
        for huevo in self.huevos:
            huevo.espera -= dt
            if huevo.espera <= 0:
                cria = Superdepredador(huevo.posicion, huevo.madre)
                cria.tamano = 0.45
                cria.energia = 70
                self.nacer(cria)
                self.eventos.anunciar("¡Nació un superdepredador!")
        self.huevos = [huevo for huevo in self.huevos if huevo.espera > 0]

    def retirar_ausentes(self):
        """Saca de las listas a los que murieron o fueron cazados."""
        for organismo in self.organismos + self.depredadores + self.gigantes:
            if organismo.disponible:
                continue
            if organismo.division is not None:
                self.dividiendose -= 1
                organismo.division = None
            if not organismo.esta_vivo():
                self.fallecidos += 1
                self.abonar(organismo.posicion, ajustes.PLANTAS_POR_CUERPO)
                if random.random() < 0.25:      # las esporas estan en todas partes
                    self.nacer_hongo(organismo.posicion + self.dispersion() * 0.3)
                self.avisar("morir", organismo)
                if organismo.especie == "superdepredador":
                    # Un cuerpo tan grande alimenta a medio mundo
                    for segmento in organismo.cuerpo:
                        self.abonar(Vector2(segmento), 2)
                    self.eventos.anunciar("Murió un superdepredador: su cuerpo abona el suelo")
        self.organismos = [o for o in self.organismos if o.disponible]
        self.depredadores = [o for o in self.depredadores if o.disponible]
        self.gigantes = [o for o in self.gigantes if o.disponible]
        self.luminarias = [o for o in self.luminarias if o.disponible]
        self.parasitos = [o for o in self.parasitos if o.disponible]
        self.hongos = [o for o in self.hongos if o.disponible]

    def recibir_migrantes(self, dt):
        """Si una raza casi desaparece, llegan nuevos desde un borde."""
        if not self.migraciones:
            return
        self.esperar_gigante(dt)
        self.espera_parasitos -= dt
        if self.espera_parasitos <= 0:
            self.espera_parasitos = 60
            if len(self.parasitos) < 4 and ajustes.CANTIDAD_PARASITOS:
                borde = self.punto_del_borde()
                self.parasitos += [Parasito(borde + self.dispersion()) for _ in range(6)]
        razas = self.contar_razas()
        grupos = [(Organismo, raza, ajustes.TAMANO_DE_MIGRACION) for raza in Organismo.razas
                  if ajustes.CANTIDAD_CRIATURAS and razas[raza] < ajustes.MINIMO_POR_RAZA]
        if len(self.organismos) > 60:
            grupos += [(Depredador, raza, 3) for raza in Depredador.razas
                       if ajustes.CANTIDAD_DEPREDADORES and razas[raza] < 2]
        faltan_luminarias = ajustes.CANTIDAD_LUMINARIAS > 0 and len(self.luminarias) < 5
        if not grupos and not faltan_luminarias:
            self.espera_migracion = ajustes.SEGUNDOS_PARA_MIGRAR
            return

        self.espera_migracion -= dt
        if self.espera_migracion > 0:
            return
        self.espera_migracion = ajustes.SEGUNDOS_PARA_MIGRAR
        for especie, raza, cuantos in grupos:
            borde = self.punto_del_borde()
            for _ in range(cuantos):
                self.agregar(especie(borde + self.dispersion(), raza=raza))
        if faltan_luminarias:
            borde = self.punto_del_borde()
            for _ in range(15):
                self.luminarias.append(Luminaria(borde + self.dispersion()))

    @staticmethod
    def dispersion():
        return Vector2(random.uniform(-20, 20), random.uniform(-90, 90))

    def punto_del_borde(self):
        return Vector2(random.choice((45, self.ancho - 45)),
                       random.uniform(120, self.alto - 120))

    def esperar_gigante(self, dt):
        if self.gigantes or self.huevos or not ajustes.GIGANTES_MAXIMOS:
            self.espera_gigante = ajustes.SEGUNDOS_PARA_EL_GIGANTE
            return
        self.espera_gigante -= dt
        if self.espera_gigante <= 0:
            gigante = Superdepredador(self.punto_del_borde())
            gigante.direccion = gigante.rumbo = 0 if gigante.posicion.x < 100 else math.pi
            self.agregar(gigante)
            self.eventos.anunciar("Un superdepredador entró al mundo")

    def organismo_en(self, punto, margen=8):
        """El ser vivo que esta bajo un punto del mundo, si hay alguno."""
        for organismo in self.gigantes + self.depredadores + self.organismos:
            if organismo.posicion.distance_to(punto) <= organismo.radio + margen:
                return organismo
        for gigante in self.gigantes:
            if any(s.distance_to(punto) < gigante.grosor(i) + margen
                   for i, s in enumerate(gigante.cuerpo)):
                return gigante
        return None
