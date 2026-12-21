"""Поставить топливный бак и гидробак (tools/blender/hd785_tanks.py) в собранную сцену показа.

  python3 add_tanks.py <show.blend>

Правка сцены без пересборки шасси: старые объекты баков удаляются, новые строятся в коллекцию chassis, в стенках лонжеронов
сверлятся отверстия под сквозные болты кронштейнов (HTK.FRAME_HOLES), сцена сохраняется; в assets_src/hd785_scene/ пишется
part_28_tanks.blend и заново сохраняется та часть, где лежит рама (frame_weldment) — с отверстиями.
"""
import bpy, sys, os, glob
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "..", "blender")); sys.path.insert(0, os.path.join(here, "..", "engine"))
src = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src)
bpy.context.preferences.filepaths.save_version = 0
from mlib import std_mats
import hd785_tanks as HTK
import hd785_frame as HF
import bmesh


def _vol(o):
    bm = bmesh.new(); bm.from_mesh(o.data); v = bm.calc_volume(); bm.free(); return v


def drill_islands(fr, H):
    """Рама — набор перекрывающихся оболочек: булева операция по всей сетке съедает её (19.12.2026: объём 1,26 → 0,45 м³,
    пропал левый лонжерон). Сверлится каждая оболочка отдельно и только та, через которую проходит отверстие."""
    from scene_drill import make_single
    make_single(fr)
    bm = bmesh.new(); bm.from_mesh(fr.data); seen = set(); objs = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; comp = []; seen.add(v.index)
        while st:
            w = st.pop(); comp.append(w)
            for e in w.link_edges:
                u = e.other_vert(w)
                if u.index not in seen: seen.add(u.index); st.append(u)
        lo = [min(q.co[i] for q in comp) - 0.002 for i in range(3)]; hi = [max(q.co[i] for q in comp) + 0.002 for i in range(3)]
        hit = [h for h in H if any(all(lo[i] <= q[i] <= hi[i] for i in range(3)) for q in (HF._bl(h[0] + h[1] * t) for t in (0.003, h[3] * 0.5, h[3] - 0.003)))]
        sub = bmesh.new(); mp = {q: sub.verts.new(q.co) for q in comp}
        for f in set(f for q in comp for f in q.link_faces): sub.faces.new([mp[q] for q in f.verts])
        me = bpy.data.meshes.new("isl"); sub.to_mesh(me); sub.free()
        o = bpy.data.objects.new("isl", me); bpy.context.scene.collection.objects.link(o); objs.append(o)
        if hit: HF._drill(o, hit)
    bm.free(); out = bmesh.new()
    for o in objs: out.from_mesh(o.data)
    new = bpy.data.meshes.new(fr.data.name); out.to_mesh(new); out.free()
    for m in fr.data.materials: new.materials.append(m)
    old = fr.data; fr.data = new; bpy.data.meshes.remove(old)
    for o in objs:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me)


C = bpy.data.collections["chassis"]
old = [o for o in bpy.data.objects if o.name.startswith(("fueltank", "hydtank"))]
for o in old: bpy.data.objects.remove(o, do_unlink=True)
before = set(o.name for o in C.objects)
M_ = std_mats()
HTK.build_tanks(C, M_)
new = [o for o in C.objects if o.name not in before]
for o in new: o["coll"] = "chassis"; o["hide"] = False
print("TANKS removed %d, built %d, frame holes %d" % (len(old), len(new), len(HTK.FRAME_HOLES)))
fr = [o for o in C.objects if o.name.startswith("frame_weldment")]
assert len(fr) == 1, [o.name for o in fr]
if fr[0].get("tank_holes") != len(HTK.FRAME_HOLES):
    assert not fr[0].get("tank_holes"), "рама уже просверлена под другой набор отверстий: взять part_18 из git и повторить"
    v0 = _vol(fr[0]); drill_islands(fr[0], HTK.FRAME_HOLES); fr[0]["tank_holes"] = len(HTK.FRAME_HOLES); v1 = _vol(fr[0])
    print("FRAME drilled: volume %.4f -> %.4f" % (v0, v1))
    assert v1 > 0.99 * v0, "сверление съело раму"
# кронштейны цилиндров подъёма: верх щеки по рис. 204 (hd785_hoist.build_frame_bracket) и резьба под болты нижних опор баков
import hd785_hoist as HH
for o in [o for o in bpy.data.objects if o.name.startswith("frame_hoist_bracket")]: bpy.data.objects.remove(o, do_unlink=True)
b0 = set(o.name for o in C.objects); HH.build_frame_bracket(C, M_)
hb = [o for o in C.objects if o.name not in b0]
for o in hb:
    o["coll"] = "chassis"; o["hide"] = False
    sx = 1 if sum(v.co.x for v in o.data.vertices) > 0 else -1
    hs = [h for h in HTK.HOIST_HOLES if h[0].x * sx > 0]
    v0 = _vol(o); drill_islands(o, hs); print("HOIST bracket %+d: holes %d, volume %.5f -> %.5f" % (sx, len(hs), v0, _vol(o)))
bpy.ops.wm.save_as_mainfile(filepath=src); print("SAVED", src)
outdir = os.path.join(here, "..", "..", "..", "assets_src", "hd785_scene")
bpy.data.libraries.write(os.path.join(outdir, "part_28_tanks.blend"), set(new), compress=True)
for p in sorted(glob.glob(os.path.join(outdir, "part_*chassis.blend"))):
    with bpy.data.libraries.load(p, link=False) as (s_, d_):
        names = [n for n in s_.objects if not n.startswith("frame_hoist_bracket")]
    objs = set(bpy.data.objects[n] for n in names if n in bpy.data.objects)
    if "frame_weldment" in " ".join(names): objs |= set(hb)
    bpy.data.libraries.write(p, objs, compress=True); print("PART rewritten", os.path.basename(p), len(objs))
print("DONE")
