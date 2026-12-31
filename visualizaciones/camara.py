"""La ventana por la que se mira el mundo: se mueve, se acerca y se aleja."""

from configuracion import ajustes


class Camara:
    def __init__(self, ancho_mundo, alto_mundo, tamano):
        self.ancho_mundo = ancho_mundo
        self.alto_mundo = alto_mundo
        self.tamano = tamano
        self.x = ancho_mundo / 2
        self.y = alto_mundo / 2
        self.zoom = max(ajustes.ZOOM_INICIAL, self.zoom_minimo())
        self.limitar()

    def zoom_minimo(self):
        """El que deja ver el mundo entero."""
        return min(self.tamano[0] / self.ancho_mundo, self.tamano[1] / self.alto_mundo)

    def cambiar_tamano(self, tamano):
        self.tamano = tamano
        self.zoom = max(self.zoom, self.zoom_minimo())
        self.limitar()

    def limitar(self):
        """No deja que la vista se salga del mundo."""
        medio_x = self.tamano[0] / 2 / self.zoom
        medio_y = self.tamano[1] / 2 / self.zoom
        self.x = (self.ancho_mundo / 2 if medio_x * 2 >= self.ancho_mundo
                  else max(medio_x, min(self.ancho_mundo - medio_x, self.x)))
        self.y = (self.alto_mundo / 2 if medio_y * 2 >= self.alto_mundo
                  else max(medio_y, min(self.alto_mundo - medio_y, self.y)))

    def origen(self):
        """Punto del mundo que queda en la esquina superior izquierda."""
        return (self.x - self.tamano[0] / 2 / self.zoom,
                self.y - self.tamano[1] / 2 / self.zoom)

    def a_pantalla(self, x, y):
        ox, oy = self.origen()
        return (x - ox) * self.zoom, (y - oy) * self.zoom

    def a_mundo(self, x, y):
        ox, oy = self.origen()
        return x / self.zoom + ox, y / self.zoom + oy

    def mover(self, dx, dy):
        """Desplaza la vista, en pixeles de pantalla."""
        self.x += dx / self.zoom
        self.y += dy / self.zoom
        self.limitar()

    def seguir(self, posicion, dt):
        self.x += (posicion.x - self.x) * min(1, 4 * dt)
        self.y += (posicion.y - self.y) * min(1, 4 * dt)
        self.limitar()

    def acercar(self, factor, punto):
        """Cambia el zoom dejando quieto lo que esta bajo el cursor."""
        antes = self.a_mundo(*punto)
        self.zoom = max(self.zoom_minimo(), min(ajustes.ZOOM_MAXIMO, self.zoom * factor))
        despues = self.a_mundo(*punto)
        self.x += antes[0] - despues[0]
        self.y += antes[1] - despues[1]
        self.limitar()

    def ver_todo(self):
        self.zoom = self.zoom_minimo()
        self.limitar()

    def ve(self, posicion, margen=60):
        x, y = self.a_pantalla(posicion.x, posicion.y)
        return -margen < x < self.tamano[0] + margen and -margen < y < self.tamano[1] + margen
