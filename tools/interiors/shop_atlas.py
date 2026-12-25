"""Атлас картинок торгового оборудования: упаковка товара (марки придуманы), ценники, клавиши, наклейки. Рисуется в тройном размере."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
F_ = {"black": "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf", "blacki": "/usr/share/fonts/opentype/inter/Inter-BlackItalic.otf", "bold": "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", "reg": "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", "serif": "/usr/share/fonts/truetype/crosextra/Caladea-BoldItalic.ttf", "mono": "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", "dv": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "car": "/usr/share/fonts/truetype/crosextra/Carlito-Bold.ttf"}
SS = 3
def font(k, s): return ImageFont.truetype(F_[k], int(s))
def rgb(c): return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) if isinstance(c, str) else tuple(int(v) for v in c)
def mix(a, b, t): a, b = rgb(a), rgb(b); return tuple(int(x + (y - x) * t) for x, y in zip(a, b))
def fit(k, text, w, h): s = 200; b = font(k, s).getbbox(text or "0"); return max(6, int(min(w / max(b[2] - b[0], 1), h / max(b[3] - b[1], 1)) * s))
def grad(w, h, a, b, c=None, ang=90):
    y, x = np.mgrid[0:h, 0:w]; t = (y / max(h - 1, 1)) if ang == 90 else (x / max(w - 1, 1)) if ang == 0 else (x / w + y / h) / 2; a, b = np.array(rgb(a), float), np.array(rgb(b), float)
    if c: c = np.array(rgb(c), float); t = t[..., None]; im = np.where(t < 0.5, a + (b - a) * t * 2, b + (c - b) * (t * 2 - 1))
    else: im = a + (b - a) * t[..., None]
    return Image.fromarray(im.astype("u1"))
def text(im, xy, s, k, size, fill, stroke=0, sf=None, rotd=0, shadow=None, anchor="mm", spacing=0):
    f = font(k, size); L = Image.new("RGBA", im.size); d = ImageDraw.Draw(L)
    if shadow: d.text((xy[0] + shadow[0], xy[1] + shadow[1]), s, font=f, fill=(*rgb(shadow[2]), 190), anchor=anchor, stroke_width=stroke, stroke_fill=(*rgb(shadow[2]), 190), align="center")
    d.text(xy, s, font=f, fill=(*rgb(fill), 255), anchor=anchor, stroke_width=stroke, stroke_fill=(*rgb(sf or fill), 255), align="center")
    if rotd: L = L.rotate(rotd, Image.BICUBIC, center=xy)
    im.paste(L, (0, 0), L)
def blob(w, h, rng, amp=0.08, k=3):
    """Неровный овал: маска и поле расстояния."""
    y, x = np.mgrid[0:h, 0:w]; u, v = (x - w / 2) / (w / 2), (y - h / 2) / (h / 2); a = np.arctan2(v, u); r = np.hypot(u, v); R = 0.90 + sum(amp / (i + 1) * np.sin((i + 2) * a + rng.uniform(0, 6.3)) for i in range(k)); return r / R, u, v
def chip(w, rng, base=(236, 176, 66)):
    h = int(w * rng.uniform(0.66, 0.86)); r, u, v = blob(w, h, rng); s = 0.74 + 0.40 * np.cos(u * 2.6 + rng.uniform(-1.2, 1.2)) * (0.6 + 0.4 * v) - 0.14 * v + 0.05 * np.sin(u * 9 + v * 5 + rng.uniform(0, 6)); s = np.clip(s, 0.45, 1.18); n = np.asarray(Image.fromarray((rng.random((h // 6 + 2, w // 6 + 2)) * 255).astype("u1")).resize((w, h), 3), float) / 255 - 0.5; s = s + n * 0.10
    c = np.array(base, float) * s[..., None]; e = np.clip((r - 0.80) / 0.2, 0, 1)[..., None]; c = c * (1 - 0.42 * e) + np.array([150, 78, 20.0]) * 0.42 * e; sp = rng.random((h, w)) > 0.9994; sp = np.asarray(Image.fromarray((sp * 255).astype("u1")).filter(ImageFilter.MaxFilter(5)), float)[..., None] / 255; c = c * (1 - 0.30 * sp); al = np.clip((1 - r) * w / 4, 0, 1) * 255
    return Image.fromarray(np.dstack([np.clip(c, 0, 255), al]).astype("u1"), "RGBA")
def nut(w, rng, base=(196, 122, 58)):
    h = int(w * 0.62); r, u, v = blob(w, h, rng, 0.03); s = 1.12 - 0.55 * r ** 2 - 0.25 * v + 0.05 * np.sin(u * 14); c = np.array(base, float) * s[..., None]; return Image.fromarray(np.dstack([np.clip(c, 0, 255), np.clip((1 - r) * w / 4, 0, 1) * 255]).astype("u1"), "RGBA")
def drop(im, it, x, y, a=0, sh=8):
    it = it.rotate(a, Image.BICUBIC, expand=True); s = Image.new("RGBA", it.size, (30, 12, 0, 0)); s.putalpha(it.getchannel("A").point(lambda q: int(q * 0.5))); s = s.filter(ImageFilter.GaussianBlur(sh)); p = (int(x - it.width / 2), int(y - it.height / 2)); im.paste(s, (p[0] + sh // 2, p[1] + sh), s); im.paste(it, p, it)
def rays(im, cx, cy, c, n=18, a=46):
    L = Image.new("RGBA", im.size); d = ImageDraw.Draw(L); R = sum(im.size)
    for i in range(n): t = 2 * math.pi * i / n; d.polygon([(cx, cy), (cx + R * math.cos(t), cy + R * math.sin(t)), (cx + R * math.cos(t + math.pi / n), cy + R * math.sin(t + math.pi / n))], fill=(*rgb(c), a))
    im.paste(L, (0, 0), L)
def seam(im, h, c="#ffffff"):
    L = Image.new("RGBA", im.size); d = ImageDraw.Draw(L)
    for y0 in (0, im.height - h):
        d.rectangle((0, y0, im.width, y0 + h), fill=(*rgb(c), 70)); [d.line((0, y0 + i, im.width, y0 + i), fill=(0, 0, 0, 60), width=2) for i in range(4, h, 9)]
    im.paste(L, (0, 0), L)

def pack_chips(w, h, brand, flavor, c1, c2, acc, item, seed, tcol="#ffffff", k="blacki", pic="chip", sub="картофельные чипсы", wt="90 г"):
    rng = np.random.default_rng(seed); W, H = w * SS, h * SS; im = grad(W, H, c1, c2); rays(im, W / 2, H * 0.62, acc, 20, 38); d = ImageDraw.Draw(im); L = Image.new("RGBA", (W, H)); q = ImageDraw.Draw(L)
    q.polygon([(0, H * 0.14), (W, H * 0.08), (W, H * 0.40), (0, H * 0.46)], fill=(*rgb(mix(c1, "#000000", 0.25)), 235)); q.line([(0, H * 0.14), (W, H * 0.08)], fill=(*rgb(acc), 255), width=W // 45); q.line([(0, H * 0.46), (W, H * 0.40)], fill=(*rgb(acc), 255), width=W // 45); im.paste(L, (0, 0), L)
    text(im, (W * 0.5, H * 0.27), brand, k, fit(k, brand, W * 0.86, H * 0.17), tcol, W // 60, mix(c1, "#000000", 0.55), 4, (W // 70, W // 60, "#000000")); text(im, (W * 0.5, H * 0.385), sub, "car", fit("car", sub, W * 0.62, H * 0.04), acc, 0, None, 4)
    n = {"chip": 9, "nut": 26, "crouton": 20, "ring": 10}[pic]
    for i in range(n):
        x = W * rng.uniform(0.17, 0.83); y = H * (0.62 + 0.21 * (i / n) + rng.uniform(-0.05, 0.05))
        if pic == "chip": it = chip(int(W * rng.uniform(0.34, 0.46)), rng, item)
        elif pic == "nut": it = nut(int(W * rng.uniform(0.17, 0.22)), rng, item)
        elif pic == "crouton": s = int(W * rng.uniform(0.15, 0.2)); a = grad(s, int(s * 0.62), item, mix(item, "#401800", 0.45)).convert("RGBA"); ImageDraw.Draw(a).rectangle((0, 0, s, s // 7), fill=(*mix(item, "#ffffff", 0.35), 255)); it = a
        else: s = int(W * 0.26); it = Image.new("RGBA", (s, s)); e = ImageDraw.Draw(it); e.ellipse((4, 4, s - 4, s - 4), outline=(*mix(item, "#3a1600", 0.35), 255), width=s // 5); e.ellipse((10, 8, s - 12, s - 12), outline=(*rgb(item), 255), width=s // 7)
        drop(im, it, x, y, rng.uniform(-60, 60), W // 60)
    d = ImageDraw.Draw(im); d.rounded_rectangle((W * 0.08, H * 0.845, W * 0.92, H * 0.915), H * 0.03, fill=rgb(acc)); text(im, (W * 0.5, H * 0.88), flavor, "bold", fit("bold", flavor, W * 0.74, H * 0.038), mix(c1, "#000000", 0.6)); text(im, (W * 0.86, H * 0.94), wt, "bold", H * 0.022, "#ffffff"); seam(im, int(H * 0.058)); return im.resize((w, h), Image.LANCZOS)
def pack_bar(w, h, brand, flavor, c1, c2, acc, seed, tcol="#ffffff", k="black", pic=None):
    """Маленький высокий пакет/батончик: надпись вдоль."""
    rng = np.random.default_rng(seed); W, H = h * SS, w * SS; im = grad(W, H, c1, c2, c1); L = Image.new("RGBA", (W, H)); q = ImageDraw.Draw(L)
    q.polygon([(W * 0.62, 0), (W, 0), (W, H), (W * 0.50, H)], fill=(*rgb(acc), 235)); q.polygon([(W * 0.59, 0), (W * 0.605, 0), (W * 0.485, H), (W * 0.47, H)], fill=(255, 255, 255, 220)); im.paste(L, (0, 0), L)
    for i in range(7): it = nut(int(H * 0.42), rng, pic or (110, 58, 26)); drop(im, it, W * rng.uniform(0.68, 0.92), H * rng.uniform(0.2, 0.8), rng.uniform(0, 180), 6)
    text(im, (W * 0.30, H * 0.44), brand, k, fit(k, brand, W * 0.44, H * 0.42), tcol, H // 34, mix(c1, "#000000", 0.6), 3, (5, 6, "#000000")); text(im, (W * 0.27, H * 0.80), flavor, "bold", fit("bold", flavor, W * 0.36, H * 0.11), acc if sum(rgb(acc)) > 330 else "#ffffff"); seam(im.rotate(0), 1)
    im = im.transpose(Image.ROTATE_90); seam(im, int(im.height * 0.05)); return im.resize((w, h), Image.LANCZOS)
def label_wrap(w, h, brand, sub, c1, c2, acc, seed, tcol="#ffffff", k="blacki", kind=None):
    """Этикетка бутылки/банки вкруговую: лицо повторяется дважды, между ними состав и штрихкод."""
    rng = np.random.default_rng(seed); W, H = w * SS, h * SS; im = grad(W, H, c1, c2); d = ImageDraw.Draw(im); L = Image.new("RGBA", (W, H)); q = ImageDraw.Draw(L)
    for cx in (0.25, 0.75):
        x = W * cx
        if kind == "wave":
            for t in range(3): q.line([(x - W * 0.25 + i * W / 160, H * (0.74 + t * 0.07) + math.sin(i / 160 * 2 * math.pi * 2 + t) * H * 0.045) for i in range(82)], fill=(*rgb(acc), 200 - t * 50), width=max(3, H // 34))
        elif kind == "fruit":
            for j in range(4): r = H * 0.23; a = x + (j - 1.5) * W * 0.085; y = H * (0.79 + 0.05 * (j % 2)); q.ellipse((a - r, y - r, a + r, y + r), fill=(*rgb(acc), 255)); q.ellipse((a - r * 0.86, y - r * 0.86, a + r * 0.86, y + r * 0.86), fill=(*mix(acc, "#ffffff", 0.55), 255)); [q.line((a, y, a + r * 0.8 * math.cos(t), y + r * 0.8 * math.sin(t)), fill=(*rgb(acc), 255), width=max(2, H // 60)) for t in np.arange(0, 6.28, 0.785)]
        elif kind == "peak": q.polygon([(x - W * 0.2, H), (x - W * 0.07, H * 0.78), (x - W * 0.02, H * 0.88), (x + W * 0.06, H * 0.72), (x + W * 0.21, H)], fill=(*rgb(acc), 235)); q.polygon([(x + W * 0.06, H * 0.72), (x + W * 0.025, H * 0.82), (x + W * 0.06, H * 0.80), (x + W * 0.10, H * 0.83)], fill=(255, 255, 255, 255))
        elif kind == "bolt": q.polygon([(x + W * 0.02, H * 0.05), (x - W * 0.09, H * 0.56), (x - W * 0.01, H * 0.52), (x - W * 0.04, H * 0.97), (x + W * 0.09, H * 0.42), (x + W * 0.01, H * 0.45)], fill=(*rgb(acc), 200))
        else: q.polygon([(x - W * 0.25, H * 0.70), (x + W * 0.25, H * 0.52), (x + W * 0.25, H * 0.70), (x - W * 0.25, H * 0.88)], fill=(*rgb(acc), 255))
    im.paste(L, (0, 0), L)
    for cx in (0.25, 0.75): text(im, (W * cx, H * 0.36), brand, k, fit(k, brand, W * 0.33, H * 0.34), tcol, max(1, H // 70), mix(c1, "#000000", 0.45), 5, (4, 5, "#000000")); text(im, (W * cx, H * 0.61), sub, "car", fit("car", sub, W * 0.24, H * 0.10), tcol)
    d = ImageDraw.Draw(im)
    for cx in (0.0, 0.5):
        x0 = W * cx + W * 0.012; d.rectangle((x0, H * 0.12, x0 + W * 0.055, H * 0.42), fill=(250, 250, 250)); [d.rectangle((x0 + 4 + i * W * 0.0026, H * 0.14, x0 + 4 + i * W * 0.0026 + rng.integers(1, 4), H * 0.40), fill=(10, 10, 10)) for i in range(18)]; [d.line((x0, H * (0.5 + i * 0.045), x0 + W * 0.055 * rng.uniform(0.6, 1), H * (0.5 + i * 0.045)), fill=mix(tcol, c1, 0.35), width=3) for i in range(8)]
    return im.resize((w, h), Image.LANCZOS)
def tag(w, h, code, price, sale=False):
    W, H = w * SS, h * SS; im = Image.new("RGB", (W, H), "#ffe14a" if sale else "#fbfbf8"); d = ImageDraw.Draw(im); d.rectangle((0, 0, W * 0.33, H), fill=rgb("#c0202a" if sale else "#20262c")); text(im, (W * 0.165, H * 0.5), code, "bold", fit("bold", code, W * 0.25, H * 0.5), "#ffffff"); text(im, (W * 0.665, H * 0.5), price + " ₸", "dv", fit("dv", price + " ₸", W * 0.58, H * 0.46), "#14181c"); return im.resize((w, h), Image.LANCZOS)
def key(w, h, ch, small=None, bg="#0e1013", fg="#eef1f3"):
    W, H = w * SS, h * SS; im = Image.new("RGB", (W, H), bg); d = ImageDraw.Draw(im); d.rounded_rectangle((W * 0.09, H * 0.09, W * 0.91, H * 0.91), W * 0.12, outline=rgb(fg), width=int(W * 0.045)); text(im, (W / 2, H * (0.49 if not small else 0.42)), ch, "bold", H * (0.60 if len(ch) == 1 else 0.36), fg)
    if small: text(im, (W / 2, H * 0.74), small, "bold", H * 0.17, fg)
    return im.resize((w, h), Image.LANCZOS)
def sticker(w, h, title, lines, bg="#e9ebea", bar=None, fg="#1b2024", qr=False):
    W, H = w * SS, h * SS; im = Image.new("RGB", (W, H), bg); d = ImageDraw.Draw(im); y = H * 0.05
    if title:
        if bar: d.rectangle((0, 0, W, H * 0.26), fill=rgb(bar))
        tw = W * (0.9 if not qr else 0.9); text(im, (W * 0.5, H * 0.14), title, "bold", fit("bold", title, tw, H * 0.15), "#ffffff" if bar else fg); y = H * 0.34
    x1 = W * 0.95
    if qr:
        n = 21; s = H * 0.56 / n; r = np.random.default_rng(len(title or "") + 5); g = r.random((n, n)) > 0.5
        for a, b in ((0, 0), (0, n - 7), (n - 7, 0)): g[a:a + 7, b:b + 7] = 1; g[a + 1:a + 6, b + 1:b + 6] = 0; g[a + 2:a + 5, b + 2:b + 5] = 1
        x1 = W * 0.94 - n * s; d.rectangle((x1 - 6, H * 0.33, W * 0.95 + 4, H * 0.92), fill=(255, 255, 255)); [d.rectangle((x1 + j * s, H * 0.345 + i * s, x1 + (j + 1) * s, H * 0.345 + (i + 1) * s), fill=(10, 10, 10)) for i in range(n) for j in range(n) if g[i, j]]; x1 -= W * 0.03
    lh = (H * 0.95 - y) / max(len(lines), 1)
    for i, t in enumerate(lines): text(im, (W * 0.05, y + lh * (i + 0.5)), t, "bold" if i == 0 and not title else "reg", min(lh * 0.86, fit("bold" if i == 0 and not title else "reg", t, x1 - W * 0.05, lh)), fg, anchor="lm")
    return im.resize((w, h), Image.LANCZOS)

class Atlas:
    """Раскладка полками; у каждой картинки поле 4 точки, повторяющее край."""
    def __init__(s, size): s.im = Image.new("RGB", (size, size), "white"); s.n = size; s.R = {}; s.x = s.y = 0; s.h = 0; s.todo = []
    def put(s, name, im): s.todo.append((name, im.convert("RGB")))
    def pack(s):
        p = 4; w0 = 48; s.im.paste((255, 255, 255), (0, 0, w0, w0)); s.x, s.y, s.h = w0, 0, w0
        for name, im in sorted(s.todo, key=lambda q: -q[1].height):
            w, h = im.width + 2 * p, im.height + 2 * p
            if s.x + w > s.n: s.x = 0; s.y += s.h; s.h = 0
            assert s.y + h <= s.n, "атлас переполнен: " + name
            b = Image.new("RGB", (w, h)); b.paste(im.resize((w, h)), (0, 0)); b.paste(im, (p, p)); s.im.paste(b, (s.x, s.y)); s.R[name] = ((s.x + p + 0.5) / s.n, (s.y + p + 0.5) / s.n, (s.x + p + im.width - 0.5) / s.n, (s.y + p + im.height - 0.5) / s.n); s.x += w; s.h = max(s.h, h)
        s.white = (w0 / 2 / s.n, w0 / 2 / s.n); return s
    def sample(s, U, k=6):
        """Средний цвет атласа у точек развёртки (для расчёта света), линейный."""
        im = np.asarray(s.im.resize((s.n // k, s.n // k), Image.BOX), "f4") / 255; im = np.where(im <= 0.04045, im / 12.92, ((im + 0.055) / 1.055) ** 2.4); n = im.shape[0]; ij = np.clip((U * n).astype(int), 0, n - 1); return im[ij[:, 1], ij[:, 0]]

def detail_maps(out):
    """shop_n.png: rg — мятая фольга, ba — порошковая краска; shop_g.png: r — отпечатки и разводы, g — царапины, b — пятнистость."""
    from scipy.ndimage import gaussian_filter
    from scipy.spatial import cKDTree
    n = 512; r = np.random.default_rng(3); y, x = np.mgrid[0:n, 0:n] / n; nx = np.zeros((n, n)); ny = np.zeros((n, n))
    for cnt, a in ((70, 0.34), (420, 0.17)):
        p = r.random((cnt, 2)); q = np.concatenate([p + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]); k = cKDTree(q).query(np.stack([x.ravel(), y.ravel()], 1))[1] % cnt; t = r.normal(0, a, (cnt, 2)); nx += t[k, 0].reshape(n, n); ny += t[k, 1].reshape(n, n)
    nx, ny = (gaussian_filter(q, 2.2, mode="wrap") for q in (nx, ny)); h = gaussian_filter(r.standard_normal((n, n)), 3.0, mode="wrap"); h /= h.std(); px = np.gradient(np.pad(h, 1, "wrap"), axis=1)[1:-1, 1:-1]; py = np.gradient(np.pad(h, 1, "wrap"), axis=0)[1:-1, 1:-1]
    e = lambda q: np.clip(q * 127.5 + 127.5, 0, 255).astype("u1"); Image.fromarray(np.dstack([e(nx), e(ny), e(px * 0.9), e(py * 0.9)]), "RGBA").save(out + "/shop_n.png")
    sm = gaussian_filter(r.standard_normal((n, n)), (22, 9), mode="wrap"); sm = np.clip(sm / sm.std() * 0.5 - 0.1, 0, 1); im = Image.new("L", (n * 3, n * 3)); d = ImageDraw.Draw(im)
    for _ in range(7):                                                     # отпечатки пальцев
        cx, cy, a = r.uniform(n * 1.05, n * 1.95), r.uniform(n * 1.05, n * 1.95), r.uniform(0, 3.1)
        for k in range(1, 9): w, h_ = 2.2 * k, 3.0 * k; pts = [(cx + w * math.cos(t) * math.cos(a) - h_ * math.sin(t) * math.sin(a), cy + w * math.cos(t) * math.sin(a) + h_ * math.sin(t) * math.cos(a)) for t in np.linspace(0, 6.28, 30)]; d.line(pts, fill=150, width=1)
    fp = np.asarray(im.crop((n, n, 2 * n, 2 * n)), float) / 255; sc = Image.new("L", (n * 3, n * 3)); d = ImageDraw.Draw(sc)
    for _ in range(46):
        cx, cy, a, l = r.uniform(0, n), r.uniform(0, n), r.uniform(-0.5, 0.5) + (1.57 if r.random() < 0.3 else 0), r.uniform(12, 120)
        for i in (0, 1, 2):
            for j in (0, 1, 2): X, Y = cx + i * n, cy + j * n; d.line([(X, Y), (X + l * 0.5 * math.cos(a), Y + l * 0.5 * math.sin(a) + 2), (X + l * math.cos(a), Y + l * math.sin(a))], fill=int(r.uniform(60, 255)), width=1)
    b = gaussian_filter(r.standard_normal((n, n)), 26, mode="wrap"); b = np.clip(b / b.std() * 0.2 + 0.5, 0, 1); u = lambda q: (np.clip(q, 0, 1) * 255).astype("u1"); Image.fromarray(np.dstack([u(sm * 0.75 + fp * 0.6), u(np.asarray(sc.crop((n, n, 2 * n, 2 * n)), float) / 255), u(b)]), "RGB").save(out + "/shop_g.png")
