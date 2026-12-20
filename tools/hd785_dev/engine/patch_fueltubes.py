"""Правка готовой сборки двигателя без пересборки (20.12.2026): трубки ТНВД ↔ топливные блоки A4110-007001 / 007002.

  python3 patch_fueltubes.py <eng.blend>     — файл перезаписывается

1) удаляются детали ТНВД и приводов (fuel_drive_*, fuel_pump_*), трубки насос → рейка (fuel_supply_tube) и топливные блоки (fb_*);
2) насосы строятся заново (hd785_fuelpump.build_fuel_pumps): винты-банджо 29 / 31 с шайбами, шайбы клапанов под ухо трубки;
3) топливные блоки строятся заново (hd785_fuelblock.build): порты по рис. 90 / 93, трубки, уши, болты-штуцеры с шайбами, шланг 29,
   соединитель 2 и проставка 24. Блок цилиндров не меняется (отверстия болтов блоков те же).
Печатается число деталей по префиксам до / после и масса блока цилиндров.
"""
import os
import sys

os.environ["NORENDER"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import bpy  # noqa: E402

eng = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=eng); bpy.context.preferences.filepaths.save_version = 0
import mlib  # noqa: E402
for m in bpy.data.materials:
    mlib._MATS[m.name] = m
M = mlib.std_mats()
import hd785_fuelpump as HFP  # noqa: E402
import hd785_fuelblock as HFB  # noqa: E402

PREF = ("fuel_drive", "fuel_pump", "fuel_supply", "fb_") if os.environ.get("PUMPS", "1") == "1" else ("fb_",)   # PUMPS=0 — только fb_
c = bpy.data.collections["blk"]
count = lambda: {p: sum(1 for o in c.objects if o.name.startswith(p)) for p in PREF}
before = count()
for o in [o for o in c.objects if o.name.startswith(PREF)]:
    bpy.data.objects.remove(o, do_unlink=True)
if os.environ.get("PUMPS", "1") == "1":
    HFP.build_fuel_pumps(c, M)
HFB.build(c, M)
# новые отверстия в блоке цилиндров (болт 20 кронштейна 19 в приливе картера): сверлятся один раз, объём сверяется
import hd785_block as HB  # noqa: E402
import bmesh  # noqa: E402
blk = next(o for o in c.objects if o.name.startswith("cylinder_block"))
holes = HFB.cyl_block_holes_new()
done = int(blk.get("fb_holes_n", 1 if blk.get("fb_holes_v2") else 0))      # уже просверлено (по порядку списка)
if done < len(holes):
    v0, m0 = HB._vol(blk), blk["mass"]
    bm = bmesh.new()
    for p, a, r, L in holes[done:]:
        HB._solid_cyl(bm, p - a * 0.002, a, r, L + 0.002, 16)
    HB._boolean(blk, bm)
    v1 = HB._vol(blk); blk["mass"] = m0 * v1 / v0; blk["fb_holes_n"] = len(holes)
    print("BLOCK drill dm3 %.4f -> %.4f (%.2f см³)" % (v0 * 1e3, v1 * 1e3, (v0 - v1) * 1e6))
    if v1 < 0.5 * v0:
        raise SystemExit("блок потерял объём — не сохраняю")
after = count()
print("BEFORE", before)
print("AFTER ", after)
fb = sorted({o.name.split(".")[0] for o in c.objects if o.name.startswith("fb_")})
print("FB kinds", len(fb), fb)
blk = next(o for o in c.objects if o.name.startswith("cylinder_block"))
print("BLOCK mass", round(blk["mass"], 1), "PARTS", len(c.objects))
if blk["mass"] < 500:
    raise SystemExit("блок пустой — не сохраняю")
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)
bpy.ops.wm.save_as_mainfile(filepath=eng); print("SAVED", eng)
