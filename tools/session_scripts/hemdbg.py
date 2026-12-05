import bpy, collections
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath="game/assets/bodies/male_itr.glb")
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    mw = o.matrix_world; cnt = collections.Counter(); xs = collections.defaultdict(float)
    for p in o.data.polygons:
        c = mw @ p.center
        if 0.86 < c.z < 1.10 and c.y < -0.05:      # спереди
            k = (o.data.materials[p.material_index].name if o.data.materials else "-", round(c.z, 2))
            cnt[k] += 1; xs[k] = max(xs[k], abs(c.x))
    for k in sorted(cnt, key=lambda k: (k[1], k[0])):
        print(o.name, k, cnt[k], round(xs[k], 3))
