import bpy, os, math
from mathutils import Vector
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad"
bpy.ops.wm.open_mainfile(filepath=os.path.join(S, "figure_head_hi.blend"))
names = [o.name for o in bpy.data.objects]
print("objects", names)
for o in list(bpy.data.objects):
    if o.type == 'MESH' and ("hair" in o.name.lower()):
        bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.gltf(filepath="/home/user/my-project/game/assets/hair/long01.glb")
hair = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith("long01")]
from mathutils import Vector as V
def bbox(objs):
    mn = V((1e9,)*3); mx = V((-1e9,)*3)
    for o in objs:
        for v in o.bound_box:
            w = o.matrix_world @ V(v); mn = V(min(a,b) for a,b in zip(mn,w)); mx = V(max(a,b) for a,b in zip(mx,w))
    return mn, mx
head = [o for o in bpy.data.objects if o.type == 'MESH' and o.name in ("skull", "face", "ear", "ear.001", "neck", "eye_L", "eye_R", "mouth_in")]
hmn, hmx = bbox(head)
for h in hair:
    h.name = "Hair_long01"
    h.rotation_euler = (0, 0, 0)
    h.scale = (1.0, 1.0, 1.0)
    hmn2, hmx2 = bbox([h])
    k = (hmx.x - hmn.x) * 1.22 / (hmx2.x - hmn2.x)
    h.scale = (k, k, k)
    hmn3, hmx3 = bbox([h])
    h.location = (0, 0, hmx.z - hmx3.z + 0.02) + V((0, 0, 0))
    h.location.x -= (hmn3.x + hmx3.x) / 2 - (hmn.x + hmx.x) / 2
    h.location.y -= (hmn3.y + hmx3.y) / 2 - (hmn.y + hmx.y) / 2
    print("hair k", round(k,3), "top", round(hmx.z,3))
    mat = bpy.data.materials.new("hair_m"); mat.diffuse_color = (0.58, 0.50, 0.36, 1.0)
    h.data.materials.clear(); h.data.materials.append(mat)
# воротник вместо обрубка шеи (без обнажённого тела)
bpy.ops.mesh.primitive_torus_add(major_radius=0.062, minor_radius=0.022, location=(0, 0, -0.205))
col = bpy.context.active_object; col.name = "Collar"
cm = bpy.data.materials.new("collar_m"); cm.diffuse_color = (0.04, 0.05, 0.12, 1.0)
col.data.materials.append(cm)
print("hair parts", len(hair))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(S, "figure_head_fix.blend"))
