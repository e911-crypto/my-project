import bpy
from mathutils import Vector
for f in ["/home/user/my-project/game/assets/bodies/female_itr.glb", "/home/user/my-project/game/assets/hair/long01.glb", "/home/user/my-project/game/assets/heads/head_a.glb"]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f)
    ms = [o for o in bpy.data.objects if o.type == 'MESH']
    mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
    for o in ms:
        for v in o.bound_box:
            w = o.matrix_world @ Vector(v)
            mn = Vector(min(a,b) for a,b in zip(mn,w)); mx = Vector(max(a,b) for a,b in zip(mx,w))
    print(f.split('/')[-1], "meshes", len(ms), "min", [round(x,3) for x in mn], "max", [round(x,3) for x in mx])
    print("  names", [o.name for o in ms][:12])
