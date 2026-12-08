"""Привязка 478 точек лица (mediapipe) к сетке MakeHuman: рендер головы MH анфас (ортографически, мягкий свет, цвет кожи, тёмные
радужки), поиск точек на рендере, луч назад на базовую сетку → треугольник + барицентрика. Пишет reom/mh_lm_bind.npz и chk/_mh_lm.png."""
import bpy, sys, os, numpy as np
sys.path.insert(0, "/tmp/claude-0/s/704453742176/scratchpad/work"); import mh_lib as MH
from mathutils import Vector
from mathutils.bvhtree import BVHTree
S = "/tmp/claude-0/s/704453742176/scratchpad/"
V0, F = MH.load_base(); N = len(V0); base = V0.copy()
for nm, w in (("universal-female-young-averagemuscle-averageweight", 1.0), ("asian-female-young", 0.5), ("caucasian-female-young", 0.5)):
    base += w * MH.load_target(MH.D + "targets/macrodetails/%s.target.gz" % nm, N)
W = MH.to_world(base); TR = MH.tris(F, ("body",)); TE = MH.tris(F, ("helper-l-eye", "helper-r-eye"))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def mk(name, T, col, smooth=True, sub=1):
    used = np.unique(T); rm = -np.ones(len(W), int); rm[used] = np.arange(len(used)); me = bpy.data.meshes.new(name); me.from_pydata(W[used].tolist(), [], rm[T].tolist()); me.update()
    for p in me.polygons: p.use_smooth = smooth
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    if sub: md = ob.modifiers.new("s", "SUBSURF"); md.levels = md.render_levels = sub
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = col; b.inputs["Roughness"].default_value = 0.6; me.materials.append(m); return ob
mk("skin", TR, (0.80, 0.62, 0.52, 1)); mk("eyes", TE, (0.25, 0.22, 0.2, 1), sub=1)
eyeZ = W[np.unique(np.concatenate([np.array(f) for f in F["joint-l-eye"]]))].mean(0)
cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.ortho_scale = 0.30; co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co)
co.location = (0, -1.0, eyeZ[2] - 0.03); co.rotation_euler = (np.pi / 2, 0, 0); sc.camera = co
for loc, en in (((-0.5, -1.0, eyeZ[2] + 0.4), 60), ((0.6, -0.8, eyeZ[2]), 25), ((0, -1.0, eyeZ[2] - 0.2), 12)):
    l = bpy.data.lights.new("l", "AREA"); l.energy = en; l.size = 1.0; lo = bpy.data.objects.new("l", l); lo.location = loc; sc.collection.objects.link(lo)
    d = Vector((0, 0, eyeZ[2])) - Vector(loc); lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.35, 0.37, 1); wd.node_tree.nodes["Background"].inputs[1].default_value = 0.25
sc.render.engine = "CYCLES"; sc.cycles.samples = 32; sc.render.resolution_x = sc.render.resolution_y = 1024; sc.render.filepath = S + "chk/_mh_front.png"; bpy.ops.render.render(write_still=True)
import fit34lib as F34
L = F34.detect(S + "chk/_mh_front.png"); print("точек на рендере MH:", None if L is None else len(L))
if L is not None:
    bv = BVHTree.FromPolygons(W.tolist(), TR.tolist()); res = 1024; osz = 0.30; tri = []; bc = []
    for u, v in L:
        x = (u / res - 0.5) * osz; z = (0.5 - v / res) * osz + (eyeZ[2] - 0.03); h = bv.ray_cast(Vector((x, -1.0, z)), Vector((0, 1, 0)))
        if h[0] is None: tri.append(-1); bc.append([0, 0, 0]); continue
        t_ = TR[h[2]]; A = W[t_]; p = np.array(h[0]); v0_, v1_, v2_ = A[1] - A[0], A[2] - A[0], p - A[0]
        d00, d01, d11 = v0_ @ v0_, v0_ @ v1_, v1_ @ v1_; d20, d21 = v2_ @ v0_, v2_ @ v1_; den = d00 * d11 - d01 * d01; b1 = (d11 * d20 - d01 * d21) / den; b2 = (d00 * d21 - d01 * d20) / den
        tri.append(h[2]); bc.append([1 - b1 - b2, b1, b2])
    np.savez(S + "reom/mh_lm_bind.npz", tri=np.array(tri), bc=np.array(bc), TR=TR, L=L)
    from PIL import Image, ImageDraw
    im = Image.open(S + "chk/_mh_front.png").convert("RGB"); dr = ImageDraw.Draw(im)
    for u, v in L: dr.ellipse((u - 2, v - 2, u + 2, v + 2), fill=(0, 255, 0))
    im.save(S + "chk/_mh_lm.png"); print("привязано:", int((np.array(tri) >= 0).sum()))
