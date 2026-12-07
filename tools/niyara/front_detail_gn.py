"""Анатомическая детализация переда ПО ПИКСЕЛЯМ плотной сетки (узлы GN): белая линия живота, края прямых мышц, рёберная дуга, ключицы и яремная ямка, пупок.
Общие анатомические черты; область ниже пупка и половые органы НЕ затрагиваются. python front_detail_gn.py -- in.blend out.blend (env FK — сила)"""
import bpy, sys, os
S = "/tmp/claude-0/s/704453742176/scratchpad/"; FK = float(os.environ.get("FK", 1.0)); E = lambda k, d: float(os.environ.get(k, d)) * FK; a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=S + a[0]); o = bpy.data.objects["cm_reom"]; ng = o.modifiers["glute_ring"].node_group; nd = ng.nodes; L = ng.links
if any(n.name == "FRONTDET" for n in nd): raise SystemExit("уже добавлено")
go = next(n for n in nd if n.type == 'GROUP_OUTPUT'); prev = go.inputs[0].links[0].from_socket
pos = next(n for n in nd if n.bl_idname == "GeometryNodeInputNamedAttribute" and n.inputs["Name"].default_value == "rest_co"); nor = next(n for n in nd if n.bl_idname == "GeometryNodeInputNormal")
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
def band(v, lo, hi, lo2, hi2): return M('MULTIPLY', smst(v, lo, hi), M('SUBTRACT', 1.0, smst(v, lo2, hi2)))
ABD = band(z, 1.115, 1.135, 1.255, 1.285)          # зона живота: от пупка до рёберной дуги
d = M('MULTIPLY', M('MULTIPLY', g(x, 0.0, 0.0065), ABD), -E("LALBA", 0.0022))                                                   # белая линия живота
d = M('ADD', d, M('MULTIPLY', M('MULTIPLY', g(ax, 0.062, 0.010), band(z, 1.13, 1.16, 1.23, 1.27)), -E("LSEMI", 0.0016)))      # края прямых мышц (мягко)
zc = M('SUBTRACT', 1.287, M('MULTIPLY', 0.75, ax))                                                                              # рёберная дуга: от мечевидного отростка вниз-в стороны
d = M('ADD', d, M('MULTIPLY', M('MULTIPLY', g(z, zc, 0.012), M('MULTIPLY', smst(ax, 0.02, 0.05), M('SUBTRACT', 1.0, smst(ax, 0.12, 0.17)))), E("COSTAL", 0.0020)))
d = M('ADD', d, M('MULTIPLY', M('MULTIPLY', g(x, 0.0, 0.0075), g(z, 1.108, 0.0105)), -E("NAVD", 0.0030)))                       # пупок — глубже, овалом
zcl = M('SUBTRACT', 1.545, M('MULTIPLY', 0.12, M('SUBTRACT', ax, 0.03)))                                                        # ключицы: от грудины к плечам, чуть вниз
d = M('ADD', d, M('MULTIPLY', M('MULTIPLY', g(z, zcl, 0.0075), M('MULTIPLY', smst(ax, 0.025, 0.045), M('SUBTRACT', 1.0, smst(ax, 0.12, 0.15)))), E("CLAV", 0.0022)))
d = M('ADD', d, M('MULTIPLY', M('MULTIPLY', g(x, 0.0, 0.012), g(z, 1.555, 0.012)), -E("NOTCH", 0.0030)))                       # яремная ямка
fn = smst(M('MULTIPLY', spn.outputs[1], -1.0), 0.2, 0.6)
zl = M('ADD', 0.762, M('MULTIPLY', E("GA", 0.57) / FK, M('SQRT', M('MAXIMUM', M('SUBTRACT', ax, 0.015), 0.0))))                      # паховая линия (контур бедра): от бока вниз к центру, у центра сходит на нет (не доходит до середины)
gm = M('MULTIPLY', smst(ax, 0.05, 0.09), M('SUBTRACT', 1.0, smst(ax, 0.17, 0.215)))
gv = M('MULTIPLY', g(z, zl, E("GWD", 0.015) / FK), gm); gr = M('MULTIPLY', g(z, M('SUBTRACT', zl, 0.030), 0.022), gm)
dg = M('ADD', M('MULTIPLY', gv, -E("GRV", 0.0042)), M('MULTIPLY', gr, E("GRG", 0.0024)))                                       # мягкая долина и валик бедра под ней
front = M('MULTIPLY', fn, smst(z, 1.08, 1.095))                              # только перед, выше пупка
d = M('ADD', M('MULTIPLY', d, front), M('MULTIPLY', dg, fn))
vs = nd.new("ShaderNodeVectorMath"); vs.operation = 'SCALE'; L.new(nor.outputs[0], vs.inputs[0]); L.new(d, vs.inputs["Scale"])
sp2 = nd.new("GeometryNodeSetPosition"); sp2.name = "FRONTDET"; L.new(prev, sp2.inputs["Geometry"]); L.new(vs.outputs[0], sp2.inputs["Offset"]); L.new(sp2.outputs[0], go.inputs[0])
print("детализация переда добавлена (выше пупка; ниже и половые органы не затронуты)"); bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
