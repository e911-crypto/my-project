"""Ровный тон кожи тела: у торса/рук/ног остаётся только мелкая деталь исходной текстуры (отношение к размытой копии),
крупные пятна и «трусики» исходного набора убираются; общий цвет — по коже шеи на текстуре головы (стык без шва).
python uniform_skin.py -- src dst  (env SIG — радиус размытия пикс, KEEP — доля крупных перепадов, DET — сила детали)"""
import bpy, sys, os, numpy as np
from scipy import ndimage as ndi
a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d)); S = "/tmp/claude-0/s/704453742176/scratchpad/"
R = "/home/user/ext/CharMorph-db/characters/reom/textures/4K/"
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data
def tex(mi): return next(n for n in me.materials[mi].node_tree.nodes if n.type == "TEX_IMAGE" and n.image and n.label != "detail" and "ChannelPack" not in n.image.name)
# цвет кожи шеи на текстуре головы
fimg = tex(3).image; w, h = fimg.size; F = np.array(fimg.pixels[:], np.float32).reshape(h, w, 4)[..., :3]
uv = np.array([d.uv[:] for d in me.uv_layers["UVMap"].data]); li = np.array([l.vertex_index for l in me.loops]); co = np.array([v.co[:] for v in me.vertices])
pm = np.repeat([p.material_index for p in me.polygons], [p.loop_total for p in me.polygons]); zf = co[li[pm == 3], 2]; zlow = np.percentile(zf, 8)
sel = (pm == 3) & (co[li, 2] < zlow); U = uv[sel]; C = np.median(F[(U[:, 1] * (h - 1)).astype(int), (U[:, 0] * (w - 1)).astype(int)], 0)
print("цвет кожи шеи (лин.): %s" % np.round(C, 3))
for mi, part in ((4, "Torso"), (5, "Arms"), (6, "Legs")):
    from PIL import Image
    base = np.asarray(Image.open(R + "LightSkin_%s_BaseColor.jpg" % part).convert("RGB")).astype(np.float32) / 255; base = base ** 2.2
    valid = (base.mean(-1) > 0.02).astype(np.float32); vb = ndi.gaussian_filter(valid, E("SIG", 24)); blur = np.stack([ndi.gaussian_filter(base[..., k] * valid, E("SIG", 24)) for k in range(3)], -1) / np.maximum(vb, 1e-3)[..., None];      # без затемнения у краёв островов развёртки hp = base / np.maximum(blur, 1e-3)
    hp = base / np.maximum(blur, 1e-3); hp = np.clip(hp, E("HLO", 0.92), E("HHI", 1.12)); hp = 1 + (hp - 1) * E("DET", 1.0); m_ = blur.reshape(-1, 3).mean(0); low = (blur / m_) ** E("KEEP", 0.15)
    out = np.clip(C * low * hp, 0, 1); hh, ww = out.shape[:2]
    fn = S + "reom/%s_albedo_uni.png" % part.lower(); Image.fromarray((out * 255).astype(np.uint8)).save(fn); tex(mi).image = bpy.data.images.load(fn)
    print("%s: ровный тон, деталь сохранена" % part)
bpy.ops.wm.save_as_mainfile(filepath=a[1])
