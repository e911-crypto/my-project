import bpy, sys
for nm in ["male_itr", "male_work", "female_itr", "female_work"]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f"game/assets/bodies/{nm}.glb")
    band = {}
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        gi = {g.index: g.name for g in o.vertex_groups}
        mw = o.matrix_world
        for v in o.data.vertices:
            if not v.groups: continue
            g = max(v.groups, key=lambda g: g.weight)
            gn = gi.get(g.group, "")
            if not (gn.startswith("thigh") or gn in ("pelvis", "spine", "chest")): continue
            p = mw @ v.co   # blender: z вверх
            b = round(p.z * 20) / 20
            if 0.5 <= b <= 1.25:
                band[b] = max(band.get(b, 0.0), abs(p.x))
    print(nm, [(b, round(band[b], 3)) for b in sorted(band)])
