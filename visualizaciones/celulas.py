"""El cuerpo de las celulas: membrana elastica, organelos, nucleo y cilios."""

import math
import random

import pygame
from pygame import Vector2

from configuracion import ajustes
from visualizaciones.luz import SUMAR, atenuar, color_de_tono, mezclar

BLANCO = (255, 255, 255)
ANGULO_DORADO = 2.39996
NODOS = 36
ANGULOS = [i / NODOS * math.tau for i in range(NODOS)]
DIRECCIONES = [(math.cos(a), math.sin(a)) for a in ANGULOS]
# Se dibuja al doble de tamano y se reduce: asi los bordes quedan suaves
ESCALA = 2
# De donde viene la luz que da el reflejo en la membrana
ANGULO_DE_LUZ = -2.2


def color_de(organismo):
    """Cada familia tiene su color, que cambia poco a poco al heredarse.
    Palidece y titila con el hambre, y se aclara con el miedo."""
    if organismo.especie == "depredador":
        color = ajustes.COLOR_DEPREDADOR
    else:
        color = color_de_tono(organismo.tono, 1 - 0.55 * max(0, organismo.hambre - 0.5))
        color = mezclar(color, BLANCO, organismo.miedo * 0.3)
    apagon = max(0, organismo.hambre - 0.6) * (0.9 + 0.5 * math.sin(organismo.edad * 7))
    vida = 0.4 + 0.6 * organismo.vida / ajustes.VIDA_MAXIMA
    return atenuar(color, vida * (1 - apagon))


def _borde_del_circulo(angulo, distancia, hacia, radio):
    """A que distancia del origen, mirando hacia `angulo`, queda el borde
    lejano de un circulo desplazado. Devuelve 0 si no se cruzan."""
    desvio = angulo - hacia
    alto = distancia * math.sin(desvio)
    if abs(alto) >= radio:
        return 0
    return max(0, distancia * math.cos(desvio) + math.sqrt(radio ** 2 - alto ** 2))


class Cuerpo:
    """La parte blanda de una celula. La membrana es un anillo de resortes que
    se deforma con la inercia y los choques, y vuelve sola a su forma."""

    def __init__(self, organismo):
        self.bulto = [0.0] * NODOS      # cuanto sobresale cada nodo
        self.impulso = [0.0] * NODOS
        self.posicion = Vector2(organismo.posicion)
        self.velocidad = Vector2()
        self.nucleo = Vector2()         # el nucleo se retrasa al acelerar
        self.pulso = 0                  # onda de luz al comer
        self.brazo = 0                  # cuanto se estira hacia la presa
        self.hacia_presa = 0

        # Cada celula se redibuja un cuadro si y otro no, por turnos; entre
        # medio solo se mueve su imagen. No se nota y cuesta la mitad.
        self.turno = organismo.semilla
        self.tiempo = 0
        self.imagen = None
        self.vieja = True

        azar = random.Random(organismo.semilla)
        self.organelos = [
            (tipo, azar.uniform(0, math.tau), azar.uniform(0.42, 0.72),
             azar.uniform(0.8, 1.25), azar.choice((-1, 1)) * azar.uniform(0.15, 0.4))
            for tipo in ("mitocondria",) * 3 + ("vacuola",) * 2
        ]
        self.granulos = [
            (azar.uniform(0, math.tau), 0.85 * math.sqrt(azar.random()),
             azar.uniform(0.2, 0.7))
            for _ in range(16)
        ]
        self.brazos = [
            (i / 6 * math.tau + azar.uniform(-0.3, 0.3), azar.uniform(0, math.tau),
             azar.uniform(0.5, 0.9))
            for i in range(6)
        ]

    def actualizar(self, organismo, vecinos, dt):
        dt = min(dt, 1 / 30)
        radio = organismo.radio
        self.pulso = max(0, self.pulso - dt * 0.9)

        # Inercia: al cambiar de velocidad el contenido se queda atras
        velocidad = (organismo.posicion - self.posicion) / dt
        if velocidad.length() > 400:
            velocidad = Vector2()       # recien dividida: no es un movimiento
        self.posicion = Vector2(organismo.posicion)
        cambio = (velocidad - self.velocidad).rotate_rad(-organismo.direccion)
        self.velocidad = velocidad
        empuje_x, empuje_y = -cambio.x / radio * 1.2, -cambio.y / radio * 1.2
        atraso = velocidad.rotate_rad(-organismo.direccion) * -0.05
        self.nucleo += (atraso - self.nucleo) * min(1, 5 * dt)

        # Agitacion constante, mas fuerte con miedo o tras un sobresalto
        agitacion = 1.1 + 3 * organismo.temblor + 1.5 * organismo.miedo
        for _ in range(3):
            self.impulso[random.randrange(NODOS)] += random.gauss(0, agitacion) * dt * 22

        bulto, impulso = self.bulto, self.impulso
        for i, (cx, cy) in enumerate(DIRECCIONES):
            tension = bulto[i - 1] + bulto[(i + 1) % NODOS] - 2 * bulto[i]
            impulso[i] += (
                (220 * tension - 45 * bulto[i] - 5 * impulso[i]) * dt
                + empuje_x * cx + empuje_y * cy
            )
        self.bulto = [
            max(-0.3, min(0.3, b + v * dt)) for b, v in zip(bulto, impulso)
        ]

        # Al tocarse, las membranas se aplastan una contra otra
        for vecino in vecinos:
            hacia = vecino.posicion - organismo.posicion
            distancia = hacia.length()
            if not 0 < distancia < (radio + vecino.radio) * 1.1:
                continue
            pared = distancia * radio / (radio + vecino.radio) / radio - 0.04
            angulo = math.atan2(hacia.y, hacia.x) - organismo.direccion
            for i, a in enumerate(ANGULOS):
                frente = math.cos(a - angulo)
                if frente > 0.2:
                    limite = max(-0.35, pared / frente - 1)
                    if self.bulto[i] > limite:
                        self.bulto[i] += (limite - self.bulto[i]) * 0.5
                        self.impulso[i] *= 0.6

        self.buscar_presa(organismo, dt)

    def buscar_presa(self, organismo, dt):
        """Los depredadores estiran un brazo hacia lo que persiguen."""
        presa = getattr(organismo, "presa", None)
        objetivo = 0
        if presa and presa.disponible:
            hacia = presa.posicion - organismo.posicion
            self.hacia_presa = math.atan2(hacia.y, hacia.x) - organismo.direccion
            objetivo = 1 if organismo.estado == "atacando" else 0.45
        self.brazo += (objetivo - self.brazo) * min(1, 4 * dt)


class Celulas:
    def __init__(self, luz):
        self.luz = luz
        self.cuerpos = {}
        self.lienzos = {}
        self.cuadro = 0
        self.ritmo = 0          # promedio de segundos por cuadro

    def actualizar(self, mundo, dt):
        todos = mundo.organismos + mundo.depredadores
        self.cuerpos = {o: self.cuerpos.get(o) or Cuerpo(o) for o in todos}
        self.cuadro += 1
        # Si el computador va justo, se repintan con menos frecuencia
        self.ritmo += (dt - self.ritmo) * 0.05
        cada = 2 if self.ritmo < 0.021 else 3
        for organismo, cuerpo in self.cuerpos.items():
            cuerpo.tiempo += dt
            if (self.cuadro + cuerpo.turno) % cada:
                continue
            x, y = organismo.posicion
            vecinos = [
                otro for otro in todos
                if otro is not organismo
                and abs(otro.posicion.x - x) < 60 and abs(otro.posicion.y - y) < 60
            ]
            cuerpo.actualizar(organismo, vecinos, cuerpo.tiempo)
            cuerpo.tiempo = 0
            cuerpo.vieja = True
        for suceso in mundo.sucesos:
            if suceso.tipo in ("comer", "cazar") and suceso.organismo in self.cuerpos:
                self.cuerpos[suceso.organismo].pulso = 1

    # --- Forma ---

    def calcular_borde(self, organismo, cuerpo, radio, separacion):
        """Puntos de la membrana, relativos al centro y al rumbo."""
        t = organismo.edad
        cazador = organismo.especie == "depredador"
        largo, ancho = 1, 1
        if not separacion:
            # Las veloces son alargadas, y todas se contraen con cada brazada
            largo = 1 + 0.45 * (organismo.proporcion("velocidad") - 1)
            largo = max(0.85, min(1.4, largo + 0.1 * math.sin(organismo.nado)))
            ancho = 1 / largo

        lobulos = round(organismo.lobulos)
        bordes = []
        for angulo, bulto in zip(ANGULOS, cuerpo.bulto):
            forma = 1 + bulto + 0.03 * math.sin(angulo * 2 - t * 1.5)
            if separacion:
                bordes.append(forma * max(
                    _borde_del_circulo(angulo, separacion, math.pi / 2, radio),
                    _borde_del_circulo(angulo, separacion, -math.pi / 2, radio),
                ))
                continue
            if cazador:
                forma -= 0.1
                for hacia, fase, ritmo in cuerpo.brazos:
                    cerca = math.cos(angulo - hacia - 0.3 * math.sin(t * 0.4 + fase))
                    if cerca > 0.5:
                        forma += 0.62 * cerca ** 26 * (0.6 + 0.4 * math.sin(t * ritmo * 2 + fase))
                cerca = math.cos(angulo - cuerpo.hacia_presa)
                if cuerpo.brazo > 0.02 and cerca > 0.5:
                    forma += 0.8 * cuerpo.brazo * cerca ** 14
            else:
                # Forma de gota: mas ancha adelante
                forma += 0.09 * math.cos(angulo)
                forma += organismo.relieve * 0.7 * math.sin(
                    angulo * lobulos + t * 1.8 + organismo.fase)
            bordes.append(radio * forma)

        absorcion = organismo.absorcion
        if absorcion:
            # La membrana se estira hasta rodear el alimento y luego se recoge
            hacia = math.atan2(absorcion.desplazamiento.y, absorcion.desplazamiento.x)
            hacia -= organismo.direccion
            abrazo = min(1, absorcion.avance * 5)
            dentro = absorcion.radio * (1 - 0.5 * absorcion.avance) + 5
            distancia = absorcion.desplazamiento.length()
            for i, angulo in enumerate(ANGULOS):
                borde = _borde_del_circulo(angulo, distancia, hacia, dentro)
                bordes[i] += max(0, borde - bordes[i]) * abrazo
            bordes = [
                (bordes[i - 1] + 2 * bordes[i] + bordes[(i + 1) % NODOS]) / 4
                for i in range(NODOS)
            ]
        return [
            (cx * b * largo, cy * b * ancho) for (cx, cy), b in zip(DIRECCIONES, bordes)
        ]

    # --- Dibujo ---

    def dibujar(self, organismo):
        cuerpo = self.cuerpos.get(organismo)
        if not cuerpo:
            cuerpo = self.cuerpos[organismo] = Cuerpo(organismo)
        x, y = organismo.posicion
        color = color_de(organismo)

        # Halo doble que late: uno intenso y otro amplio
        ritmo = 5 if organismo.especie == "depredador" else 2.6
        latido = 0.85 + 0.15 * math.sin(organismo.edad * ritmo + organismo.fase)
        latido += 0.5 * cuerpo.pulso + 0.35 * cuerpo.brazo
        self.luz.brillar(x, y, atenuar(color, 0.42 * latido), int(organismo.radio * 1.9))
        self.luz.brillar(x, y, atenuar(color, 0.3 * latido), int(organismo.radio * 3.8))

        if cuerpo.vieja:
            self.pintar(organismo, cuerpo, color)
            cuerpo.vieja = False
        medio = cuerpo.imagen.get_width() // 2
        self.luz.pantalla.blit(cuerpo.imagen, (round(x) - medio, round(y) - medio),
                               special_flags=SUMAR)

        self.dibujar_absorcion(organismo, color)
        if organismo.alerta > 0:
            self.dibujar_alerta(organismo)

    def pintar(self, organismo, cuerpo, color):
        """Pinta la celula completa en su propia imagen."""
        radio = organismo.radio
        cazador = organismo.especie == "depredador"
        vida = 0.4 + 0.6 * organismo.vida / ajustes.VIDA_MAXIMA
        if cazador:
            interior = atenuar(ajustes.COLOR_INTERIOR_DEPREDADOR, vida)
            nuclear = atenuar((255, 190, 90), vida)
        else:
            interior = atenuar(color_de_tono((organismo.tono + 0.13) % 1, 0.75), vida)
            nuclear = atenuar(color_de_tono((organismo.tono - 0.1) % 1, 0.45), vida)

        separacion = 0
        if organismo.division is not None:
            separacion = organismo.separacion_al_dividirse(organismo.division)
            radio = organismo.radio_al_dividirse(organismo.division)
        borde = self.calcular_borde(organismo, cuerpo, radio, separacion)

        # Lienzo propio, al doble de tamano
        medio = int(organismo.radio * (2.9 if cazador else 2.4) / 8 + 1) * 8
        lado = medio * 2
        if lado not in self.lienzos:
            self.lienzos[lado] = pygame.Surface((lado * ESCALA, lado * ESCALA))
        lienzo = self.lienzos[lado]
        lienzo.fill((0, 0, 0))

        coseno, seno = math.cos(organismo.direccion) * ESCALA, math.sin(organismo.direccion) * ESCALA
        # La parte decimal evita que la celula avance a saltos de un pixel
        x, y = organismo.posicion
        cx, cy = (medio + x - round(x)) * ESCALA, (medio + y - round(y)) * ESCALA

        def en_lienzo(adelante, costado):
            return (cx + adelante * coseno - costado * seno,
                    cy + adelante * seno + costado * coseno)

        if cazador:
            self.dibujar_filamentos(lienzo, organismo, cuerpo, borde, color, en_lienzo)
        else:
            if not separacion:
                self.dibujar_flagelo(lienzo, organismo, borde, color, en_lienzo)
            self.dibujar_cilios(lienzo, organismo, borde, color, en_lienzo)

        # Citoplasma: mas luminoso cerca del borde, como una gota translucida
        for tamano, fuerza in ((1, 0.40), (0.93, 0.29), (0.84, 0.21), (0.72, 0.15)):
            pygame.draw.polygon(
                lienzo, atenuar(mezclar(color, interior, 1 - tamano), fuerza),
                [en_lienzo(a * tamano, b * tamano) for a, b in borde])

        self.dibujar_organelos(lienzo, organismo, cuerpo, borde, color, interior, en_lienzo)
        for mitad in ((separacion, -separacion) if separacion else (0,)):
            self.dibujar_nucleo(lienzo, organismo, cuerpo, radio, mitad, nuclear, vida, en_lienzo)
        self.dibujar_membrana(lienzo, organismo, cuerpo, borde, color, vida, en_lienzo)

        cuerpo.imagen = pygame.transform.smoothscale(lienzo, (lado, lado))

    def dibujar_flagelo(self, lienzo, organismo, borde, color, en_lienzo):
        """La cola con la que nadan, ondulando de la base a la punta."""
        atras = borde[NODOS // 2][0]
        extension = organismo.radio * 1.35
        color = mezclar(color, BLANCO, 0.35 * max(color) / 255)
        tramos = 11
        anterior = en_lienzo(atras, 0)
        for i in range(1, tramos + 1):
            f = i / tramos
            onda = math.sin(organismo.nado * 1.6 - f * 5.5) * organismo.radio * 0.34 * f
            punto = en_lienzo(atras - extension * f, onda)
            pygame.draw.line(lienzo, atenuar(color, 0.95 - 0.6 * f), anterior, punto,
                             max(1, round(5 * (1 - f))))
            anterior = punto

    def dibujar_cilios(self, lienzo, organismo, borde, color, en_lienzo):
        """Pelitos que baten en ola. Son mas largos cuanto mejor es el olfato."""
        extension = 0.2 * organismo.proporcion("rango_olfato") ** 1.5
        tenue = atenuar(color, 0.6)
        for i in range(0, NODOS, 2):
            a, b = borde[i]
            golpe = math.sin(organismo.edad * 9 - i * 0.7) * 0.16
            pygame.draw.line(
                lienzo, tenue, en_lienzo(a, b),
                en_lienzo(a * (1 + extension) - b * golpe, b * (1 + extension) + a * golpe), 2)

    def dibujar_filamentos(self, lienzo, organismo, cuerpo, borde, color, en_lienzo):
        """Hilos sensibles con la punta encendida, que se tienden hacia la presa."""
        t = organismo.edad
        tenue = atenuar(color, 0.7)
        punta = atenuar(ajustes.COLOR_INTERIOR_DEPREDADOR, 0.6 + 0.4 * cuerpo.brazo)
        for i in range(0, NODOS, 3):
            a, b = borde[i]
            hacia_presa = max(0, math.cos(ANGULOS[i] - cuerpo.hacia_presa)) * cuerpo.brazo
            extension = 0.24 + 0.08 * math.sin(t * 2 + i) + 0.25 * hacia_presa
            puntos = [en_lienzo(a, b)]
            for paso in (1, 2, 3):
                f = paso / 3 * extension
                curva = math.sin(t * 4 + i * 1.7 - paso * 0.9) * 0.09 * paso
                puntos.append(en_lienzo(a * (1 + f) - b * curva, b * (1 + f) + a * curva))
            pygame.draw.lines(lienzo, tenue, False, puntos, 2)
            pygame.draw.circle(lienzo, punta, puntos[-1], 3)

    def dibujar_organelos(self, lienzo, organismo, cuerpo, borde, color, interior, en_lienzo):
        """Todo circula despacio por dentro, arrastrado por el citoplasma."""
        t = organismo.edad
        flujo = t + organismo.nado * 0.15

        def adentro(angulo, distancia):
            # Se mide contra el borde real, para que nada se salga
            a, b = borde[int(angulo / math.tau * NODOS) % NODOS]
            return a * distancia, b * distancia

        for tipo, angulo, distancia, tamano, ritmo in cuerpo.organelos:
            a, b = adentro(angulo + flujo * ritmo, distancia)
            grosor = organismo.radio * 0.17 * tamano
            if tipo == "vacuola":
                centro = en_lienzo(a, b)
                r = grosor * ESCALA * (1.15 + 0.2 * math.sin(t * 1.4 + angulo))
                pygame.draw.circle(lienzo, atenuar(color, 0.1), centro, r)
                pygame.draw.circle(lienzo, atenuar(color, 0.6), centro, r, 1)
                pygame.draw.circle(lienzo, atenuar(BLANCO, 0.6),
                                   (centro[0] - r * 0.35, centro[1] - r * 0.35), 1)
            else:
                giro = angulo * 3 + t * ritmo * 1.5
                dx, dy = math.cos(giro) * grosor * 1.2, math.sin(giro) * grosor * 1.2
                p, q = en_lienzo(a - dx, b - dy), en_lienzo(a + dx, b + dy)
                ancho = max(3, round(grosor * 2.1))
                fuerte = atenuar(interior, 0.75)
                pygame.draw.line(lienzo, fuerte, p, q, ancho)
                pygame.draw.circle(lienzo, fuerte, p, ancho / 2)
                pygame.draw.circle(lienzo, fuerte, q, ancho / 2)
                pygame.draw.line(lienzo, atenuar(interior, 0.3), p, q, 1)

        # Granulos de energia: cuantos mas, mejor alimentada
        cantidad = 2 + int(14 * organismo.energia / ajustes.ENERGIA_MAXIMA)
        for angulo, distancia, ritmo in cuerpo.granulos[:cantidad]:
            brillo = 0.65 + 0.35 * math.sin(t * 3 + angulo * 5)
            pygame.draw.circle(
                lienzo, atenuar(mezclar(interior, BLANCO, 0.45), brillo),
                en_lienzo(*adentro(angulo + flujo * ritmo, distancia)), 2)

    def dibujar_nucleo(self, lienzo, organismo, cuerpo, radio, mitad, color, vida, en_lienzo):
        """Mayor cuanto mejor es la vista. Se retrasa cuando la celula acelera."""
        t = organismo.edad
        vista = max(0.8, min(1.35, organismo.proporcion("rango_visual")))
        r = radio * 0.33 * vista * ESCALA * (1 + 0.05 * math.sin(t * 2.6))
        limite = radio * 0.25
        a = radio * 0.12 + max(-limite, min(limite, cuerpo.nucleo.x))
        b = mitad + max(-limite, min(limite, cuerpo.nucleo.y))
        centro = en_lienzo(a, b)
        pygame.draw.circle(lienzo, atenuar(color, 0.28), centro, r)
        pygame.draw.circle(lienzo, atenuar(color, 0.42), centro, r * 0.75)
        pygame.draw.circle(lienzo, atenuar(color, 0.95), centro, r, 2)
        # Hebras de cromatina
        for i in range(5):
            angulo = t * 0.5 + i * ANGULO_DORADO
            pygame.draw.circle(
                lienzo, atenuar(color, 0.85),
                (centro[0] + math.cos(angulo) * r * 0.55,
                 centro[1] + math.sin(angulo) * r * 0.55), 1.5)
        pygame.draw.circle(lienzo, atenuar(BLANCO, vida), centro, max(2, r * 0.32))

    def dibujar_membrana(self, lienzo, organismo, cuerpo, borde, color, vida, en_lienzo):
        """Doble capa irisada, con un reflejo del lado de la luz."""
        t = organismo.edad
        puntos = [en_lienzo(a, b) for a, b in borde]
        pygame.draw.aalines(lienzo, atenuar(color, 0.45), True,
                            [en_lienzo(a * 0.86, b * 0.86) for a, b in borde])

        # El color cambia un poco a lo largo del borde, como en una burbuja
        if organismo.especie == "depredador":
            vecino_a, vecino_b = (255, 110, 30), (255, 30, 190)
        else:
            vecino_a = color_de_tono(organismo.tono - 0.09)
            vecino_b = color_de_tono(organismo.tono + 0.09)
        nivel = max(color) / 255
        irisados = [
            mezclar(color, atenuar(vecino_a if k < 0 else vecino_b, nivel), abs(k) * 0.7)
            for k in (math.sin(i / 12 * math.tau) for i in range(12))
        ]
        luz = ANGULO_DE_LUZ - organismo.direccion
        for i, angulo in enumerate(ANGULOS):
            tono = irisados[int(i / NODOS * 24 + t * 2.5) % 12]
            frente = math.cos(angulo - luz)
            blancura = 0.12 + 0.3 * max(0, frente) ** 3
            if cuerpo.pulso > 0:
                # Una onda de luz recorre la membrana despues de comer
                onda = math.cos(angulo - cuerpo.pulso * math.tau * 2)
                blancura += 0.6 * cuerpo.pulso * max(0, onda) ** 4
            pygame.draw.line(
                lienzo, atenuar(mezclar(tono, BLANCO, blancura * nivel), 0.86 + 0.14 * frente),
                puntos[i - 1], puntos[i], 4)

        centro = round(luz / math.tau * NODOS)
        reflejo = [
            en_lienzo(borde[(centro + i) % NODOS][0] * 0.74, borde[(centro + i) % NODOS][1] * 0.74)
            for i in range(-3, 3)
        ]
        pygame.draw.lines(lienzo, atenuar(mezclar(color, BLANCO, 0.6), 0.75 * vida), False, reflejo, 3)

    def dibujar_absorcion(self, organismo, membrana):
        """Los puntos del alimento se reparten por la celula y toman su color."""
        absorcion = organismo.absorcion
        if not absorcion:
            return
        avance = absorcion.avance
        alimento = absorcion.alimento
        if alimento.especie == "planta":
            propio = ajustes.COLOR_PLANTA
            cantidad = 4 + int(17 * alimento.valor_energetico / alimento.valor_maximo)
        else:
            propio = color_de_tono(alimento.tono)
            cantidad = 26

        centro = organismo.posicion + absorcion.desplazamiento
        queda = min(1, (1 - avance) * 2.5)
        self.luz.brillar(centro.x, centro.y, atenuar(propio, queda * 0.6),
                         int(absorcion.radio * 2 + organismo.radio * avance))

        extension = absorcion.radio + (organismo.radio * 0.8 - absorcion.radio) * avance
        color = atenuar(mezclar(propio, membrana, avance * 1.2 - 0.2), queda)
        for i in range(cantidad):
            distancia = extension * math.sqrt(i / cantidad)
            angulo = alimento.semilla + i * ANGULO_DORADO + avance * 3
            self.luz.brillar(centro.x + math.cos(angulo) * distancia,
                             centro.y + math.sin(angulo) * distancia, color, 5, 1)

    def dibujar_alerta(self, organismo):
        """Destello con el que una criatura avisa que hay peligro."""
        x, y = organismo.posicion
        self.luz.brillar(x, y, atenuar(BLANCO, organismo.alerta * 0.6), int(organismo.radio * 3.5))
        radio = organismo.radio + (1 - organismo.alerta) * 60
        for i in range(28):
            angulo = i / 28 * math.tau
            self.luz.brillar(x + math.cos(angulo) * radio, y + math.sin(angulo) * radio,
                             atenuar(BLANCO, organismo.alerta * 0.8), 5, 1)
