"""
Planos eléctricos con solar, baterías y control inalámbrico para las dos casas del Lote 8.

Cada casa captura una sola vez sus salidas, circuitos y módulos en su archivo de datos:
  electrica_casa_nueva.py   casa nueva N-1
  electrica_casa_actual.py  casa actual con la ampliación P-1
De ahí salen aquí las plantas, el cuadro de cargas, los conteos y los cálculos.

Uso: python blender/instalacion_electrica.py [nueva|actual]   (sin argumento, las dos)
     Requiere shapely y Chromium; CHROME=/ruta/al/navegador si no está en la ruta por defecto.
"""

import math
import os
import shutil
import subprocess
import sys
import tempfile

import casa_nueva as c
import electrica_casa_actual
import electrica_casa_nueva
from shapely.geometry import Point

D = None                                 # datos de la casa que se dibuja
INK, MUTE, AMBAR, AZUL, OXIDO, VERDE = "#1d2226", "#6d757c", "#d98a00", "#1766a8", "#b8452c", "#3d7d3a"
V = 120                                  # tensión de cálculo fase a neutro
ESCALA = 75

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
    for g in D.LUCES.values():
        luz.setdefault(g[2], []).append(g)
    for k in [k for k in D.LUZ if k[0] != "M"] + [k for k in D.FUERZA if k[0] != "M"] + [k for k in D.LUZ if k[0] == "M"] + [k for k in D.FUERZA if k[0] == "M"]:
        if k in luz:
            n = sum(len(g[6]) for g in luz[k])
            va = sum(len(g[6]) * g[7] for g in luz[k])
            nom = D.LUZ[k]
            prot, ctl, pts = "FA", "Módulos", [(g[0], *q) for g in luz[k] for q in g[6]]
        else:
            nom, prot, ctl, pts, va, _ = D.FUERZA[k]
            n = len(pts)
            va = va or 180 * n
        niv, *o = D.TABLERO[k[0] == "M"]
        L = max(abs(x - o[0]) + abs(y - o[1]) + (6 if nv != niv else 3) for nv, x, y in pts)
        amp = 15 if k in luz else 20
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
    area = D.AREA
    gen = area * 33 + 3 * 1500
    d1 = 3000 + (gen - 3000) * .35
    fijos = [("Bomba", 1650), ("Lavavajillas", 1300), ("Microondas", 1500), ("Caminadora", 1800)]
    d2 = sum(v for _, v in fijos) * .75 + 1800 * .25
    return dict(area=area, gen=gen, d1=d1, d2=d2, total=d1 + d2, reserva=32 * 240 + 7200)


def comprobar(filas, e):
    pts = [(g[0], *p) for g in D.LUCES.values() for p in [g[4], *g[6]]] + [b for g in D.LUCES.values() for b in g[5]]
    pts += [p for f in D.FUERZA.values() for p in f[3]] + D.PRES + D.FUGA + D.PUERTA + D.HUMO + D.AP
    fuera = [q for q in pts if not D.libre(q[0], Point(q[1:]))]
    assert not fuera, ("fuera de la casa o dentro de un muro", fuera)
    for f in filas:
        assert f["va"] <= f["amp"] * V * .8 + 1, f
        assert f["e"] <= 3.0, f
    for g in ("M", ""):
        if g and "M1" not in D.LUZ:
            continue
        s = [sum(f["va"] for f in filas if (f["k"][0] == "M") == bool(g) and f["fase"] == q) for q in "AB"]
        assert abs(s[0] - s[1]) / max(s) < .15, s
    assert e["voc"] < 500 and e["vmp"] > 150 and e["kwp"] * 1000 <= 10400
    assert e["gen"] > e["dia"]


# ---------------------------------------------------------------- plantas
class Pl(c.Lam):
    INK, MUTE, AMBAR, AZUL, OXIDO, VERDE = INK, MUTE, AMBAR, AZUL, OXIDO, VERDE

    def __init__(self, nivel=None):
        super().__init__()
        self.n = nivel
        if not nivel:                    # hoja en blanco para la simbología
            return
        D.fondo(self)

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

    def tab(self, x0, y0, x1, y1, nom, lx, ly):
        self.b(x0, y0, x1, y1, "#fff", INK, .035)
        self.o.append(f'<path d="M{x0} {-y0}L{x1} {-y0}L{x1} {-y1}Z" fill="{INK}"/>')
        self.tag(lx, ly, nom, INK, .22)

    def paneles(self, x0, filas, n, cadena, incl=10):
        """Paneles verticales de 2.28 x 1.134 m; cadena(i) da el rótulo de cada uno. Devuelve orilla derecha y fondo."""
        w, prof = 1.134, 2.28 * math.cos(math.radians(incl))
        for j, y in enumerate(filas):
            for i in range(n):
                x = x0 + i * (w + .02)
                self.b(x, y, x + w, y + prof, "#2c4a63", "#fff", .03)
                for q in range(1, 6):
                    self.l(x + .04, y + q * prof / 6, x + w - .04, y + q * prof / 6, "#54748e", .012)
                self.t(x + w / 2, y + prof / 2 - .1, cadena(j * n + i), .28, "#fff", 600)
        return x0 + n * (w + .02), prof

    def norte(self, nx, ny, lar=1.35):
        """Norte del topográfico: 30 grados a la derecha de la vertical del plano."""
        a = math.radians(30)
        px, py = nx + lar * math.sin(a), ny + lar * math.cos(a)
        self.l(nx, ny, px, py, INK, .07)
        self.p(c.Polygon([(px + .32 * math.sin(a), py + .32 * math.cos(a)), (px + .15 * math.cos(a), py - .15 * math.sin(a)), (px - .15 * math.cos(a), py + .15 * math.sin(a))]), INK)
        self.t(px + .75, py - .1, "N", .5)

    def rumbo(self, x, y):
        self.o.append(f'<path d="M{x} {-y}V{-y+1.2:.2f}M{x-.25} {-y+.9:.2f}L{x} {-y+1.2:.2f}L{x+.25} {-y+.9:.2f}" fill="none" stroke="{AMBAR}" stroke-width=".08"/>')
        self.t(x, y - 1.7, "Inclinados 10°, miran\n30° al oriente del sur", .32, AMBAR, 600)

    def lamina_azotea(self):
        k = 1000 / ESCALA
        return self.svg("Azotea", -.4, -.9, 15.9, 20.7).replace("<svg ", f'<svg style="width:{16.3*k:.1f}mm;height:{21.6*k:.1f}mm" ', 1)

    def fin(self, tit):
        x0, y0, x1, y1 = D.VENTANA[self.n]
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


def rotulos(s):
    for x, y, t in D.NOMBRES[s.n]:
        s.tag(x, y, t, "#7d858b", .24)


def alumbrado(n):
    s = Pl(n)
    rotulos(s), D.gabinete_planta(s)
    for k, (niv, zona, cto, mod, ap, bot, lum, w, tipo) in D.LUCES.items():
        if niv == n:
            for p, q in zip([ap] + lum, lum):
                s.curva(p, q)
    for k, (niv, zona, cto, mod, ap, bot, lum, w, tipo) in D.LUCES.items():
        if niv == n:
            for q in lum:
                s_luz(s, *q, tipo), s.tag(q[0] + .23, q[1] + .1, k, AMBAR, .18, "start")
            s_apag(s, *ap, mod), s.tag(ap[0], ap[1] + (-.3 if k in D.ABAJO else .17), k, AZUL)
        for bn, x, y in bot:
            if bn == n:
                s_boton(s, x, y), s.tag(x, y + .17, k, AZUL)
    for lista, f in ((D.PRES, s_pres), (D.FUGA, s_fuga), (D.PUERTA, s_puerta), (D.HUMO, s_humo), (D.AP, s_ap)):
        for bn, x, y in lista:
            if bn == n:
                f(s, x, y)
    return s.fin("Alumbrado y control " + n)


def contactos(n):
    s = Pl(n)
    rotulos(s), D.gabinete_planta(s)
    D.tableros(s)
    for k, (nom, prot, ctl, pts, va, t) in D.FUERZA.items():
        for i, (bn, x, y) in enumerate(pts):
            if bn == n:
                esp = "e" if (k, i) == D.MOTOR else t
                s_cont(s, x, y, esp), s.tag(x, y + .17, k)
    return s.fin("Contactos y fuerza " + n)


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


def unifilar(e, filas):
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
    for (k, nom, itm, cal, _), y in zip(D.RESERVA, (194, 210)):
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
    kk = [f for f in filas if f["k"][0] != "M"]
    paso = 13.6 if len(kk) < 18 else 258 / (len(kk) - 1)
    for i, f in enumerate(kk):
        x = 16 + i * paso
        d.l(x, 272, x, 302), d.itm(x, 282, "", True), d.t(x, 306, f["k"], 3.4, w=700, a="middle"), d.t(x, 310, f"{f['amp']} A", 2.7, MUTE, 500, "middle")
        if f["ctl"] == "Se corta" or f["ctl"] == "Por nivel":
            d.r(x - 3, 291, 6, 6, "#fff", AZUL, .7), d.t(x, 295.2, "K", 3, AZUL, 700, "middle")
    if "M1" in D.LUZ:
        x = 16 + len(kk) * 13.6
        d.l(x + 4, 272, x + 4, 306), d.itm(x + 4, 282, "", True), d.t(x + 4, 310, "2P-40 A", 2.7, MUTE, 500, "middle"), d.t(x + 4, 314, "a TM", 3.2, w=700, a="middle")
    d.t(9, 321, "K = contactor que el control abre para cuidar la batería. Cada circuito conserva su interruptor; el control nunca lo sustituye.", 2.9, AZUL, 600)
    return d.svg()


def red():
    d = Dg(566, 178)
    def caja(x, y, w, h, tit, txt, col=AZUL, fill="#f3f8fc"):
        d.r(x, y, w, h, fill, col, .7, rx=2), d.t(x + 4, y + 7, tit, 4.3, INK, 700), d.t(x + 4, y + 13, txt, 3.75, INK, 500)
    # centro
    d.r(196, 6, 174, 66, "#fff", INK, .6, "3 2"), d.t(200, 12.5, f"GC, gabinete de control en {D.LUGAR_GC}, con UPS propia", 3.4, w=700)
    caja(202, 18, 78, 46, "Raspberry Pi 5, 8 GB", "Home Assistant y ESPHome\nHistórico en SSD, no en microSD\nReglas, tablero en el celular\ny avisos. Todo se guarda en casa.")
    caja(288, 18, 76, 46, "Router y switch PoE", "Red separada para los módulos,\nsin acceso libre a internet.\nAcceso de fuera solo por VPN.\nCoordinador Zigbee para sensores\nde pila.")
    d.l(280, 40, 288, 40, col=AZUL, sw=1)
    # energía, por cable
    caja(4, 6, 150, 34, "ESP32-S3 de energía (1), en gabinete de energía", "Lee el inversor y las baterías por RS485 Modbus. Avisa producción,\ncarga de batería, red y fallas. Arranca en modo solo lectura.\nConectado por cable de red, no depende del Wi-Fi.")
    caja(4, 46, 150, 26, D.MEDICION[1], "Pinzas de corriente por circuito y mando de los contactores K.")
    d.l(154, 23, 196, 23, col=INK, sw=1), d.l(154, 59, 196, 59, col=AZUL, sw=.8, dash="3 2")
    d.t(175, 20.5, "Cat 6", 3, INK, 600, "middle"), d.t(175, 56.5, "Wi-Fi", 3, AZUL, 600, "middle")
    # puntos de acceso
    caja(412, 6, 150, 66, f"Puntos de acceso Wi-Fi ({len(D.AP)}), con cable Cat 6", D.TXT_AP + "\n\nEl cable alimenta el equipo (PoE), así que siguen\nencendidos cuando se va la luz.")
    d.l(370, 40, 412, 40, col=INK, sw=1), d.t(391, 37.5, "Cat 6", 3, INK, 600, "middle")
    # nodos
    d.l(283, 72, 283, 86, col=AZUL, sw=.8, dash="3 2"), d.l(58, 86, 508, 86, col=AZUL, sw=.8, dash="3 2")
    nr, nd = sum(g[3] == "R" for g in D.LUCES.values()), sum(g[3] == "D" for g in D.LUCES.values())
    nb = sum(len(g[5]) for g in D.LUCES.values())
    cajas = [(f"Luces ({nr + nd})", f"{nr} relevadores con medición\ny {nd} atenuadores, detrás de\ncada apagador. Llevan neutro.\nEl apagador de pared sigue\nfuncionando sin red.", "Wi-Fi"),
             (f"Botones ({nb})", "De pila, sin cable. Dan el\nsegundo mando en escaleras,\npasillos, camas y accesos.", "Zigbee"),
             ("Agua (1 ESP32)", "Nivel de tinaco y cisterna,\nbomba, fuente y riego.\nFlotador eléctrico en serie:\nla bomba para aunque el\nmódulo falle.", "Wi-Fi"),
             ("Portón (1 ESP32)", "Contacto seco al motor y\nsensor de cerrado. Conserva\nfotocelda, control y\ndesbloqueo manual.", "Wi-Fi"),
             (f"Sensores ({len(D.PRES) + len(D.FUGA) + len(D.PUERTA)})", f"{len(D.PRES)} de presencia y clima con\nESP32, {len(D.FUGA)} de fuga de agua y\n{len(D.PUERTA)} de puerta, de pila.", "Wi-Fi y Zigbee")]
    for i, (t, x, red_) in enumerate(cajas):
        X = 4 + i * 113
        d.l(X + 54, 86, X + 54, 98, col=AZUL, sw=.8, dash="3 2"), d.t(X + 57, 94, red_, 3, AZUL, 600)
        caja(X, 98, 107, 40, t, x)
    caja(4, 146, 558, 26, f"Seguridad, aparte de la red: {len(D.HUMO)} detectores de humo interconectados", "Interruptores, falla a tierra, falla de arco, supresores, paro de baterías, flotador de bomba y detectores de humo actúan solos. Ninguno espera una orden de la Raspberry Pi o de un ESP32.", OXIDO, "#fdf5f2")
    return d.svg()


def gabinete():
    """Alzado del gabinete de energía, escala 1:20. D.GAB = ancho y posición en x de inversor, baterías y caja del ESP32."""
    d = Dg(128, 112)
    ancho, xi, xb, xe = D.GAB
    ox, oy, k = 14, 100, 50              # 1 m = 50 mm
    R = lambda x, z, w, h, **q: d.r(ox + x * k, oy - (z + h) * k, w * k, h * k, **q)
    T = lambda x, z, s, q=3, col=INK, w=600: d.t(ox + x * k, oy - z * k, s, q, col, w, "middle")
    R(0, 0, ancho, 1.90, fill="#faf9f6", st=MUTE, sw=.5)
    R(xi, .55, .42, .67, fill="#fbf3ef", st=OXIDO, sw=.8), T(xi + .21, .90, "Inversor", 3.3, w=700), T(xi + .21, .80, "420 × 670", 2.8, MUTE, 500)
    for i, z in enumerate((.12, .40)):
        R(xb, z, .46, .24, st=OXIDO), T(xb + .23, z + .10, f"Batería {i+1}")
    R(xb, .68, .46, .52, st=MUTE, dash="1.5 1.2"), T(xb + .23, .96, "Lugar para\n2 más", 3, MUTE, 500)
    for x, t in ((xb, "CD"), (xb + .26, "CA")):
        R(x, 1.36, .20, .34), T(x + .10, 1.51, t)
    R(xe, 1.36, .30, .34, st=AZUL), T(xe + .15, 1.56, "ESP32", 3, AZUL, 700), T(xe + .15, 1.48, "RS485", 2.7, AZUL, 500)
    d.l(ox, oy + 4, ox + ancho * k, oy + 4, col=MUTE, sw=.3), T(ancho / 2, -.18, f"{ancho:.2f} m", 3, MUTE, 500)
    d.t(ox - 3, oy - 46, "1.90", 3, MUTE, 500, "end")
    for x in (xi - .22, xi + .64):
        if .1 < x < ancho - .1:
            T(x, 1.14, "50 cm", 2.7, MUTE, 500)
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


def lamina(num, tit, cuerpo):
    clave = f"IE-{D.PREF}{num}"
    return (f'<section class="s{num}"><header><div><h1>{tit}</h1><p>{D.TITULO}, Lote 8, Manzana 147, Fraccionamiento México, Morelia, Mich. · {D.PLANO} · A2 · No válido para construcción</p></div>'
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
svg{display:block}.pl{display:grid;gap:5mm 9mm}
.pl h2{margin-top:2mm}
ul{padding-left:4.5mm}li{margin-bottom:1.3mm}p+p{margin-top:1.6mm}
table{border-collapse:collapse;width:100%;font-size:.93em;line-height:1.3}th{text-align:left;font-weight:600;color:#6d757c;border-bottom:.4mm solid #1d2226;padding:1mm 1.5mm 1mm 0;vertical-align:bottom}
td{border-bottom:.15mm solid #cfd4d7;padding:1.05mm 1.5mm 1.05mm 0;vertical-align:top;font-variant-numeric:tabular-nums}.tot td{font-weight:700;border-bottom:.4mm solid #1d2226}
.ley div{display:flex;align-items:center;gap:2.5mm;margin-bottom:1.1mm}.sb{width:8mm;height:8mm;flex:none}
.s1,.s2,.s4{font-size:3.8mm}.s3{font-size:4.4mm}.s5,.s6{font-size:4.8mm}
.cols{display:grid;gap:10mm}.num td:nth-child(n+2){text-align:right}.num th:nth-child(n+2){text-align:right}
"""


def paginas(filas, e, dm):
    plano = lambda f, lat, pie: D.acomodo(lambda n: f"<div>{f(n)}<h2>{D.NIVELES[n]}</h2></div>", lat, pie)
    nl = sum(len(g[6]) for g in D.LUCES.values())
    nb = sum(len(g[5]) for g in D.LUCES.values())
    ley1 = leyenda([(simb(s_luz), "Luminaria LED en plafón"), (simb(s_luz, "c"), "Luminaria colgante"), (simb(s_luz, "m"), "Luminaria de muro"), (simb(s_luz, "j"), "Luminaria de jardín"),
                    (simb(s_apag, "R"), "Apagador con módulo de relevador"), (simb(s_apag, "D"), "Apagador con módulo atenuador"), (simb(s_boton), "Botón inalámbrico de pila"),
                    (simb(s_pres), "Presencia, temperatura y humedad (ESP32)"), (simb(s_puerta), "Sensor de puerta, de pila"), (simb(s_fuga), "Sensor de fuga de agua, de pila"),
                    (simb(s_ap), "Punto de acceso Wi-Fi"), (simb(s_humo), "Detector de humo interconectado")])
    zonas = tabla(["", "Zona", "Cto.", "Luces", "Módulo"], [(f"<b>{k}</b>", g[1], g[2], len(g[6]), "Relevador" if g[3] == "R" else "Atenuador") for k, g in D.LUCES.items()])
    l1 = lamina(1, "Alumbrado y control inalámbrico", plano(alumbrado, f"<h2>Simbología</h2>{ley1}<h2>Cómo se lee</h2><p>La letra une cada apagador con sus luces. La línea punteada es el tramo de cable del apagador a sus luces. Los botones de pila no llevan cable.</p><p>GC es el gabinete de control. Escala 1:75.</p>",
        f'<h2>Zonas de luz: {len(D.LUCES)} zonas, {nl} luminarias, {nb} botones</h2><div style="columns:{D.COLS};column-gap:8mm">{zonas}</div>'))
    ley2 = leyenda([(simb(s_cont, "n"), "Contacto doble con tierra"), (simb(s_cont, "f"), "Contacto con falla a tierra"), (simb(s_cont, "e"), "Salida de equipo"),
                    ('<svg viewBox="-.36 -.36 .72 .72" class="sb"><rect x="-.15" y="-.15" width=".3" height=".3" fill="#fff" stroke="#1d2226" stroke-width=".03" stroke-dasharray=".06 .04"/></svg>', "Reserva a 240 V, solo tubería"),
                    ('<svg viewBox="-.36 -.36 .72 .72" class="sb"><rect x="-.3" y="-.15" width=".6" height=".3" fill="#fff" stroke="#1d2226" stroke-width=".04"/><path d="M-.3 .15H.3V-.15Z"/></svg>', "Tablero"),
                    ('<svg viewBox="-.36 -.36 .72 .72" class="sb"><path d="M-.34 0H.34" stroke="#1d2226" stroke-width=".07" stroke-dasharray=".25 .1"/></svg>', "Alimentador entre tableros")])
    nc = sum(len(f[3]) for f in D.FUERZA.values())
    l2 = lamina(2, "Contactos, fuerza y tableros", plano(contactos, f"<h2>Simbología</h2>{ley2}<h2>Cómo se lee</h2><p>El número junto a cada salida es su circuito en el cuadro de cargas de IE-{D.PREF}4.{D.NOTA_CTO}</p><p>Escala 1:75.</p>",
        f"""<h2>Criterios</h2><ul>
<li><b>{nc} salidas en {len(D.FUERZA)} circuitos.</b> Cocina, baños, lavado, bomba, refrigerador, microondas y caminadora van separados.</li>
{D.CRITERIOS}</ul>"""))
    l3 = lamina(3, "Paneles solares y gabinete de energía", f"""<div class="cols" style="grid-template-columns:auto 140mm 1fr"><div>{D.azotea(Pl()).lamina_azotea()}<h2 style="margin-top:2mm">Azotea, escala 1:75</h2></div>
<div><h2>Gabinete de energía, alzado</h2>{gabinete()}{D.GAB_TXT}</div>
<div><h2>Arreglo solar</h2>{tabla(["", ""], [("Paneles", f"{PV_N} de {PV_W} W, {e['kwp']:.1f} kW"), ("Cadenas", "2 de 6 en serie, una por entrada del inversor"), ("Orientación", "30° del sur hacia el oriente"), ("Inclinación", "10°, con caída hacia Zacatepec"), ("Voltaje en frío", f"{e['voc']:.0f} V, límite del inversor 500 V"), ("Voltaje en calor", f"{e['vmp']:.0f} V, mínimo del inversor 150 V"), ("Peso aproximado", "12 paneles con soportes, 430 kg")])}
<h2>Generación y consumo por día</h2>{tabla(["", "kWh"], [("Generación promedio", f"{e['gen']:.0f}"), ("Generación en día muy nublado", f"{e['nublado']:.0f}"), ("Consumo normal de la casa", f"{e['dia']:.1f}"), ("Consumo solo con lo esencial", f"{e['esencial']:.1f}"), ("Batería utilizable", f"{e['util']:.1f}")], "num")}
<h2>Qué significa</h2><ul><li>En un día promedio sobra más de la mitad de lo generado. Alcanza para sumar un auto eléctrico o la parrilla de inducción.</li><li>Un día muy nublado casi cubre el consumo normal.</li><li>Sin sol ni CFE, la batería llena da unas {e['util']/e['dia']*24:.0f} horas de uso normal o {e['util']/e['esencial']:.1f} días con lo esencial.</li></ul>
<h2>Norte</h2><p>Se usó el norte del levantamiento topográfico. La lámina A-1 de la casa actual lo marca casi al revés. Hay que confirmarlo con brújula en el terreno antes de fijar los soportes.</p></div></div>""")
    rows = []
    for tab, g in (("TR", [f for f in filas if f["k"][0] != "M"]), ("TM", [f for f in filas if f["k"][0] == "M"])):
        if not g:
            continue
        for f in g:
            A, B = (f["va"], "") if f["fase"] == "A" else ("", f["va"])
            rows.append((f"<b>{f['k']}</b>", f["nom"], f["n"], A, B, f"{f['amp']} A", f"{f['cal']} AWG", f"{f['e']:.1f} %", {"FT": "Falla a tierra", "FA": "Falla de arco", "ITM": "Normal"}[f["prot"]], f["ctl"]))
        rows.append(("*", tab, "Suma conectada", sum(f["n"] for f in g), sum(f["va"] for f in g if f["fase"] == "A"), sum(f["va"] for f in g if f["fase"] == "B"), "", "", "", "", ""))
    l4 = lamina(4, "Diagrama unifilar y cuadro de cargas", f"""<div class="cols" style="grid-template-columns:290mm 1fr"><div>{unifilar(e, filas)}</div><div><h2>Cuadro de cargas, en VA por fase</h2>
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
    l5 = lamina(5, "Red de control con ESP32 y Raspberry Pi", f"""{red()}<div class="cols" style="grid-template-columns:1fr 1fr 1fr;margin-top:8mm"><div><h2>Si algo falla</h2>{falla}</div><div><h2>Cuidado de la batería</h2>{reglas}
<h2>Qué es inalámbrico y qué no</h2><p>Se vuelven inalámbricos los mandos, los sensores y el monitoreo. La energía llega por cable a cada luz y contacto, y los puntos de acceso y el inversor también van cableados.</p></div>
<div><h2>Reglas de armado</h2><ul><li><b>A 127 V, solo módulos comerciales</b> con relevador ESP32 y certificado vigente. Las tarjetas ESP32 sueltas se quedan en 5, 12 o 24 V.</li><li><b>Máximo 8 A por módulo de luz.</b> Arriba de eso, el módulo manda un contactor.</li><li><b>El módulo se protege con 10 A</b> o según su manual; el interruptor de 15 A del circuito no basta por sí solo.</li><li><b>El inversor inicia en solo lectura.</b> Escribir ajustes por Modbus se habilita hasta que el instalador lo valide.</li><li><b>Programas y claves con respaldo</b> fuera de la Raspberry Pi, y actualización de los ESP32 por la red local.</li></ul></div></div>""")
    nr, nd = sum(g[3] == "R" for g in D.LUCES.values()), sum(g[3] == "D" for g in D.LUCES.values())
    contactores = sum(f["ctl"] in ("Se corta", "Por nivel") for f in filas)
    mat = tabla(["Equipo", "Cant."], [
        ("Panel de 550 W, 2.28 × 1.13 m", PV_N), ("Inversor híbrido 8 kW, 120/240 V, batería de 48 V", 1), ("Batería LiFePO4 51.2 V, 100 Ah, con BMS", BAT_N),
        ("Desconectador CD 2P 32 A 600 V", 2), ("Protección de batería 250 A CD", 1), ("Supresor de picos, CD y CA", "2 y 1"),
        ("Tablero TG, principal 2P-100 A", 1), ("Tablero TR, 30 espacios", 1), *D.TABLERO_EXTRA, ("Conmutador manual 1-0-2, 63 A", 1), ("Contactor 25 A", contactores)], "num")
    mat2 = tabla(["Equipo", "Cant."], [
        ("Raspberry Pi 5 de 8 GB con SSD y fuente", 1), ("UPS para gabinete de control", 1), ("Router, switch PoE y coordinador Zigbee", "1 de cada uno"), ("Punto de acceso Wi-Fi PoE", len(D.AP)),
        ("Módulo relevador ESP32 con medición", nr), ("Módulo atenuador", nd), ("ESP32-S3 con RS485 y Ethernet", 1), ("ESP32 de medición con pinzas", D.MEDICION[0]), ("ESP32 para agua y portón", 2),
        ("ESP32 de presencia y clima", len(D.PRES)), ("Botón de pila", nb), ("Sensor de fuga", len(D.FUGA)), ("Sensor de puerta", len(D.PUERTA)), ("Detector de humo interconectado", len(D.HUMO)), ("Luminaria LED", nl), ("Contacto o salida", nc)], "num")
    cons = tabla(["Uso", "Normal", "Esencial"], [(n, f"{a/1000:.1f}", f"{b/1000:.1f}") for n, a, b in CONSUMO] + [("*", "Total, kWh por día", f"{e['dia']:.1f}", f"{e['esencial']:.1f}")], "num")
    l6 = lamina(6, "Cálculo, equipos y pendientes", f"""<div class="cols" style="grid-template-columns:1fr 1fr 1fr 1.15fr"><div><h2>Consumo estimado</h2>{cons}
<h2>De dónde sale la generación</h2><p>1,813 kWh al año por kW instalado en Morelia, dato del Global Solar Atlas publicado por OPS México. Se redujo 10 % por orientación, polvo y sombras. El día muy nublado supone 2 horas de sol pleno y 25 % de pérdidas.</p><p>{e['kwp']:.1f} kW × {PVOUT:.2f} × 0.90 = {e['gen']:.1f} kWh por día.</p>
<h2>Supuestos</h2><ul><li>Estufa, secadora y calentador de agua a gas.</li><li>Sin aire acondicionado.</li><li>Sin auto eléctrico todavía.</li></ul></div>
<div><h2>Energía</h2>{mat}<h2>Referencia de equipo</h2><p>Los límites del inversor son los publicados para el Deye SUN-8K-SG01LP1-US: 500 V en CD, 150 a 425 V de trabajo, 190 A de batería y 50 A de paso desde la red. La marca no está decidida; otro equipo obliga a recalcular.</p></div>
<div><h2>Control y salidas</h2>{mat2}</div>
<div><h2>Por definir con Andres</h2><ul><li>Cuál de las dos casas se construye.</li><li>Gas o inducción, y si habrá auto eléctrico o aire acondicionado.</li><li>Lugar de cisterna, bomba y calentador.</li></ul>
<h2>Por confirmar con CFE</h2><ul><li>Si la calle entrega 120/240 V o 127/220 V. El inversor debe aceptar el que haya.</li><li>Contrato de interconexión y medidor bidireccional. Declarar las baterías desde la solicitud: en 2026 hubo reglas nuevas de almacenamiento.</li></ul>
<h2>Por confirmar con el ingeniero electricista</h2><ul><li>Memoria, calibres, cortocircuito y coordinación conforme a la NOM-001-SEDE-2012. Aquí se siguió su método general de cálculo, sin cotejar artículo por artículo.</li><li>Unión neutro-tierra del inversor en modo aislado, para que no quede duplicada con la de TG.</li><li>Altitud: el inversor de referencia se especifica hasta 2,000 m y Morelia anda cerca. Confirmar la del terreno y la reducción de potencia.</li><li>Paro rápido de paneles y rutas de acceso en azotea.</li><li>Certificación vigente en México de cada módulo e inversor.</li></ul>
<h2>Por confirmar con el ingeniero estructural</h2><ul>{D.ESTRUCTURA}</ul></div></div>""")
    return [l1, l2, l3, l4, l5, l6]


def imprimir(casa):
    global D
    D = casa
    filas, e, dm = cuadro(), energia(), demanda()
    comprobar(filas, e)
    html = os.path.join(tempfile.mkdtemp(), "planos.html")
    with open(html, "w", encoding="utf-8") as fh:
        fh.write(f'<!doctype html><html lang="es"><meta charset="utf-8"><title>Instalación eléctrica, {D.TITULO.lower()}, Lote 8</title><style>{CSS}</style><body>' + "".join(paginas(filas, e, dm)) + "</body></html>")
    nav = os.environ.get("CHROME") or next((p for p in ("/opt/pw-browsers/chromium", *map(shutil.which, ("chromium", "google-chrome", "chrome"))) if p and os.path.exists(p)), None)
    if not nav:
        sys.exit("Falta Chromium para el PDF: define CHROME")
    os.makedirs(os.path.dirname(D.SALIDA), exist_ok=True)
    subprocess.run([nav, "--headless", "--no-sandbox", "--no-pdf-header-footer", "--print-to-pdf=" + D.SALIDA, "file://" + html], check=True, stderr=subprocess.DEVNULL)
    print(D.SALIDA, {k: round(v, 1) for k, v in e.items()}, {k: round(v, 1) for k, v in dm.items()})


if __name__ == "__main__":
    casas = {"nueva": electrica_casa_nueva, "actual": electrica_casa_actual}
    for n in sys.argv[1:] or casas:
        imprimir(casas[n])
