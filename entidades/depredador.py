from pygame import Vector2

from configuracion import ajustes, especies
from entidades.organismo import Organismo
from sistemas import sentidos


class Depredador(Organismo):
    """Acecha a las criaturas, las persigue y las absorbe. Si la presa aguanta
    la carrera, se salva.

    Hay dos razas. El coloso es lento, pero grande, resistente y de mucho aliento.
    La centella es muy rapida, pero fragil, y se queda sin aliento enseguida."""

    especie = "depredador"
    razas = tuple(especies.DEPREDADORES)

    def __init__(self, posicion, madre=None, raza=None):
        super().__init__(posicion, madre, raza)
        self.aliento = 1
        self.cansado = False

    def que_le_interesa(self, mundo):
        if self.hambre > ajustes.HAMBRE_PARA_CAZAR and not self.absorcion:
            return mundo.mapa_criaturas, mundo.mapa_depredadores, mundo.mapa_gigantes
        return mundo.mapa_depredadores, mundo.mapa_gigantes

    def sentir(self, dt, mundo):
        """Solo le teme al superdepredador. Tambien siente el cansancio."""
        gigante = sentidos.mas_cercano(self, self.olidos + self.vistos, "superdepredador")
        if gigante:
            self.miedo = 1
            self.amenaza = Vector2(gigante.posicion)
        else:
            self.miedo = max(0, self.miedo - dt / ajustes.SEGUNDOS_DE_MIEDO)
            if self.miedo == 0:
                self.amenaza = None

        if self.estado == "atacando":
            self.aliento = max(0, self.aliento - dt / self.tipo.aliento)
            if self.aliento == 0:
                self.cansado = True
        else:
            self.aliento = min(1, self.aliento + dt / self.tipo.descanso)
            if self.aliento == 1:
                self.cansado = False

    def nadar_en_grupo(self):
        pass        # caza en solitario

    def buscar_refugio(self, mundo):
        pass

    def defender_nido(self):
        return False

    def volver_al_nido(self, mundo):
        pass

    def buscar_comida(self):
        if self.cansado or self.hambre <= ajustes.HAMBRE_PARA_CAZAR:
            return False
        presa = sentidos.mas_cercano(self, self.vistos + self.olidos, "criatura")
        if not presa:
            return False
        cerca = self.posicion.distance_to(presa.posicion) < ajustes.DISTANCIA_DE_ATAQUE
        self.estado = "atacando" if cerca else "acechando"
        self.impulso = self.tipo.impulso if cerca else 0.8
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
