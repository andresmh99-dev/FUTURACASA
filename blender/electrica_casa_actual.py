"""
Datos eléctricos de la casa actual (A-1) con la ampliación P-1; los dibuja instalacion_electrica.py.
Los muros salen de assets/recorrido/planta-*.svg (plantas_recorrido.py), en las coordenadas del modelo:
x hacia el Lote 7, y hacia el Lote 9.
"""

import os
import re

from shapely.geometry import LineString, MultiLineString, Polygon

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "assets", "propuesta", "planos-electricos.pdf")
TITULO, PLANO, PREF = "Casa actual ampliada", "A-1 con propuesta P-1", "A"
NIVELES = {"PA": "Cochera, gimnasio y primera planta, −0.62 / +0.15", "PB": "Patio y recámaras, −2.89 / −3.09", "AZ": "Terraza de azotea, +3.28"}
AREA = 271.58 + 41 - 51.40               # A-1 más ampliación, sin el volado de la cochera, m²
LUZ = {"1": "Alumbrado primera planta y cochera", "2": "Alumbrado recámaras y patio", "3": "Alumbrado gimnasio y azotea"}

# ---------------------------------------------------------------- alumbrado
# id: (nivel, zona, circuito, módulo, apagador, botones inalámbricos [(nivel, x, y)], luminarias, W por luminaria, tipo)
# módulo: R = relevador con medición, D = atenuador. tipo: o plafón, c colgante, m muro, j jardín
LUCES = {
    "a": ("PA", "Estancia", "1", "D", (2.44, 4.10), [], [(3.2, 3.4), (3.2, 1.3), (5.5, 1.3), (5.5, 3.4)], 9, "o"),
    "b": ("PA", "Vestíbulo y pasillo", "1", "R", (3.38, 11.42), [("PA", 2.44, 3.60)], [(2.8, 10.6), (2.9, 8.9), (2.9, 7.1), (2.9, 5.3)], 9, "o"),
    "c": ("PA", "Comedor", "1", "D", (8.70, 4.30), [], [(7.5, 3.2), (7.5, 2.55), (7.5, 1.9)], 9, "c"),
    "d": ("PA", "Cocina", "1", "R", (7.68, 7.35), [], [(6.9, 6.6), (5.7, 6.6), (4.5, 6.6), (4.7, 5.46), (6.4, 5.46)], 9, "o"),
    "e": ("PA", "Estudio", "1", "D", (4.85, 9.95), [], [(4.6, 10.7), (4.6, 12.6), (6.0, 12.6), (6.0, 10.7)], 9, "o"),
    "f": ("PA", "Baño", "1", "R", (4.98, 8.62), [], [(5.5, 9.1), (6.3, 8.4)], 9, "o"),
    "g": ("PA", "Alacena", "1", "R", (7.45, 9.50), [], [(7.95, 8.75)], 9, "o"),
    "h": ("PA", "Patio de servicio", "1", "R", (7.42, 9.97), [], [(8.1, 11.0), (8.1, 12.7)], 9, "m"),
    "i": ("PA", "Escalera interior", "1", "R", (2.15, 11.10), [("PB", 2.30, 4.66)], [(1.32, 9.9), (1.15, 8.0), (.96, 6.1)], 6, "m"),
    "j": ("PA", "Cochera", "1", "R", (5.05, 13.80), [("PA", 8.76, 17.70)], [(6.6, 16.0), (3.6, 16.0), (3.6, 18.3), (6.6, 18.3)], 12, "o"),
    "k": ("PA", "Acceso y frente", "1", "R", (3.38, 11.05), [], [(2.9, 12.6), (2.35, 14.2), (2.35, 19.5)], 9, "o"),
    "l": ("PA", "Escalera a azotea", "1", "R", (7.60, 20.12), [("AZ", 14.72, 19.55)], [(8.6, 20.15), (10.1, 20.15), (11.6, 20.15)], 6, "m"),
    "m": ("PA", "Bodega", "1", "R", (10.45, 19.42), [], [(11.6, 19.62)], 9, "o"),
    "n": ("PA", "Gimnasio", "3", "R", (9.25, 16.25), [], [(10.3, 15.4), (12.0, 15.4), (13.6, 15.4), (13.6, 18.1), (12.0, 18.1), (10.3, 18.1)], 12, "o"),
    "o": ("PA", "Medio baño", "3", "R", (13.72, 19.38), [], [(13.6, 19.85)], 9, "o"),
    "p": ("PA", "Andador techado", "3", "R", (9.25, 14.62), [("PA", 13.60, 13.60)], [(9.7, 13.95), (11.2, 13.95), (12.7, 13.95)], 9, "o"),
    "q": ("AZ", "Pérgola y asador", "3", "R", (13.62, 19.42), [], [(12.9, 17.6), (11.2, 16.4), (13.9, 15.8)], 9, "c"),
    "r": ("AZ", "Jardineras y azotea verde", "3", "R", (13.20, 19.42), [], [(9.3, 14.0), (3.0, 14.4), (3.0, 17.0), (3.0, 19.8), (6.0, 19.8)], 5, "j"),
    "s": ("PB", "Recámara principal", "2", "D", (4.65, 5.25), [("PB", 5.74, .93)], [(6.0, 4.2), (6.0, 1.7), (8.1, 1.7), (8.1, 4.2)], 9, "o"),
    "t": ("PB", "Vestidor", "2", "R", (4.20, 3.32), [], [(4.6, 3.0), (4.6, 2.0)], 9, "o"),
    "u": ("PB", "Baño principal", "2", "R", (3.42, 3.20), [], [(2.9, 3.1), (2.9, 1.5)], 9, "o"),
    "v": ("PB", "Sala de TV", "2", "D", (3.92, 5.48), [], [(3.4, 6.2), (3.4, 7.8), (3.4, 9.3)], 9, "o"),
    "w": ("PB", "Recámara 1", "2", "D", (4.95, 6.32), [("PB", 5.62, 8.62)], [(5.8, 6.2), (7.9, 6.2), (7.9, 8.2), (5.8, 8.2)], 9, "o"),
    "x": ("PB", "Recámara 2", "2", "D", (4.55, 9.10), [("PB", 6.76, 12.40)], [(5.4, 9.6), (8.0, 9.6), (8.0, 11.6), (5.4, 11.6)], 9, "o"),
    "y": ("PB", "Baño de recámaras", "2", "R", (3.10, 10.22), [], [(3.2, 11.3), (1.75, 10.6)], 9, "o"),
    "z": ("PB", "Terraza y patio", "2", "R", (8.86, 8.95), [], [(10.3, 11.4), (12.5, 11.4), (13.2, 6.9), (14.2, 3.2), (12.4, 1.2), (9.5, 2.0)], 6, "j"),
}
ABAJO = "dfghijkmnopq"                   # apagadores con la letra debajo, para no pisar el muro

# ---------------------------------------------------------------- contactos y fuerza
# circuito: (servicio, protección, control, salidas [(nivel, x, y)], VA fijo o None = 180 por salida, tipo)
# tipo: n contacto, f con falla a tierra, e salida especial. Protección: ITM, FT falla a tierra, FA falla de arco
FUERZA = {
    "4": ("Contactos estancia y pasillo", "FA", "", [("PA", 2.44, 1.3), ("PA", 2.44, 2.7), ("PA", 9.02, 1.6), ("PA", 3.38, 10.3)], None, "n"),
    "5": ("Cocina, cubierta", "FT", "", [("PA", 4.65, 7.52), ("PA", 5.65, 7.52)], 1500, "f"),
    "6": ("Isla, comedor y alacena", "FT", "", [("PA", 4.25, 5.46), ("PA", 6.93, 5.46), ("PA", 8.80, 3.5), ("PA", 7.08, 9.0)], 1500, "f"),
    "7": ("Refrigerador", "ITM", "Medición", [("PA", 3.92, 7.45)], 600, "e"),
    "8": ("Microondas", "ITM", "", [("PA", 6.45, 7.52)], 1500, "e"),
    "9": ("Lavavajillas", "FT", "Se corta", [("PA", 7.12, 7.45)], 1300, "e"),
    "10": ("Contactos de baños", "FT", "", [("PA", 6.62, 9.42), ("PA", 14.74, 20.15), ("PB", 2.44, 2.3), ("PB", 3.98, 11.1)], 1500, "f"),
    "11": ("Lavadora y secadora de gas", "FT", "Se corta", [("PA", 6.90, 11.1), ("PA", 6.90, 10.4)], 1500, "e"),
    "12": ("Contactos recámara principal", "FA", "", [("PB", 5.72, 1.35), ("PB", 8.40, .92), ("PB", 6.1, 5.26), ("PB", 7.7, 5.26), ("PB", 3.86, 3.28)], None, "n"),
    "13": ("Contactos recámaras 1 y 2", "FA", "", [("PB", 5.25, 8.66), ("PB", 7.7, 8.66), ("PB", 6.4, 5.68), ("PB", 8.40, 5.75), ("PB", 5.05, 12.42), ("PB", 7.05, 12.42), ("PB", 5.8, 9.08), ("PB", 8.40, 9.2)], None, "n"),
    "14": ("Contactos sala de TV", "FA", "", [("PB", 4.32, 7.2), ("PB", 4.32, 8.2), ("PB", 2.26, 7.0), ("PB", 2.26, 8.9)], None, "n"),
    "15": ("Contactos estudio", "FA", "", [("PA", 3.81, 12.9), ("PA", 5.6, 13.28), ("PA", 6.44, 12.3), ("PA", 6.44, 10.1)], 900, "n"),
    "16": ("Cochera y celosía", "FT", "", [("PA", 5.0, 19.75), ("PA", 8.76, 18.7), ("PA", 2.25, 17.2)], 1200, "f"),
    "17": ("Bomba de agua (lugar por definir)", "FT", "Por nivel", [("PA", 8.45, 13.3)], 1650, "e"),
    "18": ("Patio, azotea y espejo de agua", "FT", "Espejo", [("PB", 8.86, 9.3), ("PB", 12.45, .95), ("AZ", 14.45, 17.85), ("AZ", 9.30, 18.9)], None, "f"),
    "19": ("Caminadora", "FT", "Se corta", [("PA", 14.74, 15.8)], 1800, "e"),
    "20": ("Contactos gimnasio", "FT", "", [("PA", 9.25, 18.6), ("PA", 14.74, 18.0), ("PA", 12.2, 18.92)], None, "f"),
    "21": ("Gabinete de control", "ITM", "", [("PA", 7.10, 8.55)], 300, "e"),
}
RESERVA = [("G1", "Cargador de auto, 32 A", "2P-40 A", "8 AWG", ("PA", 5.50, 13.80)), ("G2", "Parrilla de inducción", "2P-40 A", "8 AWG", ("PA", 5.55, 5.46))]
MOTOR = ("16", 2)                        # salida del motor de la celosía
TABLERO = (("PA", 7.10, 13.70),)         # origen de los circuitos: TR
TABLERO_EXTRA = []

# ---------------------------------------------------------------- control
PRES = [("PA", 4.3, 2.4), ("PA", 7.9, 5.6), ("PA", 2.9, 6.2), ("PA", 5.9, 8.5), ("PA", 5.3, 11.2), ("PA", 11.1, 16.7), ("PB", 3.0, 7.0), ("PB", 7.1, 2.8), ("PB", 6.9, 7.2), ("PB", 6.75, 10.4)]
FUGA = [("PA", 6.1, 7.3), ("PA", 7.02, 12.3), ("PA", 5.05, 8.15), ("PA", 12.85, 19.45), ("PB", 2.5, 4.1), ("PB", 2.5, 12.3)]
PUERTA = [("PA", 2.55, 11.52), ("PA", 2.25, 16.4), ("PA", 9.25, 17.2), ("PA", 10.6, 14.6), ("PB", 8.45, 2.8), ("PB", 8.45, 7.1), ("PB", 8.45, 10.9)]
HUMO = [("PA", 7.9, 6.3), ("PA", 5.1, 17.1), ("PA", 5.3, 11.9), ("PA", 2.9, 8.0), ("PA", 12.8, 16.7), ("PB", 7.1, 4.2), ("PB", 6.9, 8.1), ("PB", 6.75, 9.6), ("PB", 3.4, 8.55)]
AP = [("PA", 4.35, 4.45), ("PA", 12.0, 16.6), ("PB", 3.5, 5.05), ("AZ", 9.4, 18.3)]

# ---------------------------------------------------------------- textos
MEDICION = (1, "ESP32 de medición (1), en TR")
LUGAR_GC = "alacena"
NOTA_CTO = " G1 y G2 salen de TG."
COLS = 1
TXT_AP = """Estancia, sala de TV, gimnasio y azotea.

El piso de abajo queda contra el terreno y bajo una losa de
concreto que frena el Wi-Fi: por eso lleva su propio punto de
acceso. El de la azotea va en caja para exterior."""
CRITERIOS = """<li><b>Tableros en la cochera, contra el muro del estudio.</b> TG recibe a CFE y TR alimenta la casa desde el inversor. Quedan bajo techo, con 1.2 m libres hasta los autos.</li>
<li><b>Cargador de auto donde ya estaba en la propuesta,</b> junto a TG.</li>
<li><b>Tierra física.</b> Varilla de los castillos, soportes de paneles, pérgola, celosía y barandales se unen al mismo sistema de tierra.</li>
<li><b>Tubería antes de colar.</b> Muros de contención, losas y piso de abajo llevan la tubería ahogada, así que las cajas se marcan antes del colado. Si algo ya está construido, esos tramos van aparentes o ranurados.</li>
<li><b>Neutro en todas las cajas de apagador</b> y cajas de 65 mm o más de fondo, para que quepan los módulos.</li>
<li><b>Espejo de agua.</b> Bomba a 12 o 24 V con transformador fuera del agua.</li>
<li><b>Bomba de agua en lugar provisional.</b> La A-1 no ubica cisterna ni calentador.</li>"""
GAB = (1.85, .99, .03, 1.51)
GAB_TXT = """<p>Escala 1:20. En la cochera, contra el muro del gimnasio, entre el andador y la puerta corrediza.</p>
<h2>Por qué ahí</h2><ul><li>Bajo techo y con aire: la cochera tiene celosía, no muro cerrado.</li><li>A 2 m de los tableros, con el tramo de cable más corto de la casa.</li><li>Los paneles bajan por la orilla de la azotea, sin cruzar cuartos.</li><li>Quedan 1.1 m libres hasta la defensa de los autos.</li></ul>
<h2>Por cuidar</h2><ul><li>Dos bolardos o un tope de concreto al frente. Un auto no debe poder tocar las baterías.</li><li>Frente de rejilla, no cerrado: el inversor necesita 50 cm libres a cada lado, arriba y abajo.</li><li>El muro que comparte con el gimnasio debe ser incombustible. El ESP32 del gabinete mide la temperatura y avisa si sube.</li></ul>"""
ESTRUCTURA = "<li>Paneles y viento sobre la losa de azotea, junto con el tinaco.</li><li>Pasos de tubería en losas y en el muro de contención.</li>"

# ---------------------------------------------------------------- dibujo
VENTANA = {"PA": (-.15, -.15, 15.25, 20.75), "PB": (-.15, .45, 15.25, 13.75), "AZ": (1.85, 12.75, 15.25, 20.75)}
NOMBRES = {
    "PA": [(4.35, 1.75, "Estancia"), (7.5, 1.2, "Comedor"), (5.55, 6.15, "Cocina"), (5.3, 10.25, "Estudio"), (5.95, 8.75, "Baño"), (8.05, 9.25, "Alacena"), (7.75, 11.9, "Servicio"), (2.9, 9.75, "Vestíbulo"), (2.9, 13.1, "Acceso"), (5.1, 16.35, "Cochera"), (12.0, 17.2, "Gimnasio"), (13.7, 19.52, "½ baño"), (11.4, 19.3, "Bodega"), (11.6, 14.15, "Andador"), (12.0, 7.0, "Patio abajo")],
    "PB": [(7.1, 3.4, "Recámara principal"), (4.6, 2.45, "Vestidor"), (2.9, 2.3, "Baño"), (3.0, 7.5, "Sala de TV"), (6.9, 6.75, "Recámara 1"), (6.7, 11.0, "Recámara 2"), (2.6, 11.0, "Baño"), (11.4, 10.0, "Terraza"), (10.6, 7.6, "Patio jardín"), (12.42, 3.7, "Agua"), (1.55, 5.2, "Escalera")],
    "AZ": [(4.4, 17.0, "Azotea verde"), (11.6, 14.6, "Terraza"), (12.0, 17.9, "Pérgola"), (13.6, 16.9, "Asador")],
}
LOTE = Polygon([(0, .6), (15.07, .6), (15.07, 20.6), (2.01, 20.6)])
CASA = LOTE.union(Polygon([(2.1, 0), (9.5, 0), (9.5, 2), (2.1, 2)]))
TERRAZA = Polygon([(2.02, 13.65), (9.05, 13.65), (9.05, 12.95), (14.9, 12.95), (14.9, 20.35), (9.05, 20.6), (2.02, 20.6)])
X0, Y1 = -.6, 21.2                       # origen de planta-*.svg, 100 unidades por metro


def trazos(n):
    """Contorno de la casa bajo la azotea, muebles y muros de planta-*.svg, en ese orden."""
    with open(os.path.join(RAIZ, "assets", "recorrido", f"planta-{n.lower()}.svg"), encoding="utf-8") as fh:
        return re.findall(r' d="([^"]*)"', fh.read())


def muros(n):
    if n == "AZ":
        return MultiLineString()
    seg = re.findall(r"M(\S+) (\S+)L(\S+) (\d+)", trazos(n)[2])
    return MultiLineString([LineString([(int(a) / 100 + X0, Y1 - int(b) / 100), (int(q) / 100 + X0, Y1 - int(d) / 100)]) for a, b, q, d in seg])


_MUROS = {}


def libre(n, p):
    m = _MUROS.setdefault(n, muros(n))
    return (TERRAZA if n == "AZ" else CASA).contains(p) and (m.is_empty or m.distance(p) > .05)


def fondo(s):
    base, muebles, paredes = trazos(s.n)
    if s.n == "AZ":
        s.b(2.10, 12.75, 8.70, 13.65, "#f7f7f5", "none"), s.p(TERRAZA, "#f4f4f2", "#a9b0b5", .06)
        s.b(2.35, 13.95, 6.25, 20.25, "#e3ebda", "none"), s.b(9.15, 13.08, 13.4, 13.48, "#e3ebda", "none")
        for y in (14, 15.7, 17.4):
            s.b(7.65, y, 8.70, y + 1.35, "#e3ebda", "none")
        s.b(9.35, 15.6, 14.55, 18.85, "none", "#a9b0b5", .04, dash=".2 .1")
        for i in range(22):
            s.l(7.9 + i * .28, 19.2, 7.9 + i * .28, 20.35, "#c9ced1", .02)
        paredes = ""
    else:
        s.p(LOTE, "#f4f4f2", "none")
        if s.n == "PB":
            s.b(11.75, 1.55, 13.10, 5.75, "#e2edf1", "none"), s.b(2.2, .7, 8.65, 12.6, "#fff", "none")
        else:
            s.p(Polygon([(2.2, .1), (9.35, .1), (8.75, 6.5), (8.75, 13.5), (2.2, 13.5)]), "#fff"), s.b(2.05, 13.65, 14.9, 20.35, "#fff", "none")
            s.b(4.10, 4.84, 7.08, 6.08, "#fff", "#c4c9cc")
            for i in range(17):
                s.l(7.9 + i * .28, 19.2, 7.9 + i * .28, 20.35, "#c9ced1", .02)
    s.o.append(f'<g transform="translate({X0} {-Y1}) scale(.01)" fill="none" stroke-linecap="round"><path stroke="#cfd4d6" stroke-width="3" d="{muebles}"/><path stroke="#a9b0b5" stroke-width="12" d="{paredes}"/></g>')


def acomodo(plano, lateral, pie):
    return (f'<div class="pl" style="grid-template-columns:205.4mm 205.4mm 1fr"><div>{plano("PA")}</div>'
            f'<div>{plano("PB")}<div style="margin-top:4mm">{plano("AZ")}</div></div><div>{lateral}<div style="margin-top:6mm">{pie}</div></div></div>')


def gabinete_planta(s):
    if s.n == "PA":
        s.b(8.44, 14.55, 8.88, 16.40, "#fff", s.OXIDO, .05), s.tag(8.36, 16.05, "Gabinete", s.OXIDO, .2, "end"), s.tag(8.36, 15.8, "de energía", s.OXIDO, .2, "end")
        s.b(6.98, 8.02, 7.32, 8.30, s.AZUL, "none"), s.tag(7.55, 8.08, "GC", s.AZUL, .2)


def tableros(s):
    if s.n == "PA":
        s.ruta([(1.39, 14.45), (6.38, 14.45), (6.38, 13.88)], s.INK, .07)
        s.ruta([(7.10, 13.75), (7.10, 14.15), (8.66, 14.15), (8.66, 14.55)], s.INK, .07, ".25 .1")
        s.ruta([(8.55, 14.55), (8.55, 13.9), (8.2, 13.9), (8.2, 8.6), (7.35, 8.2)], s.AZUL, .04, ".12 .08")
        s.tag(7.55, 14.5, "2 de 6 AWG", s.INK, .19)
        s.c(1.39, 14.45, .2, "#fff", s.INK, .04), s.tag(1.39, 14.38, "M", s.INK, .2), s.tag(.65, 14.75, "Medidor", s.INK, .19)
        s.tab(6.18, 13.68, 6.58, 13.88, "TG", 5.97, 13.72), s.tab(6.90, 13.68, 7.30, 13.88, "TR", 6.80, 13.98)
        for k, _, _, _, (_, x, y) in RESERVA:
            s.b(x - .13, y - .13, x + .13, y + .13, "#fff", s.INK, .03, 0, ".06 .04"), s.tag(x, y + .2, k)


def azotea(s):
    s.p(LOTE, "#eef0ec", "none")
    s.b(2.10, 0, 8.70, 13.65, "#fff", s.INK, .06), s.p(TERRAZA, "#fff", s.INK, .06)
    s.b(2.35, 13.95, 6.25, 20.25, "#dfe8d4", "none"), s.b(9.35, 15.6, 14.55, 18.85, "none", s.MUTE, .04, dash=".2 .1")
    for y in (14, 15.7, 17.4):
        s.b(7.65, y, 8.70, y + 1.35, "#dfe8d4", "none")
    s.b(7.5, 9.9, 8.7, 13.65, "#eef0ec", s.MUTE, .03, dash=".15 .1"), s.b(4.9, 9.95, 6.5, 11.45, "#eef0f1"), s.c(5.7, 10.7, .55, "#fff")
    # la cadena 1 toma la fila de Zacatepec y media fila de en medio; la 2, el resto
    filas = (.63, 3.38, 6.13)
    orden = ["1.1", "1.2", "1.3", "1.4", "1.6", "1.5", "2.6", "2.5", "2.1", "2.2", "2.3", "2.4"]
    fin, prof = s.paneles(2.98, filas, 4, lambda i: orden[i])
    assert fin < 8.2 and filas[2] + prof < 9.9
    s.ruta([(fin, 1.75), (7.95, 1.75), (7.95, 9.2), (7.25, 9.2), (7.25, 13.8), (8.85, 13.8), (8.85, 14.55)], s.OXIDO, .07)
    for y in (4.5, 7.25):
        s.ruta([(fin, y), (7.95, y)], s.OXIDO, .07)
    s.b(8.44, 14.55, 8.88, 16.40, "none", s.OXIDO, .06, dash=".15 .08"), s.t(9.2, 14.15, "Gabinete de energía,\nabajo en la cochera", .3, s.OXIDO, a="start")
    s.t(5.3, 9.0, "12 paneles en 3 filas", .32), s.t(7.1, 12.6, "Bajante CD", .3, s.OXIDO, a="end")
    s.t(5.7, 10.6, "Tinaco", .3, s.MUTE, 500), s.t(8.1, 11.7, "Vacío", .3, s.MUTE, 500), s.t(4.3, 17.0, "Azotea verde", .34, s.MUTE, 500), s.t(12.0, 17.1, "Terraza con pérgola", .34, s.MUTE, 500)
    s.t(11.8, 7.6, "Patio", .34, s.MUTE, 500)
    s.cota(2.98, .35, fin, .35, f"{fin-2.98:.2f}"), s.cota(2.75, filas[0] + prof, 2.75, filas[1], f"{filas[1]-filas[0]-prof:.2f}")
    s.norte(10.4, 9.6), s.rumbo(11.8, 5.6)
    s.p(LOTE, "none", s.MUTE, .04), s.t(12.0, -.1, "Calle Zacatepec", .36, s.MUTE, 500)
    return s
