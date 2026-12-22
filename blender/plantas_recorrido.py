"""
Plantas en miniatura para el mapa del recorrido 360° (assets/recorrido/planta-*.svg).
Corta muros y muebles de casa_l8_propuesta.blend a la altura de cada nivel.
En el SVG, 100 unidades = 1 m, con x hacia la derecha y la calle Zacatepec (y = 0) abajo.
"""

import os

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "assets", "recorrido")
X0, X1, Y0, Y1 = -.6, 15.6, -.6, 21.2
SKIP = ("Arb", "Lav", "Pasto", "Zona", "Asset", "Jac", "Trep", "Muro_Verde", "Reed", "Agave", "Frente", "AzV", "Huerto", "Base_",
        "Cordi", "Vial", "Banqueta", "Arbusto", "Closet_", "Gim_Riel", "Ramas", "Planta", "Celosia", "Pantalla", "Plafon")


def section(z, zf):
    walls, furn = [], []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.name.startswith(SKIP) or len(o.data.polygons) > 60000:
            continue
        zs = [(o.matrix_world @ Vector(v)).z for v in o.bound_box]
        arch = o.name.startswith(("mesh-", "Gim_Muro", "Muro_", "MBG_muro"))
        h = z if arch else zf
        if min(zs) > h or max(zs) < h:
            continue
        me = o.data
        me.calc_loop_triangles()
        V = [o.matrix_world @ v.co for v in me.vertices]
        for t in me.loop_triangles:
            T, p = [V[i] for i in t.vertices], []
            for a, b in ((0, 1), (1, 2), (2, 0)):
                A, B = T[a], T[b]
                if (A.z - h) * (B.z - h) < 0:
                    q = A.lerp(B, (h - A.z) / (B.z - A.z))
                    p.append((q.x, q.y))
            if len(p) == 2 and all(X0 < x < X1 and Y0 < y < Y1 for x, y in p) and abs(p[0][0] - p[1][0]) + abs(p[0][1] - p[1][1]) > .015:
                (walls if arch else furn).append(p)
    return walls, furn


def path(segs):
    pt = lambda q: f"{(q[0] - X0) * 100:.0f} {(Y1 - q[1]) * 100:.0f}"
    return "".join(sorted({f"M{pt(a)}L{pt(b)}" for a, b in segs if pt(a) != pt(b)}))


def main():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "casa_l8_propuesta.blend"))
    os.makedirs(OUT, exist_ok=True)
    w, h = round((X1 - X0) * 100), round((Y1 - Y0) * 100)
    for name, z, zf in (("pb", -2.0, -2.50), ("pa", 1.45, .56), ("az", 3.45, 3.60)):
        walls, furn = section(z, zf)
        if name == "pa":  # cochera y gimnasio están 77 cm más abajo
            furn = [s for s in furn if s[0][1] < 13.4] + [s for s in section(z, 0.0)[1] if s[0][1] >= 13.4]
        ground = path(section(1.45, 9)[0]) if name == "az" else ""  # contorno de la casa bajo la azotea
        with open(os.path.join(OUT, f"planta-{name}.svg"), "w") as f:
            f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" fill="none" stroke-linecap="round">'
                    f'<path stroke="#d9d4c9" stroke-width="13" d="{ground}"/>'
                    f'<path stroke="#a8a196" stroke-width="5" d="{path(furn)}"/><path stroke="#2b2a27" stroke-width="13" d="{path(walls)}"/></svg>')
        print("[Planta]", name, len(walls), len(furn), flush=True)


main()
