"""Especies nuevas: cuando un grupo cambia mucho se separa de su especie, con
nombre, color y figura propios."""

import math
import random
from collections import Counter

from configuracion import ajustes, especies

INICIOS = ("Lu", "Ve", "Ni", "Ara", "Zi", "Mo", "Cri", "Ori", "Fa", "Sel", "Iri", "Ka", "Tau",
           "Umb", "Ny", "Eo")
MEDIOS = ("ra", "li", "mo", "ne", "vi", "sta", "lu", "ri", "da", "xe")
FINALES = ("na", "lia", "ris", "dora", "via", "nte", "sia", "lis", "ra", "xa")


def inventar_nombre(usados=()):
    for _ in range(50):
        nombre = random.choice(INICIOS) + random.choice(MEDIOS) + random.choice(FINALES)
        if nombre not in usados:
            break
    return nombre


def perfil(ser):
    """Los rasgos que distinguen a una especie de otra."""
    return [ser.proporcion("velocidad"), ser.proporcion("radio_adulto"),
            ser.proporcion("rango_olfato"), ser.proporcion("rango_visual"),
            ser.resistencia_toxica, ser.resistencia_calor, ser.sigilo, ser.defensas]


class Linaje:
    """Una especie: de cual viene, cuando nacio y cuantos quedan."""

    def __init__(self, identidad, nombre, raza, tono, forma, rasgos, madre=None, nacimiento=0):
        self.id = identidad
        self.nombre = nombre
        self.raza = raza
        self.tono = tono
        self.forma = forma
        self.rasgos = rasgos
        self.madre = madre          # id de la especie de la que se separo
        self.nacimiento = nacimiento
        self.fin = None             # cuando se extinguio
        self.vivos = 0
        self.maximo = 0

    @property
    def propia(self):
        """False si es una de las razas del principio."""
        return self.madre is not None


class Especiacion:
    ESPERA = 4

    def __init__(self):
        self.linajes = {}
        self.espera = 0

    def nombres(self):
        return {linaje.nombre for linaje in self.linajes.values()}

    def vivas(self):
        return [linaje for linaje in self.linajes.values() if linaje.fin is None]

    def original(self, raza):
        """La especie con la que empezo cada raza."""
        if raza not in self.linajes:
            datos = especies.RAZAS[raza]
            self.linajes[raza] = Linaje(
                raza, datos.nombre, raza, sum(datos.tonos) / 2, datos.formas[0],
                [1, 1, 1, 1, datos.aguante + 0.17, datos.aguante + 0.17, 0.3, 0.25])
        return self.linajes[raza]

    def fundar(self, nombre, ser, madre, tiempo, rasgos=None):
        identidad = f"{nombre}-{len(self.linajes)}"
        linaje = self.linajes[identidad] = Linaje(
            identidad, nombre, ser.raza, ser.tono, ser.forma, rasgos or perfil(ser),
            madre.id, round(tiempo, 1))
        return linaje

    def actualizar(self, dt, mundo):
        self.espera -= dt
        if self.espera > 0:
            return
        self.espera = self.ESPERA
        grupos = {}
        for ser in mundo.organismos + mundo.depredadores + mundo.gigantes:
            ser.linaje = ser.linaje or self.original(ser.raza)
            grupos.setdefault(ser.linaje.id, []).append(ser)
        ahora = mundo.ambiente.tiempo
        for linaje in self.linajes.values():
            linaje.vivos = len(grupos.get(linaje.id, ()))
            linaje.maximo = max(linaje.maximo, linaje.vivos)
            if linaje.vivos:
                linaje.fin = None       # una raza puede volver con los migrantes
            elif linaje.fin is None:
                linaje.fin = round(ahora, 1)
                if linaje.propia:
                    mundo.eventos.anunciar(f"Se extinguió la especie {linaje.nombre}")
        if len(self.vivas()) < ajustes.ESPECIES_MAXIMAS:
            for identidad, seres in grupos.items():
                if seres[0].especie == "criatura" and self.separar(
                        self.linajes[identidad], seres, mundo):
                    break               # de a una, para que se note
        self.olvidar()

    def separar(self, linaje, seres, mundo):
        """Busca un grupo que se parezca entre si, pero ya no a su especie."""
        ahora = mundo.ambiente.tiempo
        if len(seres) < 2 * ajustes.GRUPO_PARA_ESPECIE or (
                linaje.propia and ahora - linaje.nacimiento < 40):
            return None
        raros = []
        for ser in seres:
            rasgos = perfil(ser)
            distancia = math.dist(rasgos, linaje.rasgos)
            if ser.generacion > 2 and distancia > ajustes.DISTANCIA_DE_ESPECIE:
                raros.append((distancia, rasgos, ser))
        if len(raros) < ajustes.GRUPO_PARA_ESPECIE:
            return None
        _, centro, fundadora = max(raros, key=lambda r: r[0])
        grupo = [(rasgos, ser) for _, rasgos, ser in raros
                 if math.dist(rasgos, centro) < ajustes.DISTANCIA_DE_ESPECIE * 1.3]
        if len(grupo) < ajustes.GRUPO_PARA_ESPECIE:
            return None

        medio = [sum(valores) / len(grupo) for valores in zip(*(rasgos for rasgos, _ in grupo))]
        fundadora.tono = self.color_libre()
        fundadora.forma = self.figura_libre(fundadora.raza)
        nueva = self.fundar(inventar_nombre(self.nombres()), fundadora, linaje, ahora, medio)
        for _, ser in grupo:
            ser.linaje = nueva
            ser.tono, ser.forma, ser.simetria = nueva.tono, nueva.forma, fundadora.simetria
            ser.nido = None
            ser.pulso = 1
            ser.anotar(f"Su grupo se volvió una especie: {nueva.nombre}")
        nueva.vivos = nueva.maximo = len(grupo)
        linaje.vivos -= len(grupo)
        mundo.eventos.anunciar(f"Nueva especie: {nueva.nombre}")
        mundo.avisar("especie", fundadora)
        return nueva

    def color_libre(self):
        """El mas distinto de los que ya usan las demas especies de presas."""
        usados = [linaje.tono for linaje in self.vivas() if linaje.raza in especies.PRESAS]
        opciones = [random.uniform(*especies.TONOS_DE_PRESAS) for _ in range(14)]
        return max(opciones, key=lambda t: min((abs(t - u) for u in usados), default=1))

    def figura_libre(self, raza):
        """Una figura nueva que nadie use; si no queda, cualquiera de las nuevas."""
        usadas = Counter(linaje.forma for linaje in self.vivas())
        menos = min(usadas[forma] for forma in especies.FORMAS_NUEVAS)
        return random.choice([f for f in especies.FORMAS_NUEVAS if usadas[f] == menos])

    def olvidar(self):
        """Con los siglos, se borran las extintas que no dejaron descendencia."""
        if len(self.linajes) > 60:
            madres = {linaje.madre for linaje in self.linajes.values()}
            viejas = [l for l in self.linajes.values()
                      if l.fin is not None and l.propia and l.id not in madres]
            for linaje in sorted(viejas, key=lambda l: l.fin)[:len(self.linajes) - 60]:
                del self.linajes[linaje.id]
