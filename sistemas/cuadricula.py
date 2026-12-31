"""Divide el mundo en casillas para encontrar vecinos sin mirar a todos.
Con 1000 seres vivos, comparar cada uno con cada uno seria un millon de
comparaciones; asi solo se miran las casillas cercanas."""


class Cuadricula:
    LADO = 90

    def __init__(self):
        self.casillas = {}

    def rehacer(self, objetos):
        self.casillas = {}
        for objeto in objetos:
            self.agregar(objeto)

    def agregar(self, objeto):
        clave = int(objeto.posicion.x // self.LADO), int(objeto.posicion.y // self.LADO)
        casilla = self.casillas.get(clave)
        if casilla is None:
            self.casillas[clave] = [objeto]
        else:
            casilla.append(objeto)

    def cerca(self, x, y, radio):
        """Todo lo que hay en las casillas que toca un circulo."""
        encontrados = []
        lado, casillas = self.LADO, self.casillas
        for columna in range(int((x - radio) // lado), int((x + radio) // lado) + 1):
            for fila in range(int((y - radio) // lado), int((y + radio) // lado) + 1):
                casilla = casillas.get((columna, fila))
                if casilla:
                    encontrados += casilla
        return encontrados
