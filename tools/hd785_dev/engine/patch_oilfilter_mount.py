"""Крепление фильтра масла к правому впускному коллектору в готовой сборке (20.12.2026, замечание заказчика IMG_2587).

  python3 patch_oilfilter_mount.py <eng.blend>

1) номера коллекторов по каталогу A1310-002001: ряд −z (R.H.) — 6219-11-4210, ряд +z (L.H.) — 6219-11-4310 (были перепутаны);
2) приливы под болты 19 / 20 плиты 12 на правом коллекторе (hd785_oilfilter.patch_manifold) — объём до / после;
Детали фильтра (of_) затем заменяются: replace_parts.py <eng.blend> of_ hd785_oilfilter:build.
"""
import os
import sys

import numpy as np

os.environ["NORENDER"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import bpy  # noqa: E402

eng = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=eng); bpy.context.preferences.filepaths.save_version = 0
import hd785_block as HB  # noqa: E402
import hd785_oilfilter as HOF  # noqa: E402

c = bpy.data.collections["blk"]


def zmid(o):
    M = np.array(o.matrix_world); v = np.array([w.co for w in o.data.vertices])
    v = np.c_[v, np.ones(len(v))] @ M.T
    return float(-v[:, 1].mean())


mans = [o for o in c.objects if o.name.startswith("intake_manifold@")]
rh = [o for o in mans if zmid(o) < 0]; lh = [o for o in mans if zmid(o) > 0]
assert len(rh) == 1 and len(lh) == 1, [o.name for o in mans]
rh, lh = rh[0], lh[0]
for o, tmp in ((rh, "tmp_rh"), (lh, "tmp_lh")):
    o.name = tmp
for o, pn in ((rh, "6219-11-4210"), (lh, "6219-11-4310")):
    o.name = "intake_manifold@%s@A1310-002001" % pn
print("RENAMED", rh.name, "(R.H.)", lh.name, "(L.H.)")
if rh.get("mpad"):
    print("PAD already present")
else:
    v0 = HB._vol(rh); n0 = len(rh.data.vertices)
    HOF.patch_manifold(rh)
    v1 = HB._vol(rh)
    rh["mass"] = float(v1 * 2700.0)
    pad = 0.0
    print("PAD volume %.1f -> %.1f cm3 (+%.1f), verts %d -> %d, mass %.2f kg" % (v0 * 1e6, v1 * 1e6, (v1 - v0) * 1e6, n0, len(rh.data.vertices), rh["mass"]))
    assert v1 > v0 * 1.01 and v1 < v0 * 1.6, "объём коллектора после прилива подозрителен"
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)
bpy.ops.wm.save_as_mainfile(filepath=eng); print("SAVED", eng)
