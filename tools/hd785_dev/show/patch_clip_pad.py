"""Рама готовой сцены: прилив с бобышкой М10 на консоли R.H. под клипсу кабеля датчика стойки (рис. 346, деталь A) — 24.12.2026.
patch(o) — o: сварная рама. Оболочка башни R.H. заменяется новой из hd785_frame_v3.tower_put (отливка — из кэша V3_CACHE или счётом); остальная рама не меняется.
Отметка в детали: clip_pad_r. Запуск: python3 patch_clip_pad.py <вход.blend> <выход.blend>."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "blender")]
import bpy  # noqa: E402
import bmesh  # noqa: E402
import numpy as np  # noqa: E402


def frame():
    return max((o for o in bpy.data.objects if o.name.startswith("frame_weldment")), key=lambda o: len(o.data.vertices))


def patch(o):
    import sync_frame as SF
    import hd785_frame_v3 as F
    from hd785_frame import _volume
    if o.get("clip_pad_r"):
        return 0
    B = bmesh.new(); F.tower_put(B, -1); kb = np.array(SF.shells(B)[0][0]); vb = _volume(B)
    A = bmesh.new(); A.from_mesh(o.data); v0 = _volume(A); e0 = sum(not e.is_manifold for e in A.edges); SA = SF.shells(A)
    D = [(np.abs(np.array(k) - kb).max(), i) for i, (k, _) in enumerate(SA)]; D.sort(); d, i = D[0]; print("башня R.H.: рамка сходится до %.1f мм, следующая оболочка — %.0f мм" % (d * 1e3, D[1][0] * 1e3))
    assert d < 0.036 and D[1][0] > 0.05, D[:2]                                              # вперёд прилив выступает за отливку до 31,5 мм
    bmesh.ops.delete(A, geom=SA[i][1], context='VERTS'); va = v0 - _volume(A); me = bpy.data.meshes.new("tmp"); B.to_mesh(me); B.free(); A.from_mesh(me); bpy.data.meshes.remove(me)
    v1 = _volume(A); e1 = sum(not e.is_manifold for e in A.edges); A.to_mesh(o.data); A.free(); o.data.update(); o["mass"] = float(o["mass"] * v1 / v0); o["clip_pad_r"] = 1
    print("башня R.H.: %.6f → %.6f м³ (%+.1f см³); рама %.5f → %.5f м³, незамкнутых рёбер %d → %d" % (va, vb, (vb - va) * 1e6, v0, v1, e0, e1)); assert abs(vb - va) < 2e-4 and e1 <= e0; return 1


if __name__ == "__main__":
    bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); patch(frame())
    bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[2]), compress=True)
