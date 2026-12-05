import bpy, sys
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
for mn in ("face_photo","skin","hair_strand","scalp","eye_L","lash","brow"):
    m=bpy.data.materials.get(mn)
    if not m: print("no",mn); continue
    print("=====",mn)
    for n in m.node_tree.nodes:
        ins=[]
        for i in n.inputs:
            if i.is_linked: ins.append(f"{i.name}<-{i.links[0].from_node.name}.{i.links[0].from_socket.name}")
            elif hasattr(i,"default_value"):
                try: v=i.default_value; v=[round(x,3) for x in v] if hasattr(v,"__len__") else round(v,3)
                except Exception: v="?"
                if n.bl_idname in("ShaderNodeBsdfPrincipled",) and i.name not in("Base Color","Roughness","Specular IOR Level","Subsurface Weight","Emission Strength","Alpha","Sheen Weight","Coat Weight"): continue
                ins.append(f"{i.name}={v}")
        extra=getattr(n,"blend_type","")or getattr(n,"operation","")or getattr(n,"attribute_name","")or (n.image.name if getattr(n,"image",None) else "")
        print(" ",n.bl_idname.replace("ShaderNode",""),n.name,extra,"|",", ".join(ins)[:400])
sc=bpy.context.scene; print("view",sc.view_settings.view_transform,sc.view_settings.look,sc.view_settings.exposure)
