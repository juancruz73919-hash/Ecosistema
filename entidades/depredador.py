from configuracion import ajustes
from entidades.organismo import Organismo
from sistemas import sentidos


class Depredador(Organismo):
    """Acecha a las criaturas, las persigue a toda velocidad y las absorbe.
    Se cansa rapido: si la presa aguanta la carrera, se salva."""

    especie = "depredador"
    gasto = ajustes.GASTO_DEPREDADOR
    segundos_entre_divisiones = ajustes.SEGUNDOS_ENTRE_CAMADAS

    rasgos = {
        "velocidad": ajustes.VELOCIDAD_DEPREDADOR,
        "radio_adulto": ajustes.RADIO_DEPREDADOR,
        "rango_olfato": ajustes.OLFATO_DEPREDADOR,
        "rango_visual": ajustes.VISTA_DEPREDADOR,
        "lobulos": 7,
        "relieve": 0.12,
    }

    def __init__(self, posicion, madre=None):
        super().__init__(posicion, madre)
        self.aliento = 1
        self.cansado = False
        self.presa = None       # a quien persigue ahora

    def sentir(self, dt, mundo):
        """No le teme a nada; lo que siente es el cansancio."""
        if self.estado == "atacando":
            self.aliento = max(0, self.aliento - dt / ajustes.SEGUNDOS_DE_ALIENTO)
            if self.aliento == 0:
                self.cansado = True
        else:
            self.aliento = min(1, self.aliento + dt / ajustes.SEGUNDOS_DE_DESCANSO)
            if self.aliento == 1:
                self.cansado = False

    def es_familia(self, otro):
        return False        # caza en solitario

    def decidir(self, dt, mundo):
        self.presa = None
        if self.division is not None:
            self.estado = "dividiéndose"
            return self.direccion, 0.05
        if self.absorcion:
            self.estado = "absorbiendo"
            return self.direccion, 0.15

        if self.hambre > ajustes.HAMBRE_PARA_CAZAR:
            presa = sentidos.mas_cercano(self, self.vistos + self.olidos, "criatura")
            if presa and self.toca(presa):
                mundo.cazar(presa)
                self.empezar_a_absorber(presa, ajustes.ENERGIA_POR_PRESA, mundo)
                return self.direccion, 0.15
            if presa and not self.cansado:
                self.presa = presa
                rumbo = sentidos.angulo_hacia(self, presa)
                cerca = self.posicion.distance_to(presa.posicion) < ajustes.DISTANCIA_DE_ATAQUE
                self.estado = "atacando" if cerca else "acechando"
                return rumbo, ajustes.IMPULSO_AL_ATACAR if cerca else 0.8

        rumbo, impulso = self.explorar(dt)
        if self.cansado:
            self.estado = "descansando"
            impulso = 0.4
        return rumbo, impulso
