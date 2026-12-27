"""
Instalación eléctrica de la casa nueva N-1: solar, baterías y control inalámbrico.

Las salidas, circuitos y módulos se capturan una sola vez aquí; las plantas, el cuadro de
cargas, los conteos y los cálculos salen de esos datos. Medidas de la casa: casa_nueva.py.

Uso: python blender/instalacion_electrica.py
     ->  assets/casa-nueva/electrica/planos-electricos.pdf  (requiere shapely y Chromium;
         CHROME=/ruta/al/navegador si no está en la ruta por defecto)
"""

import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

import casa_nueva as c
from shapely.geometry import box

OUT = os.path.join(c.OUT, "electrica")
INK, MUTE, AMBAR, AZUL, OXIDO, VERDE = "#1d2226", "#6d757c", "#d98a00", "#1766a8", "#b8452c", "#3d7d3a"
V = 120                                  # tensión de cálculo fase a neutro
ESCALA = 75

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
AMP = {"1": 15, "2": 15, "M1": 15}       # los demás, 20 A
RESERVA = [("G1", "Cargador de auto, 32 A", "2P-40 A", "8 AWG", ("PB", 4.35, 7.38)), ("G2", "Parrilla de inducción", "2P-40 A", "8 AWG", ("PB", 12.62, 8.4))]
TR, TM = (3.95, 7.10), (8.86, 15.25)     # tablero respaldado y tablero del medio nivel

# ---------------------------------------------------------------- control
PRES = [("PB", 4.1, 3.3), ("PB", 11.4, 8.5), ("PB", 6.6, 6.75), ("PB", 9.2, 10.55), ("PA", 12.1, 11.0), ("PA", 5.3, 10.0), ("PA", 4.1, 2.5), ("PA", 9.05, 7.8), ("PA", 12.9, 7.8), ("MN", 4.3, 17.95), ("MN", 11.0, 18.2)]
FUGA = [("PB", 8.45, 10.85), ("PB", 13.95, 8.1), ("PA", 1.65, 4.72), ("PA", 1.65, 8.45), ("PA", 1.65, 11.45), ("MN", 8.1, 18.95)]
PUERTA = [("PB", 1.62, 6.0), ("PB", 6.68, 12.22), ("PB", 14.45, 6.5), ("PB", 1.62, 7.55), ("MN", 6.1, 17.62), ("MN", 9.2, 15.18), ("MN", 12.25, 12.75)]
HUMO = [("PB", 10.1, 8.75), ("PB", 5.9, 9.9), ("PA", 4.1, 1.8), ("PA", 10.2, 7.8), ("PA", 11.6, 7.8), ("PA", 9.4, 10.75), ("MN", 5.9, 18.75), ("MN", 12.8, 18.0)]
AP = [("PB", 7.5, 9.75), ("PA", 5.35, 11.75), ("MN", 4.3, 18.85), ("MN", 11.0, 16.2)]

# ---------------------------------------------------------------- energía
CONSUMO = [                              # Wh por día, estimados
    ("Refrigerador", 1500, 1500), ("Iluminación LED", 1100, 500), ("Cocina: microondas, lavavajillas, chicos", 1700, 200),
    ("Lavadora, secadora de gas y plancha", 900, 0), ("Televisión y electrónica", 900, 200), ("Estudio", 1000, 500),
    ("Red, Raspberry Pi y módulos", 1300, 1300), ("Bomba de agua", 500, 400), ("Gimnasio", 700, 0),
    ("Fuente, portón, exteriores", 400, 50), ("Consumo propio del inversor", 1400, 1400),
]
PV_N, PV_W, PV_VOC, PV_VMP, PV_ISC = 12, 550, 50, 42, 14.0      # módulo típico, 2.28 x 1.13 m
PVOUT = 1813 / 365.25                    # kWh/kWp al día en Morelia (Global Solar Atlas, vía opsglobal.mx)
DERATE = .90                             # orientación, polvo y sombras propias del sitio
BAT_N, BAT_KWH, DOD = 2, 5.12, .90


def energia():
    d = {"dia": sum(x[1] for x in CONSUMO) / 1000, "esencial": sum(x[2] for x in CONSUMO) / 1000}
    d["kwp"] = PV_N * PV_W / 1000
    d["gen"] = d["kwp"] * PVOUT * DERATE
    d["nublado"] = d["kwp"] * 2.0 * .75  # día muy nublado: 2 horas pico
    d["bat"] = BAT_N * BAT_KWH
    d["util"] = d["bat"] * DOD
    d["voc"] = PV_N / 2 * PV_VOC * 1.12  # factor de frío de -1 a -5 °C
    d["vmp"] = PV_N / 2 * PV_VMP * .85
    return d


OHM = {"14": 10.3, "12": 6.5, "10": 4.07, "8": 2.55, "6": 1.61}


def cuadro():
    """Filas del cuadro de cargas; el calibre sube si la caída pasa de 3 % y las fases se equilibran."""
    filas = []
    luz = {}
    for g in LUCES.values():
        luz.setdefault(g[2], []).append(g)
    for k in ["1", "2"] + [k for k in FUERZA if k[0] != "M"] + ["M1"] + [k for k in FUERZA if k[0] == "M"]:
        if k in luz:
            n = sum(len(g[6]) for g in luz[k])
            va = sum(len(g[6]) * g[7] for g in luz[k])
            nom = {"1": "Alumbrado planta baja y jardín", "2": "Alumbrado planta alta", "M1": "Alumbrado medio nivel y terraza"}[k]
            prot, ctl, pts = "FA", "Módulos", [(g[0], *q) for g in luz[k] for q in g[6]]
        else:
            nom, prot, ctl, pts, va, _ = FUERZA[k]
            n = len(pts)
            va = va or 180 * n
        o, niv = (TM, "MN") if k[0] == "M" else (TR, "PB")
        L = max(abs(x - o[0]) + abs(y - o[1]) + (6 if nv != niv else 3) for nv, x, y in pts)
        amp = AMP.get(k, 20)
        cal = "14" if amp == 15 else "12"
        caida = lambda q: 2 * L * va / V * OHM[q] / 1000 / V * 100
        if caida(cal) > 3:
            cal = "12" if cal == "14" else "10"
        filas.append(dict(k=k, nom=nom, n=n, va=va, amp=amp, cal=cal, prot=prot, ctl=ctl, L=L, e=caida(cal)))
    for grupo in ([f for f in filas if f["k"][0] == "M"], [f for f in filas if f["k"][0] != "M"]):
        s = {"A": 0, "B": 0}
        for f in sorted(grupo, key=lambda f: -f["va"]):
            f["fase"] = min(s, key=s.get)
            s[f["fase"]] += f["va"]
    return filas


def demanda():
    area = 277.4 - (6.95 - 1.30) * (12.50 - 7.10)
    gen = area * 33 + 3 * 1500
    d1 = 3000 + (gen - 3000) * .35
    fijos = [("Bomba", 1650), ("Lavavajillas", 1300), ("Microondas", 1500), ("Caminadora", 1800)]
    d2 = sum(v for _, v in fijos) * .75 + 1800 * .25
    return dict(area=area, gen=gen, d1=d1, d2=d2, total=d1 + d2, reserva=32 * 240 + 7200)


def comprobar(filas, e):
    niv = {"PB": c.LOTE, "PA": c.HUELLA_PA, "MN": c.LOTE}
    muros = {"PB": c.polig(c.PB_MUROS, c.PB_VANOS), "PA": c.polig(c.PA_MUROS, c.PA_VANOS), "MN": c.polig(c.NM_MUROS, c.NM_VANOS)}
    from shapely.geometry import Point
    pts = [(g[0], *p) for g in LUCES.values() for p in [g[4], *g[6]]] + [b for g in LUCES.values() for b in g[5]]
    pts += [p for f in FUERZA.values() for p in f[3]] + PRES + FUGA + PUERTA + HUMO + AP
    for n, x, y in pts:
        assert niv[n].contains(Point(x, y)), (n, x, y)
        assert not muros[n].contains(Point(x, y)), ("en muro", n, x, y)
    for f in filas:
        assert f["va"] <= f["amp"] * V * .8 + 1, f
        assert f["e"] <= 3.0, f
    for g in ("M", ""):
        s = [sum(f["va"] for f in filas if (f["k"][0] == "M") == bool(g) and f["fase"] == q) for q in "AB"]
        assert abs(s[0] - s[1]) / max(s) < .15, s
    assert e["voc"] < 500 and e["vmp"] > 150 and e["kwp"] * 1000 <= 10400
    assert e["gen"] > e["dia"]


# ---------------------------------------------------------------- plantas
VENTANA = {"PB": (-.15, -.35, 15.25, 13.15), "MN": (.75, 12.45, 15.25, 20.15), "PA": (1.0, 0, 15.25, 12.75)}
FONDO = {"PB": c.planta_baja, "MN": c.medio_nivel, "PA": c.planta_alta}


class Pl(c.Lam):
    def __init__(self, nivel=None):
        super().__init__()
        self.n = nivel
        if not nivel:                    # hoja en blanco para la simbología
            return
        f = re.sub(r"<text.*?</text>", "", FONDO[nivel]())
        self.o.append(f'<g opacity=".30" style="filter:grayscale(1)">{f[f.index(">")+1:f.rindex("</svg>")]}</g>')
        m = {"PB": (c.PB_MUROS, c.PB_VANOS), "PA": (c.PA_MUROS, c.PA_VANOS), "MN": (c.NM_MUROS, c.NM_VANOS)}[nivel]
        self.p(c.polig(*m), "#a9b0b5")

    def tag(self, x, y, s, col=INK, size=.19, a="middle"):
        self.o.append(f'<text x="{x:.2f}" y="{-y:.2f}" font-size="{size}" fill="{col}" font-weight="700" text-anchor="{a}" stroke="#fff" stroke-width=".05" paint-order="stroke">{s}</text>')

    def curva(self, p, q, col=AMBAR):
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        dx, dy = q[0] - p[0], q[1] - p[1]
        self.o.append(f'<path d="M{p[0]:.2f} {-p[1]:.2f}Q{mx-dy*.12:.2f} {-(my+dx*.12):.2f} {q[0]:.2f} {-q[1]:.2f}" fill="none" stroke="{col}" stroke-width=".022" stroke-dasharray=".1 .06"/>')

    def ruta(self, pts, col, sw=.06, dash=""):
        self.o.append(f'<polyline points="{" ".join(f"{x:.2f},{-y:.2f}" for x, y in pts)}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linejoin="round"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")

    def tri(self, x, y, r, fill, stroke):
        self.o.append(f'<path d="M{x:.3f} {-(y+r):.3f}L{x+r*.9:.3f} {-(y-r*.6):.3f}L{x-r*.9:.3f} {-(y-r*.6):.3f}Z" fill="{fill}" stroke="{stroke}" stroke-width=".025"/>')

    def fin(self, tit):
        x0, y0, x1, y1 = VENTANA[self.n]
        w, h = (x1 - x0) * 1000 / ESCALA, (y1 - y0) * 1000 / ESCALA
        return self.svg(tit, x0, y0, x1, y1).replace("<svg ", f'<svg style="width:{w:.2f}mm;height:{h:.2f}mm" ', 1).replace("Archivo, ", "")


def s_luz(s, x, y, t="o"):
    if t == "m":
        s.c(x, y, .11, "#ffd680", AMBAR, .03), s.l(x - .17, y, x + .17, y, AMBAR, .03)
    elif t == "j":
        s.tri(x, y, .15, "#ffd680", AMBAR)
    else:
        s.c(x, y, .14, "#fff3d6" if t == "o" else "#ffd680", AMBAR, .03)
        s.l(x - .1, y - .1, x + .1, y + .1, AMBAR, .022), s.l(x - .1, y + .1, x + .1, y - .1, AMBAR, .022)


def s_apag(s, x, y, mod):
    s.b(x - .11, y - .11, x + .11, y + .11, AZUL if mod == "R" else "#fff", AZUL, .035, .03)
    s.c(x, y, .045, "#fff" if mod == "R" else AZUL, "none")


def s_boton(s, x, y):
    s.c(x, y, .11, "#fff", AZUL, .035), s.c(x, y, .045, AZUL, "none")


def s_cont(s, x, y, t):
    s.c(x, y, .12, {"n": "#fff", "f": "#d7ead5", "e": INK}[t], INK if t != "f" else VERDE, .03)
    q = "#fff" if t == "e" else INK
    s.l(x - .04, y - .07, x - .04, y + .07, q, .025), s.l(x + .04, y - .07, x + .04, y + .07, q, .025)


def s_ap(s, x, y):
    s.c(x, y, .05, AZUL, "none")
    for r in (.13, .22, .31):
        s.o.append(f'<path d="M{x-r*.75:.3f} {-y-r*.66:.3f}A{r} {r} 0 0 1 {x+r*.75:.3f} {-y-r*.66:.3f}" fill="none" stroke="{AZUL}" stroke-width=".04"/>')


def s_pres(s, x, y):
    s.tri(x, y, .14, "#cfe3f5", AZUL)


def s_fuga(s, x, y):
    s.o.append(f'<path d="M{x} {-y-.15}C{x+.17} {-y+.03} {x+.1} {-y+.13} {x} {-y+.13}C{x-.1} {-y+.13} {x-.17} {-y+.03} {x} {-y-.15}Z" fill="#cfe3f5" stroke="{AZUL}" stroke-width=".025"/>')


def s_puerta(s, x, y):
    s.b(x - .13, y - .05, x - .01, y + .05, AZUL, "none"), s.b(x + .03, y - .05, x + .13, y + .05, "#fff", AZUL, .025)


def s_humo(s, x, y):
    s.c(x, y, .14, "#fff", OXIDO, .035), s.t(x, y - .06, "H", .17, OXIDO, 700)


def s_tab(s, x0, y0, x1, y1, nom, lx, ly):
    s.b(x0, y0, x1, y1, "#fff", INK, .035)
    s.o.append(f'<path d="M{x0} {-y0}L{x1} {-y0}L{x1} {-y1}Z" fill="{INK}"/>')
    s.tag(lx, ly, nom, INK, .22)


NOMBRES = {
    "PB": [(4.1, 2.9, "Sala"), (4.2, 6.05, "Entrada"), (4.05, 9.7, "Cochera"), (9.8, 6.75, "Comedor"), (11.55, 9.95, "Cocina"), (8.98, 9.4, "½ baño"), (14.12, 12.1, "Despensa"), (11.2, 2.4, "Jardín"), (10.9, 4.8, "Terraza de jardín")],
    "PA": [(4.1, .75, "Recámara principal"), (4.4, 6.0, "Vestidor"), (2.4, 5.8, "Baño"), (2.6, 8.8, "Baño"), (2.75, 11.6, "Lavado"), (5.3, 10.45, "Sala familiar"), (9.1, 7.2, "Recámara 2"), (12.9, 7.2, "Recámara 3"), (12.1, 10.35, "Pasillo"), (11.0, 3.0, "Jardín abajo")],
    "MN": [(4.0, 19.33, "Estudio"), (7.42, 18.75, "Baño"), (12.8, 16.4, "Gimnasio"), (5.7, 14.95, "Terraza"), (10.4, 13.35, "Paso techado")],
}


def rotulos(s):
    for x, y, t in NOMBRES[s.n]:
        s.tag(x, y, t, "#7d858b", .24)


def gabinete_planta(s):
    if s.n == "MN":
        s.b(12.95, 13.02, 14.95, 13.47, "#fff", OXIDO, .05)
        s.tag(13.95, 13.17, "Gabinete de energía", OXIDO, .2)
    if s.n == "PB":
        s.b(12.52, 12.16, 13.0, 12.35, AZUL, "none"), s.tag(12.95, 11.62, "GC", AZUL, .22)


def alumbrado(n):
    s = Pl(n)
    rotulos(s), gabinete_planta(s)
    for k, (niv, zona, cto, mod, ap, bot, lum, w, tipo) in LUCES.items():
        if niv == n:
            for p, q in zip([ap] + lum, lum):
                s.curva(p, q)
    for k, (niv, zona, cto, mod, ap, bot, lum, w, tipo) in LUCES.items():
        if niv == n:
            for q in lum:
                s_luz(s, *q, tipo), s.tag(q[0] + .23, q[1] + .1, k, AMBAR, .18, "start")
            s_apag(s, *ap, mod), s.tag(ap[0], ap[1] + (.17 if ap[1] < 9 or n == "MN" else -.3), k, AZUL)
        for bn, x, y in bot:
            if bn == n:
                s_boton(s, x, y), s.tag(x, y + .17, k, AZUL)
    for lista, f in ((PRES, s_pres), (FUGA, s_fuga), (PUERTA, s_puerta), (HUMO, s_humo), (AP, s_ap)):
        for bn, x, y in lista:
            if bn == n:
                f(s, x, y)
    return s.fin("Alumbrado y control " + n)


def contactos(n):
    s = Pl(n)
    rotulos(s), gabinete_planta(s)
    if n == "PB":
        s.ruta([(.72, 7.22), (3.05, 7.18)], INK, .07)
        s.ruta([(3.6, 7.0), (7.45, 7.0), (7.45, 11.18), (13.6, 11.18), (13.6, 13.05)], INK, .07, ".25 .1")
        s.ruta([(13.0, 12.25), (13.9, 12.25), (13.9, 13.05)], AZUL, .04, ".12 .08")
        s.tag(10.35, 11.5, "2 alimentadores 6 AWG + 1 de 8 AWG, por plafón", INK, .19)
        s.c(.72, 7.22, .2, "#fff", INK, .04), s.tag(.72, 7.15, "M", INK, .2), s.tag(.62, 7.55, "Medidor", INK, .19)
        s_tab(s, 3.05, 6.9, 3.45, 7.1, "TG", 3.25, 6.62), s_tab(s, 3.75, 6.9, 4.15, 7.1, "TR", 3.95, 6.62)
        for k, nom, itm, cal, (bn, x, y) in RESERVA:
            s.b(x - .13, y - .13, x + .13, y + .13, "#fff", INK, .03, 0, ".06 .04"), s.tag(x, y + .2, k)
    if n == "MN":
        s.ruta([(13.2, 13.47), (13.2, 13.75), (8.6, 13.75), (8.6, 15.25), (8.8, 15.25)], INK, .07, ".25 .1")
        s_tab(s, 8.86, 15.08, 9.02, 15.43, "TM", 9.25, 15.2)
        s.tag(10.9, 13.85, "Alimentador TM, 8 AWG", INK, .19)
        s.tag(13.95, 13.6, "Sube a paneles", OXIDO, .19)
    for k, (nom, prot, ctl, pts, va, t) in FUERZA.items():
        for i, (bn, x, y) in enumerate(pts):
            if bn == n:
                esp = "e" if nom.startswith("Cochera") and i == 3 else t
                s_cont(s, x, y, esp), s.tag(x, y + .17, k)
    return s.fin("Contactos y fuerza " + n)


def azotea():
    s = c.Lam()
    s.p(c.LOTE, "#eef0ec", "none"), s.p(c.HUELLA_NM, "#e3dcd6", c.C["mute"], .03)
    techo = box(1.30, .20, 6.95, 12.50).union(box(6.95, 5.0, 14.97, 12.50))
    s.p(techo, "#fff", INK, .06)
    s.b(3.7, 5.4, 4.9, 6.6, "#e8f1f5", c.C["mueble"]), s.b(2.0, 10.0, 3.68, 11.68, "#eef0f1", c.C["mueble"]), s.c(2.84, 10.84, .6, "#fff")
    x0, w, prof, filas = 7.70, 1.134, 2.28 * math.cos(math.radians(10)), (5.75, 8.85)
    for j, y in enumerate(filas):
        for i in range(PV_N // 2):
            x = x0 + i * (w + .02)
            s.b(x, y, x + w, y + prof, "#2c4a63", "#fff", .03)
            for q in range(1, 6):
                s.l(x + .04, y + q * prof / 6, x + w - .04, y + q * prof / 6, "#54748e", .012)
            s.t(x + w / 2, y + prof / 2 - .1, f"{j+1}.{i+1}", .28, "#fff", 600)
    fin = x0 + 6 * (w + .02)
    assert fin < 14.85 and filas[1] + prof < 12.38
    s.o.append(f'<polyline points="{fin},{-6.9} {14.78},{-6.9} {14.78},{-13.2}" fill="none" stroke="{OXIDO}" stroke-width=".07"/>')
    s.l(fin, 10.0, 14.78, 10.0, OXIDO, .07)
    s.c(14.62, 11.6, .13, "#fff", OXIDO, .05)
    s.b(12.95, 13.02, 14.95, 13.47, "#fff", OXIDO, .05), s.t(12.8, 13.15, "Gabinete de energía", .3, OXIDO, a="end")
    s.t(11.1, 5.3, "Cadena 1", .32), s.t(11.1, 11.3, "Cadena 2", .32), s.t(12.9, 11.85, "Bajante CD", .3, OXIDO)
    s.t(4.3, 5.85, "Domo", .3, MUTE, 500), s.t(2.84, 10.75, "Tinaco", .3, MUTE, 500), s.t(4.1, 2.6, "Libre para 6 u 8\npaneles más", .34, MUTE, 500)
    s.t(11.1, 1.2, "Jardín", .34, MUTE, 500), s.t(5.6, 16.4, "Contenedores", .34, MUTE, 500)
    s.cota(x0, 8.45, fin, 8.45, f"{fin-x0:.2f}"), s.cota(7.4, 8.0, 7.4, 8.85, ".85")
    # norte del topográfico, 30 grados a la derecha de la vertical, y rumbo de los paneles
    a = math.radians(30)
    nx, ny, lar = 4.2, 13.0, 1.35
    px, py = nx + lar * math.sin(a), ny + lar * math.cos(a)
    s.l(nx, ny, px, py, INK, .07)
    s.p(c.Polygon([(px + .32 * math.sin(a), py + .32 * math.cos(a)), (px + .15 * math.cos(a), py - .15 * math.sin(a)), (px - .15 * math.cos(a), py + .15 * math.sin(a))]), INK)
    s.t(px + .75, py - .1, "N", .5)
    s.o.append(f'<path d="M11.1 {-4.4}V{-3.2}M10.85 {-3.5}L11.1 {-3.2}L11.35 {-3.5}" fill="none" stroke="{AMBAR}" stroke-width=".08"/>')
    s.t(11.1, 2.7, "Inclinados 10°, miran\n30° al oriente del sur", .32, AMBAR, 600, a="middle")
    s.p(c.LOTE, "none", MUTE, .04)
    s.t(7.5, -.55, "Calle Zacatepec", .36, MUTE, 500)
    k = 1000 / 75
    return s.svg("Azotea", -.4, -.9, 15.9, 20.2).replace("<svg ", f'<svg style="width:{16.3*k:.1f}mm;height:{21.1*k:.1f}mm" ', 1)


# ---------------------------------------------------------------- diagramas (milímetros, y hacia abajo)
class Dg:
    def __init__(self, w, h):
        self.w, self.h, self.o = w, h, []

    def r(self, x, y, w, h, fill="#fff", st=INK, sw=.5, dash="", rx=1):
        self.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{st}" stroke-width="{sw}"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")

    def l(self, *p, col=INK, sw=.6, dash=""):
        pts = " ".join(f"{p[i]},{p[i+1]}" for i in range(0, len(p), 2))
        self.o.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{sw}"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")

    def t(self, x, y, s, size=3.2, col=INK, w=500, a="start"):
        for i, ln in enumerate(s.split("\n")):
            self.o.append(f'<text x="{x}" y="{y + i*size*1.28:.2f}" font-size="{size}" fill="{col}" font-weight="{w}" text-anchor="{a}">{ln}</text>')

    def p(self, x, y, col=INK):
        self.o.append(f'<circle cx="{x}" cy="{y}" r=".9" fill="{col}"/>')

    def itm(self, x, y, txt, v=False, col=INK, lado=1):
        """Interruptor sobre una línea horizontal (o vertical) centrado en x, y."""
        if v:
            self.o.append(f'<rect x="{x-2}" y="{y-4}" width="4" height="8" fill="#fff"/><path d="M{x} {y-4}A3.2 4 0 0 1 {x} {y+4}" fill="none" stroke="{col}" stroke-width=".7"/>')
            self.p(x, y - 4, col), self.p(x, y + 4, col)
            self.t(x + 5 * lado, y + 1.1, txt, 2.9, col, 600, "start" if lado > 0 else "end")
        else:
            self.o.append(f'<rect x="{x-4}" y="{y-2}" width="8" height="4" fill="#fff"/><path d="M{x-4} {y}A4 3.2 0 0 1 {x+4} {y}" fill="none" stroke="{col}" stroke-width=".7"/>')
            self.p(x - 4, y, col), self.p(x + 4, y, col)
            self.t(x, y - 4.6, txt, 2.9, col, 600, "middle")

    def tierra(self, x, y):
        self.l(x, y, x, y + 4, col=VERDE)
        for i, w in enumerate((4, 2.6, 1.2)):
            self.l(x - w, y + 4 + i * 1.4, x + w, y + 4 + i * 1.4, col=VERDE)

    def svg(self):
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" style="width:{self.w}mm;height:{self.h}mm" font-family="Inter, Arial, sans-serif">{"".join(self.o)}</svg>'


def unifilar(e):
    d = Dg(290, 330)
    # paneles
    for j, y in enumerate((14, 40)):
        for i in range(6):
            d.r(6 + i * 11, y, 9.5, 14, "#2c4a63", "#fff", .3, rx=.5)
        d.t(6, y - 3, f"Cadena {j+1}: 6 paneles de {PV_W} W en serie", 3.1, w=600)
        d.l(71, y + 7, 160, y + 7, col=OXIDO)
        d.itm(132, y + 7, "Desconectador CD 2P, 32 A, 600 V", col=OXIDO)
        d.t(104, y + 12.5, "Cable FV 6 mm² (10 AWG)", 2.8, OXIDO)
        d.p(88, y + 7, OXIDO), d.l(88, y + 7, 88, y + 11, col=OXIDO)
        d.r(80, y + 11, 16, 6, "#fff", OXIDO), d.t(88, y + 15.1, "DPS CD", 2.9, OXIDO, 600, "middle"), d.tierra(88, y + 17)
    # inversor
    d.r(160, 10, 62, 104, "#fbf3ef", OXIDO, .9)
    d.t(191, 58, "Inversor híbrido\n8 kW, 48 V\n120/240 V", 4.6, INK, 700, "middle")
    d.t(191, 78, "Respaldo a toda la casa.\nSe aísla de la red cuando\nCFE falla.", 3, MUTE, 500, "middle")
    for y, t in ((21, "FV 1"), (47, "FV 2"), (92, "RED")):
        d.t(163, y + 1.1, t, 3, OXIDO if y < 60 else INK, 700)
    d.t(219, 93.1, "CARGA", 3, INK, 700, "end"), d.t(219, 31.1, "BATERÍA", 3, OXIDO, 700, "end")
    # baterías
    d.l(222, 30, 246, 30, col=OXIDO, sw=1.1)
    d.l(246, 30, 246, 51, col=OXIDO, sw=1.1)
    d.itm(233, 30, "250 A CD", col=OXIDO)
    d.t(224, 37, "4/0 AWG", 2.8, OXIDO), d.t(224, 41, "hasta 2 m", 2.8, OXIDO)
    for i, y in enumerate((44, 66)):
        d.r(252, y, 34, 16, "#fff", OXIDO), d.t(269, y + 6.6, f"Batería {i+1}", 3.2, INK, 700, "middle"), d.t(269, y + 11.6, "LiFePO4 5.12 kWh", 2.8, INK, 500, "middle")
        d.l(246, y + 8, 252, y + 8, col=OXIDO, sw=1.1)
    d.l(246, 51, 246, 74, col=OXIDO, sw=1.1)
    d.t(252, 88, "Fusible y desconexión\npropios en cada batería", 2.8, MUTE)
    # acometida y tablero general
    d.t(2, 116, "CFE", 3.4, w=700), d.t(2, 121, "2 fases, 3 hilos\n120/240 V\no 127/220 V", 2.9, MUTE)
    d.l(14, 134, 14, 158), d.o.append(f'<circle cx="14" cy="146" r="6" fill="#fff" stroke="{INK}" stroke-width=".7"/>'), d.t(14, 147.3, "kWh", 3, w=700, a="middle")
    d.t(16.5, 158, "Medidor\nde dos\nsentidos", 2.9, MUTE)
    d.l(14, 152, 14, 180, 44, 180), d.t(3.5, 186, "3 × 2 AWG", 2.8, MUTE)
    d.r(34, 118, 62, 112, "none", INK, .5, "3 2"), d.t(37, 124, "TG, tablero general", 3.4, w=700)
    d.itm(48, 180, "Principal 2P-100 A"), d.l(52, 180, 70, 180)
    d.l(70, 134, 70, 222, sw=1.6)
    ys = {"inv": 138, "byp": 154, "ev": 194, "ind": 208}
    d.l(70, 138, 126, 138, 126, 92, 160, 92), d.itm(84, 138, "2P-50 A"), d.t(128, 118, "3 × 6 AWG\n+ tierra 10", 2.8, MUTE)
    d.l(70, 154, 150, 154), d.itm(84, 154, "2P-50 A"), d.t(100, 152.5, "Derivación de servicio, 6 AWG", 2.8, MUTE)
    for (k, nom, itm, cal, _), y in zip(RESERVA, (194, 210)):
        d.l(70, y, 102, y, dash="2 1.4"), d.itm(84, y, itm), d.t(104, y - .5, f"{k}  {nom}\nReserva, {cal}", 3, w=600)
    d.p(70, 222), d.l(70, 222, 78, 222), d.r(78, 218, 14, 8), d.t(85, 223.2, "DPS", 2.9, w=600, a="middle")
    d.l(58, 180, 58, 236, col=VERDE), d.p(58, 180, VERDE), d.tierra(58, 236)
    d.t(64, 240, "Electrodo. Única unión neutro-tierra de la casa", 2.9, VERDE, 600)
    # carga, conmutador y TR
    d.l(222, 92, 236, 92, 236, 140, 168, 140), d.itm(236, 112, "2P-50 A", True)
    d.t(241, 121, "3 × 6 AWG\n+ tierra 10", 2.8, MUTE)
    d.r(150, 133, 18, 28), d.t(159, 145, "1-0-2", 3.4, w=700, a="middle"), d.t(159, 150, "63 A", 2.8, w=500, a="middle")
    d.t(171, 152, "Conmutador manual: 1 inversor, 2 red directa.\nCon enclavamiento, nunca ambas.", 2.8, MUTE)
    d.l(159, 161, 159, 256), d.t(162, 172, "3 × 6 AWG", 2.8, MUTE)
    d.r(6, 248, 280, 78, "none", INK, .5, "3 2"), d.t(9, 254, "TR, tablero respaldado, 30 espacios, 2P-50 A", 3.4, w=700)
    d.itm(159, 262, "2P-50 A", True), d.l(159, 266, 159, 272), d.l(12, 272, 280, 272, sw=1.6)
    kk = [f for f in FILAS if f["k"][0] != "M"]
    for i, f in enumerate(kk):
        x = 16 + i * 13.6
        d.l(x, 272, x, 302), d.itm(x, 282, "", True), d.t(x, 306, f["k"], 3.4, w=700, a="middle"), d.t(x, 310, f"{f['amp']} A", 2.7, MUTE, 500, "middle")
        if f["ctl"] == "Se corta" or f["ctl"] == "Por nivel":
            d.r(x - 3, 291, 6, 6, "#fff", AZUL, .7), d.t(x, 295.2, "K", 3, AZUL, 700, "middle")
    x = 16 + len(kk) * 13.6
    d.l(x + 4, 272, x + 4, 306), d.itm(x + 4, 282, "", True), d.t(x + 4, 310, "2P-40 A", 2.7, MUTE, 500, "middle"), d.t(x + 4, 314, "a TM", 3.2, w=700, a="middle")
    d.t(9, 321, "K = contactor que el control abre para cuidar la batería. Cada circuito conserva su interruptor; el control nunca lo sustituye.", 2.9, AZUL, 600)
    return d.svg()


def red():
    d = Dg(566, 178)
    def caja(x, y, w, h, tit, txt, col=AZUL, fill="#f3f8fc"):
        d.r(x, y, w, h, fill, col, .7, rx=2), d.t(x + 4, y + 7, tit, 4.3, INK, 700), d.t(x + 4, y + 13, txt, 3.75, INK, 500)
    # centro
    d.r(196, 6, 174, 66, "#fff", INK, .6, "3 2"), d.t(200, 12.5, "GC, gabinete de control en despensa, con UPS propia", 3.4, w=700)
    caja(202, 18, 78, 46, "Raspberry Pi 5, 8 GB", "Home Assistant y ESPHome\nHistórico en SSD, no en microSD\nReglas, tablero en el celular\ny avisos. Todo se guarda en casa.")
    caja(288, 18, 76, 46, "Router y switch PoE", "Red separada para los módulos,\nsin acceso libre a internet.\nAcceso de fuera solo por VPN.\nCoordinador Zigbee para sensores\nde pila.")
    d.l(280, 40, 288, 40, col=AZUL, sw=1)
    # energía, por cable
    caja(4, 6, 150, 34, "ESP32-S3 de energía (1), en gabinete de energía", "Lee el inversor y las baterías por RS485 Modbus. Avisa producción,\ncarga de batería, red y fallas. Arranca en modo solo lectura.\nConectado por cable de red, no depende del Wi-Fi.")
    caja(4, 46, 150, 26, "ESP32 de medición (2), en TR y TM", "Pinzas de corriente por circuito y mando de los contactores K.")
    d.l(154, 23, 196, 23, col=INK, sw=1), d.l(154, 59, 196, 59, col=AZUL, sw=.8, dash="3 2")
    d.t(175, 20.5, "Cat 6", 3, INK, 600, "middle"), d.t(175, 56.5, "Wi-Fi", 3, AZUL, 600, "middle")
    # puntos de acceso
    caja(412, 6, 150, 66, "Puntos de acceso Wi-Fi (4), con cable Cat 6", "Vestíbulo, sala familiar, estudio y gimnasio.\n\nLos contenedores y la lámina son una caja de metal que\nbloquea el Wi-Fi: por eso estudio y gimnasio llevan su propio\npunto de acceso, conectado por cable.\n\nEl cable alimenta el equipo (PoE), así que siguen\nencendidos cuando se va la luz.")
    d.l(370, 40, 412, 40, col=INK, sw=1), d.t(391, 37.5, "Cat 6", 3, INK, 600, "middle")
    # nodos
    d.l(283, 72, 283, 86, col=AZUL, sw=.8, dash="3 2"), d.l(58, 86, 508, 86, col=AZUL, sw=.8, dash="3 2")
    nr, nd = sum(g[3] == "R" for g in LUCES.values()), sum(g[3] == "D" for g in LUCES.values())
    nb = sum(len(g[5]) for g in LUCES.values())
    cajas = [(f"Luces ({nr + nd})", f"{nr} relevadores con medición\ny {nd} atenuadores, detrás de\ncada apagador. Llevan neutro.\nEl apagador de pared sigue\nfuncionando sin red.", "Wi-Fi"),
             (f"Botones ({nb})", "De pila, sin cable. Dan el\nsegundo mando en escalera,\npasillo, camas, vestíbulo\ny paso techado.", "Zigbee"),
             ("Agua (1 ESP32)", "Nivel de tinaco y cisterna,\nbomba, fuente y riego.\nFlotador eléctrico en serie:\nla bomba para aunque el\nmódulo falle.", "Wi-Fi"),
             ("Portón (1 ESP32)", "Contacto seco al motor y\nsensor de cerrado. Conserva\nfotocelda, control y\ndesbloqueo manual.", "Wi-Fi"),
             (f"Sensores ({len(PRES) + len(FUGA) + len(PUERTA)})", f"{len(PRES)} de presencia y clima con\nESP32, {len(FUGA)} de fuga de agua y\n{len(PUERTA)} de puerta, de pila.", "Wi-Fi y Zigbee")]
    for i, (t, x, red_) in enumerate(cajas):
        X = 4 + i * 113
        d.l(X + 54, 86, X + 54, 98, col=AZUL, sw=.8, dash="3 2"), d.t(X + 57, 94, red_, 3, AZUL, 600)
        caja(X, 98, 107, 40, t, x)
    caja(4, 146, 558, 26, f"Seguridad, aparte de la red: {len(HUMO)} detectores de humo interconectados", "Interruptores, falla a tierra, falla de arco, supresores, paro de baterías, flotador de bomba y detectores de humo actúan solos. Ninguno espera una orden de la Raspberry Pi o de un ESP32.", OXIDO, "#fdf5f2")
    return d.svg()


def gabinete():
    """Alzado del gabinete de energía, escala 1:20."""
    d = Dg(128, 112)
    ox, oy, k = 14, 100, 50              # 1 m = 50 mm
    R = lambda x, z, w, h, **q: d.r(ox + x * k, oy - (z + h) * k, w * k, h * k, **q)
    R(0, 0, 2.0, 1.90, fill="#faf9f6", st=MUTE, sw=.5)
    R(.50, .55, .42, .67, fill="#fbf3ef", st=OXIDO, sw=.8), d.t(ox + 35.5, oy - 45, "Inversor", 3.3, w=700, a="middle"), d.t(ox + 35.5, oy - 40, "420 × 670", 2.8, MUTE, 500, "middle")
    R(1.46, .12, .46, .24, st=OXIDO), R(1.46, .40, .46, .24, st=OXIDO), d.t(ox + 84.5, oy - 11, "Batería 1", 3, w=600, a="middle"), d.t(ox + 84.5, oy - 25, "Batería 2", 3, w=600, a="middle")
    R(1.46, .68, .46, .52, st=MUTE, dash="1.5 1.2"), d.t(ox + 84.5, oy - 48, "Lugar para\n2 más", 3, MUTE, 500, "middle")
    R(1.46, 1.36, .20, .34), R(1.72, 1.36, .20, .34), d.t(ox + 78, oy - 78, "CD", 3, w=600, a="middle"), d.t(ox + 91, oy - 78, "CA", 3, w=600, a="middle")
    R(.04, 1.36, .30, .34, st=AZUL), d.t(ox + 9.5, oy - 78, "ESP32", 3, AZUL, 700, "middle"), d.t(ox + 9.5, oy - 74, "RS485", 2.7, AZUL, 500, "middle")
    d.l(ox, oy + 4, ox + 100, oy + 4, col=MUTE, sw=.3), d.t(ox + 50, oy + 9, "2.00 m", 3, MUTE, 500, "middle")
    d.t(ox - 3, oy - 46, "1.90", 3, MUTE, 500, "end")
    d.t(ox + 14, oy - 57, "50 cm", 2.7, MUTE, 500, "middle"), d.t(ox + 59.5, oy - 57, "50 cm", 2.7, MUTE, 500, "middle")
    return d.svg()


# ---------------------------------------------------------------- láminas
def tabla(cab, filas, cls=""):
    return f'<table class="{cls}"><thead><tr>' + "".join(f"<th>{x}</th>" for x in cab) + "</tr></thead><tbody>" + "".join("<tr" + (' class="tot"' if f[0] == "*" else "") + ">" + "".join(f"<td>{x}</td>" for x in (f[1:] if f[0] == "*" else f)) + "</tr>" for f in filas) + "</tbody></table>"


def simb(f, *a):
    s = Pl()
    f(s, 0, 0, *a)
    return f'<svg viewBox="-.36 -.36 .72 .72" class="sb">{"".join(s.o)}</svg>'


def leyenda(items):
    return '<div class="ley">' + "".join(f"<div>{i}<span>{t}</span></div>" for i, t in items) + "</div>"


def lamina(clave, tit, cuerpo):
    return (f'<section id="{clave}"><header><div><h1>{tit}</h1><p>Casa nueva, Lote 8, Manzana 147, Fraccionamiento México, Morelia, Mich. · Anteproyecto N-1 · A2 · No válido para construcción</p></div>'
            f'<b class="cl">{clave}</b></header>{cuerpo}</section>')


CSS = """
@page{size:594mm 420mm;margin:0}*{box-sizing:border-box;margin:0}
body{font:4mm/1.42 Inter,Arial,sans-serif;color:#1d2226;-webkit-print-color-adjust:exact}
section{width:594mm;height:420mm;padding:13mm 14mm 10mm;page-break-after:always;overflow:hidden;position:relative}
section:last-child{page-break-after:auto}
header{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:6mm}
h1{font-size:9mm;line-height:1.1;letter-spacing:-.02em}header p{color:#6d757c;font-size:3.5mm;margin-top:1.5mm}
.cl{font-size:9mm;line-height:1.1}
h2{font-size:1.3em;margin:0 0 2mm}h2:not(:first-child){margin-top:6mm}
svg{display:block}.pl{display:grid;grid-template-columns:205.4mm 190mm 1fr;gap:5mm 9mm}
.pl h2{margin-top:2mm}.abajo{grid-column:1/3;display:flex;gap:9mm}
ul{padding-left:4.5mm}li{margin-bottom:1.3mm}p+p{margin-top:1.6mm}
table{border-collapse:collapse;width:100%;font-size:.93em;line-height:1.3}th{text-align:left;font-weight:600;color:#6d757c;border-bottom:.4mm solid #1d2226;padding:1mm 1.5mm 1mm 0;vertical-align:bottom}
td{border-bottom:.15mm solid #cfd4d7;padding:1.05mm 1.5mm 1.05mm 0;vertical-align:top;font-variant-numeric:tabular-nums}.tot td{font-weight:700;border-bottom:.4mm solid #1d2226}
.ley div{display:flex;align-items:center;gap:2.5mm;margin-bottom:1.1mm}.sb{width:8mm;height:8mm;flex:none}
#IE-1,#IE-2,#IE-4{font-size:3.8mm}#IE-3{font-size:4.4mm}#IE-5,#IE-6{font-size:4.8mm}
.cols{display:grid;gap:10mm}.num td:nth-child(n+2){text-align:right}.num th:nth-child(n+2){text-align:right}
"""


def paginas(filas, e, dm):
    niv = {"PB": "Planta baja, ±0.00", "PA": "Planta alta, +3.24", "MN": "Medio nivel, +2.16"}
    plano = lambda f, lat, pie: (f'<div class="pl"><div>{f("PB")}<h2>{niv["PB"]}</h2></div><div>{f("PA")}<h2>{niv["PA"]}</h2></div><div>{lat}</div>'
                                 f'<div class="abajo"><div>{f("MN")}<h2>{niv["MN"]}</h2></div><div style="flex:1">{pie}</div></div></div>')
    nl = sum(len(g[6]) for g in LUCES.values())
    nb = sum(len(g[5]) for g in LUCES.values())
    ley1 = leyenda([(simb(s_luz), "Luminaria LED en plafón"), (simb(s_luz, "c"), "Luminaria colgante"), (simb(s_luz, "m"), "Luminaria de muro"), (simb(s_luz, "j"), "Luminaria de jardín"),
                    (simb(s_apag, "R"), "Apagador con módulo de relevador"), (simb(s_apag, "D"), "Apagador con módulo atenuador"), (simb(s_boton), "Botón inalámbrico de pila"),
                    (simb(s_pres), "Presencia, temperatura y humedad (ESP32)"), (simb(s_puerta), "Sensor de puerta, de pila"), (simb(s_fuga), "Sensor de fuga de agua, de pila"),
                    (simb(s_ap), "Punto de acceso Wi-Fi"), (simb(s_humo), "Detector de humo interconectado")])
    zonas = tabla(["", "Zona", "Cto.", "Luces", "Módulo"], [(f"<b>{k}</b>", g[1], g[2], len(g[6]), "Relevador" if g[3] == "R" else "Atenuador") for k, g in LUCES.items()])
    l1 = lamina("IE-1", "Alumbrado y control inalámbrico", plano(alumbrado, f"<h2>Simbología</h2>{ley1}<h2>Cómo se lee</h2><p>La letra une cada apagador con sus luces. La línea punteada es el tramo de cable del apagador a sus luces. Los botones de pila no llevan cable.</p><p>GC es el gabinete de control. Escala 1:75.</p>",
        f'<h2>Zonas de luz: {len(LUCES)} zonas, {nl} luminarias, {nb} botones</h2><div style="columns:2;column-gap:8mm" class="z">{zonas}</div>'))
    ley2 = leyenda([(simb(s_cont, "n"), "Contacto doble con tierra"), (simb(s_cont, "f"), "Contacto con falla a tierra"), (simb(s_cont, "e"), "Salida de equipo"),
                    ('<svg viewBox="-.36 -.36 .72 .72" class="sb"><rect x="-.15" y="-.15" width=".3" height=".3" fill="#fff" stroke="#1d2226" stroke-width=".03" stroke-dasharray=".06 .04"/></svg>', "Reserva a 240 V, solo tubería"),
                    ('<svg viewBox="-.36 -.36 .72 .72" class="sb"><rect x="-.3" y="-.15" width=".6" height=".3" fill="#fff" stroke="#1d2226" stroke-width=".04"/><path d="M-.3 .15H.3V-.15Z"/></svg>', "Tablero"),
                    ('<svg viewBox="-.36 -.36 .72 .72" class="sb"><path d="M-.34 0H.34" stroke="#1d2226" stroke-width=".07" stroke-dasharray=".25 .1"/></svg>', "Alimentador entre tableros")])
    nc = sum(len(f[3]) for f in FUERZA.values())
    l2 = lamina("IE-2", "Contactos, fuerza y tableros", plano(contactos, f"<h2>Simbología</h2>{ley2}<h2>Cómo se lee</h2><p>El número junto a cada salida es su circuito en el cuadro de cargas de IE-4. M2 a M6 salen del tablero TM, en el gimnasio.</p><p>Escala 1:75.</p>",
        f"""<h2>Criterios</h2><ul>
<li><b>{nc} salidas en {len(FUERZA)} circuitos.</b> Cocina, baños, lavado, bomba, refrigerador, microondas y caminadora van separados.</li>
<li><b>Tableros en la entrada.</b> TG recibe a CFE y TR alimenta la casa desde el inversor. Quedan junto al medidor y con paso libre al frente.</li>
<li><b>Estructura y contenedores a tierra.</b> Marcos de acero, lámina, contenedores y soportes de paneles se unen al mismo sistema de tierra. El medio nivel lleva su propio electrodo, unido al de la casa.</li>
<li><b>Canalización antes que lámina.</b> Con muros de lámina y losacero, las cajas y pasos se marcan antes de cerrar. Todo paso por metal lleva protector.</li>
<li><b>Neutro en todas las cajas de apagador</b> y cajas de 65 mm o más de fondo, para que quepan los módulos.</li>
<li><b>Bomba en lugar provisional.</b> El anteproyecto N-1 todavía no ubica cisterna ni calentador.</li></ul>"""))
    l3 = lamina("IE-3", "Paneles solares y gabinete de energía", f"""<div class="cols" style="grid-template-columns:auto 140mm 1fr"><div>{azotea()}<h2 style="margin-top:2mm">Azotea, escala 1:75</h2></div>
<div><h2>Gabinete de energía, alzado</h2>{gabinete()}<p>Escala 1:20. En el paso techado, contra la casa. La ventana del pasillo empieza a 1.98 m de este piso, así que el gabinete queda debajo.</p>
<h2>Por qué ahí</h2><ul><li>Afuera de los cuartos, a la sombra y con aire.</li><li>La bajada desde los paneles es corta y directa.</li><li>Hay 1.45 m libres al frente para trabajar.</li><li>Lejos de los autos, que podrían golpear las baterías en la cochera.</li></ul>
<h2>Por cuidar</h2><ul><li>Frente de rejilla, no cerrado: el inversor necesita 50 cm libres a cada lado, arriba y abajo.</li><li>Fondo y piso incombustibles. El ESP32 del gabinete mide la temperatura y avisa si sube.</li><li>Conviene que el vidrio de la ventana de arriba sea fijo.</li></ul></div>
<div><h2>Arreglo solar</h2>{tabla(["", ""], [("Paneles", f"{PV_N} de {PV_W} W, {e['kwp']:.1f} kW"), ("Cadenas", "2 de 6 en serie, una por entrada del inversor"), ("Orientación", "30° del sur hacia el oriente"), ("Inclinación", "10°, con caída hacia Zacatepec"), ("Voltaje en frío", f"{e['voc']:.0f} V, límite del inversor 500 V"), ("Voltaje en calor", f"{e['vmp']:.0f} V, mínimo del inversor 150 V"), ("Peso aproximado", "12 paneles con soportes, 430 kg")])}
<h2>Generación y consumo por día</h2>{tabla(["", "kWh"], [("Generación promedio", f"{e['gen']:.0f}"), ("Generación en día muy nublado", f"{e['nublado']:.0f}"), ("Consumo normal de la casa", f"{e['dia']:.1f}"), ("Consumo solo con lo esencial", f"{e['esencial']:.1f}"), ("Batería utilizable", f"{e['util']:.1f}")], "num")}
<h2>Qué significa</h2><ul><li>En un día promedio sobra más de la mitad de lo generado. Alcanza para sumar un auto eléctrico o la parrilla de inducción.</li><li>Un día muy nublado casi cubre el consumo normal.</li><li>Sin sol ni CFE, la batería llena da unas {e['util']/e['dia']*24:.0f} horas de uso normal o {e['util']/e['esencial']:.1f} días con lo esencial.</li></ul>
<h2>Norte</h2><p>Se usó el norte del levantamiento topográfico. La lámina A-1 de la casa actual lo marca casi al revés. Hay que confirmarlo con brújula en el terreno antes de fijar los soportes.</p></div></div>""")
    rows = []
    for tab, g in (("TR", [f for f in filas if f["k"][0] != "M"]), ("TM", [f for f in filas if f["k"][0] == "M"])):
        for f in g:
            A, B = (f["va"], "") if f["fase"] == "A" else ("", f["va"])
            rows.append((f"<b>{f['k']}</b>", f["nom"], f["n"], A, B, f"{f['amp']} A", f"{f['cal']} AWG", f"{f['e']:.1f} %", {"FT": "Falla a tierra", "FA": "Falla de arco", "ITM": "Normal"}[f["prot"]], f["ctl"]))
        rows.append(("*", tab, "Suma conectada", sum(f["n"] for f in g), sum(f["va"] for f in g if f["fase"] == "A"), sum(f["va"] for f in g if f["fase"] == "B"), "", "", "", "", ""))
    l4 = lamina("IE-4", "Diagrama unifilar y cuadro de cargas", f"""<div class="cols" style="grid-template-columns:290mm 1fr"><div>{unifilar(e)}</div><div><h2>Cuadro de cargas, en VA por fase</h2>
{tabla(["Cto.", "Servicio", "Sal.", "Fase A", "Fase B", "Interr.", "Cable", "Caída", "Protección", "Control"], rows)}
<h2>Demanda calculada</h2><p>{dm['area']:.0f} m² sin cochera × 33 VA, más cocina y lavado, da {dm['gen']:,.0f} VA. Con factores de demanda y equipos fijos quedan <b>{dm['total']/1000:.1f} kVA, {dm['total']/240:.0f} A a 240 V</b>. Con las dos reservas a plena carga llega a {(dm['total']+dm['reserva'])/1000:.1f} kVA y {(dm['total']+dm['reserva'])/240:.0f} A, por encima del principal de 100 A solo si todo coincide: el cargador de auto debe limitar su corriente.</p>
<p>Cobre THHW-LS a 75 °C. Tierra 12 AWG en circuitos de 20 A y 14 AWG en los de 15 A.</p></div></div>""")
    falla = tabla(["Si falla", "Qué sigue funcionando", "Qué se pierde"], [
        ("Internet", "Todo dentro de la casa", "Avisos y control desde fuera"),
        ("Wi-Fi o router", "Apagadores de pared, inversor, bomba con flotador", "Celular, reglas y botones de pila"),
        ("Raspberry Pi", "Apagadores de pared, inversor, flotador, portón con su control", "Reglas, botones, histórico, corte de cargas"),
        ("Un módulo", "Las demás zonas", "Esa zona, hasta cambiarlo o puentearlo"),
        ("CFE", "Toda la casa, con paneles y batería", "Nada mientras haya batería"),
        ("Inversor", "Toda la casa, pasando el conmutador a red", "Solar y respaldo")])
    reglas = tabla(["Batería", "Qué hace el control"], [("Más de 60 %", "Todo libre. Con sol sobrante, avisa que es buen momento para lavar."), ("60 a 40 %, sin CFE", "Apaga la fuente y las luces de jardín."), ("40 a 25 %, sin CFE", "Abre lavavajillas, lavadora y caminadora."), ("Menos de 25 %, sin CFE", "Avisa. Deja refrigerador, red, luces y bomba. El inversor corta solo en 10 %.")])
    l5 = lamina("IE-5", "Red de control con ESP32 y Raspberry Pi", f"""{red()}<div class="cols" style="grid-template-columns:1fr 1fr 1fr;margin-top:8mm"><div><h2>Si algo falla</h2>{falla}</div><div><h2>Cuidado de la batería</h2>{reglas}
<h2>Qué es inalámbrico y qué no</h2><p>Se vuelven inalámbricos los mandos, los sensores y el monitoreo. La energía llega por cable a cada luz y contacto, y los puntos de acceso y el inversor también van cableados.</p></div>
<div><h2>Reglas de armado</h2><ul><li><b>A 127 V, solo módulos comerciales</b> con relevador ESP32 y certificado vigente. Las tarjetas ESP32 sueltas se quedan en 5, 12 o 24 V.</li><li><b>Máximo 8 A por módulo de luz.</b> Arriba de eso, el módulo manda un contactor.</li><li><b>El módulo se protege con 10 A</b> o según su manual; el interruptor de 15 A del circuito no basta por sí solo.</li><li><b>El inversor inicia en solo lectura.</b> Escribir ajustes por Modbus se habilita hasta que el instalador lo valide.</li><li><b>Programas y claves con respaldo</b> fuera de la Raspberry Pi, y actualización de los ESP32 por la red local.</li></ul></div></div>""")
    nr, nd = sum(g[3] == "R" for g in LUCES.values()), sum(g[3] == "D" for g in LUCES.values())
    contactores = sum(f["ctl"] in ("Se corta", "Por nivel") for f in filas)
    mat = tabla(["Equipo", "Cant."], [
        ("Panel de 550 W, 2.28 × 1.13 m", PV_N), ("Inversor híbrido 8 kW, 120/240 V, batería de 48 V", 1), ("Batería LiFePO4 51.2 V, 100 Ah, con BMS", BAT_N),
        ("Desconectador CD 2P 32 A 600 V", 2), ("Protección de batería 250 A CD", 1), ("Supresor de picos, CD y CA", "2 y 1"),
        ("Tablero TG, principal 2P-100 A", 1), ("Tablero TR, 30 espacios", 1), ("Tablero TM, 12 espacios", 1), ("Conmutador manual 1-0-2, 63 A", 1), ("Contactor 25 A", contactores)], "num")
    mat2 = tabla(["Equipo", "Cant."], [
        ("Raspberry Pi 5 de 8 GB con SSD y fuente", 1), ("UPS para gabinete de control", 1), ("Router, switch PoE y coordinador Zigbee", "1 de cada uno"), ("Punto de acceso Wi-Fi PoE", len(AP)),
        ("Módulo relevador ESP32 con medición", nr), ("Módulo atenuador", nd), ("ESP32-S3 con RS485 y Ethernet", 1), ("ESP32 de medición con pinzas", 2), ("ESP32 para agua y portón", 2),
        ("ESP32 de presencia y clima", len(PRES)), ("Botón de pila", nb), ("Sensor de fuga", len(FUGA)), ("Sensor de puerta", len(PUERTA)), ("Detector de humo interconectado", len(HUMO)), ("Luminaria LED", nl), ("Contacto o salida", nc)], "num")
    cons = tabla(["Uso", "Normal", "Esencial"], [(n, f"{a/1000:.1f}", f"{b/1000:.1f}") for n, a, b in CONSUMO] + [("*", "Total, kWh por día", f"{e['dia']:.1f}", f"{e['esencial']:.1f}")], "num")
    l6 = lamina("IE-6", "Cálculo, equipos y pendientes", f"""<div class="cols" style="grid-template-columns:1fr 1fr 1fr 1.15fr"><div><h2>Consumo estimado</h2>{cons}
<h2>De dónde sale la generación</h2><p>1,813 kWh al año por kW instalado en Morelia, dato del Global Solar Atlas publicado por OPS México. Se redujo 10 % por orientación, polvo y sombras. El día muy nublado supone 2 horas de sol pleno y 25 % de pérdidas.</p><p>{e['kwp']:.1f} kW × {PVOUT:.2f} × 0.90 = {e['gen']:.1f} kWh por día.</p>
<h2>Supuestos</h2><ul><li>Estufa, secadora y calentador de agua a gas.</li><li>Sin aire acondicionado.</li><li>Sin auto eléctrico todavía.</li></ul></div>
<div><h2>Energía</h2>{mat}<h2>Referencia de equipo</h2><p>Los límites del inversor son los publicados para el Deye SUN-8K-SG01LP1-US: 500 V en CD, 150 a 425 V de trabajo, 190 A de batería y 50 A de paso desde la red. La marca no está decidida; otro equipo obliga a recalcular.</p></div>
<div><h2>Control y salidas</h2>{mat2}</div>
<div><h2>Por definir con Andres</h2><ul><li>Si la casa elegida es esta o la actual ampliada.</li><li>Gas o inducción, y si habrá auto eléctrico o aire acondicionado.</li><li>Lugar de cisterna, bomba y calentador.</li></ul>
<h2>Por confirmar con CFE</h2><ul><li>Si la calle entrega 120/240 V o 127/220 V. El inversor debe aceptar el que haya.</li><li>Contrato de interconexión y medidor bidireccional. Declarar las baterías desde la solicitud: en 2026 hubo reglas nuevas de almacenamiento.</li></ul>
<h2>Por confirmar con el ingeniero electricista</h2><ul><li>Memoria, calibres, cortocircuito y coordinación conforme a la NOM-001-SEDE-2012. Aquí se siguió su método general de cálculo, sin cotejar artículo por artículo.</li><li>Unión neutro-tierra del inversor en modo aislado, para que no quede duplicada con la de TG.</li><li>Altitud: el inversor de referencia se especifica hasta 2,000 m y Morelia anda cerca. Confirmar la del terreno y la reducción de potencia.</li><li>Paro rápido de paneles y rutas de acceso en azotea.</li><li>Certificación vigente en México de cada módulo e inversor.</li></ul>
<h2>Por confirmar con el ingeniero estructural</h2><ul><li>Paneles y viento sobre la losacero de azotea.</li><li>Pasos de tubería en trabes y contenedores.</li></ul></div></div>""")
    return [l1, l2, l3, l4, l5, l6]


if __name__ == "__main__":
    FILAS, E, DM = cuadro(), energia(), demanda()
    comprobar(FILAS, E)
    os.makedirs(OUT, exist_ok=True)
    html = os.path.join(tempfile.mkdtemp(), "planos-electricos.html")
    with open(html, "w", encoding="utf-8") as fh:
        fh.write('<!doctype html><html lang="es"><meta charset="utf-8"><title>Instalación eléctrica, casa nueva Lote 8</title><style>' + CSS + "</style><body>" + "".join(paginas(FILAS, E, DM)) + "</body></html>")
    nav = os.environ.get("CHROME") or next((p for p in ("/opt/pw-browsers/chromium", *map(shutil.which, ("chromium", "google-chrome", "chrome"))) if p and os.path.exists(p)), None)
    if not nav:
        sys.exit("Falta Chromium para el PDF: define CHROME")
    subprocess.run([nav, "--headless", "--no-sandbox", "--no-pdf-header-footer", "--print-to-pdf=" + os.path.join(OUT, "planos-electricos.pdf"), "file://" + html], check=True, stderr=subprocess.DEVNULL)
    for q in (E, DM):
        print({k: round(v, 1) for k, v in q.items()})
    for f in FILAS:
        print(f["k"], f["va"], f["amp"], f["cal"], round(f["L"]), round(f["e"], 1), f["fase"])
