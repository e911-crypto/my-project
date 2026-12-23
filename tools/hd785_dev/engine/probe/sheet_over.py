"""Рёбра модели поверх листа стр. 328 (вид справа): python3 sheet_over.py <смесь.blend> <картинка> <x0px> <y400px> <пкс/мм> <выход> 'regex=цвет' …"""
import bpy, sys, re, math
import numpy as np
from PIL import Image, ImageDraw
f, pic, x0, y4, k, out = sys.argv[1:7]; x0, y4, k = map(float, (x0, y4, k))
bpy.ops.wm.open_mainfile(filepath=f); bpy.context.view_layer.update()
Z = 2; im = Image.open(pic).convert("RGB"); im = im.resize((im.width * Z, im.height * Z), Image.LANCZOS); im = Image.blend(im, Image.new("RGB", im.size, "white"), .45); d = ImageDraw.Draw(im)
for a in sys.argv[7:]:
    rx, col = a.rsplit("=", 1); n = 0
    for o in bpy.data.objects:
        if o.type != "MESH" or not re.search(rx, o.name): continue
        import bmesh
        bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); n += 1
        V = np.array([v.co for v in bm.verts]) * 1e3; print(o.name[:40], V.min(0).round(), V.max(0).round())
        for e in bm.edges:
            if len(e.link_faces) == 2:
                p, q = e.link_faces; s1, s2 = p.normal.y, q.normal.y      # вид с правого борта: взгляд вдоль −Y (R.H. = +Y)
                if not ((s1 > 0) != (s2 > 0) or (max(s1, s2) > 0 and p.normal.angle(q.normal, 0) > .6)): continue
            A, B = [v.co * 1e3 for v in e.verts]
            d.line([((x0 + A.x * k) * Z, (y4 - (A.z - 400) * k) * Z), ((x0 + B.x * k) * Z, (y4 - (B.z - 400) * k) * Z)], fill=col, width=1)
        bm.free()
im.crop((0, 0, im.width, im.height)).save(out)
