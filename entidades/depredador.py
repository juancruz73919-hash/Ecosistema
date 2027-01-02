from pygame import Vector2

from configuracion import ajustes, especies
from entidades.organismo import Organismo
from sistemas import sentidos
from sistemas.cerebro import ENTRADAS_DE_CAZADOR, INSTINTOS_DE_CAZADOR


class Depredador(Organismo):
    """Acecha a las criaturas, las persigue y las absorbe. Si la presa aguanta
    la carrera, se salva.

    Hay dos razas. El coloso es lento, pero grande, resistente y de mucho aliento.
    La centella es muy rapida, pero fragil, y se queda sin aliento enseguida."""

    especie = "depredador"
    razas = tuple(especies.DEPREDADORES)
    entradas = ENTRADAS_DE_CAZADOR
    instintos = INSTINTOS_DE_CAZADOR

    def __init__(self, posicion, madre=None, raza=None, padre=None):
        super().__init__(posicion, madre, raza, padre)
        self.aliento = 1
        self.paciencia = ajustes.SEGUNDOS_DE_EMBOSCADA
        self.cansado = False

    def que_le_interesa(self, mundo):
        if (self.hambre > ajustes.HAMBRE_PARA_CAZAR or self.mando) and not self.absorcion:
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

        if self.estado == "atacando" or (self.mando and self.mando.correr):
            self.aliento = max(0, self.aliento - dt / self.tipo.aliento)
            if self.aliento == 0 and not self.cansado:
                self.cansado = True
                self.cerebro.aprender(-0.3)     # corrio para nada
        else:
            self.aliento = min(1, self.aliento + dt / self.tipo.descanso)
            if self.aliento == 1:
                self.cansado = False

        # Disfrazado parece una planta. Se le acaba la paciencia, y la recupera
        emboscado = self.estado == "disfrazado de planta"
        if self.mando:
            emboscado = self.mando.esconderse and self.paciencia > 0
        self.disfraz = (min(1, self.disfraz + 0.7 * dt) if emboscado
                        else max(0, self.disfraz - 3 * dt))
        if emboscado:
            self.paciencia -= dt
        else:
            self.paciencia = min(ajustes.SEGUNDOS_DE_EMBOSCADA, self.paciencia + 0.6 * dt)

    def camuflarse(self, dt):
        pass        # en vez de apagarse, se disfraza

    def nadar_en_grupo(self, familia):
        pass        # caza en solitario

    def buscar_refugio(self, mundo):
        pass

    def defender_nido(self):
        return False

    def volver_al_nido(self, mundo):
        pass

    def atender_llamadas(self):
        pass

    def evitar_peligro(self):
        pass

    def se_come(self, objeto):
        return objeto.especie == "criatura"

    def decidir(self, mundo):
        if self.division is not None and not self.amenaza:
            self.quedarse("dividiéndose", 0.05)
            return
        if self.absorcion and not self.amenaza:
            self.quedarse("absorbiendo", 0.2)
            return
        con_hambre = self.hambre > ajustes.HAMBRE_PARA_CAZAR and not self.cansado
        presa = con_hambre and sentidos.mas_cercano(
            self, self.vistos + self.olidos, "criatura", ignorar=self.ignorado) or None
        disfrazado = self.disfraz > 0.5
        posibles = {"explorar"}
        if self.amenaza:
            posibles = {"huir"}
        elif con_hambre:
            if presa:
                posibles.add("cazar")
            elif self.lugar_comida:
                posibles.add("recordar")
            if self.paciencia > (0 if disfrazado else ajustes.SEGUNDOS_DE_EMBOSCADA * 0.9):
                posibles.add("emboscar")
                if disfrazado and presa and presa.posicion.distance_to(self.posicion) > 75:
                    posibles = {"emboscar"}     # espera a que se acerque mas
        accion = self.cerebro.decidir((
            1, self.hambre, self.miedo,
            self.cercania(presa and presa.posicion, self.rango_visual), self.aliento,
            1 - mundo.ambiente.luz, self.recuerdo_comida if self.lugar_comida else 0,
            self.vida / ajustes.VIDA_MAXIMA), posibles)
        if accion == "huir":
            self.huir(mundo)
        elif accion == "cazar":
            self.perseguir_presa(presa)
        elif accion == "emboscar":
            self.quedarse("disfrazado de planta", 0.02)
        elif accion == "recordar":
            self.volver_donde_comio(mundo)
        else:
            self.explorar(mundo)

    def perseguir_presa(self, presa):
        cerca = self.posicion.distance_to(presa.posicion) < ajustes.DISTANCIA_DE_ATAQUE
        self.estado = "atacando" if cerca else "acechando"
        self.impulso = self.tipo.impulso if cerca else 0.8
        self.objetivo = presa

    def explorar(self, mundo, familia=()):
        super().explorar(mundo)
        if self.cansado:
            self.estado = "descansando"
            self.impulso = 0.4

    def atrapar(self, presa, mundo):
        mundo.cazadas += 1
        self.comidas += 1
        self.disfraz = 0
        self.lugar_comida = Vector2(presa.posicion)
        self.recuerdo_comida = 1
        self.anotar(f"Cazó una {presa.linaje.nombre if presa.linaje else presa.tipo.nombre}")
        self.empezar_a_absorber(presa, ajustes.ENERGIA_POR_PRESA, mundo)
