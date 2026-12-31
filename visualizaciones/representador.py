import math
import random

import pygame

from configuracion import ajustes

SUMAR = pygame.BLEND_RGB_ADD


def _atenuar(color, fuerza):
    fuerza = max(0, min(1, fuerza))
    return tuple(int(canal * fuerza) for canal in color)


class Representador:
    def __init__(self, pantalla):
        self.pantalla = pantalla
        self.fuente = pygame.font.Font(None, 20)
        self.luces = {}
        self.capa_sentidos = pygame.Surface(pantalla.get_size())
        self.ver_sentidos = False
        self.seleccionado = None

        ancho, alto = pantalla.get_size()
        self.polvo = [
            (random.randrange(ancho), random.randrange(alto), random.uniform(0, math.tau))
            for _ in range(ancho * alto // 4500)
        ]

    # --- Luz neon ---

    def luz(self, color, radio, punto):
        """Imagen de un resplandor, con un punto solido en el centro.
        Se guarda para no calcularla en cada cuadro."""
        # Agrupar colores parecidos evita guardar miles de imagenes
        color = tuple(min(255, (canal + 8) // 16 * 16) for canal in color)
        clave = (color, radio, punto)
        if clave not in self.luces:
            imagen = pygame.Surface((radio * 2 + 1, radio * 2 + 1))
            for r in range(radio, 0, -1):
                brillo = 0.45 * (1 - r / (radio + 1)) ** 2
                pygame.draw.circle(imagen, _atenuar(color, brillo), (radio, radio), r)
            if punto:
                pygame.draw.circle(imagen, color, (radio, radio), punto)
            self.luces[clave] = imagen
        return self.luces[clave]

    def brillar(self, x, y, color, radio, punto=0):
        self.pantalla.blit(
            self.luz(color, radio, punto), (x - radio, y - radio), special_flags=SUMAR
        )

    # --- Escena ---

    def dibujar_mundo(self, mundo):
        if self.seleccionado not in mundo.organismos:
            self.seleccionado = None

        self.dibujar_fondo()
        self.dibujar_sentidos(mundo)

        for planta in mundo.alimentos:
            self.dibujar_comida(planta)
        for organismo in mundo.organismos:
            self.dibujar_organismo(organismo)
        for organismo, tiempo in mundo.muertes:
            avance = tiempo / 1.5
            self.dibujar_organismo(organismo, 1 - avance, 1 + avance * 1.5)

        self.dibujar_textos(mundo)

    def dibujar_fondo(self):
        self.pantalla.fill(ajustes.COLOR_FONDO)
        tiempo = pygame.time.get_ticks() / 1000
        for x, y, fase in self.polvo:
            fuerza = 0.45 + 0.3 * math.sin(tiempo * 0.8 + fase)
            self.brillar(x, y, _atenuar(ajustes.COLOR_POLVO, fuerza), 4, 1)

    def dibujar_comida(self, planta):
        """Un racimo de puntos en espiral, como una flor vista desde arriba."""
        x, y = planta.posicion
        madurez = planta.valor_energetico / planta.valor_maximo
        self.brillar(x, y, _atenuar(ajustes.COLOR_BROTE, 0.75), int(planta.radio * 2.6))

        giro = planta.semilla + math.sin(planta.edad * 0.8 + planta.semilla) * 0.15
        cantidad = 4 + int(17 * madurez)
        for i in range(cantidad):
            distancia = planta.radio * math.sqrt(i / cantidad)
            angulo = giro + i * 2.39996
            color = ajustes.COLOR_PLANTA if i % 3 else ajustes.COLOR_BROTE
            self.brillar(
                x + math.cos(angulo) * distancia,
                y + math.sin(angulo) * distancia,
                color, 5, 1,
            )

    def dibujar_organismo(self, organismo, opacidad=1, escala=1):
        """Una celula de puntos: membrana, interior y nucleo.
        Se va apagando a medida que pierde vida."""
        x, y = organismo.posicion
        radio = organismo.radio * escala
        t = organismo.edad
        fuerza = opacidad * (0.35 + 0.65 * organismo.vida / ajustes.VIDA_MAXIMA)
        if not organismo.esta_viva():
            fuerza = opacidad * 0.6

        self.brillar(x, y, _atenuar(ajustes.COLOR_MEMBRANA, fuerza * 0.8), int(radio * 2.4))

        color = _atenuar(ajustes.COLOR_MEMBRANA, fuerza)
        cantidad = 30
        for i in range(cantidad):
            angulo = i / cantidad * math.tau
            onda = (
                math.sin(angulo * 3 + t * 2.2 + organismo.fase)
                + math.sin(angulo * 2 - t * 1.5)
            ) * 0.06
            # Un poco alargada hacia donde avanza
            adelante = math.cos(angulo) * radio * (1.12 + onda)
            lado = math.sin(angulo) * radio * (0.92 + onda)
            self._punto_celula(organismo, adelante, lado, color, 5, 1)

        # El interior muestra la energia: mas puntos, mejor alimentada
        azar = random.Random(organismo.semilla)
        color = _atenuar(ajustes.COLOR_INTERIOR, fuerza)
        for _ in range(4 + int(14 * organismo.energia / ajustes.ENERGIA_MAXIMA)):
            distancia = radio * 0.75 * math.sqrt(azar.random())
            angulo = azar.uniform(0, math.tau) + math.sin(t * 0.7 + distancia) * 0.6
            self._punto_celula(
                organismo,
                math.cos(angulo) * distancia, math.sin(angulo) * distancia,
                color, 5, 1,
            )

        self._punto_celula(
            organismo, radio * 0.25, 0, _atenuar(ajustes.COLOR_NUCLEO, fuerza), 8, 2
        )

    def _punto_celula(self, organismo, adelante, lado, color, radio, punto):
        coseno, seno = math.cos(organismo.direccion), math.sin(organismo.direccion)
        self.brillar(
            organismo.posicion.x + adelante * coseno - lado * seno,
            organismo.posicion.y + adelante * seno + lado * coseno,
            color, radio, punto,
        )

    def dibujar_sentidos(self, mundo):
        """Circulo = olfato. Cono = vista. Lineas = lo que esta detectando."""
        if self.ver_sentidos:
            visibles = mundo.organismos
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

            apertura = organismo.angulo_visual
            cono = [centro]
            for i in range(17):
                angulo = organismo.direccion - apertura / 2 + apertura * i / 16
                cono.append(centro + pygame.Vector2(
                    math.cos(angulo), math.sin(angulo)) * organismo.rango_visual)
            pygame.draw.polygon(capa, _atenuar(ajustes.COLOR_MEMBRANA, 0.13 * fuerza), cono)
            pygame.draw.aalines(capa, _atenuar(ajustes.COLOR_MEMBRANA, 0.4 * fuerza), True, cono)

            color = _atenuar(ajustes.COLOR_PELIGRO, 0.8 * fuerza)
            for i in range(60):
                angulo = i / 60 * math.tau
                punto = centro + pygame.Vector2(
                    math.cos(angulo), math.sin(angulo)) * organismo.rango_olfato
                pygame.draw.circle(capa, color, punto, 1)

            if organismo is self.seleccionado:
                for objeto in organismo.olidos:
                    pygame.draw.aaline(
                        capa, _atenuar(ajustes.COLOR_PELIGRO, 0.6), centro, objeto.posicion)
                for objeto in organismo.vistos:
                    pygame.draw.aaline(
                        capa, _atenuar(ajustes.COLOR_MEMBRANA, 0.7), centro, objeto.posicion)

            self.pantalla.blit(capa, zona, zona, special_flags=SUMAR)

    # --- Textos ---

    def escribir(self, texto, x, y, color=ajustes.COLOR_TEXTO):
        self.pantalla.blit(self.fuente.render(texto, True, color), (x, y))

    def dibujar_textos(self, mundo):
        self.escribir(
            f"Criaturas: {len(mundo.organismos)}    Plantas: {len(mundo.alimentos)}", 12, 12)
        self.escribir(
            "Clic: ver una criatura    S: sentidos    Espacio: pausa    R: reiniciar",
            12, mundo.alto - 24, _atenuar(ajustes.COLOR_TEXTO, 0.6))

        organismo = self.seleccionado
        if organismo:
            self.dibujar_barra("Vida", organismo.vida / ajustes.VIDA_MAXIMA,
                               ajustes.COLOR_PELIGRO, 40)
            self.dibujar_barra("Energía", organismo.energia / ajustes.ENERGIA_MAXIMA,
                               ajustes.COLOR_PLANTA, 60)
            self.escribir(f"Olfato: {organismo.rango_olfato:.0f}    "
                          f"Vista: {organismo.rango_visual:.0f}", 12, 82)
            self.escribir(f"Estado: {organismo.estado}", 12, 102)

    def dibujar_barra(self, nombre, fraccion, color, y):
        self.escribir(nombre, 12, y)
        pygame.draw.rect(self.pantalla, _atenuar(color, 0.25), (72, y + 3, 100, 7))
        pygame.draw.rect(self.pantalla, color, (72, y + 3, 100 * fraccion, 7))
