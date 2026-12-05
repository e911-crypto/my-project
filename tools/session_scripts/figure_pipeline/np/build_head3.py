import bpy, sys, numpy as np, math
from scipy.interpolate import PchipInterpolator
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
facepng, hairpng, out = sys.argv[sys.argv.index("--")+1:][:3]
bpy.ops.wm.open_mainfile(filepath=S + "figure_head_best.blend")
img = bpy.data.images["head_a_photo"]
if img.packed_file: img.unpack(method='REMOVE')
img.filepath = S + facepng; img.source = 'FILE'; img.reload(); img.colorspace_settings.name = 'sRGB'; img.pack()
hi = bpy.data.images.load(S + hairpng); hi.alpha_mode = 'STRAIGHT'; hi.colorspace_settings.name = 'sRGB'; hi.pack(); hi.use_fake_user = True
h = bpy.data.objects["Hair_long01"]; m = h.data.materials[0]
m.use_nodes = True; nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]
t = nt.nodes.new("ShaderNodeTexImage"); t.image = hi; t.interpolation = 'Cubic'
nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"]); nt.links.new(t.outputs["Alpha"], bsdf.inputs["Alpha"])
try: m.surface_render_method = 'DITHERED'
except Exception: pass
m.use_backface_culling = False
# ---- женская шея
nk = bpy.data.objects["neck"]
prof = np.array([  # z, полуширина a, полуглубина b, центр y
    [-0.012, 0.036, 0.043, 0.030],
    [-0.060, 0.031, 0.039, 0.031],
    [-0.100, 0.0295, 0.037, 0.033],
    [-0.140, 0.0335, 0.040, 0.038],
    [-0.172, 0.046, 0.048, 0.043],
    [-0.215, 0.074, 0.062, 0.050]])
zs = np.linspace(prof[0, 0], prof[-1, 0], 60); fz = lambda k: PchipInterpolator(prof[::-1, 0], prof[::-1, k])(zs)
A, Bd, Y0 = fz(1), fz(2), fz(3)
N = 72
verts = []; uvs = []; faces = []
for i, z in enumerate(zs):
    for j in range(N + 1):
        th = 2 * math.pi * j / N
        verts.append((A[i] * math.sin(th), Y0[i] - Bd[i] * math.cos(th), z))
        uvs.append((j / N, 1 - i / (len(zs) - 1)))
for i in range(len(zs) - 1):
    for j in range(N):
        a = i * (N + 1) + j; faces.append((a, a + 1, a + N + 2, a + N + 1))
me = bpy.data.meshes.new("neck_f")
vs = []; 
# вершины без дублей шва: строим по петлям и задаём UV по угловым индексам
verts2 = [(A[i] * math.sin(2 * math.pi * (j % N) / N), Y0[i] - Bd[i] * math.cos(2 * math.pi * (j % N) / N), zs[i]) for i in range(len(zs)) for j in range(N)]
faces2 = [(i * N + j, i * N + (j + 1) % N, (i + 1) * N + (j + 1) % N, (i + 1) * N + j) for i in range(len(zs) - 1) for j in range(N)]
me.from_pydata(verts2, [], faces2); me.update()
uvl = me.uv_layers.new(name="UVMap")
for p in me.polygons:
    for li, vi in zip(p.loop_indices, p.vertices):
        ii, jj = divmod(vi, N)
        # шов: последняя грань — u=1 вместо 0
        u = jj / N
        if p.vertices[1] % N == 0 and jj == 0 and (p.vertices[0] % N) == N - 1: pass
        uvl.data[li].uv = (u, 1 - ii / (len(zs) - 1))
# починка шва: у граней последнего столбца вершины с j=0 получают u=1
for p in me.polygons:
    js = [vi % N for vi in p.vertices]
    if N - 1 in js and 0 in js:
        for li, vi in zip(p.loop_indices, p.vertices):
            if vi % N == 0: uvl.data[li].uv = (1.0, uvl.data[li].uv[1])
for p in me.polygons: p.use_smooth = True
# нормали наружу: проверка по первой грани
nk.data = me
nm = bpy.data.materials.new("neck_f"); nm.use_nodes = True
nb = nm.node_tree.nodes["Principled BSDF"]
ti = nm.node_tree.nodes.new("ShaderNodeTexImage"); ti.image = bpy.data.images.load(S + "np/neck_tex.png"); ti.extension = 'EXTEND'
ti.image.colorspace_settings.name = 'sRGB'; ti.image.pack()
nm.node_tree.links.new(ti.outputs["Color"], nb.inputs["Base Color"])
nk.data.materials.append(nm)
bpy.ops.wm.save_as_mainfile(filepath=S + out); print("built", out)
