"""
Casa nueva N-1 (opción desde cero), Lote 8, Manzana 147: medidas y plantas.

Aquí viven todas las medidas de la opción; casa_nueva_3d.py modela con ellas.
Coordenadas en metros sobre el topográfico: origen en el vértice 3, x hacia el
Lote 7 y y hacia el Lote 9. Nivel 0.00 = plataforma baja (103.14 del topográfico).

Uso: python blender/casa_nueva.py   ->  assets/casa-nueva/*.svg  (requiere shapely)
"""

import json
import os

from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "casa-nueva")

# Poligonal del topográfico, girada para que la calle Zacatepec quede horizontal
LOTE = Polygon([(0, 0), (15.07, 0), (15.07, 20.0), (2.01, 20.0)])
N0, NM, N1 = 0.0, 2.16, 3.24        # planta baja, medio nivel (plataforma alta), planta alta
HUELLA, PERALTE = .28, .18          # 12 peraltes a la plataforma alta y 6 más a la planta alta
ESC_X, ESC_Y = 8.20, (11.25, 12.35)
ESC_D0 = ESC_X + 11 * HUELLA        # descanso con puerta a la terraza
ESC_D1 = ESC_D0 + 1.10
ESC_X1 = ESC_D1 + 5 * HUELLA
CONT = (6.06, 2.44, 2.90)           # contenedor de 20 pies high cube, medida exterior
CONTENEDORES = [(2.30, 17.36), (8.76, 17.36), (8.76, 14.92)]

# Muros: (x0, y0, x1, y1). Vanos: (x0, y0, x1, y1, tipo), tipo v=vidrio, p=puerta, a=abierto, g=portón
PB_MUROS = [
    (1.30, 1.20, 1.45, 12.50), (1.30, 1.20, 6.95, 1.35), (6.80, 1.20, 6.95, 5.90), (1.30, 5.75, 3.40, 5.90),
    (1.30, 7.10, 6.95, 7.25), (6.80, 7.10, 6.95, 12.50), (1.30, 12.35, 14.97, 12.50),
    (6.95, 6.20, 14.97, 6.35), (14.82, 6.20, 14.97, 12.50), (8.05, 11.10, 14.97, 11.25),
    (8.05, 9.15, 8.20, 11.25), (8.05, 9.15, 9.60, 9.30), (9.45, 9.15, 9.60, 11.25),
    (12.38, 11.10, 12.50, 12.50),
]
PB_VANOS = [
    (1.80, 1.20, 6.45, 1.35, "v"), (6.80, 1.60, 6.95, 5.70, "v"), (7.10, 6.20, 14.60, 6.35, "v"),
    (1.30, 5.98, 1.45, 7.02, "p"), (1.30, 7.40, 1.45, 12.20, "g"), (6.80, 11.35, 6.95, 12.25, "p"),
    (8.05, 9.55, 8.20, 10.30, "p"), (13.85, 11.10, 14.65, 11.25, "p"),
]
NM_MUROS = []
for cx, cy in CONTENEDORES:
    L, W = CONT[0], CONT[1]
    NM_MUROS += [(cx, cy, cx + L, cy + .10), (cx, cy + W - .10, cx + L, cy + W), (cx, cy, cx + .10, cy + W), (cx + L - .10, cy, cx + L, cy + W)]
NM_MUROS.append((6.62, 17.36, 6.72, 19.80))
NM_VANOS = [
    (2.90, 17.36, 6.30, 17.46, "v"), (7.10, 17.36, 7.85, 17.46, "p"), (8.86, 17.26, 14.72, 17.46, "a"),
    (9.10, 14.92, 14.50, 15.02, "v"), (8.76, 15.50, 8.86, 16.90, "v"), (2.30, 17.90, 2.40, 19.30, "v"),
]
PA_MUROS = [
    (1.30, .20, 6.95, .35), (1.30, .20, 1.45, 12.50), (6.80, .20, 6.95, 5.75), (6.80, 5.60, 14.97, 5.75),
    (14.82, 5.60, 14.97, 12.50), (1.30, 12.35, 14.97, 12.50), (1.30, 4.35, 6.95, 4.50), (1.30, 7.40, 5.75, 7.55),
    (3.15, 4.35, 3.30, 7.55), (5.60, 4.35, 5.75, 7.55), (3.60, 7.40, 3.75, 12.50), (1.30, 9.95, 3.75, 10.10),
    (6.95, 5.60, 7.10, 10.15), (6.95, 10.00, 14.97, 10.15), (10.85, 5.60, 11.00, 10.15),
]
PA_VANOS = [
    (1.80, .20, 6.45, .35, "v"), (6.80, 1.00, 6.95, 4.20, "v"), (6.80, 4.70, 6.95, 5.55, "v"),
    (7.40, 5.60, 10.55, 5.75, "v"), (11.30, 5.60, 14.50, 5.75, "v"),
    (1.30, 5.40, 1.45, 6.60, "v"), (1.30, 8.20, 1.45, 9.40, "v"), (1.80, 12.35, 3.20, 12.50, "v"),
    (4.10, 12.35, 6.60, 12.50, "v"), (8.40, 12.35, 13.60, 12.50, "v"),
    (5.85, 4.35, 6.70, 4.50, "p"), (3.75, 4.35, 4.55, 4.50, "p"), (3.15, 5.00, 3.30, 5.75, "p"),
    (3.60, 7.80, 3.75, 8.60, "p"), (3.60, 10.40, 3.75, 11.20, "p"),
    (7.25, 10.00, 8.10, 10.15, "p"), (13.90, 10.00, 14.75, 10.15, "p"),
]
DESCANSO = (ESC_D0 + .10, 12.35, ESC_D1 - .10, 12.50, "p")
PA_VANOS_MEDIO = [DESCANSO]

# Recintos a paños interiores
R = {
    "Sala": [(1.45, 1.35, 6.80, 5.75)],
    "Comedor y cocina": [(8.05, 6.35, 14.82, 9.15), (9.60, 9.15, 14.82, 11.10)],
    "Vestíbulo": [(1.45, 5.90, 6.95, 7.10), (6.95, 6.35, 8.05, 12.35)],
    "Medio baño": [(8.20, 9.30, 9.45, 11.10)],
    "Despensa": [(12.50, 11.25, 14.82, 12.35)],
    "Cochera": [(1.45, 7.25, 6.80, 12.35)],
    "Estudio": [(2.40, 17.46, 6.62, 19.70)],
    "Baño del gimnasio": [(6.72, 17.46, 8.26, 19.70)],
    "Gimnasio": [(8.86, 15.02, 14.72, 19.70)],
    "Recámara principal": [(1.45, .35, 6.80, 4.35)],
    "Vestidor": [(3.30, 4.50, 5.60, 7.40)],
    "Baño principal": [(1.45, 4.50, 3.15, 7.40)],
    "Recámara 2": [(7.10, 5.75, 10.85, 10.00)],
    "Recámara 3": [(11.00, 5.75, 14.82, 10.00)],
    "Baño compartido": [(1.45, 7.55, 3.60, 9.95)],
    "Lavado": [(1.45, 10.10, 3.60, 12.35)],
    "Sala familiar": [(3.75, 7.55, 6.95, 12.35)],
}
HUELLA_PB = unary_union([box(1.30, 1.20, 6.95, 12.50), box(6.95, 6.20, 14.97, 12.50)])
HUELLA_PA = unary_union([box(1.30, .20, 6.95, 12.50), box(6.95, 5.60, 14.97, 12.50)])
HUELLA_NM = unary_union([box(x, y, x + CONT[0], y + CONT[1]) for x, y in CONTENEDORES])
PLAT_ALTA = LOTE.intersection(box(0, 13.0, 16, 20))
TERRAZA = PLAT_ALTA.difference(HUELLA_NM).intersection(box(0, 0, 16, 17.36))
JARDIN = LOTE.intersection(box(0, 0, 16, 12.5)).difference(HUELLA_PB)


def polig(muros, vanos):
    return unary_union([box(*m) for m in muros]).difference(unary_union([box(*v[:4]).buffer(.001) for v in vanos]))


def areas():
    a = {k: round(unary_union([box(*b) for b in v]).area, 1) for k, v in R.items()}
    t = {
        "lote": LOTE.area, "planta_baja": HUELLA_PB.area, "contenedores": HUELLA_NM.area,
        "planta_alta": HUELLA_PA.area - (ESC_X1 - ESC_X) * 1.1,
        "terraza": TERRAZA.area, "jardin": JARDIN.area,
        "desplante": HUELLA_PB.union(HUELLA_PA).area + HUELLA_NM.area,
    }
    t["construccion"] = t["planta_baja"] + t["contenedores"] + t["planta_alta"]
    return a, {k: round(v, 1) for k, v in t.items()}


def comprobar():
    """La casa cabe en el lote, los recintos no se enciman ni pisan muros y la escalera cierra."""
    for h in (HUELLA_PB, HUELLA_PA, HUELLA_NM):
        assert LOTE.contains(h)
    assert HUELLA_NM.bounds[1] > 13.0
    assert abs(12 * PERALTE - NM) < 1e-9 and abs(18 * PERALTE - N1) < 1e-9
    assert ESC_X1 < 13.90
    niveles = [(list(R)[:6], polig(PB_MUROS, PB_VANOS)), (list(R)[6:9], polig(NM_MUROS, NM_VANOS)), (list(R)[9:], polig(PA_MUROS, PA_VANOS))]
    for nombres, muros in niveles:
        ps = [unary_union([box(*b) for b in R[n]]) for n in nombres]
        for i, p in enumerate(ps):
            assert p.intersection(muros).area < .02, nombres[i]
            for j in range(i):
                assert p.intersection(ps[j]).area < 1e-6, (nombres[i], nombres[j])


# ---------------------------------------------------------------- dibujo
C = dict(ink="#1d2226", mute="#6d757c", piso="#ffffff", verde="#d3e2c2", hoja="#8fb072", agua="#cfe3ea", oxido="#b8452c",
         cont="#f3d9d0", deck="#ead9c3", tierra="#e7e3da", auto="#dfe3e6", mueble="#9aa3a9", vidrio="#4a9ab5")


class Lam:
    def __init__(self):
        self.o = []

    def p(self, g, fill="none", stroke="none", sw=.03, dash="", op=1):
        for q in getattr(g, "geoms", [g]):
            if q.is_empty or q.geom_type != "Polygon":
                continue
            d = "".join("M" + "L".join(f"{x:.3f} {-y:.3f}" for x, y in r.coords[:-1]) + "Z" for r in [q.exterior, *q.interiors])
            self.o.append(f'<path d="{d}" fill="{fill}" fill-rule="evenodd" stroke="{stroke}" stroke-width="{sw}"' + (f' stroke-dasharray="{dash}"' if dash else "") + (f' opacity="{op}"' if op != 1 else "") + "/>")

    def b(self, x0, y0, x1, y1, fill="none", stroke=C["mueble"], sw=.025, r=0, dash=""):
        self.o.append(f'<rect x="{x0:.3f}" y="{-y1:.3f}" width="{x1-x0:.3f}" height="{y1-y0:.3f}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")

    def l(self, x0, y0, x1, y1, c=C["mueble"], sw=.025, dash=""):
        self.o.append(f'<line x1="{x0:.3f}" y1="{-y0:.3f}" x2="{x1:.3f}" y2="{-y1:.3f}" stroke="{c}" stroke-width="{sw}"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")

    def c(self, x, y, r, fill="none", stroke=C["mueble"], sw=.025):
        self.o.append(f'<circle cx="{x:.3f}" cy="{-y:.3f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def t(self, x, y, s, size=.42, c=C["ink"], w=600, rot=0, a="middle"):
        for i, ln in enumerate(s.split("\n")):
            tr = f' transform="rotate({rot} {x:.2f} {-y:.2f})"' if rot else ""
            self.o.append(f'<text x="{x:.2f}" y="{-y + i*size*1.15:.2f}" font-size="{size}" fill="{c}" font-weight="{w}" text-anchor="{a}"{tr}>{ln}</text>')

    def vanos(self, vs):
        for x0, y0, x1, y1, k in vs:
            h = x1 - x0 > y1 - y0
            if k in "vg":
                m = (y0 + y1) / 2 if h else (x0 + x1) / 2
                a = (x0, m, x1, m) if h else (m, y0, m, y1)
                self.l(*a, C["vidrio"] if k == "v" else C["oxido"], .07, "" if k == "v" else ".18 .1")
            elif k == "p":
                w = x1 - x0 if h else y1 - y0
                if h:
                    self.l(x0, y0, x0, y0 - w, C["ink"], .035)
                    self.o.append(f'<path d="M{x0} {-(y0-w):.3f}A{w:.3f} {w:.3f} 0 0 0 {x1} {-y0:.3f}" fill="none" stroke="{C["mueble"]}" stroke-width=".02"/>')
                else:
                    self.l(x1, y0, x1 + w, y0, C["ink"], .035)
                    self.o.append(f'<path d="M{x1+w:.3f} {-y0:.3f}A{w:.3f} {w:.3f} 0 0 0 {x1} {-y1:.3f}" fill="none" stroke="{C["mueble"]}" stroke-width=".02"/>')

    def cama(self, x, y, w, rot=0, L=2.0):
        """x, y = centro de la cabecera; rot 0 = pies hacia +y, 90 = pies hacia +x, -90 = hacia -x."""
        d = {0: (0, 1), 90: (1, 0), -90: (-1, 0), 180: (0, -1)}[rot]
        def q(a0, b0, a1, b1, **k):
            xs = [x + a * abs(d[1]) + b * d[0] for a, b in ((a0, b0), (a1, b1))]
            ys = [y + a * abs(d[0]) + b * d[1] for a, b in ((a0, b0), (a1, b1))]
            self.b(min(xs), min(ys), max(xs), max(ys), **k)
        q(-w / 2, 0, w / 2, L, fill="#fff", r=.06)
        q(-w / 2 + .1, .1, -.05, .5, r=.06)
        q(.05, .1, w / 2 - .1, .5, r=.06)
        q(-w / 2, .75, w / 2, L, fill="#eef0f1", r=.06)
        for s in (-1, 1):
            q(s * (w / 2 + .08), .02, s * (w / 2 + .5), .42)

    def wc(self, x, y, s=1):
        self.b(x - .2, y if s > 0 else y - .18, x + .2, y + .18 if s > 0 else y, "#fff")
        self.o.append(f'<ellipse cx="{x}" cy="{-(y + s*.42):.3f}" rx=".19" ry=".25" fill="#fff" stroke="{C["mueble"]}" stroke-width=".025"/>')

    def cota(self, x0, y0, x1, y1, txt):
        self.l(x0, y0, x1, y1, C["mute"], .02)
        for x, y in ((x0, y0), (x1, y1)):
            self.l(x - .1, y - .1, x + .1, y + .1, C["mute"], .035)
        if y0 == y1:
            self.t((x0 + x1) / 2, y0 + .12, txt, .34, C["mute"], 500)
        else:
            self.t(x0 - .12, (y0 + y1) / 2, txt, .34, C["mute"], 500, -90)

    def arbol(self, x, y, r):
        self.c(x, y, r, C["hoja"], "none")
        self.c(x - r * .2, y + r * .2, r * .6, "#a5c389", "none")
        self.c(x, y, .09, "#6b5a45", "none")

    def svg(self, titulo, x0=-1.35, y0=-1.55, x1=16.35, y1=21.1):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0} {-y1} {x1-x0:.2f} {y1-y0:.2f}" role="img" aria-label="{titulo}" '
                f'font-family="Archivo, Inter, Arial, sans-serif">' + "".join(self.o) + "</svg>")


def lote(s, calles=True):
    s.t(7.5, -1.05, "Calle Zacatepec", .4, C["mute"], 500)
    s.t(-.55, 8.5, "Calle", .4, C["mute"], 500, -90)
    s.t(15.75, 10, "Lote 7", .4, C["mute"], 500, -90)
    s.t(8.5, 20.4, "Lote 9", .4, C["mute"], 500)


def escalera(s, hasta=None, baja=False):
    for i in range(12):
        x = ESC_X + i * HUELLA
        if hasta is None or x < hasta:
            s.l(x, ESC_Y[0], x, ESC_Y[1], C["ink"], .025)
    if hasta is None:
        for i in range(6):
            x = ESC_D1 + i * HUELLA
            s.l(x, ESC_Y[0], x, ESC_Y[1], C["ink"], .025)
    fin = hasta or ESC_X1
    s.l(ESC_X + .12, 11.8, fin - .1, 11.8, C["oxido"], .05)
    if baja:
        s.o.append(f'<path d="M{ESC_X+.4:.2f} -11.98L{ESC_X+.12:.2f} -11.8L{ESC_X+.4:.2f} -11.62" fill="none" stroke="{C["oxido"]}" stroke-width=".05"/>')
        return
    s.o.append(f'<path d="M{fin-.32:.2f} -11.98L{fin-.05:.2f} -11.8L{fin-.32:.2f} -11.62" fill="none" stroke="{C["oxido"]}" stroke-width=".05"/>')


def planta_baja():
    s = Lam()
    s.p(LOTE, C["verde"])
    s.p(PLAT_ALTA, C["tierra"])
    s.p(HUELLA_PB, C["piso"])
    s.p(box(7.0, 4.55, 14.97, 6.2), C["deck"])
    s.b(7.35, .55, 8.35, 3.9, C["agua"], C["vidrio"])
    s.arbol(12.9, 2.3, 1.45)
    s.arbol(.72, 2.4, .40), s.arbol(.88, 4.6, .36)
    # sala
    s.b(2.0, 1.75, 2.9, 4.6, "#eef0f1", r=.1), s.b(2.9, 1.75, 4.3, 2.65, "#eef0f1", r=.1), s.b(3.45, 3.1, 4.75, 3.9, "#fff", r=.05)
    s.b(5.55, 2.0, 6.35, 2.8, "#eef0f1", r=.15)
    # comedor y cocina
    s.b(8.75, 7.2, 10.85, 8.2, "#fff", r=.05)
    for i in range(3):
        for y in (6.72, 8.28):
            s.b(8.93 + i * .68, y, 9.33 + i * .68, y + .4, "#eef0f1", r=.08)
    s.b(12.15, 7.1, 13.1, 9.7, "#fff")
    s.b(14.17, 6.6, 14.82, 9.9, "#eef0f1"), s.b(9.7, 10.45, 13.75, 11.1, "#eef0f1")
    s.b(14.27, 7.6, 14.72, 8.3, "#fff"), s.b(9.75, 10.45, 10.65, 11.1, "#fff")
    for a in (0, .3):
        for b_ in (0, .3):
            s.c(12.45 + a, 8.2 + b_, .11)
    # medio baño, despensa
    s.wc(8.95, 11.1, -1), s.b(8.25, 9.3, 8.7, 9.52, "#fff")
    s.b(12.55, 12.0, 14.8, 12.35, "#eef0f1")
    # autos
    for y in (8.55, 11.05):
        s.b(1.95, y - .9, 6.5, y + .9, C["auto"], r=.35), s.b(3.3, y - .72, 5.6, y + .72, "#fff", r=.25)
    escalera(s, 12.38)
    s.p(polig(PB_MUROS, PB_VANOS), C["ink"])
    s.vanos(PB_VANOS)
    s.p(LOTE.intersection(box(0, 12.7, 16, 13.0)), "#8b8378")
    s.p(HUELLA_PA.difference(HUELLA_PB), "none", C["mute"], .03, ".2 .12")
    s.p(LOTE, "none", C["ink"], .05)
    s.t(4.6, 4.75, "Sala"), s.t(9.8, 7.58, "Comedor"), s.t(11.5, 9.62, "Cocina"), s.t(4.2, 9.72, "Cochera")
    s.t(4.4, 6.35, "Entrada"), s.t(8.83, 9.75, "½ baño", .3), s.t(13.62, 11.5, "Despensa", .32), s.t(10.2, 12.02, "Sube", .32, C["oxido"])
    s.t(10.6, 5.2, "Terraza de jardín", .38), s.t(10.2, 1.1, "Jardín"), s.t(7.85, 2.1, "Agua", .32)
    s.t(8.6, 16.3, "Plataforma alta del terreno, +2.16", .4, C["mute"], 500)
    s.cota(7.0, .3, 14.97, .3, "7.97")
    lote(s)
    return s.svg("Planta baja")


def medio_nivel():
    s = Lam()
    s.p(LOTE, C["tierra"])
    s.p(PLAT_ALTA, C["verde"]), s.p(TERRAZA, C["deck"])
    s.p(LOTE.intersection(box(0, 13, 2.2, 20)), C["verde"])
    s.p(HUELLA_NM, C["cont"])
    s.b(3.0, 14.4, 8.4, 17.3, "none", C["oxido"], .04, dash=".25 .12")
    # terraza
    s.b(3.3, 14.7, 4.1, 16.9, "#eef0f1", r=.1), s.b(4.1, 16.1, 6.0, 16.9, "#eef0f1", r=.1), s.c(5.1, 15.3, .42, "#fff")
    s.b(3.2, 13.05, 6.2, 13.65, "#fff"), s.b(4.0, 13.12, 4.8, 13.55, "#dfe3e6")
    # estudio, baño
    s.b(2.55, 19.05, 5.6, 19.7, "#fff"), s.b(3.6, 18.4, 4.1, 18.9, "#eef0f1", r=.15), s.b(5.9, 17.75, 6.55, 19.6, "#eef0f1", r=.1)
    s.b(6.75, 18.75, 8.23, 19.67, C["agua"]), s.wc(7.95, 18.7, -1), s.b(6.75, 17.9, 7.0, 18.55, "#fff")
    # gimnasio
    s.b(9.1, 18.0, 9.95, 19.6, "#fff"), s.b(10.4, 18.0, 11.0, 19.5, "#fff"), s.b(11.7, 18.2, 13.6, 18.75, "#fff"), s.b(12.35, 17.75, 12.95, 19.2, "#eef0f1")
    s.b(14.25, 15.4, 14.65, 19.4, "#fff"), s.b(9.3, 15.5, 11.1, 16.2, "#eef0f1", r=.05), s.b(11.6, 15.5, 13.4, 16.2, "#eef0f1", r=.05)
    s.p(polig(NM_MUROS, NM_VANOS), C["oxido"])
    s.vanos(NM_VANOS)
    s.p(HUELLA_PB, "#f2f0ea", C["mute"], .03)
    s.b(ESC_X, ESC_Y[0], ESC_X1, ESC_Y[1], "#fff", C["ink"], .03)
    escalera(s)
    s.b(ESC_D0, ESC_Y[0], ESC_D1, ESC_Y[1], C["deck"], C["ink"], .03)
    s.b(ESC_D0 + .1, 12.35, ESC_D1 - .1, 13.0, C["deck"], C["ink"], .03)
    s.p(LOTE.intersection(box(0, 12.7, ESC_D0 + .1, 13.0)), "#8b8378"), s.p(LOTE.intersection(box(ESC_D1 - .1, 12.7, 16, 13.0)), "#8b8378")
    s.p(LOTE, "none", C["ink"], .05)
    s.t(4.0, 17.9, "Estudio"), s.t(7.38, 17.62, "Baño", .32), s.t(11.8, 16.75, "Gimnasio"), s.t(6.75, 14.85, "Terraza"), s.t(4.7, 13.8, "Asador", .32)
    s.t(9.6, 12.02, "Sube", .32, C["oxido"]), s.t(11.83, 11.5, "Puerta", .28)
    s.t(7.6, 9.2, "Casa de dos niveles", .4, C["mute"], 500)
    s.t(10.4, 13.75, "Paso techado", .34, C["mute"], 500)
    s.cota(8.76, 14.5, 14.82, 14.5, "6.06")
    lote(s)
    return s.svg("Medio nivel, plataforma alta")


def planta_alta():
    s = Lam()
    s.p(LOTE, C["verde"], op=.45), s.p(PLAT_ALTA, C["deck"], op=.45), s.p(HUELLA_NM, C["cont"], C["oxido"], .03)
    s.p(HUELLA_PA, C["piso"])
    s.cama(1.55, 2.2, 1.95, 90)
    s.b(5.95, 1.1, 6.6, 1.8, "#eef0f1", r=.15)
    s.b(3.35, 6.8, 5.55, 7.38, "#eef0f1"), s.b(5.0, 4.75, 5.58, 6.75, "#eef0f1")
    s.b(1.48, 6.4, 3.12, 7.37, C["agua"]), s.wc(1.95, 4.5, 1), s.b(2.6, 6.0, 3.13, 6.35, "#fff")
    s.b(1.48, 7.58, 2.45, 8.15, "#fff"), s.b(1.48, 9.0, 3.57, 9.92, C["agua"]), s.wc(2.85, 7.55, 1)
    s.b(1.5, 11.65, 2.15, 12.3, "#fff"), s.b(2.2, 11.65, 2.85, 12.3, "#fff"), s.c(1.82, 11.97, .22), s.c(2.52, 11.97, .22), s.b(1.48, 10.13, 2.0, 11.6, "#eef0f1")
    s.b(4.15, 11.3, 6.2, 12.1, "#eef0f1", r=.1), s.b(4.3, 7.58, 5.7, 7.85, "#fff")
    s.cama(7.15, 7.3, 1.5, 90), s.cama(14.77, 7.3, 1.5, -90)
    s.b(8.3, 9.42, 10.83, 9.98, "#eef0f1"), s.b(11.02, 9.42, 13.7, 9.98, "#eef0f1")
    s.b(10.3, 6.2, 10.83, 7.5, "#fff"), s.b(11.02, 6.2, 11.55, 7.5, "#fff")
    s.b(ESC_X, ESC_Y[0], ESC_X1, ESC_Y[1], "#f2f0ea", C["ink"], .03)
    escalera(s, baja=True)
    s.p(polig(PA_MUROS, PA_VANOS), C["ink"])
    s.vanos(PA_VANOS)
    s.p(LOTE, "none", C["ink"], .05)
    s.t(4.9, 3.25, "Recámara\nprincipal"), s.t(4.2, 5.75, "Vestidor", .38), s.t(2.25, 5.75, "Baño", .36), s.t(2.7, 8.6, "Baño", .36), s.t(2.75, 10.95, "Lavado", .36)
    s.t(5.35, 9.8, "Sala\nfamiliar", .4), s.t(9.0, 8.65, "Recámara 2"), s.t(12.9, 8.65, "Recámara 3"), s.t(10.9, 10.5, "Pasillo", .34, C["mute"], 500)
    s.t(10.6, 12.02, "Baja", .32, C["oxido"]), s.t(11, 2.8, "Vista al jardín", .4, C["mute"], 500)
    s.t(11.8, 17.3, "Techo de contenedores", .4, C["mute"], 500)
    s.cota(7.10, 6.0, 10.85, 6.0, "3.75"), s.cota(1.45, .55, 6.8, .55, "5.35")
    lote(s)
    return s.svg("Planta alta")


def corte():
    """Corte de Zacatepec (izquierda) al Lote 9, por comedor, recámara y gimnasio; x del dibujo = y del lote."""
    s = Lam()
    g = "#cfc6b6"
    s.p(Polygon([(-4, -3), (-4, -1.15), (-1.2, -1.0), (0, -.05), (12.7, 0), (12.7, NM), (20, NM), (22.5, NM + .3), (22.5, -3)]), g)
    s.p(Polygon([(-4, -1.15), (-1.2, -1.0), (-1.2, -1.12), (-4, -1.27)]), "#8a8d8f")
    s.b(0, -.3, .15, 2.2, C["ink"], "none")
    s.o.append(f'<path d="M2.3 0V-1.7" stroke="#6b5a45" stroke-width=".14"/>')
    s.arbol(2.3, 2.5, 1.25)
    s.b(6.2, 0, 12.5, 2.76, "#fff", "none"), s.b(5.6, N1, 12.5, 5.94, "#fff", "none")
    # estructura
    for x0, x1, z in ((5.0, 12.5, 2.80), (5.0, 12.5, 5.98)):
        s.b(x0, z, x1, z + .30, C["ink"], "none"), s.b(x0 if z > 4 else 5.6, z + .30, x1, z + .44, "#8a8d8f", "none")
    for x in (6.2, 12.3):
        s.b(x, 0, x + .2, 2.8, C["ink"], "none")
    for x in (5.6, 12.3):
        s.b(x, 3.24, x + .2, 5.98, C["ink"], "none")
    s.l(6.3, 0, 6.3, 2.8, C["vidrio"], .06), s.l(5.7, 3.24, 5.7, 5.98, C["vidrio"], .06)
    s.b(10.0, N1, 10.15, 5.98, C["ink"], "none"), s.b(11.10, 0, 11.25, 2.8, C["ink"], "none")
    s.b(11.25, NM - .12, 12.98, NM, C["oxido"], "none")
    s.p(box(12.7, -.8, 13.0, NM), "#8b8378")
    # contenedores
    for y in (14.92, 17.36):
        s.b(y, NM + .12, y + 2.44, NM + 3.02, C["cont"], C["oxido"], .1)
    s.p(box(17.22, NM + .3, 17.5, NM + 2.85), C["cont"])
    s.l(12.5, NM + 2.75, 14.92, NM + 3.0, C["oxido"], .1)
    # personas
    for x, z in ((8.2, 0), (4.7, 0), (8.4, N1), (16.6, NM + .15), (13.9, NM)):
        s.c(x, z + 1.56, .13, C["ink"], "none"), s.b(x - .16, z, x + .16, z + 1.38, C["ink"], "none", r=.14)
    # sol del mediodía en diciembre: 47° de altura, 51° proyectado en este corte (fachada a 30° del sur)
    import math
    k = math.tan(math.radians(51))
    s.l(5.0 - 3.6, 2.80 + 3.6 * k, 5.0 + 2.8 / k, 0, "#e2a11a", .06, ".25 .12")
    s.c(1.4, 2.8 + 3.6 * k, .45, "#f2b631", "none")
    s.t(2.1, 2.7 + 3.6 * k, "Sol de mediodía en diciembre", .38, C["ink"], 500, a="start")
    s.t(9.0, 1.9, "Comedor"), s.t(8.0, 5.15, "Recámara 2"), s.t(17.4, 4.45, "Gimnasio"), s.t(3.1, .25, "Jardín"), s.t(-2.6, -.75, "Zacatepec", .38)
    s.t(11.75, 4.4, "Pasillo", .34), s.t(13.85, 1.6, "Muro de\ncontención", .34, C["ink"], 500), s.t(17.9, 1.2, "Plataforma alta", .38, C["ink"], 500)
    for z, t in ((0, "±0.00"), (N1, "+3.24")):
        s.t(9.2 if z == 0 else 9.6, z + .1, t, .32, C["oxido"])
    s.t(19.0, NM + .22, "+2.16", .32, C["oxido"])
    return s.svg("Corte de la casa nueva", -4, -2.2, 22.5, 8.5)


if __name__ == "__main__":
    comprobar()
    os.makedirs(OUT, exist_ok=True)
    for n, f in (("planta-baja", planta_baja), ("medio-nivel", medio_nivel), ("planta-alta", planta_alta), ("corte", corte)):
        with open(os.path.join(OUT, n + ".svg"), "w", encoding="utf-8") as fh:
            fh.write(f())
    a, t = areas()
    with open(os.path.join(OUT, "areas.json"), "w", encoding="utf-8") as fh:
        json.dump({"recintos": a, "totales": t}, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"r": a, "t": t}, ensure_ascii=False))
