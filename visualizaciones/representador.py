import math
import random

import pygame

from configuracion import ajustes
from configuracion.especies import DEPREDADORES, PLANTAS, PRESAS
from visualizaciones import leviatan
from visualizaciones.camara import Camara
from visualizaciones.efectos import Estelas, Particulas, Polvo
from visualizaciones.entorno import NOMBRES, Entorno
from visualizaciones.formas import CUADROS, Formas, color_de, color_de_raza
from visualizaciones.graficas import Graficas
from visualizaciones.guia import Guia
from visualizaciones.interfaz import PODERES, Panel
from visualizaciones.luz import SUMAR, Luz, atenuar, color_de_tono, mezclar

BLANCO = (255, 255, 255)


class Representador:
    def __init__(self, pantalla):
        self.pantalla = pantalla
        self.fuente = pygame.font.Font(None, 20)
        self.fuente_grande = pygame.font.Font(None, 40)
        self.textos = {}            # palabras ya dibujadas
        self.entorno = Entorno()
        self.panel = Panel()
        self.graficas = Graficas()
        self.guia = Guia()
        self.mensaje = ""           # avisos de guardar y abrir
        self.tiempo_mensaje = 0
        self.luz = Luz(pantalla)
        self.formas = Formas()
        self.capa_sentidos = pygame.Surface(pantalla.get_size())
        self.camara = Camara(ajustes.ANCHO_MUNDO, ajustes.ALTO_MUNDO, pantalla.get_size())
        self.ver_sentidos = False
        self.limpiar()

    def limpiar(self):
        self.seleccionado = None
        self.siguiendo = False
        self.estelas = Estelas(self.pantalla.get_size())
        self.particulas = Particulas()
        self.polvo = Polvo()

    def cambiar_pantalla(self, pantalla):
        self.pantalla = pantalla
        self.luz.cambiar_pantalla(pantalla)
        self.capa_sentidos = pygame.Surface(pantalla.get_size())
        self.camara.cambiar_tamano(pantalla.get_size())
        self.estelas = Estelas(pantalla.get_size())

    def seleccionar(self, organismo):
        self.seleccionado = organismo
        self.siguiendo = organismo is not None

    # --- Escena ---

    def dibujar_mundo(self, mundo, dt=0, pausado=False):
        if self.seleccionado and not self.seleccionado.disponible:
            self.seleccionar(None)
        camara = self.camara
        if self.siguiendo:
            camara.seguir(self.seleccionado.posicion, dt)

        visibles = self.los_visibles(mundo.organismos + mundo.depredadores)
        luminarias = self.los_visibles(mundo.luminarias)
        self.estelas.acomodar(camara)
        if dt > 0:
            self.animar(mundo, visibles, luminarias, dt)

        ambiente = mundo.ambiente
        fondo = mezclar(ajustes.COLOR_FONDO, ajustes.COLOR_DIA, ambiente.luz)
        # Cada estacion tine apenas el agua
        self.color_plantas = ambiente.color_de_plantas()
        self.colores_de_planta = {      # cada tipo conserva su color
            tipo: tuple(int(c) for c in mezclar(planta.color, self.color_plantas, 0.25))
            for tipo, planta in PLANTAS.items()}
        fondo = mezclar(fondo, self.color_plantas, 0.01 + 0.01 * ambiente.luz)
        self.pantalla.fill([int(canal) for canal in fondo])
        self.dibujar_borde()
        self.polvo.dibujar(self.luz, camara, ambiente, dt)
        self.entorno.dibujar_nidos(mundo, self.pantalla, self.luz, camara)
        self.dibujar_lazos(visibles)
        self.dibujar_plantas(mundo)
        self.entorno.dibujar_huevos(mundo, self.pantalla, self.luz, camara)
        for organismo in visibles:
            self.dibujar_organismo(organismo)
        for luminaria in luminarias:
            self.dibujar_luminaria(luminaria)
        self.luz.volcar()
        for gigante in mundo.gigantes:
            if camara.ve(gigante.posicion, 900 * camara.zoom + 100):
                leviatan.dibujar(gigante, self.pantalla, self.luz, camara, ambiente.tiempo)
                if gigante.absorcion:
                    self.dibujar_absorcion(
                        gigante, *camara.a_pantalla(*gigante.posicion), camara.zoom)
        self.entorno.dibujar_remolinos(mundo, self.pantalla, self.luz, camara)
        self.entorno.dibujar_eventos(mundo, self.pantalla, self.luz, camara)
        self.particulas.dibujar(self.luz, camara)

        # De noche el neon resalta mas
        self.luz.resplandecer(
            ajustes.FUERZA_RESPLANDOR * (1.35 - 0.5 * ambiente.luz), self.estelas.capa,
            self.entorno.manchas(mundo, camara))
        self.dibujar_sentidos(mundo, visibles)
        self.dibujar_nombres(mundo)
        self.dibujar_textos(mundo, pausado)

    def los_visibles(self, objetos, margen=50):
        ox, oy = self.camara.origen()
        margen /= self.camara.zoom
        izquierda, arriba = ox - margen, oy - margen
        derecha = ox + self.camara.tamano[0] / self.camara.zoom + margen
        abajo = oy + self.camara.tamano[1] / self.camara.zoom + margen
        return [
            objeto for objeto in objetos
            if izquierda < objeto.posicion.x < derecha and arriba < objeto.posicion.y < abajo
        ]

    def animar(self, mundo, visibles, luminarias, dt):
        self.estelas.actualizar(visibles + luminarias, self.camara, dt)
        self.particulas.actualizar(mundo.ambiente, dt)
        for organismo in visibles:
            # Con miedo, hambre o prisa la figura gira mas rapido
            ritmo = 0.35 + 0.35 * organismo.impulso + 0.8 * organismo.miedo
            organismo.animacion = (organismo.animacion + ritmo * dt) % 1
        for _ in range(min(6, len(visibles) // 12)):
            organismo = random.choice(visibles)
            self.particulas.soltar(organismo.posicion, color_de(organismo), 1, 12, 1,
                                   organismo.radio * 0.8)

        for gigante in mundo.gigantes:
            # Va soltando brasas desde las aletas y la cola
            if random.random() < 20 * dt:
                self.particulas.soltar(random.choice(gigante.cuerpo),
                                       random.choice((ajustes.COLOR_GIGANTE, (255, 70, 110))),
                                       1, 25, 1.6, gigante.radio * 0.8)

        for suceso in mundo.sucesos:
            organismo = suceso.origen
            if not self.camara.ve(organismo.posicion, 200):
                continue
            if suceso.tipo in ("trueno", "impacto"):
                fuerte = suceso.tipo == "impacto"
                self.particulas.soltar(
                    organismo.posicion, (255, 150, 60) if fuerte else (170, 180, 255),
                    90 if fuerte else 14, 260 if fuerte else 90, 1.8 if fuerte else 0.8, 6)
                continue
            color = color_de(organismo)
            if suceso.tipo == "coraza":     # saltan pedazos de la coraza
                self.particulas.soltar(organismo.posicion, BLANCO, 14, 190, 1.2, organismo.radio)
                self.particulas.soltar(organismo.posicion, color, 26, 150, 1.8, organismo.radio)
            elif suceso.tipo == "morir":
                # El cuerpo se deshace en particulas
                if organismo.especie == "superdepredador":
                    for i, segmento in enumerate(organismo.cuerpo):
                        self.particulas.soltar(segmento, color, 9, 45, 5, organismo.grosor(i))
                color = self.color_propio(organismo)
                self.particulas.soltar(organismo.posicion, color, 18, 16, 3.5, organismo.radio)
            elif suceso.tipo == "dividir":
                self.particulas.soltar(organismo.posicion, color, 8, 50, 1, 6)
            elif suceso.tipo == "cazar" and organismo.absorcion:
                presa = organismo.absorcion.alimento
                self.particulas.soltar(
                    presa.posicion, self.color_propio(presa), 18, 80, 1.3, 6)

    @staticmethod
    def color_propio(ser):
        """El que tendria sano, sin hambre ni miedo."""
        if ser.especie == "criatura":
            return color_de_tono(round(ser.tono * 48) / 48)
        return (color_de_raza(ser.raza) if ser.especie == "depredador"
                else ajustes.COLOR_GIGANTE)

    def dibujar_borde(self):
        """El limite del mundo, por si la ventana muestra mas alla."""
        x, y = self.camara.a_pantalla(0, 0)
        zoom = self.camara.zoom
        pygame.draw.rect(self.pantalla, (0, 45, 60), (
            x, y, self.camara.ancho_mundo * zoom, self.camara.alto_mundo * zoom), 1)

    def dibujar_plantas(self, mundo):
        ox, oy = self.camara.origen()
        z = self.camara.zoom
        for abono in self.los_visibles(mundo.abonos):
            avance = 1 - abono.espera / ajustes.SEGUNDOS_PARA_ABONAR
            self.luz.brillar((abono.posicion.x - ox) * z, (abono.posicion.y - oy) * z,
                             atenuar(ajustes.COLOR_BROTE, 0.2 + 0.4 * avance),
                             int((12 + 20 * avance) * z))
        for planta in self.los_visibles(mundo.alimentos, 20):
            if planta.disponible:
                self.dibujar_planta(planta, (planta.posicion.x - ox) * z,
                                    (planta.posicion.y - oy) * z, planta.radio * z)

    def dibujar_planta(self, planta, x, y, radio, fuerza=1):
        madurez = round(planta.valor_energetico / planta.valor_maximo * 5)
        color = self.colores_de_planta[planta.tipo]
        if fuerza < 1:
            color = atenuar(color, max(1, round(fuerza * 4)) / 4)
        self.luz.poner(self.formas.imagen(
            planta.tipo, planta.semilla % 5, madurez, radio, color), x, y)

    def dibujar_lazos(self, visibles):
        """Hilos de luz entre los que nadan en grupo: forman constelaciones."""
        ox, oy = self.camara.origen()
        z = self.camara.zoom
        ancho = 1 if z < 1 else 2
        for organismo in visibles:
            otro = organismo.pariente
            if otro and otro.disponible:
                pygame.draw.line(
                    self.pantalla, atenuar(color_de(organismo), 0.35),
                    ((organismo.posicion.x - ox) * z, (organismo.posicion.y - oy) * z),
                    ((otro.posicion.x - ox) * z, (otro.posicion.y - oy) * z), ancho)

    def dibujar_organismo(self, organismo):
        ox, oy = self.camara.origen()
        z = self.camara.zoom
        x = (organismo.posicion.x - ox) * z
        y = (organismo.posicion.y - oy) * z
        # Late al nadar y se hincha al comer
        radio = organismo.radio * z * (
            1 + 0.1 * math.sin(organismo.nado) + 0.35 * organismo.pulso)
        color = color_de(organismo)
        cuadro = int(organismo.animacion * CUADROS) % CUADROS

        if organismo.division is None:
            self.luz.poner(self.formas.imagen(
                organismo.forma, organismo.simetria, cuadro, radio, color), x, y)
        else:
            # Se desdobla: dos figuras iguales que se separan girando al reves
            avance = organismo.division
            radio *= 1 - 0.3 * avance
            angulo = organismo.direccion + math.pi / 2
            dx = math.cos(angulo) * organismo.radio * 0.9 * avance * z
            dy = math.sin(angulo) * organismo.radio * 0.9 * avance * z
            for lado, paso in ((1, cuadro), (-1, (CUADROS - cuadro) % CUADROS)):
                self.luz.poner(self.formas.imagen(
                    organismo.forma, organismo.simetria, paso, radio, color),
                    x + dx * lado, y + dy * lado)

        if organismo.absorcion:
            self.dibujar_absorcion(organismo, x, y, z)
        if organismo.alerta > 0:
            self.dibujar_alerta(organismo, x, y, z)

    def dibujar_luminaria(self, luminaria):
        """Una chispa con cuatro puntas, unida por un hilo a su anfitriona."""
        x, y = self.camara.a_pantalla(*luminaria.posicion)
        z = self.camara.zoom
        color = color_de(luminaria)
        latido = 1 + 0.25 * math.sin(luminaria.edad * 5 + luminaria.fase)
        if luminaria.anfitriona:
            pygame.draw.line(self.pantalla, atenuar(color, 0.4), (x, y),
                             self.camara.a_pantalla(*luminaria.anfitriona.posicion))
        largo = 7 * z * latido
        if largo > 2:
            pygame.draw.line(self.pantalla, color, (x - largo, y), (x + largo, y))
            pygame.draw.line(self.pantalla, color, (x, y - largo), (x, y + largo))
        self.luz.brillar(x, y, color, max(3, int(15 * z * latido)), max(1, round(2 * z)))

    def dibujar_absorcion(self, organismo, x, y, z):
        """El alimento se desliza al centro mientras se deshace."""
        absorcion = organismo.absorcion
        queda = 1 - absorcion.avance
        alimento = absorcion.alimento
        x += absorcion.desplazamiento.x * z
        y += absorcion.desplazamiento.y * z
        if alimento.especie == "planta":
            self.dibujar_planta(alimento, x, y, absorcion.radio * z * (0.4 + 0.6 * queda), queda)
        else:
            color = atenuar(self.color_propio(alimento),
                            max(1, round(queda * 4)) / 4)
            cuadro = int(absorcion.avance * 60) % CUADROS
            self.luz.poner(self.formas.imagen(
                alimento.forma, alimento.simetria, cuadro,
                absorcion.radio * z * (0.3 + 0.7 * queda), color), x, y)

    def dibujar_alerta(self, organismo, x, y, z):
        """Destello con el que una criatura avisa que hay peligro."""
        self.luz.brillar(x, y, atenuar(BLANCO, organismo.alerta * 0.6),
                         int(organismo.radio * 3 * z))
        radio = (organismo.radio + (1 - organismo.alerta) * 45) * z
        pygame.draw.circle(self.pantalla, atenuar(BLANCO, organismo.alerta * 0.5),
                           (x, y), radio, 1)

    # --- Sentidos ---

    def dibujar_sentidos(self, mundo, visibles):
        """Circulo = olfato. Cono = vista. Lineas = lo que esta detectando."""
        if self.seleccionado:
            elegidos = [self.seleccionado]
        elif self.ver_sentidos:
            # Con cientos seria una mancha: muestra los mas cercanos al centro
            centro = pygame.Vector2(self.camara.x, self.camara.y)
            elegidos = sorted(
                visibles, key=lambda o: centro.distance_squared_to(o.posicion))[:25]
        else:
            return

        capa = self.capa_sentidos
        capa.fill((0, 0, 0))
        zoom = self.camara.zoom
        for organismo in elegidos:
            fuerza = 1 if organismo is self.seleccionado else 0.5
            centro = pygame.Vector2(self.camara.a_pantalla(*organismo.posicion))
            vista = organismo.rango_visual * organismo.alcance_visual(mundo) * zoom
            apertura = organismo.angulo_visual
            cono = [centro]
            for i in range(17):
                angulo = organismo.direccion - apertura / 2 + apertura * i / 16
                cono.append(centro + pygame.Vector2(math.cos(angulo), math.sin(angulo)) * vista)
            if organismo.especie != "superdepredador":     # taparia todo
                pygame.draw.polygon(capa, atenuar(ajustes.COLOR_VISTA, 0.13 * fuerza), cono)
            pygame.draw.aalines(capa, atenuar(ajustes.COLOR_VISTA, 0.4 * fuerza), True, cono)

            for i in range(48):
                angulo = i / 48 * math.tau
                punto = centro + pygame.Vector2(
                    math.cos(angulo), math.sin(angulo)) * organismo.rango_olfato * zoom
                pygame.draw.circle(capa, atenuar(ajustes.COLOR_PELIGRO, 0.8 * fuerza), punto, 1)

            if organismo is self.seleccionado:
                for lista, color in ((organismo.olidos, ajustes.COLOR_PELIGRO),
                                     (organismo.vistos, ajustes.COLOR_VISTA)):
                    for objeto in lista:
                        if objeto.disponible:
                            pygame.draw.aaline(capa, atenuar(color, 0.6), centro,
                                               self.camara.a_pantalla(*objeto.posicion))
        self.pantalla.blit(capa, (0, 0), special_flags=SUMAR)

    # --- Textos ---

    def escribir(self, texto, x, y, color=ajustes.COLOR_TEXTO, centro=False, derecha=False,
                 grande=False):
        clave = texto, color, grande
        imagen = self.textos.get(clave)
        if imagen is None:
            if len(self.textos) > 400:
                self.textos.clear()
            fuente = self.fuente_grande if grande else self.fuente
            imagen = self.textos[clave] = fuente.render(texto, True, color)
        if centro:
            x -= imagen.get_width() / 2
        elif derecha:
            x -= imagen.get_width()
        self.pantalla.blit(imagen, (x, y))

    def avisar(self, texto):
        self.mensaje = texto
        self.tiempo_mensaje = 180       # cuadros

    def dibujar_nombres(self, mundo):
        for zona in mundo.zonas.lista:
            x, y = self.camara.a_pantalla(
                zona.posicion.x, zona.posicion.y - zona.radio * 0.86)
            if -100 < x < self.camara.tamano[0] + 100 and 30 < y < self.camara.tamano[1]:
                self.escribir(NOMBRES[zona.tipo], x, y, (120, 145, 150), centro=True)

    def dibujar_textos(self, mundo, pausado=False):
        ancho, alto = self.pantalla.get_size()
        razas = mundo.contar_razas()
        # Franjas oscuras para que se lea sobre el brillo
        for y in (0, alto - 32):
            self.pantalla.fill((95, 95, 95), (0, y, ancho, 32),
                               special_flags=pygame.BLEND_RGB_MULT)
        x = 12
        for texto in (
                f"Seres vivos: {mundo.seres_vivos()} / {ajustes.SERES_MAXIMOS}",
                f"Errantes: {razas['errante']}", f"Versátiles: {razas['versatil']}",
                f"Devotas: {razas['devota']}", f"Colosos: {razas['coloso']}",
                f"Centellas: {razas['centella']}", f"Superdepredadores: {len(mundo.gigantes)}",
                f"Plantas: {len(mundo.alimentos)}"):
            self.escribir(texto, x, 9)
            x += self.fuente.size(texto)[0] + 20
        self.dibujar_reloj(mundo)
        self.escribir(
            "Rueda: zoom    Arrastrar: mover    0: ver todo    Clic: seguir    "
            "B: ver gigante    H: guía    P: panel    G: gráficas    S: sentidos    "
            "M: sonido    F5: guardar    F9: abrir", 12, alto - 22)

        eventos = mundo.eventos
        if eventos.tiempo_aviso > 0:
            fuerza = min(1, eventos.tiempo_aviso)
            claro = tuple(int(c * round(fuerza * 8) / 8) for c in (255, 235, 190))
            self.escribir(eventos.aviso, ancho / 2, 52, claro, centro=True, grande=True)
        if self.tiempo_mensaje > 0:
            self.tiempo_mensaje -= 1
            self.escribir(self.mensaje, ancho / 2, alto - 60, BLANCO, centro=True)
        elif pausado:
            self.escribir("En pausa", ancho / 2, alto - 60, BLANCO, centro=True)

        if self.seleccionado:
            self.dibujar_ficha(mundo, self.seleccionado)
        self.graficas.dibujar(self.pantalla, mundo, self.escribir, self.seleccionado)
        activas = {"graficas"} if self.graficas.abiertas else set()
        if pausado:
            activas.add("pausa")
        self.panel.dibujar(self.pantalla, self.escribir, activas)
        self.guia.dibujar(self.pantalla, self.formas, self.escribir, self.luz)
        self.dibujar_puntero()

    def dibujar_puntero(self):
        """Con un poder elegido, un anillo muestra donde se usara."""
        raton = pygame.mouse.get_pos()
        if self.panel.herramienta == "mirar" or self.panel.contiene(raton):
            return
        color = next(c for n, _, c in PODERES if n == self.panel.herramienta)
        radio = {"remolino": 210, "lluvia": 330, "tormenta": 340, "plaga": 90,
                 "meteorito": 125}.get(self.panel.herramienta, 40) * self.camara.zoom
        pygame.draw.circle(self.pantalla, color, raton, radio, 1)
        pygame.draw.circle(self.pantalla, color, raton, 3)

    def dibujar_ficha(self, mundo, ser):
        """Lo que siente y lo que heredo el ser vivo elegido."""
        self.pantalla.fill((48, 48, 52), (4, 36, 300, 176),
                           special_flags=pygame.BLEND_RGB_MULT)
        self.escribir(f"{ser.tipo.nombre} de la generación {ser.generacion}", 12, 42, BLANCO)
        self.dibujar_barra("Vida", ser.vida / ajustes.VIDA_MAXIMA, ajustes.COLOR_PELIGRO, 62)
        self.dibujar_barra("Energía", ser.energia / ajustes.ENERGIA_MAXIMA,
                           ajustes.COLOR_PLANTA, 80)
        if ser.especie == "criatura":
            self.dibujar_barra("Miedo", ser.miedo, BLANCO, 98)
        else:
            self.dibujar_barra("Aliento", ser.aliento, ajustes.COLOR_VISTA, 98)
        self.escribir(f"Olfato: {ser.rango_olfato:.0f}    Vista: {ser.rango_visual:.0f}", 12, 118)
        if ser.especie == "superdepredador":
            self.escribir(f"Depredadores devorados: {ser.tragados}", 12, 136)
            faltan = max(0, ajustes.COMIDAS_PARA_UN_HUEVO - ser.comidas)
            self.escribir(f"Comidas para poner un huevo: {faltan}", 12, 154)
        else:
            self.escribir(f"Resiste veneno: {ser.resistencia_toxica:.0%}    "
                          f"calor: {ser.resistencia_calor:.0%}", 12, 136)
            lazos = [texto for texto, tiene in (
                ("enferma", ser.infeccion > 0), ("con nido", ser.nido),
                ("con luminaria", ser.simbionte)) if tiene]
            if ser.raza in PRESAS:
                come = ", ".join(PLANTAS[tipo].nombre.lower() for tipo in ser.tipo.dieta)
                self.escribir("Come: " + ("todas las plantas" if len(ser.tipo.dieta) ==
                                          len(PLANTAS) else come), 12, 154)
            else:
                self.escribir(DEPREDADORES[ser.raza].descripcion, 12, 154)
            if lazos:
                self.escribir(", ".join(lazos), 296, 42, ajustes.COLOR_LUMINARIA, derecha=True)
        self.escribir(f"Estado: {ser.estado}", 12, 172)
        self.escribir(f"Edad: {ser.edad:.0f} s", 12, 190)

    def dibujar_reloj(self, mundo):
        """Un sol que se apaga y se vuelve luna, y la estacion del ano."""
        x, y = self.pantalla.get_width() - 22, 16
        claridad = mundo.ambiente.luz
        color = mezclar((120, 140, 255), (255, 200, 60), claridad)
        self.luz.brillar(x, y, color, 20)
        self.luz.volcar()
        pygame.draw.circle(self.pantalla, color, (x, y), 7)
        if claridad < 0.5:
            pygame.draw.circle(self.pantalla, (8, 10, 25), (x + 4, y - 2), 6)
        self.escribir(mundo.ambiente.estacion, x - 24, 9, self.color_plantas, derecha=True)

    def dibujar_barra(self, nombre, fraccion, color, y):
        self.escribir(nombre, 12, y)
        pygame.draw.rect(self.pantalla, atenuar(color, 0.25), (72, y + 3, 100, 7))
        pygame.draw.rect(self.pantalla, color, (72, y + 3, 100 * fraccion, 7))
