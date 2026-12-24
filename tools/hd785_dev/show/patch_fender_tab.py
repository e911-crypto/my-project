"""Рама готовой сцены: фланец и плечо R.H. под опору 81795, скобы плеча (рис. 444, 637, 677) — 24.12.2026.
patch(o) — o: сварная рама. Прежние оболочки (OLD — рамки, посчитанные прежним модулем) убираются, новые берутся из hd785_frame_v3 (flanges + arm_tabs);
остальная рама не меняется. Сверяются число оболочек, объём и незамкнутые рёбра. Отметка в детали: arm_rh_v2.
Запуск: python3 patch_fender_tab.py <вход.blend> <выход.blend>."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "blender")]
import bpy  # noqa: E402
import bmesh  # noqa: E402
import numpy as np  # noqa: E402

# рамки прежних оболочек (x0, y0, z0, x1, y1, z1), м; у скоб — и «иглы» по осям отверстий
OLD = ((-1.544, 3.094, 1.855, -1.031, 3.110, 2.206), (-1.544, 2.810, 1.855, -1.031, 2.826, 2.206), (-1.544, 2.826, 1.855, -1.031, 3.094, 1.871), (-1.544, 2.826, 2.190, -1.031, 3.094, 2.206),
       (-1.568, 2.710, 1.812, -1.543, 3.140, 2.242), (-1.045, 2.802, 1.847, -1.029, 3.118, 2.214), (-1.551, 2.802, 1.847, -1.535, 3.118, 2.214),
       (-1.430, 2.979, 2.202, -1.213, 3.020, 2.341), (-1.390, 3.008, 2.301, -1.390, 3.020, 2.301), (-1.260, 3.008, 2.301, -1.260, 3.020, 2.301), (-1.430, 2.948, 2.202, -1.420, 3.008, 2.329),
       (-1.223, 2.948, 2.202, -1.213, 3.008, 2.329), (-1.406, 2.990, 2.285, -1.373, 3.008, 2.318), (-1.276, 2.990, 2.285, -1.243, 3.008, 2.318), (-1.436, 2.948, 2.200, -1.207, 3.026, 2.212),
       (-1.406, 3.063, 1.691, -1.293, 3.108, 1.859), (-1.358, 3.096, 1.831, -1.358, 3.108, 1.832), (-1.358, 3.096, 1.714, -1.358, 3.108, 1.714), (-1.406, 3.048, 1.703, -1.396, 3.096, 1.859),
       (-1.303, 3.048, 1.703, -1.293, 3.096, 1.859), (-1.412, 3.048, 1.849, -1.287, 3.114, 1.861))


def patch(o):
    import sync_frame as SF
    import hd785_frame_v3 as F
    from hd785_frame import _volume
    if o.get("arm_rh_v2"):
        return 0
    A = bmesh.new(); A.from_mesh(o.data); v0 = _volume(A); e0 = sum(not e.is_manifold for e in A.edges); SA = SF.shells(A); K = np.array([k for k, _ in SA]); kill = []; n = 0
    for w in OLD:
        i = np.nonzero(np.abs(K - np.array(w)).max(1) < 0.0012)[0]; print("  − x %.3f…%.3f y %.3f…%.3f z %.3f…%.3f" % (w[0], w[3], w[1], w[4], w[2], w[5]), len(i)); assert len(i) == 1, (w, len(i)); kill += SA[i[0]][1]; n += 1
    bmesh.ops.delete(A, geom=kill, context='VERTS'); B = bmesh.new(); F.tapped(B, F.flanges, F.ARM_TAP); F.arm_tabs(B); SB = SF.shells(B)
    keep = [c for k, c in SB if k[3] < -1.0]; ks = {v for c in keep for v in c}; bmesh.ops.delete(B, geom=[v for v in B.verts if v not in ks], context='VERTS')
    bmesh.ops.recalc_face_normals(B, faces=B.faces[:]); me = bpy.data.meshes.new("tmp"); B.to_mesh(me); B.free(); A.from_mesh(me); bpy.data.meshes.remove(me)
    v1 = _volume(A); e1 = sum(not e.is_manifold for e in A.edges); A.to_mesh(o.data); A.free(); o.data.update(); o["mass"] = float(o["mass"] * v1 / v0); o["arm_rh_v2"] = 1
    print("рама: оболочек убрано %d, добавлено %d, объём %.5f → %.5f м³, незамкнутых рёбер %d → %d" % (n, len(keep), v0, v1, e0, e1)); assert abs(v1 - v0) < 0.004 and e1 <= e0; return n


def frame():
    return max((o for o in bpy.data.objects if o.name.startswith("frame_weldment")), key=lambda o: len(o.data.vertices))


if __name__ == "__main__":
    bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); patch(frame())
    bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[2]), compress=True)
