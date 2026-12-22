"""
Propuesta de ampliación — Casa Lote 8, Manzana 147, Fracc. México, Morelia.

Parte del modelo 1:1 del proyecto (casa_l8_mexico.blend, que NO se modifica) y agrega:
  - Cochera techada para 2 autos con celosía corrediza, guardado y cargador eléctrico
  - Gimnasio con medio baño y bodega sobre la terraza vacía al fondo de la cochera
  - Escalera a la azotea, terraza con pérgola y asador, azotea verde y paneles solares
  - Patio con espejo de agua, muro verde y la escalera de la Lámina A-1
  - Interiores completos según la A-1 (interiores.py)
  - Jardín exterior, banqueta y rampa de acceso

Uso:
  python blender/propuesta_ampliacion.py                    (con el paquete bpy)
  blender -b --python blender/propuesta_ampliacion.py
Variables: SHOTS=aerea,cochera  RES=1920x1080  SAMPLES=96  OUT=carpeta  SAVE=0  STAGE=actual
"""

import math
import os
import random
import sys

import bpy  # antes que bmesh: el paquete bpy lo registra
import bmesh
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import archviz_assets as av
import interiores
import render_tour_360 as base
from render_tour_360 import add_area_light, add_box, add_cyl, terrain_height

ROOT = os.path.dirname(HERE)
SRC = os.path.join(HERE, "casa_l8_mexico.blend")
DST = os.path.join(HERE, "casa_l8_propuesta.blend")

# Niveles del proyecto (m)
ZP, ZC, ZS, ZT = base.Z_PATIO, base.Z_COCHERA, base.Z_SALA, base.Z_TECHO
ZR = 3.28  # nivel superior de losa de azotea

# Medidas de la propuesta (m). x: calle -> lote 7, y: calle Zacatepec -> lote 9
Y0, Y1 = 13.65, 20.35            # plataforma superior, paño interior
GX0, GX1 = 9.05, 14.90           # gimnasio
GY0, GY1 = 14.45, 19.10
ST_X0, ST_N, ST_T, ST_Y0 = 7.90, 22, 0.28, 19.20   # escalera a azotea
ST_X1 = ST_X0 + (ST_N - 1) * ST_T
GD_Y0, GD_Y1, GD_H = 16.45, 17.45, 2.25          # puerta cochera -> gimnasio
PS_X0, PS_X1, PS_N = 13.75, 14.88, 14               # escalera al patio (A-1)

M = {}


# ---------------------------------------------------------------- utilidades
def load_materials():
    names = {
        "stucco": "Estuco_Blanco", "floor": "Piso_Microcemento", "paver": "Andador_Concreto",
        "slate": "Deck_Pizarra", "wood": "Madera_Roble", "dark_wood": "Madera_Nogal",
        "metal": "Metal_Negro", "alum": "Aluminio_Inox", "chrome": "Cromo", "glass": "Vidrio_ArchViz",
        "black_glass": "Vidrio_Negro", "cream": "Tela_Crema", "taupe": "Cojin_Taupe", "olive": "Cojin_Olivo",
        "marble": "Marmol_Calacatta", "gravel": "Grava_Patio", "rock": "Roca_Volcanica", "bark": "Corteza",
        "leaf_dark": "Follaje_Oscuro", "leaf_light": "Follaje_Claro", "blossom": "Flor_Blanca",
        "lavender": "Lavanda", "led": "LED_Calido", "led_soft": "LED_Suave", "grass": "Pasto_Base",
        "white": "Sabana_Blanca", "charcoal": "Cobija_Grafito", "rug": "Tapete_Tejido",
    }
    for k, n in names.items():
        M[k] = bpy.data.materials[n]
    pbr = av.make_pbr_mat
    M["corten"] = pbr("Acero_Corten", (0.22, 0.085, 0.035), 0.82, 0.25, 30, 0.08, color2=(0.12, 0.045, 0.022), color_noise_scale=7)
    M["concrete"] = pbr("Concreto_Banqueta", (0.44, 0.43, 0.41), 0.86, bump_scale=60, bump_strength=0.05, color2=(0.37, 0.36, 0.34), color_noise_scale=2.4)
    M["rubber"] = pbr("Caucho_Gimnasio", (0.055, 0.058, 0.063), 0.82, bump_scale=160, bump_strength=0.05, color2=(0.085, 0.088, 0.092), color_noise_scale=60)
    M["mirror"] = pbr("Espejo", (0.92, 0.93, 0.93), 0.015, 1.0)
    M["water"] = pbr("Agua_Espejo", (0.012, 0.030, 0.032), 0.03, bump_scale=5, bump_strength=0.035, coat_weight=1.0, coat_roughness=0.02)
    M["soil"] = pbr("Tierra", (0.07, 0.048, 0.032), 0.96, bump_scale=40, bump_strength=0.3)
    M["pv"] = pbr("Panel_Solar", (0.010, 0.016, 0.040), 0.12, 0.2, coat_weight=1.0, coat_roughness=0.03)
    M["paint_a"] = pbr("Auto_Grafito", (0.06, 0.066, 0.075), 0.28, 0.65, coat_weight=1.0, coat_roughness=0.04)
    M["paint_b"] = pbr("Auto_Blanco", (0.72, 0.72, 0.70), 0.30, 0.1, coat_weight=1.0, coat_roughness=0.04)
    M["tire"] = pbr("Llanta", (0.018, 0.018, 0.019), 0.85)
    M["deck"] = pbr("Madera_Terraza", (0.21, 0.145, 0.095), 0.62, bump_scale=30, bump_strength=0.06, color2=(0.135, 0.092, 0.06), color_noise_scale=8)
    M["asphalt"] = pbr("Asfalto", (0.150, 0.149, 0.148), 0.90, bump_scale=34, bump_strength=0.55, color2=(0.082, 0.082, 0.083), color_noise_scale=22)
    M["accent"] = pbr("Acento_Barro", (0.46, 0.17, 0.08), 0.6)
    leaf = av.make_translucent_leaf_mat
    M["agave"] = leaf("Agave_Azul", (0.13, 0.20, 0.17), (0.19, 0.27, 0.22), (0.18, 0.26, 0.15), 0.12)
    M["reed"] = leaf("Pasto_Ornamental", (0.27, 0.25, 0.10), (0.42, 0.36, 0.17), (0.42, 0.36, 0.16), 0.3)
    M["jacaranda"] = leaf("Flor_Jacaranda", (0.30, 0.17, 0.55), (0.42, 0.27, 0.68), (0.45, 0.28, 0.72), 0.4)
    M["bugambilia"] = leaf("Flor_Bugambilia", (0.55, 0.03, 0.20), (0.68, 0.07, 0.30), (0.75, 0.10, 0.34), 0.4)


def remove(*prefixes):
    for o in list(bpy.data.objects):
        if o.name.startswith(prefixes):
            bpy.data.objects.remove(o, do_unlink=True)


def shift(prefix, d):
    for o in bpy.data.objects:
        if o.name.startswith(prefix) and o.parent is None:
            o.location += Vector(d)


def span(name, x0, x1, y0, y1, z0, z1, mat, bevel=0.0):
    return add_box(name, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), mat, bevel=bevel)


def new_mesh(name, bm, mats, loc=(0, 0, 0), smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    o.location = loc
    bpy.context.collection.objects.link(o)
    return o


def copy_of(src, name, loc, rot=0.0, s=1.0):
    o = bpy.data.objects.new(name, src.data)
    o.location = loc
    o.rotation_euler = (0, 0, rot)
    o.scale = (s, s, s)
    bpy.context.collection.objects.link(o)
    return o


# ---------------------------------------------------------------- vegetación
def make_agave():
    bm, rng = bmesh.new(), random.Random(5)
    for i in range(34):
        az, t = i * 2.39996, i / 34
        el = math.radians(16 + 62 * t)
        L, w = 0.62 * (1 - 0.35 * t), 0.062
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        side = Vector((-math.sin(az), math.cos(az), 0))
        up = side.cross(d) * -1
        rows = []
        for u, ww in ((0, .7), (.35, 1.0), (.7, .62), (1, .03)):
            c = d * (L * u) + Vector((0, 0, 0.07 * u * u))
            rows.append([bm.verts.new(c - side * w * ww + up * .018 * ww), bm.verts.new(c), bm.verts.new(c + side * w * ww + up * .018 * ww)])
        for a, b in zip(rows, rows[1:]):
            bm.faces.new((a[0], a[1], b[1], b[0]))
            bm.faces.new((a[1], a[2], b[2], b[1]))
    return new_mesh("Base_Agave", bm, [M["agave"]], (0, 0, -60), True)


def make_reed():
    bm, rng = bmesh.new(), random.Random(9)
    for _ in range(150):
        az, h, lean = rng.uniform(0, math.tau), rng.uniform(.45, .95), rng.uniform(.08, .48)
        d, s = Vector((math.cos(az), math.sin(az), 0)), Vector((-math.sin(az), math.cos(az), 0))
        o = d * rng.uniform(0, .07)
        prev = None
        for u, w in ((0, 1), (.4, .9), (.75, .55), (1, .08)):
            c = o + d * lean * u * u + Vector((0, 0, h * (u - .22 * u * u)))
            row = (bm.verts.new(c - s * .0055 * w), bm.verts.new(c + s * .0055 * w))
            if prev:
                bm.faces.new((prev[0], prev[1], row[1], row[0]))
            prev = row
    return new_mesh("Base_Pasto_Orn", bm, [M["reed"]], (0, 0, -60))


def foliage(name, pts, size, mats, flower=None, share=0.0, seed=3):
    """Follaje de hojas sueltas en puntos dados (muros verdes, setos y macizos)."""
    rng, bm = random.Random(seed), bmesh.new()
    for p in pts:
        n0 = len(bm.faces)
        av._add_curved_leaf(bm, Vector(p), size * rng.uniform(.7, 1.3), rng)
        bm.faces.ensure_lookup_table()
        idx = 2 if flower and rng.random() < share else rng.randrange(2)
        for f in bm.faces[n0:]:
            f.material_index = idx
    return new_mesh(name, bm, mats + ([flower] if flower else []))


def green_wall(name, x0, x1, y, z0, z1, n, flower=None, share=.06, seed=3):
    rng, pts = random.Random(seed), []
    while len(pts) < n:
        x, z = rng.uniform(x0, x1), rng.uniform(z0, z1)
        d = .55 + .28 * math.sin(x * 2.3 + z * 1.7) + .22 * math.sin(x * 5.1 - z * 3.9)
        if rng.random() < d + .25:
            pts.append((x, y - rng.uniform(0, .05 + .20 * max(0, d)), z))
    return foliage(name, pts, .085, [M["leaf_dark"], M["leaf_light"]], flower, share, seed)


def shrub(name, x, y, z, r, h, n=900, flower=None, share=0.0, seed=1):
    rng, pts = random.Random(seed), []
    for _ in range(n):
        a, u, v = rng.uniform(0, math.tau), rng.random() ** .4, rng.uniform(0, 1)
        k = math.sqrt(max(0, 1 - (v * .95) ** 2))
        pts.append((x + math.cos(a) * r * u * k, y + math.sin(a) * r * u * k, z + v * h))
    return foliage(name, pts, .06, [M["leaf_dark"], M["leaf_light"]], flower, share, seed)


# ---------------------------------------------------------------- automóvil
def add_car(name, x, y, z, paint):
    """SUV genérica: secciones transversales + subdivisión. Frente hacia +x."""
    # (x, medio ancho, z bajo, z cintura, z techo, medio ancho techo)
    st = [(-2.24, .70, .46, .86, .90, .62), (-2.18, .84, .34, .98, 1.10, .70), (-1.95, .91, .28, 1.04, 1.46, .70),
          (-1.45, .93, .26, 1.04, 1.64, .70), (-.55, .93, .26, 1.02, 1.68, .71), (.25, .93, .26, 1.00, 1.62, .69),
          (.62, .93, .26, 1.00, 1.42, .69), (1.18, .92, .26, .98, 1.04, .74), (1.85, .90, .28, .90, .95, .72),
          (2.18, .82, .34, .78, .82, .66), (2.26, .68, .44, .70, .73, .58)]
    bm, rings = bmesh.new(), []
    for sx, w, zb, zw, zr, wr in st:
        half = [(w * .86, zb), (w, zb + .13), (w * 1.0, (zb + zw) / 2), (w * .985, zw - .03), (w * .955, zw + .01), (wr, zr - .05), (wr * .86, zr)]
        pts = [(-a, b) for a, b in half] + [(a, b) for a, b in reversed(half)]
        rings.append([bm.verts.new((sx, a, b)) for a, b in pts])
    n = len(rings[0])
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        for j in range(n):
            f = bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
            cabin = 2 <= i <= 6
            if (j in (4, 8) and cabin) or (j in (5, 6, 7) and i in (1, 6)) or (j == 6 and i == 5):
                f.material_index = 1
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    body = new_mesh(name, bm, [paint, M["black_glass"]], (x, y, z), True)
    sub = body.modifiers.new("s", "SUBSURF")
    sub.levels = sub.render_levels = 2
    parts = []
    for wx in (-1.38, 1.38):
        for s in (-1, 1):
            parts += [add_cyl(f"{name}_pas", .41, .05, (wx, s * .915, .40), M["tire"], (math.pi / 2, 0, 0), 36),
                      add_cyl(f"{name}_ll", .355, .24, (wx, s * .83, .355), M["tire"], (math.pi / 2, 0, 0), 36),
                      add_cyl(f"{name}_rin", .235, .25, (wx, s * .835, .355), M["alum"], (math.pi / 2, 0, 0), 10)]
    for s in (-1, 1):
        parts += [add_box(f"{name}_faro", (.05, .34, .05), (2.215, s * .50, .74), M["white"]),
                  add_box(f"{name}_cal", (.05, .40, .05), (-2.225, s * .48, .90), M["accent"]),
                  add_box(f"{name}_esp", (.12, .20, .12), (.62, s * 1.02, 1.05), paint, bevel=.03)]
    for p in parts:
        p.parent = body
    return body


# ---------------------------------------------------------------- etapas
def clean_base():
    """Retira lo que estorba o no coincide con la A-1 (árbol en cajón, puerta sobre patio de servicio)."""
    remove("Arbol_Cochera_N", "Esc_Entrada", "Descanso_Entrada", "LED_Esc_Entrada", "Muro_Entrada_Madera", "Marco_Ent",
           "Puerta_Principal", "Pta_Duela", "Jaladera_Ent", "Vidrio_Fijo_Ent", "Macetero_Ent", "Planta_Ent",
           "Marquesina_Ent", "Plafon_Ent_LED", "Luz_Entrada", "Celosia_Oeste", "Viga_", "Pergola_Cochera", "Arb_Coch_",
           "Arb_Patio_3", "Roca_2", "Cam_")
    shift("Roca_3", (3.95, -2.7, 0))
    # Muro de contención del patio: se rehace para abrir el paso a la escalera de la A-1
    for n in ("mesh-0", "mesh-1", "mesh-6", "mesh-7"):
        o = bpy.data.objects.get(n)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        dead = [f for f in bm.faces if all(13.10 < p.y < 13.62 and 8.95 < p.x < 14.95 for p in (o.matrix_world @ v.co for v in f.verts))]
        bmesh.ops.delete(bm, geom=dead, context="FACES")
        bm.to_mesh(o.data)
        bm.free()
    span("Muro_Contencion", 8.88, 14.92, 13.22, 13.47, -3.39, ZC, M["stucco"])
    # Barandal de cristal en lugar del pretil ciego: el gimnasio ve al jardín
    span("Andador_Vidrio", 8.95, PS_X0 - .05, 13.28, 13.292, ZC, ZC + 1.02, M["glass"])
    span("Andador_Pasam", 8.95, PS_X0 - .05, 13.265, 13.305, ZC + 1.02, ZC + 1.06, M["metal"])


def tune_look():
    """Pasto menos saturado y exposición que conserva detalle en los blancos."""
    def tint(mat, k):
        for nd in bpy.data.materials[mat].node_tree.nodes:
            for s in list(nd.inputs) :
                if s.type == "RGBA" and not s.is_linked:
                    c = s.default_value
                    s.default_value = (c[0] * k[0], c[1] * k[1], c[2] * k[2], c[3])
            if nd.type == "VALTORGB":
                for e in nd.color_ramp.elements:
                    c = e.color
                    e.color = (c[0] * k[0], c[1] * k[1], c[2] * k[2], c[3])
    tint("Pasto_Base", (.80, .72, .80))
    tint("Pasto_3D_Brizna", (.80, .74, .85))
    # Bosque lejano: copas más densas y tonos apagados de encino y pino
    for k, (n, c) in enumerate((("Asset_Distant_Pine", (.075, .115, .078)), ("Asset_Distant_Pine2", (.095, .135, .088)),
                                ("Asset_Distant_Oak", (.125, .160, .088)), ("Asset_Distant_Autumn", (.150, .165, .098)))):
        m = av.make_pbr_mat(f"Bosque_Lejano_{k}", c, 1.0)
        m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0
        rng, bm = random.Random(300 + k), bmesh.new()
        for _ in range(2600):
            a, u = rng.uniform(0, math.tau), rng.random()
            if k < 2:
                r, z = 2.3 * (1 - u) ** .9 * rng.random() ** .3 + .05, .3 + 8.6 * u
            else:
                r, z = 3.1 * math.sqrt(max(0, 1 - (2 * u - 1) ** 2)) * rng.random() ** .3 * (1 + .18 * math.sin(3 * a + k)), .5 + 5.6 * u
            av._add_curved_leaf(bm, Vector((r * math.cos(a), r * math.sin(a), z)), rng.uniform(.26, .46), rng)
        me = bpy.data.meshes.new(n)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(m)
        bpy.data.objects[n].data = me
    hill = av.make_pbr_mat("Loma_Lejana", (.085, .118, .072), 1.0)
    bpy.data.objects["Cordillera_Suave"].data.materials[0] = hill
    bpy.data.objects["Vialidad_Curva"].data.materials[0] = M["asphalt"]


def cochera():
    # Losa-jardín, plafón de madera con luz lineal y columnas esbeltas
    span("Losa_Cochera", 2.02, 9.05, Y0 - .02, Y1, ZT, ZR, M["stucco"])
    for i in range(33):
        span(f"Plafon_Coch_{i}", 2.35, 8.95, 13.75 + i * .2, 13.93 + i * .2, ZT - .05, ZT - .015, M["wood"])
    for y in (14.7, 17.1, 19.5):
        span(f"LED_Coch_{y}", 2.6, 8.7, y - .02, y + .02, ZT - .066, ZT - .05, M["led_soft"])
        add_area_light(f"Luz_Coch_{y}", (5.6, y, ZT - .09), (0, 0, 0), 85, 5.8, .10, (1, .85, .64))
    for y in (14.30, 19.08):
        span(f"Columna_{y}", 8.80, 8.98, y - .09, y + .09, ZC, ZT, M["metal"])
    # Celosía: dos hojas corredizas; se muestra una abierta
    h = ZT - ZC - .16
    for leaf, x in ((0, 1.98), (1, 2.16)):
        span(f"Celosia_Marco_b{leaf}", x - .05, x + .05, 17.20, 20.30, ZC + .04, ZC + .12, M["metal"])
        span(f"Celosia_Marco_t{leaf}", x - .05, x + .05, 17.20, 20.30, ZT - .10, ZT - .02, M["metal"])
        for i in range(24):
            add_box(f"Celosia_{leaf}_{i}", (.09, .045, h), (x, 17.24 + i * .132, ZC + .08 + h / 2), M["wood"])
        span(f"Riel_{leaf}", x - .03, x + .03, 14.05, 20.30, ZC + .002, ZC + .018, M["metal"])
    add_car("Auto_1", 5.05, 15.80, ZC, M["paint_a"])
    add_car("Auto_2", 5.05, 18.10, ZC, M["paint_b"])
    # Guardado al fondo y cargador
    for i in range(6):
        span(f"Guardado_{i}", 2.75 + i * .76, 3.49 + i * .76, 19.88, Y1, ZC + .15, ZC + 2.45, M["wood"], bevel=.006)
    span("Cargador_EV", 5.35, 5.60, Y0, Y0 + .10, ZC + 1.05, ZC + 1.45, M["black_glass"], bevel=.02)
    # Acceso principal donde lo ubica la A-1 y puerta del patio de servicio
    for n, x0, x1, z0 in (("a", 2.30, 2.36, ZS), ("b", 3.52, 3.58, ZS), ("c", 2.36, 3.52, ZS + 2.68)):
        span(f"Acceso_Marco_{n}", x0, x1, 11.62, 11.74, z0, ZS + 2.75, M["metal"])
    span("Acceso_Puerta", 2.365, 3.515, 11.62, 11.80, ZS, ZS + 2.68, M["wood"], bevel=.01)
    span("Acceso_Jaladera", 3.34, 3.38, 11.80, 11.86, ZS + .6, ZS + 1.9, M["metal"])
    add_area_light("Luz_Acceso", (2.95, 12.4, ZT - .1), (0, 0, 0), 60, .8, .8, (1, .82, .58))
    for i in range(12):
        add_box(f"Celosia_Servicio_{i}", (.05, .06, 2.45), (7.62 + i * .099, Y0 - .03, ZS + 1.23), M["wood"])
    # Rampa vehicular
    bm, rows = bmesh.new(), []
    for i in range(9):
        t = i / 8
        row = []
        for y in (13.95, 16, 18, 20.25):
            xi = 1.40 + (y - 13.65) * .1
            xo = -1.15 - (y - 14) * .02
            x = xi + (xo - xi) * t
            row.append(bm.verts.new((x, y, (ZC - .005) * (1 - t) + (terrain_height(xo, y) + .10) * t)))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for j in range(3):
            bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
    ramp = new_mesh("Rampa_Cochera", bm, [M["concrete"]])
    ramp.modifiers.new("sol", "SOLIDIFY").thickness = -.25
    span("Umbral_Cochera", 1.35, 2.2, 13.95, 20.3, ZC - .3, ZC - .004, M["concrete"])


def stairs():
    rise = (ZR - ZC) / ST_N
    for i in range(ST_N - 1):
        x, z = ST_X0 + i * ST_T, ZC + (i + 1) * rise
        span(f"EscAz_{i}", x, x + ST_T + .02, ST_Y0, Y1 - .02, z - .07, z, M["slate"])
    L = math.hypot(ST_X1 - ST_X0, ZR - ZC)
    ang = -math.atan2(ZR - ZC, ST_X1 - ST_X0)
    for y in (ST_Y0 + .04, Y1 - .06):
        add_box("EscAz_Zanca", (L, .05, .22), ((ST_X0 + ST_X1) / 2, y, (ZC + ZR) / 2 - .06), M["metal"], (0, ang, 0))
    add_box("EscAz_Pasamanos", (L, .04, .05), ((ST_X0 + ST_X1) / 2, ST_Y0 + .04, (ZC + ZR) / 2 + .98), M["wood"], (0, ang, 0))
    span("EscAz_Descanso", ST_X1, GX1, GY1, Y1, ZT, ZR, M["stucco"])
    # Escalera patio <-> andador, según A-1
    pr = (ZC - ZP) / PS_N
    for i in range(PS_N - 1):
        y = 13.22 - (i + 1) * ST_T
        span(f"EscPatio_{i}", PS_X0, PS_X1, y, y + ST_T, ZP, ZC - (i + 1) * pr, M["paver"], bevel=.006)
        if i % 3 == 1:
            span(f"EscPatio_LED_{i}", PS_X0 + .1, PS_X1 - .1, y - .006, y, ZC - (i + 1) * pr - .035, ZC - (i + 1) * pr - .02, M["led_soft"])


def gym():
    span("Gim_Losa", 9.05, GX1, 12.95, GY1 + .08, ZT, ZR, M["stucco"])
    for n, y0, y1, z0 in (("S", GY0, GD_Y0, ZC), ("N", GD_Y1, GY1 + .1, ZC), ("D", GD_Y0, GD_Y1, ZC + GD_H)):
        span(f"Gim_Muro_Pte_{n}", 8.92, GX0, y0, y1, z0, ZT, M["stucco"])
    # Puerta corrediza hacia la cochera, a la vista y abierta
    for n, y0, y1, z0, z1 in (("a", GD_Y0, GD_Y0 + .04, ZC, ZC + GD_H), ("b", GD_Y1 - .04, GD_Y1, ZC, ZC + GD_H),
                              ("c", GD_Y0, GD_Y1, ZC + GD_H - .04, ZC + GD_H)):
        span(f"Gim_Acceso_Marco_{n}", 8.905, GX0 + .015, y0, y1, z0, z1, M["metal"])
    span("Gim_Acceso_Hoja", 8.845, 8.89, GD_Y1 - .02, GD_Y1 + 1.04, ZC + .015, ZC + GD_H + .05, M["wood"], bevel=.006)
    span("Gim_Acceso_Jaladera", 8.815, 8.845, GD_Y1 + .06, GD_Y1 + .09, ZC + .75, ZC + 1.45, M["metal"])
    span("Gim_Acceso_Riel", 8.85, 8.89, GD_Y0 - .05, GD_Y1 + 1.10, ZC + GD_H + .07, ZC + GD_H + .12, M["metal"])
    for n, x0, x1, z0 in (("O", GX0, 13.87, ZC), ("E", 14.63, GX1, ZC), ("D", 13.87, 14.63, ZC + 2.22)):  # vano del medio baño
        span(f"Gim_Muro_Nte_{n}", x0, x1, GY1, GY1 + .1, z0, ZT, M["stucco"])
    span("Gim_Piso", GX0, GX1, GY0, GY1, ZC, ZC + .025, M["rubber"])
    span("Andador_Piso", 8.92, GX1, 13.45, GY0, ZC, ZC + .02, M["paver"])
    for i in range(33):
        span(f"Gim_Plafon_{i}", GX0, GX1, 13.0 + i * .186, 13.165 + i * .186, ZT - .045, ZT - .012, M["wood"])
    for x in (10.3, 12.0, 13.7):
        span(f"Gim_LED_{x}", x - .025, x + .025, 13.7, 18.8, ZT - .062, ZT - .045, M["led_soft"])
        add_area_light(f"Luz_Gim_{x}", (x, 16.8, ZT - .09), (0, 0, 0), 150, .1, 4.2, (1, .90, .76))
    # Cancel corredizo: la primera hoja se muestra abierta, detrás de la segunda
    leaf = (GX1 - GX0 - .06) / 5
    span("Gim_Vidrio", GX0 + .03 + leaf, GX1, GY0 - .006, GY0 + .006, ZC, ZT - .02, M["glass"])
    span("Gim_Vidrio_Hoja", GX0 + .10 + leaf, GX0 + .10 + 2 * leaf, GY0 + .055, GY0 + .067, ZC + .06, ZT - .08, M["glass"])
    for x in (GX0 + .10 + leaf, GX0 + .10 + 2 * leaf):
        span("Gim_Hoja_Mang", x - .025, x + .025, GY0 + .045, GY0 + .08, ZC + .06, ZT - .08, M["metal"])
    for i in range(6):
        x = GX0 + .03 + i * (GX1 - GX0 - .06) / 5
        span(f"Gim_Mang_{i}", x - .03, x + .03, GY0 - .04, GY0 + .04, ZC, ZT - .02, M["metal"])
    for z in (ZC + .03, ZT - .07):
        span("Gim_Riel", GX0, GX1, GY0 - .04, GY0 + .04, z - .03, z + .03, M["metal"])
    # Espejo y puerta del medio baño bajo la escalera
    span("Gim_Espejo", 9.35, 13.55, GY1 - .02, GY1 - .005, ZC + .25, ZC + 2.45, M["mirror"])
    span("Gim_Pta_Bano", 13.85, 14.65, GY1 - .04, GY1 - .003, ZC + .02, ZC + 2.25, M["wood"], bevel=.006)
    f = ZC + .025
    # Caminadora frente al jardín, del lado del lote 7 para dejar libres la puerta y el cancel
    span("Cam_banda", 13.95, 14.70, 14.95, 16.65, f + .06, f + .20, M["metal"], bevel=.03)
    span("Camin_b2", 14.06, 14.59, 15.05, 16.60, f + .20, f + .207, M["tire"])
    for x in (13.99, 14.66):
        add_box("Camin_poste", (.05, .07, 1.15), (x, 15.08, f + .72), M["alum"], (-.12, 0, 0))
        span("Camin_brazo", x - .025, x + .025, 15.05, 15.65, f + .98, f + 1.02, M["metal"])
    add_box("Camin_pant", (.74, .05, .36), (14.325, 14.99, f + 1.22), M["black_glass"], (-.35, 0, 0), bevel=.015)
    # Bicicleta fija
    bx, by = 13.10, 15.55
    add_cyl("Bici_volante", .25, .05, (bx, by - .42, f + .34), M["metal"], (0, math.pi / 2, 0), 36)
    add_cyl("Bici_aro", .19, .055, (bx, by - .42, f + .34), M["alum"], (0, math.pi / 2, 0), 36)
    for y in (by - .62, by + .48):
        span("Bici_base", bx - .28, bx + .28, y - .03, y + .03, f, f + .05, M["metal"])
    span("Bici_viga", bx - .035, bx + .035, by - .6, by + .48, f + .05, f + .11, M["metal"])
    add_box("Bici_tubo", (.06, .07, .80), (bx, by + .16, f + .48), M["metal"], (-.22, 0, 0))
    add_box("Bici_tubo2", (.06, .07, .95), (bx, by - .36, f + .56), M["metal"], (.12, 0, 0))
    span("Bici_asiento", bx - .09, bx + .09, by + .12, by + .40, f + .90, f + .96, M["tire"], bevel=.02)
    span("Bici_man", bx - .24, bx + .24, by - .46, by - .42, f + 1.06, f + 1.10, M["tire"], bevel=.01)
    add_box("Bici_pant", (.24, .03, .18), (bx, by - .50, f + 1.24), M["black_glass"], (-.3, 0, 0))
    # Rack con barra y banco
    rx, ry = 13.0, 17.85
    for x in (rx - .60, rx + .60):
        for y in (ry - .5, ry + .6):
            span("Rack_poste", x - .035, x + .035, y - .035, y + .035, f, f + 2.35, M["metal"])
        for z in (.04, 2.31):
            span("Rack_viga", x - .035, x + .035, ry - .5, ry + .6, f + z - .035, f + z + .035, M["metal"])
    for y in (ry - .5, ry + .6):
        span("Rack_trav", rx - .6, rx + .6, y - .03, y + .03, f + 2.28, f + 2.34, M["metal"])
    add_cyl("Barra", .015, 2.1, (rx, ry - .58, f + 1.25), M["chrome"], (0, math.pi / 2, 0), 14)
    for s in (-1, 1):
        for k, (r, m) in enumerate(((.225, "tire"), (.225, "tire"), (.16, "accent"))):
            add_cyl("Disco", r, .045, (rx + s * (.76 + k * .055), ry - .58, f + 1.25), M[m], (0, math.pi / 2, 0), 36)
    span("Banco_asiento", rx - .15, rx + .15, ry - 1.25, ry - .05, f + .40, f + .48, M["taupe"], bevel=.03)
    for y in (ry - 1.1, ry - .2):
        span("Banco_pata", rx - .22, rx + .22, y - .03, y + .03, f, f + .40, M["metal"])
    # Mancuernas contra el espejo
    for lv, z in enumerate((.32, .72)):
        span(f"Manc_rep_{lv}", 9.6, 11.6, 18.62, 18.95, f + z, f + z + .035, M["metal"])
        for i in range(7):
            x = 9.76 + i * .28
            add_cyl("Manc_b", .016, .24, (x, 18.78, f + z + .11), M["chrome"], (math.pi / 2, 0, 0), 10)
            for s in (-1, 1):
                add_cyl("Manc_d", .055 + .005 * (lv * 3 + i * .4), .07, (x, 18.78 + s * .10, f + z + .115), M["tire"], (math.pi / 2, 0, 0), 6)
    for x in (9.62, 11.58):
        span("Manc_pata", x - .03, x + .03, 18.60, 18.97, f, f + .80, M["metal"])
    # Zona de piso
    span("Tapete_Yoga", 11.0, 11.65, 16.35, 18.15, f, f + .008, M["olive"])
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=.32, location=(11.9, 14.95, f + .32))
    b = bpy.context.active_object
    b.name = "Pelota"
    b.data.polygons.foreach_set("use_smooth", [True] * len(b.data.polygons))
    b.data.materials.append(M["accent"])


def roof(agave, reed):
    rng = random.Random(4)
    zd = ZR + .05
    # Terraza sobre el gimnasio
    for i in range(43):
        span(f"Deck_{i}", 9.10, GX1 - .02, 13.0 + i * .142, 13.136 + i * .142, ZR + .01, zd, M["deck"])
    span("Baranda_Vid", 9.05, GX1, 13.00, 13.012, ZR, zd + 1.05, M["glass"])
    span("Baranda_Pas", 9.05, GX1, 12.985, 13.03, zd + 1.05, zd + 1.09, M["metal"])
    for x in (9.08, 10.55, 12.0, 13.45, 14.87):
        span("Baranda_Post", x - .02, x + .02, 12.99, 13.03, ZR, zd + 1.05, M["metal"])
    for y0, x0, x1 in ((GY1 + .06, 8.95, ST_X1),):
        span("Baranda_Esc", x0, x1, y0, y0 + .012, ZR, zd + 1.05, M["glass"])
        span("Baranda_EscP", x0, x1, y0 - .015, y0 + .03, zd + 1.05, zd + 1.09, M["metal"])
    # Pantallas de celosía hacia lotes 7 y 9 (privacidad)
    for i in range(57):
        add_box(f"Pantalla_E_{i}", (.05, .045, 1.80), (14.97, 13.1 + i * .132, ZR + .90), M["wood"])
    for i in range(46):
        add_box(f"Pantalla_N_{i}", (.045, .05, 1.80), (9.0 + i * .132, 20.47, ZR + .90), M["wood"])
    # Pérgola
    px0, px1, py0, py1, ph = 9.35, 14.55, 15.6, 18.85, zd + 2.45
    for x in (px0, px1):
        for y in (py0, py1):
            span("Perg_post", x - .05, x + .05, y - .05, y + .05, zd, ph, M["metal"])
        span("Perg_viga", x - .05, x + .05, py0, py1, ph, ph + .16, M["metal"])
    for y in (py0, py1):
        span("Perg_viga2", px0, px1, y - .05, y + .05, ph, ph + .16, M["metal"])
    for i in range(26):
        span(f"Perg_duela_{i}", px0 + .05 + i * .2, px0 + .10 + i * .2, py0, py1, ph + .02, ph + .15, M["wood"])
    add_area_light("Luz_Terraza", (12, 17.2, ph - .03), (0, 0, 0), 55, 4.2, 2.4, (1, .82, .58))
    # Sala exterior
    def seat(n, x, y, w, d, back):
        span(n + "_b", x - w / 2, x + w / 2, y - d / 2, y + d / 2, zd + .05, zd + .24, M["dark_wood"], bevel=.01)
        av.add_tailored_cushion(n + "_c", (w - .04, d - .04, .20), (x, y, zd + .33), M["cream"], crown=.04, bevel_w=.03)
        bxp, byp, bw, bd = back
        av.add_tailored_cushion(n + "_r", (bw, bd, .42), (x + bxp, y + byp, zd + .60), M["cream"], crown=.05, bevel_w=.03)
    for i in range(3):
        seat(f"SofaT_{i}", 10.35 + i * .92, 18.25, .92, .92, (0, .35, .86, .20))
    seat("SofaT_L", 10.35, 17.33, .92, .92, (-.35, 0, .20, .86))
    for i, m in enumerate(("olive", "taupe", "accent")):
        av.add_tailored_cushion(f"SofaT_coj{i}", (.44, .15, .40), (10.55 + i * .85, 18.32, zd + .62), M[m], (-.2, 0, 0), crown=.16, corner_pinch=.35, bevel_w=.025)
    add_cyl("MesaT", .48, .05, (11.75, 17.1, zd + .36), M["slate"], verts=40)
    add_cyl("MesaT_p", .17, .33, (11.75, 17.1, zd + .17), M["slate"], verts=24)
    # Barra con asador
    span("Asador_mueble", 14.12, 14.80, 14.1, 17.6, zd, zd + .88, M["slate"], bevel=.01)
    span("Asador_cub", 14.08, 14.84, 14.05, 17.65, zd + .88, zd + .93, M["marble"], bevel=.006)
    span("Asador_parr", 14.18, 14.74, 15.3, 16.2, zd + .93, zd + 1.02, M["metal"], bevel=.01)
    span("Asador_tapa", 14.46, 14.76, 15.3, 16.2, zd + 1.02, zd + 1.28, M["alum"], bevel=.06)
    for y in (14.5, 15.1, 16.6, 17.2):
        add_cyl("Banco_t", .17, .05, (13.72, y, zd + .66), M["wood"], verts=24)
        add_cyl("Banco_p", .02, .66, (13.72, y, zd + .33), M["metal"], verts=10)
        add_cyl("Banco_b", .16, .02, (13.72, y, zd + .01), M["metal"], verts=24)
    # Jardineras de borde
    span("Jard_Sur", 9.15, 13.4, 13.08, 13.48, zd, zd + .42, M["corten"])
    span("Jard_Sur_t", 9.18, 13.37, 13.11, 13.45, zd + .40, zd + .43, M["soil"])
    for i in range(10):
        copy_of(reed, f"ReedT_{i}", (9.38 + i * .42, 13.28 + rng.uniform(-.05, .05), zd + .42), rng.uniform(0, 6), rng.uniform(.62, .85))
    # Azotea verde sobre la cochera, con huerto y andador
    span("AzV_Borde_S", 2.35, 6.25, 13.95, 14.02, ZR, ZR + .20, M["corten"])
    span("AzV_Borde_O", 2.32, 2.39, 13.95, 20.25, ZR, ZR + .20, M["corten"])
    span("AzV_Borde_E", 6.18, 6.25, 13.95, 20.25, ZR, ZR + .20, M["corten"])
    span("AzV_Tierra", 2.39, 6.18, 14.02, 20.25, ZR, ZR + .15, M["soil"])
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=10, y_segments=16, size=1)
    for v in bm.verts:
        v.co = Vector((4.285 + v.co.x * 1.87, 17.13 + v.co.y * 3.08, ZR + .155))
    g = new_mesh("AzV_Pasto", bm, [M["grass"]])
    av.apply_grass_geometry_nodes(g, bpy.data.objects["Asset_GrassTuft"], density=34, scale_min=.7, scale_max=1.4, seed=5)
    for i in range(20):
        copy_of(agave if i % 3 == 0 else reed, f"AzV_{i}", (rng.uniform(2.7, 5.9), 14.3 + i * .29, ZR + .15), rng.uniform(0, 6), rng.uniform(.6, .95))
    for i in range(6):
        span(f"AzV_Paso_{i}", 6.45, 7.35, 13.75 + i * .98, 14.60 + i * .98, ZR + .005, ZR + .05, M["paver"], bevel=.01)
    span("AzV_Grava", 6.25, 9.05, 13.63, 19.15, ZR, ZR + .012, M["gravel"])
    for i in range(3):
        y = 14.0 + i * 1.7
        span(f"Huerto_{i}", 7.65, 8.70, y, y + 1.35, ZR, ZR + .42, M["corten"])
        span(f"Huerto_t{i}", 7.69, 8.66, y + .04, y + 1.31, ZR + .40, ZR + .43, M["soil"])
        for k in range(6):
            shrub(f"Huerto_v{i}{k}", 7.92 + (k % 2) * .5, y + .28 + (k // 2) * .40, ZR + .42, .17, .22 + .05 * i, 150, M["accent"] if i == 1 else None, .06, 40 + k + i * 9)
    # Barandales de borde: calle, lote 9 y vacío del patio de servicio
    for n, a, b in (("RailO", (2.2, 13.7), (2.2, 20.3)), ("RailS", (2.2, 13.68), (9.03, 13.68)), ("RailN", (2.2, 20.45), (8.95, 20.45))):
        L = math.dist(a, b)
        c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        r = math.atan2(b[1] - a[1], b[0] - a[0])
        for z in (.35, .72, 1.08):
            add_box(f"{n}_{z}", (L, .03, .03), (*c, ZR + z), M["metal"], (0, 0, r))
        for k in range(6):
            t = k / 5
            add_box(f"{n}_p{k}", (.035, .035, 1.08), (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, ZR + .54), M["metal"])
    # Paneles solares al sur y tinaco oculto en el lugar de la A-1
    tilt = math.radians(15)
    for r in range(3):
        for c in range(4):
            x, y = 3.55 + c * 1.17, 1.75 + r * 2.75
            zc = ZR + .12 + 1.13 * math.sin(tilt)
            add_box(f"PV_{r}{c}", (1.13, 2.28, .035), (x, y, zc), M["alum"], (tilt, 0, 0))
            for q in range(2):
                off = Vector((0, -.565 + q * 1.13, .0185))
                off.rotate(Matrix.Rotation(tilt, 3, "X"))
                add_box(f"PVc_{r}{c}{q}", (1.08, 1.09, .004), (x, y + off.y, zc + off.z), M["pv"], (tilt, 0, 0))
        for x in (3.2, 5.3, 7.4):
            span("PV_pata", x - .02, x + .02, 1.75 + r * 2.75 + .95, 1.79 + r * 2.75 + .95, ZR - .1, ZR + .62, M["alum"])
    for i in range(12):
        for y in (9.95, 11.45):
            add_box("Tinaco_cel", (.09, .03, 1.45), (4.95 + i * .135, y, ZR + .62), M["wood"])
        for x in (4.9, 6.5):
            add_box("Tinaco_cel2", (.03, .09, 1.45), (x, 9.98 + i * .132, ZR + .62), M["wood"])


def patio(agave, reed):
    rng = random.Random(8)
    shift("Sillon_P1", (-.35, 0, 0))
    shift("Sillon_P2", (-.45, 0, 0))
    shift("Mesa_P_Top", (-.40, 0, 0))
    shift("Mesa_P_Ped", (-.40, 0, 0))
    shift("Tazon_Patio", (-.40, 0, 0))
    shift("Ramas_Patio", (-.40, 0, 0))
    shift("Arbol_Secundario", (-.15, -6.3, 0))
    # Muro verde bajo el gimnasio
    green_wall("Muro_Verde", 9.05, 13.60, 13.20, ZP + .35, ZC - .02, 13000, M["bugambilia"], .05, 12)
    span("Jard_MuroV", 9.05, 13.60, 12.92, 13.20, ZP + .29, ZP + .62, M["corten"])
    # Espejo de agua
    span("Agua_borde", 11.75, 13.10, 1.55, 5.75, ZP + .04, ZP + .20, M["slate"], bevel=.012)
    span("Agua", 11.87, 12.98, 1.67, 5.63, ZP + .19, ZP + .206, M["water"])
    span("Agua_LED", 11.72, 11.75, 1.6, 5.7, ZP + .09, ZP + .11, M["led"])
    span("Agua_canal", 11.95, 12.90, .78, 1.60, ZP + .95, ZP + 1.02, M["corten"])
    span("Agua_lamina", 12.0, 12.85, 1.592, 1.598, ZP + .20, ZP + .99, M["glass"])
    span("Agua_nicho", 11.85, 13.0, .78, .84, ZP + .3, ZP + 1.6, M["corten"])
    for i in range(9):
        copy_of(reed, f"ReedP_{i}", (13.42 + rng.uniform(0, .9), 1.3 + i * .42, ZP + .08), rng.uniform(0, 6), rng.uniform(.7, 1.05))
    for i, (x, y) in enumerate(((9.4, 1.4), (9.45, 2.3), (14.45, 8.9), (13.35, 8.95), (9.35, 6.1))):
        copy_of(agave, f"AgaveP_{i}", (x, y, ZP + .07), i, .8 + .12 * (i % 2))
    for i in range(5):
        shrub(f"ArbustoP_{i}", 14.35, 6.1 + i * .62, ZP + .06, .33, .55, 900, M["blossom"], .05, 60 + i)
    # Trepadora sobre barda oriente
    pts, r2 = [], random.Random(21)
    while len(pts) < 9000:
        y, z = r2.uniform(1.0, 9.3), r2.uniform(ZP + .2, ZP + 2.3)
        if r2.random() < .5 + .4 * math.sin(y * 1.9) - .22 * (z - ZP - 1):
            pts.append((14.88 - r2.uniform(0, .13), y, z))
    foliage("Trepadora_E", pts, .08, [M["leaf_dark"], M["leaf_light"]], None, 0, 22)


def street(agave, reed):
    rng = random.Random(17)
    pts = [(-16.0, 92.0), (-9.5, 62.0), (-4.6, 36.0), (-4.0, 16.0), (-4.4, 4.0), (-3.6, -2.2), (1.8, -5.0), (16.0, -5.2), (45.0, -6.2), (96.0, -9.5)]
    P = [Vector(p) for p in pts]
    line = []
    for s in range(2, 8):
        p0, p1, p2, p3 = P[s - 1], P[s], P[s + 1], P[min(s + 2, 9)]
        for k in range(24):
            t = k / 24
            line.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    bm, prev = bmesh.new(), None
    for i in range(1, len(line) - 1):
        d = (line[i + 1] - line[i - 1]).normalized()
        n = Vector((-d.y, d.x))
        if (line[i] + n - Vector((7, 9))).length > (line[i] - n - Vector((7, 9))).length:
            n = -n
        row = []
        for off, up in ((3.02, -.1), (3.02, .20), (4.12, .20), (4.12, -.1)):
            q = line[i] + n * off
            row.append(bm.verts.new((q.x, q.y, terrain_height(q.x, q.y) + up)))
        # Interrumpir banqueta en la rampa
        if prev and not (line[i].y > 13.9 and line[i].x < 0):
            for j in range(3):
                bm.faces.new((prev[j], row[j], row[j + 1], prev[j + 1]))
        prev = row
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    new_mesh("Banqueta", bm, [M["concrete"]])
    # Quitar el pasto que invadía calle, banqueta y rampa
    zone = bpy.data.objects["Zona_Pasto_3D"]
    zbm = bmesh.new()
    zbm.from_mesh(zone.data)
    path = line[::3]
    near = [f for f in zbm.faces if any((Vector(f.calc_center_median()[:2]) - q).length < 5.0 for q in path)]
    # Conservar ese pasto recortado: se subdivide y se borra solo lo que cae sobre pavimento
    bmesh.ops.subdivide_edges(zbm, edges=list({e for f in near for e in f.edges}), cuts=5, use_grid_fill=True)
    over = [f for f in zbm.faces if any((Vector(f.calc_center_median()[:2]) - q).length < 3.45 for q in path)
            or (-1.6 < f.calc_center_median().x < 2 and 13.5 < f.calc_center_median().y < 21)]
    bmesh.ops.delete(zbm, geom=over, context="FACES")
    zbm.to_mesh(zone.data)
    zbm.free()
    curb = bpy.data.objects["Borde_Pasto_Casa"]
    cbm = bmesh.new()
    cbm.from_mesh(curb.data)
    bmesh.ops.delete(cbm, geom=[f for f in cbm.faces if f.calc_center_median().y > 13.6], context="FACES")
    cbm.to_mesh(curb.data)
    cbm.free()
    wall_x = lambda y: .02 + max(0, y - .6) * .1
    # Franja poniente
    for i in range(20):
        y = 1.0 + i * .63
        x = wall_x(y) - rng.uniform(.28, .50)
        src, s = ((agave, .85) if i % 4 == 0 else (reed, rng.uniform(.75, 1.15)))
        copy_of(src, f"FrentePte_{i}", (x, y, terrain_height(x, y)), rng.uniform(0, 6), s)
    # Franja sur (calle Zacatepec)
    for i in range(24):
        x, y = .5 + i * .60, rng.uniform(-.35, .22)
        src, s = ((agave, 1.0) if i % 4 == 1 else (reed, rng.uniform(.8, 1.25)))
        copy_of(src, f"FrenteSur_{i}", (x, y, terrain_height(x, y)), rng.uniform(0, 6), s)
    for i, (x, y, r) in enumerate(((3.4, -.45, .34), (9.6, -.5, .42), (10.3, -.35, .26))):
        av.add_craggy_boulder(f"RocaF_{i}", r, (x, y, terrain_height(x, y) + r * .3), M["rock"], (1.3, 1, .7), seed=50 + i)
    for n, x, y, s, sd in (("Jac_Sur", 13.2, -.75, 1.12, 91), ("Jac_Pte", -.75, 6.6, .92, 97)):
        av.add_botanical_tree(n, (x, y, terrain_height(x, y) - .03), s, M["bark"], M["leaf_dark"], M["leaf_light"], M["jacaranda"], seed=sd, with_blossoms=True, leaf_density=.8)
    for i in range(4):
        y = 2 + i * 3.3
        add_area_light(f"Luz_FrentePte_{i}", (wall_x(y) - .25, y, terrain_height(-.3, y) + .12), (math.pi, .25, 0), 9, .5, .06, (1, .78, .45))


CAMS = {
    # nombre: (posición, objetivo, lente mm)
    "aerea": ((27.5, -9.5, 15.5), (7.6, 9.8, -.6), 32),
    "cochera": ((-8.3, 13.4, .85), (2.6, 16.1, 1.2), 25),
    "gimnasio": ((9.45, 18.75, ZC + 1.62), (13.0, 13.6, ZC + 1.12), 18),
    "patio": ((10.05, 1.35, ZP + 1.65), (11.75, 12.5, ZP + 1.85), 20),
    "azotea": ((9.5, 13.55, ZR + 1.75), (13.2, 18.6, ZR + 1.05), 18),
    "esquina": ((17.6, -10.8, -.3), (7.4, 5.0, .75), 27),
}
EXPO = {"patio": -1.40, "gimnasio": -1.50}


def render():
    sc = bpy.context.scene
    base.configure_cycles(samples=int(os.environ.get("SAMPLES", "96")))
    w, h = os.environ.get("RES", "1920x1080").split("x")
    sc.render.resolution_x, sc.render.resolution_y = int(w), int(h)
    sc.render.use_persistent_data = True
    out = os.environ.get("OUT", os.path.join(ROOT, "assets", "propuesta"))
    os.makedirs(out, exist_ok=True)
    cd = bpy.data.cameras.new("Cam_Propuesta")
    co = bpy.data.objects.new("Cam_Propuesta", cd)
    sc.collection.objects.link(co)
    sc.camera = co
    for n in [s for s in os.environ.get("SHOTS", ",".join(CAMS)).split(",") if s]:
        loc, tgt, cd.lens = CAMS[n]
        sc.view_settings.exposure = EXPO.get(n, -1.95)
        co.location = loc
        co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(out, f"{n}{os.environ.get('SUFFIX', '')}.jpg")
        bpy.ops.render.render(write_still=True)
        print("[Propuesta] listo", n, flush=True)


def main():
    bpy.ops.wm.open_mainfile(filepath=SRC)
    if os.environ.get("STAGE") != "actual":
        load_materials()
        tune_look()
        clean_base()
        agave, reed = make_agave(), make_reed()
        cochera()
        stairs()
        gym()
        roof(agave, reed)
        patio(agave, reed)
        street(agave, reed)
        interiores.build(M)
        if os.environ.get("SAVE", "1") == "1":
            bpy.ops.wm.save_as_mainfile(filepath=DST, compress=True, copy=True)
    render()


if __name__ == "__main__":
    main()
