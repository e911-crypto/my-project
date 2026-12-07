"""Без лишнего блика у края век: кожа в полосе ±EZ px вокруг контура заказчика (кромка и кончики век, почти ребром к камере) отражала
серый фон — на фото там тень. Атрибут «eyezone» (1 у контура → 0 на EZ+EW px), блик кожи × (1 − eyezone). python lid_spec.py -- in out"""
import bpy, sys, os, json, numpy as np
from PIL import Image
from matplotlib.path import Path
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
PW, PH = Image.open(S + "nw/photo.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); CJ = json.load(open(S + "reom/eye_contour.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn)
Xc = np.array(json.load(open(S + "reom/cam_fixed.json"))["Xc"])
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data
C = np.array([v.co[:] for v in me.vertices]); P = np.c_[PW / 2 + ((C - Xc) @ rgt) * s, PH / 2 + ((C - Xc) @ dn) * s]
ez = np.zeros(len(C))
for v in CJ.values():
    pl = np.r_[np.array(v["up"]), np.array(v["lo"])[::-1]]; box = (np.abs(P - pl.mean(0)) < np.ptp(pl, 0) / 2 + 20).all(1); idx = np.where(box & (C[:, 2] > 1.6))[0]
    A0 = pl; B0 = np.roll(pl, -1, 0); dd = B0 - A0; d = np.array([np.min(np.linalg.norm(A0 + dd * np.clip(((q - A0) * dd).sum(1) / (dd * dd).sum(1).clip(1e-12), 0, 1)[:, None] - q, axis=1)) for q in P[idx]])
    ins = Path(pl).contains_points(P[idx]); d[ins] = 0; ez[idx] = np.maximum(ez[idx], np.clip(1 - (d - E("EZ", 2.0)) / E("EW", 4.0), 0, 1))
at = me.attributes.get("eyezone") or me.attributes.new("eyezone", 'FLOAT', 'POINT'); at.data.foreach_set("value", ez.astype(np.float32))
m = bpy.data.materials["ny_face"]; nt = m.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]; sp = b.inputs["Specular IOR Level"]
if not sp.is_linked:
    v0 = sp.default_value; an = nt.nodes.new("ShaderNodeAttribute"); an.attribute_name = "eyezone"
    sb = nt.nodes.new("ShaderNodeMath"); sb.operation = 'SUBTRACT'; sb.inputs[0].default_value = 1.0; nt.links.new(an.outputs["Fac"], sb.inputs[1])
    mu = nt.nodes.new("ShaderNodeMath"); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = v0; nt.links.new(sb.outputs[0], mu.inputs[0]); nt.links.new(mu.outputs[0], sp)
print("блик у края век убран: вершин в полосе %d (полностью %d)" % (int((ez > 0).sum()), int((ez > 0.99).sum()))); bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
