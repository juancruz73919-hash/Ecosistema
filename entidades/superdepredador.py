import math
import random

from pygame import Vector2

from configuracion import ajustes
from entidades.organismo import Organismo
from sistemas import sentidos


class Superdepredador(Organismo):
    """Una serpiente enorme de luz, rara, que caza a los depredadores.

    Rastrea a su presa por todo el mundo, la arrastra con rayos y se la traga;
    la energia recorre su cuerpo. Su rugido espanta a los depredadores, y por eso
    las criaturas se refugian a su lado. Si come bastante, pone un huevo."""

    especie = "superdepredador"
    razas = ("leviatan",)
    agilidad = 0.5
    vuela = True

    def __init__(self, posicion, madre=None, raza=None, padre=None):
        super().__init__(posicion, madre, raza, padre)
        self.angulo_visual = math.radians(150)
        self.longevidad = ajustes.LONGEVIDAD_GIGANTE * random.uniform(0.85, 1.15)
        self.aliento = 1
        self.cansado = False
        self.comidas = 0            # desde el ultimo huevo
        self.tragados = 0           # en toda su vida
        self.espera_rugido = 6
        self.rugido = 0             # onda que se expande, de 1 a 0
        self.ondas = []             # energia que baja por el cuerpo
        self.espera_mordisco = 0    # tras golpear a un coloso
        self.boca = 0               # cuanto abre las mandibulas
        self.cuerpo = [Vector2(self.posicion) for _ in range(ajustes.SEGMENTOS_GIGANTE)]

    def grosor(self, i):
        """Radio de cada segmento: ancho tras la cabeza y fino en la cola."""
        f = i / len(self.cuerpo)
        hombros = 0.34 * math.exp(-((f - 0.2) / 0.12) ** 2)
        return self.radio * (0.62 * (1 - f) ** 0.9 + 0.05 + hombros)

    def actualizar(self, dt, mundo):
        self.espera_mordisco = max(0, self.espera_mordisco - dt)
        super().actualizar(dt, mundo)
        self.arrastrar_cuerpo()
        self.rugido = max(0, self.rugido - dt / 1.8)
        self.ondas = [onda + 0.55 * dt for onda in self.ondas if onda < 1.1]

        abre = 0
        presa = self.objetivo
        if presa and presa.disponible:
            distancia = self.posicion.distance_to(presa.posicion)
            if distancia < ajustes.ALCANCE_DE_LOS_RAYOS and self.estado == "atacando":
                # Los rayos arrastran a la presa hacia su boca
                abre = 1
                presa.posicion += (self.posicion - presa.posicion) * (
                    min(1, 85 * dt / max(1, distancia)))
        self.boca += (abre - self.boca) * min(1, 6 * dt)

    def arrastrar_cuerpo(self):
        """Cada segmento sigue al anterior, como los eslabones de una cadena."""
        delante = self.posicion
        for i, segmento in enumerate(self.cuerpo):
            separacion = self.radio * (0.62 if i else 0.75) * (1 - 0.35 * i / len(self.cuerpo))
            hacia = segmento - delante
            distancia = hacia.length()
            if distancia > separacion:
                segmento.update(delante + hacia * (separacion / distancia))
            delante = segmento

    # --- Sentir y decidir ---

    def que_le_interesa(self, mundo):
        return (mundo.mapa_depredadores,)

    def alcance_visual(self, mundo):
        return 1        # brilla tanto que la noche no existe para el

    def vivir_en_zona(self, dt, mundo):
        return None     # nada del entorno lo afecta

    def contagiar(self, cepa=1):
        return False

    def decidir(self, mundo):
        """Su mente es antigua y simple: si tiene hambre caza, y si no, patrulla."""
        if self.absorcion:
            self.quedarse("absorbiendo", 0.2)
        elif not self.buscar_comida():
            self.explorar(mundo)

    def sentir(self, dt, mundo):
        self.espera_rugido -= dt
        if self.espera_rugido <= 0 and self.olidos + self.vistos:
            self.rugir(mundo)

        if self.estado == "atacando" or (self.mando and self.mando.correr):
            self.aliento = max(0, self.aliento - dt / 4)
            self.cansado = self.cansado or self.aliento == 0
        else:
            self.aliento = min(1, self.aliento + dt / 6)
            self.cansado = self.cansado and self.aliento < 1

    def rugir(self, mundo):
        self.espera_rugido = ajustes.SEGUNDOS_ENTRE_RUGIDOS * random.uniform(0.8, 1.3)
        self.rugido = 1
        mundo.avisar("rugido", self)
        for depredador in mundo.depredadores:
            if self.posicion.distance_to(depredador.posicion) < ajustes.ALCANCE_DEL_RUGIDO:
                depredador.miedo = 1
                depredador.amenaza = Vector2(self.posicion)

    def buscar_comida(self):
        self.presa_lejana = None
        if self.cansado or self.hambre < 0.3 or self.espera_mordisco > 0:
            return False
        # Un cazador quieto y disfrazado lo engana, salvo de muy cerca
        presa = sentidos.mas_cercano(self, [
            p for p in self.vistos + self.olidos if p.disfraz < 0.6
            or p.posicion.distance_to(self.posicion) < 110], "depredador")
        if not presa:
            return False
        cerca = self.posicion.distance_to(presa.posicion) < 300
        self.estado = "atacando" if cerca else "acechando"
        self.impulso = 2.1 if cerca else 1.1
        self.objetivo = presa
        return True

    def se_come(self, objeto):
        return objeto.especie == "depredador" and self.espera_mordisco <= 0

    def explorar(self, mundo, familia=()):
        """Patrulla en curvas amplias. Con hambre, rastrea a la presa mas
        cercana aunque este en la otra punta del mundo."""
        self.estado = "patrullando"
        self.rumbo = self.direccion + 0.5 * math.sin(self.edad * 0.35 + self.fase)
        self.impulso = 0.7
        if self.cansado:
            self.estado = "descansando"
            self.impulso = 0.4
        elif self.hambre > 0.4 and any(d.disfraz < 0.6 for d in mundo.depredadores):
            presa = min((d for d in mundo.depredadores if d.disfraz < 0.6),
                        key=lambda d: d.posicion.distance_squared_to(self.posicion))
            self.estado = "rastreando"
            self.rumbo = sentidos.angulo_hacia(self, presa)
            self.impulso = 1
        self.volver_adentro(mundo)

    def defender_nido(self):
        return False

    def separarse(self):
        pass

    # --- Comer y reproducirse ---

    def atrapar(self, presa, mundo):
        """A un coloso sano no puede tragarselo de una vez: primero le rompe la
        coraza y lo lanza lejos, y el coloso puede escapar."""
        if presa.raza == "coloso" and presa.vida > ajustes.MORDISCO_GIGANTE:
            presa.vida -= ajustes.MORDISCO_GIGANTE
            presa.miedo = 1
            presa.amenaza = Vector2(self.posicion)
            lejos = Vector2(130, 0).rotate_rad(self.direccion + random.uniform(-0.6, 0.6))
            presa.posicion.x = max(30, min(mundo.ancho - 30, presa.posicion.x + lejos.x))
            presa.posicion.y = max(30, min(mundo.alto - 30, presa.posicion.y + lejos.y))
            self.espera_mordisco = 1.5
            self.pulso = 0.6
            mundo.avisar("coraza", presa)
            return
        self.comidas += 1
        self.tragados += 1
        self.anotar(f"Devoró {'una' if presa.raza == 'centella' else 'un'} {presa.tipo.nombre.lower()}")
        self.ondas.append(0)
        mundo.devorados += 1
        self.empezar_a_absorber(presa, ajustes.ENERGIA_POR_DEPREDADOR, mundo)

    def reproducirse(self, dt, mundo):
        """No se divide: pone un huevo cuando ha comido bastante."""
        if (self.comidas >= ajustes.COMIDAS_PARA_UN_HUEVO and self.energia > 60
                and len(mundo.gigantes) + len(mundo.huevos) < ajustes.GIGANTES_MAXIMOS):
            self.comidas = 0
            self.hijas += 1
            self.anotar("Puso un huevo")
            mundo.poner_huevo(self.cuerpo[-1], self)
