ANCHO_VENTANA = 1200
ALTO_VENTANA = 700

# El mundo es mas grande que la ventana: se recorre con la camara
ANCHO_MUNDO = 3000
ALTO_MUNDO = 1750
ZOOM_INICIAL = 0.75
ZOOM_MAXIMO = 3

# Tope de seres vivos a la vez, sumando criaturas y depredadores
SERES_MAXIMOS = 1000

FPS = 60

TITULO = "Ecosistema"

# --- Criaturas (las que comen plantas) ---
CANTIDAD_CRIATURAS = 400
VIDA_MAXIMA = 100
ENERGIA_MAXIMA = 100
RADIO_CRIATURA = 12
VELOCIDAD_CRIATURA = 55          # pixeles por segundo
GIRO_CRIATURA = 3.5              # radianes por segundo
VARIACION_INDIVIDUAL = 0.2       # los primeros nacen hasta un 20 % distintos

# Olfato: detecta en todas las direcciones, pero cerca y con poca precision
RANGO_OLFATO = 75
# Vista: llega mas lejos y es exacta, pero solo ve hacia adelante
RANGO_VISUAL = 140
ANGULO_VISUAL = 100              # apertura total en grados
SEGUNDOS_ENTRE_PERCEPCIONES = 0.2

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
SEGUNDOS_ENTRE_DIVISIONES = 20
SEGUNDOS_DIVIDIENDOSE = 2.5
SEGUNDOS_PARA_CRECER = 12
MUTACION = 0.1                   # cuanto puede cambiar cada hija
MUTACION_TONO = 0.02             # cuanto cambia su color
MUTACION_DE_FORMA = 0.12         # probabilidad de nacer con otra figura
LONGEVIDAD = 170                 # segundos que vive sin dividirse

# --- Grupos ---
PARENTESCO = 0.06                # diferencia de tono para ser de la familia
FUERZA_DE_GRUPO = 0.9            # 0 las deja nadar solas
SEGUNDOS_DE_ALERTA = 0.7         # lo que dura el destello de peligro

# --- Depredadores ---
CANTIDAD_DEPREDADORES = 20
DEPREDADORES_MAXIMOS = 36
PRESAS_POR_DEPREDADOR = 20       # con menos presas que esto no se dividen
RADIO_DEPREDADOR = 17
VELOCIDAD_DEPREDADOR = 50
OLFATO_DEPREDADOR = 95
VISTA_DEPREDADOR = 180
HAMBRE_PARA_CAZAR = 0.45
IMPULSO_AL_ATACAR = 2.1
DISTANCIA_DE_ATAQUE = 110
SEGUNDOS_DE_ALIENTO = 2.2        # cuanto aguanta corriendo
SEGUNDOS_DE_DESCANSO = 5         # cuanto tarda en recuperar el aliento
ENERGIA_POR_PRESA = 55
GASTO_DEPREDADOR = 0.95          # comparado con una criatura
SEGUNDOS_ENTRE_CAMADAS = 70

# Si una especie desaparece, llega una nueva desde el borde
SEGUNDOS_PARA_MIGRAR = 20
TAMANO_DE_MIGRACION = 12
MINIMO_DE_CRIATURAS = 30

# --- Plantas ---
PLANTAS_INICIALES = 500
PLANTAS_MAXIMAS = 900
PLANTAS_POR_SEGUNDO = 42
ENERGIA_PLANTA = 45
CRECIMIENTO_PLANTA = 8           # energia que gana por segundo hasta madurar

# Al morir, el cuerpo abona el suelo y ahi brotan plantas
PLANTAS_POR_CUERPO = 2
SEGUNDOS_PARA_ABONAR = 6

# --- Ambiente ---
SEGUNDOS_POR_DIA = 90            # un dia completo, con su noche
VISTA_DE_NOCHE = 0.6             # de noche ven menos; el olfato no cambia
FUERZA_CORRIENTE = 11            # pixeles por segundo

# --- Sonido ---
VOLUMEN = 0.35                   # de 0 a 1

# --- Colores neon ---
COLOR_FONDO = (0, 0, 0)          # de noche
COLOR_DIA = (5, 13, 24)          # de dia, apenas un tinte
COLOR_POLVO = (150, 15, 60)
COLOR_VISTA = (0, 235, 255)
TONOS_DE_FAMILIA = (0.47, 0.55, 0.65, 0.77)  # turquesa, celeste, azul, violeta
TONO_MINIMO, TONO_MAXIMO = 0.45, 0.83        # el verde y el rojo estan ocupados
COLOR_DEPREDADOR = (255, 30, 75)
COLOR_HAMBRE = (170, 70, 255)     # barra del panel
COLOR_NUCLEO = (255, 255, 255)
COLOR_PLANTA = (150, 255, 20)
COLOR_BROTE = (30, 220, 70)
COLOR_TEXTO = (150, 190, 200)
COLOR_PELIGRO = (255, 50, 90)

# --- Brillo ---
SEGUNDOS_DE_ESTELA = 2.6  # cuanto tarda en apagarse la luz que dejan
FUERZA_RESPLANDOR = 0.6  # 0 lo quita, 1 es el maximo
