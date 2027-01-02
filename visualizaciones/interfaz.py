"""El panel de control: deslizadores, poderes y botones."""

import pygame

from configuracion import ajustes
from configuracion.especies import DEPREDADORES, PLANTAS, PRESAS
from visualizaciones.luz import atenuar

CIAN = (0, 220, 255)
ANCHO = 214


class Deslizador:
    def __init__(self, nombre, ajuste, minimo, maximo, formato, dueno=ajustes):
        self.dueno = dueno          # donde vive el valor que cambia
        self.nombre, self.ajuste = nombre, ajuste
        self.minimo, self.maximo = minimo, maximo
        self.formato = formato
        self.zona = pygame.Rect(0, 0, 1, 1)

    @property
    def valor(self):
        return getattr(self.dueno, self.ajuste)

    def poner(self, valor):
        """Cambia el ajuste, siempre dentro de sus limites."""
        valor = max(self.minimo, min(self.maximo, valor))
        if isinstance(self.valor, int) and self.maximo > 10:
            valor = round(valor)
        setattr(self.dueno, self.ajuste, valor)

    def arrastrar(self, x):
        avance = (x - self.zona.x - 8) / (self.zona.width - 16)
        self.poner(self.minimo + avance * (self.maximo - self.minimo))

    def dibujar(self, pantalla, escribir, agarrado=False):
        zona = self.zona
        escribir(self.nombre, zona.x + 2, zona.y)
        if self.formato:
            escribir(self.formato.format(self.valor), zona.right - 2, zona.y,
                     (225, 240, 245), derecha=True)
        avance = (self.valor - self.minimo) / (self.maximo - self.minimo)
        inicio, y, largo = zona.x + 8, zona.y + 24, zona.width - 16
        pygame.draw.line(pantalla, (0, 60, 75), (inicio, y), (inicio + largo, y), 3)
        pygame.draw.line(pantalla, CIAN, (inicio, y), (inicio + largo * avance, y), 3)
        encima = agarrado or zona.collidepoint(pygame.mouse.get_pos())
        pygame.draw.circle(pantalla, (0, 90, 110), (inicio + largo * avance, y), 9)
        pygame.draw.circle(pantalla, (255, 255, 255) if encima else CIAN,
                           (inicio + largo * avance, y), 6)


DESLIZADORES = [
    Deslizador("Comida", "PLANTAS_POR_SEGUNDO", 0, 120, "{:.0f} por segundo"),
    Deslizador("Velocidad", "VELOCIDAD_DEL_TIEMPO", 0, 3, "x{:.1f}"),
    Deslizador("Límite de seres", "SERES_MAXIMOS", 100, 1000, "{:.0f}"),
    Deslizador("Duración del día", "SEGUNDOS_POR_DIA", 20, 300, "{:.0f} s"),
    Deslizador("Mutación", "MUTACION", 0, 0.4, "{:.0%}"),
]

# (herramienta, texto, color). La primera es la normal: seleccionar y arrastrar
PODERES = [
    ("mirar", "Mirar", CIAN),
    ("plantas", "Plantas", ajustes.COLOR_PLANTA),
    ("criaturas", "Criaturas", (90, 150, 255)),
    ("depredador", "Depredador", ajustes.COLOR_DEPREDADOR),
    ("gigante", "Gigante", ajustes.COLOR_GIGANTE),
    ("remolino", "Remolino", (60, 200, 255)),
    ("lluvia", "Lluvia", (90, 255, 170)),
    ("tormenta", "Tormenta", (130, 140, 255)),
    ("plaga", "Plaga", ajustes.COLOR_PLAGA),
    ("meteorito", "Meteorito", (255, 110, 50)),
    ("cristal", "Muro", (110, 170, 255)),
    ("disenada", "Mi criatura", (255, 120, 240)),
]

# Al volver a pulsar estos poderes se elige el tipo: None es una mezcla
VARIANTES = {
    "plantas": [(None, "Plantas")] + [(k, p.nombre) for k, p in PLANTAS.items()],
    "criaturas": [(None, "Criaturas")] + [(k, r.nombre) for k, r in PRESAS.items()],
    "depredador": [(k, r.nombre) for k, r in DEPREDADORES.items()],
}

ACCIONES = [
    ("guardar", "Guardar"), ("abrir", "Abrir"),
    ("graficas", "Gráficas"), ("seguir", "Ver gigante"),
    ("arbol", "Especies"), ("editor", "Editor"),
    ("controlar", "Controlar"), ("retos", "Retos"),
    ("pausa", "Pausa"), ("guia", "Guía"), ("reiniciar", "Reiniciar"),
]


class Panel:
    def __init__(self):
        self.abierto = True
        self.herramienta = "mirar"
        self.elegidas = dict.fromkeys(VARIANTES, 0)
        self.agarrado = None        # deslizador que se esta moviendo
        self.zona = pygame.Rect(0, 0, 0, 0)
        self.botones = []           # (zona, clase, nombre)

    def acomodar(self, tamano):
        """Reparte los controles segun el tamano de la ventana."""
        x = tamano[0] - ANCHO - 6
        y = 40
        self.botones = []
        if not self.abierto:
            self.zona = pygame.Rect(0, 0, 0, 0)
            return
        ancho = ANCHO - 20
        y += 6
        for deslizador in DESLIZADORES:
            deslizador.zona = pygame.Rect(x + 10, y, ancho, 34)
            y += 36
        self.titulo_poderes = x + 12, y + 4
        y += 22
        for grupo, clase in ((PODERES, "poder"), (ACCIONES, "accion")):
            for i, opcion in enumerate(grupo):
                zona = pygame.Rect(x + 10 + i % 2 * (ancho // 2 + 2), y + i // 2 * 27,
                                   ancho // 2 - 2, 23)
                self.botones.append((zona, clase, opcion[0]))
            y += (len(grupo) + 1) // 2 * 27 + 8
        self.zona = pygame.Rect(x, 40, ANCHO, y - 40)

    @property
    def variante(self):
        """El tipo elegido para el poder actual, o None si es una mezcla."""
        if self.herramienta not in VARIANTES:
            return None
        return VARIANTES[self.herramienta][self.elegidas[self.herramienta]][0]

    def elegir(self, nombre):
        """Elegir de nuevo el mismo poder pasa a su siguiente tipo."""
        if nombre == self.herramienta and nombre in VARIANTES:
            self.elegidas[nombre] = (self.elegidas[nombre] + 1) % len(VARIANTES[nombre])
        self.herramienta = nombre

    def contiene(self, punto):
        return self.abierto and self.zona.collidepoint(punto)

    def pulsar(self, punto):
        """Devuelve la accion pedida, si se pulso un boton de accion."""
        for deslizador in DESLIZADORES:
            if deslizador.zona.collidepoint(punto):
                self.agarrado = deslizador
                deslizador.arrastrar(punto[0])
                return None
        for zona, clase, nombre in self.botones:
            if zona.collidepoint(punto):
                if clase == "accion":
                    return nombre
                self.elegir(nombre)
        return None

    def dibujar(self, pantalla, escribir, activas):
        self.acomodar(pantalla.get_size())
        if not self.abierto:
            return
        pantalla.fill((48, 48, 52), self.zona, special_flags=pygame.BLEND_RGB_MULT)
        pygame.draw.rect(pantalla, (0, 70, 90), self.zona, 1, 6)
        raton = pygame.mouse.get_pos()
        for d in DESLIZADORES:
            d.dibujar(pantalla, escribir, d is self.agarrado)

        escribir("Poderes (clic en el mundo)", *self.titulo_poderes)
        datos = {nombre: (texto, color) for nombre, texto, color in PODERES}
        datos.update({nombre: (texto, CIAN) for nombre, texto in ACCIONES})
        for zona, clase, nombre in self.botones:
            texto, color = datos[nombre]
            if nombre in VARIANTES:
                texto = VARIANTES[nombre][self.elegidas[nombre]][1]
            elegido = (nombre == self.herramienta if clase == "poder" else nombre in activas)
            fuerza = 0.45 if elegido else 0.2 if zona.collidepoint(raton) else 0.09
            pygame.draw.rect(pantalla, atenuar(color, fuerza), zona, 0, 5)
            pygame.draw.rect(pantalla, atenuar(color, 1 if elegido else 0.5), zona, 1, 5)
            escribir(texto, zona.centerx, zona.y + 5,
                     (255, 255, 255) if elegido else (190, 210, 218), centro=True)
