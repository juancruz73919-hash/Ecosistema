import math
import random

import pygame

from configuracion import ajustes
from visualizaciones.celulas import ANGULO_DORADO, BLANCO, Celulas, color_de
from visualizaciones.efectos import Estelas, Particulas, Polvo
from visualizaciones.luz import SUMAR, Luz, atenuar, mezclar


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
        self.celulas = Celulas(self.luz)
        self.estelas = Estelas(self.pantalla.get_size())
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
        self.estelas.dibujar(self.luz)
        self.polvo.dibujar(self.luz, ambiente)

        for abono in mundo.abonos:
            self.dibujar_abono(abono)
        for planta in mundo.alimentos:
            self.dibujar_comida(planta)
        for organismo in mundo.organismos + mundo.depredadores:
            self.celulas.dibujar(organismo)
        self.particulas.dibujar(self.luz)

        # De noche el neon resalta mas
        self.luz.resplandecer(ajustes.FUERZA_RESPLANDOR * (1.35 - 0.5 * ambiente.luz))
        self.dibujar_sentidos(mundo)
        self.dibujar_textos(mundo)

    def animar(self, mundo, dt):
        self.polvo.actualizar(mundo.ambiente, dt)
        self.celulas.actualizar(mundo, dt)
        self.estelas.actualizar(mundo, color_de, dt)
        self.particulas.actualizar(mundo.ambiente, dt)

        for organismo in mundo.organismos + mundo.depredadores:
            if random.random() < 9 * dt:
                atras = organismo.posicion - pygame.Vector2(
                    math.cos(organismo.direccion), math.sin(organismo.direccion)
                ) * organismo.radio
                color = mezclar(color_de(organismo), BLANCO, 0.4)
                self.particulas.soltar(atras, color, 1, 14, 1.3, 4)

        for suceso in mundo.sucesos:
            organismo = suceso.organismo
            color = color_de(organismo)
            if suceso.tipo == "morir":
                # El cuerpo se deshace en particulas
                self.particulas.soltar(organismo.posicion, color, 34, 16, 5, organismo.radio)
                self.particulas.soltar(organismo.posicion, BLANCO, 10, 30, 2.5, 3)
            elif suceso.tipo == "dividir":
                self.particulas.soltar(organismo.posicion, color, 14, 55, 1.2, 6)
            elif suceso.tipo == "cazar":
                presa = organismo.absorcion.alimento
                self.particulas.soltar(
                    presa.posicion, color_de(presa), 26, 80, 1.5, 6)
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
