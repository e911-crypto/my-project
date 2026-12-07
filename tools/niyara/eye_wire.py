"""Диагностика: сетка кожи век (без подразделения и с подразделением) в кадре фото возле разреза, контур заказчика, силуэт яблока.
python eye_wire.py -- in.blend out_prefix  → out_prefix_R.png / _L.png"""
import bpy, bmesh, sys, json, numpy as np
from PIL import Image, ImageDraw
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]
PW, PH = Image.open(S + "nw/photo_clean.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); CJ = json.load(open(S + "reom/eye_contour.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data
C = np.array([v.co[:] for v in me.vertices]); Hh = C[C[:, 2] > 1.55]; UVh = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UVh[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UVh[:, 1].mean() - PH / 2) / s) * dn
def proj(P): return np.c_[PW / 2 + ((P - Xc) @ rgt) * s, PH / 2 + ((P - Xc) @ dn) * s]
eyem = {i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil")}
scl = {i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] == "ny_sclera"}
sclv = np.zeros(len(C), bool)
for p in me.polygons:
    if p.material_index in scl: sclv[list(p.vertices)] = True
dg = bpy.context.evaluated_depsgraph_get(); ev = bo.evaluated_get(dg); m2 = ev.to_mesh(); C2 = np.array([v.co[:] for v in m2.vertices])
E2 = np.array([e.vertices[:] for e in m2.edges]); E1 = np.array([e.vertices[:] for e in me.edges])
ph = Image.open(S + "nw/photo_clean.jpg").convert("RGB"); Z = 14
for key, v in CJ.items():
    sg = int(key); U = np.array(v["up"]); Lw = np.array(v["lo"]); poly = np.r_[U, Lw[::-1]]
    Sc = C[sclv & (sg * C[:, 0] > 0)]; Am = np.c_[2 * Sc, np.ones(len(Sc))]; x, *_ = np.linalg.lstsq(Am, (Sc ** 2).sum(1), rcond=None); c = x[:3]; R = np.sqrt(x[3] + c @ c)
    cc = proj(c[None])[0]; Rp = R * s
    x0, y0 = (poly.min(0) - 10).astype(int); x1, y1 = (poly.max(0) + 10).astype(int)
    im = ph.crop((x0, y0, x1, y1)).resize(((x1 - x0) * Z, (y1 - y0) * Z), Image.LANCZOS); im = Image.blend(im, Image.new("RGB", im.size, (0, 0, 0)), 0.45); d = ImageDraw.Draw(im)
    T = lambda P: [((p[0] - x0) * Z, (p[1] - y0) * Z) for p in P]
    for Cx, Ex, col, w in ((C2, E2, (90, 160, 255), 1), (C, E1, (255, 220, 0), 2)):
        P = proj(Cx); sel = (sg * Cx[:, 0] > 0) & (Cx[:, 2] > 1.6)
        for i, j in Ex:
            if not (sel[i] and sel[j]): continue
            p, q = P[i], P[j]
            if min(p[0], q[0]) < x0 or max(p[0], q[0]) > x1 or min(p[1], q[1]) < y0 or max(p[1], q[1]) > y1: continue
            d.line(T([p, q]), fill=col, width=w)
    d.line(T(np.r_[poly, poly[:1]]), fill=(255, 40, 40), width=2)
    th = np.linspace(0, 2 * np.pi, 200); d.line(T(np.c_[cc[0] + Rp * np.cos(th), cc[1] + Rp * np.sin(th)]), fill=(60, 255, 60), width=2)
    im.save(S + a[1] + ("_R.png" if sg < 0 else "_L.png")); print(key, "яблоко в кадре: центр", cc.round(1), "R px %.1f" % Rp, "контур x", poly[:, 0].min().round(1), poly[:, 0].max().round(1))
