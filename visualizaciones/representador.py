import math
import random

import pygame

from configuracion import ajustes
from visualizaciones.efectos import Estelas, Particulas, Polvo
from visualizaciones.luz import SUMAR, Luz, atenuar, color_de_tono, mezclar

BLANCO = (255, 255, 255)
ANGULO_DORADO = 2.39996


def _borde_del_circulo(angulo, distancia, hacia, radio):
    """A que distancia del origen, mirando hacia `angulo`, queda el borde
    lejano de un circulo desplazado. Devuelve 0 si no se cruzan."""
    desvio = angulo - hacia
    alto = distancia * math.sin(desvio)
    if abs(alto) >= radio:
        return 0
    return max(0, distancia * math.cos(desvio) + math.sqrt(radio ** 2 - alto ** 2))


class Representador:
    def __init__(self, pantalla):
        self.pantalla = pantalla
        self.fuente = pygame.font.Font(None, 20)
        self.luz = Luz(pantalla)
        self.capa_sentidos = pygame.Surface(pantalla.get_size())
        self.ver_sentidos = False
        self.limpiar()

    def limpiar(self):
        self.seleccionado = None
        self.estelas = Estelas()
        self.particulas = Particulas()
        self.polvo = Polvo(*self.pantalla.get_size())

    # --- Escena ---

    def dibujar_mundo(self, mundo, dt=0):
        if self.seleccionado and not self.seleccionado.disponible:
            self.seleccionado = None
        if dt > 0:
            self.animar(mundo, dt)

        ambiente = mundo.ambiente
        fondo = [int(c) for c in mezclar(ajustes.COLOR_FONDO, ajustes.COLOR_DIA, ambiente.luz)]
        self.pantalla.fill(fondo)
        self.estelas.dibujar(self.luz, fondo)
        self.polvo.dibujar(self.luz, ambiente)

        for abono in mundo.abonos:
            self.dibujar_abono(abono)
        for planta in mundo.alimentos:
            self.dibujar_comida(planta)
        for organismo in mundo.organismos + mundo.depredadores:
            self.dibujar_organismo(organismo, mundo)
        self.particulas.dibujar(self.luz)

        # De noche el neon resalta mas
        self.luz.resplandecer(ajustes.FUERZA_RESPLANDOR * (1.35 - 0.5 * ambiente.luz))
        self.dibujar_sentidos(mundo)
        self.dibujar_textos(mundo)

    def animar(self, mundo, dt):
        self.polvo.actualizar(mundo.ambiente, dt)
        self.estelas.actualizar(mundo, self.color_membrana, dt)
        self.particulas.actualizar(mundo.ambiente, dt)

        for organismo in mundo.organismos + mundo.depredadores:
            if random.random() < 9 * dt:
                atras = organismo.posicion - pygame.Vector2(
                    math.cos(organismo.direccion), math.sin(organismo.direccion)
                ) * organismo.radio
                color = mezclar(self.color_membrana(organismo), BLANCO, 0.4)
                self.particulas.soltar(atras, color, 1, 14, 1.3, 4)

        for suceso in mundo.sucesos:
            organismo = suceso.organismo
            color = self.color_membrana(organismo)
            if suceso.tipo == "morir":
                # El cuerpo se deshace en particulas
                self.particulas.soltar(organismo.posicion, color, 34, 16, 5, organismo.radio)
                self.particulas.soltar(organismo.posicion, BLANCO, 10, 30, 2.5, 3)
            elif suceso.tipo == "dividir":
                self.particulas.soltar(organismo.posicion, color, 14, 55, 1.2, 6)
            elif suceso.tipo == "cazar":
                presa = organismo.absorcion.alimento
                self.particulas.soltar(
                    presa.posicion, self.color_membrana(presa), 26, 80, 1.5, 6)
            elif suceso.tipo == "comer":
                self.particulas.soltar(
                    organismo.absorcion.alimento.posicion, ajustes.COLOR_PLANTA, 6, 40, 1, 6)

    def dibujar_abono(self, abono):
        """Tierra fertil: un resplandor que crece hasta que brotan plantas."""
        avance = 1 - abono.espera / ajustes.SEGUNDOS_PARA_ABONAR
        self.luz.brillar(*abono.posicion, atenuar(ajustes.COLOR_BROTE, 0.2 + 0.5 * avance),
                         int(18 + 26 * avance))

    def dibujar_comida(self, planta):
        """Un racimo de puntos en espiral, como una flor vista desde arriba."""
        x, y = planta.posicion
        madurez = planta.valor_energetico / planta.valor_maximo
        latido = 0.85 + 0.15 * math.sin(planta.edad * 2 + planta.semilla)
        self.luz.brillar(x, y, atenuar(ajustes.COLOR_BROTE, latido), int(planta.radio * 3))
        self.luz.brillar(x, y, ajustes.COLOR_PLANTA, int(planta.radio * 1.2))

        giro = planta.semilla + math.sin(planta.edad * 0.8 + planta.semilla) * 0.15
        cantidad = 4 + int(17 * madurez)
        for i in range(cantidad):
            distancia = planta.radio * math.sqrt(i / cantidad)
            angulo = giro + i * ANGULO_DORADO
            self.luz.brillar(
                x + math.cos(angulo) * distancia, y + math.sin(angulo) * distancia,
                ajustes.COLOR_PLANTA if i % 3 else ajustes.COLOR_BROTE, 5, 1,
            )

    # --- Celulas ---

    def color_membrana(self, organismo):
        """Cada familia tiene su color, que cambia poco a poco al heredarse.
        Palidece y titila con el hambre, y se aclara con el miedo."""
        if organismo.especie == "depredador":
            color = ajustes.COLOR_DEPREDADOR
        else:
            color = color_de_tono(organismo.tono, 1 - 0.55 * max(0, organismo.hambre - 0.5))
            color = mezclar(color, BLANCO, organismo.miedo * 0.3)
        apagon = max(0, organismo.hambre - 0.6) * (0.9 + 0.5 * math.sin(organismo.edad * 7))
        vida = 0.4 + 0.6 * organismo.vida / ajustes.VIDA_MAXIMA
        return atenuar(color, vida * (1 - apagon))

    def dibujar_organismo(self, organismo, mundo):
        """Una celula de puntos: membrana, cilios, interior y nucleo."""
        x, y = organismo.posicion
        self.rumbo = math.cos(organismo.direccion), math.sin(organismo.direccion)
        radio = organismo.radio
        t = organismo.edad
        membrana = self.color_membrana(organismo)
        self.luz.brillar(x, y, atenuar(membrana, 0.55), int(radio * 2.6))

        # Al dividirse la celula son dos circulos que se separan
        separacion = 0
        largo, ancho = self.estirar(organismo)
        if organismo.division is not None:
            separacion = organismo.separacion_al_dividirse(organismo.division)
            radio = organismo.radio_al_dividirse(organismo.division)
            largo = ancho = 1

        bordes = self.calcular_membrana(organismo, radio, separacion)
        cantidad = len(bordes)
        for i, borde in enumerate(bordes):
            angulo = i / cantidad * math.tau
            adelante = math.cos(angulo) * borde * largo
            lado = math.sin(angulo) * borde * ancho
            self._punto(organismo, adelante, lado, membrana, 6, 1)

            # Cilios: mas largos cuanto mejor es el olfato
            if i % 4 == 0 and not separacion:
                for paso in (1, 2):
                    alcance = 1 + 0.16 * paso * organismo.proporcion("rango_olfato") ** 2
                    vaiven = math.sin(t * 5 + i) * 0.12 * paso
                    a = angulo + vaiven
                    self._punto(organismo, math.cos(a) * borde * alcance * largo,
                                math.sin(a) * borde * alcance * ancho,
                                atenuar(membrana, 0.75 - 0.25 * paso), 4, 1)

        self.dibujar_absorcion(organismo, membrana)

        # El interior muestra la energia: mas puntos, mejor alimentada
        azar = random.Random(organismo.semilla)
        vida = 0.4 + 0.6 * organismo.vida / ajustes.VIDA_MAXIMA
        if organismo.especie == "depredador":
            color = atenuar(ajustes.COLOR_INTERIOR_DEPREDADOR, vida)
        else:
            color = atenuar(color_de_tono(min(0.9, organismo.tono + 0.09), 0.8), vida)
        for i in range(4 + int(14 * organismo.energia / ajustes.ENERGIA_MAXIMA)):
            distancia = radio * 0.75 * math.sqrt(azar.random())
            angulo = azar.uniform(0, math.tau) + math.sin(t * 0.7 + distancia) * 0.6
            mitad = separacion if i % 2 else -separacion
            self._punto(organismo, math.cos(angulo) * distancia * largo,
                        math.sin(angulo) * distancia * ancho + mitad, color, 5, 1)

        # El nucleo mira hacia adelante y es mayor cuanto mejor es la vista
        vista = organismo.proporcion("rango_visual")
        for mitad in {separacion, -separacion}:
            self._punto(organismo, radio * 0.35, mitad, atenuar(BLANCO, vida),
                        int(10 * vista), 3 if vista > 1.2 else 2)

        if organismo.alerta > 0:
            self.dibujar_alerta(organismo)

    def estirar(self, organismo):
        """Las veloces son alargadas, y todas se contraen con cada brazada."""
        largo = 1 + 0.45 * (organismo.proporcion("velocidad") - 1)
        largo += 0.09 * math.sin(organismo.nado)
        largo = max(0.8, min(1.45, largo))
        return largo, 1 / largo

    def calcular_membrana(self, organismo, radio, separacion):
        """Distancia del centro al borde en cada direccion."""
        t = organismo.edad
        cantidad = 44 if organismo.especie == "depredador" else 36
        angulos = [i / cantidad * math.tau for i in range(cantidad)]
        lobulos = round(organismo.lobulos)
        relieve = organismo.relieve
        temblor = organismo.temblor * 0.07
        bordes = []
        for angulo in angulos:
            onda = relieve * math.sin(angulo * lobulos + t * 1.8 + organismo.fase)
            if organismo.especie == "depredador":
                # Picos en vez de ondas
                onda = relieve * (2 * abs(math.sin(angulo * lobulos / 2 + t * 0.9)) ** 3 - 0.4)
            onda += 0.04 * math.sin(angulo * 2 - t * 1.5)
            onda += temblor * math.sin(angulo * 5 + t * 26)
            if separacion:
                borde = max(
                    _borde_del_circulo(angulo, separacion, math.pi / 2, radio),
                    _borde_del_circulo(angulo, separacion, -math.pi / 2, radio),
                )
                bordes.append(borde * (1 + onda * 0.4))
            else:
                bordes.append(radio * (1 + onda))

        absorcion = organismo.absorcion
        if absorcion:
            # La membrana se estira hasta rodear el alimento y luego se recoge
            distancia = absorcion.desplazamiento.length()
            hacia = math.atan2(absorcion.desplazamiento.y, absorcion.desplazamiento.x)
            hacia -= organismo.direccion
            abrazo = min(1, absorcion.avance * 5)
            radio_dentro = absorcion.radio * (1 - 0.5 * absorcion.avance) + 5
            for i, angulo in enumerate(angulos):
                borde = _borde_del_circulo(angulo, distancia, hacia, radio_dentro)
                bordes[i] += max(0, borde - bordes[i]) * abrazo
            for _ in range(2):
                bordes = [
                    (bordes[i - 1] + 2 * bordes[i] + bordes[(i + 1) % cantidad]) / 4
                    for i in range(cantidad)
                ]
        return bordes

    def dibujar_absorcion(self, organismo, membrana):
        """Los puntos del alimento se reparten por la celula y toman su color."""
        absorcion = organismo.absorcion
        if not absorcion:
            return
        avance = absorcion.avance
        alimento = absorcion.alimento
        if alimento.especie == "planta":
            propio = ajustes.COLOR_PLANTA
            cantidad = 4 + int(17 * alimento.valor_energetico / alimento.valor_maximo)
        else:
            propio = color_de_tono(alimento.tono)
            cantidad = 26

        centro = organismo.posicion + absorcion.desplazamiento
        queda = min(1, (1 - avance) * 2.5)
        self.luz.brillar(centro.x, centro.y, atenuar(propio, queda * 0.8),
                         int(absorcion.radio * 2 + organismo.radio * avance))

        extension = absorcion.radio + (organismo.radio * 0.8 - absorcion.radio) * avance
        color = atenuar(mezclar(propio, membrana, avance * 1.2 - 0.2), queda)
        for i in range(cantidad):
            distancia = extension * math.sqrt(i / cantidad)
            angulo = alimento.semilla + i * ANGULO_DORADO + avance * 3
            self.luz.brillar(centro.x + math.cos(angulo) * distancia,
                             centro.y + math.sin(angulo) * distancia, color, 5, 1)

    def dibujar_alerta(self, organismo):
        """Destello con el que una criatura avisa que hay peligro."""
        x, y = organismo.posicion
        self.luz.brillar(x, y, atenuar(BLANCO, organismo.alerta), int(organismo.radio * 3.5))
        radio = organismo.radio + (1 - organismo.alerta) * 60
        for i in range(28):
            angulo = i / 28 * math.tau
            self.luz.brillar(x + math.cos(angulo) * radio, y + math.sin(angulo) * radio,
                             atenuar(BLANCO, organismo.alerta * 0.8), 5, 1)

    def _punto(self, organismo, adelante, lado, color, radio, punto):
        coseno, seno = self.rumbo
        self.luz.brillar(
            organismo.posicion.x + adelante * coseno - lado * seno,
            organismo.posicion.y + adelante * seno + lado * coseno,
            color, radio, punto,
        )

    # --- Sentidos ---

    def dibujar_sentidos(self, mundo):
        """Circulo = olfato. Cono = vista. Lineas = lo que esta detectando."""
        if self.ver_sentidos:
            visibles = mundo.organismos + mundo.depredadores
        elif self.seleccionado:
            visibles = [self.seleccionado]
        else:
            return

        for organismo in visibles:
            capa = self.capa_sentidos
            centro = organismo.posicion
            # Solo se limpia y copia la zona que alcanzan sus sentidos
            alcance = max(organismo.rango_olfato, organismo.rango_visual) + 3
            zona = pygame.Rect(0, 0, alcance * 2, alcance * 2)
            zona.center = centro
            zona = zona.clip(capa.get_rect())
            capa.fill((0, 0, 0), zona)
            fuerza = 1 if organismo is self.seleccionado else 0.45

            vista = organismo.rango_visual * mundo.ambiente.alcance_visual()
            apertura = organismo.angulo_visual
            cono = [centro]
            for i in range(17):
                angulo = organismo.direccion - apertura / 2 + apertura * i / 16
                cono.append(centro + pygame.Vector2(
                    math.cos(angulo), math.sin(angulo)) * vista)
            pygame.draw.polygon(capa, atenuar(ajustes.COLOR_VISTA, 0.13 * fuerza), cono)
            pygame.draw.aalines(capa, atenuar(ajustes.COLOR_VISTA, 0.4 * fuerza), True, cono)

            color = atenuar(ajustes.COLOR_PELIGRO, 0.8 * fuerza)
            for i in range(60):
                angulo = i / 60 * math.tau
                punto = centro + pygame.Vector2(
                    math.cos(angulo), math.sin(angulo)) * organismo.rango_olfato
                pygame.draw.circle(capa, color, punto, 1)

            if organismo is self.seleccionado:
                for objeto in organismo.olidos:
                    pygame.draw.aaline(
                        capa, atenuar(ajustes.COLOR_PELIGRO, 0.6), centro, objeto.posicion)
                for objeto in organismo.vistos:
                    pygame.draw.aaline(
                        capa, atenuar(ajustes.COLOR_VISTA, 0.7), centro, objeto.posicion)

            self.pantalla.blit(capa, zona, zona, special_flags=SUMAR)

    # --- Textos ---

    def escribir(self, texto, x, y, color=ajustes.COLOR_TEXTO):
        self.pantalla.blit(self.fuente.render(texto, True, color), (x, y))

    def dibujar_textos(self, mundo):
        self.escribir(
            f"Criaturas: {len(mundo.organismos)}   Depredadores: {len(mundo.depredadores)}   "
            f"Plantas: {len(mundo.alimentos)}   Nacidas: {mundo.nacimientos}   "
            f"Muertas: {mundo.fallecidas}   Cazadas: {mundo.cazadas}", 12, 12)
        self.dibujar_reloj(mundo)
        self.escribir(
            "Clic: ver un ser vivo   S: sentidos   M: sonido   Espacio: pausa   R: reiniciar",
            12, mundo.alto - 24, atenuar(ajustes.COLOR_TEXTO, 0.6))

        organismo = self.seleccionado
        if not organismo:
            return
        # Oscurece el fondo del panel para que se lea sobre el brillo
        self.pantalla.fill((90, 90, 90), (4, 34, 300, 128),
                           special_flags=pygame.BLEND_RGB_MULT)
        self.dibujar_barra("Vida", organismo.vida / ajustes.VIDA_MAXIMA,
                           ajustes.COLOR_PELIGRO, 40)
        self.dibujar_barra("Energía", organismo.energia / ajustes.ENERGIA_MAXIMA,
                           ajustes.COLOR_PLANTA, 60)
        self.dibujar_barra("Hambre", organismo.hambre, ajustes.COLOR_HAMBRE, 80)
        if organismo.especie == "depredador":
            self.dibujar_barra("Aliento", organismo.aliento, ajustes.COLOR_VISTA, 100)
        else:
            self.dibujar_barra("Miedo", organismo.miedo, BLANCO, 100)
        self.escribir(f"Olfato: {organismo.rango_olfato:.0f}    "
                      f"Vista: {organismo.rango_visual:.0f}    "
                      f"Generación: {organismo.generacion}", 12, 122)
        self.escribir(f"Estado: {organismo.estado}", 12, 142)

    def dibujar_reloj(self, mundo):
        """Un sol que se apaga y se vuelve luna."""
        x, y = mundo.ancho - 24, 24
        claridad = mundo.ambiente.luz
        color = mezclar((120, 140, 255), (255, 200, 60), claridad)
        self.luz.brillar(x, y, color, 20)
        self.luz.volcar()
        pygame.draw.circle(self.pantalla, color, (x, y), 7)
        if claridad < 0.5:
            pygame.draw.circle(self.pantalla, (8, 10, 25), (x + 4, y - 2), 6)

    def dibujar_barra(self, nombre, fraccion, color, y):
        self.escribir(nombre, 12, y)
        pygame.draw.rect(self.pantalla, atenuar(color, 0.25), (72, y + 3, 100, 7))
        pygame.draw.rect(self.pantalla, color, (72, y + 3, 100 * fraccion, 7))
