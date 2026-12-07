"""Анатомическая детализация спины ПО ПИКСЕЛЯМ плотной сетки (в узлах Geometry Nodes, после подразделения): борозда вдоль позвоночника, ямочки на пояснице,
валики мышц-разгибателей, лопатки. Общие анатомические черты, не копия чьей-то фигуры. python back_detail_gn.py -- in.blend out.blend (env K — сила, 1 = по умолчанию)"""
import bpy, sys, os
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d)) * float(os.environ.get("K", 1.0)); Ez = lambda k, d: float(os.environ.get(k, d)); a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=S + a[0]); o = bpy.data.objects["cm_reom"]; ng = o.modifiers["glute_ring"].node_group; nd = ng.nodes; L = ng.links
if any(n.name == "BACKDET" for n in nd): raise SystemExit("уже добавлено")
go = next(n for n in nd if n.type == 'GROUP_OUTPUT'); prev = go.inputs[0].links[0].from_socket
pos = next(n for n in nd if n.type == 'INPUT_ATTRIBUTE' if False) if False else next(n for n in nd if n.bl_idname == "GeometryNodeInputNamedAttribute" and n.inputs["Name"].default_value == "rest_co")
nor = next(n for n in nd if n.bl_idname == "GeometryNodeInputNormal")
def M(op, x, y=None, c=None):
    m = nd.new("ShaderNodeMath"); m.operation = op
    for k, v in enumerate((x, y, c)):
        if v is None: continue
        if isinstance(v, (int, float)): m.inputs[k].default_value = v
        else: L.new(v, m.inputs[k])
    return m.outputs[0]
def smst(v, a_, b_): m = nd.new("ShaderNodeMapRange"); m.interpolation_type = 'SMOOTHSTEP'; L.new(v, m.inputs[0]); m.inputs[1].default_value = a_; m.inputs[2].default_value = b_; return m.outputs[0]
sp = nd.new("ShaderNodeSeparateXYZ"); L.new(pos.outputs["Attribute"], sp.inputs[0]); spn = nd.new("ShaderNodeSeparateXYZ"); L.new(nor.outputs[0], spn.inputs[0])
x, y, z = sp.outputs[0], sp.outputs[1], sp.outputs[2]; ax = M('ABSOLUTE', x)
def g(v, m_, s_): u = M('DIVIDE', M('SUBTRACT', v, m_), s_); return M('EXPONENT', M('MULTIPLY', M('MULTIPLY', u, u), -1.0))
def band(v, lo, hi, lo2=None, hi2=None):
    r = smst(v, lo, hi)
    return r if lo2 is None else M('MULTIPLY', r, M('SUBTRACT', 1.0, smst(v, lo2, hi2)))
d = M('MULTIPLY', M('MULTIPLY', g(x, 0.0, Ez("SPW", 0.011)), band(z, 1.12, 1.20, 1.50, 1.56)), -E("SPINE", 0.0030))                 # борозда вдоль позвоночника
d = M('ADD', d, M('MULTIPLY', M('MULTIPLY', g(ax, 0.050, Ez("DW", 0.013)), g(z, 1.045, Ez("DH", 0.017))), -E("DIMP", 0.0060)))                  # ямочки на пояснице
d = M('ADD', d, M('MULTIPLY', M('MULTIPLY', g(ax, 0.032, 0.019), band(z, 1.06, 1.14, 1.34, 1.42)), E("ERECT", 0.0034)))        # валики мышц-разгибателей
d = M('ADD', d, M('MULTIPLY', M('MULTIPLY', M('MULTIPLY', g(ax, 0.095, 0.036), g(z, 1.43, 0.055)), smst(ax, 0.045, 0.075)), E("SCAP", 0.0045)))     # лопатки
d = M('ADD', d, M('MULTIPLY', M('MULTIPLY', g(ax, 0.080, 0.012), g(z, 1.385, 0.010)), E("SCAPI", 0.0018)))                    # нижний угол лопатки
fq = M('MAXIMUM', M('SUBTRACT', ax, Ez("FX0", 0.07)), 0.0); fz = M('ADD', Ez("FZ0", 0.772), M('MULTIPLY', Ez("FRISE", 3.2), M('MULTIPLY', fq, fq)))                                     # линия складки под ягодицей: у борозды выше, к бокам ниже
fl = M('MULTIPLY', g(z, fz, Ez("FWD", 0.0090)), M('MULTIPLY', smst(ax, 0.020, 0.045), M('SUBTRACT', 1.0, smst(ax, 0.14, 0.19))))
d = M('ADD', d, M('MULTIPLY', fl, -E("FOLD", 0.0055)))                                                                       # складка под ягодицей — чётче
rg = M('MULTIPLY', g(z, M('ADD', fz, 0.024), 0.016), M('MULTIPLY', smst(ax, 0.02, 0.05), M('SUBTRACT', 1.0, smst(ax, 0.14, 0.19))))
d = M('ADD', d, M('MULTIPLY', rg, E("ROLL", 0.0030)))                                                                       # валик ягодицы над складкой (нижний край щеки нависает)
cl = M('MULTIPLY', g(ax, 0.0, Ez("CLW", 0.0095)), M('MULTIPLY', smst(z, 0.80, 0.86), M('SUBTRACT', 1.0, smst(z, 0.99, 1.05))))
d = M('ADD', d, M('MULTIPLY', cl, -E("CLEFT", 0.0065)))                                                                      # межъягодичная борозда — чётче
back = M('MULTIPLY', M('MULTIPLY', smst(spn.outputs[1], 0.15, 0.6), smst(y, 0.05, 0.10)), M('SUBTRACT', 1.0, smst(ax, 0.20, 0.27)))      # только спина
d = M('MULTIPLY', d, back)
vs = nd.new("ShaderNodeVectorMath"); vs.operation = 'SCALE'; L.new(nor.outputs[0], vs.inputs[0]); L.new(d, vs.inputs["Scale"])
sp2 = nd.new("GeometryNodeSetPosition"); sp2.name = "BACKDET"; L.new(prev, sp2.inputs["Geometry"]); L.new(vs.outputs[0], sp2.inputs["Offset"]); L.new(sp2.outputs[0], go.inputs[0])
print("детализация спины добавлена в сетку (узлы GN)"); bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
