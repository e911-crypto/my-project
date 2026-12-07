"""Каре «Bob_Blunt» (MakeHuman, CC0, автор MRT): импорт, посадка на нашу голову (масштаб по ширине свода, верх — на макушку, центр — по своду),
волосы вытолкнуты из-под кожи (зазор), цвет — тёмный как на фото ИИ. python hair_bob.py -- in.blend out.blend"""
import bpy, sys, os, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d)); D = S + "ext_hair/hair/toigo_blunt_bob/"
bpy.ops.wm.open_mainfile(filepath=S + a[0]); sc = bpy.context.scene
for nm in ("hair", "hair_t", "hair_bob"):
    if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
bo = bpy.data.objects["body_hunter"]; dg = bpy.context.evaluated_depsgraph_get(); em = bo.evaluated_get(dg).to_mesh()
P = np.array([v.co[:] for v in em.vertices]); H = P[P[:, 2] > 1.62]; top = H[:, 2].max()
lev = H[np.abs(H[:, 2] - (top - 0.07)) < 0.006]; hw = lev[:, 0].max() - lev[:, 0].min(); cy = 0.5 * (lev[:, 1].max() + lev[:, 1].min()); cx = 0.5 * (lev[:, 0].max() + lev[:, 0].min())
bpy.ops.wm.obj_import(filepath=D + "bob_blunt.obj", forward_axis='NEGATIVE_Z', up_axis='Y'); h = bpy.context.selected_objects[0]; h.name = "hair_bob"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); me = h.data; C = np.array([v.co[:] for v in me.vertices])
htop = C[:, 2].max(); hl = C[np.abs(C[:, 2] - (htop - (top - (top - 0.07)) * 0 - 0.0)) < 1e9]
cap = C[C[:, 2] > htop - (C[:, 2].max() - C[:, 2].min()) * 0.30]; capw = cap[:, 0].max() - cap[:, 0].min()
s = (hw + 2 * E("THK", 0.016)) / capw * E("SK", 1.0); C = (C - [0.5 * (C[:, 0].max() + C[:, 0].min()), 0.5 * (cap[:, 1].max() + cap[:, 1].min()), htop]) * s + [cx, cy + E("DY", 0.0), top + E("DZ", 0.010)]
zear = top - E("ZEAR", 0.13); kl = E("LEN", 1.30); low = C[:, 2] < zear; C[low, 2] = zear - (zear - C[low, 2]) * kl          # длиннее: ниже уровня ушей
tip = np.clip((zear - E("TIPZ", 0.15) - C[:, 2]) / 0.05, 0, 1); C[:, 0] = C[:, 0] - (C[:, 0] - cx) * E("TIPIN", 0.06) * tip; C[:, 1] = C[:, 1] - (C[:, 1] - cy) * E("TIPIN", 0.06) * tip     # концы чуть внутрь
yfr = C[:, 1].min(); fr = np.clip(((yfr + E("FRD", 0.06)) - C[:, 1]) / 0.04, 0, 1); hz = np.clip((C[:, 2] - (top - 0.16)) / 0.04, 0, 1) * np.clip(((top + 0.01) - C[:, 2]) / 0.03, 0, 1)
side = np.clip((C[:, 0] - cx + E("FRX0", 0.02)) / E("FRXW", 0.07), 0, 1)                                                     # косая чёлка от пробора на другую сторону
C[:, 2] -= E("FRING", 0.035) * fr * hz * side; C[:, 1] -= 0.006 * fr * hz * side
eyez = top - E("EYEDZ", 0.135); eb = np.exp(-((C[:, 2] - eyez) / 0.04) ** 2) * np.clip((cy - 0.03 - C[:, 1]) / 0.04, 0, 1) * np.clip((C[:, 0] - cx) / 0.03, 0, 1)
C[:, 0] += E("EYEOUT", 0.014) * eb                                                                                       # прядь у глаза — к виску
vz = np.clip((top - 0.06 - C[:, 2]) / 0.06, 0, 1); C[:, 0] = cx + (C[:, 0] - cx) * (1 + (E("VOLX", 1.0) - 1) * vz)             # пышнее по бокам (ниже висков)
vside = np.where(C[:, 0] < cx, E("VXR", 1.0), E("VXL", 1.0)); C[:, 0] = cx + (C[:, 0] - cx) * (1 + (vside - 1) * vz)              # объём по сторонам отдельно (её правая — x<cx)
C[:, 0] += E("DXLOW", 0.0) * vz                                                                                           # низ каре смещён вбок (как лежат волосы на фото)
fw = np.clip((cy - 0.02 - C[:, 1]) / 0.03, 0, 1) * np.exp(-((C[:, 2] - (top - E("FSZ", 0.17))) / E("FSW", 0.06)) ** 2)        # пряди у лица (спереди от ушей)
C[:, 0] += np.where(C[:, 0] < cx, -E("FACEOUTR", 0.0), E("FACEOUTL", 0.0)) * fw                                           # отвести от щёк наружу
# её правая сторона (пробор): пряди спереди от уха заправлены за ухо — уходят назад, ухо открыто
lat = np.clip((cx - C[:, 0] - E("TKX", 0.035)) / 0.02, 0, 1); frt = np.clip((cy + E("TKY", 0.015) - C[:, 1]) / 0.03, 0, 1)
zt = np.clip((zear + E("TKZ", 0.035) - C[:, 2]) / 0.03, 0, 1); wt_ = lat * frt * zt
C[:, 1] += E("TUCKR", 0.0) * wt_; C[:, 0] -= 0.35 * E("TUCKR", 0.0) * wt_
# линия волос надо лбом выше (лоб открыт, как на фото): передние пряди верхней части поднимаются
hl = np.clip((cy - 0.03 - C[:, 1]) / 0.03, 0, 1) * np.clip((C[:, 2] - (top - 0.17)) / 0.03, 0, 1) * np.clip(((top - 0.03) - C[:, 2]) / 0.03, 0, 1)
C[:, 2] += E("HLRAISE", 0.0) * hl
C[:, 1] = cy + (C[:, 1] - cy) * (1 + (E("VOLY", 1.0) - 1) * vz * (C[:, 1] > cy))
cr = np.clip((C[:, 2] - (top - 0.08)) / 0.08, 0, 1); C[:, 2] += E("CROWN", 0.0) * cr                                             # объём у макушки
front = C[:, 1].min(), C[:, 1].max(); print("каре: масштаб %.4f, высота %.1f см, ширина свода головы %.1f см; y %.3f..%.3f" % (s, (C[:, 2].max() - C[:, 2].min()) * 100, hw * 100, *front))
bvh = BVHTree.FromPolygons(P.tolist(), [p.vertices[:] for p in em.polygons]); mv = 0
for it in range(3):
    for i in range(len(C)):
        r = bvh.find_nearest(Vector(C[i]), 0.03)
        if r[0] is None: continue
        d = (C[i] - np.array(r[0])) @ np.array(r[1])
        if d < E("GAP", 0.004): C[i] = np.array(r[0]) + np.array(r[1]) * E("GAP", 0.004); mv += 1
me.vertices.foreach_set("co", C.astype(np.float32).ravel()); me.update(); print("вытолкнуто из-под кожи: %d" % mv)
mat = bpy.data.materials.new("hair_bob_mat"); mat.use_nodes = True; nt = mat.node_tree; b = nt.nodes["Principled BSDF"]
tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(D + "StrawberryBlondHair.png")
hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = E("HSAT", 0.55); hs.inputs["Value"].default_value = E("HVAL", 0.16); nt.links.new(tx.outputs["Color"], hs.inputs["Color"])
nt.links.new(hs.outputs["Color"], b.inputs["Base Color"]); nt.links.new(tx.outputs["Alpha"], b.inputs["Alpha"])
b.inputs["Roughness"].default_value = E("HROUGH", 0.48); b.inputs["Specular IOR Level"].default_value = E("HSPEC", 0.22)
nm_ = nt.nodes.new("ShaderNodeTexImage"); nm_.image = bpy.data.images.load(D + "BakedHairNORMAL.png"); nm_.image.colorspace_settings.name = "Non-Color"
nmap = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(nm_.outputs["Color"], nmap.inputs["Color"]); nt.links.new(nmap.outputs["Normal"], b.inputs["Normal"])
try: mat.blend_method = 'HASHED'
except Exception: pass
me.materials.clear(); me.materials.append(mat)
for p in me.polygons: p.use_smooth = True
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
