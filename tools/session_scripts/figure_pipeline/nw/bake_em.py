"""Маска собственного свечения кожи (голова и шея) в развёртке тела."""
import bpy, sys, numpy as np, cv2
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S + "nw/figure_sit.blend")
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 2; sc.cycles.use_denoising = False
b = bpy.data.objects["mh_body"]
if b.data.shape_keys:
    bpy.context.view_layer.objects.active = b; bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
im = bpy.data.images.new("em", 2048, 2048); im.colorspace_settings.name = 'Non-Color'
for m in b.data.materials:
    nt = m.node_tree; out = [n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial"][0]
    e = nt.nodes.new("ShaderNodeEmission")
    if m.name == "skin":
        at = [n for n in nt.nodes if n.bl_idname == "ShaderNodeAttribute" and n.attribute_name == "em"][0]; nt.links.new(at.outputs["Fac"], e.inputs[0])
    else: e.inputs[0].default_value = (0, 0, 0, 1)
    nt.links.new(e.outputs[0], out.inputs[0])
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = im; nt.nodes.active = t
bpy.ops.object.select_all(action='DESELECT'); b.select_set(True); bpy.context.view_layer.objects.active = b
bpy.ops.object.bake(type='EMIT', margin=16, use_clear=True)
a = np.array(im.pixels[:], np.float32).reshape(2048, 2048, 4)[::-1, :, 0]
cv2.imwrite(S + "nw/game_tex/figure_body_em.png", np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8)); print("EM_OK", a.min(), a.max(), (a > 0.1).mean())
