import pygame


class Representador:
    def __init__(self , pantalla):
        self.pantalla = pantalla

    def dibujar_mundo(self , mundo):
        self.pantalla.fill((25 , 25 , 30))

        pygame.draw.rect(
            self.pantalla ,
            (70 , 100 , 70) ,
            (0 , 0 , mundo.ancho , mundo.alto) ,
            2
        )

    def dibujar_organismos():
        pass

    def dibujar_comida():
        pass

