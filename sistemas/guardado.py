"""Guarda el mundo en un archivo de texto (JSON) y lo vuelve a abrir."""

import json
import os
from collections import deque
from pathlib import Path

from pygame import Vector2

from configuracion import ajustes
from configuracion.especies import FORMAS_NUEVAS, PLANTAS, PRESAS, RAZAS
from entidades import organismo as modulo_organismo
from entidades.alimento import Alimento
from entidades.depredador import Depredador
from entidades.hongo import Hongo
from entidades.luminaria import Luminaria
from entidades.organismo import Organismo
from entidades.parasito import Parasito
from entidades.superdepredador import Superdepredador
from nucleo.mundo import Abono, Huevo, Mundo, Remolino
from sistemas.especiacion import Linaje
from sistemas.eventos import DURACION, Evento
from sistemas.nidos import Nido
from sistemas.zonas import Zona

ARCHIVO = Path(__file__).resolve().parent.parent / "partidas" / "mundo.json"
VERSION = 3
VIEJAS = (1, 2)                 # todavia se pueden abrir
CLASES = {c.especie: c for c in (Organismo, Depredador, Superdepredador)}
CONTADORES = ("nacimientos", "fallecidos", "cazadas", "devorados",
              "brotes_pendientes", "espera_migracion", "espera_gigante",
              "cepa", "espera_parasitos")
# Lo que no se guarda: se vuelve a calcular en el siguiente instante
PASAJERO = {"division", "pariente", "objetivo", "absorcion", "nido", "simbionte", "anfitriona",
            "parasito", "huesped", "padre", "ignorado", "linaje", "mando"}


def _datos(objeto):
    """Los numeros, textos y posiciones de un objeto."""
    datos = {}
    for nombre, valor in vars(objeto).items():
        if nombre in PASAJERO:
            continue
        if isinstance(valor, Vector2):
            datos[nombre] = {"x": valor.x, "y": valor.y}
        elif valor is None or isinstance(valor, (int, float, str)):
            datos[nombre] = valor
    return datos


def _restaurar(objeto, datos):
    """Solo acepta datos que el objeto ya tenia y del mismo tipo."""
    for nombre, valor in datos.items():
        if nombre in PASAJERO or not hasattr(objeto, nombre):
            continue
        actual = getattr(objeto, nombre)
        if isinstance(valor, dict):
            setattr(objeto, nombre, Vector2(float(valor["x"]), float(valor["y"])))
        elif isinstance(actual, Vector2) or isinstance(actual, str) != isinstance(valor, str):
            raise ValueError(f"dato inesperado en {nombre}")
        elif valor is None and isinstance(actual, (int, float)):
            raise ValueError(f"falta el dato {nombre}")
        else:
            setattr(objeto, nombre, valor)
    return objeto


def a_datos(mundo, controles):
    nidos = {id(nido): i for i, nido in enumerate(mundo.nidos.lista)}
    seres = []
    for ser in mundo.organismos + mundo.depredadores + mundo.gigantes:
        datos = _datos(ser)
        if ser.absorcion:       # termina de digerir lo que estaba comiendo
            queda = ser.absorcion.energia * (1 - ser.absorcion.avance)
            datos["energia"] = min(ajustes.ENERGIA_MAXIMA, ser.energia + queda)
        ficha = {"especie": ser.especie, "datos": datos, "nido": nidos.get(id(ser.nido)),
                 "linaje": ser.linaje.id, "historia": ser.historia,
                 "cerebro": ser.cerebro.pesos()}
        if ser.especie == "superdepredador":
            ficha["cuerpo"] = [[s.x, s.y] for s in ser.cuerpo]
        seres.append(ficha)
    ambiente = mundo.ambiente
    return {
        "version": VERSION, "ancho": mundo.ancho, "alto": mundo.alto, "controles": controles,
        "ambiente": {"tiempo": ambiente.tiempo, "dias": ambiente.dias,
                     "estaciones": ambiente.estaciones},
        "contadores": {nombre: getattr(mundo, nombre) for nombre in CONTADORES},
        "zonas": [_datos(zona) for zona in mundo.zonas.lista],
        "nidos": [_datos(nido) for nido in mundo.nidos.lista],
        "seres": seres,
        "luminarias": [
            {"datos": _datos(l), "anfitriona": l.anfitriona.id if l.anfitriona else None}
            for l in mundo.luminarias],
        "parasitos": [
            {"datos": _datos(p), "huesped": p.huesped.id if p.huesped else None}
            for p in mundo.parasitos],
        "hongos": [_datos(hongo) for hongo in mundo.hongos],
        "relieve": mundo.relieve.a_datos(),
        "linajes": [dict(vars(linaje)) for linaje in mundo.especiacion.linajes.values()],
        "plantas": [_datos(planta) for planta in mundo.alimentos if planta.disponible],
        "abonos": [_datos(abono) for abono in mundo.abonos],
        "huevos": [{"datos": _datos(h), "madre": _datos(h.madre)} for h in mundo.huevos],
        "remolinos": [_datos(remolino) for remolino in mundo.remolinos],
        "eventos": [_datos(evento) for evento in mundo.eventos.activos],
        "espera_evento": mundo.eventos.espera,
        "genealogia": list(mundo.genealogia.registro.items()),
        "series": {n: list(s) for n, s in mundo.estadisticas.series.items()},
    }


def desde_datos(datos):
    """Reconstruye el mundo. Si algo no cuadra lanza un error y no cambia nada."""
    if datos["version"] in VIEJAS:
        if datos["version"] == 1:
            _deducir_razas(datos)
        _completar(datos)
    elif datos["version"] != VERSION:
        raise ValueError("es de otra versión")
    ancho, alto = datos["ancho"], datos["alto"]
    if not (200 <= ancho <= 20000 and 200 <= alto <= 20000):
        raise ValueError("tamaño imposible")
    origen = (ancho / 2, alto / 2)
    mundo = Mundo(ancho, alto)
    for nombre in ("tiempo", "dias", "estaciones"):
        setattr(mundo.ambiente, nombre, float(datos["ambiente"][nombre]))
    for nombre in CONTADORES:
        setattr(mundo, nombre, datos["contadores"][nombre] + 0)

    mundo.zonas.lista = [_restaurar(Zona("oasis", origen, 1), z) for z in datos["zonas"]]
    mundo.zonas.calcular_tabla()
    if datos["relieve"]:
        mundo.relieve.desde_datos(datos["relieve"])
    for ficha in datos["linajes"]:
        linaje = Linaje(ficha["id"], str(ficha["nombre"]), ficha["raza"], float(ficha["tono"]),
                        ficha["forma"], [float(r) for r in ficha["rasgos"]], ficha["madre"],
                        float(ficha["nacimiento"]))
        linaje.fin = ficha["fin"] and float(ficha["fin"])
        linaje.vivos, linaje.maximo = int(ficha["vivos"]), int(ficha["maximo"])
        if len(linaje.rasgos) != 8 or not _figura_valida(linaje.raza, linaje.forma):
            raise ValueError("especie desconocida")
        mundo.especiacion.linajes[linaje.id] = linaje

    mundo.organismos = [_ser(ficha, origen) for ficha in datos["seres"]]
    por_id = {ser.id: ser for ser in mundo.organismos}
    for ficha in datos["nidos"]:
        nido = Nido(Organismo(origen))
        mundo.nidos.lista.append(_restaurar(nido, ficha))
    for ser, ficha in zip(mundo.organismos, datos["seres"]):
        if ficha["nido"] is not None:
            ser.nido = mundo.nidos.lista[ficha["nido"]]
        ser.linaje = (mundo.especiacion.linajes[ficha["linaje"]] if ficha["linaje"]
                      else mundo.especiacion.original(ser.raza))
    for ficha in datos["luminarias"]:
        luminaria = _restaurar(Luminaria(origen), ficha["datos"])
        anfitriona = por_id.get(ficha["anfitriona"])
        if anfitriona and anfitriona.simbionte is None:
            luminaria.anfitriona, anfitriona.simbionte = anfitriona, luminaria
        mundo.luminarias.append(luminaria)
    for ficha in datos["parasitos"]:
        parasito = _restaurar(Parasito(origen), ficha["datos"])
        huesped = por_id.get(ficha["huesped"])
        if huesped and huesped.parasito is None:
            parasito.huesped, huesped.parasito = huesped, parasito
        mundo.parasitos.append(parasito)
    mundo.hongos = [_restaurar(Hongo(origen), h) for h in datos["hongos"]]

    todos, mundo.organismos = mundo.organismos, []
    for ser in todos:
        mundo.lista_de(ser).append(ser)
    mundo.alimentos = [
        _restaurar(Alimento(Vector2(origen)), p) for p in datos["plantas"]]
    if any(planta.tipo not in PLANTAS for planta in mundo.alimentos):
        raise ValueError("planta desconocida")
    mundo.mapa_plantas.rehacer(mundo.alimentos)
    mundo.abonos = [_restaurar(Abono(origen, 1), a) for a in datos["abonos"]]
    mundo.huevos = [
        _restaurar(Huevo(origen, _restaurar(Superdepredador(origen), h["madre"])), h["datos"])
        for h in datos["huevos"]]
    mundo.remolinos = [_restaurar(Remolino(origen), r) for r in datos["remolinos"]]
    for ficha in datos["eventos"]:
        if ficha["tipo"] not in DURACION:
            raise ValueError("evento desconocido")
        mundo.eventos.activos.append(_restaurar(Evento(ficha["tipo"], origen), ficha))
    mundo.eventos.espera = float(datos["espera_evento"])
    mundo.genealogia.registro = {int(i): fila for i, fila in datos["genealogia"]}
    for nombre, valores in datos["series"].items():
        if nombre in mundo.estadisticas.series:
            mundo.estadisticas.series[nombre] = deque(
                map(int, valores), maxlen=mundo.estadisticas.MUESTRAS)

    # Los que nazcan despues no deben repetir un numero ya usado
    usados = list(por_id) + list(mundo.genealogia.registro)
    modulo_organismo.continuar_numeracion(max(usados, default=0) + 1)
    return mundo


def _figura_valida(raza, forma):
    return raza in RAZAS and (
        forma in RAZAS[raza].formas or raza != "leviatan" and forma in FORMAS_NUEVAS)


def _completar(datos):
    """Antes no habia mentes, especies nuevas, relieve, hongos ni parasitos."""
    datos.update(relieve=None, linajes=[], parasitos=[], hongos=[])
    datos["contadores"].update(cepa=0, espera_parasitos=60)
    for ficha in datos["seres"]:
        ficha.update(linaje=None, historia=None, cerebro=None)


def _deducir_razas(datos):
    """Una partida vieja no tiene razas: se deducen del color y de la figura."""
    for ficha in datos["seres"]:
        ser = ficha["datos"]
        if ficha["especie"] == "criatura":
            raza = min(PRESAS, key=lambda r: abs(sum(PRESAS[r].tonos) / 2 - ser["tono"]))
        elif ficha["especie"] == "depredador":
            raza = "centella" if ser["forma"] == "vortice" else "coloso"
        else:
            raza = "leviatan"
        ser["raza"] = raza
        if ser["forma"] not in RAZAS[raza].formas:
            ser["forma"] = RAZAS[raza].formas[ser["semilla"] % len(RAZAS[raza].formas)]
    for huevo in datos["huevos"]:
        huevo["madre"]["raza"] = "leviatan"


def _ser(ficha, origen):
    ser = _restaurar(CLASES[ficha["especie"]](origen), ficha["datos"])
    if (ser.raza not in ser.razas or not _figura_valida(ser.raza, ser.forma)
            or not 3 <= ser.simetria <= 8):
        raise ValueError("figura desconocida")
    if ficha["cerebro"]:
        ser.cerebro.poner_pesos(ficha["cerebro"])
    if ficha["historia"]:
        ser.historia = [[int(edad), str(texto)] for edad, texto in ficha["historia"]][-8:]
    if "cuerpo" in ficha:
        cuerpo = [Vector2(x, y) for x, y in ficha["cuerpo"]] or [ser.posicion]
        # Si el cuerpo guardado es mas corto, los segmentos que faltan van al final
        ser.cuerpo = [Vector2(cuerpo[min(i, len(cuerpo) - 1)]) for i in range(len(ser.cuerpo))]
    return ser


def guardar(mundo, controles, archivo=ARCHIVO):
    archivo.parent.mkdir(parents=True, exist_ok=True)
    provisional = archivo.with_suffix(".tmp")
    provisional.write_text(json.dumps(a_datos(mundo, controles)), encoding="utf-8")
    os.replace(provisional, archivo)    # nunca queda una partida a medias


def abrir(archivo=ARCHIVO):
    """Devuelve el mundo guardado y los valores del panel."""
    datos = json.loads(archivo.read_text(encoding="utf-8"))
    controles = datos["controles"]
    if not all(isinstance(v, (int, float)) for v in controles.values()):
        raise ValueError("controles dañados")
    return desde_datos(datos), controles
