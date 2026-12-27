"""Datos eléctricos de la casa nueva N-1. Medidas en casa_nueva.py; los dibuja instalacion_electrica.py."""

import os
import re

import casa_nueva as c
from shapely.geometry import box

SALIDA = os.path.join(c.OUT, "electrica", "planos-electricos.pdf")
TITULO, PLANO, PREF = "Casa nueva", "Anteproyecto N-1", ""
NIVELES = {"PB": "Planta baja, ±0.00", "PA": "Planta alta, +3.24", "MN": "Medio nivel, +2.16"}
AREA = 277.4 - (6.95 - 1.30) * (12.50 - 7.10)            # construcción sin cochera, m²
LUZ = {"1": "Alumbrado planta baja y jardín", "2": "Alumbrado planta alta", "M1": "Alumbrado medio nivel y terraza"}

# ---------------------------------------------------------------- alumbrado
# id: (nivel, zona, circuito, módulo, apagador, botones inalámbricos [(nivel, x, y)], luminarias, W por luminaria, tipo)
# módulo: R = relevador con medición, D = atenuador. tipo: o plafón, c colgante, m muro, j jardín
LUCES = {
    "a": ("PB", "Sala", "1", "D", (3.20, 5.62), [], [(2.7, 2.3), (5.5, 2.3), (5.5, 4.3), (2.7, 4.3)], 9, "o"),
    "b": ("PB", "Entrada y vestíbulo", "1", "R", (1.75, 6.97), [("PB", 7.08, 10.75)], [(3.0, 6.45), (5.4, 6.45), (7.5, 7.0), (7.5, 8.7), (7.5, 11.4)], 9, "o"),
    "c": ("PB", "Comedor", "1", "D", (8.45, 9.03), [], [(9.2, 7.7), (9.8, 7.7), (10.4, 7.7)], 9, "c"),
    "d": ("PB", "Cocina", "1", "R", (9.72, 9.35), [], [(10.7, 9.8), (12.62, 9.1), (12.62, 7.7), (13.7, 7.1), (13.7, 9.9)], 9, "o"),
    "e": ("PB", "Medio baño", "1", "R", (8.32, 10.50), [], [(8.72, 10.0)], 9, "o"),
    "f": ("PB", "Despensa", "1", "R", (13.65, 11.37), [], [(13.6, 11.85)], 9, "o"),
    "g": ("PB", "Escalera", "1", "R", (7.93, 11.17), [("PA", 14.70, 11.80)], [(9.3, 12.22), (10.7, 12.22), (12.1, 12.22)], 6, "m"),
    "h": ("PB", "Cochera", "1", "R", (6.68, 11.18), [], [(5.3, 11.0), (2.8, 11.0), (2.8, 8.6), (5.3, 8.6)], 12, "o"),
    "i": ("PB", "Terraza de jardín", "1", "R", (8.80, 9.03), [], [(8.6, 5.5), (11.0, 5.5), (13.4, 5.5)], 9, "o"),
    "j": ("PB", "Jardín y agua", "1", "R", (9.15, 9.03), [], [(12.9, 3.9), (14.3, 1.1), (11.0, .8), (8.8, 1.2), (7.85, 2.9)], 5, "j"),
    "k": ("PB", "Fachada poniente", "1", "R", (2.10, 6.97), [], [(1.18, 7.2), (1.18, 5.6), (1.22, 11.95)], 7, "m"),
    "l": ("PA", "Recámara principal", "2", "D", (5.62, 4.23), [("PA", 1.58, 3.45)], [(5.4, 3.3), (5.4, 1.2), (2.9, 1.2), (2.9, 3.3)], 9, "o"),
    "m": ("PA", "Vestidor", "2", "R", (4.72, 4.63), [], [(4.4, 5.4), (4.4, 6.6)], 9, "o"),
    "n": ("PA", "Baño principal", "2", "R", (3.03, 4.78), [], [(2.3, 5.3), (2.3, 6.85)], 9, "o"),
    "o": ("PA", "Baño compartido", "2", "R", (3.48, 8.80), [], [(2.7, 8.3), (2.5, 9.45)], 9, "o"),
    "p": ("PA", "Lavado", "2", "R", (3.48, 10.25), [], [(2.6, 11.1)], 12, "o"),
    "q": ("PA", "Sala familiar", "2", "D", (6.83, 9.55), [], [(6.1, 9.0), (4.6, 9.0), (4.6, 11.0), (6.1, 11.0)], 9, "o"),
    "r": ("PA", "Pasillo", "2", "R", (8.30, 10.27), [("PA", 5.87, 4.75)], [(13.4, 10.75), (10.8, 10.75), (8.2, 10.9), (6.35, 6.3)], 7, "o"),
    "s": ("PA", "Recámara 2", "2", "D", (8.30, 9.88), [("PA", 7.23, 8.35)], [(8.2, 9.0), (9.9, 9.0), (9.9, 6.5), (8.2, 6.5)], 9, "o"),
    "t": ("PA", "Recámara 3", "2", "D", (13.70, 9.88), [("PA", 14.70, 8.35)], [(13.7, 9.0), (12.1, 9.0), (12.1, 6.5), (13.7, 6.5)], 9, "o"),
    "v": ("MN", "Estudio", "M1", "D", (2.62, 17.62), [], [(3.4, 18.3), (5.2, 18.3)], 12, "o"),
    "w": ("MN", "Baño del gimnasio", "M1", "R", (8.12, 17.62), [], [(7.4, 18.3), (7.4, 19.3)], 9, "o"),
    "x": ("MN", "Gimnasio", "M1", "R", (8.98, 17.12), [], [(10.1, 17.1), (11.9, 17.1), (13.7, 17.1), (13.7, 18.9), (11.9, 18.9), (10.1, 18.9)], 12, "o"),
    "y": ("MN", "Pérgola y asador", "M1", "R", (6.62, 17.24), [], [(6.6, 15.8), (4.9, 15.8), (4.7, 13.95)], 9, "o"),
    "z": ("MN", "Paso techado", "M1", "R", (8.62, 15.15), [("MN", 11.10, 12.75)], [(9.6, 13.95), (11.0, 14.3), (12.6, 14.3)], 9, "o"),
}

ABAJO = "cdefghijpqrst"                    # apagadores con la letra debajo, para no pisar el muro

# ---------------------------------------------------------------- contactos y fuerza
# circuito: (servicio, protección, control, salidas [(nivel, x, y)], VA fijo o None = 180 por salida, tipo)
# tipo: n contacto, f con falla a tierra, e salida especial. Protección: ITM, +FT falla a tierra, +FA falla de arco
FUERZA = {
    "3": ("Contactos sala y vestíbulo", "FA", "", [("PB", 1.55, 1.75), ("PB", 1.55, 3.5), ("PB", 1.55, 5.3), ("PB", 6.68, 1.48), ("PB", 5.5, 6.98), ("PB", 7.07, 8.3)], None, "n"),
    "4": ("Cocina, cubierta norte", "FT", "", [("PB", 11.2, 10.95), ("PB", 12.0, 10.95)], 1500, "f"),
    "5": ("Isla, cubierta oriente, comedor y despensa", "FT", "", [("PB", 12.27, 7.35), ("PB", 12.27, 9.45), ("PB", 14.66, 6.8), ("PB", 14.66, 9.6), ("PB", 9.35, 8.75), ("PB", 14.66, 11.75)], 1500, "f"),
    "6": ("Refrigerador", "ITM", "Medición", [("PB", 10.2, 10.95)], 600, "e"),
    "7": ("Microondas", "ITM", "", [("PB", 13.2, 10.95)], 1500, "e"),
    "8": ("Lavavajillas", "FT", "Se corta", [("PB", 14.66, 8.55)], 1300, "e"),
    "9": ("Contactos de baños", "FT", "", [("PB", 8.38, 9.45), ("PA", 3.0, 6.18), ("PA", 1.95, 7.72)], 1500, "f"),
    "10": ("Lavadora y secadora de gas", "FT", "Se corta", [("PA", 1.85, 12.2), ("PA", 2.55, 12.2)], 1500, "e"),
    "11": ("Contactos recámara principal", "FA", "", [("PA", 1.58, .85), ("PA", 1.58, 3.85), ("PA", 6.68, .62), ("PA", 5.0, 4.23), ("PA", 5.47, 4.8)], None, "n"),
    "12": ("Contactos recámaras 2 y 3", "FA", "", [("PA", 7.22, 6.3), ("PA", 7.22, 8.75), ("PA", 10.72, 6.85), ("PA", 10.72, 8.9), ("PA", 11.13, 6.85), ("PA", 11.13, 8.9), ("PA", 14.7, 6.3), ("PA", 14.7, 8.75)], None, "n"),
    "13": ("Contactos sala familiar y pasillo", "FA", "", [("PA", 3.88, 9.4), ("PA", 3.88, 11.8), ("PA", 5.0, 7.68), ("PA", 6.83, 8.4), ("PA", 11.6, 10.27)], None, "n"),
    "14": ("Cochera y portón", "FT", "", [("PB", 5.2, 7.38), ("PB", 4.2, 12.22), ("PB", 6.68, 9.4), ("PB", 1.6, 9.8)], 1200, "f"),
    "15": ("Bomba de agua (lugar por definir)", "FT", "Por nivel", [("PB", 1.62, 12.2)], 1650, "e"),
    "16": ("Exteriores y fuente", "FT", "Fuente", [("PB", 7.05, 6.05), ("PB", 14.75, 6.05), ("PB", 7.85, .8)], None, "f"),
    "17": ("Gabinete de control", "ITM", "", [("PB", 12.75, 12.05)], 300, "e"),
    "M2": ("Contactos estudio", "FA", "", [("MN", 3.0, 19.58), ("MN", 4.8, 19.58), ("MN", 6.5, 17.65)], 900, "n"),
    "M3": ("Contacto baño del gimnasio", "FT", "", [("MN", 6.85, 18.25)], 1500, "f"),
    "M4": ("Caminadora", "FT", "Se corta", [("MN", 9.5, 19.58)], 1800, "e"),
    "M5": ("Contactos gimnasio", "FT", "", [("MN", 10.75, 19.58), ("MN", 14.58, 15.3), ("MN", 12.6, 19.58)], None, "f"),
    "M6": ("Terraza y asador", "FT", "", [("MN", 5.7, 13.15), ("MN", 3.05, 17.22), ("MN", 8.25, 14.4)], None, "f"),
}
RESERVA = [("G1", "Cargador de auto, 32 A", "2P-40 A", "8 AWG", ("PB", 4.35, 7.38)), ("G2", "Parrilla de inducción", "2P-40 A", "8 AWG", ("PB", 12.62, 8.4))]
TABLERO = (("PB", 3.95, 7.10), ("MN", 8.86, 15.25))   # origen de los circuitos: TR y TM

# ---------------------------------------------------------------- control
PRES = [("PB", 4.1, 3.3), ("PB", 11.4, 8.5), ("PB", 6.6, 6.75), ("PB", 9.2, 10.55), ("PA", 12.1, 11.0), ("PA", 5.3, 10.0), ("PA", 4.1, 2.5), ("PA", 9.05, 7.8), ("PA", 12.9, 7.8), ("MN", 4.3, 17.95), ("MN", 11.0, 18.2)]
FUGA = [("PB", 8.45, 10.85), ("PB", 13.95, 8.1), ("PA", 1.65, 4.72), ("PA", 1.65, 8.45), ("PA", 1.65, 11.45), ("MN", 8.1, 18.95)]
PUERTA = [("PB", 1.62, 6.0), ("PB", 6.68, 12.22), ("PB", 14.45, 6.5), ("PB", 1.62, 7.55), ("MN", 6.1, 17.62), ("MN", 9.2, 15.18), ("MN", 12.25, 12.75)]
HUMO = [("PB", 10.1, 8.75), ("PB", 5.9, 9.9), ("PA", 4.1, 1.8), ("PA", 10.2, 7.8), ("PA", 11.6, 7.8), ("PA", 9.4, 10.75), ("MN", 5.9, 18.75), ("MN", 12.8, 18.0)]
AP = [("PB", 7.5, 9.75), ("PA", 5.35, 11.75), ("MN", 4.3, 18.85), ("MN", 11.0, 16.2)]

MOTOR = ("14", 3)                        # salida del portón
TABLERO_EXTRA = [("Tablero TM, 12 espacios", 1)]

# ---------------------------------------------------------------- textos
MEDICION = (2, "ESP32 de medición (2), en TR y TM")
LUGAR_GC = "despensa"
NOTA_CTO = " M2 a M6 salen del tablero TM, en el gimnasio."
COLS = 2
TXT_AP = """Vestíbulo, sala familiar, estudio y gimnasio.

Los contenedores y la lámina son una caja de metal que
bloquea el Wi-Fi: por eso estudio y gimnasio llevan su propio
punto de acceso, conectado por cable."""
CRITERIOS = """<li><b>Tableros en la entrada.</b> TG recibe a CFE y TR alimenta la casa desde el inversor. Quedan junto al medidor y con paso libre al frente.</li>
<li><b>Estructura y contenedores a tierra.</b> Marcos de acero, lámina, contenedores y soportes de paneles se unen al mismo sistema de tierra. El medio nivel lleva su propio electrodo, unido al de la casa.</li>
<li><b>Canalización antes que lámina.</b> Con muros de lámina y losacero, las cajas y pasos se marcan antes de cerrar. Todo paso por metal lleva protector.</li>
<li><b>Neutro en todas las cajas de apagador</b> y cajas de 65 mm o más de fondo, para que quepan los módulos.</li>
<li><b>Bomba en lugar provisional.</b> El anteproyecto N-1 todavía no ubica cisterna ni calentador.</li>"""
GAB = (2.00, .50, 1.46, .04)
GAB_TXT = """<p>Escala 1:20. En el paso techado, contra la casa. La ventana del pasillo empieza a 1.98 m de este piso, así que el gabinete queda debajo.</p>
<h2>Por qué ahí</h2><ul><li>Afuera de los cuartos, a la sombra y con aire.</li><li>La bajada desde los paneles es corta y directa.</li><li>Hay 1.45 m libres al frente para trabajar.</li><li>Lejos de los autos, que podrían golpear las baterías en la cochera.</li></ul>
<h2>Por cuidar</h2><ul><li>Frente de rejilla, no cerrado: el inversor necesita 50 cm libres a cada lado, arriba y abajo.</li><li>Fondo y piso incombustibles. El ESP32 del gabinete mide la temperatura y avisa si sube.</li><li>Conviene que el vidrio de la ventana de arriba sea fijo.</li></ul>"""
ESTRUCTURA = "<li>Paneles y viento sobre la losacero de azotea.</li><li>Pasos de tubería en trabes y contenedores.</li>"

# ---------------------------------------------------------------- dibujo
VENTANA = {"PB": (-.15, -.35, 15.25, 13.15), "MN": (.75, 12.45, 15.25, 20.15), "PA": (1.0, 0, 15.25, 12.75)}
NOMBRES = {
    "PB": [(4.1, 2.9, "Sala"), (4.2, 6.05, "Entrada"), (4.05, 9.7, "Cochera"), (9.8, 6.75, "Comedor"), (11.55, 9.95, "Cocina"), (8.98, 9.4, "½ baño"), (14.12, 12.1, "Despensa"), (11.2, 2.4, "Jardín"), (10.9, 4.8, "Terraza de jardín")],
    "PA": [(4.1, .75, "Recámara principal"), (4.4, 6.0, "Vestidor"), (2.4, 5.8, "Baño"), (2.6, 8.8, "Baño"), (2.75, 11.6, "Lavado"), (5.3, 10.45, "Sala familiar"), (9.1, 7.2, "Recámara 2"), (12.9, 7.2, "Recámara 3"), (12.1, 10.35, "Pasillo"), (11.0, 3.0, "Jardín abajo")],
    "MN": [(4.0, 19.33, "Estudio"), (7.42, 18.75, "Baño"), (12.8, 16.4, "Gimnasio"), (5.7, 14.95, "Terraza"), (10.4, 13.35, "Paso techado")],
}


def fondo(s):
    f = re.sub(r"<text.*?</text>", "", {"PB": c.planta_baja, "MN": c.medio_nivel, "PA": c.planta_alta}[s.n]())
    s.o.append(f'<g opacity=".30" style="filter:grayscale(1)">{f[f.index(">")+1:f.rindex("</svg>")]}</g>')
    s.p(muros(s.n), "#a9b0b5")


def muros(n):
    return c.polig(*{"PB": (c.PB_MUROS, c.PB_VANOS), "PA": (c.PA_MUROS, c.PA_VANOS), "MN": (c.NM_MUROS, c.NM_VANOS)}[n])


def libre(n, p):
    return (c.HUELLA_PA if n == "PA" else c.LOTE).contains(p) and not muros(n).contains(p)


def acomodo(plano, lateral, pie):
    return (f'<div class="pl" style="grid-template-columns:205.4mm 190mm 1fr">{plano("PB")}{plano("PA")}<div>{lateral}</div>'
            f'<div style="grid-column:1/3;display:flex;gap:9mm">{plano("MN")}<div style="flex:1">{pie}</div></div></div>')


def gabinete_planta(s):
    if s.n == "MN":
        s.b(12.95, 13.02, 14.95, 13.47, "#fff", s.OXIDO, .05)
        s.tag(13.95, 13.17, "Gabinete de energía", s.OXIDO, .2)
    if s.n == "PB":
        s.b(12.52, 12.16, 13.0, 12.35, s.AZUL, "none"), s.tag(12.95, 11.62, "GC", s.AZUL, .22)


def tableros(s):
    if s.n == "PB":
        s.ruta([(.72, 7.22), (3.05, 7.18)], s.INK, .07)
        s.ruta([(3.6, 7.0), (7.45, 7.0), (7.45, 11.18), (13.6, 11.18), (13.6, 13.05)], s.INK, .07, ".25 .1")
        s.ruta([(13.0, 12.25), (13.9, 12.25), (13.9, 13.05)], s.AZUL, .04, ".12 .08")
        s.tag(10.35, 11.5, "2 alimentadores 6 AWG + 1 de 8 AWG, por plafón", s.INK, .19)
        s.c(.72, 7.22, .2, "#fff", s.INK, .04), s.tag(.72, 7.15, "M", s.INK, .2), s.tag(.62, 7.55, "Medidor", s.INK, .19)
        s.tab(3.05, 6.9, 3.45, 7.1, "TG", 3.25, 6.62), s.tab(3.75, 6.9, 4.15, 7.1, "TR", 3.95, 6.62)
        for k, nom, itm, cal, (bn, x, y) in RESERVA:
            s.b(x - .13, y - .13, x + .13, y + .13, "#fff", s.INK, .03, 0, ".06 .04"), s.tag(x, y + .2, k)
    if s.n == "MN":
        s.ruta([(13.2, 13.47), (13.2, 13.75), (8.6, 13.75), (8.6, 15.25), (8.8, 15.25)], s.INK, .07, ".25 .1")
        s.tab(8.86, 15.08, 9.02, 15.43, "TM", 9.25, 15.2)
        s.tag(10.9, 13.85, "Alimentador TM, 8 AWG", s.INK, .19)
        s.tag(13.95, 13.6, "Sube a paneles", s.OXIDO, .19)


def azotea(s):
    s.p(c.LOTE, "#eef0ec", "none"), s.p(c.HUELLA_NM, "#e3dcd6", s.MUTE, .03)
    s.p(box(1.30, .20, 6.95, 12.50).union(box(6.95, 5.0, 14.97, 12.50)), "#fff", s.INK, .06)
    s.b(3.7, 5.4, 4.9, 6.6, "#e8f1f5"), s.b(2.0, 10.0, 3.68, 11.68, "#eef0f1"), s.c(2.84, 10.84, .6, "#fff")
    filas = (5.75, 8.85)
    fin, prof = s.paneles(7.70, filas, 6, lambda i: f"{i//6+1}.{i%6+1}")
    assert fin < 14.85 and filas[1] + prof < 12.38
    s.ruta([(fin, 6.9), (14.78, 6.9), (14.78, 13.2)], s.OXIDO, .07), s.ruta([(fin, 10.0), (14.78, 10.0)], s.OXIDO, .07)
    s.b(12.95, 13.02, 14.95, 13.47, "#fff", s.OXIDO, .05), s.t(12.8, 13.15, "Gabinete de energía", .3, s.OXIDO, a="end")
    s.t(11.1, 5.3, "Cadena 1", .32), s.t(11.1, 11.3, "Cadena 2", .32), s.t(13.1, 11.85, "Bajante CD", .3, s.OXIDO)
    s.t(4.3, 5.85, "Domo", .3, s.MUTE, 500), s.t(2.84, 10.75, "Tinaco", .3, s.MUTE, 500), s.t(4.1, 2.6, "Libre para 6 u 8\npaneles más", .34, s.MUTE, 500)
    s.t(11.1, 1.2, "Jardín", .34, s.MUTE, 500), s.t(5.6, 16.4, "Contenedores", .34, s.MUTE, 500)
    s.cota(7.70, 8.45, fin, 8.45, f"{fin-7.70:.2f}"), s.cota(7.4, 8.0, 7.4, 8.85, ".85")
    s.norte(4.2, 13.0), s.rumbo(11.1, 4.4)
    s.p(c.LOTE, "none", s.MUTE, .04), s.t(7.5, -.55, "Calle Zacatepec", .36, s.MUTE, 500)
    return s
