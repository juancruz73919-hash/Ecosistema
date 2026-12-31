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
    return tuple(int(c * 255) for c in colorsys.hsv_to_rgb(tono % 1, saturacion, 1))


class Luz:
    def __init__(self, pantalla):
        self.imagenes = {}
        self.pendientes = []
        self.cambiar_pantalla(pantalla)

    def cambiar_pantalla(self, pantalla):
        self.pantalla = pantalla
        ancho, alto = pantalla.get_size()
        self.media = pygame.Surface((ancho // 2, alto // 2))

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
        if max(color) >= 8:
            self.poner(self.imagen(color, max(1, radio), punto), x, y)

    def poner(self, imagen, x, y):
        """Suma una imagen centrada en un punto de la pantalla."""
        mitad = imagen.get_width() / 2
        self.pendientes.append((imagen, (x - mitad, y - mitad), None, SUMAR))

    def volcar(self):
        """Pinta de una vez todo lo acumulado: es mas rapido que uno por uno."""
        self.pantalla.blits(self.pendientes, False)
        self.pendientes.clear()

    def resplandecer(self, fuerza, estela, manchas=()):
        """Suma encima la escena difuminada y la capa de estelas: todo lo claro
        irradia luz. Las dos se juntan a medio tamano y se amplian una vez."""
        self.volcar()
        ancho, alto = self.pantalla.get_size()
        chica = pygame.transform.smoothscale(self.pantalla, (ancho // 6, alto // 6))
        minima = pygame.transform.smoothscale(chica, (ancho // 20, alto // 20))
        chica.blit(pygame.transform.smoothscale(minima, chica.get_size()), (0, 0),
                   special_flags=SUMAR)
        nivel = int(255 * max(0, min(1, fuerza)))
        chica.fill((nivel, nivel, nivel), special_flags=pygame.BLEND_RGB_MULT)
        pygame.transform.smoothscale(chica, self.media.get_size(), self.media)
        for imagen, lugar in manchas:
            self.media.blit(imagen, lugar, special_flags=SUMAR)
        self.media.blit(estela, (0, 0), special_flags=SUMAR)
        self.pantalla.blit(pygame.transform.smoothscale(self.media, (ancho, alto)), (0, 0),
                           special_flags=SUMAR)
