import bpy, json, numpy as np
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
H2 = json.load(open(S + "nw/head2.json")); E = H2["skinE"]; S0 = (238, 200, 182)
lb = lambda c: 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]; SK = [0.5 * s0 + 0.5 * min(255.0, v * lb(S0) / lb(E)) for s0, v in zip(S0, E)]
lin = lambda c: [((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c]
for f in ("nw/figure_168.blend", "nw/figure_new.blend"):
    bpy.ops.wm.open_mainfile(filepath=S + f); jk = bpy.data.materials["jacket"]; jn = jk.node_tree
    if any(n.type == 'EMISSION' for n in jn.nodes): print("already", f); continue
    jb = jn.nodes["Principled BSDF"]; jg = [n for n in jn.nodes if n.type == 'MATH' and n.operation == 'GREATER_THAN'][0]; jm = [n for n in jn.nodes if n.type == 'MIX'][0]
    jm.inputs[7].default_value = (*lin([c / 255 for c in SK]), 1)
    jo = [n for n in jn.nodes if n.type == 'OUTPUT_MATERIAL'][0]; je = jn.nodes.new('ShaderNodeEmission'); je.inputs[0].default_value = (*lin([c / 255 for c in E]), 1)
    jea = jn.nodes.new('ShaderNodeAttribute'); jea.attribute_name = 'em'; jf = jn.nodes.new('ShaderNodeMath'); jf.operation = 'MULTIPLY'; jn.links.new(jea.outputs['Fac'], jf.inputs[0]); jn.links.new(jg.outputs[0], jf.inputs[1])
    jx = jn.nodes.new('ShaderNodeMixShader'); jn.links.new(jf.outputs[0], jx.inputs[0]); jn.links.new(jb.outputs[0], jx.inputs[1]); jn.links.new(je.outputs[0], jx.inputs[2]); jn.links.new(jx.outputs[0], jo.inputs[0])
    bpy.ops.wm.save_as_mainfile(filepath=S + f); print("patched", f)
