"""Recuerda quien es hija de quien y como cambia la poblacion."""

from collections import deque

# Cada raza de presa tiene dos familias
FAMILIAS = ("Turquesa", "Celeste", "Azul", "Índigo", "Violeta", "Magenta")
TONO_INICIAL, ANCHO_DE_FAMILIA = 0.45, 0.38 / 6


def familia_de(tono):
    return max(0, min(5, int((tono - TONO_INICIAL) / ANCHO_DE_FAMILIA)))


def tono_de_familia(indice):
    return TONO_INICIAL + (indice + 0.5) * ANCHO_DE_FAMILIA


class Genealogia:
    """Guarda a los antepasados de quienes viven; a los demas los olvida."""

    def __init__(self):
        self.registro = {}      # id -> [madre, tono, forma, simetria, generacion, nacimiento]

    def anotar(self, organismo, tiempo):
        self.registro[organismo.id] = [
            organismo.madre, round(organismo.tono, 3), organismo.forma,
            organismo.simetria, organismo.generacion, round(tiempo, 1)]

    def antepasados(self, identidad):
        """De la primera antepasada conocida hasta el individuo."""
        cadena = []
        while identidad in self.registro:
            cadena.append(identidad)
            identidad = self.registro[identidad][0]
        return cadena[::-1]

    def olvidar(self, vivos):
        """Borra las ramas que no llegan a nadie vivo."""
        utiles = set()
        for organismo in vivos:
            identidad = organismo.id
            while identidad in self.registro and identidad not in utiles:
                utiles.add(identidad)
                identidad = self.registro[identidad][0]
        self.registro = {i: datos for i, datos in self.registro.items() if i in utiles}

    def arbol(self, vivos, elegido=None, hojas=26):
        """Ramas de un linaje para dibujarlo: el del elegido, o el mas numeroso.
        Devuelve (raiz, nodos, hijos, vivos en el linaje, ids de las hojas)."""
        linajes, cadenas = {}, {}
        for organismo in vivos:
            cadena = self.antepasados(organismo.id)
            if cadena:
                cadenas[organismo.id] = cadena
                linajes.setdefault(cadena[0], []).append(organismo.id)
        if not linajes:
            return None
        if elegido in cadenas:
            raiz = cadenas[elegido][0]
        else:
            raiz = max(linajes, key=lambda r: len(linajes[r]))
        miembros = linajes[raiz]
        muestra = miembros[::max(1, -(-len(miembros) // hojas))]
        if elegido in cadenas and elegido not in muestra:
            muestra.append(elegido)
        hijos = {}
        for hoja in muestra:
            cadena = cadenas[hoja]
            for madre, hija in zip(cadena, cadena[1:]):
                hijos.setdefault(madre, {})[hija] = True
        nodos = {i for hoja in muestra for i in cadenas[hoja]}
        return raiz, nodos, hijos, len(miembros), set(muestra)


class Estadisticas:
    MUESTRAS = 240      # una por segundo: los ultimos 4 minutos

    def __init__(self):
        self.series = {nombre: deque(maxlen=self.MUESTRAS)
                       for nombre in ("Errantes", "Versátiles", "Devotas",
                                      "Colosos", "Centellas", "Plantas")}
        self.familias = [0] * 6
        self.espera = 0

    def actualizar(self, dt, mundo):
        self.espera -= dt
        if self.espera > 0:
            return
        self.espera = 1
        razas = mundo.contar_razas()
        for nombre, raza in (("Errantes", "errante"), ("Versátiles", "versatil"),
                             ("Devotas", "devota"), ("Colosos", "coloso"),
                             ("Centellas", "centella")):
            self.series[nombre].append(razas[raza])
        self.series["Plantas"].append(len(mundo.alimentos))
        self.familias = [0] * 6
        for organismo in mundo.organismos:
            self.familias[familia_de(organismo.tono)] += 1
