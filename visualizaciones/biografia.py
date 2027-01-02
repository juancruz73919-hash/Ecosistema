"""La historia, la familia y la mente del ser vivo que se esta siguiendo."""

import pygame

from visualizaciones.luz import atenuar

CLARO, TENUE = (235, 245, 250), (130, 155, 165)
POSITIVO, NEGATIVO = (0, 220, 255), (255, 60, 130)


class Biografia:
    def __init__(self):
        self.clave = None
        self.vivas = 0
        self.madre = ""

    def investigar(self, mundo, ser):
        """Busca a su familia una vez por segundo: recorrer a todos cuesta."""
        clave = ser.id, int(mundo.ambiente.tiempo)
        if clave == self.clave:
            return
        self.clave = clave
        todos = mundo.lista_de(ser)
        self.vivas = sum(otro.madre == ser.id for otro in todos)
        if ser.madre is None:
            self.madre = "sin madre: fundadora"
        else:
            viva = any(otro.id == ser.madre for otro in todos)
            self.madre = "madre con vida" if viva else "madre muerta"

    def dibujar(self, pantalla, mundo, ser, escribir):
        self.investigar(mundo, ser)
        y, alto = 218, pantalla.get_height() - 218 - 38
        con_mente = ser.especie != "superdepredador" and alto >= 400
        zona = pygame.Rect(4, y, 300, alto if con_mente else 190)
        pantalla.fill((42, 42, 46), zona, special_flags=pygame.BLEND_RGB_MULT)
        pygame.draw.rect(pantalla, (0, 70, 90), zona, 1, 6)

        escribir("Su familia", 12, y + 8, CLARO)
        escribir(f"{self.madre}    hijas: {ser.hijas} ({self.vivas} vivas)", 12, y + 26)
        escribir(f"Ha comido {ser.comidas} veces    Escapes: {ser.escapes}", 12, y + 44)
        escribir("Su historia", 12, y + 68, CLARO)
        for i, (edad, texto) in enumerate(ser.historia[-5:]):
            escribir(f"{edad} s", 12, y + 86 + i * 17, TENUE)
            escribir(texto, 52, y + 86 + i * 17)
        if con_mente:
            escribir("Su mente" + (" (ahora decides tú)" if ser.mando else ""), 12, y + 184, CLARO)
            self.dibujar_mente(pantalla, ser.cerebro, escribir,
                               pygame.Rect(12, y + 204, 284, alto - 214))

    @staticmethod
    def dibujar_mente(pantalla, cerebro, escribir, zona):
        """Lo que siente a la izquierda, lo que puede hacer a la derecha. Las lineas
        azules empujan a esa accion y las rosas la frenan."""
        def columna(cuantos):
            paso = zona.height / cuantos
            return [zona.y + paso * (i + 0.5) for i in range(cuantos)]

        entradas, acciones = columna(len(cerebro.entradas)), columna(len(cerebro.acciones))
        ocultas = columna(len(cerebro.capa))
        desde, medio, hasta = zona.x + 70, zona.x + 132, zona.x + 194
        for i, (x, pesos, origenes, senales) in enumerate((
                (desde, cerebro.directo, entradas, cerebro.sentido),
                (medio, cerebro.salida, ocultas, cerebro.activas))):
            for destino, fila in zip(acciones, pesos):
                for origen, peso, senal in zip(origenes, fila, senales):
                    fuerza = abs(peso * senal)
                    if fuerza > 0.12:
                        color = POSITIVO if peso * senal > 0 else NEGATIVO
                        pygame.draw.aaline(pantalla, atenuar(color, min(0.9, 0.12 + fuerza * 0.4)),
                                           (x, origen), (hasta, destino))
        for nombre, fila, senal in zip(cerebro.entradas, entradas, cerebro.sentido):
            escribir(nombre, zona.x, fila - 7, CLARO if senal > 0.3 else TENUE)
            pygame.draw.circle(pantalla, atenuar(POSITIVO, 0.2 + 0.8 * min(1, abs(senal))),
                               (desde, fila), 4)
        for fila, senal in zip(ocultas, cerebro.activas):
            pygame.draw.circle(pantalla, atenuar(POSITIVO if senal > 0 else NEGATIVO,
                                                 0.2 + 0.8 * abs(senal)), (medio, fila), 4)
        for i, (nombre, fila) in enumerate(zip(cerebro.acciones, acciones)):
            elegida = i == cerebro.elegida
            pygame.draw.circle(pantalla, CLARO if elegida else atenuar(POSITIVO, 0.35),
                               (hasta, fila), 6 if elegida else 4)
            escribir(nombre, hasta + 12, fila - 7, CLARO if elegida else TENUE)
