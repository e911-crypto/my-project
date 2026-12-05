"""Телосложение и пропорции: морфы тела (ниже шеи), уменьшение тела относительно головы, замеры в сантиметрах.
MORPHS='{...}' KBODY=0.90 python reom_body.py -- src.blend dst.blend"""
import bpy, sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]; M = json.loads(os.environ.get("MORPHS", "{}")); K = float(os.environ.get("KBODY", 0.90))
bpy.ops.wm.open_mainfile(filepath=a[0])
o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices]); n = len(co)
def sm(x, a_, b_): t = np.clip((x - a_) / (b_ - a_), 0, 1); return t * t * (3 - 2 * t)
wz = 1 - sm(co[:, 2], 1.47, 1.55)                           # морфы тела не трогают подогнанную голову
if os.environ.get("DELTA_ONLY"):                             # поправка телосложения на уже уменьшенном теле: добавляется только разница весов морфов
    s = K + (1 - K) * sm(co[:, 2], 1.48, 1.56)
    for nm, k in M.items(): co += RL.delta(nm, n) * k * (wz * s)[:, None]
else:
    for nm, k in M.items(): co += RL.delta(nm, n) * k * wz[:, None]
    piv = np.array([0.0, 0.03, 1.535]); s = K + (1 - K) * sm(co[:, 2], 1.48, 1.56); co = piv + (co - piv) * s[:, None]
for v, c in zip(me.vertices, co): v.co = c
# ---- замеры
dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).to_mesh(); E = np.array([v.co[:] for v in ev.vertices])
em = np.zeros(len(E), int) - 1
for p in ev.polygons:
    for vi in p.vertices: em[vi] = p.material_index
def hull_perim(P):
    P = P[np.lexsort((P[:, 1], P[:, 0]))]
    def half(pts):
        h = []
        for p in pts:
            while len(h) >= 2 and ((h[-1] - h[-2])[0] * (p - h[-2])[1] - (h[-1] - h[-2])[1] * (p - h[-2])[0]) <= 0: h.pop()
            h.append(p)
        return h
    H = half(P)[:-1] + half(P[::-1])[:-1]; H = np.array(H); return float(np.linalg.norm(H - np.roll(H, 1, 0), axis=1).sum())
J = RL.joints(co); ground = E[:, 2].min(); top = E[em == 3][:, 2].max(); stat = top - ground
tors = E[(em == 4) | (em == 6)]
def girth(z, d=0.006): b = tors[np.abs(tors[:, 2] - z) < d]; return hull_perim(b[:, :2]) if len(b) > 8 else 0.0
hipz = J["thigh.L_head"][2]; chest0 = J["spine.003_tail"][2]
zr = lambda f: ground + f * stat
zs = np.arange(zr(0.44), zr(0.80), 0.005)
gb = max((girth(z), z) for z in zs if z > zr(0.66) and z < zr(0.78)); gw = min((girth(z), z) for z in zs if z > zr(0.58) and z < zr(0.68) and girth(z) > 0); gh = max((girth(z), z) for z in zs if z > zr(0.46) and z < zr(0.56))
legs = E[(em == 6) & (E[:, 0] > 0)]; arms = E[(em == 5) & (E[:, 0] > 0)]
th = max(hull_perim(legs[np.abs(legs[:, 2] - z) < 0.006][:, :2]) for z in np.arange(zr(0.40), zr(0.46), 0.005))
res = {"рост, см": stat * 100, "грудь, см": gb[0] * 100, "талия, см": gw[0] * 100, "бёдра, см": gh[0] * 100, "бедро (нога), см": th * 100,
       "плечи (суставы), см": abs(J["upper_arm.L_head"][0] - J["upper_arm.R_head"][0]) * 100}
lev = {"глаза": 1.71, "плечи": J["upper_arm.L_head"][2], "таз (суставы)": hipz, "колени": J["shin.L_tail"][2] if False else J["thigh.L_tail"][2], "лодыжки": J["shin.L_tail"][2]}
print("замеры: " + "; ".join("%s %.1f" % kv for kv in res.items()))
print("уровни от макушки в долях роста: " + "; ".join("%s %.3f" % (k, (top - v) / stat) for k, v in lev.items()))
print("лицо лоб–подбородок на модели не меняется; рост / (182,8 мм) = %.2f" % (stat / 0.1828))
json.dump({"ground": float(ground), "top": float(top), "K": K, "morphs": M}, open(os.path.splitext(a[1])[0] + "_body.json", "w"))
bpy.ops.wm.save_as_mainfile(filepath=a[1])
