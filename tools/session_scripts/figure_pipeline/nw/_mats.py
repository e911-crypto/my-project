import bpy
S="/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S+"nw/figure_sit.blend")
for o in bpy.data.objects:
    if o.type not in ('MESH','CURVES'): continue
    d=o.data
    print("OBJ", o.name, o.type, "verts", len(d.vertices) if o.type=='MESH' else len(d.points), "uv", [u.name for u in d.uv_layers] if o.type=='MESH' else '', "attrs", [a.name for a in (d.color_attributes if o.type=='MESH' else d.attributes)], "mods", [(m.type) for m in o.modifiers], "sk", (len(d.shape_keys.key_blocks) if o.type=='MESH' and d.shape_keys else 0))
    for m in d.materials:
        if m is None: continue
        ns=[n.bl_idname.replace("ShaderNode","") for n in m.node_tree.nodes] if m.node_tree else []
        imgs=[(n.image.name, n.image.size[:], n.image.packed_file is not None) for n in m.node_tree.nodes if n.bl_idname=="ShaderNodeTexImage" and n.image]
        print("   MAT", m.name, m.blend_method if hasattr(m,'blend_method') else '', ns, imgs)
h=bpy.data.objects["hair"]; d=h.data
print("hair curves", len(d.curves), "points", len(d.points), [ (a.name,a.domain,a.data_type) for a in d.attributes])
