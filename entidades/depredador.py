from configuracion import ajustes
from entidades.organismo import Organismo
from sistemas import sentidos


class Depredador(Organismo):
    """Acecha a las criaturas, las persigue a toda velocidad y las absorbe.
    Se cansa rapido: si la presa aguanta la carrera, se salva."""

    especie = "depredador"
    formas = ("estrella", "vortice")
    gasto = ajustes.GASTO_DEPREDADOR
    segundos_entre_divisiones = ajustes.SEGUNDOS_ENTRE_CAMADAS

    rasgos = {
        "velocidad": ajustes.VELOCIDAD_DEPREDADOR,
        "radio_adulto": ajustes.RADIO_DEPREDADOR,
        "rango_olfato": ajustes.OLFATO_DEPREDADOR,
        "rango_visual": ajustes.VISTA_DEPREDADOR,
    }

    def __init__(self, posicion, madre=None):
        super().__init__(posicion, madre)
        self.aliento = 1
        self.cansado = False

    def que_le_interesa(self, mundo):
        if self.hambre > ajustes.HAMBRE_PARA_CAZAR and not self.absorcion:
            return mundo.mapa_criaturas, mundo.mapa_depredadores
        return (mundo.mapa_depredadores,)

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

    def nadar_en_grupo(self):
        pass        # caza en solitario

    def buscar_comida(self):
        if self.cansado or self.hambre <= ajustes.HAMBRE_PARA_CAZAR:
            return False
        presa = sentidos.mas_cercano(self, self.vistos + self.olidos, "criatura")
        if not presa:
            return False
        cerca = self.posicion.distance_to(presa.posicion) < ajustes.DISTANCIA_DE_ATAQUE
        self.estado = "atacando" if cerca else "acechando"
        self.impulso = ajustes.IMPULSO_AL_ATACAR if cerca else 0.8
        self.objetivo = presa
        return True

    def explorar(self, mundo):
        super().explorar(mundo)
        if self.cansado:
            self.estado = "descansando"
            self.impulso = 0.4

    def atrapar(self, presa, mundo):
        mundo.cazadas += 1
        self.empezar_a_absorber(presa, ajustes.ENERGIA_POR_PRESA, mundo)
