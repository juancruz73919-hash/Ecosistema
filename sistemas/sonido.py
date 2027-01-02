"""Tonos suaves generados por codigo: no hacen falta archivos de audio."""

import math
import random
from array import array

import pygame

from configuracion import ajustes

# Escala pentatonica: suene lo que suene junto, no desafina
NOTAS = (220.0, 261.6, 293.7, 329.6, 392.0, 440.0, 523.3)


class Sonido:
    def __init__(self):
        self.silencio = False
        self.sonidos = {}
        self.espera = {}
        try:
            pygame.mixer.quit()
            pygame.mixer.init(22050, -16, 1, 512, allowedchanges=0)
            pygame.mixer.set_num_channels(12)
        except pygame.error:
            return      # sin parlantes la simulacion sigue igual, en silencio

        self.sonidos = {
            "comer": [self._tono((nota * 2,), 0.5, 0.35) for nota in NOTAS],
            "dividir": [self._tono((nota, nota * 1.5), 1.2, 0.45) for nota in NOTAS[:4]],
            "morir": [self._tono((nota / 2,), 1.5, 0.5, caida=0.35) for nota in NOTAS[:4]],
            "cazar": [self._tono((70, 105), 0.8, 0.9, caida=0.4)],
            "rugido": [self._tono((41, 55, 82.5), 2.6, 1, caida=0.5)],
            "llamada": [self._tono((nota * 3,), 0.35, 0.12) for nota in NOTAS[2:6]],
            "especie": [self._tono((261.6, 392.0, 523.3, 659.3), 2.2, 0.7)],
            "trueno": [self._estruendo(1.6, 0.7)],
            "impacto": [self._estruendo(2.6, 1)],
            "coraza": [self._tono((523.3, 740, 1108.7), 0.9, 0.5)],
            "alerta": [self._tono((1046.5, 1318.5), 0.3, 0.22)],
        }

    def _tono(self, frecuencias, segundos, fuerza, caida=0):
        """Ondas suaves que entran rapido y se apagan solas."""
        ritmo = 22050
        cantidad = int(ritmo * segundos)
        muestras = array("h")
        for i in range(cantidad):
            t = i / ritmo
            avance = i / cantidad
            envolvente = min(1, t / 0.015) * (1 - avance) ** 2.5
            estirado = t * (1 - caida * avance / 2)
            onda = sum(
                math.sin(math.tau * f * estirado)
                + 0.25 * math.sin(math.tau * f * 2 * estirado)
                for f in frecuencias
            ) / (1.25 * len(frecuencias))
            muestras.append(int(32000 * fuerza * envolvente * onda))
        return pygame.mixer.Sound(buffer=muestras.tobytes())

    def _estruendo(self, segundos, fuerza):
        """Ruido grave que se apaga, como un trueno lejano."""
        cantidad = int(22050 * segundos)
        muestras = array("h")
        grave = 0
        for i in range(cantidad):
            grave += (random.uniform(-1, 1) - grave) * 0.06
            muestras.append(int(32000 * fuerza * max(-1, min(1, grave * 4))
                                * (1 - i / cantidad) ** 2))
        return pygame.mixer.Sound(buffer=muestras.tobytes())

    def actualizar(self, sucesos, dt):
        self.espera = {k: v - dt for k, v in self.espera.items() if v > dt}
        for suceso in sucesos:
            opciones = self.sonidos.get(suceso.tipo)
            # No repetir el mismo sonido muy seguido
            if opciones and not self.silencio and suceso.tipo not in self.espera:
                self.espera[suceso.tipo] = random.uniform(0.3, 0.7)
                sonido = random.choice(opciones)
                sonido.set_volume(ajustes.VOLUMEN)
                sonido.play()
