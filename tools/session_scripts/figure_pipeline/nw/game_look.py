"""Вид лица и кожи в игре — как на утверждённых рендерах.
В рендере лицо — фото «собственным светом» (без затенения), кожа головы и шеи на 35 % светится сама. В игре поверх всего работает
тональная кривая AgX (экспозиция 0,72): она приглушает и обесцвечивает яркие тона. Кривая измерена в самом движке (calib/lut.npy:
таблица «цвет текстуры -> цвет на экране»), здесь цвета текстур пересчитываются обратной таблицей так, чтобы на экране получился
цвет фото, умноженный на SCALE (игровая шкала яркости ниже: белое на экране = 183 из 255)."""
import numpy as np, os, cv2
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
SCALE = float(os.environ.get("LOOK_SCALE", 0.76))
EM_GAIN = float(os.environ.get("LOOK_EMGAIN", 2.0))              # в игре тени темнее, чем в студийном свете рендера: доля свечения кожи головы и шеи 0,35 -> 0,7
_INV = None
def _inv():
    global _INV
    if _INV is not None: return _INV
    from scipy.interpolate import RegularGridInterpolator
    from scipy.spatial import cKDTree
    F = np.load(S + "calib/lut.npy"); N = F.shape[0]; ax = np.linspace(0, 255, N)            # F[b, g, r] -> экран (r, g, b)
    fwd = RegularGridInterpolator((ax, ax, ax), F)
    M = 72; g = np.linspace(0, 255, M); B, G, R = np.meshgrid(g, g, g, indexing="ij"); inp = np.stack([B, G, R], -1).reshape(-1, 3); out = fwd(inp)
    tree = cKDTree(out); K = 48; q = np.linspace(0, 255, K); QR, QG, QB = np.meshgrid(q, q, q, indexing="ij"); tgt = np.stack([QR, QG, QB], -1).reshape(-1, 3)
    d, ix = tree.query(tgt, k=6); w = 1.0 / (d + 0.35) ** 2; w /= w.sum(1, keepdims=True)
    res = (inp[ix] * w[..., None]).sum(1)[:, ::-1]                                           # вход (r, g, b)
    for _ in range(3):                                                                       # уточнение: шаг по ошибке на экране
        err = tgt - fwd(np.clip(res[:, ::-1], 0, 255)); res = np.clip(res + err * 1.2, 0, 255)
    err = np.linalg.norm(tgt - fwd(res[:, ::-1]), axis=1)
    _INV = (RegularGridInterpolator((q, q, q), res.reshape(K, K, K, 3)), RegularGridInterpolator((q, q, q), err.reshape(K, K, K)), fwd); return _INV
def comp(rgb, scale=None):
    """rgb: (..., 3) 0..255, цвет фото -> цвет текстуры для игры"""
    inv, _, _ = _inv(); a = np.clip(np.asarray(rgb, float) * (SCALE if scale is None else scale), 0, 255); return inv(a.reshape(-1, 3)).reshape(a.shape)
def comp_err(rgb, scale=None):
    _, e, _ = _inv(); a = np.clip(np.asarray(rgb, float) * (SCALE if scale is None else scale), 0, 255); return e(a.reshape(-1, 3)).reshape(a.shape[:-1])
def lin(c): c = np.asarray(c, float) / 255; return np.where(c < 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def srgb(l): l = np.clip(np.asarray(l, float), 0, 1); return 255 * np.where(l < 0.0031308, l * 12.92, 1.055 * l ** (1 / 2.4) - 0.055)

def apply(bpy, tx):
    """Заготовка игры (материалы figure_*) -> текстуры и цвета с поправкой. tx — папка с figure_body.jpg и figure_face.png этой заготовки."""
    def load(path): im = bpy.data.images.load(path); im.pack(); return im
    def tex_node(m): return [n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeTexImage"][0]
    def im_arr(im):
        w, h = im.size; a = np.array(im.pixels[:], np.float32).reshape(h, w, -1)[::-1]; return np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8)   # RGBA, сверху вниз
    M = bpy.data.materials
    # лицо
    f = cv2.imread(tx + "figure_face.png", cv2.IMREAD_UNCHANGED); f[..., :3] = np.clip(comp(f[..., 2::-1].astype(float)) + 0.5, 0, 255).astype(np.uint8)[..., ::-1]
    cv2.imwrite(tx + "figure_face_g.png", f); tex_node(M["figure_face"]).image = load(tx + "figure_face_g.png")
    # глаза, накладки век
    done = {}
    for mn in ("figure_eye_l", "figure_eye_r", "figure_decal"):
        n = tex_node(M[mn]); im = n.image
        if im.name not in done:
            a = im_arr(im); a[..., :3] = np.clip(comp(a[..., :3].astype(float)) + 0.5, 0, 255).astype(np.uint8); p = tx + mn + "_g.png"
            cv2.imwrite(p, a[..., [2, 1, 0, 3]] if a.shape[2] == 4 else a[..., ::-1]); done[im.name] = load(p)
        n.image = done[im.name]
    # ресницы, зубы, полость рта — постоянные цвета
    for mn in ("figure_lash", "figure_tooth", "figure_mouth"):
        b = M[mn].node_tree.nodes["Principled BSDF"].inputs["Base Color"]; c = srgb(np.array(b.default_value[:3])); b.default_value = (*lin(comp(c)), 1)
    # кожа тела: цвет с поправкой; на голове и шее 35 % — собственное свечение (как в рендере)
    body = cv2.imread(tx + "figure_body.jpg")[..., ::-1].astype(float); H = body.shape[0]
    skin0 = srgb(lin(np.array(__import__("json").load(open(S + "nw/head2.json"))["skinE"])))
    mask = (np.linalg.norm(body - skin0[None, None], axis=2) < 16)
    em = cv2.resize(cv2.imread(S + "nw/game_tex/figure_body_em.png", 0), (H, H), interpolation=cv2.INTER_LINEAR).astype(float) / 255; em = np.clip(em * EM_GAIN, 0, 1)
    cs = lin(comp(skin0)); alb = body.copy(); alb[mask] = srgb(cs[None] * (1 - em[mask])[:, None]); emi = np.zeros_like(body); emi[mask] = srgb(cs[None] * em[mask][:, None])
    cv2.imwrite(tx + "figure_skin_g.jpg", np.clip(alb + 0.5, 0, 255).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 93])
    e2 = cv2.resize(np.clip(emi + 0.5, 0, 255).astype(np.uint8), (1024, 1024), interpolation=cv2.INTER_AREA); cv2.imwrite(tx + "figure_skin_e.jpg", e2[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
    ms = M["figure_skin"]; nt = ms.node_tree; tex_node(ms).image = load(tx + "figure_skin_g.jpg"); pb = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = load(tx + "figure_skin_e.jpg"); nt.links.new(t.outputs["Color"], pb.inputs["Emission Color"]); pb.inputs["Emission Strength"].default_value = 1.0
    print("game look: scale %.2f, skin %s -> texture %s, skin texels %.1f%%, glow texels %.1f%%" % (SCALE, skin0.round(0), srgb(cs).round(0), 100 * mask.mean(), 100 * (mask & (em > 0.1)).mean()))

if __name__ == "__main__":
    f = cv2.imread(S + "nw/game_tex/figure_face.png", cv2.IMREAD_UNCHANGED); m = f[..., 3] > 128; c = f[..., 2::-1][m][::37].astype(float)
    for s in (0.70, 0.74, 0.78, 0.82, 0.86):
        e = comp_err(c, s); print("scale %.2f: screen error mean %.1f, p95 %.1f, max %.1f, share>4: %.1f%%" % (s, e.mean(), np.percentile(e, 95), e.max(), 100 * (e > 4).mean()))
    sk = np.array([230.1, 177.45, 152.1]); print("skin", sk, "-> tex", comp(sk).round(0), "check screen", _inv()[2](comp(sk)[::-1]).round(0), "target", (sk * SCALE).round(0))
