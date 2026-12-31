import random
from collections import namedtuple

from pygame import Vector2

from configuracion import ajustes
from entidades.alimento import Alimento
from entidades.depredador import Depredador
from entidades.organismo import Organismo
from sistemas.ambiente import Ambiente
from sistemas.cuadricula import Cuadricula

# Algo que acaba de pasar y que se puede ver u oir
Suceso = namedtuple("Suceso", "tipo organismo")


class Abono:
    """Restos de un cuerpo en el suelo: de aqui brotaran plantas."""

    def __init__(self, posicion, plantas):
        self.posicion = Vector2(posicion)
        self.plantas = plantas
        self.espera = ajustes.SEGUNDOS_PARA_ABONAR


class Mundo:
    # Las plantas cambian despacio: cada una se actualiza uno de cada 10 cuadros
    TURNOS_DE_PLANTAS = 10

    def __init__(self, ancho, alto):
        self.ancho = ancho
        self.alto = alto
        self.ambiente = Ambiente(ancho, alto)
        self.organismos = []
        self.depredadores = []
        self.alimentos = []
        self.abonos = []
        self.sucesos = []        # quien los usa debe vaciar la lista

        self.mapa_criaturas = Cuadricula()
        self.mapa_depredadores = Cuadricula()
        self.mapa_plantas = Cuadricula()

        self.nacimientos = 0
        self.fallecidos = 0
        self.cazadas = 0
        self.dividiendose = 0
        self.cuadro = 0
        self.brotes_pendientes = 0
        self.espera_migracion = ajustes.SEGUNDOS_PARA_MIGRAR

    def poblar(self):
        for _ in range(ajustes.CANTIDAD_CRIATURAS):
            self.organismos.append(Organismo(self.posicion_al_azar()))
        for _ in range(ajustes.CANTIDAD_DEPREDADORES):
            self.depredadores.append(Depredador(self.posicion_al_azar()))
        for _ in range(ajustes.PLANTAS_INICIALES):
            self.brotar_planta(self.posicion_al_azar())

    def posicion_al_azar(self, margen=30):
        return Vector2(
            random.uniform(margen, self.ancho - margen),
            random.uniform(margen, self.alto - margen),
        )

    def avisar(self, tipo, organismo):
        self.sucesos.append(Suceso(tipo, organismo))

    def actualizar(self, dt):
        self.cuadro += 1
        self.ambiente.actualizar(dt)
        self.actualizar_plantas(dt)

        if self.cuadro % 3 == 1:
            self.mapa_criaturas.rehacer(self.organismos)
            self.mapa_depredadores.rehacer(self.depredadores)

        # Copia de la lista: durante el recorrido unos nacen y otros son cazados
        for organismo in self.organismos + self.depredadores:
            if organismo.disponible:
                organismo.actualizar(dt, self)

        self.retirar_ausentes()
        self.recibir_migrantes(dt)

    # --- Plantas ---

    def fertilidad(self):
        """De dia las plantas brotan y crecen mucho mas que de noche."""
        return 0.4 + 0.9 * self.ambiente.luz

    def brotar_planta(self, posicion):
        if len(self.alimentos) < ajustes.PLANTAS_MAXIMAS:
            posicion.x = max(15, min(self.ancho - 15, posicion.x))
            posicion.y = max(15, min(self.alto - 15, posicion.y))
            planta = Alimento(posicion, ajustes.ENERGIA_PLANTA)
            self.alimentos.append(planta)
            self.mapa_plantas.agregar(planta)

    def actualizar_plantas(self, dt):
        self.brotes_pendientes += dt * self.fertilidad() * ajustes.PLANTAS_POR_SEGUNDO
        while self.brotes_pendientes >= 1:
            self.brotes_pendientes -= 1
            self.brotar_planta(self.posicion_al_azar())

        turno = self.cuadro % self.TURNOS_DE_PLANTAS
        if turno == 0:
            self.alimentos = [planta for planta in self.alimentos if planta.disponible]
            self.mapa_plantas.rehacer(self.alimentos)
        for planta in self.alimentos[turno::self.TURNOS_DE_PLANTAS]:
            planta.actualizar(dt * self.TURNOS_DE_PLANTAS, self)

        for abono in self.abonos:
            abono.espera -= dt
            if abono.espera <= 0:
                for _ in range(abono.plantas):
                    lugar = Vector2(random.gauss(0, 18), random.gauss(0, 18))
                    self.brotar_planta(abono.posicion + lugar)
        self.abonos = [abono for abono in self.abonos if abono.espera > 0]

    # --- Nacer, morir y migrar ---

    def seres_vivos(self):
        return len(self.organismos) + len(self.depredadores)

    def hay_espacio_para(self, organismo):
        # Cuenta tambien las divisiones que ya empezaron
        if self.seres_vivos() + self.dividiendose >= ajustes.SERES_MAXIMOS:
            return False
        if organismo.especie == "criatura":
            return True
        cantidad = len(self.depredadores) + sum(
            otro.division is not None for otro in self.depredadores)
        return (cantidad < ajustes.DEPREDADORES_MAXIMOS
                and len(self.organismos) >= ajustes.PRESAS_POR_DEPREDADOR * (cantidad + 1))

    def nacer(self, organismo):
        lista = self.organismos if organismo.especie == "criatura" else self.depredadores
        lista.append(organismo)
        self.nacimientos += 1
        self.avisar("dividir", organismo)

    def retirar_ausentes(self):
        """Saca de las listas a los que murieron o fueron cazados."""
        for organismo in self.organismos + self.depredadores:
            if organismo.disponible:
                continue
            if organismo.division is not None:
                self.dividiendose -= 1
                organismo.division = None
            if not organismo.esta_vivo():
                self.fallecidos += 1
                self.abonos.append(Abono(organismo.posicion, ajustes.PLANTAS_POR_CUERPO))
                self.avisar("morir", organismo)
        self.organismos = [o for o in self.organismos if o.disponible]
        self.depredadores = [o for o in self.depredadores if o.disponible]

    def recibir_migrantes(self, dt):
        """Si una especie casi desaparece, llegan nuevos desde un borde."""
        faltan_criaturas = len(self.organismos) < ajustes.MINIMO_DE_CRIATURAS
        faltan_depredadores = (
            ajustes.CANTIDAD_DEPREDADORES > 0 and len(self.depredadores) < 2
            and len(self.organismos) > ajustes.MINIMO_DE_CRIATURAS * 2
        )
        if not faltan_criaturas and not faltan_depredadores:
            self.espera_migracion = ajustes.SEGUNDOS_PARA_MIGRAR
            return

        self.espera_migracion -= dt
        if self.espera_migracion > 0:
            return
        self.espera_migracion = ajustes.SEGUNDOS_PARA_MIGRAR
        borde = Vector2(random.choice((25, self.ancho - 25)),
                        random.uniform(120, self.alto - 120))
        especie, lista, cuantos = Organismo, self.organismos, ajustes.TAMANO_DE_MIGRACION
        if not faltan_criaturas:
            especie, lista, cuantos = Depredador, self.depredadores, 3
        for _ in range(cuantos):
            lugar = Vector2(random.uniform(-20, 20), random.uniform(-90, 90))
            lista.append(especie(borde + lugar))

    def organismo_en(self, punto, margen=8):
        """El ser vivo que esta bajo un punto del mundo, si hay alguno."""
        for organismo in self.depredadores + self.organismos:
            if organismo.posicion.distance_to(punto) <= organismo.radio + margen:
                return organismo
        return None
