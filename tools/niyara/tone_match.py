"""Единый тон кожи: текстуры тела (туловище, руки, ноги) приводятся к тону шеи по линии стыка текстур головы и туловища.
python tone_match.py -- src.blend dst.blend"""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; uv = me.uv_layers["UVMap"].data
def img_of(mi):
    for nd in me.materials[mi].node_tree.nodes:
        if nd.type == 'TEX_IMAGE' and nd.image and "albedo" in nd.image.name: return nd.image
imf, imt = img_of(3), img_of(4)
def px(im): w, h = im.size; return np.array(im.pixels[:], np.float32).reshape(h, w, 4), w, h
Pf, wf, hf = px(imf); Pt, wt, ht = px(imt)
vf, vt = {}, {}
for p in me.polygons:
    if p.material_index not in (3, 4): continue
    for li in p.loop_indices:
        v = me.loops[li].vertex_index; (vf if p.material_index == 3 else vt).setdefault(v, []).append(tuple(uv[li].uv))
seam = [v for v in vf if v in vt]; cf, ct = [], []
def samp(P, w, h, u, v, r=6):
    x, y = int(u * w) % w, int(v * h) % h; return P[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1, :3].reshape(-1, 3).mean(0)
for v in seam: cf.append(samp(Pf, wf, hf, *vf[v][0])); ct.append(samp(Pt, wt, ht, *vt[v][0]))
cf, ct = np.array(cf), np.array(ct); g = np.median(cf, 0) / np.maximum(np.median(ct, 0), 1e-3)
print("стык шея–туловище: вершин %d; цвет со стороны шеи %s, со стороны тела %s; поправка тела ×%s" % (len(seam), (np.median(cf, 0) * 255).round(), (np.median(ct, 0) * 255).round(), g.round(3)))
for mi in (4, 5, 6):
    im = img_of(mi); P, w, h = px(im); P[..., :3] = np.clip(P[..., :3] * g, 0, 1); im.pixels.foreach_set(P.ravel()); im.pack()
ca = me.color_attributes.get("ao")
if ca:                                                      # тень под подбородком — только прямо под челюстью, шея и грудь без затемнения
    z = np.array([v.co.z for v in me.vertices]); eyes = [v for p in me.polygons if p.material_index <= 2 for v in p.vertices]; ze = z[np.unique(eyes)].mean(); k = np.clip((z - (ze - 0.165)) / 0.03, 0, 1)
    for i, d in enumerate(ca.data): c = 1 - (1 - d.color[0]) * k[i]; d.color = (c, c, c, 1)
bpy.ops.wm.save_as_mainfile(filepath=a[1])
