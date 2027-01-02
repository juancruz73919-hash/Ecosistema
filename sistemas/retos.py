"""Retos: partidas cortas con una meta. Se juegan en un mundo aparte."""

from pygame import Vector2

from configuracion import ajustes
from entidades.depredador import Depredador
from entidades.organismo import Organismo
from entidades.superdepredador import Superdepredador
from nucleo.mundo import Mundo


class Reto:
    clave = nombre = descripcion = ""
    tiempo = 180
    a_contrarreloj = True       # si se acaba el tiempo, se pierde

    def __init__(self):
        self.queda = self.tiempo
        self.resultado = ""         # "ganado" o "perdido"
        self.avance = 0             # de 0 a 1
        self.detalle = ""
        self.protagonista = None    # a quien maneja quien juega, si hace falta
        self.espera = 0

    def crear_mundo(self):
        mundo = Mundo(ajustes.ANCHO_MUNDO, ajustes.ALTO_MUNDO)
        mundo.poblar()
        self.preparar(mundo)
        return mundo

    def actualizar(self, dt, mundo):
        if self.resultado or dt <= 0:
            return
        self.queda = max(0, self.queda - dt)
        self.espera -= dt
        if self.espera <= 0 or self.queda == 0:
            self.espera = 0.5
            self.resultado = self.revisar(mundo) or ""
            if not self.resultado and self.queda == 0:
                self.resultado = "perdido" if self.a_contrarreloj else "ganado"


class SalvarEspecie(Reto):
    clave, nombre = "especie", "Salva a las devotas"
    descripcion = "Quedan 8 y solo comen loto. Haz que lleguen a 45 antes de 4 minutos."
    tiempo, meta = 240, 45

    def preparar(self, mundo):
        mundo.migraciones = False
        mundo.organismos = [o for o in mundo.organismos if o.raza != "devota"][:180]
        oasis = [z for z in mundo.zonas.lista if z.tipo == "oasis"]
        lugar = oasis[0].posicion if oasis else Vector2(mundo.ancho / 2, mundo.alto / 2)
        for i in range(8):
            mundo.agregar(Organismo(lugar + Vector2(90, 0).rotate(i * 45), raza="devota"))
        self.foco = lugar

    def revisar(self, mundo):
        cuantas = mundo.contar_razas()["devota"]
        self.avance = cuantas / self.meta
        self.detalle = f"Devotas: {cuantas} de {self.meta}"
        return "ganado" if cuantas >= self.meta else "perdido" if cuantas == 0 else None


class SobrevivirAlDragon(Reto):
    clave, nombre = "dragon", "Sobrevive al superdepredador"
    descripcion = "Manejas una centella y él te busca. Corre, disfrázate y aguanta un minuto."
    tiempo, a_contrarreloj = 60, False

    def preparar(self, mundo):
        mundo.migraciones = False
        mundo.depredadores = []
        centro = Vector2(mundo.ancho / 2, mundo.alto / 2)
        self.protagonista = Depredador(centro, raza="centella")
        self.protagonista.energia = 100
        mundo.agregar(self.protagonista)
        dragon = Superdepredador((200, centro.y))
        dragon.velocidad *= 0.8         # para que haya como escapar
        mundo.agregar(dragon)
        self.foco = centro

    def revisar(self, mundo):
        for gigante in mundo.gigantes:
            gigante.energia = min(gigante.energia, 35)      # nunca se llena
        self.avance = 1 - self.queda / self.tiempo
        self.detalle = "¡Corre!"
        return None if self.protagonista.disponible else "perdido"


class FundarLinaje(Reto):
    clave, nombre = "linaje", "Funda un linaje"
    descripcion = "Manejas una versátil. Logra 8 descendientes vivas a la vez en 4 minutos."
    tiempo, meta = 240, 8

    def preparar(self, mundo):
        mundo.organismos = mundo.organismos[:220]
        self.foco = mundo.posicion_al_azar(500)
        self.protagonista = Organismo(self.foco, raza="versatil")
        self.protagonista.espera_division = 8
        mundo.agregar(self.protagonista)
        self.raiz = self.protagonista.id

    def descendientes(self, mundo):
        return [o for o in mundo.organismos if o.id != self.raiz
                and self.raiz in mundo.genealogia.antepasados(o.id)]

    def revisar(self, mundo):
        cuantas = len(self.descendientes(mundo))
        self.avance = cuantas / self.meta
        self.detalle = f"Descendientes vivas: {cuantas} de {self.meta}"
        if cuantas >= self.meta:
            return "ganado"
        return None if cuantas or self.protagonista.disponible else "perdido"


class Equilibrio(Reto):
    clave, nombre = "equilibrio", "Guardián del equilibrio"
    descripcion = "Pocos cazadores y un desastre tras otro. Que las 5 razas sigan vivas durante 4 minutos."
    tiempo, a_contrarreloj = 240, False

    def preparar(self, mundo):
        mundo.migraciones = False
        mundo.eventos.espera = 15
        mundo.depredadores = mundo.depredadores[:4]
        mundo.organismos = mundo.organismos[:150]
        self.foco = Vector2(mundo.ancho / 2, mundo.alto / 2)

    def revisar(self, mundo):
        razas = mundo.contar_razas()
        cuentas = {raza: razas[raza] for raza in Organismo.razas + Depredador.razas}
        escasa = min(cuentas, key=cuentas.get)
        self.avance = 1 - self.queda / self.tiempo
        self.detalle = f"La más escasa: {escasa}, con {cuentas[escasa]}"
        # Mantiene agitado el mundo: los eventos llegan mas seguido
        mundo.eventos.espera = min(mundo.eventos.espera, 9)
        return "perdido" if cuentas[escasa] == 0 else None


RETOS = (SalvarEspecie, SobrevivirAlDragon, FundarLinaje, Equilibrio)
