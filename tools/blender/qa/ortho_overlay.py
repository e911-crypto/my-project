"""Наложение узла на виды чертежа (22.12.2026): контуры модели (границы деталей + изломы нормалей) в масштабе листа поверх чертежа.

  VIEWS='{"rear": {"img": "v_rear.png", "u": [601.5, 0.0, -0.00212], "v": [832.5, 2.133, -0.00212], "box": [70, 320, 1140, 1460]}}' \
  SHIFT=0,0.225,0.070 [ZOOM=1.4] [SKIP=regex] python3 ortho_overlay.py <узел.blend> <папка>

Вид: img — рисунок; u / v — [пиксель, координата, м на пиксель] по горизонтали и вертикали листа; box — вырезка листа.
Имя вида задаёт направление взгляда: rear (смотрим вперёд, x влево листа), front (назад), left (смотрим справа налево … вперёд — влево листа),
top (сверху, назад — вверх листа). SHIFT — сдвиг узла в машине, вычитается. Выход: <вид>_ovl.png (синее — модель, серое — чертёж)."""
import json
import os
import re
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

src, out = sys.argv[-2:]
V = json.loads(os.environ["VIEWS"]); Z = float(os.environ.get("ZOOM", "1.4")); sh = [float(t) for t in os.environ.get("SHIFT", "0,0,0").split(",")]
bpy.ops.wm.open_mainfile(filepath=src)
scn = bpy.context.scene; skip = os.environ.get("SKIP")
rng = np.random.default_rng(3)
mat = bpy.data.materials.new("id"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
oi = nt.nodes.new("ShaderNodeObjectInfo"); g = nt.nodes.new("ShaderNodeNewGeometry"); em = nt.nodes.new("ShaderNodeEmission"); mo = nt.nodes.new("ShaderNodeOutputMaterial")
mx = nt.nodes.new("ShaderNodeVectorMath"); mx.operation = 'MULTIPLY_ADD'; mx.inputs[1].default_value = (0.22, 0.22, 0.22); nt.links.new(g.outputs["Normal"], mx.inputs[0])
nt.links.new(oi.outputs["Color"], mx.inputs[2]); nt.links.new(mx.outputs[0], em.inputs["Color"]); nt.links.new(em.outputs[0], mo.inputs[0])
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    if skip and re.search(skip, o.name):
        o.hide_render = True; continue
    o.data.materials.clear(); o.data.materials.append(mat); o.color = (*rng.uniform(0.25, 0.75, 3), 1)
    n = len(o.data.polygons); o.data.polygons.foreach_set("use_smooth", np.zeros(n, bool)); o.data.polygons.foreach_set("material_index", np.zeros(n, np.int32))
eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
scn.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
scn.eevee.taa_render_samples = 1; scn.view_settings.view_transform = 'Raw'; scn.render.film_transparent = True; scn.render.image_settings.color_mode = 'RGBA'
cd = bpy.data.cameras.new("c"); cd.type = 'ORTHO'; cd.clip_end = 60; cam = bpy.data.objects.new("c", cd); scn.collection.objects.link(cam); scn.camera = cam
AX = {"rear": (Vector((1, 0, 0)), Vector((0, 0, 1))), "front": (Vector((1, 0, 0)), Vector((0, 0, 1))), "left": (Vector((0, -1, 0)), Vector((0, 0, 1))),
      "right": (Vector((0, -1, 0)), Vector((0, 0, 1))), "top": (Vector((1, 0, 0)), Vector((0, -1, 0)))}
for name, d in V.items():
    x0, y0, x1, y1 = d["box"]; (pu, cu, ku), (pv, cv, kv) = d["u"], d["v"]
    eu, ev = AX[name.split("_")[0]]
    uu = lambda px: cu + (px - pu) * ku
    vv = lambda py: cv + (py - pv) * kv
    su, sv = np.sign(ku), -np.sign(kv)
    r = eu * su; up = ev * sv; back = r.cross(up)
    uc, vc = 0.5 * (uu(x0) + uu(x1)), 0.5 * (vv(y0) + vv(y1))
    S = Vector((sh[0], -sh[2], sh[1]))
    c = eu * uc + ev * vc + S; c += back * (25.0 - (c.dot(back)))
    cam.matrix_world = Matrix((( r.x, up.x, back.x, c.x), (r.y, up.y, back.y, c.y), (r.z, up.z, back.z, c.z), (0, 0, 0, 1)))
    W, H = int((x1 - x0) * Z), int((y1 - y0) * Z); scn.render.resolution_x, scn.render.resolution_y = W, H
    cd.ortho_scale = max((x1 - x0) * abs(ku), (y1 - y0) * abs(kv))
    f = os.path.join(out, name + "_id.png"); scn.render.filepath = f; bpy.ops.render.render(write_still=True)
    from PIL import Image
    a = np.asarray(Image.open(f)).astype(float); E = np.zeros(a.shape[:2])
    for ch in range(4):
        E = np.maximum(E, np.maximum(np.abs(np.diff(a[..., ch], axis=0, prepend=a[:1, :, ch])), np.abs(np.diff(a[..., ch], axis=1, prepend=a[:, :1, ch]))))
    b = np.asarray(Image.open(d["img"]).convert("L").crop((x0, y0, x1, y1)).resize((W, H), Image.LANCZOS)).astype(float)
    o = np.stack([170 + b * 0.333] * 3, -1); k = E > 14
    o[k] = (20, 60, 235)
    Image.fromarray(o.clip(0, 255).astype(np.uint8)).save(os.path.join(out, name + "_ovl.png")); print("OVL", name, W, H, flush=True)
