import bpy, bmesh
from mathutils import Vector as V
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath="/home/user/my-project/game/assets/heads/head_a.glb")
objs = {o.name: o for o in bpy.data.objects}
print("OBJS", sorted(objs.keys()))
for n in ("eye_L", "eye_R", "skull", "face"):
    o = objs.get(n)
    if o: print(n, o.type, [round(c, 4) for c in (o.matrix_world @ V((0,0,0)))], o.scale[:])
face = objs["face"]
me = face.data
mw = face.matrix_world
vs = [mw @ v.co for v in me.vertices]
print("nverts", len(vs))
mn = V((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
mx = V((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
print("bbox", [round(c,4) for c in mn], [round(c,4) for c in mx])
# eye midline
mid = (objs["eye_L"].matrix_world.translation.x + objs["eye_R"].matrix_world.translation.x) / 2
print("eye midline x", round(mid, 4))
# nose: vertices in front (max y), between eyes and mouth heights
ez = (objs["eye_L"].matrix_world.translation.z + objs["eye_R"].matrix_world.translation.z) / 2
fy = max(v.y for v in vs)
print("front y", round(fy, 4), "eye z", round(ez, 4))
nose = [v for v in vs if v.y > fy - 0.03 and ez - 0.05 < v.z < ez - 0.01]
if nose:
    print("nose n", len(nose))
    top = sorted(nose, key=lambda v: -v.y)[:15]
    for v in top[:8]: print("  tip-ish", [round(c,4) for c in v], "dx_mid", round((v.x-mid)*1000,1), "mm")
    L = [v for v in nose if v.x < mid - 0.003]
    R = [v for v in nose if v.x > mid + 0.003]
    print("nose L/R", len(L), len(R))
    for name, S in (("L", L), ("R", R)):
        if S:
            p = max(S, key=lambda v: v.y)
            print(name, "most-forward", [round(c,4) for c in p], "dx", round((p.x-mid)*1000,1))
            print(name, "mean x offset mm", round(sum(v.x-mid for v in S)/len(S)*1000,1), "mean z", round(sum(v.z for v in S)/len(S),4))
