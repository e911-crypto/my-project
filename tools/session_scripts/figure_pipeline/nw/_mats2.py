import bpy, json, numpy as np
S="/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S+"nw/figure_sit.blend")
def dump(mn):
    m=bpy.data.materials[mn]; print("==", mn)
    for n in m.node_tree.nodes:
        ins={i.name:(tuple(round(x,3) for x in i.default_value) if hasattr(i.default_value,'__len__') else round(i.default_value,3)) for i in n.inputs if hasattr(i,'default_value') and not i.is_linked and i.name in ("Base Color","Color","Roughness","Alpha","Strength","Metallic","Fac","Melanin","Roughness","Radial Roughness","Random Roughness","Coat","IOR","Specular IOR Level","Emission Strength")}
        extra=""
        if n.bl_idname=="ShaderNodeValToRGB": extra=[(round(e.position,3), tuple(round(c,3) for c in e.color)) for e in n.color_ramp.elements]
        if n.bl_idname=="ShaderNodeAttribute": extra=n.attribute_name
        if n.bl_idname=="ShaderNodeBsdfHairPrincipled": extra=n.parametrization
        print("  ", n.name, ins, extra)
    for l in m.node_tree.links: print("     ", l.from_node.name, l.from_socket.name, "->", l.to_node.name, l.to_socket.name)
for mn in ("hair_strand","brow","lash","tooth","mouth_bg","eye_L","eye_decal","skin","scalp","helmet_white","nail_french"): dump(mn)
dump("face_photo")
h=bpy.data.objects["hair"].data; r=np.zeros(len(h.points),np.float32); h.attributes["radius"].data.foreach_get("value", r); print("radius", r.min(), np.median(r), r.max())
print("hair mw", [tuple(round(x,3) for x in row) for row in bpy.data.objects["hair"].matrix_world])
for o in bpy.data.objects: print(o.name, o.parent.name if o.parent else None, tuple(round(x,3) for x in o.location), tuple(round(x,3) for x in o.scale))
print(json.load(open(S+"nw/head2.json")).get("skinE"))
im=bpy.data.images["eye_decal.png"]; print(im.channels, im.alpha_mode)
