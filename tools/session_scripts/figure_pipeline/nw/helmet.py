"""Белая каска (СОМЗ-55 по образцу из игры): купол с толщиной стенки, козырёк, три ребра жёсткости. figure_new.blend -> figure_new.blend"""
import bpy, bmesh, json, math, sys, numpy as np
sys.path.insert(0, "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/nw")
import helmet_cfg as HC
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
H = json.load(open(S + "nw/head2.json")); s = H["s"]; T = np.array(H["T"])
bpy.ops.wm.open_mainfile(filepath=S + "nw/figure_new.blend")
for o in [o for o in bpy.data.objects if o.name.startswith("helmet")]: bpy.data.objects.remove(o)
c = HC.cfg(bpy.data.objects["mh_body"], T, s); print("helmet cfg", {k: round(v, 4) for k, v in c.items()})
V = []; F = []; FM = []; SEG = 48
def ring(r, h): 
    b = len(V)
    for k in range(SEG):
        th = 2 * math.pi * k / SEG; V.append((r * HC.KX * math.cos(th), -r * HC.KY * math.sin(th), h))
    return b
outer = [ring(r, h) for r, h in HC.PROF[:-1]]; inner = [ring(r - 0.004, h - 0.003) for r, h in HC.PROF[:-1]]
to = len(V); V.append((0, 0, HC.PROF[-1][1])); ti = len(V); V.append((0, 0, HC.PROF[-1][1] - 0.003))
for rings, mat, top in ((outer, 0, to), (inner, 1, ti)):
    for i in range(len(rings) - 1):
        for k in range(SEG): F.append((rings[i] + k, rings[i] + (k + 1) % SEG, rings[i + 1] + (k + 1) % SEG, rings[i + 1] + k)); FM.append(mat)
    for k in range(SEG): F.append((rings[-1] + k, rings[-1] + (k + 1) % SEG, top)); FM.append(mat)
for k in range(SEG): F.append((outer[0] + k, outer[0] + (k + 1) % SEG, inner[0] + (k + 1) % SEG, inner[0] + k)); FM.append(0)
# козырёк: уплощённый эллипсоид впереди
b0 = len(V); NV_, NK = 8, 28
for i in range(NV_ + 1):
    v_ = math.pi * i / NV_
    for k in range(NK):
        th = 2 * math.pi * k / NK
        V.append((0.105 * math.sin(v_) * math.cos(th), -(0.07 + 0.085 * math.sin(v_) * math.sin(th)) - 0.03, -0.012 + 0.006 * math.cos(v_)))
for i in range(NV_):
    for k in range(NK): F.append((b0 + i * NK + k, b0 + i * NK + (k + 1) % NK, b0 + (i + 1) * NK + (k + 1) % NK, b0 + (i + 1) * NK + k)); FM.append(0)
# рёбра жёсткости: три валика по куполу спереди назад
_rs = [p[0] for p in HC.PROF][::-1][:-2]; _hs = [p[1] for p in HC.PROF][::-1][:-2]
def dome_h(x, y): return float(np.interp(math.hypot(x / HC.KX, y / HC.KY), _rs, _hs))
for off in (-0.034, 0.0, 0.034):                       # валики лежат на поверхности купола (центр чуть утоплен), идут спереди назад
    yl = 0.100 if off == 0 else 0.086
    pts = [np.array((off, yy_, dome_h(off, yy_) + 0.0006)) for yy_ in np.linspace(-yl, yl, 25)]
    b1 = len(V)
    for q, p in enumerate(pts):
        tg = pts[min(q + 1, 24)] - pts[max(q - 1, 0)]; tg /= np.linalg.norm(tg); ex = np.array((1.0, 0, 0)); en = np.cross(tg, ex); en /= np.linalg.norm(en)
        rr_ = 0.0060 * math.sin(math.pi * (q + 0.6) / 25.2) ** 0.5            # к концам валик сходит на нет
        for j in range(8):
            a = 2 * math.pi * j / 8; V.append(tuple(p + rr_ * (math.cos(a) * ex + math.sin(a) * en)))
    for q in range(24):
        for j in range(8): F.append((b1 + q * 8 + j, b1 + q * 8 + (j + 1) % 8, b1 + (q + 1) * 8 + (j + 1) % 8, b1 + (q + 1) * 8 + j)); FM.append(0)
W = HC.to_world(np.array(V), c)
me = bpy.data.meshes.new("helmet"); me.from_pydata([tuple(v) for v in W], [], F); me.update()
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
def lin(v): return (v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
def mat(name, rgb, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*[lin(x) for x in rgb], 1); b.inputs["Roughness"].default_value = rough; return m
me.materials.append(mat("helmet_white", (0.95, 0.95, 0.95), 0.3)); me.materials.append(mat("helmet_in", (0.07, 0.07, 0.075), 0.85))
for p, mi_ in zip(me.polygons, FM): p.material_index = mi_; p.use_smooth = True
ob = bpy.data.objects.new("helmet", me); bpy.context.scene.collection.objects.link(ob)
bpy.ops.wm.save_as_mainfile(filepath=S + "nw/figure_new.blend"); print("saved helmet", len(V))
