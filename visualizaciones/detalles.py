"""Lo que da vida a cada figura: su aura, su inercia, los adornos que solo se
ven de cerca y la forma en que nace."""

import math

import pygame

from visualizaciones.luz import atenuar, mezclar

BLANCO = (255, 255, 255)
VUELTA = math.tau


def _en(x, y, angulo, distancia):
    return x + math.cos(angulo) * distancia, y + math.sin(angulo) * distancia


def _entero(color):
    return tuple(int(canal) for canal in color)


def mover_cuerpo(ser, dt):
    """Suaviza su inercia: cuanto se estira, se ladea y se encoge."""
    paso = min(1, 7 * dt)
    estiron = max(0, ser.impulso - 1) * 0.5 if not ser.absorcion else 0
    ser.estira += (min(0.55, estiron) - ser.estira) * paso
    giro = (ser.direccion - ser.rumbo_visto + math.pi) % VUELTA - math.pi
    ser.rumbo_visto = ser.direccion
    ser.ladeo += (min(0.3, abs(giro) / max(dt, 0.001) * 0.12) - ser.ladeo) * paso
    # El susto lo encoge de golpe y despues se recupera, aunque siga con miedo
    if ser.miedo > ser.miedo_visto + 0.2:
        ser.susto = 1
    ser.miedo_visto = ser.miedo
    ser.susto = max(0, ser.susto - 1.6 * dt)


def latido(ser):
    """Cuanto cambia el tamano: respira en calma y palpita con el miedo."""
    calma = 0.07 * math.sin(ser.nado)
    if ser.miedo > 0:
        # Dos golpes seguidos y una pausa, como un corazon
        fase = ser.edad * 2.6 % 1
        golpe = max(0, 1 - abs(fase - 0.12) * 9) + 0.7 * max(0, 1 - abs(fase - 0.38) * 9)
        calma += 0.22 * golpe * ser.miedo
    return 1 + calma + 0.35 * ser.pulso - 0.35 * ser.susto


def deformar(imagen, ser):
    """Estira la figura hacia donde avanza y la angosta hacia los lados."""
    grados = math.degrees(ser.direccion)
    lado = imagen.get_width()
    acostada = pygame.transform.rotate(imagen, grados)
    ancho, alto = acostada.get_size()
    acostada = pygame.transform.scale(acostada, (
        max(1, int(ancho * (1 + ser.estira))),
        max(1, int(alto * (1 - 0.45 * ser.estira - ser.ladeo)))))
    girada = pygame.transform.rotate(acostada, -grados)
    # Las esquinas vacias no aportan nada: se recortan
    ancho, alto = girada.get_size()
    tope = int(lado * (1.05 + ser.estira))
    if ancho > tope or alto > tope:
        w, h = min(ancho, tope), min(alto, tope)
        girada = girada.subsurface(((ancho - w) // 2, (alto - h) // 2, w, h))
    return girada


def adornos(ser, pantalla, luz, x, y, radio, color):
    """Filamentos, runas y chispas que aparecen al acercarse."""
    tiempo = ser.edad
    claro = _entero(mezclar(color, BLANCO, 0.5))

    # Filamentos que ondean detras
    atras = ser.direccion + math.pi
    cuantos = 4 if ser.especie == "criatura" else 6
    for i in range(cuantos):
        abre = (i - (cuantos - 1) / 2) * 0.34
        hilo = []
        for k in range(8):
            f = k / 7
            ola = 0.4 * math.sin(tiempo * 5 - k * 0.8 + i * 1.3) * f
            hilo.append(_en(x, y, atras + abre + ola, radio * (1 + f * (1.3 + ser.estira * 2))))
        pygame.draw.aalines(pantalla, atenuar(color, 0.65), False, hilo)
        pygame.draw.circle(pantalla, claro, hilo[-1], max(1, radio * 0.05))

    # Una runa en orbita por cada dos generaciones
    runas = min(8, 1 + ser.generacion // 2)
    for i in range(runas):
        a = -tiempo * 0.9 + i * VUELTA / runas
        centro = _en(x, y, a, radio * 1.45)
        lados = 3 + (ser.semilla + i) % 3
        runa = [_en(*centro, a + k * VUELTA / lados, radio * 0.15) for k in range(lados)]
        pygame.draw.aalines(pantalla, claro, True, runa)
        pygame.draw.aaline(pantalla, claro, runa[0], centro)

    # Chispas que corren por un anillo casi invisible
    pygame.draw.circle(pantalla, atenuar(color, 0.28), (x, y), radio * 1.2, 1)
    for i in range(3):
        a = tiempo * (1.6 + 0.3 * i) + i * 2.1 + ser.fase
        luz.brillar(*_en(x, y, a, radio * 1.2), claro, max(3, int(radio * 0.22)), 1)


def nacer(ser, pantalla, luz, x, y, radio, color, avance):
    """Hilos de luz que llegan en espiral y tejen el cuerpo."""
    queda = 1 - avance
    for i in range(7):
        a = i * VUELTA / 7 + ser.fase
        hilo = []
        for k in range(7):
            f = k / 6
            hilo.append(_en(x, y, a + (queda + f) * 2.2, radio * (0.5 + 3.2 * queda * f)))
        pygame.draw.aalines(pantalla, atenuar(color, 0.25 + 0.75 * queda), False, hilo)
        luz.brillar(*hilo[-1], mezclar(color, BLANCO, 0.5), max(3, int(radio * 0.35)), 1)
    luz.brillar(x, y, atenuar(BLANCO, 0.7 * queda), int(radio * 2.2) + 2)
