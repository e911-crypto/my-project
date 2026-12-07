"""Общее затенение складок и стыков тела (AO-узел Cycles по пикселям): под грудью, подмышки, локти, колени, шея, пальцы, стыки частей.
python global_shade.py -- in.blend out.blend  (env GMIN — самый тёмный тон, GD — радиус, м)"""
import bpy, sys, os
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d)); a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=S + a[0]); k = 0
for mn in ("ny_torso", "ny_legs", "ny_arms", "ny_face"):
    mat = bpy.data.materials.get(mn)
    if not mat: continue
    nt = mat.node_tree; ma = next((n for n in nt.nodes if n.type == 'MIX_RGB' and n.inputs[2].is_linked and n.inputs[2].links[0].from_node.type == 'ATTRIBUTE' and n.inputs[2].links[0].from_node.attribute_name == "ao"), None)
    if ma is None: continue
    src = ma.inputs[1].links[0].from_socket
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = int(E("AOS", 16)); ao.inside = False; ao.only_local = False; ao.inputs["Distance"].default_value = E("GD", 0.04)
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[3].default_value = E("GMIN", 0.5); mr.inputs[4].default_value = 1.0; nt.links.new(ao.outputs["AO"], mr.inputs[0])
    mu = nt.nodes.new("ShaderNodeMixRGB"); mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1.0; nt.links.new(src, mu.inputs[1]); nt.links.new(mr.outputs[0], mu.inputs[2]); nt.links.new(mu.outputs[0], ma.inputs[1]); k += 1
print("материалов с общим затенением складок:", k); bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
