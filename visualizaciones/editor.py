"""El editor: se disena una criatura y se suelta en el mundo."""

import random

import pygame

from configuracion.especies import DEPREDADORES, FORMAS_NUEVAS, PRESAS, RAZAS, TONOS_DE_PRESAS
from entidades.depredador import Depredador
from entidades.organismo import Organismo
from sistemas.especiacion import inventar_nombre
from visualizaciones.formas import CUADROS, color_de_raza, color_vivo
from visualizaciones.interfaz import Deslizador
from visualizaciones.ventana import CLARO, TENUE, Ventana

CRIABLES = {**PRESAS, **DEPREDADORES}


class Diseno:
    """Los datos de la criatura que se esta inventando."""

    def __init__(self):
        self.raza = "errante"
        self.forma = "mariposa"
        self.simetria = 5
        self.tono = 0.9
        self.velocidad = self.radio = self.olfato = self.vista = 1.0
        self.sigilo = self.defensas = 0.3
        self.nombre = inventar_nombre()
        self.linaje = None          # la especie que ya fundo en este mundo

    @property
    def color(self):
        return color_de_raza(self.raza) if self.raza in DEPREDADORES else color_vivo(self.tono)

    def costo(self):
        """Cuanta energia gasta respecto a una comun: nada sale gratis."""
        reposo = (0.6 * self.radio + 0.2 * (self.olfato + self.vista)
                  + 0.12 * (self.sigilo + self.defensas))
        return (reposo + 1.6 * self.velocidad ** 2) / (1 + 0.072 + 1.6)

    def crear(self, posicion, mundo):
        especie = Depredador if self.raza in DEPREDADORES else Organismo
        ser = especie(posicion, raza=self.raza)
        tipico = RAZAS[self.raza].rasgos
        for rasgo, veces in (("velocidad", self.velocidad), ("radio_adulto", self.radio),
                             ("rango_olfato", self.olfato), ("rango_visual", self.vista)):
            setattr(ser, rasgo, tipico[rasgo] * veces)
        ser.forma, ser.simetria = self.forma, int(self.simetria)
        ser.tono = self.tono if self.raza in PRESAS else ser.tono
        ser.sigilo, ser.defensas = self.sigilo, self.defensas
        ser.energia = 80
        especiacion = mundo.especiacion
        if self.linaje is None or especiacion.linajes.get(self.linaje.id) is not self.linaje:
            self.linaje = especiacion.fundar(
                self.nombre, ser, especiacion.original(self.raza), mundo.ambiente.tiempo)
        ser.linaje = self.linaje
        ser.historia[:] = [[0, "Salió de tu editor"]]
        return ser


class Editor(Ventana):
    titulo, tecla = "Editor de criaturas", "N"
    ancho, alto = 760, 500

    def __init__(self):
        super().__init__()
        self.diseno = Diseno()
        self.agarrado = None
        self.controles = [
            Deslizador(nombre, ajuste, minimo, maximo, formato, self.diseno)
            for nombre, ajuste, minimo, maximo, formato in (
                ("Color", "tono", *TONOS_DE_PRESAS, ""),
                ("Puntas", "simetria", 3, 8, "{:.0f}"),
                ("Velocidad", "velocidad", 0.6, 1.7, "x{:.2f}"),
                ("Tamaño", "radio", 0.6, 1.7, "x{:.2f}"),
                ("Olfato", "olfato", 0.6, 1.7, "x{:.2f}"),
                ("Vista", "vista", 0.6, 1.7, "x{:.2f}"),
                ("Camuflaje", "sigilo", 0, 1, "{:.0%}"),
                ("Defensas", "defensas", 0, 1, "{:.0%}"))]

    def pulsar(self, punto):
        """Devuelve "soltar" si ya quiere ponerla en el mundo."""
        for control in self.controles:
            if control.zona.collidepoint(punto):
                self.agarrado = control
                self.mover(punto[0])
                return None
        nombre = self.boton_en(punto)
        if nombre is None:
            return None
        clase, _, valor = nombre.partition(":")
        diseno = self.diseno
        if clase == "soltar":
            return "soltar"
        if clase == "azar":
            self.al_azar()
        elif clase == "raza":
            diseno.raza = valor
        elif clase == "forma":
            diseno.forma = valor
        elif clase == "nombre":
            diseno.nombre = inventar_nombre()
        diseno.linaje = None        # si cambia, es otra especie
        return None

    def mover(self, x):
        self.agarrado.arrastrar(x)
        self.diseno.linaje = None

    def al_azar(self):
        diseno = self.diseno
        diseno.raza = random.choice(list(CRIABLES))
        diseno.forma = random.choice(CRIABLES[diseno.raza].formas + FORMAS_NUEVAS)
        for control in self.controles:
            control.poner(random.uniform(control.minimo, control.maximo))
        diseno.nombre = inventar_nombre()

    def dibujar(self, pantalla, formas, escribir, luz):
        if not self.abierta:
            return
        x, y = self.marco(pantalla, escribir)
        diseno = self.diseno
        cuadro = pygame.time.get_ticks() // 70 % CUADROS

        escribir("Cómo vive", x + 20, y + 42, TENUE)
        for i, (raza, datos) in enumerate(CRIABLES.items()):
            self.boton(pantalla, escribir, f"raza:{raza}", datos.nombre,
                       (x + 20 + i * 92, y + 60, 86, 24), color_de_raza(raza), raza == diseno.raza)
        escribir(CRIABLES[diseno.raza].descripcion, x + 20, y + 92, TENUE)

        escribir("Su figura", x + 20, y + 120, TENUE)
        figuras = CRIABLES[diseno.raza].formas + FORMAS_NUEVAS
        if diseno.forma not in figuras:
            diseno.forma = figuras[0]
        for i, forma in enumerate(figuras):
            zona = (x + 20 + i * 57, y + 138, 52, 52)
            self.boton(pantalla, escribir, f"forma:{forma}", "", zona, diseno.color,
                       forma == diseno.forma)
            luz.poner(formas.imagen(forma, int(diseno.simetria), cuadro, 16, diseno.color),
                      zona[0] + 26, zona[1] + 26)

        for i, control in enumerate(self.controles):
            control.zona = pygame.Rect(x + 20 + i % 2 * 236, y + 212 + i // 2 * 44, 222, 36)
            control.dibujar(pantalla, escribir, control is self.agarrado)
            if control.ajuste == "tono":
                if diseno.raza in DEPREDADORES:
                    escribir("los cazadores son rojos", control.zona.right - 2, control.zona.y,
                             TENUE, derecha=True)
                else:
                    pygame.draw.circle(pantalla, diseno.color,
                                       (control.zona.right - 10, control.zona.y + 7), 6)

        # A la derecha, como se vera
        centro = x + 625, y + 210
        pygame.draw.circle(pantalla, (0, 60, 75), centro, 104, 1)
        luz.brillar(*centro, diseno.color, 100)
        luz.poner(formas.imagen(diseno.forma, int(diseno.simetria), cuadro,
                                40 * diseno.radio, diseno.color, 1), *centro)
        luz.volcar()
        escribir(diseno.nombre, centro[0], y + 324, CLARO, centro=True)
        self.boton(pantalla, escribir, "nombre", "Otro nombre", (centro[0] - 60, y + 346, 120, 24))
        costo = diseno.costo()
        escribir(f"Gasta {costo:.0%} de la energía normal", centro[0], y + 380,
                 (255, 150, 120) if costo > 1.25 else TENUE, centro=True)
        self.boton(pantalla, escribir, "azar", "Al azar", (x + 20, y + 430, 120, 32))
        self.boton(pantalla, escribir, "soltar", "Soltar en el mundo",
                   (centro[0] - 85, y + 430, 170, 32), diseno.color, True)
        escribir("Después haz clic donde quieras que aparezca.", x + 156, y + 439, TENUE)
