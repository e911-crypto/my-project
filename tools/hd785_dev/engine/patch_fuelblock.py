"""Правка готовой сборки двигателя без пересборки (20.12.2026): топливные блоки A4110-007001 / 007002 и сдвиг кронштейнов 11 / 20
перепускной трубы водяного насоса на 30 мм (освобождают стенку под правым маслоохладителем для топливного блока, рис. 90).

  python3 patch_fuelblock.py <eng.blend> <wp_holes_old.json>     — файл перезаписывается

1) детали водяного насоса (wp_) удаляются и строятся заново (кронштейны на новых местах hd785_waterpump.BRK);
2) в блоке заливаются отверстия болтов кронштейнов 11 / 20 на старых местах (цилиндр на 0,05 мм глубже поверхности, на 0,1 мм шире)
   и сверлятся новые, плюс резьба болтов топливных блоков (hd785_fuelblock.block_holes);
3) строятся топливные блоки (hd785_fuelblock.build); масса блока — по объёму.
"""
import json
import os
import sys

os.environ["NORENDER"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402

eng, old_json = sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=eng); bpy.context.preferences.filepaths.save_version = 0
import mlib  # noqa: E402
for m in bpy.data.materials:
    mlib._MATS[m.name] = m
M = mlib.std_mats()
import hd785_block as HB  # noqa: E402
import hd785_waterpump as HWP  # noqa: E402
import hd785_fuelblock as HFB  # noqa: E402

c = bpy.data.collections["blk"]
blk = next(o for o in c.objects if o.name.startswith("cylinder_block"))
v0, m0 = HB._vol(blk), blk["mass"]
old = [o for o in c.objects if o.name.startswith("wp_")]
for o in old:
    bpy.data.objects.remove(o, do_unlink=True)
n0 = len(c.objects); HWP.build_pump(c, M)
print("WP removed", len(old), "built", len(c.objects) - n0)
key = lambda p: (round(p[0], 4), round(p[1], 4), round(p[2], 4))
oldh = {key(p): (p, a, r, L) for p, a, r, L in json.load(open(old_json))}
newh = {key(tuple(p)): (tuple(p), tuple(a), r, L) for p, a, r, L in HWP.block_holes()}
gone = [oldh[k] for k in oldh if k not in newh]
added = [newh[k] for k in newh if k not in oldh]
print("WP holes filled", len(gone), "drilled", len(added))
bm = bmesh.new()
for p, a, r, L in gone:
    HB._solid_cyl(bm, Vector(p) + Vector(a) * 0.00005, Vector(a), r + 0.0001, L + 0.0005, 16)
HB._boolean(blk, bm, "UNION")
v1 = HB._vol(blk)
holes = [(Vector(p), Vector(a), r, L) for p, a, r, L in added] + HFB.block_holes()
bm = bmesh.new()
for p, a, r, L in holes:
    HB._solid_cyl(bm, p - a * 0.002, a, r, L + 0.002, 16)
HB._boolean(blk, bm)
v2 = HB._vol(blk)
blk["mass"] = m0 * v2 / v0
print("BLOCK vol dm3 %.3f -> fill %.3f -> drill %.3f ; mass %.1f -> %.1f ; holes %d" % (v0 * 1e3, v1 * 1e3, v2 * 1e3, m0, blk["mass"], len(holes)))
if blk["mass"] < 500:
    raise SystemExit("блок пустой — не сохраняю")
n0 = len(c.objects); HFB.build(c, M)
print("FUELBLOCK parts", len(c.objects) - n0)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)
print("PARTS", len(c.objects))
bpy.ops.wm.save_as_mainfile(filepath=eng); print("SAVED", eng)
