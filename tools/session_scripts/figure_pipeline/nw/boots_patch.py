"""Замена обуви на рабочие ботинки (boots.py) в готовом blend: python boots_patch.py -- a.blend [b.blend ...]"""
import bpy, sys, os, json, bmesh, numpy as np
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
sys.path.insert(0, S + "nw"); import boots
for bl in sys.argv[sys.argv.index("--") + 1:]:
    bpy.ops.wm.open_mainfile(filepath=S + bl)
    o = bpy.data.objects["shoes"]; pj = S + "nw/boot_params.json"
    if os.path.exists(pj): prm = json.load(open(pj))
    else:
        P = np.array([v.co[:] for v in o.data.vertices]); prm = []
        for sg in (1, -1):
            Q = P[P[:, 0] * sg > 0]; y1 = Q[:, 1].max(); y0 = Q[:, 1].min()
            prm.append([float(Q[Q[:, 1] > y1 - 1e-4][:, 0].mean()), float(Q[Q[:, 1] < y0 + 1e-4][:, 0].mean()), float(y1), float(y0)])
        json.dump(prm, open(pj, "w"))
    me = boots.build_object(bpy, prm)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    old = o.data; o.data = me; bpy.data.meshes.remove(old)
    for m in list(o.modifiers): o.modifiers.remove(m)
    bpy.ops.wm.save_as_mainfile(filepath=S + bl); print("boots ->", bl, prm, len(me.vertices))
print("BOOTS_OK")
