"""
Casa nueva N-1 en 3D: estructura de acero, lámina y contenedores.

Usa el entorno de casa_l8_mexico.blend (que NO se modifica), quita la casa A-1 y
levanta la nueva con las medidas de casa_nueva.py.

Uso: python blender/casa_nueva_3d.py
Variables: SHOTS=aerea,jardin  RES=1920x1080  SAMPLES=64  OUT=carpeta
"""

import math
import os
import random

import bpy
import bmesh
from mathutils import Vector

import archviz_assets as av
import casa_nueva as c
import propuesta_ampliacion as p
import render_tour_360 as base

M = p.M
DY, DZ = .60, -3.05                     # origen del topográfico dentro de la escena
Z0, ZM, Z1 = c.N0, c.NM, c.N1
ZV0, ZT0 = 2.80, 3.10                   # viga de entrepiso
ZV1, ZT1 = 5.98, 6.28                   # viga de azotea


def sp(name, x0, x1, y0, y1, z0, z1, mat, bevel=0.0):
    return p.span(name, x0, x1, y0 + DY, y1 + DY, z0 + DZ, z1 + DZ, M[mat], bevel)


def at(x, y, z):
    return (x, y + DY, z + DZ)


def cyl(name, r, h, x, y, z, mat, rot=(0, 0, 0), verts=24):
    return base.add_cyl(name, r, h, at(x, y, z), M[mat], rot, verts)


def boxes(name, items, mat):
    """Muchas cajas en una sola malla (x0, x1, y0, y1, z0, z1)."""
    bm = bmesh.new()
    for x0, x1, y0, y1, z0, z1 in items:
        v = [bm.verts.new(at(x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return p.new_mesh(name, bm, [M[mat]])


# ---------------------------------------------------------------- terreno
def suave(a, b, t):
    t = max(0, min(1, (t - a) / (b - a)))
    return t * t * (3 - 2 * t)


def rasante(x, y, z):
    """La calle poniente a nivel de la plataforma baja y talud a la alta, como en el topográfico."""
    y -= DY
    w = suave(-15, -7, x) * suave(-2.5, .5, y) * (1 - suave(21, 30, y)) * (1 - suave(1.5, 2.5, x))
    if w <= 0:
        return z
    cerca = suave(-3.5, -1.0, x)
    sube = suave(10.8, 15.0, y) * cerca + suave(9.0, 24.0, y) * (1 - cerca)
    return z + w * (DZ - .05 + 2.1 * sube - z)


def terreno():
    viejo = base.terrain_height
    nuevo = lambda x, y: rasante(x, y, viejo(x, y))
    base.terrain_height = p.terrain_height = nuevo
    for n in ("Terreno_Lomas", "Vialidad_Curva", "Zona_Pasto_3D", "Borde_Pasto_Casa"):
        o = bpy.data.objects[n]
        mw, inv = o.matrix_world.copy(), o.matrix_world.inverted()
        for v in o.data.vertices:
            q = mw @ v.co
            # dentro del lote el terreno queda oculto bajo la casa
            if not (q.x > (q.y - DY) * .1 + .2 and 0 < q.y - DY < 20):
                q.z = rasante(q.x, q.y, q.z)
                v.co = inv @ q


CONSERVA = ("Terreno_Lomas", "Vialidad_Curva", "Zona_Pasto_3D", "Borde_Pasto_Casa", "Cordillera_Suave", "Asset_", "Arbol_Principal")


def limpiar():
    for o in list(bpy.data.objects):
        if o.name.startswith(CONSERVA) or (o.type == "LIGHT" and o.data.type == "SUN"):
            continue
        bpy.data.objects.remove(o, do_unlink=True)


def materiales():
    pbr = av.make_pbr_mat
    M["lamina"] = pbr("Lamina_Grafito", (.050, .056, .062), .42, .55, bump_scale=12, bump_strength=.01, color2=(.062, .068, .074), color_noise_scale=3)
    M["oxido"] = pbr("Contenedor_Oxido", (.42, .085, .040), .50, .15, bump_scale=20, bump_strength=.03, color2=(.33, .062, .030), color_noise_scale=4)
    M["panel"] = pbr("Panel_Cemento", (.50, .49, .47), .80, bump_scale=40, bump_strength=.04, color2=(.44, .43, .41), color_noise_scale=2)
    M["blanco"] = pbr("Muro_Interior", (.80, .79, .76), .85)
    M["cedro"] = pbr("Duela_Cedro", (.34, .165, .075), .55, bump_scale=28, bump_strength=.05, color2=(.25, .115, .050), color_noise_scale=7)
    M["zinc"] = pbr("Techo_Claro", (.62, .63, .63), .55, .2)
    M["pasto"] = bpy.data.materials["Pasto_Base"]


# ---------------------------------------------------------------- piezas de acero
def viga(name, x0, x1, y0, y1, z0, h=.30, b=.16):
    """Viga I entre dos puntos sobre un eje."""
    t = .022
    if x1 - x0 > y1 - y0:
        y = (y0 + y1) / 2
        it = [(x0, x1, y - b / 2, y + b / 2, z0, z0 + t), (x0, x1, y - b / 2, y + b / 2, z0 + h - t, z0 + h), (x0, x1, y - .008, y + .008, z0, z0 + h)]
    else:
        x = (x0 + x1) / 2
        it = [(x - b / 2, x + b / 2, y0, y1, z0, z0 + t), (x - b / 2, x + b / 2, y0, y1, z0 + h - t, z0 + h), (x - .008, x + .008, y0, y1, z0, z0 + h)]
    return boxes(name, it, "metal")


def columna(name, x, y, z0, z1, b=.18):
    t = .018
    boxes(name, [(x - b / 2, x + b / 2, y - b / 2, y - b / 2 + t, z0, z1), (x - b / 2, x + b / 2, y + b / 2 - t, y + b / 2, z0, z1), (x - .007, x + .007, y - b / 2, y + b / 2, z0, z1)], "metal")


def muros(name, ms, vs, z0, z1, mat, alturas=None):
    """Extruye los muros de la planta y abre los vanos con su cancel."""
    alturas = alturas or {}
    items, vidrio, marco = [], [], []
    for x0, y0, x1, y1 in ms:
        h = x1 - x0 > y1 - y0
        cortes = []
        for v in vs:
            if v[0] < x1 - 1e-6 and v[2] > x0 + 1e-6 and v[1] < y1 - 1e-6 and v[3] > y0 + 1e-6:
                cortes.append((v[0], v[2], v) if h else (v[1], v[3], v))
        a = x0 if h else y0
        fin = x1 if h else y1
        pon = lambda s, e, za, zb, L=items, g=0: e - s > 1e-4 and L.append((s, e, y0 + g, y1 - g, za, zb) if h else (x0 + g, x1 - g, s, e, za, zb))
        for s, e, v in sorted(cortes, key=lambda q: q[0]):
            s, e = max(s, a), min(e, fin)
            pon(a, s, z0, z1)
            bajo, alto = alturas.get(v, (0, 2.45))
            if v[4] == "a":
                bajo, alto = 0, z1 - z0
            pon(s, e, z0, z0 + bajo)
            pon(s, e, z0 + alto, z1)
            if v[4] == "v":
                pon(s, e, z0 + bajo, z0 + alto, vidrio, .068)
                n = max(1, round((e - s) / 1.25))
                for i in range(n + 1):
                    q = s + (e - s - .045) * i / n
                    pon(q, q + .045, z0 + bajo, z0 + alto, marco, .04)
                pon(s, e, z0 + bajo, z0 + bajo + .05, marco, .04)
                pon(s, e, z0 + alto - .05, z0 + alto, marco, .04)
            a = e
        pon(a, fin, z0, z1)
    boxes(name, items, mat)
    if vidrio:
        boxes(name + "_vidrio", vidrio, "glass")
        boxes(name + "_marco", marco, "metal")


def acanalado(name, cara, a, b, z0, z1, vanos, mat, eje, signo, paso=.20, ancho=.10, fondo=.035):
    """Nervaduras verticales de lámina sobre una fachada, saltando los vanos (desde, hasta, z bajo, z alto)."""
    it, n = [], int((b - a) / paso)
    for i in range(n):
        s = a + (b - a) * (i + .5) / n - ancho / 2
        tramos = [(z0, z1)]
        for v0, v1, za, zb in vanos:
            if s + ancho > v0 and s < v1:
                tramos = [(z0, za), (zb, z1)]
        for za, zb in tramos:
            if zb - za > .05:
                f = sorted((cara, cara + signo * fondo))
                it.append((s, s + ancho, f[0], f[1], za, zb) if eje == "x" else (f[0], f[1], s, s + ancho, za, zb))
    boxes(name, it, mat)


# ---------------------------------------------------------------- casa
def planta_baja():
    boxes("Firme", [(1.30, 6.95, 1.20, 12.50, -.25, 0), (6.95, 14.97, 6.20, 12.50, -.25, 0)], "floor")
    alt = {v: (0, 2.55) for v in c.PB_VANOS}
    muros("PB", c.PB_MUROS, c.PB_VANOS, 0, ZV0, "panel", alt)
    # acabado interior claro
    sp("Int_N", 8.05, 14.82, 11.085, 11.098, 0, ZV0, "blanco")
    sp("Int_E", 14.80, 14.818, 6.35, 11.10, 0, ZV0, "blanco")
    sp("Int_W", 1.452, 1.47, 1.35, 5.75, 0, ZV0, "cedro")
    sp("Int_Coch", 6.95, 6.965, 7.10, 11.30, 0, ZV0, "cedro")
    # puerta principal y portón de lamas
    sp("Puerta", 1.32, 1.40, 5.98, 7.02, 0, 2.55, "cedro", .01)
    sp("Puerta_Jal", 1.24, 1.28, 6.80, 6.84, .6, 1.9, "metal")
    boxes("Porton", [(1.33, 1.38, 7.42 + i * .12, 7.50 + i * .12, .06, 2.52) for i in range(40)], "cedro")
    boxes("Fach_Cedro", [(1.27, 1.30, 5.0 + i * .11, 5.09 + i * .11, 0, 2.78) for i in range(9)], "cedro")
    p.add_car("Auto_1", 4.05, 8.55 + DY, DZ, M["paint_a"])
    # cocina y comedor
    sp("Isla", 12.15, 13.10, 7.10, 9.70, 0, .88, "charcoal")
    sp("Isla_Cub", 12.10, 13.15, 7.05, 9.75, .88, .93, "marble", .006)
    sp("Mueble_E", 14.17, 14.80, 6.60, 9.90, 0, .90, "wood"), sp("Cub_E", 14.15, 14.80, 6.58, 9.92, .90, .93, "marble")
    sp("Mueble_N", 9.70, 13.75, 10.45, 11.08, 0, 2.45, "wood")
    boxes("Juntas_N", [(10.35 + i * .68, 10.356 + i * .68, 10.445, 10.45, .05, 2.42) for i in range(5)], "metal")
    sp("Mesa", 8.75, 10.85, 7.20, 8.20, .71, .75, "dark_wood", .01)
    for x in (9.0, 10.6):
        sp(f"Mesa_P{x}", x - .04, x + .04, 7.35, 8.05, 0, .71, "metal")
    for i in range(3):
        for y, r in ((6.92, math.pi), (8.48, 0)):
            av.add_sculpted_dining_chair(f"Silla_{i}_{y}", at(9.13 + i * .68, y, 0), r, M["cream"], M["wood"])
    for i in range(3):
        cyl(f"Lamp_{i}", .11, .22, 9.2 + i * .6, 7.7, 1.75, "metal"), cyl(f"Lamp_c{i}", .006, .95, 9.2 + i * .6, 7.7, 2.33, "metal")
        cyl(f"Lamp_l{i}", .085, .02, 9.2 + i * .6, 7.7, 1.635, "led")
    # sala
    cj = lambda n, s, x, y, z, m: av.add_tailored_cushion(n, s, at(x, y, z), M[m])
    sp("Sofa_b", 2.0, 2.95, 1.75, 4.60, .10, .28, "taupe", .03), sp("Sofa_r", 2.0, 2.22, 1.75, 4.60, .28, .74, "taupe", .06)
    for i in range(3):
        cj(f"Sofa_a{i}", (.76, .92, .20), 2.60, 2.24 + i * .94, .37, "cream"), cj(f"Sofa_c{i}", (.20, .80, .44), 2.33, 2.24 + i * .94, .62, "olive" if i == 1 else "cream")
    sp("Tapete", 2.4, 5.6, 1.7, 4.9, .001, .014, "rug")
    cyl("Mesa_c", .50, .05, 4.1, 3.3, .36, "dark_wood", verts=48), cyl("Mesa_cp", .22, .34, 4.1, 3.3, .17, "dark_wood")
    for k, y in enumerate((2.4, 4.1)):
        av.add_rattan_tub_chair(f"Sillon_{k}", at(5.55, y, .01), math.pi / 2, M["cream"], bpy.data.materials["Rattan_Tejido"], M["wood"])
    # escalera de acero: peraltes abiertos
    boxes("Escalones", [(c.ESC_X + i * c.HUELLA, c.ESC_X + (i + 1) * c.HUELLA + .03, 11.27, 12.33, (i + 1) * .18 - .05, (i + 1) * .18) for i in range(11)]
          + [(c.ESC_D0, c.ESC_D1, 11.27, 12.33, ZM - .05, ZM)]
          + [(c.ESC_D1 + i * c.HUELLA, c.ESC_D1 + (i + 1) * c.HUELLA + .03, 11.27, 12.33, ZM + (i + 1) * .18 - .05, ZM + (i + 1) * .18) for i in range(5)], "cedro")
    for n, x, y, e, a, b in (("Sala", 4.1, 3.4, 110, 3, 3), ("Comedor", 9.8, 7.9, 110, 2, 2), ("Cocina", 12.7, 8.8, 90, 2, 2), ("Entrada", 4.5, 6.5, 40, 3, .5), ("Cochera", 4.1, 9.8, 70, 3, 3)):
        base.add_area_light(f"Luz_{n}", at(x, y, ZV0 - .08), (0, 0, 0), e, a, b, (1, .84, .64))


def planta_alta():
    boxes("Losacero", [(1.30, 6.95, .20, 12.50, ZT0, Z1), (6.95, c.ESC_X, 5.60, 12.50, ZT0, Z1), (c.ESC_X, c.ESC_X1, 5.60, 11.20, ZT0, Z1), (c.ESC_X1, 14.97, 5.60, 12.50, ZT0, Z1)], "zinc")
    boxes("Piso_PA", [(1.45, 6.80, .35, 12.35, Z1, Z1 + .012), (6.80, 14.82, 5.75, 11.2, Z1, Z1 + .012)], "wood")
    boxes("Plafon_PB", [(1.35, 6.90, 1.25 + i * .15, 1.38 + i * .15, ZV0 - .02, ZV0) for i in range(30)] + [(7.0, 14.9, 6.25 + i * .15, 6.38 + i * .15, ZV0 - .02, ZV0) for i in range(32)], "cedro")
    # plafón de los volados
    boxes("Plafon_Vol", [(1.35, 6.90, .24 + i * .15, .37 + i * .15, ZV0 + .06, ZV0 + .09) for i in range(6)] + [(6.98, 14.95, 5.02 + i * .15, 5.15 + i * .15, ZV0 + .06, ZV0 + .09) for i in range(8)], "cedro")
    sills = {}
    for v in c.PA_VANOS:
        if v[4] == "v":
            sills[v] = (0, 2.45)
    for v in ((1.30, 5.40, 1.45, 6.60, "v"), (1.30, 8.20, 1.45, 9.40, "v"), (1.80, 12.35, 3.20, 12.50, "v")):
        sills[v] = (1.25, 2.10)
    for v in ((4.10, 12.35, 6.60, 12.50, "v"), (8.40, 12.35, 13.60, 12.50, "v")):
        sills[v] = (.90, 2.45)
    ext = [m for m in c.PA_MUROS if m in ((1.30, .20, 6.95, .35), (1.30, .20, 1.45, 12.50), (6.80, .20, 6.95, 5.75), (6.80, 5.60, 14.97, 5.75), (14.82, 5.60, 14.97, 12.50), (1.30, 12.35, 14.97, 12.50))]
    muros("PA_ext", ext, c.PA_VANOS, Z1, ZV1, "lamina", sills)
    muros("PA_int", [m for m in c.PA_MUROS if m not in ext], c.PA_VANOS, Z1, ZV1, "blanco")
    boxes("PA_forro", [(1.45, 1.46, .35, 5.35, Z1, ZV1), (14.80, 14.82, 5.75, 10.0, Z1, ZV1)], "blanco")
    pick = lambda y0, eje: [((v[0], v[2]) if eje == "x" else (v[1], v[3])) + (Z1 + sills[v][0], Z1 + sills[v][1]) for v in c.PA_VANOS if v in sills and abs((v[1] if eje == "x" else v[0]) - y0) < .01]
    z1 = ZT1 + .10
    acanalado("Lam_S1", .20, 1.30, 6.95, Z1, z1, pick(.20, "x"), "lamina", "x", -1)
    acanalado("Lam_S2", 5.60, 6.95, 14.97, Z1, ZV1, pick(5.60, "x"), "lamina", "x", -1)
    acanalado("Lam_O", 1.30, .20, 12.50, Z1, z1, pick(1.30, "y"), "lamina", "y", -1)
    acanalado("Lam_E1", 6.95, .20, 5.60, Z1, z1, pick(6.80, "y"), "lamina", "y", 1)
    acanalado("Lam_E2", 14.97, 5.60, 12.50, Z1, z1, [], "lamina", "y", 1)
    acanalado("Lam_N", 12.50, 1.30, 14.97, Z1, z1, pick(12.35, "x"), "lamina", "x", 1)
    boxes("Pretil", [(1.30, 6.95, .20, .32, ZV1, z1), (1.30, 1.42, .20, 12.5, ZV1, z1), (6.83, 6.95, .2, 5.0, ZV1, z1), (14.85, 14.97, 5.0, 12.5, ZV1, z1), (1.30, 14.97, 12.38, 12.5, ZV1, z1), (6.83, 14.97, 4.98, 5.02, ZT1, z1)], "lamina")
    # estructura a la vista
    for z in (ZV0, ZV1):
        viga(f"V_S_{z}", 6.95, 14.97, 5.0, 5.0, z)
        for x in (7.03, 10.92, 14.89):
            viga(f"V_vol_{z}_{x}", x, x, 5.0, 6.3, z)
    for x in (1.40, 6.85):
        viga(f"V_L_{x}", x, x, .20, 5.6, ZV0 + .02)
    viga("V_Fr", 1.30, 6.95, .28, .28, ZV0 + .02)
    for x, y in ((6.86, 1.28), (1.39, 1.28), (7.04, 6.28), (10.92, 6.12), (14.88, 6.28)):
        columna(f"C_{x}_{y}", x, y, 0, ZV0 + .05)
    for x in (7.05, 10.92, 14.88):
        columna(f"C1_{x}", x, 5.08, ZT0, ZV1, .14)
    # balcón corrido de 60 cm frente a recámaras 2 y 3
    sp("Balcon", 6.95, 14.97, 5.0, 5.6, ZT0, Z1 - .02, "zinc")
    boxes("Bar", [(6.98, 14.95, 5.03, 5.06, Z1 + 1.0, Z1 + 1.05)] + [(7.0 + i * .11, 7.012 + i * .11, 5.038, 5.050, Z1, Z1 + 1.0) for i in range(73)], "metal")
    # recámaras visibles
    mats = {"cream_fabric": M["cream"], "dark_wood": M["dark_wood"], "white_linen": M["white"], "taupe": M["taupe"], "wood": M["wood"], "dark_metal": M["metal"], "led": M["led"]}
    base.add_luxury_bed("Cama_P", at(2.65, 2.2, Z1 + .012), mats, M["olive"], -math.pi / 2, 1.9)
    base.add_luxury_bed("Cama_2", at(8.25, 7.3, Z1 + .012), mats, M["charcoal"], -math.pi / 2, 1.5)
    base.add_luxury_bed("Cama_3", at(13.70, 7.3, Z1 + .012), mats, M["olive"], math.pi / 2, 1.5)
    for n, x, y, e in (("RP", 4.1, 2.4, 60), ("R2", 8.9, 7.8, 50), ("R3", 12.9, 7.8, 50), ("Pas", 11, 11.4, 40), ("Fam", 5.2, 10, 50)):
        base.add_area_light(f"Luz_{n}", at(x, y, ZV1 - .06), (0, 0, 0), e, 1.6, 1.6, (1, .84, .64))
    # azotea: losa, paneles y tinaco
    boxes("Azotea", [(1.30, 6.95, .20, 12.50, ZT1 - .06, ZT1), (6.95, 14.97, 5.0, 12.50, ZT1 - .06, ZT1)], "zinc")
    boxes("Plafon_PA", [(1.45, 6.80, .35, 12.35, ZV1 - .02, ZV1), (6.80, 14.82, 5.05, 12.35, ZV1 - .02, ZV1)], "blanco")
    for r in range(2):
        for k in range(6):
            o = p.add_box(f"PV_{r}_{k}", (1.10, 1.95, .04), at(8.3 + k * 1.14, 7.1 + r * 2.6, ZT1 + .42), M["pv"], rot=(math.radians(17), 0, 0))
        boxes(f"PV_s{r}", [(7.8 + k * 2.2, 7.84 + k * 2.2, 7.95 + r * 2.6, 7.99 + r * 2.6, ZT1, ZT1 + .68) for k in range(4)], "alum")
    boxes("Domo", [(3.7, 4.9, 5.4, 6.6, ZT1, ZT1 + .22)], "metal"), boxes("Domo_v", [(3.76, 4.84, 5.46, 6.54, ZT1 + .22, ZT1 + .24)], "black_glass")
    boxes("Tinaco", [(2.0 + i * .1, 2.04 + i * .1, 10.0, 10.03, ZT1, ZT1 + 1.5) for i in range(17)] + [(2.0, 2.03, 10.0 + i * .1, 10.04 + i * .1, ZT1, ZT1 + 1.5) for i in range(17)]
          + [(2.0 + i * .1, 2.04 + i * .1, 11.65, 11.68, ZT1, ZT1 + 1.5) for i in range(17)] + [(3.65, 3.68, 10.0 + i * .1, 10.04 + i * .1, ZT1, ZT1 + 1.5) for i in range(17)], "metal")


def medio_nivel(agave, reed):
    # plataforma alta con el muro de contención que ya existe
    bm = bmesh.new()
    q = list(c.PLAT_ALTA.exterior.coords)[:-1]
    lo, hi = [bm.verts.new(at(x, y, -.3)) for x, y in q], [bm.verts.new(at(x, y, ZM - .06)) for x, y in q]
    bm.faces.new(hi)
    for i in range(len(q)):
        j = (i + 1) % len(q)
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    p.new_mesh("Plataforma", bm, [M["panel"]])
    sp("Contencion", 1.30, 15.05, 12.70, 13.0, -.3, ZM - .02, "panel")
    boxes("Deck", [(2.25, 15.0, 13.0 + i * .145, 13.137 + i * .145, ZM - .05, ZM) for i in range(30)], "deck")
    boxes("Puente", [(c.ESC_D0 + .1, c.ESC_D1 - .1, 12.3, 13.02, ZM - .06, ZM)], "deck")
    # contenedores de 20 pies
    H = c.CONT[2]
    z0, z1 = ZM + .10, ZM + .10 + H
    alt = {v: (.15, 2.45) for v in c.NM_VANOS}
    muros("Cont", c.NM_MUROS, c.NM_VANOS, z0, z1, "oxido", alt)
    L, W = c.CONT[0], c.CONT[1]
    for i, (x, y) in enumerate(c.CONTENEDORES):
        sp(f"Cont_piso{i}", x, x + L, y, y + W, z0 - .02, z0 + .12, "rubber" if i else "wood")
        sp(f"Cont_techo{i}", x, x + L, y, y + W, z1 - .08, z1, "oxido")
        it = [(x + .15 + k * .28, x + .29 + k * .28, y + .1, y + W - .1, z1, z1 + .03) for k in range(21)]
        for xx in (x, x + L):
            for yy in (y, y + W):
                it.append((xx - .02 if xx == x else xx - .16, xx + .16 if xx == x else xx + .02, yy - .02 if yy == y else yy - .16, yy + .16 if yy == y else yy + .02, z0 - .02, z1 + .02))
        for zz in (z0 - .02, z1 - .10):
            it += [(x, x + L, y - .02, y + .06, zz, zz + .14), (x, x + L, y + W - .06, y + W + .02, zz, zz + .14), (x - .02, x + .06, y, y + W, zz, zz + .14), (x + L - .06, x + L + .02, y, y + W, zz, zz + .14)]
        boxes(f"Cont_marco{i}", it, "oxido")
    vz = (z0 + .15, z0 + 2.45)
    kw = dict(paso=.28, ancho=.15, fondo=.036)
    acanalado("CN_s1", 17.36, 2.45, 8.22, z0 + .1, z1 - .1, [(2.90, 6.30, *vz), (7.10, 7.85, *vz)], "oxido", "x", -1, **kw)
    acanalado("CN_o1", 2.30, 17.5, 19.66, z0 + .1, z1 - .1, [(17.90, 19.30, *vz)], "oxido", "y", -1, **kw)
    acanalado("CN_e1", 8.36, 17.5, 19.66, z0 + .1, z1 - .1, [], "oxido", "y", 1, **kw)
    acanalado("CN_o2", 8.76, 15.06, 19.66, z0 + .1, z1 - .1, [(15.50, 16.90, *vz)], "oxido", "y", -1, **kw)
    acanalado("CN_s2", 14.92, 8.9, 14.68, z0 + .1, z1 - .1, [(9.10, 14.50, *vz)], "oxido", "x", -1, **kw)
    acanalado("CN_e2", 14.82, 15.06, 19.66, z0 + .1, z1 - .1, [], "oxido", "y", 1, **kw)
    acanalado("CN_n1", 19.80, 2.45, 8.22, z0 + .1, z1 - .1, [], "oxido", "x", 1, **kw)
    acanalado("CN_n2", 19.80, 8.9, 14.68, z0 + .1, z1 - .1, [], "oxido", "x", 1, **kw)
    sp("Puerta_Bano", 7.12, 7.83, 17.38, 17.43, z0 + .12, z0 + 2.45, "cedro")
    # estudio y gimnasio
    sp("Escritorio", 2.55, 5.60, 19.05, 19.68, z0 + .84, z0 + .88, "wood"), av.add_sculpted_dining_chair("Silla_E", at(3.9, 18.6, z0 + .12), math.pi, M["cream"], M["wood"])
    sp("Libros", 5.95, 6.60, 17.75, 19.6, z0 + .12, z0 + 2.3, "wood")
    sp("Espejo", 14.70, 14.715, 15.4, 19.4, z0 + .3, z0 + 2.4, "mirror")
    for i, x in enumerate((9.5, 10.7)):
        sp(f"Cam_b{i}", x - .38, x + .38, 17.95, 19.6, z0 + .14, z0 + .32, "charcoal", .03)
        boxes(f"Cam_r{i}", [(x - .40, x - .34, 19.3, 19.4, z0 + .3, z0 + 1.45), (x + .34, x + .40, 19.3, 19.4, z0 + .3, z0 + 1.45), (x - .40, x + .40, 19.25, 19.38, z0 + 1.4, z0 + 1.55)], "metal")
    sp("Banca", 12.4, 12.7, 17.9, 19.2, z0 + .52, z0 + .60, "charcoal", .02), sp("Banca_p", 12.5, 12.6, 18.0, 19.1, z0 + .12, z0 + .52, "metal")
    boxes("Rack", [(11.9, 11.97, 18.9, 18.97, z0 + .12, z0 + 2.2), (13.13, 13.2, 18.9, 18.97, z0 + .12, z0 + 2.2), (11.7, 13.4, 18.85, 18.88, z0 + 1.2, z0 + 1.23)], "metal")
    for x in (11.8, 13.3):
        cyl(f"Disco{x}", .22, .06, x, 18.865, z0 + 1.215, "tire", (0, math.pi / 2, 0))
    sp("Tapete_g1", 9.3, 11.1, 15.5, 16.2, z0 + .12, z0 + .135, "olive"), sp("Tapete_g2", 11.6, 13.4, 15.5, 16.2, z0 + .12, z0 + .135, "accent")
    # pérgola y paso techado
    zp = ZM + 2.75
    for x in (3.05, 8.40):
        columna(f"Perg_{x}", x, 14.45, ZM, zp, .12), viga(f"PergL_{x}", x, x, 14.40, 17.34, zp, .16, .10)
    viga("Perg_F", 3.0, 8.45, 14.45, 14.45, zp, .16, .10)
    boxes("Perg_lamas", [(3.12, 8.34, 14.55 + i * .17, 14.61 + i * .17, zp + .03, zp + .14) for i in range(16)], "cedro")
    boxes("Paso", [(8.76, 14.95, 12.55, 14.90, zp + .10, zp + .14)], "zinc")
    boxes("Paso_v", [(8.76 + i * 2.05, 8.82 + i * 2.05, 12.5, 14.9, zp, zp + .10) for i in range(4)], "metal")
    # sala exterior y asador
    cj = lambda n, s, x, y, z, m: av.add_tailored_cushion(n, s, at(x, y, z), M[m])
    sp("Ext_b", 3.3, 4.15, 14.7, 16.95, ZM + .06, ZM + .28, "wood", .01), sp("Ext_b2", 4.15, 6.1, 16.1, 16.95, ZM + .06, ZM + .28, "wood", .01)
    for i, (x, y) in enumerate(((3.72, 15.15), (3.72, 15.95), (3.72, 16.55), (4.6, 16.52), (5.5, 16.52))):
        cj(f"Ext_a{i}", (.80, .80 if i < 2 else .74, .18), x, y, ZM + .37, "cream")
    for i, (x, y, m) in enumerate(((3.45, 15.1, "accent"), (3.45, 15.9, "cream"), (4.6, 16.8, "olive"), (5.5, 16.8, "cream"))):
        cj(f"Ext_c{i}", (.18, .55, .40) if i < 2 else (.55, .18, .40), x, y, ZM + .60, m)
    cyl("Ext_m", .42, .05, 5.1, 15.3, ZM + .36, "slate", verts=40), cyl("Ext_mp", .16, .33, 5.1, 15.3, ZM + .17, "slate")
    sp("Asador", 3.2, 6.2, 13.08, 13.65, ZM, ZM + .88, "panel"), sp("Asador_c", 3.15, 6.25, 13.05, 13.70, ZM + .88, ZM + .93, "slate"), sp("Asador_t", 4.0, 4.8, 13.12, 13.55, ZM + .93, ZM + 1.12, "alum", .03)
    # celosía hacia la calle
    boxes("Celosia", [(1.42 + (13.1 + i * .16 - 13) * .1, 1.50 + (13.1 + i * .16 - 13) * .1, 13.1 + i * .16, 13.16 + i * .16, ZM - .05, ZM + 1.9) for i in range(42)], "cedro")
    rng = random.Random(4)
    for i in range(14):
        p.copy_of(reed if i % 3 else agave, f"PlM_{i}", at(1.98 + (i * .44) * .06, 13.3 + i * .44, ZM - .05), rng.uniform(0, 6), rng.uniform(.45, .7))
    base.add_area_light("Luz_Gym", at(11.8, 17.3, z1 - .12), (0, 0, 0), 130, 4, 3, (1, .90, .76))
    base.add_area_light("Luz_Est", at(4.4, 18.5, z1 - .12), (0, 0, 0), 55, 2.5, 1, (1, .84, .64))
    base.add_area_light("Luz_Perg", at(5.6, 15.9, zp - .03), (0, 0, 0), 45, 4, .1, (1, .80, .55))


def jardin(agave, reed):
    rng = random.Random(3)
    # césped, terraza a nivel de la casa y espejo de agua
    sp("Cesped", 6.95, 14.97, .15, 4.6, -.10, -.03, "pasto")
    boxes("Deck_J", [(6.98, 14.95, 4.55 + i * .145, 4.687 + i * .145, -.06, -.005) for i in range(11)], "deck")
    sp("Agua_b", 7.30, 8.40, .50, 3.95, -.08, .04, "slate", .01), sp("Agua", 7.38, 8.32, .58, 3.87, .035, .045, "water")
    for i in range(4):
        sp(f"Paso_{i}", 9.0 + i * 1.02, 9.85 + i * 1.02, 3.5, 4.2, -.04, .0, "paver", .01)
    # barda: base de concreto y lamas; hacia el Lote 7 ya hay muro
    sp("Barda_S", 6.95, 15.07, 0, .14, -.6, .75, "panel")
    boxes("Barda_l", [(7.0 + i * .115, 7.06 + i * .115, .04, .10, .75, 2.2) for i in range(70)], "cedro")
    sp("Barda_E", 14.97, 15.12, 0, 6.2, -.6, 2.2, "panel")
    sp("Barda_E2", 14.98, 15.12, 12.5, 20.0, ZM - .5, ZM + 1.0, "panel")
    sp("Barda_N", 2.01, 15.12, 19.86, 20.0, ZM - .5, ZM + 1.0, "panel")
    pts = []
    while len(pts) < 9000:
        y, z = rng.uniform(.3, 6.0), rng.uniform(0, 2.15)
        if rng.random() < .55 + .4 * math.sin(y * 1.9) - .16 * z:
            pts.append(at(14.95 - rng.uniform(0, .14), y, z))
    p.foliage("Trep_E", pts, .08, [M["leaf_dark"], M["leaf_light"]], M["bugambilia"], .05, 9)
    for i in range(13):
        p.copy_of(reed if i % 4 else agave, f"PlS_{i}", at(8.9 + i * .46, .45 + rng.uniform(-.1, .15), -.04), rng.uniform(0, 6), rng.uniform(.6, .95))
    for i in range(5):
        p.shrub(f"Arb_{i}", 14.45, 1.3 + i * .75 + DY, DZ - .05, .32, .55, 800, M["blossom"], .05, 40 + i)
    # el árbol del modelo pasa al centro del jardín
    bk = bpy.data.objects["Arbol_Principal_bark"]
    vs = [bk.matrix_world @ v.co for v in bk.data.vertices]
    zmin = min(v.z for v in vs)
    pie = [v for v in vs if v.z < zmin + .2]
    fx, fy = sum(v.x for v in pie) / len(pie), sum(v.y for v in pie) / len(pie)
    for o in bpy.data.objects:
        if o.name.startswith("Arbol_Principal"):
            o.location += Vector((12.9 - fx, 2.3 + DY - fy, DZ - .1 - zmin))
    for k, (x, y) in enumerate(((9.3, 5.25), (10.7, 5.25))):
        av.add_rattan_tub_chair(f"SillJ_{k}", at(x, y, 0), .5 if k == 0 else -.5, M["cream"], bpy.data.materials["Rattan_Tejido"], M["wood"])
    cyl("MesaJ", .26, .42, 10.0, 5.15, .21, "slate")


def frente(agave, reed):
    p.street(agave, reed)
    for o in list(bpy.data.objects):
        if o.name.startswith("FrentePte") or o.name.startswith("Luz_FrentePte") or o.name.startswith("Jac_Pte"):
            bpy.data.objects.remove(o, do_unlink=True)
    # la banqueta termina en el acceso de autos
    bq = bpy.data.objects["Banqueta"]
    bm = bmesh.new()
    bm.from_mesh(bq.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().x < 0 and f.calc_center_median().y - DY > 7.3], context="FACES")
    bm.to_mesh(bq.data)
    bm.free()
    # el pasto se retira del acceso
    z = bpy.data.objects["Zona_Pasto_3D"]
    for ob in (z, bpy.data.objects["Borde_Pasto_Casa"]):
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        mw = ob.matrix_world
        f = [q for q in bm.faces if -4.2 < (mw @ q.calc_center_median()).x < 2.4 and 5.6 < (mw @ q.calc_center_median()).y - DY < 13.2]
        bmesh.ops.delete(bm, geom=f, context="FACES")
        bm.to_mesh(ob.data)
        bm.free()
    boxes("Acceso_auto", [(-3.6, 1.30, 7.3, 12.45, -.20, -.02)], "concrete")
    boxes("Acceso_pie", [(-3.2 + i * .75, -2.55 + i * .75, 5.95, 7.05, -.15, .0) for i in range(6)], "paver")
    boxes("Tierra_O", [(.05 + i * .1, 1.30, i * 1.0, i * 1.0 + 1.0, -.3, -.03) for i in range(6)], "soil")
    sp("Muro_O", .9, 1.35, 12.5, 13.0, -.4, ZM + .1, "panel")
    boxes("Muro_plat", [(1.18 + i * .1, 1.36 + i * .1, 13.0 + i, 14.0 + i, -.4, ZM + .02) for i in range(7)], "panel")
    rng = random.Random(6)
    for i in range(12):
        y = .5 + i * .43
        p.copy_of(reed if i % 3 else agave, f"PlO_{i}", at(.1 + y * .1 + rng.uniform(.25, .75), y, -.04), rng.uniform(0, 6), rng.uniform(.6, .95))
    av.add_botanical_tree("Jac_O", at(-.55, 4.2, -.1), .95, M["bark"], M["leaf_dark"], M["leaf_light"], M["jacaranda"], seed=97, with_blossoms=True, leaf_density=.8)
    for i, y in enumerate((1.5, 5.4)):
        base.add_area_light(f"Luz_O{i}", at(.5, y, .12), (math.pi, .2, 0), 9, .5, .06, (1, .78, .45))


CAMS = {
    "aerea": ((27.5, -9.5, 15.5), (7.6, 9.8, -.6), 32),
    "esquina": ((-10.2, -8.6, -.9), (5.6, 7.0, .35), 27),
    "jardin": (at(10.5, .55, 1.60), at(8.9, 6.6, 1.95), 15),
    "terraza": (at(8.0, 13.35, ZM + 1.65), at(4.7, 17.6, ZM + 1.25), 17),
}
EXPO = {"jardin": -1.55, "terraza": -1.0}


def main():
    bpy.ops.wm.open_mainfile(filepath=p.SRC)
    p.load_materials()
    p.tune_look()
    limpiar()
    materiales()
    terreno()
    agave, reed = p.make_agave(), p.make_reed()
    planta_baja()
    planta_alta()
    medio_nivel(agave, reed)
    jardin(agave, reed)
    frente(agave, reed)
    p.CAMS, p.EXPO = CAMS, EXPO
    os.environ.setdefault("OUT", c.OUT)
    os.environ.setdefault("SHOTS", ",".join(CAMS))
    p.render()


if __name__ == "__main__":
    main()
