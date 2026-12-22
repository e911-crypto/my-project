"""Быстрые глиняные виды узла для своей проверки (22.12.2026, из черновика clay.py партии 2 охлаждения): серая глина, белый фон,
солнце; резиновые рукава — красные, трубы — тёмные, крепёж — светлый. Не для показа заказчику (показ — photo_view.py).

  VIEWS='{"left": [[2.9,-2.4,3.2],[1.0,-4.3,2.15]]}' [RUBBER=6E141,6E151] python3 clay_views.py <scene.blend> <папка>

VIEWS — имя вида → [точка камеры, точка цели] в координатах Blender. Кадры 900 × 700, EEVEE."""
import json
import os
import sys

import bpy
from mathutils import Vector

src, out = sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=src)
scn = bpy.context.scene
eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
scn.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
w = bpy.data.worlds.new("w"); scn.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.2
scn.view_settings.view_transform = 'Standard'
RUBBER = tuple(s for s in os.environ.get("RUBBER", "6E141,6E151").split(",") if s)


def mat(c):
    m = bpy.data.materials.new("c"); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = 0.6; return m


G = mat((0.55, 0.55, 0.55)); RD = mat((0.75, 0.15, 0.05)); DK = mat((0.25, 0.25, 0.27)); ZN = mat((0.75, 0.75, 0.72))
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    m = G
    if any(r in o.name for r in RUBBER) or o.name.startswith("hose@"):
        m = RD
    elif o.name.startswith(("tube@", "ca_tube")):
        m = DK
    elif o.name.startswith(("clamp", "bolt", "nut", "washer", "clip")):
        m = ZN
    o.data.materials.clear(); o.data.materials.append(m)
sun = bpy.data.lights.new("s", "SUN"); sun.energy = 3.5; so = bpy.data.objects.new("s", sun); scn.collection.objects.link(so)
so.rotation_euler = (0.7, 0.2, 0.6)
cam = bpy.data.cameras.new("c"); cam.lens = 45; co = bpy.data.objects.new("c", cam); scn.collection.objects.link(co); scn.camera = co
for nm, (cp, tg) in json.loads(os.environ["VIEWS"]).items():
    co.location = Vector(cp); d = Vector(tg) - co.location
    co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    scn.render.resolution_x, scn.render.resolution_y = 900, 700
    scn.render.filepath = os.path.join(out, "clay_%s.png" % nm); bpy.ops.render.render(write_still=True)
