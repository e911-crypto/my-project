"""Затенение углублений складки между бёдрами/паха/ягодичной борозды ПО ПИКСЕЛЯМ (AO-узел Cycles на настоящей поверхности с паховыми линиями),
только в маске зоны (атрибут cmask). Форма тела не меняется, рельеф не добавляется. python crotch_shade.py -- in.blend out.blend
env AMIN (самый тёмный тон), DIST (радиус, м), ZLO/ZHI, XM"""
import bpy, sys, os, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d)); a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=S + a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices])
sm = lambda v, lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((v - lo) / (hi - lo), 0, 1))
zlo, zhi, xm = E("ZLO", 0.58), E("ZHI", 1.00), E("XM", 0.19)
m = sm(co[:, 2], zlo, zlo + 0.07) * (1 - sm(co[:, 2], zhi - 0.07, zhi)) * (1 - sm(np.abs(co[:, 0]), xm - 0.07, xm))
ca = me.color_attributes.get("cmask") or me.color_attributes.new("cmask", 'FLOAT_COLOR', 'POINT')
for i, d in enumerate(ca.data): d.color = (m[i], m[i], m[i], 1.0)
k = 0
for mn in ("ny_torso", "ny_legs"):
    mat = bpy.data.materials.get(mn)
    if not mat: continue
    nt = mat.node_tree; ma = next((n for n in nt.nodes if n.type == 'MIX_RGB' and n.inputs[2].is_linked and n.inputs[2].links[0].from_node.type == 'ATTRIBUTE'), None)
    if ma is None: print("нет узла ao в", mn); continue
    src = ma.inputs[1].links[0].from_socket
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = int(E("AOS", 24)); ao.inside = False; ao.only_local = False; ao.inputs["Distance"].default_value = E("DIST", 0.05)
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[3].default_value = E("AMIN", 0.25); mr.inputs[4].default_value = 1.0; nt.links.new(ao.outputs["AO"], mr.inputs[0])
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "cmask"
    mx = nt.nodes.new("ShaderNodeMixRGB"); mx.inputs[1].default_value = (1, 1, 1, 1); nt.links.new(at.outputs["Fac"], mx.inputs[0]); nt.links.new(mr.outputs[0], mx.inputs[2])
    mu = nt.nodes.new("ShaderNodeMixRGB"); mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1.0; nt.links.new(src, mu.inputs[1]); nt.links.new(mx.outputs[0], mu.inputs[2]); nt.links.new(mu.outputs[0], ma.inputs[1]); k += 1
print("материалов с затенением складки:", k, "; вершин в маске > 0.5:", int((m > 0.5).sum())); bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
