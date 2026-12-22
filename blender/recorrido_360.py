"""
Recorrido 360° de la propuesta: una vista equirectangular por espacio.

Uso:  python blender/recorrido_360.py      (requiere blender/casa_l8_propuesta.blend)
Variables: STOPS=cocina,studio  RES=3072  SAMPLES=64  OUT=carpeta
"""

import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import render_tour_360 as base
from render_tour_360 import terrain_height

ZP, ZB, ZC, ZS, ZR = base.Z_PATIO, base.Z_SOTANO, base.Z_COCHERA, base.Z_SALA, 3.28

# id: (x, y, z de la cámara, exposición). tour360.js usa las mismas x, y, z.
STOPS = {
    "esquina": (12.0, -4.3, round(terrain_height(12.0, -4.3) + 1.75, 2), -1.95),
    "frente": (-3.6, 15.6, round(terrain_height(-3.6, 15.6) + 1.75, 2), -1.95),
    "cochera": (7.70, 16.95, ZC + 1.60, -1.55),
    "escalera_azotea": (7.55, 19.35, ZC + 1.60, -1.55),
    "andador": (9.35, 13.92, ZC + 1.60, -1.60),
    "gimnasio": (10.55, 16.90, ZC + 1.60, -1.50),
    "bano_gym": (13.55, 19.62, ZC + 1.55, -1.60),
    "vestibulo": (2.70, 9.85, ZS + 1.55, -1.55),
    "pasillo": (2.75, 6.60, ZS + 1.55, -1.60),
    "cocina": (7.55, 6.50, ZS + 1.55, -1.60),
    "sala": (5.40, 1.35, ZS + 1.48, -1.72),
    "studio": (4.95, 11.10, ZS + 1.50, -1.50),
    "bano_pa": (5.50, 9.10, ZS + 1.52, -1.60),
    "servicio": (8.05, 9.95, ZS + 1.55, -1.55),
    "sala_tv": (3.62, 6.30, ZB + 1.50, -1.60),
    "principal": (6.15, 4.25, ZB + 1.50, -1.65),
    "vestidor": (4.75, 2.54, ZB + 1.50, -1.60),
    "bano_principal": (3.08, 3.25, ZB + 1.50, -1.60),
    "rec1": (7.75, 6.70, ZB + 1.50, -1.65),
    "rec2": (6.75, 9.85, ZB + 1.50, -1.65),
    "bano_pb": (3.15, 11.05, ZB + 1.50, -1.60),
    "patio": (10.55, 5.20, ZP + 1.62, -1.45),
    "terraza_patio": (12.75, 10.15, ZP + 1.80, -1.45),
    "azotea": (12.55, 15.00, ZR + 1.65, -1.85),
    "azotea_verde": (6.90, 14.45, ZR + 1.65, -1.90),
}


def main():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "casa_l8_propuesta.blend"))
    sc = bpy.context.scene
    w = int(os.environ.get("RES", "3072"))
    base.configure_cycles(int(os.environ.get("SAMPLES", "64")), w, w // 2)
    sc.cycles.adaptive_threshold = 0.03
    sc.render.use_persistent_data = True
    sc.render.image_settings.quality = 88
    cd = bpy.data.cameras.new("Cam_Recorrido")
    cd.type = "PANO"
    cd.panorama_type = "EQUIRECTANGULAR"
    cam = bpy.data.objects.new("Cam_Recorrido", cd)
    cam.rotation_euler = (math.radians(90), 0, math.radians(-90))  # centro de la imagen = +x
    sc.collection.objects.link(cam)
    sc.camera = cam
    out = os.environ.get("OUT", os.path.join(os.path.dirname(HERE), "assets", "recorrido"))
    os.makedirs(out, exist_ok=True)
    for n in [s for s in os.environ.get("STOPS", ",".join(STOPS)).split(",") if s]:
        x, y, z, sc.view_settings.exposure = STOPS[n]
        cam.location = (x, y, z)
        sc.render.filepath = os.path.join(out, n + ".jpg")
        bpy.ops.render.render(write_still=True)
        print("[Recorrido] listo", n, flush=True)


if __name__ == "__main__":
    main()
