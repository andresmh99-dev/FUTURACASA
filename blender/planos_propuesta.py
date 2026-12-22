"""
Lámina P-1 (anteproyecto): tres plantas de la propuesta a escala 1:100 en A2.
Los muros existentes son cortes horizontales del modelo 1:1; lo nuevo usa las
mismas medidas que propuesta_ampliacion.py.

Uso: python blender/planos_propuesta.py   ->  assets/propuesta/planos-propuesta.svg
"""

import os

import bpy

import propuesta_ampliacion as p

OUT = os.path.join(p.ROOT, "assets", "propuesta", "planos-propuesta.svg")
INK, NEW, SOFT, GREEN, WATER, MUTE = "#23272e", "#b4532a", "#f3dfd3", "#dbe5cf", "#cfe0e8", "#7b8088"
o = []


def sections(z):
    segs = []
    for n in ("mesh-0", "mesh-1", "mesh-6", "mesh-7"):
        ob = bpy.data.objects[n]
        me = ob.data
        me.calc_loop_triangles()
        V = [ob.matrix_world @ v.co for v in me.vertices]
        for t in me.loop_triangles:
            q = []
            for a, b in ((0, 1), (1, 2), (2, 0)):
                A, B = V[t.vertices[a]], V[t.vertices[b]]
                if (A.z - z) * (B.z - z) < 0:
                    c = A.lerp(B, (z - A.z) / (B.z - A.z))
                    q.append((c.x, c.y))
            if len(q) == 2:
                segs.append(q)
    return segs


class Plan:
    def __init__(self, ox, title, sub):
        self.ox, self.oy = ox, 268  # mm del origen (0,0) del modelo
        self.text(7.5, -2.6, title, 6.2, INK, w=700)
        self.text(7.5, -3.3, sub, 3.4, MUTE)

    def pt(self, x, y):
        return self.ox + x * 10, self.oy - y * 10

    def rect(self, x0, x1, y0, y1, fill="none", stroke=NEW, sw=.35, dash=""):
        a, b = self.pt(x0, y1)
        d = f' stroke-dasharray="{dash}"' if dash else ""
        o.append(f'<rect x="{a:.2f}" y="{b:.2f}" width="{(x1-x0)*10:.2f}" height="{(y1-y0)*10:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def line(self, x0, y0, x1, y1, c=NEW, sw=.35, dash=""):
        a, b = self.pt(x0, y0)
        e, f = self.pt(x1, y1)
        d = f' stroke-dasharray="{dash}"' if dash else ""
        o.append(f'<line x1="{a:.2f}" y1="{b:.2f}" x2="{e:.2f}" y2="{f:.2f}" stroke="{c}" stroke-width="{sw}"{d}/>')

    def circ(self, x, y, r, fill="none", stroke=NEW, sw=.3):
        a, b = self.pt(x, y)
        o.append(f'<circle cx="{a:.2f}" cy="{b:.2f}" r="{r*10:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def text(self, x, y, s, size=3, c=INK, w=500, rot=0):
        a, b = self.pt(x, y)
        r = f' transform="rotate({rot} {a:.2f} {b:.2f})"' if rot else ""
        for i, ln in enumerate(s.split("\n")):
            o.append(f'<text x="{a:.2f}" y="{b + i*size*1.25:.2f}" font-size="{size}" fill="{c}" font-weight="{w}" text-anchor="middle"{r}>{ln}</text>')

    def walls(self, z, c=INK, sw=.45):
        for a, b in sections(z):
            self.line(*a, *b, c, sw)

    def dim(self, x0, y0, x1, y1):
        d = abs(x1 - x0) + abs(y1 - y0)
        self.line(x0, y0, x1, y1, MUTE, .18)
        for x, y in ((x0, y0), (x1, y1)):
            self.line(x - .08, y - .08, x + .08, y + .08, MUTE, .3)
        if y0 == y1:
            self.text((x0 + x1) / 2, y0 + .08, f"{d:.2f}", 2.6, MUTE)
        else:
            a, b = self.pt(x0 - .08, (y0 + y1) / 2)
            o.append(f'<text x="{a:.2f}" y="{b:.2f}" font-size="2.6" fill="{MUTE}" text-anchor="middle" transform="rotate(-90 {a:.2f} {b:.2f})">{d:.2f}</text>')

    def steps(self, x0, x1, y0, y1, n, along):
        self.rect(x0, x1, y0, y1, "#fff")
        for i in range(1, n):
            t = i / n
            if along == "x":
                self.line(x0 + (x1 - x0) * t, y0, x0 + (x1 - x0) * t, y1, NEW, .2)
            else:
                self.line(x0, y0 + (y1 - y0) * t, x1, y0 + (y1 - y0) * t, NEW, .2)

    def tree(self, x, y, r=1.2):
        self.circ(x, y, r, "rgba(120,150,90,.22)", "#6f8a52")
        self.circ(x, y, .08, "#6f8a52", "#6f8a52")


def street(P):
    P.text(-1.35, 9, "CALLE", 3, MUTE, rot=-90)
    P.text(7.5, -1.55, "CALLE ZACATEPEC", 3, MUTE)
    P.text(8.5, 21.0, "LOTE 9", 3, MUTE)
    P.text(15.6, 10, "LOTE 7", 3, MUTE, rot=-90)


def main():
    bpy.ops.wm.open_mainfile(filepath=p.SRC)

    # 1. Patio y recámaras
    P = Plan(33, "1. Patio y recámaras", "Nivel −2.89 / −3.09")
    P.rect(9.05, 13.60, 12.92, 13.22, GREEN)
    P.rect(13.2, 14.88, .85, 9.4, GREEN, "#9bb083", .2)
    P.rect(9.7, 14.5, 9.4, 12.92, "#ececea", MUTE, .25)
    P.steps(p.PS_X0, p.PS_X1, 13.22 - (p.PS_N - 1) * p.ST_T, 13.22, p.PS_N - 1, "y")
    P.rect(11.75, 13.10, 1.55, 5.75, WATER)
    for x, y in ((13.30, 6.5), (13.70, 3.4)):
        P.tree(x, y)
    P.walls(-2.0)
    for x, y, s in ((6.8, 2.5, "Recámara\nprincipal"), (6.6, 7.1, "Recámara 1"), (6.4, 10.9, "Recámara 2"), (2.9, 3.4, "Vestidor"), (3.0, 7.4, "Sala TV")):
        P.text(x, y, s, 2.9)
    P.text(6.5, 17.2, "Terreno sin excavar\n(plataforma superior)", 3, MUTE)
    P.text(11.6, 11.1, "Terraza", 2.9)
    P.text(11.3, 12.99, "Muro verde", 2.6, NEW, 600)
    P.text(12.43, 3.75, "Espejo de agua", 2.6, NEW, 600, -90)
    P.text(14.32, 11.3, "Escalera al gimnasio", 2.5, NEW, 600, -90)
    P.text(10.4, 7.6, "Patio jardín", 2.9)
    P.dim(9.05, 13.75, 13.60, 13.75)
    P.dim(11.75, 1.2, 13.10, 1.2)
    street(P)

    # 2. Cochera, gimnasio y primera planta
    P = Plan(206, "2. Cochera, gimnasio y primera planta", "Nivel −0.62 (cochera y gimnasio) / +0.15 (casa)")
    P.rect(2.05, 8.92, 13.65, 20.35, "#faf0ea", "none", 0)
    P.rect(p.GX0, p.GX1, p.GY0, p.GY1, SOFT, NEW, .7)
    P.rect(8.92, p.GX1, 13.47, p.GY0, "#fff", NEW, .3)
    P.line(p.GX0, p.GY0, p.GX1, p.GY0, "#3f8f86", .7)
    P.steps(p.ST_X0, p.ST_X1, p.ST_Y0, 20.35, p.ST_N - 1, "x")
    P.rect(12.6, p.GX1, p.ST_Y0, 20.35, "#fff", NEW, .6)
    P.rect(10.3, 12.6, p.ST_Y0, 20.35, "#faf0ea", NEW, .4)
    for y in (15.80, 18.10):
        a, b = P.pt(2.80, y + .93)
        o.append(f'<rect x="{a}" y="{b:.2f}" width="45" height="18.6" rx="5" fill="#fff" stroke="{MUTE}" stroke-width=".3"/>')
        P.text(5.05, y - .1, "Auto", 2.6, MUTE)
    P.rect(2.75, 7.29, 19.88, 20.35, "#fff")
    P.line(1.98, 17.2, 1.98, 20.3, NEW, 1.0)
    P.line(2.16, 14.05, 2.16, 17.2, NEW, 1.0, "2 1")
    P.line(8.985, p.GD_Y0, 8.985, p.GD_Y1, "#fff", 1.6)  # puerta corrediza cochera -> gimnasio
    P.line(8.80, p.GD_Y1, 8.80, p.GD_Y1 + 1.0, NEW, .7)
    P.line(9.08, p.GY0, 10.24, p.GY0, "#fff", 1.0)  # hoja abierta del cancel
    P.line(10.24, p.GY0 + .07, 11.40, p.GY0 + .07, "#3f8f86", .5)
    P.rect(13.95, 14.70, 14.95, 16.65, "#fff", NEW, .2)
    P.rect(12.86, 13.34, 14.9, 16.05, "#fff", NEW, .2)
    P.rect(12.4, 13.6, 17.35, 18.45, "none", NEW, .25)
    P.rect(12.85, 13.15, 16.6, 17.8, "#fff", NEW, .2)
    P.rect(11.0, 11.65, 16.35, 18.15, "none", NEW, .2)
    P.rect(9.6, 11.6, 18.62, 18.95, "#fff", NEW, .2)
    P.walls(0.6)
    P.text(5.4, 16.85, "Cochera techada · 2 autos", 3.1, NEW, 700)
    P.text(5.0, 20.02, "Guardado", 2.4, NEW, 600)
    P.text(11.3, 15.75, "Gimnasio", 3.4, NEW, 700)
    P.text(11.3, 15.35, "27.2 m²", 2.8, NEW, 500)
    P.text(11.6, 13.85, "Andador techado", 2.6, NEW, 600)
    P.text(13.75, 19.8, "½ baño", 2.6, NEW, 600)
    P.text(11.45, 19.7, "Bodega", 2.5, NEW, 600)
    P.text(9.1, 19.7, "Sube", 2.5, NEW, 600)
    P.text(1.55, 18.7, "Celosía corrediza", 2.5, NEW, 600, -90)
    for x, y, s in ((5.2, 11.9, "Studio /\nrecámara"), (5.9, 8.9, "Baño"), (5.5, 5.4, "Cocina"), (4.8, 2.7, "Estancia"), (7.6, 2.7, "Comedor"), (2.95, 12.0, "Acceso"), (8.15, 11.9, "Patio de\nservicio")):
        P.text(x, y, s, 2.8)
    P.text(12, 6.5, "Vacío a patio", 3, MUTE)
    P.dim(p.GX0, 14.65, p.GX1, 14.65)
    P.dim(8.75, p.GY0, 8.75, p.GY1)
    P.dim(2.3, 13.85, 8.92, 13.85)
    street(P)

    # 3. Azotea
    P = Plan(379, "3. Azotea", "Nivel +3.28")
    P.rect(2.10, 8.70, .0, 13.65, "#f4f3f0", MUTE, .3)
    P.rect(2.02, 9.05, 13.65, 20.6, "#f1f0ec", NEW, .4)
    P.rect(2.35, 6.25, 13.95, 20.25, GREEN)
    P.rect(9.05, p.GX1, 12.95, p.GY1 + .06, SOFT, NEW, .7)
    P.rect(p.ST_X1, p.GX1, p.GY1 + .06, 20.35, SOFT, NEW, .3)
    P.steps(p.ST_X0, p.ST_X1, p.ST_Y0, 20.35, p.ST_N - 1, "x")
    P.rect(9.35, 14.55, 15.6, 18.85, "none", NEW, .4, "2 1")
    P.rect(14.08, 14.84, 14.05, 17.65, "#fff", NEW, .3)
    P.rect(9.89, 12.65, 17.79, 18.71, "#fff", NEW, .25)
    P.rect(9.89, 10.81, 16.87, 17.79, "#fff", NEW, .25)
    P.circ(11.75, 17.1, .48, "#fff")
    P.rect(9.15, 13.4, 13.08, 13.48, GREEN)
    for i in range(3):
        P.rect(7.65, 8.70, 14 + i * 1.7, 15.35 + i * 1.7, GREEN)
        for c in range(4):
            x, y = 3.55 + c * 1.17, 1.75 + i * 2.75
            P.rect(x - .565, x + .565, y - 1.10, y + 1.10, "#d5dce8", "#4d6285", .25)
    P.rect(4.9, 6.5, 9.95, 11.45, "#fff", NEW, .3)
    P.circ(5.7, 10.7, .55, "#fff", MUTE)
    P.rect(7.5, 8.7, 9.9, 13.65, "#fff", MUTE, .3, "1.5 1")
    P.text(5.3, 4.7, "12 paneles solares", 3, "#2d3f5e", 700)
    P.text(5.7, 11.75, "Tinaco", 2.6)
    P.text(8.1, 11.7, "Vacío", 2.5, MUTE)
    P.text(4.3, 17.2, "Azotea verde", 3.2, "#4c6333", 700)
    P.text(8.18, 16.3, "Huerto", 2.6, "#4c6333", 600, -90)
    P.text(11.4, 14.5, "Terraza", 3.4, NEW, 700)
    P.text(11.4, 14.1, "35 m²", 2.8, NEW)
    P.text(12.6, 16.1, "Pérgola", 2.7, NEW, 600)
    P.text(14.5, 15.9, "Asador", 2.6, NEW, 600, -90)
    P.text(10.8, 19.7, "Baja", 2.5, NEW, 600)
    P.text(12, 6.5, "Vacío a patio", 3, MUTE)
    P.line(8.95, .0, 14.95, .6, MUTE, .25)
    P.line(14.95, .6, 14.95, 12.95, MUTE, .25)
    P.dim(9.05, 12.6, p.GX1, 12.6)
    street(P)

    body = "\n".join(o)
    head = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 594 420" width="594mm" height="420mm" font-family="Inter, Helvetica, Arial, sans-serif">
<rect width="594" height="420" fill="#fff"/><rect x="8" y="8" width="578" height="404" fill="none" stroke="{INK}" stroke-width=".5"/>
<text x="20" y="27" font-size="9" font-weight="700" fill="{INK}">Propuesta de ampliación · Casa Lote 8, Manzana 147</text>
<text x="20" y="36" font-size="4" fill="{MUTE}">Fraccionamiento México, Morelia, Mich. · Anteproyecto P-1 · Escala 1:100 en A2 · Cotas en metros · No válido para construcción</text>
'''
    foot = [f'<line x1="20" y1="326" x2="574" y2="326" stroke="{INK}" stroke-width=".3"/>']
    cols = [
        ("Simbología", [("line", INK, "Muro del proyecto A-1"), ("box", SOFT, "Obra nueva propuesta"), ("box", GREEN, "Jardín, muro verde y huerto"), ("box", WATER, "Agua")]),
        ("Superficies aproximadas", ["Construcción en A-1: 271.58 m²", "Gimnasio, andador, ½ baño y escalera: 41 m²", "Total propuesto: 313 m²", "Terraza en azotea: 35 m² · Azotea verde: 24 m²", "Patio que sigue abierto: cerca de 73 m² (26 % del lote)"]),
        ("Por validar antes de construir", ["COS, CUS, restricciones y altura con el Municipio", "Losa de cochera con carga de jardín (cálculo estructural)", "Muro de contención existente bajo el gimnasio", "Norte: la A-1 y el topográfico no coinciden", "Colindancia con lotes 7 y 9"]),
    ]
    for i, (t, rows) in enumerate(cols):
        x = 20 + i * 165
        foot.append(f'<text x="{x}" y="338" font-size="4.6" font-weight="700" fill="{INK}">{t}</text>')
        for k, r in enumerate(rows):
            y = 348 + k * 8
            if isinstance(r, tuple):
                foot.append(f'<line x1="{x}" y1="{y-1.3}" x2="{x+9}" y2="{y-1.3}" stroke="{r[1]}" stroke-width=".9"/>' if r[0] == "line"
                            else f'<rect x="{x}" y="{y-4}" width="9" height="5" fill="{r[1]}" stroke="{NEW}" stroke-width=".3"/>')
                foot.append(f'<text x="{x+13}" y="{y}" font-size="3.9" fill="{INK}">{r[2]}</text>')
            else:
                foot.append(f'<text x="{x}" y="{y}" font-size="3.9" fill="{INK}">{r}</text>')
    # Norte según topográfico: el eje largo del lote (hacia Lote 9) apunta N 30° O
    foot.append(f'<g transform="translate(550,362) rotate(30)"><circle r="13" fill="none" stroke="{INK}" stroke-width=".35"/><path d="M0,-13 L4,6 L0,2.5 L-4,6 Z" fill="{INK}"/><text y="-15.5" font-size="5" font-weight="700" text-anchor="middle" fill="{INK}">N</text></g>')
    foot.append(f'<text x="550" y="388" font-size="3.2" text-anchor="middle" fill="{MUTE}">Según levantamiento topográfico</text>')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(head + body + "\n" + "\n".join(foot) + "\n</svg>\n")
    print("Guardado", OUT)


if __name__ == "__main__":
    main()
