"""El menu de los retos y el marcador mientras se juega uno."""

import pygame

from sistemas.retos import RETOS
from visualizaciones.luz import atenuar
from visualizaciones.ventana import CIAN, CLARO, TENUE, Ventana

COLORES = {"especie": (255, 90, 220), "dragon": (255, 185, 45),
           "linaje": (90, 150, 255), "equilibrio": (90, 255, 160)}


class MenuRetos(Ventana):
    titulo, tecla = "Retos", "T"
    ancho, alto = 640, 400

    def __init__(self):
        super().__init__()
        self.superados = set()

    def pulsar(self, punto):
        return self.boton_en(punto)

    def dibujar(self, pantalla, escribir):
        if not self.abierta:
            return
        x, y = self.marco(pantalla, escribir)
        escribir("Se juegan en un mundo aparte: el tuyo te espera tal como está.",
                 x + 20, y + 38, TENUE)
        for i, reto in enumerate(RETOS):
            fila = y + 70 + i * 76
            color = COLORES[reto.clave]
            self.boton(pantalla, escribir, reto.clave, "", (x + 20, fila, self.ancho - 40, 66), color)
            escribir(reto.nombre, x + 40, fila + 13, CLARO)
            escribir(reto.descripcion, x + 40, fila + 36, TENUE)
            if reto.clave in self.superados:
                escribir("Superado", x + self.ancho - 40, fila + 13, color, derecha=True)

    @staticmethod
    def dibujar_marcador(pantalla, reto, escribir):
        """Meta, tiempo y avance, arriba en el centro."""
        ancho, medio = 420, pantalla.get_width() // 2
        zona = pygame.Rect(medio - ancho // 2, 40, ancho, 62)
        pantalla.fill((40, 40, 46), zona, special_flags=pygame.BLEND_RGB_MULT)
        color = COLORES[reto.clave]
        pygame.draw.rect(pantalla, atenuar(color, 0.7), zona, 1, 8)
        escribir(reto.nombre, zona.x + 14, zona.y + 8, CLARO)
        minutos, segundos = divmod(int(reto.queda + 0.99), 60)
        escribir(f"{minutos}:{segundos:02}", zona.right - 14, zona.y + 8, CLARO, derecha=True)
        if reto.resultado:
            escribir({"ganado": "¡Lo lograste!", "perdido": "Esta vez no pudo ser."}[reto.resultado]
                     + "  R: repetir    Esc: volver a tu mundo", zona.x + 14, zona.y + 30,
                     color if reto.resultado == "ganado" else (255, 130, 130))
        else:
            escribir(reto.detalle, zona.x + 14, zona.y + 27)
            escribir("Esc: salir", zona.right - 14, zona.y + 27, TENUE, derecha=True)
        largo = ancho - 28
        pygame.draw.rect(pantalla, atenuar(color, 0.25), (zona.x + 14, zona.y + 48, largo, 5))
        pygame.draw.rect(pantalla, color, (
            zona.x + 14, zona.y + 48, largo * min(1, reto.avance), 5))
