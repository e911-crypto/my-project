"""Банкоматы трёх банков (≈0,6 × 1,6 × 0,8 м), у каждого свой корпус: Halyk — классический с тумбой-сейфом и полкой, Bereke — пилон с козырьком и
плавной консолью, Kaspi — цельный красный корпус с большим вертикальным экраном. Знаки банков — упрощённый рисунок по памяти.
Запуск: python3 make_atm.py <папка картинок> <папка .bin> [--fast|--nobake] [--one atm_halyk]. Дальше: zz_shop_pack.gd → assets/shop/atm_*.res; в игре — atm.gd."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from shop_mesh import *
from shop_atlas import *
import shop_bake
OUT, BIN = sys.argv[1], sys.argv[2]; FAST = "--fast" in sys.argv; NOB = "--nobake" in sys.argv; rng = np.random.default_rng(5)
HG, HY, BG, BB, BD, KR = "#1f9a57", "#f7b928", "#1fae5f", "#35b4e8", "#123a4a", "#f14635"
A = Atlas(2048)
# ---------------------------------------------------------------- знаки
def halyk_mark(s, c=HY, bg=None):
    """Росток: средний лист и две пары изогнутых листьев."""
    S4 = s * 4; im = Image.new("RGBA", (S4, S4), (*rgb(bg), 255) if bg else (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = (*rgb(c), 255); q = lambda p0, p1, p2: [((1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * p1[1] + t * t * p2[1]) for t in np.linspace(0, 1, 30)]
    def leaf(a, k1, b, k2, sg=1): d.polygon([(S4 * (0.5 + sg * x), S4 * y) for x, y in q(a, k1, b) + q(b, k2, a)], fill=f)
    leaf((0, 0.70), (0.19, 0.38), (0, 0.05), (-0.19, 0.38))
    for sg in (-1, 1): leaf((0.035, 0.80), (0.36, 0.66), (0.30, 0.20), (0.13, 0.42), sg); leaf((0.03, 0.94), (0.52, 0.92), (0.47, 0.44), (0.36, 0.76), sg)
    return im.resize((s, s), Image.LANCZOS)
def bereke_mark(s, bg=None):
    S4 = s * 4; im = Image.new("RGBA", (S4, S4), (*rgb(bg), 255) if bg else (0, 0, 0, 0)); d = ImageDraw.Draw(im); a, b = (*rgb(BB), 255), (*rgb(BG), 255); q = lambda *v: tuple(S4 * k for k in v)
    d.rounded_rectangle(q(0.18, 0.46, 0.86, 0.92), S4 * 0.23, fill=b); d.rectangle(q(0.18, 0.46, 0.45, 0.92), fill=b); d.rounded_rectangle(q(0.18, 0.08, 0.78, 0.50), S4 * 0.21, fill=a); d.rectangle(q(0.18, 0.08, 0.45, 0.50), fill=a); hole = (*rgb(bg), 255) if bg else (0, 0, 0, 0)
    d.rounded_rectangle(q(0.36, 0.22, 0.62, 0.36), S4 * 0.07, fill=hole); d.rounded_rectangle(q(0.36, 0.61, 0.69, 0.77), S4 * 0.08, fill=hole); return im.resize((s, s), Image.LANCZOS)
def kaspi_mark(s, bg=None, disc=KR, fig="#ffffff"):
    S4 = s * 4; im = Image.new("RGBA", (S4, S4), (*rgb(bg), 255) if bg else (0, 0, 0, 0)); d = ImageDraw.Draw(im); q = lambda *v: tuple(S4 * k for k in v); f = (*rgb(fig), 255); d.ellipse(q(0.04, 0.04, 0.96, 0.96), fill=(*rgb(disc), 255)); d.ellipse(q(0.43, 0.17, 0.57, 0.31), fill=f)
    bez = lambda p0, p1, p2, p3: [tuple(S4 * ((1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * b + 3 * t * t * (1 - t) * c + t ** 3 * e) for a, b, c, e in zip(p0, p1, p2, p3)) for t in np.linspace(0, 1, 24)]
    d.polygon(bez((0.16, 0.36), (0.34, 0.34), (0.44, 0.40), (0.50, 0.52)) + bez((0.50, 0.52), (0.56, 0.40), (0.66, 0.34), (0.84, 0.36)) + bez((0.84, 0.36), (0.68, 0.46), (0.60, 0.58), (0.60, 0.84)) + bez((0.60, 0.84), (0.54, 0.76), (0.46, 0.76), (0.40, 0.84)) + bez((0.40, 0.84), (0.40, 0.58), (0.32, 0.46), (0.16, 0.36)), fill=f); return im.resize((s, s), Image.LANCZOS)
def over(bg, *it):
    im = bg.convert("RGB")
    for q, x, y in it: im.paste(q, (int(x), int(y)), q)
    return im
# ---------------------------------------------------------------- экраны (игровые данные)
def btn(d, im, box, t, bg, fg, r=10, k="bold", ts=None, sub=None):
    d.rounded_rectangle(box, r, fill=rgb(bg)); w, h = box[2] - box[0], box[3] - box[1]; s = ts or min(fit(k, t, w * 0.84, h * 0.40), h * 0.42); text(im, ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2 - (h * 0.14 if sub else 0)), t, k, s, fg)
    if sub: text(im, ((box[0] + box[2]) / 2, box[1] + h * 0.76), sub, "reg", s * 0.62, fg)
def scr_wide(w, h, kind):
    W, H_ = w * SS, h * SS; hal = kind == "h"; im = grad(W, H_, "#0f6f3e", "#0a4d2c") if hal else grad(W, H_, "#f5fafb", "#d6ecf2"); d = ImageDraw.Draw(im); tc = "#ffffff" if hal else BD
    d.rectangle((0, 0, W, H_ * 0.15), fill=rgb("#ffffff" if hal else BD)); mk = (halyk_mark if hal else bereke_mark)(int(H_ * 0.12)); im.paste(mk, (int(W * 0.03), int(H_ * 0.015)), mk); text(im, (W * 0.13, H_ * 0.075), "Halyk Bank" if hal else "Bereke Bank", "black", H_ * 0.070, "#0f6f3e" if hal else "#ffffff", anchor="lm"); text(im, (W * 0.97, H_ * 0.075), "10:42   25.12.2026", "bold", H_ * 0.042, "#55625b" if hal else "#b8dbe6", anchor="rm")
    text(im, (W / 2, H_ * 0.225), "Выберите операцию", "bold", H_ * 0.066, tc); items = (("Снять наличные", "Пополнить карту", "Баланс", "Мини-выписка"), ("Переводы", "Оплата услуг", "Сменить ПИН", "Другие операции"))
    for c in range(2):
        for r in range(4): x0 = W * (0.025 if c == 0 else 0.525); y0 = H_ * (0.30 + r * 0.148); btn(d, im, (x0, y0, x0 + W * 0.45, y0 + H_ * 0.118), items[c][r], (HY if r == 0 and c == 0 else "#ffffff") if hal else (BG if c == 0 else BB), "#0b3d24" if hal else "#ffffff", 14)
    d.rectangle((0, H_ * 0.91, W, H_), fill=rgb("#083f24" if hal else "#c4e0e8")); text(im, (W / 2, H_ * 0.955), "Қазақша     |     Русский     |     English", "bold", H_ * 0.040, "#ffffff" if hal else BD); return im.resize((w, h), Image.LANCZOS)
def scr_tall(w, h):
    W, H_ = w * SS, h * SS; im = Image.new("RGB", (W, H_), "#f6f6f7"); d = ImageDraw.Draw(im); d.rectangle((0, 0, W, H_ * 0.115), fill=rgb(KR)); mk = kaspi_mark(int(H_ * 0.075), None, "#ffffff", KR); im.paste(mk, (int(W * 0.05), int(H_ * 0.02)), mk); text(im, (W * 0.21, H_ * 0.057), "kaspi bank", "black", H_ * 0.044, "#ffffff", anchor="lm"); text(im, (W * 0.95, H_ * 0.057), "10:42", "bold", H_ * 0.030, "#ffffff", anchor="rm")
    text(im, (W / 2, H_ * 0.165), "Здравствуйте!", "black", H_ * 0.040, "#1c1c1e"); text(im, (W / 2, H_ * 0.212), "Приложите карту или отсканируйте код", "reg", H_ * 0.022, "#5a5a60")
    for i, (t, sb, c) in enumerate((("Снять деньги", "без комиссии", KR), ("Пополнить", "купюрами", "#2b2b30"), ("Баланс", "остаток на карте", "#ffffff"), ("Переводы", "по номеру телефона", "#ffffff"))): x0 = W * (0.05 + (i % 2) * 0.46); y0 = H_ * (0.25 + (i // 2) * 0.165); btn(d, im, (x0, y0, x0 + W * 0.44, y0 + H_ * 0.148), t, c, "#ffffff" if i < 2 else "#1c1c1e", 24, "bold", H_ * 0.034, sb)
    n = 25; s = W * 0.40 / n; g = np.random.default_rng(9).random((n, n)) > 0.5; x0, y0 = W * 0.30, H_ * 0.605
    for a, b in ((0, 0), (0, n - 7), (n - 7, 0)): g[a:a + 7, b:b + 7] = 1; g[a + 1:a + 6, b + 1:b + 6] = 0; g[a + 2:a + 5, b + 2:b + 5] = 1
    d.rounded_rectangle((x0 - s * 2, y0 - s * 2, x0 + s * (n + 2), y0 + s * (n + 2)), 18, fill=(255, 255, 255)); [d.rectangle((x0 + j * s, y0 + i * s, x0 + (j + 1) * s, y0 + (i + 1) * s), fill=(20, 20, 22)) for i in range(n) for j in range(n) if g[i, j]]
    d.rectangle((0, H_ * 0.93, W, H_), fill=rgb("#e6e6e9")); text(im, (W / 2, H_ * 0.965), "Қазақша    |    Русский", "bold", H_ * 0.024, "#3a3a40"); return im.resize((w, h), Image.LANCZOS)
A.put("s_h", scr_wide(500, 372, "h")); A.put("s_b", scr_wide(500, 372, "b")); A.put("s_k", scr_tall(400, 560))
A.put("m_h", over(Image.new("RGB", (190, 190), HG), (halyk_mark(180), 5, 5))); A.put("m_b", over(Image.new("RGB", (190, 190), "#ffffff"), (bereke_mark(180), 5, 5))); A.put("m_k", over(Image.new("RGB", (190, 190), KR), (kaspi_mark(180, None, "#ffffff", KR), 5, 5)))
A.put("m_hw", over(Image.new("RGB", (110, 110), "#e6e9e7"), (halyk_mark(100, "#d49a10"), 5, 5))); A.put("m_bw", over(Image.new("RGB", (110, 110), "#f0f3f4"), (bereke_mark(100), 5, 5))); g_ = np.asarray(grad(420, 24, BG, BB, ang=0)); A.put("grad", Image.fromarray(g_))
# ---------------------------------------------------------------- клавиши и надписи
def steel(w, h, t, sub=None, c=None, fg="#16191c"):
    im = grad(w * SS, h * SS, "#cfd3d6", "#b7bcc0"); X, Y = im.size; d = ImageDraw.Draw(im)
    if c: d.rounded_rectangle((X * 0.07, Y * 0.62, X * 0.93, Y * 0.92), 6, fill=rgb(c))
    text(im, (X / 2, Y * (0.36 if (sub or c) else 0.5)), t, "bold", min(Y * 0.56, fit("bold", t, X * 0.86, Y * 0.42)), fg)
    if sub: text(im, (X / 2, Y * 0.80), sub, "bold", Y * 0.20, fg)
    return im.resize((w, h), Image.LANCZOS)
SUB = {"1": "", "2": "АБВГ", "3": "ДЕЖЗ", "4": "ИЙКЛ", "5": "МНОП", "6": "РСТУ", "7": "ФХЦЧ", "8": "ШЩЪЫ", "9": "ЬЭЮЯ", "0": ""}
for k, s in SUB.items(): A.put("e" + k, steel(74, 60, k, s or None))
A.put("eC", steel(96, 60, "ОТМЕНА", None, "#d02424")); A.put("eX", steel(96, 60, "СБРОС", None, "#e8b818")); A.put("eO", steel(96, 60, "ВВОД", None, "#1f9a45")); A.put("eN", steel(96, 60, "", None)); A.put("eD", steel(74, 60, "·")); A.put("e00", steel(74, 60, "00"))
def plate(w, h, t, bg, fg, icon=None, k="bold"):
    im = Image.new("RGB", (w * SS, h * SS), bg); X, Y = im.size; d = ImageDraw.Draw(im); x = X * 0.5; tw = X * 0.90
    if icon:
        x = X * 0.62; tw = X * 0.66; c = rgb(fg); a, b = X * 0.15, Y * 0.5; r = min(Y * 0.34, X * 0.12); lw = max(3, int(r * 0.16))
        if icon == "card": d.rounded_rectangle((a - r, b - r * 0.64, a + r, b + r * 0.64), r * 0.15, outline=c, width=lw); d.rectangle((a - r, b - r * 0.36, a + r, b - r * 0.08), fill=c)
        if icon == "cash": d.rectangle((a - r, b - r * 0.55, a + r, b + r * 0.55), outline=c, width=lw); d.ellipse((a - r * 0.3, b - r * 0.3, a + r * 0.3, b + r * 0.3), outline=c, width=lw)
        if icon == "check": d.polygon([(a - r * 0.6, b - r), (a + r * 0.6, b - r), (a + r * 0.6, b + r), (a + r * 0.3, b + r * 0.75), (a, b + r), (a - r * 0.3, b + r * 0.75), (a - r * 0.6, b + r)], outline=c, width=lw); [d.line((a - r * 0.3, b + r * q, a + r * 0.3, b + r * q), fill=c, width=lw) for q in (-0.5, -0.1, 0.3)]
        if icon == "cam": d.rounded_rectangle((a - r, b - r * 0.5, a + r * 0.4, b + r * 0.5), 6, fill=c); d.polygon([(a + r * 0.45, b), (a + r, b - r * 0.45), (a + r, b + r * 0.45)], fill=c)
    text(im, (x, Y / 2), t, k, fit(k, t.split("\n")[0], tw, Y * (0.46 if "\n" not in t else 0.26)), fg); return im.resize((w, h), Image.LANCZOS)
for q, bg, fg in (("h", "#0f6f3e", "#ffffff"), ("b", "#2a3238", "#e8f4f8"), ("k", "#ffffff", "#1c1c1e")):
    A.put("l_card" + q, plate(170, 44, "КАРТА", bg, fg, "card")); A.put("l_cash" + q, plate(230, 40, "ВЫДАЧА НАЛИЧНЫХ", bg, fg, "cash")); A.put("l_chk" + q, plate(150, 40, "ЧЕК", bg, fg, "check")); A.put("l_in" + q, plate(230, 40, "ПРИЁМ КУПЮР", bg, fg, "cash"))
def nfc(s, bg, fg):
    im = Image.new("RGB", (s * SS, s * SS), bg); X = im.size[0]; d = ImageDraw.Draw(im); [d.arc((X * 0.28 - r, X * 0.5 - r, X * 0.28 + r, X * 0.5 + r), -46, 46, fill=rgb(fg), width=int(X * 0.06)) for r in (X * 0.14, X * 0.28, X * 0.42, X * 0.56)]; return im.resize((s, s), Image.LANCZOS)
A.put("nfc_h", nfc(110, "#0c1410", "#58e090")); A.put("nfc_b", nfc(110, "#0e151a", "#58d0f8")); A.put("nfc_k", nfc(110, "#17171a", "#ffffff"))
A.put("st_h", sticker(280, 170, "ВНИМАНИЕ", ["Прикрывайте клавиатуру рукой", "Не сообщайте ПИН никому", "Заберите карту, деньги и чек", "Банкомат № HB-2207"], "#eef3ef", HG)); A.put("st_b", sticker(280, 170, "ҚАУІПСІЗДІК", ["Прикрывайте клавиатуру рукой", "Не сообщайте ПИН никому", "Заберите карту, деньги и чек", "Банкомат № BB-0315"], "#f2f7f8", BD)); A.put("st_k", sticker(280, 170, None, ["Наличные без карты", "Отсканируйте код на экране", "и подтвердите в телефоне", "Банкомат № KB-1184"], "#ffffff"))
A.put("st_cam", plate(200, 62, "Ведётся\nвидеозапись", "#ffd23a", "#14181c", "cam")); A.put("st_24", plate(120, 62, "24/7", "#ffffff", "#c0202a", None, "black")); A.put("st_inv", sticker(170, 80, None, ["Инв. № 00417-Б", "220 В  50 Гц  0,3 кВт"], "#c9cdd0"))
A.put("chk", sticker(90, 120, None, ["ЧЕК", "25.12.2026", "10:41", "---------", "ОПЕРАЦИЯ", "УСПЕШНО", "СПАСИБО!"], "#fbfbf8")); ad = grad(300 * SS, 190 * SS, "#ffffff", "#ffe2dd"); text(ad, (450, 180), "Берите сколько\nнужно", "black", 78, KR); text(ad, (450, 430), "0 % комиссии", "bold", 64, "#1c1c1e"); A.put("ad_k", ad.resize((300, 190), Image.LANCZOS)); A.pack(); R = A.R
os.makedirs(OUT, exist_ok=True); os.makedirs(BIN, exist_ok=True); A.im.save(OUT + "/atm_atlas.png")
# ---------------------------------------------------------------- материалы и узлы
T = Mat("#ffffff", 0.42); TG = Mat("#ffffff", 0.16); PL = Mat("#1c1e21", 0.36, 0, 3); GL = Mat("#0c0d0f", 0.10); DK = Mat("#050506", 0.75); ST = Mat("#b9bdc1", 0.34, 0.9, 3); STK = Mat("#ffffff", 0.30, 0.55, 3); CR = Mat("#d6d9dc", 0.10, 1.0); ZN = Mat("#c4c8cc", 0.28, 1.0); RB = Mat("#0c0c0d", 0.85)

def on(p0, p1, t=0.5):
    """Оси на лицевой площадке профиля от p0 к p1 (z, y): x вправо, y вверх по скату, z наружу; начало — доля t."""
    d = nrm(V(0, p1[1] - p0[1], p1[0] - p0[0])); M = np.eye(4); M[:3, 1] = d; M[:3, 2] = np.cross((1, 0, 0), d); M[:3, 3] = (0, p0[1] + (p1[1] - p0[1]) * t, p0[0] + (p1[0] - p0[0]) * t); return M
def body(m, fr, zb, x0, x1, mat, b=0.006, seg=2, step=0.05, front=None, side=None, smooth=False, top=True, bottom=True):
    """Корпус по лицевому профилю fr [(z, y)…] снизу вверх, зад — плоскость zb. b — радиус вертикальных кромок. front — материал площадок {номер: материал}."""
    P = np.array(fr, float); D_ = np.diff(P, axis=0); Nn = nrm(np.stack([D_[:, 1], -D_[:, 0]], 1)); Vn = np.vstack([Nn[:1], nrm(Nn[1:] + Nn[:-1]), Nn[-1:]]); k = np.concatenate([[1], 1 / np.clip((Vn[1:-1] * Nn[1:]).sum(1), 0.5, 1), [1]]); Of = Vn * k[:, None]
    ang = np.linspace(0, PI / 2, seg + 1)
    for i in range(len(D_)):
        L = np.linalg.norm(D_[i]); n = max(1, round(L / step)); mt = (front or {}).get(i, mat); t = np.linspace(0, 1, n + 1)[:, None]; q = P[i] + D_[i] * t; o = Of[i] + (Of[i + 1] - Of[i]) * t; nn = nrm(Vn[i] + (Vn[i + 1] - Vn[i]) * t) if smooth else np.repeat(Nn[i:i + 1], n + 1, 0)
        X = np.linspace(x0 + b, x1 - b, max(2, round((x1 - x0) / step) + 1)); G = np.zeros((n + 1, len(X), 3)); G[..., 0] = X; G[..., 1] = q[:, 1:2]; G[..., 2] = q[:, 0:1]; Nz = np.zeros_like(G); Nz[..., 1] = nn[:, 1:2]; Nz[..., 2] = nn[:, 0:1]; grid_n(m, G, Nz, mt)
        for s, xe in ((-1, x0), (1, x1)):                                         # скруглённые вертикальные кромки
            G = np.zeros((n + 1, seg + 1, 3)); Nz = np.zeros_like(G)
            for j, a in enumerate(ang): r = q - o * b * (1 - math.cos(a)); G[:, j, 0] = xe - s * b + s * b * math.sin(a); G[:, j, 1] = r[:, 1]; G[:, j, 2] = r[:, 0]; Nz[:, j, 0] = s * math.sin(a); Nz[:, j, 1] = nn[:, 1] * math.cos(a); Nz[:, j, 2] = nn[:, 0] * math.cos(a)
            grid_n(m, G, Nz, mt)
    Q = P - Of * b; ys = []; zs = []
    for i in range(len(Q) - 1): n = max(1, round(np.linalg.norm(Q[i + 1] - Q[i]) / 0.09)); t = np.linspace(0, 1, n + 1)[(0 if i == 0 else 1):]; ys += list(Q[i, 1] + (Q[i + 1, 1] - Q[i, 1]) * t); zs += list(Q[i, 0] + (Q[i + 1, 0] - Q[i, 0]) * t)
    ys, zs = np.array(ys), np.array(zs); u = np.linspace(0, 1, 9)
    for s, xe in ((-1, x0), (1, x1)): G = np.stack([np.full((len(ys), 9), xe), np.repeat(ys[:, None], 9, 1), zb + (zs[:, None] - zb) * u], -1); grid_n(m, G, np.broadcast_to(V(s, 0, 0), G.shape), side or mat)
    if top: m.rect((x0, P[-1, 1], zb), (x1 - x0, 0, 0), (0, 0, P[-1, 0] - zb), mat, 0.12, None, (0, 1, 0))
    if bottom: m.rect((x0, P[0, 1], zb), (x1 - x0, 0, 0), (0, 0, P[0, 0] - zb), mat, 0.2, None, (0, -1, 0))
    m.rect((x0, P[0, 1], zb), (x1 - x0, 0, 0), (0, P[-1, 1] - P[0, 1], 0), mat, 0.2, None, (0, 0, -1))
def grid_n(m, G, N, mat):
    nv, nu = G.shape[:2]; i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1)); q = (j * nu + i).ravel(); m.add(G.reshape(-1, 3), np.array(N).reshape(-1, 3), np.vstack([np.stack([q, q + 1, q + nu + 1], 1), np.stack([q, q + nu + 1, q + nu], 1)]), mat)
def lab(m, nm, x, y, w, h, z=0.0, mt=T):
    u0, v0, u1, v1 = R[nm]; du, dv = 1.2 / 2048 * np.sign(u1 - u0), 1.2 / 2048 * np.sign(v1 - v0); m.rect((x - w / 2, y - h / 2, z + 0.0007), (w, 0, 0), (0, h, 0), mt, 0.05, (u0 + du, v0 + dv, u1 - du, v1 - dv))
def screen(m, nm, x, y, w, h, frame=PL, rim=0.018, r=0.008, lift=0.008):
    m.sweep(x, y, w + 2 * rim, h + 2 * rim, r + rim * 0.5, [(0, -0.001), (0, lift - 0.0025), (0.0008, lift - 0.0008), (0.0025, lift), (rim - 0.003, lift), (rim - 0.0008, lift - 0.0012), (rim, 0.0012)], frame, 6, long=0.12); m.rect((x - w / 2, y - h / 2, 0.0014), (w, 0, 0), (0, h, 0), Mat("#ffffff", 0.07, em=0.62), 0.05, R[nm])
def fdk(m, x, y, h, mt=ST):
    m.slab(x, y, 0.034, h, 0.006, -0.001, 0.003, PL, 0.001)
    for i in range(4): m.slab(x, y + h * (0.375 - i * 0.25), 0.024, 0.021, 0.004, 0.002, 0.0072, mt, 0.0014)
def epp(m, x, y, hood=PL, s=1.0, shield=True):
    """Клавиатура: стальная плита, 16 выпуклых клавиш, козырёк с трёх сторон."""
    w, h = 0.178 * s, 0.128 * s; m.slab(x, y, w, h, 0.006, -0.001, 0.004, ST, 0.0014)
    for a in (-1, 1):
        for b in (-1, 1): m.cyl((x + a * (w / 2 - 0.006), y + b * (h / 2 - 0.006), 0.003), (x + a * (w / 2 - 0.006), y + b * (h / 2 - 0.006), 0.0046), 0.0026, ZN, 8)
    rows = (("1", "2", "3", "C"), ("4", "5", "6", "X"), ("7", "8", "9", "N"), ("D", "0", "00", "O"))
    for i, r_ in enumerate(rows):
        for j, k in enumerate(r_):
            kw = (0.034 if j < 3 else 0.044) * s; kx = x + ((-0.064 + j * 0.0385) if j < 3 else 0.0585) * s; ky = y + (0.0435 - i * 0.029) * s; m.sweep(kx, ky, kw + 0.0026, 0.0272 * s, 0.004, [(0, 0.0039), (0.0006, 0.0046), (0.0012, 0.0039)], DK, 3); m.slab(kx, ky, kw, 0.0246 * s, 0.0036, 0.003, 0.0092, ST, 0.0016, R["e" + k], 4, STK)
    if shield:
        H_ = 0.052; e = 0.0035; y0, y1 = y - h * 0.30, y + h / 2 + 0.010
        for sg in (-1, 1):
            xa = x + sg * (w / 2 + 0.010); P = np.array([[xa, y0, 0], [xa, y1, 0], [xa, y1, H_], [xa, y0 + 0.030, H_ * 0.80], [xa, y0, H_ * 0.15]]); n = 5
            for o, nx in ((sg * e, sg), (0, -sg)): m.add(P + (o, 0, 0), np.tile([nx, 0, 0.0], (n, 1)), [(0, 1, 2), (0, 2, 3), (0, 3, 4)], hood)
            for a_, b_ in ((2, 3), (3, 4), (4, 0)): d = P[b_] - P[a_]; nn = nrm(np.cross(d, (1, 0, 0))); nn = nn if nn[2] > 0 or nn[1] < 0 else -nn; m.add([P[a_], P[b_], P[b_] + (sg * e, 0, 0), P[a_] + (sg * e, 0, 0)], np.tile(nn, (4, 1)), [(0, 1, 2), (0, 2, 3)], hood)
        x0, x1 = x - w / 2 - 0.0135, x + w / 2 + 0.0135; Py = np.array([[y1 + e, -0.001], [y1 + e, H_ - 0.006], [y1 + 0.0010, H_ + 0.0005], [y1 - 0.006, H_ + e], [y1 - 0.055, H_ + e - 0.006], [y1 - 0.0565, H_ - 0.0075], [y1 - 0.0545, H_ - 0.0095], [y1 - 0.006, H_ - 0.001], [y1, H_ - 0.006], [y1, 0]]); G = np.stack([np.stack([np.full(len(Py), q), Py[:, 0], Py[:, 1]], 1) for q in np.linspace(x0, x1, 7)], 1); d = np.gradient(Py, axis=0); nn = nrm(np.stack([0 * d[:, 0], d[:, 1], -d[:, 0]], 1)); grid_n(m, G, np.repeat(nn[:, None], 7, 1), hood)
        for q, sg in ((x0, -1), (x1, 1)): c = np.vstack([Py[:5]]); m.add(np.stack([np.full(10, q), Py[:, 0], Py[:, 1]], 1), np.tile([sg, 0, 0.0], (10, 1)), [(0, 1, 8), (0, 8, 9), (1, 2, 7), (1, 7, 8), (2, 3, 7), (3, 4, 6), (3, 6, 7), (4, 5, 6)], hood)
def card(m, x, y, glow, q, label=True, w=0.098, vert=False):
    """Картоприёмник: корпус, прозрачная подсвеченная губа, щель, выемка под палец."""
    m.slab(x, y, w, 0.066, 0.009, -0.001, 0.010, PL, 0.003, None, 6); L_ = Mat(glow, 0.12, em=0.75)
    m.sweep(x, y, w - 0.018, 0.034, 0.012, [(0, 0.0095), (0.001, 0.018), (0.004, 0.0225), (0.008, 0.022), (0.0125, 0.013), (0.0135, 0.004)], L_, 7); m.box(x - w / 2 + 0.021, x + w / 2 - 0.021, y - 0.0016, y + 0.0016, 0.0095, 0.0128, DK, 0.0004); m.rect((x - w / 2 + 0.018, y - 0.007, 0.0105), (w - 0.036, 0, 0), (0, 0.014, 0), DK)
    if label: lab(m, "l_card" + q, x, y + 0.0455, 0.076, 0.0196)
    for i in range(3): m.add([[x - 0.004, y - 0.0275 + i * 0.004 - 0.0015, 0.0102], [x + 0.004, y - 0.0275 + i * 0.004 - 0.0015, 0.0102], [x, y - 0.0250 + i * 0.004, 0.0102]], np.tile([0, 0, 1.0], (3, 1)), [(0, 1, 2)], Mat("#38e070", 0.3, em=0.8))
def cash(m, x, y, w, glow, q, hs=PL, nm="l_cash", h=0.070):
    """Выдача купюр: корпус с раструбом, стальная шторка, подсветка снизу."""
    m.sweep(x, y, w, h, 0.012, [(0, -0.001), (0, 0.012), (0.0012, 0.0148), (0.004, 0.016), (0.010, 0.016), (0.0145, 0.0135), (0.0185, 0.001)], hs, 7, long=0.08); iw, ih = w - 0.037, h - 0.037; m.rect((x - iw / 2 - 0.002, y - ih / 2 - 0.002, 0.0006), (iw + 0.004, 0, 0), (0, ih + 0.004, 0), DK)
    m.box(x - iw / 2, x + iw / 2, y - ih / 2 + 0.006, y + ih / 2, 0.0002, 0.0042, ST, 0.0012); m.box(x - iw / 2 + 0.01, x + iw / 2 - 0.01, y - ih / 2 + 0.0085, y - ih / 2 + 0.0112, 0.0040, 0.0062, ST, 0.0008); m.box(x - iw / 2 + 0.004, x + iw / 2 - 0.004, y - ih / 2 + 0.0004, y - ih / 2 + 0.0034, 0.0006, 0.0026, Mat(glow, 0.3, em=0.85), 0.0004)
    if nm: lab(m, nm + q, x, y + h / 2 + 0.0135, 0.115, 0.020)
def check(m, x, y, q, paper=True, label=True):
    m.slab(x, y, 0.092, 0.036, 0.008, -0.001, 0.007, PL, 0.0025, None, 6); m.sweep(x, y, 0.074, 0.016, 0.005, [(0, 0.0068), (0.0015, 0.0085), (0.0035, 0.0085), (0.006, 0.003)], PL, 5); m.box(x - 0.034, x + 0.034, y - 0.0022, y + 0.0022, 0.004, 0.0074, DK, 0.0003)
    if paper: t = np.linspace(0, 1, 7); G = np.stack([np.stack([np.full(7, x + q_ * 0.028), y + 0.0004 - 0.030 * t ** 2.2, 0.006 + 0.030 * t ** 0.8], 1) for q_ in (-1, -0.3, 0.3, 1)], 1); u0, v0, u1, v1 = R["chk"]; U = np.stack(np.broadcast_arrays(np.linspace(u0, u1, 4)[None], (v0 + (v1 - v0) * (0.35 + 0.65 * t))[:, None]), -1); m.grid(G, T, U); f = m.N[-1]; m.N[-1] = f * np.sign(f[:, 2:3].mean() + 1e-9); m.grid(G - (0, 0.0003, 0), T, U, flip=False); f = m.N[-1]; m.N[-1] = -f * np.sign(f[:, 2:3].mean() + 1e-9)
    if label: lab(m, "l_chk" + q, x, y + 0.0300, 0.066, 0.0176)
def contactless(m, x, y, q, s=0.062, glow="#58e090"): m.slab(x, y, s + 0.016, s + 0.016, 0.014, -0.001, 0.009, GL, 0.003, None, 7); m.rect((x - s / 2, y - s / 2, 0.0093), (s, 0, 0), (0, s, 0), TG.t(e=0.30), None, R["nfc_" + q]); m.sweep(x, y, s + 0.009, s + 0.009, 0.010, [(0, 0.0088), (0.0008, 0.0096), (0.0024, 0.0096), (0.0032, 0.0088)], Mat(glow, 0.3, em=0.7), 6)
def camera(m, x, y): m.cyl((x, y, -0.001), (x, y, 0.005), 0.0135, PL, 24, 0.0012); m.push(mov(x, y, 0.004), rot("x", PI / 2)); m.lathe([(0.0078, 0.0006), (0.0060, 0.0040), (0.003, 0.0058), (0, 0.0062)], Mat("#14121e", 0.04), 18, crease=60); m.pop()
def mirror(m, x, y, r=0.032): m.cyl((x, y, -0.001), (x, y, 0.004), r + 0.004, PL, 32, 0.0014); a = np.linspace(0.62, 0, 7); Rr = r / math.sin(0.62); m.push(mov(x, y, 0.0036), rot("x", PI / 2)); m.lathe([(Rr * math.sin(t), Rr * (math.cos(t) - math.cos(0.62))) for t in a], Mat("#e8ebee", 0.03, 1.0), 30, crease=80); m.pop()
def lock(m, x, y, dial=True):
    if dial: m.cyl((x, y, -0.001), (x, y, 0.006), 0.034, ST, 32, 0.0016); m.push(mov(x, y, 0.005), rot("x", PI / 2)); m.lathe([(0.026, 0), (0.0255, 0.012), (0.024, 0.0135), (0.013, 0.0142), (0.0125, 0.020), (0.0115, 0.0212), (0, 0.0212)], PL, 28, crease=50); m.pop(); [m.box(x + 0.0195 * math.cos(t) - 0.0006, x + 0.0195 * math.cos(t) + 0.0006, y + 0.0195 * math.sin(t) - 0.0006, y + 0.0195 * math.sin(t) + 0.0006, 0.0185, 0.0194, T, 0.0001, "b") for t in np.arange(0, 6.28, 0.523)]
    ky = y - 0.080; m.cyl((x, ky, -0.001), (x, ky, 0.005), 0.0175, CR, 26, 0.0012); m.cyl((x, ky, 0.004), (x, ky, 0.0075), 0.0100, ZN, 20, 0.0010); m.box(x - 0.0011, x + 0.0011, ky - 0.0055, ky + 0.0055, 0.0070, 0.0080, DK, 0.0002)
def seam(m, x0, x1, y0, y1, z=0.0, w=0.0024, mt=RB, r=0.006): m.sweep((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, r, [(0, z + 0.0004), (w, z + 0.0004)], mt, 4)
def vents(m, x0, x1, y, n, s): [m.box(x0, x1, y + i * 0.012, y + i * 0.012 + 0.005, -0.0002, 0.0005, DK, 0.0002, "b") for i in range(n)]
def feet(m, xs, zs, h): [(m.push(mov(x, 0, z)), m.lathe([(0, 0), (0.022, 0), (0.024, 0.004), (0.022, 0.011), (0.010, 0.015), (0.010, h)], PL, 16, crease=30), m.pop()) for x in xs for z in zs]
def gland(m, zb): m.box(-0.20, -0.14, 0.10, 0.16, zb - 0.006, zb + 0.001, PL, 0.002)
def letters(m, t, k, size, z, mt, x=0.0, y=0.0, d=0.004, sp=1.0): m.push(mov(x, y, z)); m.raw(text3d(t, F_[k], size, d, 0.0005, 4, sp), mt); m.pop()

# ---------------------------------------------------------------- Halyk: тумба-сейф, полка с клавиатурой, наклонная панель, короб
def halyk(m):
    WH = Mat("#dfe4e1", 0.40, 0, 1); GR = Mat(HG, 0.34, 0, 1); GD = Mat("#0f6f3e", 0.36, 0, 3); YL = Mat(HY, 0.40, 0, 3); zb = -0.40; w = 0.295; m.g = 1; feet(m, (-0.24, 0.24), (-0.34, 0.20), 0.045)
    m.box(-0.285, 0.285, 0.040, 0.075, zb + 0.01, 0.262, Mat("#2a2d30", 0.5, 0, 3), 0.002, "", 0.12)
    body(m, [(0.285, 0.074), (0.285, 0.700)], zb + 0.004, -w, w, WH, 0.012, 3, top=False)                                                       # сейф
    fr = [(0.305, 0.700), (0.392, 0.728), (0.400, 0.742), (0.400, 0.806), (0.392, 0.820), (0.188, 0.902), (0.180, 0.916), (0.096, 1.318), (0.080, 1.330)]; body(m, fr, zb, -w - 0.004, w + 0.004, WH, 0.012, 3, front={1: GD, 2: GD, 3: GD, 4: GD, 5: GR, 6: GR, 7: GR}, side=WH)
    for s in (-1, 1):                                                             # зелёная боковина с жёлтой полосой
        x = s * (w + 0.0042); q = np.array([[-0.30, 0.95], [0.150, 0.95], [0.075, 1.310], [-0.30, 1.310]]); m.add(np.column_stack([np.full(4, x + s * 0.0006), q[:, 1], q[:, 0]]), np.tile([s, 0, 0.0], (4, 1)), [(0, 1, 2), (0, 2, 3)], GR); m.box(min(x, x + s * 0.0009), max(x, x + s * 0.0009), 0.926, 0.938, -0.30, 0.154, YL, 0.0002)
        with m.push(mov(x, 0.30, -0.12), rot("y", s * PI / 2)): vents(m, -0.10, 0.10, 0, 9, s)
    with m.push(mov(0, 0, 0.285)):                                                # дверь сейфа
        seam(m, -0.262, 0.262, 0.105, 0.672); lock(m, 0.185, 0.470); m.slab(0.185, 0.300, 0.030, 0.100, 0.008, -0.001, 0.012, ST, 0.003); m.slab(0.185, 0.300, 0.018, 0.080, 0.006, 0.011, 0.022, ST, 0.004); [m.cyl((-0.271, y - 0.03, 0.002), (-0.271, y + 0.03, 0.002), 0.006, ST, 12) for y in (0.17, 0.61)]; lab(m, "m_hw", -0.17, 0.560, 0.085, 0.085, 0.0, Mat("#ffffff", 0.40, 0, 1)); lab(m, "st_inv", -0.17, 0.180, 0.080, 0.0376)
    m.g = 2
    with m.push(on(fr[2], fr[3])): cash(m, 0, -0.004, 0.300, "#48e080", "h", GL, None, 0.058)
    with m.push(on(fr[4], fr[5])):
        epp(m, -0.040, 0.008, PL); lab(m, "l_cashh", -0.02, -0.0935, 0.105, 0.0183); check(m, 0.180, -0.040, "h"); contactless(m, 0.182, 0.056, "h"); m.slab(-0.215, 0.012, 0.070, 0.100, 0.006, -0.001, 0.0008, T, 0.0003, None, 4, Mat("#ffffff", 0.4)); lab(m, "st_h", -0.215, 0.012, 0.076, 0.0461, 0.0008)
    with m.push(on(fr[6], fr[7])):
        screen(m, "s_h", -0.045, -0.004, 0.318, 0.2366, PL); fdk(m, -0.250, -0.010, 0.200); fdk(m, 0.160, -0.010, 0.200); card(m, 0.234, 0.060, "#40e080", "h", True, 0.090); camera(m, 0.234, 0.165); lab(m, "st_cam", 0.236, -0.030, 0.090, 0.0279); lab(m, "st_24", 0.236, -0.075, 0.060, 0.031); mirror(m, -0.250, 0.158, 0.026); letters(m, "НАЛИЧНЫЕ  24 ЧАСА", "bold", 0.0185, 0, Mat("#ffffff", 0.4), -0.045, 0.158, 0.0006)
    m.g = 3; zt = 0.215                                                           # световой короб на стойках
    [m.box(s * 0.20 - 0.022, s * 0.20 + 0.022, 1.325, 1.385, -0.10, 0.02, Mat("#8d9398", 0.35, 0.8, 3), 0.003) for s in (-1, 1)]; m.box(-0.302, 0.302, 1.372, 1.602, -0.150, zt - 0.006, GD, 0.008, "", 0.08); m.sweep(0, 1.487, 0.604, 0.230, 0.012, [(0, zt - 0.014), (0, zt - 0.002), (0.0012, zt), (0.008, zt), (0.010, zt - 0.003)], ST, 5, long=0.1)
    m.rect((-0.293, 1.381, zt - 0.003), (0.586, 0, 0), (0, 0.212, 0), Mat("#1d9d58", 0.22, em=0.55), 0.05); m.rect((-0.293, 1.381, zt - 0.0026), (0.586, 0, 0), (0, 0.022, 0), Mat(HY, 0.22, em=0.62), 0.05); m.slab(-0.205, 1.498, 0.140, 0.140, 0.070, zt - 0.003, zt + 0.0015, Mat("#1d9d58", 0.25, em=0.55), 0.001, R["m_h"], 10, Mat("#ffffff", 0.25, em=0.75)); letters(m, "HALYK", "black", 0.112, zt - 0.003, Mat("#ffffff", 0.25, em=0.92), 0.070, 1.488, 0.007, 1.02); letters(m, "BANK", "bold", 0.052, zt - 0.003, Mat(HY, 0.25, em=0.9), 0.070, 1.427, 0.005, 1.55); gland(m, zb)

# ---------------------------------------------------------------- Bereke: пилон с козырьком, плавная консоль
def bereke(m):
    WH = Mat("#eef2f3", 0.30, 0, 3); GF = Mat("#353d44", 0.34, 0, 1); GF2 = Mat("#262c31", 0.36, 0, 3); zb = -0.40; w = 0.290; m.g = 1; feet(m, (-0.23, 0.23), (-0.34, 0.16), 0.03); m.box(-0.27, 0.27, 0.022, 0.066, zb + 0.02, 0.215, GF2, 0.002, "", 0.12)
    low = [(0.235, 0.064), (0.240, 0.560)]; body(m, low, zb + 0.004, -w, w, GF, 0.018, 4, top=False)
    y = np.linspace(0, 1, 13); con = [(0.240 + 0.160 * (0.5 - 0.5 * math.cos(PI * t)), 0.560 + 0.165 * t) for t in y] + [(0.400, 0.775), (0.394, 0.792), (0.380, 0.802)]; up = [(0.200, 0.872), (0.176, 0.886), (0.166, 0.905), (0.070, 1.345), (0.060, 1.365)]; fr = con + up; n = len(con)
    body(m, fr, zb, -w - 0.006, w + 0.006, WH, 0.020, 5, 0.05, {n - 1: GF, n + 2: GF}, WH, smooth=False)
    for s in (-1, 1):                                                             # боковая лента: от зелёного к голубому
        x = s * (w + 0.0062); u0, v0, u1, v1 = R["grad"]; t = np.linspace(0, 1, 14); c0 = np.stack([-0.36 + 0.36 * t, 0.62 + 0.66 * t ** 1.6], 1); G = np.stack([np.stack([np.full(14, x + s * 0.0006), c0[:, 1] + d, c0[:, 0]], 1) for d in (-0.030, 0.030)], 0); U = np.stack([np.stack([u0 + (u1 - u0) * t, np.full(14, (v0 + v1) / 2)], 1)] * 2, 0); m.grid(G, Mat("#ffffff", 0.3), U); m.N[-1] = np.tile([s, 0, 0.0], (28, 1))
        with m.push(mov(s * w, 0.16, -0.14), rot("y", s * PI / 2)): vents(m, -0.12, 0.12, 0, 11, s)
    with m.push(on(low[0], low[1], 0.0)):
        seam(m, -0.255, 0.255, 0.030, 0.470); lock(m, 0.200, 0.300, False); m.slab(0.200, 0.330, 0.026, 0.130, 0.010, -0.001, 0.006, GF2, 0.002); m.tube(fillet([(0.200, 0.375, 0.004), (0.200, 0.375, 0.030), (0.200, 0.285, 0.030), (0.200, 0.285, 0.004)], 0.012, 5), 0.0055, ST, 10); m.rect((-0.250, 0.474, 0.0006), (0.50, 0, 0), (0, 0.005, 0), Mat("#ffffff", 0.3, em=0.45), None, R["grad"]); lab(m, "st_inv", -0.185, 0.080, 0.080, 0.0376)
    m.g = 2
    with m.push(on(con[12], con[13])): m.rect((-0.270, -0.0035, 0.0006), (0.54, 0, 0), (0, 0.007, 0), Mat("#ffffff", 0.3, em=0.55), None, R["grad"])
    with m.push(on(fr[n - 1], fr[n])):
        epp(m, 0.060, 0.004, GF2); check(m, -0.190, 0.040, "b", False); cash(m, -0.165, -0.044, 0.190, "#48c8f8", "b", GF2, None, 0.054); lab(m, "l_cashb", -0.165, -0.0835, 0.100, 0.0174); contactless(m, 0.232, 0.030, "b", 0.052, "#48c8f8")
    with m.push(on(fr[n + 2], fr[n + 3])):
        screen(m, "s_b", 0.0, 0.040, 0.350, 0.2604, GL, 0.022, 0.012, 0.006); fdk(m, -0.224, 0.030, 0.220, Mat("#e4e8ea", 0.3, 0, 3)); fdk(m, 0.224, 0.030, 0.220, Mat("#e4e8ea", 0.3, 0, 3)); card(m, 0.205, -0.176, "#40c0f8", "b", False, 0.100); lab(m, "l_cardb", 0.105, -0.176, 0.080, 0.0207); lab(m, "st_b", -0.215, -0.172, 0.100, 0.0607); cash(m, -0.045, -0.176, 0.180, "#48e080", "b", GF2, None, 0.054); lab(m, "l_inb", -0.045, -0.139, 0.090, 0.0157); camera(m, 0.0, 0.205); mirror(m, 0.255, 0.196, 0.022); lab(m, "st_cam", -0.225, 0.198, 0.075, 0.0232)
    m.g = 3; zt = 0.285; m.box(-0.075, 0.075, 1.360, 1.420, -0.30, 0.03, GF, 0.004); cx, cy, cw, ch = 0, 1.505, 0.640, 0.190                                      # козырёк шире корпуса, лицо скруглено
    m.sweep(cx, cy, cw, ch, 0.050, [(0.06, -0.330), (0.010, -0.330), (0.003, -0.327), (0, -0.320), (0, zt - 0.010), (0.003, zt - 0.003), (0.010, zt)], WH, 9, long=0.08); m.slab(cx, cy, cw - 0.018, ch - 0.018, 0.042, zt - 0.004, zt + 0.0006, Mat("#ffffff", 0.2, em=0.62), 0.001, None, 9); m.rect((-0.23, cy - ch / 2 - 0.0005, -0.20), (0.46, 0, 0), (0, 0, 0.44), Mat("#ffffff", 0.4, em=0.55), 0.06, None, (0, -1, 0))
    m.slab(-0.238, cy, 0.112, 0.118, 0.012, zt, zt + 0.0016, T.t(e=0.62), 0.0004, R["m_b"], 4, Mat("#ffffff", 0.25, em=0.70)); letters(m, "Bereke Bank", "black", 0.078, zt, Mat(BD, 0.3), 0.062, cy - 0.027, 0.005, 1.0); gland(m, zb)

# ---------------------------------------------------------------- Kaspi: цельный красный корпус, большой вертикальный экран
def kaspi(m):
    RD = Mat(KR, 0.20, 0, 3); WH = Mat("#f4f4f5", 0.24, 0, 3); BK = Mat("#17181a", 0.30, 0, 3); zb = -0.40; w = 0.290; m.g = 1; m.box(-0.245, 0.245, 0.0, 0.052, zb + 0.03, 0.235, BK, 0.003, "", 0.12)
    fr = [(0.290, 0.050), (0.300, 0.060), (0.330, 0.690), (0.330, 0.700), (0.180, 0.782), (0.172, 0.796), (0.055, 1.362), (0.052, 1.376), (0.052, 1.588), (0.040, 1.600)]; body(m, fr, zb, -w, w, RD, 0.045, 8, 0.05, None, RD)
    m.rect((-0.24, 0.0500, zb + 0.03), (0.48, 0, 0), (0, 0, 0.66), BK, None, None, (0, -1, 0))
    with m.push(on(fr[1], fr[2], 0.0)):                                          # низ: белая вставка выдачи, дверца с замком
        seam(m, -0.225, 0.225, 0.030, 0.430, 0, 0.002, Mat("#8a1c14", 0.6)); lock(m, 0.180, 0.300, False); lab(m, "st_inv", -0.150, 0.075, 0.080, 0.0376); lab(m, "m_k", -0.150, 0.330, 0.105, 0.105, 0.0, Mat("#ffffff", 0.24, 0, 3))
        m.slab(0, 0.540, 0.440, 0.150, 0.030, -0.001, 0.010, WH, 0.004, None, 8); m.push(mov(0, 0, 0.010)); cash(m, 0, 0.527, 0.330, "#ffffff", "k", BK, None, 0.074); lab(m, "l_cashk", -0.105, 0.588, 0.115, 0.020); lab(m, "l_ink", 0.105, 0.588, 0.115, 0.020); m.pop()
    m.g = 2
    with m.push(on(fr[3], fr[4])):
        m.slab(0, 0, 0.510, 0.160, 0.022, -0.001, 0.005, WH, 0.003, None, 7); m.push(mov(0, 0, 0.005)); epp(m, -0.055, -0.006, BK, 0.94); contactless(m, 0.190, 0.014, "k", 0.070, "#ffffff"); m.pop()
    with m.push(on(fr[5], fr[6])):
        m.slab(0, 0.004, 0.500, 0.545, 0.030, -0.001, 0.005, WH, 0.003, None, 8); m.push(mov(0, 0, 0.005)); screen(m, "s_k", -0.060, 0.020, 0.330, 0.462, GL, 0.014, 0.014, 0.005); card(m, 0.188, 0.100, "#ff5a48", "k", True, 0.092); check(m, 0.188, -0.020, "k", True); lab(m, "st_k", 0.188, -0.120, 0.088, 0.0534); lab(m, "st_cam", 0.188, -0.190, 0.080, 0.0248); camera(m, 0.188, 0.230); m.pop()
    with m.push(on(fr[7], fr[8])):
        m.slab(0, 0, 0.500, 0.176, 0.028, -0.001, 0.006, Mat("#f4402e", 0.18, em=0.50), 0.003, None, 8, Mat("#f4402e", 0.18, em=0.50)); m.slab(-0.170, 0, 0.128, 0.128, 0.064, 0.004, 0.009, Mat("#ffffff", 0.2, em=0.8), 0.001, R["m_k"], 12, Mat("#ffffff", 0.2, em=0.88)); letters(m, "kaspi bank", "black", 0.074, 0.006, Mat("#ffffff", 0.2, em=0.95), 0.072, -0.019, 0.006, 1.0)
    for s in (-1, 1):
        with m.push(mov(s * w, 0.18, -0.16), rot("y", s * PI / 2)): vents(m, -0.10, 0.10, 0, 9, s)
        with m.push(mov(s * w, 1.10, -0.13), rot("y", s * PI / 2)): letters(m, "kaspi bank", "black", 0.070, 0, Mat("#ffffff", 0.3), 0, 0, 0.0012)
    gland(m, zb)

for name, fn in (("atm_halyk", halyk), ("atm_bereke", bereke), ("atm_kaspi", kaspi)):
    if "--one" in sys.argv and sys.argv[sys.argv.index("--one") + 1] != name: continue
    m = Mesh(A.white); fn(m); P, N, U, At, F, G = m.cat(); print(name, "граней", len(F), "вершин", len(P), "габарит", np.round(P.min(0), 3), np.round(P.max(0), 3), "по меткам", m.tally(), flush=True); alb = At[:, :3] * A.sample(U)
    if NOB: led, ao = np.zeros((len(P), 3)), np.ones(len(P))
    else: led, ao = shop_bake.bake(P, N, At, F, alb, -0.42, 24 if FAST else 160, 24 if FAST else 96); print("  подсветка макс", round(float(led.max()), 3), "затенение среднее", round(float(ao.mean()), 3), flush=True)
    led = np.where(At[:, 6:7] > 0, 0, led); q = weld(P, N, U, At, F, np.hstack([np.clip(led, 0, 1), ao[:, None]])); save("%s/%s.bin" % (BIN, name), [("body", q[0], q[1], q[2], q[3], q[5], q[4])]); print("  после сварки вершин", len(q[0]), flush=True)
