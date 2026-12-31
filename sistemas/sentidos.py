"""Vista y olfato. Sirven para cualquier especie: "planta", "criatura"
y, mas adelante, "depredador"."""

import math


def normalizar_angulo(angulo):
    return (angulo + math.pi) % math.tau - math.pi


def angulo_hacia(organismo, objeto):
    diferencia = objeto.posicion - organismo.posicion
    return math.atan2(diferencia.y, diferencia.x)


def oler(organismo, objetos):
    """Detecta todo lo que este dentro del rango, en cualquier direccion."""
    return [
        objeto for objeto in objetos
        if organismo.posicion.distance_to(objeto.posicion) <= organismo.rango_olfato
    ]


def ver(organismo, objetos):
    """Detecta lo que este dentro del rango y delante de los ojos."""
    vistos = []
    for objeto in objetos:
        if organismo.posicion.distance_to(objeto.posicion) > organismo.rango_visual:
            continue
        desvio = normalizar_angulo(angulo_hacia(organismo, objeto) - organismo.direccion)
        if abs(desvio) <= organismo.angulo_visual / 2:
            vistos.append(objeto)
    return vistos


def mas_cercano(organismo, objetos, especie):
    candidatos = [
        objeto for objeto in objetos
        if objeto.especie == especie and not getattr(objeto, "absorbida", False)
    ]
    return min(
        candidatos,
        key=lambda objeto: organismo.posicion.distance_to(objeto.posicion),
        default=None,
    )
