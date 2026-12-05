import bpy, sys, json
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
for o in bpy.data.objects:
    d=o.data
    info=""
    if o.type=="MESH":
        info=f"v={len(d.vertices)} f={len(d.polygons)} vg={[g.name for g in o.vertex_groups][:40]} sk={[k.name for k in d.shape_keys.key_blocks] if d.shape_keys else None} mats={[m.name for m in d.materials]} mods={[m.type for m in o.modifiers]}"
    elif o.type=="CURVES":
        info=f"curves={len(d.curves)} pts={len(d.points)} mats={[m.name for m in d.materials]}"
    print(o.name,o.type,"parent=",o.parent.name if o.parent else None,tuple(round(x,3) for x in o.location),tuple(round(x,3) for x in o.scale),info)
