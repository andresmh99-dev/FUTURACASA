"""
Mapa de piso para el recorrido a pie (assets/caminata.json, lo usa caminar.js).

Para cada celda de 8 cm guarda las alturas donde cabe una persona: piso firme, 1.78 m libres y
17 cm de holgura alrededor del cuerpo. Las puertas y canceles de PUERTAS no estorban, porque
caminar.js los abre al acercarse. Solo se conserva lo que se alcanza caminando desde la calle.

Uso: python blender/mapa_caminata.py   (requiere blender/casa_l8_propuesta.blend)
"""

import base64
import json
import math
import os
import sys
import zlib
from collections import deque

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = os.path.join(os.path.dirname(HERE), "assets", "caminata.json")
C, X0, Y0, X1, Y1 = .08, -5.0, -5.4, 16.0, 21.2
STEP, RADIUS, HEAD, Z_SHIFT = .27, .17, 1.78, 3.093  # Z_SHIFT: mismo origen que export_web_glb.py
START = (-3.6, 15.6)

# Hojas que caminar.js abre: prefijo del objeto
PUERTAS = ("Acceso_Puerta", "Acceso_Hoja", "Acceso_Jal", "Gim_Pta_Bano", "MBG_puerta", "Vidrio_PB_0b", "Vidrio_PB_1b", "Vidrio_PB_2b")
# Plantas y adornos que no detienen a nadie, y luces o tapetes al ras
LIBRES = ("Arb_", "Arb", "Lav", "Pasto", "Zona_", "Asset_", "Jac_", "Trep", "Muro_Verde", "Reed", "Agave", "Frente", "AzV_", "Huerto_v",
          "Borde_", "Cordillera", "Ramas", "Cam_Rec", "LED", "Tapete", "Esc_LED", "EscPatio_LED", "EscInt_LED")
# No se camina encima
MUEBLES = ("Agua", "Sofa", "Roca", "Camin", "Cam_banda", "Banca")


def collision_tree():
    verts, tris, owner = [], [], []
    dg = bpy.context.evaluated_depsgraph_get()
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render or o.name.startswith(PUERTAS):
            continue
        if o.name.startswith(LIBRES) and not o.name.endswith("_trunk"):
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        n, mw = len(verts), o.matrix_world
        verts += [mw @ v.co for v in me.vertices]
        tris += [tuple(n + i for i in t.vertices) for t in me.loop_triangles]
        owner += [o.name] * len(me.loop_triangles)
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, tris), owner


def main():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "casa_l8_propuesta.blend"))
    tree, owner = collision_tree()
    nx, ny = round((X1 - X0) / C), round((Y1 - Y0) / C)
    up, down = Vector((0, 0, 1)), Vector((0, 0, -1))
    memo = {}

    def floors(i, j):
        """Alturas transitables de la celda, de abajo hacia arriba."""
        if (i, j) in memo:
            return memo[i, j]
        x, y, z, res = X0 + (i + .5) * C, Y0 + (j + .5) * C, 6.5, []
        for _ in range(40):
            hit, n, tri, _ = tree.ray_cast(Vector((x, y, z)), down)
            if hit is None:
                break
            z = hit.z - .003
            if owner[tri].startswith(MUEBLES):
                continue
            if abs(n.z) < .75 or (res and res[-1] - hit.z < .3):
                continue
            top = tree.ray_cast(Vector((x, y, hit.z + .01)), up, HEAD)[0]
            if top is not None:
                continue
            if all(tree.find_nearest(Vector((x, y, hit.z + h)), RADIUS)[0] is None for h in (.44, .75, 1.05, 1.35, 1.65)):
                res.append(hit.z)
        memo[i, j] = res[::-1]
        return memo[i, j]

    s = (int((START[0] - X0) / C), int((START[1] - Y0) / C))
    seen, queue = {(*s, 0)}, deque([(*s, 0)])
    while queue:
        i, j, k = queue.popleft()
        z = floors(i, j)[k]
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p, q = i + a, j + b
            if 0 <= p < nx and 0 <= q < ny:
                for m, w in enumerate(floors(p, q)):
                    if abs(w - z) <= STEP and (p, q, m) not in seen:
                        seen.add((p, q, m))
                        queue.append((p, q, m))
    cells = {}
    for i, j, k in seen:
        cells.setdefault((i, j), []).append(floors(i, j)[k])
    layers = max(map(len, cells.values()))
    grid = np.zeros((layers, ny, nx), "<u2")  # 0 = no se pasa; si no, centímetros + 1000 sobre el origen web
    for (i, j), zs in cells.items():
        for k, z in enumerate(sorted(zs)):
            grid[k, j, i] = round((z + Z_SHIFT) * 100) + 1000

    # Comprobación: a cada parada del recorrido 360° se debe poder llegar caminando
    from recorrido_360 import STOPS
    for n, (x, y, z, _) in STOPS.items():
        near = [(math.hypot(X0 + (i + .5) * C - x, Y0 + (j + .5) * C - y), v) for (i, j), zs in cells.items() for v in zs if 1.2 < z - v < 2.1]
        d = min(near, default=(99, 0))[0]
        print("[Caminata]", "llega" if d < .5 else "NO LLEGA", n, round(d, 2), flush=True)
    with open(OUT, "w") as f:
        json.dump({"cell": C, "x0": X0, "y0": Y0, "nx": nx, "ny": ny, "layers": layers,
                   "data": base64.b64encode(zlib.compress(grid.tobytes(), 9)).decode()}, f)
    np.save(os.environ["DEBUG"], grid) if "DEBUG" in os.environ else None
    print("[Caminata]", len(seen), "celdas,", layers, "niveles,", os.path.getsize(OUT) // 1024, "KB")

if __name__ == "__main__":
    main()
