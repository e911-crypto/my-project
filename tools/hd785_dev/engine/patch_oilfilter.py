"""Правка готовой сборки двигателя без пересборки (20.12.2026): фильтр масла A3110, новые трассы трубок ТНВД → рейка,
перенос двух пробок 6215-81-9510 правой стенки и сверловка блока только под новые детали.

  python3 patch_oilfilter.py <eng.blend>        — файл перезаписывается

Что делается (то же, что дала бы полная сборка build_engine.py с текущими модулями):
  1) трубки fuel_supply_tube (4 шт.) удаляются и строятся заново hd785_fuelpump.build_supply_tubes (supply_path);
  2) детали фильтра строятся hd785_oilfilter.build;
  3) пробки 6215-81-9510 с кольцами правой стенки x 0,285 / 0,350 → −0,620 / −0,550 (hd785_block.PLUG_WALL_X): старые отверстия
     заливаются (цилиндр на 0,05 мм глубже поверхности и на 0,1 мм шире), новые сверлятся вместе с отверстиями фильтра;
  4) масса блока пересчитывается по объёму; булевы операции идут через hd785_block._boolean (защита от пустого блока).
"""
import math
import os
import sys

os.environ["NORENDER"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

eng = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=eng); bpy.context.preferences.filepaths.save_version = 0
import mlib  # noqa: E402
for m in bpy.data.materials:                      # материалы файла, а не новые копии «steel_dark.001»
    mlib._MATS[m.name] = m
M = mlib.std_mats()
import hd785_block as HB  # noqa: E402
import hd785_fuelpump as HFP  # noqa: E402
import hd785_oilfilter as HOF  # noqa: E402

c = bpy.data.collections["blk"]
blk = next(o for o in c.objects if o.name.startswith("cylinder_block"))
v0, m0 = HB._vol(blk), blk["mass"]

# 1) трубки насос → рейка
old = [o for o in c.objects if o.name.startswith("fuel_supply_tube")]
for o in old:
    bpy.data.objects.remove(o, do_unlink=True)
HFP.build_supply_tubes(c, M)
print("SUPPLY removed", len(old), "built", sum(1 for o in c.objects if o.name.startswith("fuel_supply_tube")))

# 2) фильтр масла
n0 = len(c.objects)
HOF.build(c, M)
print("OILFILTER parts", len(c.objects) - n0)

# 3) пробки правой стенки: перенос деталей, заливка старых отверстий
MOVE = {0.285: -0.620, 0.350: -0.550}
assert tuple(HB.PLUG_WALL_X[-1][:2]) == (-0.620, -0.550)
moved = 0
for o in list(c.objects):
    if not o.name.startswith(("plug@6215-81-9510", "o_ring@6215-81-9710")):
        continue
    me = o.data; n = len(me.vertices)
    if not n:
        continue
    cx = sum((o.matrix_world @ v.co).x for v in me.vertices) / n
    cy = sum((o.matrix_world @ v.co).y for v in me.vertices) / n        # Blender Y = −z машинное
    cz = sum((o.matrix_world @ v.co).z for v in me.vertices) / n        # Blender Z = y машинное
    for x_old, x_new in MOVE.items():
        if abs(cx - x_old) < 0.01 and cy > 0.2 and abs(cz - 0.045) < 0.01:
            o.matrix_world = Matrix.Translation((x_new - x_old, 0.0, 0.0)) @ o.matrix_world; moved += 1
print("PLUGS moved", moved)
bm = bmesh.new()
for x_old in MOVE:
    HB._solid_cyl(bm, Vector((x_old, 0.045, -HB.Z_WALL + 0.00005)), Vector((0, 0, 1)), 0.0088 + 0.0003, 0.0125, 16)
HB._boolean(blk, bm, "UNION")
v1 = HB._vol(blk)

# 4) новые отверстия: фильтр масла и пробки на новых местах
holes = HOF.block_holes()
holes += [(Vector((x, 0.045, -HB.Z_WALL)), Vector((0, 0, 1)), 0.0088 + 0.0002, 0.012) for x in MOVE.values()]
bm = bmesh.new()
for p, a, r, L in holes:
    HB._solid_cyl(bm, p - a * 0.002, a, r, L + 0.002, 16)
HB._boolean(blk, bm)
v2 = HB._vol(blk)
blk["mass"] = m0 * v2 / v0
print("BLOCK vol dm3 %.3f -> fill %.3f -> drill %.3f ; mass %.1f -> %.1f ; holes %d" % (v0 * 1e3, v1 * 1e3, v2 * 1e3, m0, blk["mass"], len(holes)))
if blk["mass"] < 500:
    raise SystemExit("блок пустой — не сохраняю")
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)
print("PARTS", len(c.objects))
bpy.ops.wm.save_as_mainfile(filepath=eng); print("SAVED", eng)
