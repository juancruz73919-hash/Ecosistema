ANCHO_VENTANA = 700
ALTO_VENTANA = 700

FPS = 60

TITULO = "Ecosistema"

# --- Criaturas (las que comen plantas) ---
CANTIDAD_CRIATURAS = 14
VIDA_MAXIMA = 100
ENERGIA_MAXIMA = 100
RADIO_CRIATURA = 17
VELOCIDAD_CRIATURA = 55          # pixeles por segundo
GIRO_CRIATURA = 3.5              # radianes por segundo
VARIACION_INDIVIDUAL = 0.2       # cada criatura nace hasta un 20 % distinta

# Olfato: detecta en todas las direcciones, pero cerca y con poca precision
RANGO_OLFATO = 95
# Vista: llega mas lejos y es exacta, pero solo ve hacia adelante
RANGO_VISUAL = 170
ANGULO_VISUAL = 100              # apertura total en grados

GASTO_REPOSO = 1.0               # energia por segundo solo por existir
GASTO_MOVIMIENTO = 1.6           # energia extra por segundo a velocidad maxima
DANIO_POR_HAMBRE = 8             # vida que pierde por segundo sin energia
CURACION = 4                     # vida que recupera por segundo bien alimentada
ENERGIA_PARA_CURARSE = 50
ENERGIA_CON_HAMBRE = 80          # por debajo de esto busca comida
ENERGIA_SATISFECHA = 98           # al llegar aqui deja de comer y se va
MORDISCO = 30                    # energia que come por segundo

# --- Plantas ---
PLANTAS_INICIALES = 22
PLANTAS_MAXIMAS = 32
SEGUNDOS_ENTRE_PLANTAS = 0.9
ENERGIA_PLANTA = 40
CRECIMIENTO_PLANTA = 8           # energia que gana por segundo hasta madurar

# --- Colores neon ---
COLOR_FONDO = (0, 0, 0)
COLOR_POLVO = (150, 15, 60)
COLOR_MEMBRANA = (0, 235, 255)
COLOR_INTERIOR = (40, 120, 255)
COLOR_NUCLEO = (255, 255, 255)
COLOR_PLANTA = (150, 255, 20)
COLOR_BROTE = (30, 220, 70)
COLOR_TEXTO = (150, 190, 200)
COLOR_PELIGRO = (255, 50, 90)
