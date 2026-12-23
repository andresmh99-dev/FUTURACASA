"""
Modelo para el recorrido a pie (assets/caminata/), con la luz ya calculada.

Cycles calcula en cada vértice la luz directa y la que rebota; el navegador solo la multiplica por el
color del material. Así se ve parecido a los renders y corre bien en un celular.

  casa.bin        geometría comprimida (zlib)
  casa.json       materiales, puertas y tabla de contenido de casa.bin
  horizonte.jpg   cielo y bosque alrededor de la casa (PASO=horizonte)
  *.jpg           cuadros

Uso: python blender/exportar_caminata.py   (SAMPLES=96; PASO=casa|horizonte, por omisión ambos)
"""

import json
import math
import os
import sys
import time
import zlib

import bpy
import bmesh
import numpy as np
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import export_web_glb as web
import render_tour_360 as base
from mapa_caminata import Z_SHIFT

OUT = os.environ.get("OUT", os.path.join(os.path.dirname(HERE), "assets", "caminata"))
BLEND = os.path.join(HERE, "casa_l8_propuesta.blend")

# Hojas móviles. giro: bisagra (x, y) y grados; corre: desplazamiento en y. El resto queda fijo.
PUERTAS = {
    "acceso": {"piezas": ("Acceso_Puerta", "Acceso_Hoja", "Acceso_Jal"), "giro": [2.365, 11.62, -88]},
    "bano_gym": {"piezas": ("Gim_Pta_Bano", "MBG_puerta"), "giro": [14.65, 19.06, 86]},
    "patio_0": {"piezas": ("Vidrio_PB_0b",), "corre": -1.18},
    "patio_1": {"piezas": ("Vidrio_PB_1b",), "corre": -.86},
    "patio_2": {"piezas": ("Vidrio_PB_2b",), "corre": -.89},
}
FOLLAJE = ("leaf", "blossom", "flowers", "Muro_Verde", "Trepadora", "ArbustoP", "Huerto_v", "Reed", "Agave", "Frente", "AzV_", "Lavanda",
           "stems", "bark", "Fol")
SIN_LUZ = ("Vidrio_ArchViz", "Espejo", "LED_Calido", "LED_Suave", "Cromo", "Aluminio_Inox")  # no dependen de la luz calculada


def largo_max(o):
    """Arista más larga permitida: fina en muros y pisos, donde se notan las sombras; gruesa en duelas y follaje."""
    n, d = o.name, sorted(o.dimensions)
    if any(f in n for f in FOLLAJE):
        return 9
    if n.startswith(("Terreno", "Vialidad")):
        return .9
    if n.startswith(("mesh-", "Losa", "Muro_Cont", "Gim_Piso", "Gim_Muro", "Grava", "Terraza")):
        return .27
    if d[1] < .3:
        return 1.2 if d[1] < .15 else .7
    return .4


def espejos():
    """Caras de cada espejo, por ambos lados: el navegador dibuja solo la que se ve de frente."""
    out = []
    for o in bpy.data.objects:
        if o.type == "MESH" and any(m and m.name == "Espejo" for m in o.data.materials):
            P = [o.matrix_world @ v.co for v in o.data.vertices]
            a, b = ([f(p[i] for p in P) for i in range(3)] for f in (min, max))
            ax = 0 if b[0] - a[0] < b[1] - a[1] else 1
            for s, e in ((-1, a), (1, b)):
                c = [(a[i] + b[i]) / 2 for i in range(3)]
                c[ax] = e[ax] + .002 * s
                out.append({"c": [round(v, 3) for v in c], "n": [s if i == ax else 0 for i in range(2)], "w": round(b[1 - ax] - a[1 - ax], 3), "h": round(b[2] - a[2], 3)})
    return out


def quitar_dobles(bm, otro):
    """El modelo original repite muros y pisos en el mismo plano; se borra lo que ya cubre otra cara."""
    bm.faces.ensure_lookup_table()
    bm.normal_update()
    tree = BVHTree.FromBMesh(bm)
    b2 = bmesh.new()
    b2.from_mesh(otro.data)
    tapa = BVHTree.FromBMesh(b2)
    b2.free()
    gone = set()
    for f in bm.faces:
        c = f.calc_center_median()
        if all(any(i < f.index and i not in gone and abs(n.dot(f.normal)) > .999 for _, n, i, _ in tree.find_nearest_range(q, .0008))
               or any(abs(n.dot(f.normal)) > .999 for _, n, _, _ in tapa.find_nearest_range(q, .0008))
               for q in (c, *(c.lerp(v.co, .97) for v in f.verts))):
            gone.add(f.index)
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in gone], context="FACES")
    print("[Casa] caras dobles:", len(gone), flush=True)


def juntar(src, encima=None):
    """Una sola malla con varios objetos: Cycles la calcula de una pasada."""
    dg = bpy.context.evaluated_depsgraph_get()
    names = list(PUERTAS)
    big = bmesh.new()
    part, uvl = big.faces.layers.int.new("pieza"), big.loops.layers.uv.new("UV")
    mats = []
    for o in src:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
        me.transform(o.matrix_world)
        if o.matrix_world.determinant() < 0:
            me.flip_normals()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        L = largo_max(o)
        for _ in range(9):
            e = [x for x in bm.edges if x.calc_length() > L]
            if not e:
                break
            bmesh.ops.subdivide_edges(bm, edges=e, cuts=1)
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        k = next((i + 1 for i, n in enumerate(names) if o.name.startswith(PUERTAS[n]["piezas"])), 0)
        slot = []
        for m in (me.materials or [None]):
            m = m or bpy.data.materials["Estuco_Blanco"]
            if m not in mats:
                mats.append(m)
            slot.append(mats.index(m))
        uv0 = bm.loops.layers.uv.active
        vs = [big.verts.new(v.co) for v in bm.verts]
        bm.verts.index_update()
        for f in bm.faces:
            try:
                g = big.faces.new([vs[v.index] for v in f.verts])
            except ValueError:
                continue
            g.smooth, g[part], g.material_index = f.smooth, k, slot[min(f.material_index, len(slot) - 1)]
            if uv0:
                for a, b in zip(g.loops, f.loops):
                    a[uvl].uv = b[uv0].uv
        bm.free()
        bpy.data.meshes.remove(me)
    if encima:
        quitar_dobles(big, encima)
    me = bpy.data.meshes.new("Casa_Unida")
    big.to_mesh(me)
    big.free()
    for m in mats:
        me.materials.append(m)
    for o in src:
        bpy.data.objects.remove(o, do_unlink=True)
    ob = bpy.data.objects.new("Casa_Unida", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def hornear(ob, passes, samples):
    """Resultado por esquina de triángulo (n, 3)."""
    me, sc = ob.data, bpy.context.scene
    at = me.color_attributes.get("luz") or me.color_attributes.new("luz", "FLOAT_COLOR", "CORNER")
    me.color_attributes.active_color = at
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = False
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type="DIFFUSE", pass_filter=passes, target="VERTEX_COLORS")
    c = np.empty(len(me.loops) * 4, np.float32)
    me.color_attributes["luz"].data.foreach_get("color", c)
    return c.reshape(-1, 4)[:, :3].copy()


def promediar(key, val):
    """Promedia las esquinas que comparten punto y normal: quita ruido y une triángulos vecinos."""
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.ravel()
    w = np.clip(val.mean(1) / .05, .001, 1)  # una esquina tapada por otra cara no oscurece a sus vecinas
    n = np.bincount(inv, w)
    return np.stack([np.bincount(inv, val[:, i] * w) / n for i in range(3)], 1), inv


def suavizar(pt, inv, tri, rounds=2):
    """Suaviza la luz entre vértices vecinos de una misma superficie."""
    a = inv[tri][:, [0, 1, 2, 1, 2, 0]].ravel()
    b = inv[tri][:, [1, 2, 0, 0, 1, 2]].ravel()
    for _ in range(rounds):
        w = np.clip(pt.mean(1) / .05, .001, 1)[b]
        nb = np.stack([np.bincount(a, pt[b, i] * w, len(pt)) for i in range(3)], 1) / np.maximum(np.bincount(a, w, len(pt)), 1e-6)[:, None]
        pt = pt * .5 + nb * .5
    return pt


def rgbe(c):
    m = np.maximum(c.max(1), 1e-9)
    e = np.clip(np.ceil(np.log2(m)), -20, 20)
    return np.concatenate([np.clip(c / np.exp2(e)[:, None] * 255 + .5, 0, 255), (e + 128)[:, None]], 1).astype(np.uint8)


def leer(ob, samples):
    """Triángulos del objeto con su color y su luz, por esquina."""
    me = ob.data
    get = lambda src, key, dim, t=np.float32: (lambda a: (src.foreach_get(key, a), a.reshape(-1, dim) if dim > 1 else a)[1])(np.empty(len(src) * dim, t))  # noqa: E731
    tri = get(me.loops, "vertex_index", 1, np.int64)
    d = {"mats": list(me.materials), "pos": get(me.vertices, "co", 3)[tri], "nor": get(me.corner_normals, "vector", 3), "uv": get(me.uv_layers["UV"].data, "uv", 2),
         "mat": get(me.polygons, "material_index", 1, np.int32), "piece": get(me.attributes["pieza"].data, "value", 1, np.int32)}
    d["col"] = hornear(ob, {"COLOR"}, 1)
    luz = np.minimum(hornear(ob, {"DIRECT", "INDIRECT"}, samples), 60)
    key = np.concatenate([np.round(d["pos"] * 500), np.round(d["nor"] * 20), np.repeat(d["piece"], 3)[:, None]], 1).astype(np.int32)
    pt, inv = promediar(key, luz)
    d["luz"] = suavizar(pt, inv, np.arange(len(tri)).reshape(-1, 3))[inv]
    return d


def casa():
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    base.configure_cycles(16)
    web.aligerar(conservar_luces=True, hojas=2)
    bpy.context.view_layer.update()
    mirrors = espejos()
    src = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render]
    muros, piezas = ([o for o in src if (o.name.startswith("mesh-") or "Cuadro" in o.name or any(m and m.name == "Rattan_Tejido" for m in o.data.materials)) == k] for k in (True, False))
    resto = juntar(piezas)
    arq = juntar(muros, resto)
    n = int(os.environ.get("SAMPLES", "96"))
    print(f"[Casa] {len(arq.data.polygons)} + {len(resto.data.polygons)} triángulos, {time.time() - t0:.0f} s", flush=True)

    # Muros y pisos del modelo original no tienen un lado definido: se calculan por los dos y se dibuja el que recibe luz
    lados = [leer(resto, n), leer(arq, n)]
    arq.data.flip_normals()
    lados.append(leer(arq, n))
    print(f"[Casa] luz calculada, {time.time() - t0:.0f} s", flush=True)
    mats = list(dict.fromkeys(m for d in lados for m in d["mats"]))
    names = [m.name for m in mats]
    for d in lados:
        d["mat"] = np.array([mats.index(m) for m in d["mats"]])[d["mat"]]
    pos, nor, uv, mat, piece, col, luz = (np.concatenate([d[k] for d in lados]) for k in ("pos", "nor", "uv", "mat", "piece", "col", "luz"))

    lo, hi = pos.min(0), pos.max(0)
    q = np.round((pos - lo) / (hi - lo) * 65535).astype("<u2")
    n8 = np.round(nor * 127).astype(np.int8)
    rec = np.zeros(len(pos), dtype=[("p", "<u2", 3), ("x", "<u2"), ("n", "i1", 4), ("l", "u1", 4), ("uv", "<f4", 2)])
    rec["p"], rec["n"][:, :3], rec["l"], rec["uv"] = q, n8, rgbe(luz), uv
    meta = {"min": [float(v) for v in lo], "max": [float(v) for v in hi], "dz": Z_SHIFT, "materiales": [], "tramos": [],
            "puertas": [{k: v for k, v in d.items() if k != "piezas"} | {"id": n} for n, d in PUERTAS.items()], "espejos": mirrors}
    for k, d in enumerate(meta["puertas"]):
        c = pos[np.repeat(piece == k + 1, 3)]
        d["centro"] = [round(float(v), 2) for v in (*((c.min(0) + c.max(0)) / 2)[:2], c[:, 2].min())]
    white = np.array([.2126, .7152, .0722])
    blobs, off = [], 0

    def add(a):
        nonlocal off
        # Un byte de cada valor por bloque: comprime mejor
        b = np.ascontiguousarray(a).view(np.uint8).reshape(len(a), -1).T.tobytes()
        blobs.append(b)
        off += len(b)
        return off - len(b)

    # Estuco pegado dos veces en el original y caras encerradas en muros: sin luz no se ven
    lum = (luz @ white).reshape(-1, 3).max(1)
    for i, n in enumerate(names):
        c = col.reshape(-1, 3, 3)[mat == i].reshape(-1, 3)
        bsdf = next((x for x in mats[i].node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
        val = lambda s, d: float(bsdf.inputs[s].default_value) if bsdf else d  # noqa: E731
        meta["materiales"].append({"nombre": n, "color": [round(float(v), 4) for v in c.mean(0)], "rugosidad": round(val("Roughness", .8), 3), "metal": round(val("Metallic", 0), 3)})
        for k in range(len(PUERTAS) + 1):
            f = (mat == i) & (piece == k)
            if n not in SIN_LUZ and k == 0:
                f &= lum > .015
            if not f.any():
                continue
            r = rec[np.repeat(f, 3)]
            if "Cuadro" not in n:
                r["uv"] = 0
            u, ix = np.unique(r, return_inverse=True)
            ix = ix.ravel().reshape(-1, 3).astype("<u4")
            ix = ix[(ix[:, 0] != ix[:, 1]) & (ix[:, 1] != ix[:, 2]) & (ix[:, 0] != ix[:, 2])]
            # Vértices en orden de uso e índices como diferencias
            _, first = np.unique(ix.ravel(), return_index=True)
            order = ix.ravel()[np.sort(first)]
            new = np.empty(len(u), np.int64)
            new[order] = np.arange(len(order))
            u, ix = u[order], new[ix].ravel()
            d = np.diff(ix, prepend=0).astype("<i4")
            pd = np.diff(u["p"].astype(np.int32), axis=0, prepend=0).astype("<u2")  # módulo 65536
            ps = pos[np.repeat(f, 3)]
            t = {"material": i, "caja": [[round(float(v), 2) for v in g] for g in (ps.min(0), ps.max(0))], "puerta": k - 1, "nv": len(u), "ni": len(ix), "p": add(pd), "n": add(u["n"]), "l": add(u["l"]), "i": add(d)}
            if u["uv"].any():
                t["uv"] = add(u["uv"])
            meta["tramos"].append(t)
    raw = b"".join(blobs)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "casa.bin"), "wb") as f:
        f.write(zlib.compress(raw, 9))
    for n, m in ((n, m) for n, m in zip(names, mats) if "Cuadro" in n):
        img = next(x.image for x in m.node_tree.nodes if x.type == "TEX_IMAGE")
        guardar(img, n)
    for m in meta["materiales"]:
        t = os.path.join(OUT, m["nombre"].split(".")[0] + ".jpg")
        if os.path.exists(t):
            m["textura"] = os.path.basename(t)
    meta["bytes"] = os.path.getsize(os.path.join(OUT, "casa.bin"))
    with open(os.path.join(OUT, "casa.json"), "w") as f:
        json.dump(meta, f, separators=(",", ":"))
    nt = sum(t["ni"] for t in meta["tramos"]) // 3
    print(f"[Casa] {nt} triángulos, {sum(t['nv'] for t in meta['tramos'])} vértices, {os.path.getsize(os.path.join(OUT, 'casa.bin')) / 1e6:.1f} MB, {time.time() - t0:.0f} s", flush=True)


def guardar(img, name):
    s = bpy.context.scene.render.image_settings
    s.file_format, s.quality = "JPEG", 85
    c = img.copy()
    if max(c.size) > 768:
        k = 768 / max(c.size)
        c.scale(int(c.size[0] * k), int(c.size[1] * k))
    w, h = c.size
    from PIL import Image
    a = np.empty(w * h * 4, np.float32)
    c.pixels.foreach_get(a)
    Image.fromarray((np.clip(a.reshape(h, w, 4)[::-1, :, :3], 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, name + ".jpg"), quality=85)


def horizonte():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    for o in list(bpy.data.objects):
        if o.type == "LIGHT" or (o.type == "MESH" and not o.name.startswith(("Asset_", "Terreno", "Vialidad", "Cordillera"))):
            bpy.data.objects.remove(o, do_unlink=True)
    sc, w = bpy.context.scene, int(os.environ.get("RES", "4096"))
    base.configure_cycles(int(os.environ.get("SAMPLES", "24")), w, w // 2)
    cd = bpy.data.cameras.new("Cam_H")
    cd.type, cd.panorama_type = "PANO", "EQUIRECTANGULAR"
    cam = bpy.data.objects.new("Cam_H", cd)
    cam.location, cam.rotation_euler = (7.5, 9, 1.8), (math.radians(90), 0, math.radians(-90))
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.view_settings.exposure = -1.95
    sc.render.image_settings.quality = 85
    os.makedirs(OUT, exist_ok=True)
    sc.render.filepath = os.path.join(OUT, "horizonte.jpg")
    bpy.ops.render.render(write_still=True)
    print("[Casa] horizonte listo", sc.view_settings.view_transform, sc.view_settings.look, flush=True)


if __name__ == "__main__":
    paso = os.environ.get("PASO", "casa,horizonte")
    if "casa" in paso:
        casa()
    if "horizonte" in paso:
        horizonte()
