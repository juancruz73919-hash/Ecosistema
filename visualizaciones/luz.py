"""Herramientas para pintar con luz neon."""

import colorsys

import pygame

SUMAR = pygame.BLEND_RGB_ADD


def atenuar(color, fuerza):
    fuerza = 0 if fuerza < 0 else 1 if fuerza > 1 else fuerza
    rojo, verde, azul = color
    return int(rojo * fuerza), int(verde * fuerza), int(azul * fuerza)


def mezclar(color, otro, cuanto):
    cuanto = 0 if cuanto < 0 else 1 if cuanto > 1 else cuanto
    r1, v1, a1 = color
    r2, v2, a2 = otro
    return r1 + (r2 - r1) * cuanto, v1 + (v2 - v1) * cuanto, a1 + (a2 - a1) * cuanto


def color_de_tono(tono, saturacion=1):
    return tuple(int(c * 255) for c in colorsys.hsv_to_rgb(tono, saturacion, 1))


class Luz:
    def __init__(self, pantalla):
        self.pantalla = pantalla
        self.imagenes = {}
        self.pendientes = []
        self.atajos = {}        # lo ya buscado en este cuadro

    def imagen(self, color, radio, punto):
        """Un resplandor con un punto solido en el centro.
        Se guarda para no calcularlo en cada cuadro."""
        # Agrupar colores y tamanos parecidos evita guardar miles de imagenes
        color = tuple(min(255, int(canal + 8) // 16 * 16) for canal in color)
        if radio > 12:
            radio = radio // 4 * 4
        clave = (color, radio, punto)
        if clave not in self.imagenes:
            if len(self.imagenes) > 2500:
                self.imagenes.clear()
            imagen = pygame.Surface((radio * 2 + 1, radio * 2 + 1))
            for r in range(radio, 0, -1):
                brillo = 0.45 * (1 - r / (radio + 1)) ** 2
                pygame.draw.circle(imagen, atenuar(color, brillo), (radio, radio), r)
            if punto:
                pygame.draw.circle(imagen, color, (radio, radio), punto)
            self.imagenes[clave] = imagen
        return self.imagenes[clave]

    def brillar(self, x, y, color, radio, punto=0):
        clave = (color, radio, punto)
        if clave not in self.atajos:
            imagen = self.imagen(color, radio, punto) if max(color) >= 8 else None
            self.atajos[clave] = imagen, imagen and imagen.get_width() // 2
        imagen, mitad = self.atajos[clave]
        if imagen is None:
            return
        self.pendientes.append((imagen, (x - mitad, y - mitad), None, SUMAR))

    def volcar(self):
        """Pinta de una vez todo lo acumulado: es mas rapido que uno por uno."""
        self.pantalla.blits(self.pendientes, False)
        self.pendientes.clear()
        self.atajos.clear()

    def resplandecer(self, fuerza):
        """Difumina la escena y la suma encima: todo lo claro irradia luz."""
        self.volcar()
        ancho, alto = self.pantalla.get_size()
        chica = pygame.transform.smoothscale(self.pantalla, (ancho // 5, alto // 5))
        minima = pygame.transform.smoothscale(chica, (ancho // 15, alto // 15))
        chica.blit(pygame.transform.smoothscale(minima, chica.get_size()), (0, 0),
                   special_flags=SUMAR)
        nivel = int(255 * max(0, min(1, fuerza)))
        chica.fill((nivel, nivel, nivel), special_flags=pygame.BLEND_RGB_MULT)
        self.pantalla.blit(pygame.transform.smoothscale(chica, (ancho, alto)), (0, 0),
                           special_flags=SUMAR)
