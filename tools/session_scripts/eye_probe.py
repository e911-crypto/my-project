import bpy
bpy.ops.wm.open_mainfile(filepath="/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/figure_head_fix.blend")
for o in bpy.data.objects:
    if o.type == 'MESH':
        mats = [s.material.name if s.material else None for s in o.material_slots]
        print("OBJ", o.name, mats, len(o.data.vertices))
for m in bpy.data.materials:
    if m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                c = n.inputs["Base Color"].default_value[:]
                print("MAT", m.name, [round(x, 3) for x in c])
            if n.type == 'TEX_IMAGE' and n.image:
                print("TEX", m.name, n.image.name, n.image.size[:])
