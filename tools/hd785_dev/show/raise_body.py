"""Поднятый кузов для показа: python3 raise_body.py <show.blend> <out.blend> [угол, град]
Кузов (коллекция body) поворачивается вокруг оси шарнира PIV (машина: y 2,88, z −2,64; ось — x) на угол полного подъёма
59,5° (48° пола к земле по чертежу Komatsu + наклон пола 11,5° в опущенном положении). Камнеотбойники 561-74-81620 висят
свободно на пальце и после поворота возвращаются в отвес. Цилиндры подъёма (T3130): шток с проушиной остаётся на нижнем пальце
рамы, гильза с головкой и плитой уходит вдоль новой оси к верхнему пальцу кузова, ступень 2 — на долю хода 1040 / 2085
(мануал: ходы 1045 + 1040). Состав групп — по каталожным номерам деталей цилиндра (hd785_hoist, рис. 696)."""
import bpy, sys, math
from mathutils import Vector, Matrix
args = [a for a in sys.argv if a.endswith('.blend')]
src, dst = args[-2], args[-1]
ang = float(sys.argv[-1]) if not sys.argv[-1].endswith('.blend') else 48.0 + math.degrees(math.atan2(3.88 - 2.60, 1.00 + 5.29))
bpy.ops.wm.open_mainfile(filepath=src)
G2B = lambda x, y, z: Vector((x, -z, y))
PIV = G2B(0.0, 2.88, -2.64)
R = Matrix.Translation(PIV) @ Matrix.Rotation(math.radians(-ang), 4, 'X') @ Matrix.Translation(-PIV)
body = [o for o in bpy.data.collections['body'].all_objects]
for o in body:
    o.matrix_world = R @ o.matrix_world
# камнеотбойники — в отвес вокруг своего пальца (палец 581-74-11361: ось x через (y 2,97; z −2,78) кузова)
for o in body:
    if o.name.startswith('plate@561-74-81620'):
        sx = 1 if (o.matrix_world @ Vector(o.bound_box[0])).x + (o.matrix_world @ Vector(o.bound_box[6])).x > 0 else -1
        pin = R @ G2B(sx * 1.7505, 2.97, -2.78)
        o.matrix_world = Matrix.Translation(pin) @ Matrix.Rotation(math.radians(ang), 4, 'X') @ Matrix.Translation(-pin) @ o.matrix_world
# цилиндры подъёма
BOT, TOP = (1.2, 0.985, -0.32), (1.035, 2.465, -0.673)
ROD = ("707-61-13080", "707-36-18661", "707-44-18070", "01310-01216", "561-63-22770", "707-35-31300", "07000-55130", "581-63-22581")
ST2 = ("707-18-18031", "707-56-13740", "707-51-13730", "07179-13136", "07179-14146", "707-52-11321", "07155-01845")
moved = {'rod': 0, 'st2': 0, 'barrel': 0}
for sx in (1, -1):
    b = G2B(sx * BOT[0], BOT[1], BOT[2]); t0 = G2B(sx * TOP[0], TOP[1], TOP[2]); t1 = R @ t0
    a0, a1 = (t0 - b).normalized(), (t1 - b).normalized()
    Rc = Matrix.Translation(b) @ a0.rotation_difference(a1).to_matrix().to_4x4() @ Matrix.Translation(-b)
    ext = (t1 - b).length - (t0 - b).length
    for o in bpy.data.objects:
        if o.type != 'MESH' or 'T3130' not in o.name: continue
        c = sum((o.matrix_world @ Vector(v) for v in o.bound_box), Vector()) / 8
        if (c.x > 0) != (sx > 0): continue
        s = (c - b).dot(a0)
        pn = o.name.split('@')[1] if '@' in o.name else ''
        if s < 0.125 or pn in ROD: grp, d = 'rod', 0.0
        elif pn in ST2: grp, d = 'st2', ext * 1.040 / 2.085
        else: grp, d = 'barrel', ext
        o.matrix_world = Matrix.Translation(a1 * d) @ Rc @ o.matrix_world; moved[grp] += 1
    print('цилиндр', 'L.H.' if sx > 0 else 'R.H.', 'длина %.3f → %.3f м, выдвижение %.3f из 2,085' % ((t0 - b).length, (t1 - b).length, ext))
print('деталей цилиндров: шток %d, ступень 2 %d, гильза %d' % (moved['rod'], moved['st2'], moved['barrel']))
bpy.ops.wm.save_as_mainfile(filepath=dst); print('SAVED', dst, 'угол %.1f°' % ang)
