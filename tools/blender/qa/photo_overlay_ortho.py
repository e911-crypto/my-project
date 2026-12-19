"""Наложение модели на фото с калиброванной камерой «поворотного стола» (фото Komatsu scene7, 2000 × 2000).

Камера каждого вида — ортогональная проекция x = cx + P·r/s, y = cy − P·up/s, P — точка в системе детали (мм),
r/up — базис вида (поворот стола 45°·k, подъём e; виды 09/10 — сбоку), параметры s, cx, cy — из калибровки по оболочке.
Рендер модели этой камерой (Workbench, светлый), затем на фото: синий — контур фото, красный — контур модели,
зелёный — рёбра рендера (отверстия, болты, бобышки). IoU силуэтов пишется в отчёт.

Запуск (bpy): python3 photo_overlay_ortho.py <blend> <module> <par.json> <photo_prefix> <out_dir> [виды через запятую]
OVL_EXCLUDE=префикс1,префикс2 — убрать из кадра детали, которых нет на фото.
module — модуль детали с L2W-системой: O (начало, Blender), E (столбцы u, v, w).
"""
import json
import math
import os
import sys

import numpy as np

blend, modname, parf, prefix, out = sys.argv[1:6]
views = sys.argv[6].split(",") if len(sys.argv) > 6 else ["05", "01", "09", "10", "03", "07"]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

bpy.ops.wm.open_mainfile(filepath=blend)
mod = __import__(modname)
O, E = np.asarray(mod.O, float), np.asarray(mod.E, float)
J = json.load(open(parf)); par = J["par"]; e = math.radians(J["e"]); SG = J.get("sg", 1.0)
ORD = {"05": 0, "06": 1, "07": 2, "08": 3, "01": 4, "02": 5, "03": 6, "04": 7}


def basis(n):
    if n in ("09", "10"):
        sx = 1 if n == "09" else -1
        return np.array([sx, 0, 0.0]), np.array([0, 0, -1.0])
    th = SG * math.radians(45) * ORD[n]
    r = np.array([math.cos(th), 0, -math.sin(th)]); f = np.array([math.sin(th), 0, math.cos(th)])
    return r, np.array([0, 1, 0]) * math.cos(e) - f * math.sin(e)


sc = bpy.context.scene
for o in list(sc.objects):
    if o.type in ("CAMERA", "LIGHT"):
        bpy.data.objects.remove(o)
    elif any(o.name.startswith(x) for x in os.environ.get("OVL_EXCLUDE", "").split(",") if x):
        bpy.data.objects.remove(o)               # детали, которых нет на фото (например клапан 6219-51-2700 на фото насоса)
cam_d = bpy.data.cameras.new("ovl"); cam_d.type = "ORTHO"; cam_d.clip_start = 0.01; cam_d.clip_end = 10
cam = bpy.data.objects.new("ovl", cam_d); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = "CYCLES"                     # без GPU: Workbench/EEVEE недоступны
sc.cycles.samples = 12; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 2
w = bpy.data.worlds.new("ovl"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.9, 0.9, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 1.2; sc.world = w
sc.render.film_transparent = True
sc.render.resolution_x = sc.render.resolution_y = 1000
sc.view_settings.view_transform = "Standard"
os.makedirs(out, exist_ok=True)
for n in views:
    r, up = basis(n); s, cx, cy = par[n]
    z = np.cross(r, up)
    Pc = (r * (1000 - cx) * s + up * (cy - 1000) * s) / 1000.0
    rw, uw, zw = E @ r, E @ up, E @ z
    R = Matrix(((rw[0], uw[0], zw[0]), (rw[1], uw[1], zw[1]), (rw[2], uw[2], zw[2])))
    loc = Vector(O + E @ Pc + zw * 2.0)
    cam.matrix_world = Matrix.Translation(loc) @ R.to_4x4()
    cam_d.ortho_scale = 2000 * s / 1000.0
    sc.render.filepath = os.path.join(out, "r_%s.png" % n)
    bpy.ops.render.render(write_still=True)
print("RENDERED", views)
