"""Куртка расстёгнута до первой (верхней) световозвращающей полосы; под курткой — футболка.
python unzip_patch.py -- a.blend [b.blend ...]   (правит материал «jacket» и молнию на месте; исходники — *.pre_unzip.blend)"""
import bpy, sys, shutil, numpy as np
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
ZB = 1.448                      # верх нагрудной полосы (полоса 1,404–1,446)
SL = 0.56; W0 = 0.004           # полуширина раскрытия: W0 + SL·(z − ZB)
TEE = (0.90, 0.90, 0.88); RIB = (0.74, 0.74, 0.73); TAPE = (0.035, 0.04, 0.06); YC = -0.04
def lin(c): c = np.asarray(c, float); return tuple(np.where(c < 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4))
for path in sys.argv[sys.argv.index("--") + 1:]:
    shutil.copy(S + path, S + path.replace(".blend", ".pre_unzip.blend"))
    bpy.ops.wm.open_mainfile(filepath=S + path)
    m = bpy.data.materials["jacket"]; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    if "unzip" in m: print("already patched", path); continue
    sp = [n for n in nt.nodes if n.bl_idname == "ShaderNodeSeparateXYZ"][0]
    ga = [n for n in nt.nodes if n.bl_idname == "ShaderNodeAttribute" and n.attribute_name == "ga"][0]
    nk = [n for n in nt.nodes if n.bl_idname == "ShaderNodeAttribute" and n.attribute_name == "nk"][0]
    col = [b.inputs["Base Color"].links[0].from_socket]
    def M(op, a, bv=None):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = op
        for k_, v_ in ((0, a), (1, bv)):
            if v_ is None: continue
            if isinstance(v_, (int, float)): n.inputs[k_].default_value = v_
            else: nt.links.new(v_, n.inputs[k_])
        return n.outputs[0]
    def gt(a, v): return M('GREATER_THAN', a, v)
    def lt(a, v): return M('LESS_THAN', a, v)
    def mul(*a):
        r = a[0]
        for q in a[1:]: r = M('MULTIPLY', r, q)
        return r
    def over(rgb, mask):
        mx_ = nt.nodes.new("ShaderNodeMix"); mx_.data_type = 'RGBA'; nt.links.new(mask, mx_.inputs[0]); nt.links.new(col[0], mx_.inputs[6]); mx_.inputs[7].default_value = (*lin(rgb), 1); col[0] = mx_.outputs[2]
    Z = sp.outputs[2]; ax = M('ABSOLUTE', M('SUBTRACT', sp.outputs[0], 1.0)); Y = M('SUBTRACT', sp.outputs[1], 1.0)
    body_ = M('SUBTRACT', 1.0, gt(ga.outputs["Fac"], 0.5)); front = lt(Y, YC)
    hw = M('ADD', M('MULTIPLY', M('SUBTRACT', Z, ZB), SL), W0)                              # полуширина раскрытия на этой высоте
    d = M('SUBTRACT', hw, ax)                                                               # > 0 — внутри раскрытия (расстояние до края по горизонтали)
    base = mul(body_, front, gt(Z, ZB))
    over(TAPE, mul(base, gt(d, -0.0065)))                                                   # тесьма молнии по краям полочек
    over(TEE, mul(base, gt(d, 0.0)))                                                        # футболка
    over(tuple(c * 0.80 for c in TEE), mul(base, gt(d, 0.0), lt(d, 0.005)))                 # тень от края куртки на футболке
    over(RIB, mul(base, gt(d, 0.0), gt(nk.outputs["Fac"], 0.989)))                          # окантовка горловины футболки
    nt.links.new(col[0], b.inputs["Base Color"]); m["unzip"] = 1
    # молния: планка — до ZB, бегунок — там же
    zo = bpy.data.objects["zip"]; me = zo.data; V = np.array([v.co[:] for v in me.vertices]); n0 = len(V) - 4
    keep = [i for i in range(n0) if V[i, 2] <= ZB + 0.006]; top = max(keep, key=lambda i: V[i, 2]); zt = V[top, 2]; yy = V[top, 1] - 0.002
    sl = np.array([(-0.006, yy, zt + 0.006), (0.006, yy, zt + 0.006), (0.004, yy - 0.001, zt - 0.02), (-0.004, yy - 0.001, zt - 0.02)])
    nv = [tuple(V[i]) for i in keep] + [tuple(p) for p in sl]; nf = [(2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i) for i in range(1, len(keep) // 2)]; k0 = len(keep); nf.append((k0, k0 + 1, k0 + 2, k0 + 3))
    mats = list(me.materials); nm = bpy.data.meshes.new("zip"); nm.from_pydata(nv, [], nf); nm.update()
    for mt in mats: nm.materials.append(mt)
    zo.data = nm
    bpy.ops.wm.save_mainfile(); print("UNZIP_OK", path, "zip top z %.3f" % zt, "strip verts", k0)
