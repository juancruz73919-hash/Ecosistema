"""El arbol de las especies: cuando aparecio cada una, de cual y si sigue viva."""

import pygame

from configuracion.especies import DEPREDADORES
from visualizaciones.formas import CUADROS, color_de_raza, color_vivo
from visualizaciones.luz import ACLARAR, atenuar
from visualizaciones.ventana import CLARO, TENUE, Ventana


def color_de_linaje(linaje):
    return color_de_raza(linaje.raza) if linaje.raza in DEPREDADORES else color_vivo(linaje.tono)


class ArbolDeEspecies(Ventana):
    titulo, tecla = "Árbol de las especies", "E"
    ancho, alto = 860, 560
    FILAS = 17

    def ordenar(self, linajes):
        """Cada especie debajo de la que le dio origen. Si no caben todas, se
        quedan las vivas y sus antepasadas."""
        elegidos = {l.id: l for l in linajes.values() if l.raza != "leviatan"}
        for viejo in sorted((l for l in elegidos.values() if l.fin is not None and l.propia),
                            key=lambda l: l.fin):
            if len(elegidos) <= self.FILAS:
                break
            if not any(l.madre == viejo.id for l in elegidos.values()):
                del elegidos[viejo.id]
        hijas = {}
        for linaje in elegidos.values():
            hijas.setdefault(linaje.madre, []).append(linaje)
        orden, pila = [], [l for l in elegidos.values() if l.madre not in elegidos][::-1]
        while pila:
            linaje = pila.pop()
            orden.append(linaje)
            pila.extend(sorted(hijas.get(linaje.id, ()), key=lambda l: l.nacimiento))
        return orden[:self.FILAS]

    def dibujar(self, pantalla, mundo, formas, escribir, luz):
        if not self.abierta:
            return
        x, y = self.marco(pantalla, escribir)
        orden = self.ordenar(mundo.especiacion.linajes)
        ahora = max(1, mundo.ambiente.tiempo)
        izquierda, derecha = x + 24, x + self.ancho - 250
        arriba, paso = y + 62, 27
        filas = {linaje.id: arriba + i * paso for i, linaje in enumerate(orden)}
        escribir("inicio", izquierda, y + 38, TENUE)
        escribir("ahora", derecha, y + 38, TENUE, derecha=True)

        def equis(tiempo):
            return izquierda + tiempo / ahora * (derecha - izquierda)

        cuadro = pygame.time.get_ticks() // 120 % CUADROS
        for linaje in orden:
            viva = linaje.fin is None
            color = color_de_linaje(linaje)
            fila = filas[linaje.id]
            inicio = equis(linaje.nacimiento)
            fin = equis(ahora if viva else linaje.fin)
            tinte = atenuar(color, 0.9 if viva else 0.35)
            if linaje.madre in filas:
                pygame.draw.line(pantalla, atenuar(color, 0.45),
                                 (inicio, filas[linaje.madre]), (inicio, fila))
                luz.brillar(inicio, filas[linaje.madre], color, 10, 2)
            # Cuantas mas hay, mas gruesa es su rama
            grosor = 1 + min(6, int(linaje.vivos ** 0.5 / 3)) if viva else 1
            pygame.draw.line(pantalla, tinte, (inicio, fila), (fin, fila), grosor)
            luz.poner(formas.imagen(linaje.forma, 5, cuadro, 9, tinte), derecha + 24, fila, ACLARAR)
            escribir(linaje.nombre, derecha + 44, fila - 7, CLARO if viva else TENUE)
            escribir(f"{linaje.vivos} con vida" if viva else "extinta",
                     x + self.ancho - 20, fila - 7, TENUE, derecha=True)
        if not any(linaje.propia for linaje in orden):
            escribir("Todavía no ha nacido ninguna especie nueva. Aparecen cuando un grupo cambia "
                     "lo suficiente.", x + 24, y + self.alto - 34, TENUE)
        else:
            nuevas = sum(linaje.propia for linaje in mundo.especiacion.linajes.values())
            escribir(f"Especies nuevas hasta ahora: {nuevas}", x + 24, y + self.alto - 34, TENUE)
        luz.volcar()
