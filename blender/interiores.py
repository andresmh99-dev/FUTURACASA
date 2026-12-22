"""
Interiores de la propuesta: amuebla los espacios que la Lámina A-1 marca y que el modelo
tenía vacíos (baños, vestidor, sala TV, alacena, patio de servicio) y corrige muebles que
atravesaban muros. Lo usa propuesta_ampliacion.py; los niveles y muros no se tocan.
"""

import math
import random

import bpy
import bmesh
from mathutils import Matrix, Vector

import archviz_assets as av
import render_tour_360 as base
from render_tour_360 import add_area_light, add_box, add_cyl, add_framed_artwork, add_luxury_bed

ZP, ZB, ZC, ZS, ZT = base.Z_PATIO, base.Z_SOTANO, base.Z_COCHERA, base.Z_SALA, base.Z_TECHO
ZBT = -0.50  # plafón de planta baja
WARM = (1.0, 0.86, 0.68)

M = {}
T = Matrix()  # transformación de la pieza en curso


def at(x, y, z, deg=0):
    """Sitúa la siguiente pieza: respaldo en y=0 local y frente hacia +y."""
    global T
    T = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(deg), 4, "Z")


def put(o):
    o.matrix_world = T @ o.matrix_basis
    return o


def bx(name, x0, x1, y0, y1, z0, z1, mat, bevel=0.0):
    return put(add_box(name, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), M[mat], bevel=bevel))


def cy(name, r, d, loc, mat, rot=(0, 0, 0), verts=28):
    return put(add_cyl(name, r, d, loc, M[mat], rot, verts))


def cushion(name, size, loc, mat, rot=(0, 0, 0), **k):
    return put(av.add_tailored_cushion(name, size, loc, M[mat], rot, **k))


# ---------------------------------------------------------------- piezas
def wc(name):
    bx(name + "_tanque", -.19, .19, .01, .17, .38, .80, "ceramic", .03)
    bx(name + "_pie", -.13, .13, .05, .52, .0, .34, "ceramic", .05)
    for r, h, y, z, m in ((.19, .12, .42, .34, "ceramic"), (.20, .035, .42, .42, "ceramic")):
        o = cy(name + "_taza", r, h, (0, y, z), m, verts=40)
        o.matrix_world = o.matrix_world @ Matrix.Diagonal((1, 1.28, 1, 1))
    cy(name + "_boton", .02, .008, (0, .09, .803), "chrome")


def vanity(name, w=.9, d=.45, mirror=True):
    bx(name + "_mueble", -w / 2, w / 2, .0, d - .02, .42, .80, "wood", .008)
    bx(name + "_junta", -w / 2 + .02, w / 2 - .02, d - .021, d - .017, .605, .613, "metal")
    bx(name + "_cub", -w / 2 - .01, w / 2 + .01, 0, d, .80, .84, "marble", .006)
    cy(name + "_ovalin", .175, .11, (0, d * .52, .895), "ceramic", verts=44)
    cy(name + "_ovalin_in", .150, .004, (0, d * .52, .9525), "shade", verts=44)
    cy(name + "_grifo", .014, .30, (0, .07, .99), "metal")
    cy(name + "_grifo2", .011, .15, (0, .135, 1.13), "metal", (math.pi / 2, 0, 0))
    cy(name + "_jabon", .032, .14, (w * .36, .14, .91), "accent")
    bx(name + "_toalla", -w * .42, -w * .42 + .20, .12, .34, .84, .90, "white", .02)
    if mirror:
        bx(name + "_luz", -w * .42, w * .42, .004, .016, 1.14, 2.02, "led_soft")
        bx(name + "_espejo", -w * .45, w * .45, .018, .034, 1.10, 2.06, "mirror")


def shower(name, w, d, h=2.15, open_w=.62):
    """Charola, regadera en el muro del fondo y cristal al frente (w a lo largo, d de fondo)."""
    bx(name + "_piso", -w / 2, w / 2, 0, d, .0, .022, "tile_dark")
    bx(name + "_muro", -w / 2, w / 2, .0, .014, .0, h + .2, "tile")
    bx(name + "_coladera", -.06, .06, d * .45, d * .45 + .12, .022, .026, "alum")
    cy(name + "_tubo", .011, 1.15, (0, .05, 1.52), "metal")
    cy(name + "_brazo", .011, .34, (0, .21, 2.09), "metal", (math.pi / 2, 0, 0))
    cy(name + "_reg", .125, .012, (0, .36, 2.08), "metal", verts=40)
    bx(name + "_mez", -.12, .12, .014, .06, 1.02, 1.07, "metal", .008)
    bx(name + "_vidrio", -w / 2, w / 2 - open_w, d - .006, d + .006, .022, h, "glass")
    bx(name + "_perfil", -w / 2, w / 2, d - .015, d + .015, h, h + .03, "metal")


def door(name, x, y, z, deg, w=.85, h=2.25):
    """Hoja abierta: bisagra en (x, y), la hoja corre hacia +x local."""
    at(x, y, z, deg)
    bx(name, 0, w, 0, .04, .01, h, "wood", .004)
    bx(name + "_jal", w - .09, w - .06, -.035, .075, 1.0, 1.03, "metal")


def wardrobe(name, w, d=.56, h=2.36, seed=1):
    """Clóset abierto con entrepaños, cajones y ropa colgada."""
    rng = random.Random(seed)
    bx(name + "_fondo", -w / 2, w / 2, 0, .02, 0, h, "wood")
    n = max(1, round(w / .85))
    step = w / n
    for i in range(n + 1):
        x = -w / 2 + i * step
        bx(name + "_lat", x - .012, x + .012, .0, d, 0, h, "wood")
    for z in (.02, h - .34, h):
        bx(name + "_ent", -w / 2, w / 2, 0, d, z - .02, z, "wood")
    bx(name + "_led", -w / 2 + .03, w / 2 - .03, d - .05, d - .035, h - .368, h - .36, "led_soft")
    for i in range(n):
        x0, x1 = -w / 2 + i * step + .02, -w / 2 + (i + 1) * step - .02
        for k in range(2):
            bx(name + "_caj", x0, x1, .03, d - .01, .03 + k * .24, .255 + k * .24, "wood", .004)
            bx(name + "_jal", (x0 + x1) / 2 - .07, (x0 + x1) / 2 + .07, d - .01, d + .008, .20 + k * .24, .212 + k * .24, "metal")
        cy(name + "_tubo", .012, x1 - x0, ((x0 + x1) / 2, d * .5, h - .44), "metal", (0, math.pi / 2, 0), 12)
        x = x0 + .05
        while x < x1 - .06:
            t, L = rng.uniform(.018, .040), rng.uniform(.62, 1.05)
            bx(name + "_ropa", x, x + t, d * .5 - .20, d * .5 + .20, h - .50 - L, h - .50,
               rng.choice(("white", "charcoal", "taupe", "cream", "olive", "cloth_blue", "accent")), .008)
            x += t + rng.uniform(.012, .05)
        for k in range(3):
            bx(name + "_caja", x0 + .04 + k * .24, x0 + .24 + k * .24, .08, d - .08, h - .34, h - .34 + rng.uniform(.10, .22), rng.choice(("cream", "taupe", "charcoal")), .01)


def shelves(name, w, d, h, levels, seed=1, books=False):
    rng = random.Random(seed)
    for x in (-w / 2, w / 2):
        bx(name + "_lat", x - .014, x + .014, 0, d, 0, h, "wood")
    for k in range(levels + 1):
        z = .06 + k * (h - .08) / levels
        bx(name + "_ent", -w / 2, w / 2, 0, d, z - .022, z, "wood")
        if k == levels:
            break
        x = -w / 2 + .05
        while x < w / 2 - .14:
            if books and rng.random() < .75:
                for _ in range(rng.randint(3, 7)):
                    t = rng.uniform(.018, .04)
                    if x + t > w / 2 - .05:
                        break
                    bx(name + "_libro", x, x + t, .03, d * rng.uniform(.72, .88), z, z + rng.uniform(.19, .27),
                       rng.choice(("white", "charcoal", "taupe", "accent", "olive", "cream", "cloth_blue")))
                    x += t + .002
                x += rng.uniform(.05, .22)
            elif rng.random() < .55:
                r = rng.uniform(.040, .058)
                hh = rng.uniform(.11, .20)
                cy(name + "_frasco", r, hh, (x + r, d * .55, z + hh / 2), rng.choice(("ceramic", "grain", "accent", "cream")), verts=20)
                cy(name + "_tapa", r * .96, .018, (x + r, d * .55, z + hh + .009), "wood", verts=20)
                x += 2 * r + .03
            else:
                t = rng.uniform(.16, .26)
                if x + t < w / 2 - .02:
                    bx(name + "_canasta", x, x + t, .04, d - .03, z, z + rng.uniform(.13, .19), rng.choice(("rug", "taupe", "cream")), .015)
                x += t + .04


# ---------------------------------------------------------------- etapas
def materials(src):
    M.update(src)
    pbr = av.make_pbr_mat
    M["ceramic"] = pbr("Ceramica_Blanca", (.80, .80, .78), .12, coat_weight=.6, coat_roughness=.04)
    M["shade"] = pbr("Ceramica_Interior", (.62, .62, .60), .2)
    M["tile"] = pbr("Azulejo_Arena", (.52, .47, .40), .34, bump_scale=6, bump_strength=.04, color2=(.44, .395, .33), color_noise_scale=3)
    M["tile_dark"] = pbr("Azulejo_Grafito", (.115, .115, .115), .42, color2=(.08, .08, .082), color_noise_scale=8)
    M["cloth_blue"] = pbr("Tela_Azul", (.075, .115, .18), .9)
    M["grain"] = pbr("Granos", (.42, .27, .12), .8)


def remove(*prefixes):
    for o in [o for o in bpy.data.objects if o.name.startswith(prefixes)]:
        bpy.data.objects.remove(o, do_unlink=True)


def move(prefix, d):
    for o in bpy.data.objects:
        if o.name.startswith(prefix) and o.parent is None:
            o.location += Vector(d)


def lamp(name, loc):
    bpy.data.objects[name].location = loc


def downlight(name, x, y, z, energy, sx=.7, sy=.7):
    add_cyl(name + "_aro", .062, .014, (x, y, z), M["metal"], verts=20)
    add_cyl(name + "_foco", .042, .018, (x, y, z - .004), M["led"], verts=16)
    add_area_light("Luz_" + name, (x, y, z - .03), (0, 0, 0), energy, sx, sy, WARM)


def planta_alta():
    # El muro y la puerta fija de utilería cerraban el pasillo entre el acceso y la casa
    remove("Muro_Cierre_Pasillo", "Puerta_Pasillo")
    move("Sofa_Brazo_R", (.008, -.012, .004))  # sus caras coincidían con la base del sofá
    # Vestíbulo: la hoja de la puerta también se ve por dentro
    add_box("Acceso_Hoja_int", (1.16, .03, 2.66), (2.94, 11.605, ZS + 1.34), M["wood"], bevel=.004)
    add_box("Acceso_Jal_int", (.03, .05, 1.2), (3.36, 11.565, ZS + 1.2), M["metal"])
    at(3.49, 10.55, ZS, 90)
    bx("Vest_banca", -.75, .75, .02, .40, .38, .45, "wood", .01)
    for x in (-.62, .62):
        bx("Vest_banca_p", x - .02, x + .02, .05, .37, 0, .38, "metal")
    cushion("Vest_cojin", (.42, .14, .36), (-.42, .14, .64), "olive", (-.18, 0, 0), crown=.16, corner_pinch=.3, bevel_w=.025)
    bx("Vest_espejo", -.40, .40, .004, .02, .85, 2.15, "mirror")
    bx("Vest_espejo_m", -.42, .42, .0, .012, .83, 2.17, "metal")
    for i in range(5):
        cy("Vest_gancho", .018, .06, (.52 + i * .10, .03, 1.65), "wood", (math.pi / 2, 0, 0), 16)
    add_box("Vest_tapete", (.80, 1.7, .012), (2.72, 10.65, ZS + .007), M["rug"])
    downlight("Foco_Vest", 2.75, 10.4, ZT - .02, 70, .8, 1.6)
    # Estudio / recámara
    move("Cuadro_Studio", (.50, 0, 0))
    at(4.32, 13.50, ZS)
    bx("Est_vidrio", -.63, .63, -.006, .006, .02, 2.86, "glass")
    for x in (-.63, 0, .63):
        bx("Est_perfil", x - .02, x + .02, -.03, .03, 0, 2.88, "metal")
    at(6.56, 11.1, ZS, 90)
    bx("Est_sofa_b", -1.0, 1.0, .02, .90, .08, .26, "dark_wood", .012)
    cushion("Est_sofa_c", (1.96, .84, .20), (0, .46, .35), "cream", crown=.03, bevel_w=.035)
    for i in range(3):
        cushion(f"Est_sofa_r{i}", (.62, .20, .44), (-.65 + i * .65, .16, .64), ("cream", "taupe", "cream")[i], (-.16, 0, 0), crown=.10, corner_pinch=.2, bevel_w=.03)
    bx("Est_manta", .45, .95, .20, .92, .452, .468, "olive", .006)
    add_framed_artwork("Cuadro_Est2", (6.54, 11.1, ZS + 1.62), 1.30, .80, "X", M["metal"], bpy.data.materials["Cuadro_Sala"])
    at(3.68, 11.95, ZS, -90)
    shelves("Est_librero", 1.9, .30, 2.25, 6, 5, True)
    add_box("Est_tapete", (1.7, 2.2, .012), (4.85, 11.2, ZS + .007), M["rug"])
    door("Pta_Estudio", 3.69, 9.86, ZS, 90)
    # Baño de planta alta
    at(6.75, 9.20, ZS, 90)
    vanity("BPA_lav", .78, .42)
    at(5.38, 8.03, ZS, 0)
    wc("BPA_wc")
    at(6.30, 8.03, ZS, 0)
    shower("BPA_reg", .90, .84, open_w=.42)
    at(6.755, 8.46, ZS, 90)
    bx("BPA_muro", -.41, .41, 0, .014, 0, 2.35, "tile")
    door("Pta_BPA", 4.86, 9.60, ZS, 0, .80)
    bx("BPA_barra", 1.05, 1.60, -.02, .0, 1.30, 1.32, "metal")
    bx("BPA_toalla", 1.12, 1.50, -.035, -.012, .78, 1.33, "white", .008)
    downlight("Foco_BPA", 5.75, 9.0, ZT - .02, 62)
    # Alacena
    at(6.94, 8.84, ZS, -90)
    shelves("Alacena", 1.52, .36, 2.45, 6, 11)
    downlight("Foco_Alacena", 7.95, 8.75, ZT - .02, 48)
    # Patio de servicio
    at(6.74, 11.55, ZS, -90)
    for i, n in enumerate(("Lavadora", "Secadora")):
        x = .15 + i * .66
        bx(n, x, x + .62, .03, .63, .02, .87, "white", .015)
        cy(n + "_aro", .205, .03, (x + .31, .635, .45), "alum", (math.pi / 2, 0, 0), 44)
        cy(n + "_puerta", .165, .04, (x + .31, .638, .45), "black_glass", (math.pi / 2, 0, 0), 44)
        bx(n + "_panel", x + .05, x + .57, .629, .636, .75, .83, "black_glass")
    bx("Serv_cub", -1.30, 1.45, .0, .66, .88, .92, "marble", .006)
    bx("Serv_mueble", -1.30, .12, .02, .62, .08, .88, "wood", .006)
    bx("Serv_tarja", -.98, -.42, .12, .54, .921, .926, "alum")
    bx("Serv_tarja_in", -.94, -.46, .16, .50, .925, .929, "shade")
    cy("Serv_grifo", .013, .32, (-.70, .07, 1.08), "metal")
    cy("Serv_grifo2", .011, .20, (-.70, .16, 1.24), "metal", (math.pi / 2, 0, 0))
    bx("Serv_alto", -1.30, 1.45, .0, .34, 1.62, 2.25, "wood", .006)
    for i in range(1, 5):
        bx("Serv_junta", -1.30 + i * .55 - .003, -1.30 + i * .55 + .003, .338, .343, 1.63, 2.24, "metal")
    bx("Serv_canasta", -.25, .10, .14, .48, .92, 1.12, "rug", .02)
    add_area_light("Luz_Servicio", (7.35, 11.55, ZS + 1.60), (0, 0, 0), 16, .20, 2.5, WARM)
    # Remate del plafón contra el muro del patio, donde quedaba una junta oscura
    for n, x0, x1, y0, y1 in (("a", 8.35, 8.72, 5.40, 9.83), ("b", 8.72, 8.88, 7.72, 9.83)):
        add_box("Remate_Plafon_" + n, (x1 - x0, y1 - y0, .014), ((x0 + x1) / 2, (y0 + y1) / 2, ZT - .009), M["stucco"])
    # Corona de muros en el mismo plano que el plafón: caras duplicadas que se veían negras
    for n in ("mesh-0", "mesh-1", "mesh-6", "mesh-7"):
        o = bpy.data.objects[n]
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z > .9 and abs((o.matrix_world @ f.calc_center_median()).z - ZT) < .005], context="FACES")
        bm.to_mesh(o.data)
        bm.free()
    # Respaldo negro que asomaba junto al refrigerador
    back = bpy.data.objects["Cocina_Fondo_Juntas"]
    back.scale.x = .97
    back.location.x += .05


def planta_baja():
    remove("Vestidor_P", "Vest_H", "Cama_Principal", "Banqueta_P", "Cama_Rec2", "Mueble_TV_SalaTV", "TV_SalaTV")
    mats = {"cream_fabric": M["cream"], "dark_wood": M["dark_wood"], "white_linen": M["white"], "taupe": M["taupe"],
            "wood": M["wood"], "dark_metal": M["metal"], "led": M["led"]}
    # Recámara principal: la cabecera tapaba el paso al vestidor; pasa al muro de la calle Zacatepec
    add_luxury_bed("Cama_PrincipalN", (7.10, 2.02, ZB), mats, M["charcoal"], 0, 1.80)
    lamp("Luz_BP1", (5.86, 1.30, ZB + 1.02))
    lamp("Luz_BP2", (8.34, 1.30, ZB + 1.02))
    at(7.1, 3.12, ZB)
    bx("Pie_cama_b", -.75, .75, .06, .40, .02, .30, "dark_wood", .01)
    cushion("Pie_cama", (1.52, .42, .14), (0, .23, .37), "cream", crown=.04, bevel_w=.03)
    move("Planta_RecP", (.10, 3.55, 0))
    move("Cuadro_RecP_N", (-.05, .635, 0))
    at(6.75, 5.37, ZB, 180)
    bx("Credenza_RecP", -.80, .80, .0, .38, .22, .62, "wood", .01)
    bx("Credenza_junta", -.004, .004, .379, .384, .24, .60, "metal")
    for i in range(3):
        bx("Credenza_libro", .30, .62, .10, .32, .62 + i * .03, .648 + i * .03, ("charcoal", "cream", "accent")[i])
    cy("Credenza_jarron", .07, .24, (-.50, .20, .74), "accent")
    door("Pta_RecP", 4.10, 5.33, ZB, 0)
    # Vestidor
    for n, y, deg, sd in (("A", .95, 0, 3), ("B", 4.31, 180, 8)):
        at(4.53, y, ZB, deg)
        wardrobe("Closet_" + n, 1.62, .56, 2.34, sd)
    downlight("Foco_Vestidor", 4.55, 2.54, ZBT - .01, 60, 1.0, 1.6)
    # Baño principal
    at(2.30, 2.62, ZB, -90)
    vanity("BPR_lav", 1.02, .42)
    at(2.92, 4.31, ZB, 180)
    wc("BPR_wc")
    at(2.91, .95, ZB)
    shower("BPR_reg", 1.22, 1.10, open_w=.60)
    at(2.30, 1.50, ZB, -90)
    bx("BPR_muro", -.55, .55, 0, .014, 0, 2.35, "tile")
    downlight("Foco_BPR", 2.95, 3.0, ZBT - .01, 60)
    downlight("Foco_BPR2", 2.95, 1.55, ZBT - .01, 24)
    # Sala TV
    at(4.44, 7.68, ZB, 90)
    bx("TV_mueble", -1.0, 1.0, .01, .38, .16, .50, "dark_wood", .01)
    bx("TV_panel", -1.0, 1.0, .0, .02, .50, 2.36, "wood")
    bx("TV_led", -.9, .9, .02, .026, .515, .525, "led_soft")
    bx("TV_pant", -.70, .70, .03, .065, .86, 1.66, "black_glass", .006)
    at(2.36, 7.68, ZB, -90)
    bx("TVs_base", -1.10, 1.10, .0, .90, .06, .24, "dark_wood", .01)
    for i in range(3):
        cushion(f"TVs_c{i}", (.70, .70, .20), (-.72 + i * .72, .54, .33), "cream", crown=.04, bevel_w=.03)
        cushion(f"TVs_r{i}", (.70, .20, .48), (-.72 + i * .72, .16, .60), "cream", (-.12, 0, 0), crown=.06, bevel_w=.03)
    for i, m in enumerate(("accent", "olive")):
        cushion(f"TVs_coj{i}", (.42, .14, .38), (-.80 + i * 1.6, .34, .60), m, (-.25, 0, 0), crown=.16, corner_pinch=.32, bevel_w=.025)
    add_box("TVs_tapete", (1.0, 2.5, .012), (3.55, 7.68, ZB + .008), M["rug"])
    downlight("Foco_TV", 3.3, 7.6, ZBT - .01, 70, 1.0, 2.0)
    downlight("Foco_PasilloPB", 3.6, 5.0, ZBT - .01, 34)
    # Recámara 1: clóset tras la cabecera, como en la A-1
    bed = bpy.data.objects["Cama_Rec1"]
    bed.location.y += .42
    bpy.context.view_layer.update()
    for o in [o for o in bed.children if o.name.split("_")[2] in ("buro", "lb", "ls") and o.matrix_world.translation.y < 6.6]:
        bpy.data.objects.remove(o, do_unlink=True)
    lamp("Luz_BR1", (5.36, 8.44, ZB + 1.02))
    at(4.65, 7.70, ZB, -90)
    bx("R1_closet", -1.05, 1.05, 0, .36, 0, 2.38, "wood")
    for i in range(1, 4):
        bx("R1_junta", -1.05 + i * .525 - .003, -1.05 + i * .525 + .003, .358, .363, .02, 2.36, "metal")
    move("Cuadro_Rec1", (0, .26, 0))
    at(6.75, 5.58, ZB)
    bx("R1_mesa", -.62, .62, .0, .44, .70, .74, "wood", .008)
    for x in (-.58, .58):
        bx("R1_mesa_p", x - .015, x + .015, .03, .41, 0, .70, "metal")
    for i in range(6):
        bx("R1_libro", -.50 + i * .035, -.475 + i * .035, .05, .22, .74, .94 + .02 * (i % 3), ("charcoal", "cream", "accent", "olive", "white", "cloth_blue")[i])
    cy("R1_lamp_b", .07, .02, (.42, .20, .75), "metal")
    cy("R1_lamp_t", .010, .36, (.42, .20, .93), "metal")
    cy("R1_lamp_p", .10, .13, (.42, .20, 1.14), "led_soft")
    add_framed_artwork("Cuadro_R1b", (6.75, 5.60, ZB + 1.62), .95, .62, "Y", M["metal"], bpy.data.materials["Cuadro_Recamara"])
    door("Pta_Rec1", 4.45, 5.60, ZB, 0)
    # Recámara 2: camas contra el muro de contención, como en la A-1
    for n, x, m in (("A", 5.95, "charcoal"), ("B", 7.55, "olive")):
        g = add_luxury_bed(f"Cama_Rec2{n}", (x, 11.49, ZB), mats, M[m], math.pi, .95)
        if n == "B":
            for o in [o for o in g.children if "_buro_" in o.name or "_lb_" in o.name or "_ls_" in o.name]:
                bpy.data.objects.remove(o, do_unlink=True)
    add_area_light("Luz_BR2", (6.76, 12.1, ZB + 1.05), (math.pi, 0, 0), 14, .2, .2, (1, .78, .45))
    move("Planta_Rec2", (.12, -2.72, 0))
    at(4.33, 11.30, ZB, -90)
    bx("R2_closet", -1.22, 1.22, 0, .50, 0, 2.38, "wood")
    for i in range(1, 4):
        bx("R2_junta", -1.22 + i * .61 - .003, -1.22 + i * .61 + .003, .498, .503, .02, 2.36, "metal")
    door("Pta_Rec2", 4.36, 8.98, ZB, 0)
    # Baño de planta baja, con regadera junto al cubo de luz
    at(4.14, 11.62, ZB, 90)
    vanity("BPB_lav", .92, .44)
    at(2.78, 12.56, ZB, 180)
    wc("BPB_wc")
    at(1.30, 10.67, ZB, -90)
    shower("BPB_reg", 1.18, .90, open_w=.58)
    door("Pta_BPB", 4.10, 10.12, ZB, 90, .80)
    downlight("Foco_BPB", 3.25, 11.3, ZBT - .01, 64)


def medio_bano_gym():
    def sp(n, x0, x1, y0, y1, z0, z1, m):
        add_box(n, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), M[m])
    sp("MBG_muro", 12.52, 12.62, 19.20, 20.35, ZC, 2.32, "stucco")
    sp("MBG_piso", 12.62, 14.90, 19.20, 20.35, ZC, ZC + .02, "tile_dark")
    sp("MBG_plafon", 12.62, 14.90, 19.20, 20.35, ZC + 2.62, ZC + 2.66, "stucco")
    sp("MBG_puerta", 13.85, 14.65, 19.20, 19.235, ZC + .02, ZC + 2.25, "wood")
    at(12.63, 19.80, ZC + .02, -90)
    wc("MBG_wc")
    at(14.25, 20.34, ZC + .02, 180)
    vanity("MBG_lav", .80, .38)
    downlight("Foco_MBG", 13.6, 19.75, ZC + 2.61, 46)


def canceles_patio():
    """Los canceles al patio pasan de una hoja a tres; la de en medio corre."""
    for i in range(3):
        o = bpy.data.objects[f"Vidrio_PB_{i}"]
        ys = [(o.matrix_world @ v.co).y for v in o.data.vertices]
        a, w = min(ys), (max(ys) - min(ys)) / 3
        for k in range(3):
            c = o.copy()
            c.data = o.data.copy()
            c.name = f"Vidrio_PB_{i}{'abc'[k]}"
            bpy.context.scene.collection.objects.link(c)
            c.scale.y /= 3
            c.location.y = a + w * (k + .5)
        bpy.data.objects.remove(o, do_unlink=True)


def escalera_interior():
    """El modelo traía dos escaleras encimadas. Queda la de la A-1 (baja hacia la calle Zacatepec), con huellas de madera."""
    remove("Escalon_", "Esc_LED_")
    z0, treads = -2.723, [(.67, 4.48, 5.69), (.79, 5.69, 5.99)] + [(.82 + .031 * i, 5.99 + .30 * i, 6.29 + .30 * i) for i in range(13)]
    for i, (x, a, b) in enumerate(treads):
        z = z0 + .17 * i + (.006 if i > 10 else 0) + (.02 if i > 12 else 0)
        add_box(f"EscInt_{i}", (2.12 - x, b - a + .02, .025), ((x + 2.12) / 2, (a + b) / 2 - .01, z + .0125), M["wood"], bevel=.004)
        if i % 3 == 1:
            add_box(f"EscInt_LED_{i}", (2.0 - x, .012, .012), ((x + 2.12) / 2, a + .004, z - .012), M["led_soft"])
    # Faltaban dos peldaños para llegar al nivel de la sala
    for n, a, b, z in (("a", 9.89, 10.19, -.14), ("b", 10.19, 10.49, .005), ("c", 10.49, 11.25, ZS)):
        if n != "a":
            add_box(f"EscInt_Base_{n}", (.89, b - a, z + .14), (1.675, (a + b) / 2, (z - .14) / 2), M["stucco"])
        add_box(f"EscInt_{n}", (.89, b - a + .02, .02), (1.675, (a + b) / 2 - .01, z + (.01 if n != "c" else -.004)), M["wood"], bevel=.004)


def build(src):
    materials(src)
    escalera_interior()
    canceles_patio()
    planta_alta()
    planta_baja()
    medio_bano_gym()
