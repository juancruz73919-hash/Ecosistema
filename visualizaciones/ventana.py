"""El marco comun de las ventanas: guia, especies, editor y retos."""

import pygame

from visualizaciones.luz import atenuar

CIAN = (0, 220, 255)
CLARO, TENUE = (235, 245, 250), (150, 175, 185)


class Ventana:
    titulo = tecla = ""
    ancho, alto = 700, 520

    def __init__(self):
        self.abierta = False
        self.zona = pygame.Rect(0, 0, 0, 0)
        self.botones = {}           # nombre -> zona

    def contiene(self, punto):
        return self.abierta and self.zona.collidepoint(punto)

    def marco(self, pantalla, escribir):
        """Oscurece el fondo y devuelve la esquina donde empieza el contenido."""
        # Se corre a la izquierda para no tapar el panel, si hay espacio
        x = (pantalla.get_width() - self.ancho) // 2
        x = max(min(x, 4), min(x, pantalla.get_width() - 226 - self.ancho))
        y = max(36, (pantalla.get_height() - self.alto) // 2)
        self.zona = pygame.Rect(x, y, self.ancho, self.alto)
        self.botones = {}
        pantalla.fill((22, 22, 26), self.zona, special_flags=pygame.BLEND_RGB_MULT)
        pygame.draw.rect(pantalla, (0, 110, 140), self.zona, 1, 8)
        escribir(self.titulo, x + 20, y + 14, CLARO)
        escribir(f"{self.tecla}: cerrar", self.zona.right - 20, y + 14, TENUE, derecha=True)
        return x, y

    def boton(self, pantalla, escribir, nombre, texto, zona, color=CIAN, elegido=False):
        zona = self.botones[nombre] = pygame.Rect(zona)
        encima = zona.collidepoint(pygame.mouse.get_pos())
        pygame.draw.rect(pantalla, atenuar(color, 0.45 if elegido else 0.25 if encima else 0.1),
                         zona, 0, 5)
        pygame.draw.rect(pantalla, atenuar(color, 1 if elegido else 0.55), zona, 1, 5)
        if texto:
            escribir(texto, zona.centerx, zona.centery - 7, CLARO, centro=True)

    def boton_en(self, punto):
        for nombre, zona in self.botones.items():
            if zona.collidepoint(punto):
                return nombre
        return None
