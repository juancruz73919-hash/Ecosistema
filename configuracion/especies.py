"""Las razas de seres vivos y los tipos de planta. Aqui se ajusta cada una."""

from dataclasses import dataclass

from configuracion import ajustes


@dataclass(frozen=True)
class Planta:
    nombre: str
    descripcion: str
    color: tuple
    zona: str               # donde abunda; "" es el campo abierto
    energia: float          # respecto a ENERGIA_PLANTA
    cupo: float             # parte maxima de todas las plantas


PLANTAS = {
    "racimo": Planta("Racimo", "Crece en casi todas partes", (150, 255, 20), "", 1, 0.34),
    "helecho": Planta("Helecho", "Brota en el campo abierto", (20, 225, 70), "", 1, 0.26),
    "loto": Planta("Loto", "Abunda en los oasis", (80, 225, 165), "oasis", 1.1, 0.34),
    "cactus": Planta("Cactus", "Vive en los desiertos", (255, 165, 40), "desierto", 1.2, 0.12),
    "espora": Planta("Espora", "Vive en las zonas tóxicas", (240, 240, 0), "toxica", 1.2, 0.14),
}

# Que brota en cada zona, y con que frecuencia
BROTES = {
    "": {"racimo": 42, "helecho": 34, "loto": 24},
    "oasis": {"loto": 62, "racimo": 22, "helecho": 16},
    "desierto": {"cactus": 1},
    "toxica": {"espora": 85, "racimo": 15},
}


@dataclass(frozen=True)
class Raza:
    nombre: str
    descripcion: str
    formas: tuple           # figuras que puede heredar; se dibujan en formas.py
    tonos: tuple            # el color de sus familias se mueve entre estos dos
    velocidad: float
    radio_adulto: float
    rango_olfato: float
    rango_visual: float
    gasto: float = 1
    resistencia: float = 1  # divide el dano que recibe
    # Presas
    dieta: tuple = ()
    provecho: float = 1     # cuanto aprovecha la energia de su comida
    curacion: float = 0     # vida que recupera al terminar de comer
    aguante: float = 0      # con cuanta resistencia al veneno y al calor empieza
    # Depredadores
    impulso: float = 1      # veces su velocidad al atacar
    aliento: float = 1      # segundos que aguanta atacando
    descanso: float = 1     # segundos que tarda en recuperarse
    espera_division: float = ajustes.SEGUNDOS_ENTRE_DIVISIONES

    @property
    def rasgos(self):
        """Lo que se hereda, con su valor tipico."""
        return {"velocidad": self.velocidad, "radio_adulto": self.radio_adulto,
                "rango_olfato": self.rango_olfato, "rango_visual": self.rango_visual}


PRESAS = {
    "errante": Raza(
        "Errante", "Come cualquier planta, pero aprovecha poco de cada una",
        ("poligonos", "anillos"), (0.45, 0.57),
        velocidad=55, radio_adulto=12, rango_olfato=75, rango_visual=140,
        dieta=tuple(PLANTAS), provecho=0.6, aguante=0.35),
    "versatil": Raza(
        "Versátil", "Come tres plantas y las aprovecha bien",
        ("constelacion", "espiral"), (0.58, 0.70),
        velocidad=55, radio_adulto=12, rango_olfato=75, rango_visual=145,
        dieta=("racimo", "helecho", "loto"), provecho=0.95, curacion=10),
    "devota": Raza(
        "Devota", "Solo come loto, y con uno se recupera enormemente",
        ("rosa", "nudo"), (0.71, 0.83),
        velocidad=57, radio_adulto=12, rango_olfato=90, rango_visual=175, gasto=0.85,
        dieta=("loto",), provecho=2.2, curacion=70),
}

DEPREDADORES = {
    "coloso": Raza(
        "Coloso", "Lento, pero grande y resistente",
        ("fortaleza", "estrella"), (0.97, 0.97),
        velocidad=40, radio_adulto=25, rango_olfato=120, rango_visual=190,
        gasto=0.72, resistencia=2.5, impulso=2.1, aliento=5, descanso=6,
        espera_division=65),
    "centella": Raza(
        "Centella", "Rápida, pero frágil, y se cansa enseguida",
        ("rayo", "vortice"), (0.04, 0.04),
        velocidad=66, radio_adulto=13, rango_olfato=90, rango_visual=200,
        gasto=0.95, resistencia=0.5, impulso=2.3, aliento=1.3, descanso=4.5,
        espera_division=65),
}

LEVIATAN = Raza(
    "Superdepredador", "Enorme y raro: solo caza depredadores",
    ("leviatan",), (0.12, 0.12),
    velocidad=ajustes.VELOCIDAD_GIGANTE, radio_adulto=ajustes.RADIO_GIGANTE,
    rango_olfato=ajustes.OLFATO_GIGANTE, rango_visual=ajustes.VISTA_GIGANTE,
    gasto=ajustes.GASTO_GIGANTE, resistencia=6)

# Solo las lucen las especies que aparecen durante la partida
FORMAS_NUEVAS = ("mariposa", "helice", "corona", "prisma", "medusa", "copo")
TONOS_DE_PRESAS = (0.42, 0.92)

RAZAS = {**PRESAS, **DEPREDADORES, "leviatan": LEVIATAN}
RASGOS = {nombre: raza.rasgos for nombre, raza in RAZAS.items()}
