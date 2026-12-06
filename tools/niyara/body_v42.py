"""1) Тоньше перед бедра (вид сбоку): сдвиг внутрь по нормали на передней стороне бедра, от паха до колена (FRONT, мм).
2) Чёткий контур круга каждой ягодицы: модификатор Geometry Nodes после подразделения (плотная сетка) — купол внутри круга
(DOME, мм) и канавка по окружности (GROOVE, мм, ширина GW), кроме внутренней стороны (там межъягодичная складка).
python body_v42.py -- src dst"""
import bpy, sys, os, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices]); n = len(co); me.update(); N = np.array([v.normal[:] for v in me.vertices])
J = RL.joints(co); zh = float(J["thigh.L_head"][2]); zk = float(J["shin.L"][2]) if "shin.L" in J else zh - 0.42; yc = float(J["spine_head"][1]); W = RL.weights(); wa = np.zeros(n); tot = np.zeros(n)
for nm, (i, w) in W.items():
    if nm.startswith("DEF-"):
        tot[i] += w
        if any(k in nm for k in ("upper_arm", "forearm", "hand", "palm", "f_", "thumb")): wa[i] += w
body = (wa / np.maximum(tot, 1e-9)) < 0.1; sm = lambda x, a_, b_: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a_) / (b_ - a_), 0, 1)); dz = co[:, 2] - zh
front = np.clip(-N[:, 1], 0, 1) ** 1.5 * (co[:, 1] < yc + 0.02)
zz = sm(dz, zk - zh + 0.06, zk - zh + 0.14) * (1 - sm(dz, -0.06, 0.0))       # от колена до паха
d = -E("FRONT", 12) * 1e-3 * front * zz * sm(np.abs(co[:, 0]), 0.03, 0.07) * body
bk_ = np.clip(N[:, 1], 0, 1) * (co[:, 1] > yc)
bump = -E("BUMP", 0) * 1e-3 * bk_ * np.exp(-((dz - E("BUMPZ", -0.215)) / E("BUMPS", 0.04)) ** 2) * np.exp(-((np.abs(co[:, 0]) - 0.09) / 0.07) ** 2) * body
czm = (np.abs(co[:, 0]) < 0.02) & (dz < 0) & (dz > -0.25) & body; zc_ = co[czm, 2].min() if czm.any() else zh - 0.08
inner = np.clip(-N[:, 0] * np.sign(co[:, 0]), 0, 1) ** 0.7 * (np.abs(co[:, 0]) > 0.004)
gap = -E("GAP", 0) * 1e-3 * inner * np.exp(-((co[:, 2] - (zc_ + E("GAPZ", 0.0))) / E("GAPS", 0.035)) ** 2) * (co[:, 1] > yc - 0.01) * body
print("просвет между бёдрами сзади: внутрь до %.1f мм (промежность z %.3f)" % (-gap.min() * 1e3, zc_)); bump = bump + gap
print("бугор сзади бедра: внутрь до %.1f мм" % (-bump.min() * 1e3)); d = d + bump
for v, c in zip(me.vertices, co + N * d[:, None]): v.co = c
print("перед бедра: внутрь до %.1f мм (вершин %d); колено z %.3f, сустав %.3f" % (-d.min() * 1e3, int((d < -2e-4).sum()), zk, zh))
# ---- Geometry Nodes: круг ягодиц
CX, CZ, RX, RZ = E("CX", 0.09), zh + E("CZ", -0.02), E("RX", 0.095), E("RZ", 0.105); DOME, GROOVE, GW = E("DOME", 6) * 1e-3, E("GROOVE", 5) * 1e-3, E("GW", 0.10)
ng = bpy.data.node_groups.new("glute_ring", 'GeometryNodeTree'); ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
nd = ng.nodes; L = ng.links; gi = nd.new("NodeGroupInput"); go = nd.new("NodeGroupOutput")
def M(op, x, y=None, c=None):
    m = nd.new("ShaderNodeMath"); m.operation = op
    for k, v in enumerate((x, y, c)):
        if v is None: continue
        if isinstance(v, (int, float)): m.inputs[k].default_value = v
        else: L.new(v, m.inputs[k])
    return m.outputs[0]
pos = nd.new("GeometryNodeInputNamedAttribute"); pos.data_type = 'FLOAT_VECTOR'; pos.inputs["Name"].default_value = "rest_co"; nor = nd.new("GeometryNodeInputNormal"); sp = nd.new("ShaderNodeSeparateXYZ"); L.new(pos.outputs["Attribute"], sp.inputs[0]); spn = nd.new("ShaderNodeSeparateXYZ"); L.new(nor.outputs[0], spn.inputs[0])
x, y, z = sp.outputs[0], sp.outputs[1], sp.outputs[2]; ax = M('ABSOLUTE', x)
u = M('DIVIDE', M('SUBTRACT', ax, CX), RX); w_ = M('DIVIDE', M('SUBTRACT', z, CZ), RZ); r = M('SQRT', M('ADD', M('MULTIPLY', u, u), M('MULTIPLY', w_, w_)))
def smst(v, a_, b_): m = nd.new("ShaderNodeMapRange"); m.interpolation_type = 'SMOOTHSTEP'; L.new(v, m.inputs[0]); m.inputs[1].default_value = a_; m.inputs[2].default_value = b_; return m.outputs[0]
dome = M('MULTIPLY', M('POWER', M('MAXIMUM', M('SUBTRACT', 1.0, M('MULTIPLY', r, r)), 0.0), 0.6), DOME)
rr = M('DIVIDE', M('SUBTRACT', r, 1.0), GW); gro = M('MULTIPLY', M('EXPONENT', M('MULTIPLY', M('MULTIPLY', rr, rr), -1.0)), -GROOVE)
gro = M('MULTIPLY', gro, smst(ax, 0.025, 0.05)); gro = M('MULTIPLY', gro, M('SUBTRACT', 1.0, M('MULTIPLY', 0.6, smst(w_, 0.4, 0.9))))
back = M('MULTIPLY', smst(spn.outputs[1], 0.05, 0.4), smst(y, yc - 0.02, yc + 0.01))
dsp = M('MULTIPLY', M('ADD', dome, gro), back)
# паховые линии спереди (контур бёдер): канавка вдоль z = zc + GA·√(|x| − GX0), от бока к паху; у центра (|x| < 35–55 мм) сходит на нет
GA, GX0, GG, GWI = E("GA", 0.315), E("GX0", 0.015), E("GG", 0) * 1e-3, E("GWI", 0.008)
fz = M('ADD', zc_, M('MULTIPLY', GA, M('SQRT', M('MAXIMUM', M('SUBTRACT', ax, GX0), 0.0)))); qg = M('DIVIDE', M('SUBTRACT', z, fz), GWI)
groin = M('MULTIPLY', M('EXPONENT', M('MULTIPLY', M('MULTIPLY', qg, qg), -1.0)), -GG)
groin = M('MULTIPLY', groin, M('MULTIPLY', smst(ax, 0.035, 0.055), M('SUBTRACT', 1.0, smst(ax, 0.17, 0.21))))
groin = M('MULTIPLY', groin, M('MULTIPLY', smst(M('MULTIPLY', spn.outputs[1], -1.0), 0.1, 0.35), M('SUBTRACT', 1.0, smst(y, yc - 0.01, yc + 0.02))))
dsp = M('ADD', dsp, groin)
wsk = nd.new("GeometryNodeInputNamedAttribute"); wsk.data_type = 'FLOAT'; wsk.inputs["Name"].default_value = "u3_wa"; dsp = M('MULTIPLY', dsp, M('SUBTRACT', 1.0, smst(wsk.outputs["Attribute"], 0.02, 0.1)))
vs = nd.new("ShaderNodeVectorMath"); vs.operation = 'SCALE'; L.new(nor.outputs[0], vs.inputs[0]); L.new(dsp, vs.inputs["Scale"])
setp = nd.new("GeometryNodeSetPosition"); L.new(gi.outputs[0], setp.inputs["Geometry"]); L.new(vs.outputs[0], setp.inputs["Offset"]); L.new(setp.outputs[0], go.inputs[0])
# веса рук на вершинах (атрибут u3_wa переносится подразделением)
at = me.attributes.get("u3_wa") or me.attributes.new("u3_wa", 'FLOAT', 'POINT'); at.data.foreach_set("value", (wa / np.maximum(tot, 1e-9)).astype(np.float32))
for md in list(o.modifiers):
    if md.type == 'NODES' and md.name == "glute_ring": o.modifiers.remove(md)
gm = o.modifiers.new("glute_ring", 'NODES'); gm.node_group = ng
names = [m.name for m in o.modifiers]; i_sub = names.index("sub"); 
while [m.name for m in o.modifiers].index("glute_ring") > i_sub + 1: bpy.ops.object.modifier_move_up({"object": o}, modifier="glute_ring") if False else o.modifiers.move([m.name for m in o.modifiers].index("glute_ring"), i_sub + 1)
print("модификаторы:", [m.name for m in o.modifiers])
rc = me.attributes.get("rest_co") or me.attributes.new("rest_co", 'FLOAT_VECTOR', 'POINT'); rc.data.foreach_set("vector", np.array([v.co[:] for v in me.vertices], np.float32).ravel())   # круг — в координатах стоя (до позы)
me.update(); dg = bpy.context.evaluated_depsgraph_get(); em = o.evaluated_get(dg).to_mesh(); print("плотная сетка с кругом: вершин", len(em.vertices)); o.evaluated_get(dg).to_mesh_clear()
bpy.ops.wm.save_as_mainfile(filepath=a[1])
