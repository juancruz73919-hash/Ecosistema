"""Vista y olfato. Sirven para cualquier especie: "planta", "criatura"
y "depredador"."""

import math


def normalizar_angulo(angulo):
    return (angulo + math.pi) % math.tau - math.pi


def angulo_hacia(organismo, objeto):
    return math.atan2(objeto.posicion.y - organismo.posicion.y,
                      objeto.posicion.x - organismo.posicion.x)


def percibir(organismo, cuadriculas, alcance_visual=1, relieve=None):
    """Devuelve lo que huele y lo que ve.
    Olfato: todo lo cercano, en cualquier direccion.
    Vista: llega mas lejos, pero solo hacia adelante.
    Los muros y las cuevas tapan la vista, no el olor. A quien se camufla cuesta
    mas encontrarlo."""
    x, y = organismo.posicion
    olfato = organismo.rango_olfato
    vista = organismo.rango_visual * alcance_visual
    frente_x, frente_y = math.cos(organismo.direccion), math.sin(organismo.direccion)
    apertura = math.cos(organismo.angulo_visual / 2)

    hay_muros = relieve and relieve.hay_cerca(x, y)

    olidos, vistos = [], []
    for cuadricula in cuadriculas:
        for objeto in cuadricula.cerca(x, y, max(olfato, vista)):
            if objeto is organismo or not objeto.disponible:
                continue
            dx, dy = objeto.posicion.x - x, objeto.posicion.y - y
            distancia = math.hypot(dx, dy)
            if objeto.camuflaje > 0.2:
                # Escondida, hay que estar mucho mas cerca para notarla
                distancia *= 1 + 2.5 * objeto.camuflaje
                dx, dy = dx * (1 + 2.5 * objeto.camuflaje), dy * (1 + 2.5 * objeto.camuflaje)
            if distancia <= olfato:
                olidos.append(objeto)
            if (distancia <= vista and dx * frente_x + dy * frente_y >= apertura * distancia
                    and (organismo.en_cueva or not objeto.en_cueva)
                    and not (hay_muros and relieve.tapa(
                        x, y, objeto.posicion.x, objeto.posicion.y))):
                vistos.append(objeto)
    return olidos, vistos


def mas_cercano(organismo, objetos, especie, dieta=None, ignorar=None):
    """El mas cercano de esa especie. Con `dieta`, solo plantas de esos tipos."""
    x, y = organismo.posicion
    mejor, menor = None, math.inf
    for objeto in objetos:
        if (objeto.especie == especie and objeto.disponible and objeto is not ignorar
                and (dieta is None or objeto.tipo in dieta)):
            distancia = (objeto.posicion.x - x) ** 2 + (objeto.posicion.y - y) ** 2
            if distancia < menor:
                mejor, menor = objeto, distancia
    return mejor
