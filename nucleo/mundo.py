import random
from collections import namedtuple

from pygame import Vector2

from configuracion import ajustes
from entidades.alimento import Alimento
from entidades.depredador import Depredador
from entidades.organismo import Organismo
from sistemas.ambiente import Ambiente

# Algo que acaba de pasar y que se puede ver u oir
Suceso = namedtuple("Suceso", "tipo organismo")


class Abono:
    """Restos de un cuerpo en el suelo: de aqui brotaran plantas."""

    def __init__(self, posicion, plantas):
        self.posicion = Vector2(posicion)
        self.plantas = plantas
        self.espera = ajustes.SEGUNDOS_PARA_ABONAR


class Mundo:
    def __init__(self, ancho, alto):
        self.ancho = ancho
        self.alto = alto
        self.ambiente = Ambiente(ancho, alto)
        self.organismos = []
        self.depredadores = []
        self.alimentos = []
        self.abonos = []
        self.sucesos = []        # quien los usa debe vaciar la lista
        self.nacimientos = 0
        self.fallecidas = 0
        self.cazadas = 0
        self.tiempo_sin_brotar = 0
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
        self.ambiente.actualizar(dt)
        self.actualizar_plantas(dt)

        # Copia de la lista: durante el recorrido unos nacen y otros son cazados
        for organismo in self.organismos + self.depredadores:
            if organismo.disponible:
                organismo.actualizar(dt, self)

        self.retirar_muertos()
        self.recibir_migrantes(dt)

    # --- Plantas ---

    def fertilidad(self):
        """De dia las plantas brotan y crecen mucho mas que de noche."""
        return 0.4 + 0.9 * self.ambiente.luz

    def brotar_planta(self, posicion):
        if len(self.alimentos) < ajustes.PLANTAS_MAXIMAS:
            posicion.x = max(15, min(self.ancho - 15, posicion.x))
            posicion.y = max(15, min(self.alto - 15, posicion.y))
            self.alimentos.append(Alimento(posicion, ajustes.ENERGIA_PLANTA))

    def actualizar_plantas(self, dt):
        self.tiempo_sin_brotar += dt * self.fertilidad()
        if self.tiempo_sin_brotar >= ajustes.SEGUNDOS_ENTRE_PLANTAS:
            self.tiempo_sin_brotar = 0
            self.brotar_planta(self.posicion_al_azar())

        for planta in self.alimentos:
            planta.actualizar(dt, self)

        for abono in self.abonos:
            abono.espera -= dt
            if abono.espera <= 0:
                for _ in range(abono.plantas):
                    lugar = Vector2(random.gauss(0, 18), random.gauss(0, 18))
                    self.brotar_planta(abono.posicion + lugar)
        self.abonos = [abono for abono in self.abonos if abono.espera > 0]

    # --- Nacer, morir y migrar ---

    def lista_de(self, organismo):
        return self.organismos if organismo.especie == "criatura" else self.depredadores

    def hay_espacio_para(self, organismo):
        # Cuenta tambien las divisiones que ya empezaron
        lista = self.lista_de(organismo)
        cantidad = len(lista) + sum(otro.division is not None for otro in lista)
        if organismo.especie == "criatura":
            return cantidad < ajustes.CRIATURAS_MAXIMAS
        presas = len(self.organismos)
        return (cantidad < ajustes.DEPREDADORES_MAXIMOS
                and presas >= ajustes.PRESAS_POR_DEPREDADOR * (cantidad + 1))

    def nacer(self, organismo):
        self.lista_de(organismo).append(organismo)
        self.nacimientos += 1
        self.avisar("dividir", organismo)

    def cazar(self, presa):
        self.organismos.remove(presa)
        self.cazadas += 1

    def retirar_muertos(self):
        for organismo in self.organismos + self.depredadores:
            if not organismo.esta_viva():
                self.lista_de(organismo).remove(organismo)
                self.fallecidas += 1
                self.abonos.append(Abono(organismo.posicion, ajustes.PLANTAS_POR_CUERPO))
                self.avisar("morir", organismo)

    def recibir_migrantes(self, dt):
        """Si una especie casi desaparece, llegan nuevos desde un borde."""
        faltan_criaturas = len(self.organismos) < ajustes.MINIMO_DE_CRIATURAS
        faltan_depredadores = (
            ajustes.CANTIDAD_DEPREDADORES > 0 and not self.depredadores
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
                        random.uniform(60, self.alto - 60))
        if faltan_criaturas:
            for _ in range(4):
                lugar = Vector2(random.uniform(-15, 15), random.uniform(-40, 40))
                self.organismos.append(Organismo(borde + lugar))
        else:
            self.depredadores.append(Depredador(borde))

    def organismo_en(self, punto):
        """El ser vivo que esta bajo un punto de la pantalla, si hay alguno."""
        for organismo in self.depredadores + self.organismos:
            if organismo.posicion.distance_to(punto) <= organismo.radio + 8:
                return organismo
        return None
