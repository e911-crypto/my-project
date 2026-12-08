"""Подготовка проекций текстуры со снимков ref11: для каждого снимка — RGBA (цвет × выравнивание к анфасу, альфа = кожа без волос/фона/
одежды, отступ от краёв) и карта глубины модели в позе снимка (перспектива DCAM, центр HC — как в sil11). Пишет reom/mv/<имя>.png,
reom/mv/<имя>_d.npy и reom/mv/meta.json. python mv_prep.py -- model.blend   env: POSES, REFS"""
import bpy, sys, os, json, numpy as np
from mathutils import Vector, Matrix
from PIL import Image
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d)); rng = np.random.default_rng(1)
PW, PH = Image.open(S + "nw/photo.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); a1, a2 = A_[:3, 0], A_[:3, 1]
rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); up = -dn; fwd = np.cross(up, rgt); fwd /= np.linalg.norm(fwd)
DS = 4; DCAM = E("DCAM", 2.0)
poses = json.load(open(S + os.environ.get("POSES", "reom/poses11_fit.json")))
EXCL = "g1697 g1711 g1719 g1732 g1733".split(); refs = os.environ.get("REFS", " ".join(k for k in sorted(poses) if k not in EXCL)).split()
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; sub = bo.modifiers["sub"]; sub.levels = sub.render_levels
bo.modifiers["photo_uv"].show_viewport = False; dg = bpy.context.evaluated_depsgraph_get(); em = bo.evaluated_get(dg).to_mesh()
mats = [m.name.split(".")[0] if m else "" for m in bo.data.materials]; V = np.array([v.co[:] for v in em.vertices]); T = []
for p in em.polygons:
    vs = p.vertices[:]
    for k in range(1, len(vs) - 1): T.append((vs[0], vs[k], vs[k + 1]))
T = np.array(T); P0, P1, P2 = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; cen = (P0 + P1 + P2) / 3; ok = cen[:, 2] > 1.40; P0, P1, P2 = P0[ok], P1[ok], P2[ok]
ar = 0.5 * np.linalg.norm(np.cross(P1 - P0, P2 - P0), axis=1); n = 3000000; ti = rng.choice(len(ar), n, p=ar / ar.sum()); r1 = np.sqrt(rng.random(n)); r2_ = rng.random(n)
Q = (1 - r1)[:, None] * P0[ti] + (r1 * (1 - r2_))[:, None] * P1[ti] + (r1 * r2_)[:, None] * P2[ti]
HC = np.load(S + os.environ["HCF"])["HC"] if os.environ.get("HCF") else Q[Q[:, 2] > 1.55].mean(0); print("HC", np.round(HC, 4))   # центр — тот же, что при подборе поз
def cam(yaw, pitch):
    Ry = Matrix.Rotation(np.radians(yaw), 3, Vector(up.tolist())); r2 = np.array(Ry @ Vector(rgt.tolist())); f2 = np.array(Ry @ Vector(fwd.tolist()))
    Rp = Matrix.Rotation(np.radians(pitch), 3, Vector(r2.tolist())); f2 = np.array(Rp @ Vector(f2.tolist())); u2 = np.array(Rp @ Vector(up.tolist())); return r2, u2, np.cross(u2, r2)
# цвет кожи анфаса (эталон) — сегментатор по фото анфас
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(base_options=mpt.BaseOptions(model_asset_path=S + "dl/selfie_mc.tflite"), output_confidence_masks=True))
def skin_of(img):
    r = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(img))); c = np.stack([np.squeeze(m.numpy_view()) for m in r.confidence_masks], 0)
    return c[3] > 0.6, (c[2] + c[3]) > 0.6
fimg = np.asarray(Image.open(S + "nw/photo.jpg").convert("RGB")); fF, _ = skin_of(fimg); fF = ndi.binary_erosion(fF, iterations=6)
ref_col = np.median(fimg[fF].astype(float), 0); print("кожа анфаса (медиана)", np.round(ref_col, 1))
meta = dict(HC=HC.tolist(), DCAM=DCAM, DS=DS, refs={})
for nm in refs:
    pz = poses[nm]; img = np.asarray(Image.open(S + "ref11/%s.jpg" % nm).convert("RGB")); H, W = img.shape[:2]; h2, w2 = H // DS, W // DS
    z = np.load(S + "reom/seg11_%s.npz" % nm); F, skin = skin_of(img)
    sk = skin & z["head"] & ~ndi.binary_dilation(z["hair"], iterations=6) & ~ndi.binary_dilation(z["cloth"], iterations=10)
    sk = ndi.binary_erosion(sk, iterations=int(E("ERO", 10))); sk[:12] = sk[-12:] = False; sk[:, :12] = sk[:, -12:] = False
    al = ndi.gaussian_filter(sk.astype(float), 3.0)                                                      # мягкий край маски
    Fc = ndi.binary_erosion(F & sk, iterations=10); med = np.median(img[Fc].astype(float), 0) if Fc.sum() > 2000 else np.median(img[sk].astype(float), 0)
    gain = np.clip(ref_col / np.maximum(med, 1), 0.8, 1.25)
    col = np.clip(img.astype(float) * gain, 0, 255)
    Image.fromarray(np.dstack([col, al * 255]).astype(np.uint8), "RGBA").save(S + "reom/mv/%s.png" % nm)
    # глубина модели в позе снимка (сетка DS)
    r2, u2, f2 = cam(pz["yaw"], pz["pitch"]); Pc = Q - HC; dep = Pc @ f2; fac = DCAM / (DCAM + dep); X = (Pc @ r2) * fac + HC @ r2; Y = -((Pc @ u2) * fac + HC @ u2)
    c, s_ = np.cos(pz["phi"]), np.sin(pz["phi"]); u = pz["k"] * (c * X - s_ * Y) + pz["tx"]; v = pz["k"] * (s_ * X + c * Y) + pz["ty"]
    ui = np.floor(u).astype(int); vi = np.floor(v).astype(int); okp = (ui >= 0) & (ui < w2) & (vi >= 0) & (vi < h2)
    D = np.full(h2 * w2, np.inf); np.minimum.at(D, vi[okp] * w2 + ui[okp], dep[okp]); D = D.reshape(h2, w2)
    fin = np.isfinite(D); D = np.where(fin, D, ndi.minimum_filter(np.where(fin, D, 1e9), 3)); D[D > 1e8] = 1e3
    np.save(S + "reom/mv/%s_d.npy" % nm, D.astype(np.float32))
    meta["refs"][nm] = dict(pose=pz, W=W, H=H, w2=w2, h2=h2, gain=gain.tolist(), r2=r2.tolist(), u2=u2.tolist(), f2=f2.tolist())
    print("%s: кожи %.0f%% кадра, выравнивание цвета %s" % (nm, 100 * sk.mean(), np.round(gain, 3)), flush=True)
json.dump(meta, open(S + "reom/mv/meta.json", "w"), indent=1)
