ANCHO_VENTANA = 700
ALTO_VENTANA = 700

FPS = 60

TITULO = "Ecosistema"

# --- Criaturas (las que comen plantas) ---
CANTIDAD_CRIATURAS = 12
CRIATURAS_MAXIMAS = 45           # tope para que no se ponga lento
VIDA_MAXIMA = 100
ENERGIA_MAXIMA = 100
RADIO_CRIATURA = 17
VELOCIDAD_CRIATURA = 55          # pixeles por segundo
GIRO_CRIATURA = 3.5              # radianes por segundo
VARIACION_INDIVIDUAL = 0.2       # las primeras nacen hasta un 20 % distintas

# Olfato: detecta en todas las direcciones, pero cerca y con poca precision
RANGO_OLFATO = 95
# Vista: llega mas lejos y es exacta, pero solo ve hacia adelante
RANGO_VISUAL = 170
ANGULO_VISUAL = 100              # apertura total en grados
SEGUNDOS_ENTRE_PERCEPCIONES = 0.1

GASTO_REPOSO = 1.0               # energia por segundo solo por existir
GASTO_MOVIMIENTO = 1.6           # energia extra por segundo a velocidad normal
DANIO_POR_HAMBRE = 8             # vida que pierde por segundo sin energia
CURACION = 4                     # vida que recupera por segundo bien alimentada
ENERGIA_PARA_CURARSE = 50

# Sensaciones, de 0 a 1
HAMBRE_PARA_BUSCAR = 0.25        # desde aqui busca comida
PRISA_POR_HAMBRE = 0.35          # cuanto acelera cuando esta desesperada
SEGUNDOS_DE_MIEDO = 3            # lo que tarda en calmarse
IMPULSO_AL_HUIR = 1.7            # veces su velocidad normal

# Absorber una planta
SEGUNDOS_PARA_ABSORBER = 2.5

# Reproduccion: la celula se divide en dos y reparte su energia
ENERGIA_PARA_DIVIDIRSE = 85
SEGUNDOS_ENTRE_DIVISIONES = 32
SEGUNDOS_DIVIDIENDOSE = 2.5
SEGUNDOS_PARA_CRECER = 12
MUTACION = 0.08                  # cuanto puede cambiar cada hija

# --- Plantas ---
PLANTAS_INICIALES = 22
PLANTAS_MAXIMAS = 40
SEGUNDOS_ENTRE_PLANTAS = 0.65
ENERGIA_PLANTA = 40
CRECIMIENTO_PLANTA = 8           # energia que gana por segundo hasta madurar

# --- Colores neon ---
COLOR_FONDO = (0, 0, 0)
COLOR_POLVO = (150, 15, 60)
COLOR_MEMBRANA = (0, 235, 255)
COLOR_HAMBRE = (170, 70, 255)     # hacia aqui cambia cuando tiene hambre
COLOR_INTERIOR = (40, 120, 255)
COLOR_NUCLEO = (255, 255, 255)
COLOR_PLANTA = (150, 255, 20)
COLOR_BROTE = (30, 220, 70)
COLOR_TEXTO = (150, 190, 200)
COLOR_PELIGRO = (255, 50, 90)

# --- Brillo ---
SEGUNDOS_DE_ESTELA = 1.3         # cuanto tarda en apagarse la luz que dejan
FUERZA_RESPLANDOR = 0.4          # 0 lo quita, 1 es el maximo
