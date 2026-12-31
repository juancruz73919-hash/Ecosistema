import math
import random

import pygame

from configuracion import ajustes

SUMAR = pygame.BLEND_RGB_ADD


def _atenuar(color, fuerza):
    fuerza = max(0, min(1, fuerza))
    return tuple(int(canal * fuerza) for canal in color)


def _mezclar(color, otro, cuanto):
    cuanto = max(0, min(1, cuanto))
    return tuple(a + (b - a) * cuanto for a, b in zip(color, otro))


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
        self.luces = {}
        self.capa_sentidos = pygame.Surface(pantalla.get_size())
        self.estela = pygame.Surface(pantalla.get_size())
        self.espera_resta = 0
        self.ver_sentidos = False
        self.seleccionado = None

        ancho, alto = pantalla.get_size()
        self.polvo = [
            (random.randrange(ancho), random.randrange(alto), random.uniform(0, math.tau))
            for _ in range(ancho * alto // 4500)
        ]

    def limpiar(self):
        self.seleccionado = None
        self.estela.fill((0, 0, 0))

    # --- Luz neon ---

    def luz(self, color, radio, punto):
        """Imagen de un resplandor, con un punto solido en el centro.
        Se guarda para no calcularla en cada cuadro."""
        # Agrupar colores parecidos evita guardar miles de imagenes
        color = tuple(min(255, (canal + 8) // 16 * 16) for canal in color)
        if radio > 12:
            radio = radio // 4 * 4
        clave = (color, radio, punto)
        if clave not in self.luces:
            if len(self.luces) > 1500:
                self.luces.clear()
            imagen = pygame.Surface((radio * 2 + 1, radio * 2 + 1))
            for r in range(radio, 0, -1):
                brillo = 0.45 * (1 - r / (radio + 1)) ** 2
                pygame.draw.circle(imagen, _atenuar(color, brillo), (radio, radio), r)
            if punto:
                pygame.draw.circle(imagen, color, (radio, radio), punto)
            self.luces[clave] = imagen
        return self.luces[clave]

    def brillar(self, x, y, color, radio, punto=0):
        imagen = self.luz(color, radio, punto)
        mitad = imagen.get_width() // 2
        self.pantalla.blit(imagen, (x - mitad, y - mitad), special_flags=SUMAR)

    def dibujar_estela(self, mundo, dt):
        """La luz que dejan al moverse: una capa que se apaga poco a poco."""
        if dt > 0:
            queda = int(255 * math.exp(-dt / ajustes.SEGUNDOS_DE_ESTELA))
            self.estela.fill((queda, queda, queda), special_flags=pygame.BLEND_RGB_MULT)
            # Multiplicar redondea y nunca llega a negro; restar lo termina
            self.espera_resta += dt
            if self.espera_resta >= 0.05:
                self.espera_resta = 0
                self.estela.fill((1, 1, 1), special_flags=pygame.BLEND_RGB_SUB)

            for organismo in mundo.organismos:
                color = self.color_membrana(organismo)
                fuerza = 0.4 + 0.6 * organismo.vida / ajustes.VIDA_MAXIMA
                color = _atenuar(color, fuerza)
                # Sale de la parte de atras, para no tapar el interior
                cola = organismo.posicion - pygame.Vector2(
                    math.cos(organismo.direccion), math.sin(organismo.direccion)
                ) * organismo.radio * 0.8
                self._dejar_luz(cola, color, int(organismo.radio * 1.5))
                self._dejar_luz(cola, _mezclar(color, (255, 255, 255), 0.25), 7, 2)
                # Chispas sueltas que quedan flotando detras
                if random.random() < 14 * dt:
                    angulo = organismo.direccion + math.pi + random.uniform(-0.9, 0.9)
                    chispa = organismo.posicion + pygame.Vector2(
                        math.cos(angulo), math.sin(angulo)) * organismo.radio
                    self._dejar_luz(chispa, _mezclar(color, (255, 255, 255), 0.4), 5, 1)

        self.pantalla.blit(self.estela, (0, 0), special_flags=SUMAR)

    def _dejar_luz(self, posicion, color, radio, punto=0):
        # MAX en vez de sumar: asi no se quema cuando la celula esta quieta
        imagen = self.luz(color, radio, punto)
        mitad = imagen.get_width() // 2
        self.estela.blit(imagen, (posicion.x - mitad, posicion.y - mitad),
                         special_flags=pygame.BLEND_RGB_MAX)

    def resplandecer(self):
        """Difumina la escena y la suma encima: todo lo claro irradia luz."""
        tamano = self.pantalla.get_size()
        chica = pygame.transform.smoothscale(
            self.pantalla, (tamano[0] // 5, tamano[1] // 5))
        minima = pygame.transform.smoothscale(
            chica, (tamano[0] // 15, tamano[1] // 15))
        chica.blit(pygame.transform.smoothscale(minima, chica.get_size()), (0, 0),
                   special_flags=SUMAR)
        fuerza = int(255 * ajustes.FUERZA_RESPLANDOR)
        chica.fill((fuerza, fuerza, fuerza), special_flags=pygame.BLEND_RGB_MULT)
        self.pantalla.blit(pygame.transform.smoothscale(chica, tamano), (0, 0),
                           special_flags=SUMAR)

    # --- Escena ---

    def dibujar_mundo(self, mundo, dt=0):
        if self.seleccionado not in mundo.organismos:
            self.seleccionado = None

        self.dibujar_fondo()
        self.dibujar_estela(mundo, dt)

        for planta in mundo.alimentos:
            self.dibujar_comida(planta)
        for organismo in mundo.organismos:
            self.dibujar_organismo(organismo)
        for organismo, tiempo in mundo.muertes:
            avance = tiempo / 1.5
            self.dibujar_organismo(organismo, 1 - avance, 1 + avance * 1.5)

        self.resplandecer()
        self.dibujar_sentidos(mundo)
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
        latido = 0.85 + 0.15 * math.sin(planta.edad * 2 + planta.semilla)
        self.brillar(x, y, _atenuar(ajustes.COLOR_BROTE, latido), int(planta.radio * 3))
        self.brillar(x, y, ajustes.COLOR_PLANTA, int(planta.radio * 1.2))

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

    def color_membrana(self, organismo):
        """Azul cuando esta satisfecha, violeta a medida que siente hambre."""
        color = _mezclar(ajustes.COLOR_MEMBRANA, ajustes.COLOR_HAMBRE,
                         (organismo.hambre - 0.35) / 0.5)
        return _mezclar(color, (255, 255, 255), organismo.miedo * 0.6)

    def dibujar_organismo(self, organismo, opacidad=1, escala=1):
        """Una celula de puntos: membrana, interior y nucleo.
        Se va apagando a medida que pierde vida."""
        x, y = organismo.posicion
        radio = organismo.radio * escala
        t = organismo.edad
        fuerza = opacidad * (0.4 + 0.6 * organismo.vida / ajustes.VIDA_MAXIMA)

        membrana = _atenuar(self.color_membrana(organismo), fuerza)
        self.brillar(x, y, _atenuar(membrana, 0.55), int(radio * 2.6))

        # Al dividirse la celula son dos circulos que se separan
        avance = organismo.division or 0
        separacion = 0
        if organismo.division is not None:
            separacion = organismo.separacion_al_dividirse(avance)
            radio = organismo.radio_al_dividirse(avance)

        self.dibujar_membrana(organismo, radio, separacion, membrana)
        self.dibujar_absorcion(organismo, fuerza)

        # El interior muestra la energia: mas puntos, mejor alimentada
        azar = random.Random(organismo.semilla)
        color = _atenuar(ajustes.COLOR_INTERIOR, fuerza)
        for i in range(4 + int(14 * organismo.energia / ajustes.ENERGIA_MAXIMA)):
            distancia = radio * 0.75 * math.sqrt(azar.random())
            angulo = azar.uniform(0, math.tau) + math.sin(t * 0.7 + distancia) * 0.6
            mitad = separacion if i % 2 else -separacion
            self._punto_celula(
                organismo,
                math.cos(angulo) * distancia, math.sin(angulo) * distancia + mitad,
                color, 5, 1,
            )

        blanco = _atenuar(ajustes.COLOR_NUCLEO, fuerza)
        for mitad in {separacion, -separacion}:
            self._punto_celula(organismo, radio * 0.25, mitad, blanco, 10, 2)

    def dibujar_membrana(self, organismo, radio, separacion, color):
        t = organismo.edad
        cantidad = 36
        angulos = [i / cantidad * math.tau for i in range(cantidad)]
        bordes = []
        for angulo in angulos:
            onda = (
                math.sin(angulo * 3 + t * 2.2 + organismo.fase)
                + math.sin(angulo * 2 - t * 1.5)
            ) * 0.05
            if separacion:
                borde = max(
                    _borde_del_circulo(angulo, separacion, math.pi / 2, radio),
                    _borde_del_circulo(angulo, separacion, -math.pi / 2, radio),
                )
                bordes.append(borde * (1 + onda * 0.5))
            else:
                bordes.append(radio * (1 + onda))

        absorcion = organismo.absorcion
        if absorcion:
            # La membrana se estira hasta rodear la planta y luego se recoge
            distancia = absorcion.desplazamiento.length()
            hacia = math.atan2(absorcion.desplazamiento.y, absorcion.desplazamiento.x)
            hacia -= organismo.direccion
            abrazo = min(1, absorcion.avance * 5)
            radio_planta = absorcion.radio * (1 - 0.5 * absorcion.avance) + 5
            for i, angulo in enumerate(angulos):
                borde = _borde_del_circulo(angulo, distancia, hacia, radio_planta)
                bordes[i] += max(0, borde - bordes[i]) * abrazo
            for _ in range(2):
                bordes = [
                    (bordes[i - 1] + 2 * bordes[i] + bordes[(i + 1) % cantidad]) / 4
                    for i in range(cantidad)
                ]

        for angulo, borde in zip(angulos, bordes):
            self._punto_celula(
                organismo, math.cos(angulo) * borde, math.sin(angulo) * borde, color, 6, 1)

    def dibujar_absorcion(self, organismo, fuerza):
        """Los puntos de la planta se reparten por la celula y toman su color."""
        absorcion = organismo.absorcion
        if not absorcion:
            return
        avance = absorcion.avance
        planta = absorcion.planta
        centro = organismo.posicion + absorcion.desplazamiento
        queda = min(1, (1 - avance) * 2.5) * fuerza

        self.brillar(centro.x, centro.y, _atenuar(ajustes.COLOR_PLANTA, queda),
                     int(absorcion.radio * 2 + organismo.radio * avance))

        cantidad = 4 + int(17 * planta.valor_energetico / planta.valor_maximo)
        extension = absorcion.radio + (organismo.radio * 0.8 - absorcion.radio) * avance
        color = _mezclar(ajustes.COLOR_PLANTA, ajustes.COLOR_MEMBRANA, avance * 1.2 - 0.2)
        for i in range(cantidad):
            distancia = extension * math.sqrt(i / cantidad)
            angulo = planta.semilla + i * 2.39996 + avance * 3
            self.brillar(
                centro.x + math.cos(angulo) * distancia,
                centro.y + math.sin(angulo) * distancia,
                _atenuar(color, queda), 5, 1,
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
            f"Criaturas: {len(mundo.organismos)}    Plantas: {len(mundo.alimentos)}    "
            f"Nacidas: {mundo.nacimientos}    Muertas: {mundo.fallecidas}", 12, 12)
        self.escribir(
            "Clic: ver una criatura    S: sentidos    Espacio: pausa    R: reiniciar",
            12, mundo.alto - 24, _atenuar(ajustes.COLOR_TEXTO, 0.6))

        organismo = self.seleccionado
        if organismo:
            # Oscurece el fondo del panel para que se lea sobre el brillo
            self.pantalla.fill((90, 90, 90), (4, 34, 262, 128),
                               special_flags=pygame.BLEND_RGB_MULT)
            self.dibujar_barra("Vida", organismo.vida / ajustes.VIDA_MAXIMA,
                               ajustes.COLOR_PELIGRO, 40)
            self.dibujar_barra("Energía", organismo.energia / ajustes.ENERGIA_MAXIMA,
                               ajustes.COLOR_PLANTA, 60)
            self.dibujar_barra("Hambre", organismo.hambre, ajustes.COLOR_HAMBRE, 80)
            self.dibujar_barra("Miedo", organismo.miedo, ajustes.COLOR_NUCLEO, 100)
            self.escribir(f"Olfato: {organismo.rango_olfato:.0f}    "
                          f"Vista: {organismo.rango_visual:.0f}    "
                          f"Generación: {organismo.generacion}", 12, 122)
            self.escribir(f"Estado: {organismo.estado}", 12, 142)

    def dibujar_barra(self, nombre, fraccion, color, y):
        self.escribir(nombre, 12, y)
        pygame.draw.rect(self.pantalla, _atenuar(color, 0.25), (72, y + 3, 100, 7))
        pygame.draw.rect(self.pantalla, color, (72, y + 3, 100 * fraccion, 7))
