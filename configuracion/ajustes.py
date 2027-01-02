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

# Lo propio de cada raza y de cada planta esta en especies.py

# --- Criaturas (las que comen plantas) ---
CANTIDAD_CRIATURAS = 400
VIDA_MAXIMA = 100
ENERGIA_MAXIMA = 100
GIRO_CRIATURA = 3.5              # radianes por segundo
VARIACION_INDIVIDUAL = 0.2       # los primeros nacen hasta un 20 % distintos

# Olfato: detecta en todas las direcciones, pero cerca y con poca precision
# Vista: llega mas lejos y es exacta, pero solo ve hacia adelante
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

# --- Nidos y territorios ---
NIDOS_MAXIMOS = 14
RADIO_DE_NIDO = 130              # crece con cada miembro
DISTANCIA_ENTRE_NIDOS = 330
DISTANCIA_DE_RIVAL = 0.1         # diferencia de tono para ser intruso

# --- Grupos ---
PARENTESCO = 0.06                # diferencia de tono para ser de la familia
FUERZA_DE_GRUPO = 0.9            # 0 las deja nadar solas
SEGUNDOS_DE_ALERTA = 0.7         # lo que dura el destello de peligro

# --- Depredadores ---
CANTIDAD_DEPREDADORES = 20
DEPREDADORES_MAXIMOS = 36
PRESAS_POR_DEPREDADOR = 20       # con menos presas que esto no se dividen
HAMBRE_PARA_CAZAR = 0.45
DISTANCIA_DE_ATAQUE = 110
ENERGIA_POR_PRESA = 55

# --- Superdepredador: enorme, raro, y solo caza depredadores ---
GIGANTES_MAXIMOS = 2
SEGUNDOS_PARA_EL_GIGANTE = 25    # cuanto tarda en llegar si no hay ninguno
RADIO_GIGANTE = 44
VELOCIDAD_GIGANTE = 62
OLFATO_GIGANTE = 260
VISTA_GIGANTE = 430
SEGMENTOS_GIGANTE = 26
ENERGIA_POR_DEPREDADOR = 45
MORDISCO_GIGANTE = 65           # vida que le quita a un coloso si no se lo traga
GASTO_GIGANTE = 0.6
LONGEVIDAD_GIGANTE = 480
SEGUNDOS_ENTRE_RUGIDOS = 16
ALCANCE_DEL_RUGIDO = 420
ALCANCE_DE_LOS_RAYOS = 190       # desde aqui arrastra a su presa
COMIDAS_PARA_UN_HUEVO = 6
SEGUNDOS_DE_INCUBACION = 40

# --- Luminarias: dan luz y energia a cambio de proteccion ---
CANTIDAD_LUMINARIAS = 40
LUMINARIAS_MAXIMAS = 110
SEGUNDOS_PARA_MULTIPLICARSE = 45
ENERGIA_DE_LUMINARIA = 0.8       # por segundo, para su anfitriona

# Si una especie desaparece, llega una nueva desde el borde
SEGUNDOS_PARA_MIGRAR = 20
TAMANO_DE_MIGRACION = 12
MINIMO_POR_RAZA = 15            # criaturas; para depredadores son 2

# --- Plantas ---
PLANTAS_INICIALES = 500
PLANTAS_MAXIMAS = 900
PLANTAS_POR_SEGUNDO = 42
ENERGIA_PLANTA = 45
CRECIMIENTO_PLANTA = 8           # energia que gana por segundo hasta madurar

# Al morir, el cuerpo abona el suelo y ahi brotan plantas
PLANTAS_POR_CUERPO = 2
SEGUNDOS_PARA_ABONAR = 14        # los hongos lo hacen mucho mas rapido

# --- Zonas ---
CANTIDAD_OASIS = 3
CANTIDAD_DESIERTOS = 2
CANTIDAD_TOXICAS = 2
DANIO_TOXICO = 9                 # vida por segundo, sin resistencia
CALOR_DEL_DESIERTO = 0.7         # gasto extra, sin resistencia

# --- Eventos ---
SEGUNDOS_ENTRE_EVENTOS = 50
DANIO_DE_PLAGA = 9               # vida por segundo
SEGUNDOS_DE_PLAGA = 12

# --- Mentes ---
APRENDIZAJE = 0.05               # cuanto cambia el cerebro con cada experiencia
SEGUNDOS_DE_RECUERDO = 45        # lo que tarda en olvidar un lugar
ALCANCE_DE_REFUGIO = 190         # desde aqui corre a esconderse a una cueva
SEGUNDOS_LLAMANDO = 4            # busca pareja este tiempo; si nadie viene, se divide sola
ENERGIA_PARA_SER_PAREJA = 55
SEGUNDOS_DE_EMBOSCADA = 14       # paciencia de un cazador disfrazado de planta

# --- Especies nuevas ---
ESPECIES_MAXIMAS = 16
GRUPO_PARA_ESPECIE = 8          # cuantas parecidas entre si hacen falta
DISTANCIA_DE_ESPECIE = 0.45      # cuanto deben alejarse de su especie

# --- Hongos y parasitos ---
CANTIDAD_HONGOS = 14
HONGOS_MAXIMOS = 60
ALCANCE_DE_HONGO = 150           # hasta donde llegan sus hilos
SEGUNDOS_DE_HONGO = 30           # lo que aguanta sin nada que descomponer
CANTIDAD_PARASITOS = 10
PARASITOS_MAXIMOS = 60
ROBO_DE_PARASITO = 1.1           # energia por segundo
ROBO_PARA_MULTIPLICARSE = 42

# --- Relieve ---
CANTIDAD_CUEVAS = 3
CANTIDAD_TUNELES = 3
CANTIDAD_MUROS = 4

# --- Ambiente ---
SEGUNDOS_POR_ESTACION = 90
VELOCIDAD_DEL_TIEMPO = 1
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
COLOR_DEPREDADOR = (255, 30, 75)
COLOR_CENTELLA = (255, 95, 20)
COLOR_GIGANTE = (255, 185, 45)
COLOR_LUMINARIA = (255, 238, 210)
COLOR_HONGO = (205, 150, 255)
COLOR_PARASITO = (190, 255, 40)
COLOR_CRISTAL = (70, 150, 235)
COLOR_OASIS = (0, 170, 110)
COLOR_DESIERTO = (190, 95, 20)
COLOR_TOXICA = (130, 200, 0)
COLOR_PLAGA = (200, 255, 0)
COLOR_HAMBRE = (170, 70, 255)     # barra del panel
COLOR_NUCLEO = (255, 255, 255)
COLOR_PLANTA = (150, 255, 20)
COLOR_BROTE = (30, 220, 70)
COLOR_TEXTO = (150, 190, 200)
COLOR_PELIGRO = (255, 50, 90)

# --- Brillo ---
SEGUNDOS_DE_ESTELA = 2.6  # cuanto tarda en apagarse la luz que dejan
# Jerarquia de la luz: cuanto brilla cada quien, de 0 a 1
BRILLO_PLANTAS = 0.55
BRILLO_PRESAS = 1
BRILLO_DEPREDADORES = 1
LUZ_PROPIA = 1             # cuanto ilumina cada ser lo que tiene alrededor
ALCANCE_DE_LUZ = 110       # hasta donde llega esa luz
PENUMBRA = 0.75            # claridad de plantas y fondo lejos de toda luz
ZOOM_DE_DETALLES = 1.4     # desde aqui se ven filamentos, runas y chispas
FUERZA_RESPLANDOR = 0.85  # 0 lo quita, 1 es el maximo
