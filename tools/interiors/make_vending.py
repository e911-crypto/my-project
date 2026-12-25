"""Торговые автоматы «СНЕКИ» и «НАПИТКИ» (0,86 × 1,83 × 0,72 м): корпус, дверь с рамой и петлями, витрина с полками, спиралями и товаром, панель оплаты,
лоток выдачи, решётка, ножки. Эталон — снимок холла АБК. Запуск: python3 make_vending.py <папка картинок> <папка .bin> [--fast]
Дальше: scripts/dev/zz_shop_pack.gd → assets/shop/vend_snack.res, vend_drink.res; в игре — scripts/world/vending_machine.gd."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from shop_mesh import *
from shop_atlas import *
import shop_bake
OUT, BIN = sys.argv[1], sys.argv[2]; FAST = "--fast" in sys.argv; NOB = "--nobake" in sys.argv; rng = np.random.default_rng(11)
W, H, D = 0.86, 1.83, 0.72; ZB = -0.36; ZD = 0.297; ZF = 0.345                      # зад корпуса, стык с дверью, лицо двери
XS = 0.205                                                                         # стык двери витрины и панели оплаты
# ---------------------------------------------------------------- картинки
A = Atlas(2048)
CH = [("ХРУМ-ТАУ", "сметана и лук", "#1f8f3a", "#0b4f24", "#ffe04a", (240, 186, 78), "chip"), ("SOLTAN", "сыр", "#e08a00", "#c22a10", "#fff0a0", (244, 180, 60), "chip"), ("ДАЛА", "паприка", "#c81e1e", "#7a0c14", "#ffcf3a", (238, 160, 60), "chip"),
      ("ЧИП-ЧАП", "краб", "#e05414", "#f29a1c", "#ffffff", (246, 196, 92), "ring"), ("БОРАН", "соль", "#1c62b8", "#0a2f66", "#bfe6ff", (244, 200, 104), "chip"), ("ЖАРМА", "кукурузные", "#f0b400", "#d87a00", "#7a1a10", (250, 206, 60), "crouton")]
for i, (b, f, a, c, e, it, pc) in enumerate(CH): A.put("ch%d" % i, pack_chips(250, 342, b, f, a, c, e, it, 10 + i, pic=pc, sub="кукурузные снеки" if pc != "chip" else "картофельные чипсы"))
SM = [("Сухарёк", "бородинский", "#3a2417", "#7a4a22", "#f0c050", (150, 96, 50), "crouton"), ("ПОЛЁТ", "фиолетовый изюм", "#4b2a86", "#241048", "#f0b0ff", (96, 52, 70), "nut"), ("ЖАҢҒАҚ", "арахис солёный", "#1a1d22", "#3a3f46", "#f2b21a", (206, 146, 84), "nut"), ("ТАРЫ", "семечки", "#1b1b1b", "#4a4f55", "#e8e8e8", (110, 96, 84), "nut"), ("ОТ-ОТ", "острый сыр", "#a01414", "#e0561c", "#ffe04a", (226, 140, 50), "ring"), ("БАДАМ", "миндаль", "#d8c8a0", "#b08a50", "#5a2a12", (190, 116, 58), "nut")]
for i, (b, f, a, c, e, it, pc) in enumerate(SM): A.put("sm%d" % i, pack_chips(190, 262, b, f, a, c, e, it, 30 + i, tcol="#ffffff" if i != 5 else "#5a2a12", pic=pc, sub="к чаю" if i == 5 else "снеки", wt="50 г"))
BR = [("АЛТАУ", "шоколад, орех", "#6b2413", "#a33a1c", "#f2b21a", "#ffffff"), ("КАРАМЕЛЬ", "вафля", "#c98a1a", "#f0c85a", "#7a1c10", "#5a1a08"), ("Молочный", "батончик", "#1d58a8", "#4a9ae0", "#ffffff", "#ffffff"), ("NAR", "гранат", "#8a0f2c", "#d02a50", "#f7d0d8", "#ffffff"), ("КОКОС", "в шоколаде", "#0f7f86", "#48c0c0", "#ffffff", "#ffffff"), ("ҚАРА", "тёмный шоколад", "#151515", "#4a3a30", "#c9a24a", "#e8cf8a")]
for i, (b, f, a, c, e, t) in enumerate(BR): A.put("br%d" % i, pack_bar(120, 262, b, f, a, c, e, 50 + i, t))
BT = [("KÓKSU", "вода питьевая", "#0b63b0", "#2ea3e0", "#ffffff", "peak"), ("АЛМА", "яблоко", "#2f8f1e", "#8cc63a", "#e2f27a", "fruit"), ("ШӘРБАТ", "апельсин", "#e06a00", "#f8a820", "#ff7a00", "fruit"), ("DALA COLA", "классическая", "#b01018", "#7a0a10", "#ffffff", "wave"), ("КӨК ШАЙ", "зелёный чай", "#0f6a4a", "#58b070", "#f2e060", "wave"), ("ЖИДЕК", "вишня", "#8a0f2c", "#d83a5a", "#ffb0c0", "fruit"), ("ЛИМОНАД", "дюшес", "#c8c000", "#7ab81a", "#fff6a0", "fruit"), ("ТҰЗ-СУ", "минеральная", "#1b7f86", "#c8ecec", "#0a4a60", "peak")]
for i, (b, f, a, c, e, k) in enumerate(BT): A.put("bt%d" % i, label_wrap(420, 116, b, f, a, c, e, 70 + i, kind=k))
CN = [("TURBO 7", "энергетический", "#101418", "#30383f", "#e4d020", "bolt"), ("DALA COLA", "классическая", "#b01018", "#7a0a10", "#ffffff", "wave"), ("ЛИМОНАД", "дюшес", "#c8c000", "#5aa81a", "#fff6a0", "fruit"), ("ТОНИК", "горький", "#e8eef2", "#a8c0d0", "#1c62b8", "wave")]
for i, (b, f, a, c, e, k) in enumerate(CN): A.put("cn%d" % i, label_wrap(420, 200, b, f, a, c, e, 90 + i, kind=k, tcol="#ffffff" if i != 3 else "#12407a"))
PR = {}
def price(m, r, c, n): k = "%d%d%d" % (m, r, c); PR.setdefault(k, tag(84, 40, "%d%d" % (r + 1, c + 1), str((350, 400, 450, 500, 550, 600, 650, 750)[(r * 3 + c * 5 + m) % 8]), (r * 7 + c * 3 + m) % 11 == 0)); A.put("pr" + k, PR[k]) if ("pr" + k) not in [t[0] for t in A.todo] else None; return "pr" + k
for m in (0, 1): [price(m, r, c, 0) for r in range(6) for c in range(7)]
for k in "1234567890": A.put("k" + k, key(72, 72, k))
A.put("kC", key(72, 72, "C", "сброс")); A.put("kB", key(72, 72, "ОК", None)); A.put("st1", sticker(260, 132, "КАК КУПИТЬ", ["1. Внесите деньги", "2. Наберите номер", "3. Заберите товар"], qr=True)); A.put("st2", sticker(260, 150, "ОБСЛУЖИВАНИЕ", ["Автомат № 0417", "Мастер: вн. 20-31", "Сдача — монетами", "Возврат — диспетчер АБК"]))
A.put("st3", sticker(260, 150, "ОБСЛУЖИВАНИЕ", ["Автомат № 0418", "Мастер: вн. 20-31", "Температура +5 °C", "Возврат — диспетчер АБК"])); A.put("plate", sticker(200, 90, "ТА-6 СНЕК", ["220 В  50 Гц  0,45 кВт", "Зав. № 260417  2026 г."], "#c9cdd0"))
def scr(w, h, kind):
    im = grad(w * SS, h * SS, "#0a3c86", "#2f8fe8"); X, Y = im.size
    if kind == "card": d = ImageDraw.Draw(im); [d.arc((X * 0.30 - r, Y * 0.36 - r, X * 0.30 + r, Y * 0.36 + r), -48, 48, fill=(255, 255, 255), width=int(X * 0.045)) for r in (X * 0.16, X * 0.28, X * 0.40)]; text(im, (X / 2, Y * 0.72), "Приложите\nкарту", "bold", X * 0.13, "#ffffff")
    else: im = grad(X, Y, "#9fc4d8", "#b8d8e6"); text(im, (X * 0.04, Y * 0.30), "ВЫБЕРИТЕ ТОВАР" if kind == 0 else "НАПИТКИ  +5°C", "mono", Y * 0.34, "#10202c", anchor="lm"); text(im, (X * 0.04, Y * 0.72), "КРЕДИТ:    0 ТГ", "mono", Y * 0.34, "#10202c", anchor="lm")
    return im.resize((w, h), Image.LANCZOS)
A.put("scr", scr(120, 150, "card")); A.put("lcd0", scr(230, 60, 0)); A.put("lcd1", scr(230, 60, 1))
def lab(w, h, t, bg="#0d0f12", fg="#e6eaec", k="bold", arrow=None):
    im = Image.new("RGB", (w * SS, h * SS), bg); text(im, (w * SS / 2, h * SS * (0.5 if not arrow else 0.3)), t, k, fit(k, t, w * SS * 0.92, h * SS * (0.5 if not arrow else 0.26)), fg)
    if arrow: d = ImageDraw.Draw(im); X, Y = im.size; d.polygon([(X * 0.5, Y * 0.95), (X * 0.36, Y * 0.68), (X * 0.64, Y * 0.68)], fill=rgb(fg)); d.rectangle((X * 0.45, Y * 0.5, X * 0.55, Y * 0.7), fill=rgb(fg))
    return im.resize((w, h), Image.LANCZOS)
A.put("l_cup", lab(150, 28, "ВОЗВРАТ МОНЕТ")); A.put("l_bill", lab(170, 26, "200 · 500 · 1000 · 2000 ₸", "#c4c8cb", "#14181c", "dv")); A.put("l_coin", lab(110, 24, "МОНЕТЫ", "#c4c8cb", "#14181c")); A.put("l_ret", lab(60, 22, "СБРОС", "#c4c8cb", "#14181c"))
sl = Image.new("RGB", (72, 288), "#70757a"); q = ImageDraw.Draw(sl); [q.rounded_rectangle((26, 8 + i * 24, 46, 21 + i * 24), 4, fill=(14, 15, 17)) for i in range(12)]; A.put("slots", sl); A.pack(); R = A.R
os.makedirs(OUT, exist_ok=True); os.makedirs(BIN, exist_ok=True); A.im.save(OUT + "/vend_atlas.png"); detail_maps(OUT)
# ---------------------------------------------------------------- материалы
PB = Mat("#35373b", 0.42, 0, 1); PBD = Mat("#2f3237", 0.36, 0, 1); PL = Mat("#2a2c30", 0.32, 0, 3); GL = Mat("#121316", 0.12); RB = Mat("#0c0c0d", 0.85); AL = Mat("#b4b8bc", 0.36, 1.0, 3); ZN = Mat("#c4c8cc", 0.26, 1.0); CR = Mat("#d4d7da", 0.12, 1.0); INN = Mat("#5b6066", 0.55, 0.0, 1); SH = Mat("#a9aeb3", 0.45, 0.0, 1); RAIL = Mat("#d9dcde", 0.4, 0, 3); LED = Mat("#ffffff", 0.5, em=1.0); T = Mat("#ffffff", 0.45); TG = Mat("#ffffff", 0.18); FO = Mat("#ffffff", 0.30, 0.0, 2); CAN = Mat("#ffffff", 0.24, 0.35); DK = Mat("#050506", 0.7)
VX0, VX1, VY0, VY1 = -0.392, 0.168, 0.628, 1.782                                      # проём витрины
LVL = {0: [0.664 + i * 0.188 for i in range(6)], 1: [0.664, 0.914, 1.158, 1.372, 1.586]}

def spiral(m, x, y, r, pitch, n, z1, w=0.0016, k0=0):
    """Проволочная спираль: виток стоит между товаром, подача вперёд — внизу витка."""
    k = 11; t = np.arange(k0 * k, n * k + 1); a = t / k * 2 * PI; f = (t / k) % 1.0; s = np.where(f < 0.5, np.clip(f / 0.17, 0, 1) * 0.5, 1 - np.clip((1 - f) / 0.17, 0, 1) * 0.5); z = z1 - (np.floor(t / k) + s) * pitch; m.tube(np.stack([x + r * np.sin(a), y + r * (1 - np.cos(a)) + w, z], 1), w, ZN, 3, caps=False)

def bottle(m, x, y, z, i, kind, lod, ry):
    """Бутылка 0,5 л: дно, пояски, этикетка, плечо, горлышко с кольцом и крышкой; напиток виден сквозь пластик."""
    liq = ("#8fc4de", "#a8c93a", "#e8720c", "#1c0804", "#a8901c", "#8a0c1c", "#c4cc30", "#9fd0d0")[i]; cap = ("#1c62b8", "#2f8f1e", "#e06a00", "#b01018", "#0f6a4a", "#8a0f2c", "#e0d010", "#1b7f86")[i]; seg = (16, 9, 6)[lod]; r = 0.0315; LQ = Mat(liq, 0.10, 0, 4); PET = Mat(mix_(liq, 0.35), 0.08, 0, 4); CP = Mat(cap, 0.35, 0, 3); L_ = "bt%d" % i
    if lod == 0:
        pr = [(0, 0.004), (0.020, 0.004), (0.0235, 0), (r - 0.003, 0.004), (r, 0.012), (r, 0.036), (r - 0.0018, 0.042), (r, 0.048), (r, 0.069), (r, 0.121), (r, 0.138), (0.0285, 0.154), (0.0215, 0.171), (0.0142, 0.184), (0.0122, 0.193), (0.0158, 0.1935), (0.0158, 0.1955), (0.0140, 0.196), (0.0140, 0.2085), (0.0128, 0.210), (0, 0.210)]
        lb = 8; top = {k: PET for k in range(12, 16)}; cp = {k: CP for k in range(16, 19)}
    elif lod == 1: pr = [(0, 0), (r - 0.003, 0), (r, 0.012), (r, 0.068), (r, 0.069), (r, 0.121), (r, 0.138), (0.0215, 0.171), (0.0125, 0.186), (0.0125, 0.193), (0.0145, 0.194), (0.0145, 0.210), (0, 0.210)]; lb = 4; top = {7: PET, 8: PET}; cp = {k: CP for k in (9, 10, 11)}
    else: pr = [(r, 0.004), (r, 0.069), (r, 0.121), (r, 0.138), (0.0135, 0.186), (0.0140, 0.210), (0, 0.210)]; lb = 1; top = {}; cp = {4: CP, 5: CP}
    h = 1.0
    with m.push(mov(x, y, z), rot("y", ry)): m.lathe(pr, LQ, seg, {lb: R[L_]}, 40, {**top, **cp, lb: Mat("#ffffff", 0.32)})
def mix_(c, t): c = np.array(rgb(c)) * (1 - t) + 235 * t; return "#%02x%02x%02x" % tuple(int(v) for v in c)
def can(m, x, y, z, i, lod, ry):
    seg = (20, 12, 8)[lod]; r = 0.0331 * 0.93; pr = [(0, 0.004), (0.022, 0.004), (0.0245, 0), (0.0275, 0.005), (r, 0.013), (r, 0.104), (0.0275, 0.114), (0.0268, 0.1165), (0.0278, 0.1185), (0.0258, 0.1190), (0.0248, 0.1150), (0, 0.1150)] if lod == 0 else [(0.0245, 0), (r, 0.013), (r, 0.104), (0.027, 0.117), (0.0248, 0.1150), (0, 0.1150)]; lb = 4 if lod == 0 else 1; ZA = Mat("#c9cdd0", 0.22, 0.9)
    with m.push(mov(x, y, z), rot("y", ry)):
        m.lathe(pr, ZA, seg, {lb: R["cn%d" % i]}, 40, {lb: CAN})
        if lod == 0: m.box(-0.006, 0.006, 0.1155, 0.1168, -0.004, 0.016, ZA, 0.0004)

def goods(m, kind, r, y):
    """Товар полки: ряды вглубь, местами неполные; ближние — подробнее дальних."""
    x0, x1 = VX0 + 0.012, VX1 - 0.012
    if kind == 0:
        big = r in (0, 4, 5); n = 4 if big else 6 if r in (1, 3) else 7; cw = (x1 - x0) / n
        for c in range(n):
            xc = x0 + (c + 0.5) * cw; br = not big and r == 2 or (r == 1 and c > 2) or (r == 3 and c < 3); pitch = 0.058 if big else 0.040 if not br else 0.034; nn = int(0.36 / pitch); have = max(1, nn - int(rng.choice([0, 0, 1, 2, 3, 5]))); have = 0 if (r, c) in ((3, 4),) else have; z1 = 0.196
            if big: w, h, t, nm = 0.126, 0.166 if r else 0.158, 0.046, "ch%d" % ((c + (r - 4) * 3 + 6) % 6 if r else (c * 2 + 1) % 6)
            elif br: w, h, t, nm = min(0.062, cw - 0.008), 0.132, 0.024, "br%d" % ((c + r) % 6)
            else: w, h, t, nm = min(0.084, cw - 0.007), 0.128, 0.032, "sm%d" % ((c + r * 2) % 6)
            rs = min(cw * 0.42, 0.040 if big else 0.032); m.g = 21; sp = lambda a_, b_: spiral(m, xc, y + 0.002, rs, pitch, b_, z1 + 0.012, k0=a_) if b_ > a_ else None; sp(0, min(3, nn + 1)); sp(max(3, have), nn + 1); m.g = 20
            for k in range(have):
                lod = 0 if k == 0 else 1 if k == 1 else 2; nu, nv = ((12, 11), (6, 5), (4, 3))[lod]; nu, nv = (nu, nv) if big else (max(4, nu - 3), max(3, nv - 3)); (f, b), U, Vv = bag(w, h, t, nu, nv, rng); u0, v0, u1, v1 = R[nm]; uv = np.stack([u0 + (u1 - u0) * U, v1 + (v0 - v1) * Vv], -1); lean = -rng.uniform(0.10, 0.20) if big else -rng.uniform(0.06, 0.15); tint = 1 + rng.uniform(-0.05, 0.05)
                with m.push(mov(xc + rng.uniform(-0.003, 0.003), y + 0.0055, z1 - pitch * (k + 0.45) + rng.uniform(-0.003, 0.003) + (0.010 if big else 0.004)), rot("y", rng.uniform(-0.07, 0.07)), rot("z", rng.uniform(-0.025, 0.025)), rot("x", lean)): m.grid(f, FO, uv, tint); m.grid(b, FO, uv[:, ::-1], tint, flip=True) if lod < 1 else None
    else:
        cans = r == 2; n = 7 if not cans else 7; cw = (x1 - x0) / n; pat = {0: (0, 0, 7, 7, 1, 0, 6), 1: (3, 3, 5, 1, 1, 6, 4), 2: (0, 0, 1, 1, 2, 2, 3), 3: (2, 2, 4, 4, 1, 3, 5), 4: (5, 2, 3, 3, 1, 1, 6)}[r]
        for c in range(n):
            xc = x0 + (c + 0.5) * cw; have = max(1, 6 - int(rng.choice([0, 0, 0, 1, 2, 3]))); pitch = 0.0672; have = 0 if (r, c) == (3, 6) else have
            for k in range(have):
                lod = 0 if k == 0 else 1 if k == 1 else 2; ry = rng.uniform(-0.45, 0.45) - PI / 2 * 0 + (0 if rng.random() < 0.8 else rng.uniform(-1.2, 1.2)); z = 0.178 - pitch * k + rng.uniform(-0.002, 0.002)
                (can if cans else bottle)(m, xc + rng.uniform(-0.001, 0.001), y + 0.0035, z, pat[c], *((lod, ry + QB) if cans else (0, lod, ry + QB)))
QB = PI / 2                                                                       # середина лица этикетки (u = 0,25) — к смотрящему

def inset(q, k=1.2 / 2048): sx, sy = k * np.sign(q[2] - q[0]), k * np.sign(q[3] - q[1]); return (q[0] + sx, q[1] + sy, q[2] - sx, q[3] - sy)
def machine(kind):
    m = Mesh(A.white); g = Mesh(A.white)
    # корпус
    m.g = 1; m.box(-0.43, 0.43, 0.075, H, ZB, 0.285, PB, 0.005, "f", 0.09)
    m.box(-0.426, 0.426, 0.079, H - 0.004, 0.2845, ZD, RB, 0.001, "bf"); m.sweep(0, (H + 0.075) / 2, W, H - 0.075, 0.005, [(0, 0.2849), (0.006, 0.2849)], PB)
    for x in (-0.37, 0.37):                                                       # ножки, поперечины
        m.box(x - 0.03, x + 0.03, 0.058, 0.076, -0.31, 0.25, PB, 0.002)
        for z in (-0.27, 0.215): m.push(mov(x, 0, z)); m.lathe([(0, 0), (0.021, 0), (0.023, 0.003), (0.022, 0.010), (0.010, 0.014), (0.0062, 0.014), (0.0062, 0.040), (0.0125, 0.040), (0.0125, 0.050), (0.0062, 0.050), (0.0062, 0.062)], PL, 16, crease=30, mats={k: ZN for k in range(4, 10)}); m.pop()
    for s in (-1, 1):                                                             # боковые стенки: отбортовка, винты
        for y in (0.13, 0.95, 1.77): [m.cyl((s * 0.430, y, z), (s * 0.4316, y, z), 0.0048, PL, 10, 0.0006) for z in (-0.33, 0.255)]
    for y in (0.12, 0.96, 1.79): m.cyl((-0.4335, y - 0.022, 0.291), (-0.4335, y + 0.022, 0.291), 0.0050, PL, 10); m.box(-0.4322, -0.4295, y - 0.022, y + 0.022, 0.268, 0.320, PB, 0.0008)      # петли двери
    for i in range(9): m.box(-0.4312, -0.4296, 0.16 + i * 0.013, 0.166 + i * 0.013, -0.24, -0.02, DK, 0.0004); m.box(0.4296, 0.4312, 0.16 + i * 0.013, 0.166 + i * 0.013, -0.24, -0.02, DK, 0.0004)
    # дверь витрины
    y0, y1 = 0.080, 1.826; dh = [(VX0, VX1, VY0, VY1), (-0.372, 0.148, 0.238, 0.462), (-0.36, 0.14, 0.100, 0.186)]; x0, x1 = -0.429, XS - 0.0015; e = 0.004
    m.g = 2; m.sweep((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, 0.006, [(0.003, ZD), (0, ZD + 0.002), (0, ZF - 0.003), (0.0012, ZF - 0.0012), (e, ZF)], PBD, 3, long=0.12); m.holed(x0 + e, x1 - e, y0 + e, y1 - e, ZF, dh, PBD, 0.045)
    # панель оплаты
    px0, px1 = XS + 0.0015, 0.429; pc = (px0 + px1) / 2; cup = (pc - 0.034, pc + 0.034, 0.345, 0.425); m.g = 3
    m.sweep(pc, (y0 + y1) / 2, px1 - px0, y1 - y0, 0.006, [(0.003, ZD), (0, ZD + 0.002), (0, ZF - 0.003), (0.0012, ZF - 0.0012), (e, ZF)], PBD, 3, long=0.12); m.holed(px0 + e, px1 - e, y0 + e, y1 - e, ZF, [cup], PBD, 0.035); m.g = 4
    # камера витрины
    cx0, cx1, cy0, cy1, cz0, cz1 = VX0 - 0.010, VX1 + 0.010, VY0 - 0.012, VY1 + 0.012, -0.235, ZF - 0.012; m.well(cx0, cx1, cy0, cy1, cz0, cz1, INN, 0.035)
    for x in (cx0 + 0.0008, cx1 - 0.0008):
        for zc in (-0.17, 0.12):                                                  # перфорированные стойки полок
            s = 1 if x < 0 else -1
            for j in range(4): h4 = (cy1 - cy0) / 4; m.rect((x + s * 0.004, cy0 + j * h4, zc + 0.014 * s), (0, 0, -0.028 * s), (0, h4, 0), T, None, R["slots"], (s, 0, 0)); 
            m.box(min(x, x + s * 0.004), max(x, x + s * 0.004), cy0, cy1, zc - 0.0145, zc + 0.0145, SH, 0.0005, "lr")
    # светодиодные полосы по бокам и сверху
    for s, x in ((1, cx0 + 0.002), (-1, cx1 - 0.002)):
        a0, a1 = sorted((x, x + s * 0.006)); m.box(a0, a1, VY0 + 0.012, VY1 - 0.012, 0.262, 0.290, AL, 0.0008); n = 12; b = np.linspace(-0.2, PI + 0.2, 7); Pp = np.stack([np.stack([x + s * (0.006 + 0.0065 * np.sin(b)), np.full(7, y), 0.276 + 0.011 * np.cos(b)], 1) for y in np.linspace(VY0 + 0.016, VY1 - 0.016, 26)]); m.grid(Pp, LED, flip=False); P_ = m.N[-1]; sg = np.sign((P_[:, 0] * s).mean()); m.N[-1] = P_ * sg
    # полки
    for r, y in enumerate(LVL[kind]):
        m.g = 10; m.box(cx0 + 0.004, cx1 - 0.004, y - 0.0015, y, -0.215, 0.214, SH, 0.0004, "b", 0.045); m.box(cx0 + 0.004, cx1 - 0.004, y - 0.013, y - 0.0016, 0.196, 0.212, SH, 0.0006, "b")
        for s, x in ((1, cx0 + 0.004), (-1, cx1 - 0.004)): m.box(min(x, x + s * 0.0014), max(x, x + s * 0.0014), y, y + 0.028, -0.215, 0.214, SH, 0.0003, "", 0.06)
        n = ({0: 4, 1: 6, 2: 7, 3: 6, 4: 4, 5: 4}[r]) if kind == 0 else 7; a, b_ = VX0 + 0.012, VX1 - 0.012; cw = (b_ - a) / n
        for c in range(1, n): x = a + c * cw; m.box(x - 0.0006, x + 0.0006, y, y + (0.040 if kind == 0 else 0.030), -0.20, 0.205, SH, 0.0002, "bd")
        with m.push(mov(0, y - 0.012, 0.2165), rot("x", -0.22)):                  # ценникодержатель
            m.box(cx0 + 0.006, cx1 - 0.006, -0.016, 0.017, -0.003, 0, RAIL, 0.0008); m.box(cx0 + 0.006, cx1 - 0.006, -0.016, -0.0125, 0, 0.0022, RAIL, 0.0005); m.box(cx0 + 0.006, cx1 - 0.006, 0.0135, 0.017, 0, 0.0022, RAIL, 0.0005)
            for c in range(n): xc = a + (c + 0.5) * cw + rng.uniform(-0.004, 0.004); w = min(0.052, cw - 0.012); m.rect((xc - w / 2, -0.0118, 0.0007), (w, 0, 0), (0, 0.0247, 0), T, None, R["pr%d%d%d" % (kind, r, c)])
        m.g = 20; goods(m, kind, r, y); m.g = 10
        if kind: [m.box(a + (c + 0.5) * cw - 0.003, a + (c + 0.5) * cw + 0.003, y, y + 0.0032, -0.20, 0.205, ZN, 0.0006, "bd") for c in range(n)]
    m.g = 30
    # рама стекла и само стекло
    fr = lambda q: q.sweep((VX0 + VX1) / 2, (VY0 + VY1) / 2, VX1 - VX0 + 0.032, VY1 - VY0 + 0.032, 0.012, [(0, ZF - 0.0002), (0, ZF + 0.008), (0.0012, ZF + 0.0098), (0.003, ZF + 0.0105), (0.016, ZF + 0.0105), (0.0185, ZF + 0.0092), (0.0255, ZF - 0.001), (0.0262, ZF - 0.003), (0.0262, ZF - 0.014)], AL, 6, long=0.2); fr(m)
    m.sweep((VX0 + VX1) / 2, (VY0 + VY1) / 2, VX1 - VX0 - 0.0204, VY1 - VY0 - 0.0204, 0.003, [(0, ZF - 0.0045), (0.0022, ZF - 0.0045), (0.0032, ZF - 0.0062)], RB, 3)
    g.rect((VX0 + 0.008, VY0 + 0.008, ZF - 0.006), (VX1 - VX0 - 0.016, 0, 0), (0, VY1 - VY0 - 0.016, 0), Mat("#ffffff", 0.03), 0.09)
    # надпись
    word, col = (("СНЕКИ", "#f0a818"), ("НАПИТКИ", "#c9d6e2"))[kind]; m.push(mov(-0.112, 0.516, ZF)); m.raw(text3d(word, F_["black"], 0.093 if kind == 0 else 0.084, 0.0012, 0.0002, 4, 1.06), Mat(col, 0.38)); m.pop()
    # лоток выдачи: рама, ниша, откидная крышка
    x0, x1, y0, y1 = dh[1]; m.sweep((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0 + 0.030, y1 - y0 + 0.030, 0.016, [(0, ZF - 0.0002), (0, ZF + 0.006), (0.0025, ZF + 0.0085), (0.014, ZF + 0.0085), (0.0165, ZF + 0.006), (0.019, ZF - 0.004), (0.019, ZF - 0.030)], AL, 7); m.well(x0, x1, y0, y1, ZF - 0.16, ZF - 0.004, DK, 0.05, "lrdu"); m.rect((x0, y0, ZF - 0.16), (x1 - x0, 0, 0), (0, y1 - y0, 0), DK)
    with m.push(mov((x0 + x1) / 2, y1 - 0.012, ZF - 0.010), rot("x", 0.045)):
        w, h = x1 - x0 - 0.018, y1 - y0 - 0.022; m.slab(0, -h / 2, w, h, 0.010, -0.006, 0, PL, 0.0018, None, 5); m.sweep(0, -h / 2, w - 0.024, h - 0.024, 0.008, [(0, -0.0002), (0.0012, 0.0016), (0.0032, 0.0016), (0.0044, -0.0002)], PL, 5)
        for i in range(5): m.box(-w / 2 + 0.03, w / 2 - 0.03, -h + 0.024 + i * 0.0075, -h + 0.0275 + i * 0.0075, -0.0002, 0.0016, PL, 0.0008, "b")
        m.push(mov(0, -h * 0.47, -0.0002)); m.raw(text3d("ТОЛКАТЬ", F_["bold"], 0.052, 0.0022, 0.0006, 3, 1.1), PL.t(c="#3a3d42")); m.pop(); m.cyl((-w / 2 - 0.004, 0.004, -0.003), (w / 2 + 0.004, 0.004, -0.003), 0.0035, ZN, 10)
    # решётка вентиляции
    x0, x1, y0, y1 = dh[2]; m.well(x0, x1, y0, y1, ZF - 0.05, ZF, DK, 0.08)
    for i in range(7): 
        with m.push(mov((x0 + x1) / 2, y0 + 0.007 + i * 0.0122, ZF - 0.008), rot("x", 0.62)): m.box(x0 - (x0 + x1) / 2, x1 - (x0 + x1) / 2, -0.0008, 0.0008, -0.008, 0.008, PBD, 0.0004, "lr")
    for q in (-0.2, -0.02): m.box(q - 0.002, q + 0.002, y0, y1, ZF - 0.016, ZF - 0.012, PBD, 0.0005)
    # ---- панель оплаты: наклейки, клавиатура, экранчик, считыватель, приёмники, замок, сдача
    m.g = 40; st = lambda nm, cx, cy, w, h, z=ZF, mt=T: m.rect((cx - w / 2, cy - h / 2, z + 0.0007), (w, 0, 0), (0, h, 0), mt, 0.05, inset(R[nm]))
    st("st1", pc - 0.004, 1.752, 0.128, 0.065); st("st2" if kind == 0 else "st3", pc - 0.003, 1.662, 0.126, 0.073)
    m.slab(pc, 1.482, 0.150, 0.198, 0.008, ZF - 0.001, ZF + 0.0032, PL, 0.0012)
    for i, k in enumerate("123456789C0B"): kx, ky = pc + (i % 3 - 1) * 0.0455, 1.548 - (i // 3) * 0.0440; m.sweep(kx, ky, 0.0400, 0.0385, 0.005, [(0, ZF + 0.0030), (0, ZF + 0.0040), (0.0008, ZF + 0.0040), (0.0008, ZF + 0.0030)], DK, 3); m.slab(kx, ky, 0.0372, 0.0357, 0.0045, ZF + 0.002, ZF + 0.0078, PL, 0.0014, R["k" + k], 4, TG.t(r=0.28))
    m.slab(pc, 1.348, 0.150, 0.048, 0.005, ZF - 0.001, ZF + 0.0045, Mat("#8d9398", 0.4, 0.6, 1), 0.0012); m.sweep(pc, 1.348, 0.126, 0.034, 0.003, [(0, ZF + 0.0044), (0.0015, ZF + 0.0058), (0.003, ZF + 0.0044)], PL, 3); m.rect((pc - 0.0595, 1.3345, ZF + 0.0048), (0.119, 0, 0), (0, 0.027, 0), TG.t(e=0.45), None, R["lcd%d" % kind])
    rx = pc - 0.040; m.slab(rx, 1.222, 0.092, 0.150, 0.010, ZF - 0.001, ZF + 0.020, PL, 0.003)                      # считыватель карт
    with m.push(mov(rx, 1.222, ZF + 0.028), rot("x", -0.13)):
        m.slab(0, 0, 0.098, 0.146, 0.014, -0.016, 0.020, GL, 0.005, None, 7); m.sweep(0.0, 0.022, 0.066, 0.080, 0.004, [(0, 0.0199), (0.001, 0.0208), (0.002, 0.0199)], PL, 3); m.rect((-0.030, -0.015, 0.0204), (0.060, 0, 0), (0, 0.074, 0), TG.t(e=0.9, r=0.08), None, R["scr"]); m.box(-0.032, 0.032, -0.046, -0.041, 0.0195, 0.0212, DK, 0.0006); m.box(-0.032, 0.032, -0.0545, -0.0515, 0.0195, 0.0208, Mat("#ffb020", 0.3, em=0.7), 0.0004)
        for i in range(4): m.box(-0.024 + i * 0.014, -0.018 + i * 0.014, 0.0635, 0.0660, 0.0195, 0.0206, Mat("#30e070" if i == 0 else "#123018", 0.3, em=0.9 if i == 0 else 0.0), 0.0004)
    vy = 1.012; AP = Mat("#b9bdc0", 0.30, 0.85, 1); m.slab(pc - 0.010, vy, 0.150, 0.222, 0.007, ZF - 0.001, ZF + 0.004, AP, 0.0015)
    with m.push(mov(pc - 0.010, vy, ZF + 0.004)):
        m.slab(-0.004, 0.052, 0.112, 0.066, 0.008, -0.001, 0.014, GL, 0.004, None, 6); m.box(-0.050, 0.042, 0.049, 0.0555, 0.0128, 0.0146, DK, 0.0008); m.box(-0.050, 0.042, 0.0400, 0.0430, 0.0132, 0.0150, Mat("#28e060", 0.3, em=0.9), 0.0006); m.box(-0.050, 0.042, 0.0620, 0.0650, 0.0132, 0.0150, Mat("#28e060", 0.3, em=0.9), 0.0006); m.rect((-0.055, 0.0885, 0.0003), (0.102, 0, 0), (0, 0.0155, 0), T, None, R["l_bill"])
        m.sweep(-0.030, -0.036, 0.040, 0.064, 0.006, [(0, 0), (0, 0.0015), (0.001, 0.003), (0.010, 0.0032), (0.013, -0.002)], CR, 5); m.box(-0.0325, -0.0275, -0.056, -0.016, -0.004, 0.0012, DK, 0.0004); m.rect((-0.056, -0.0900, 0.0003), (0.052, 0, 0), (0, 0.0115, 0), T, None, R["l_coin"])
        m.cyl((0.034, -0.030, 0), (0.034, -0.030, 0.003), 0.0145, CR, 22, 0.0008); m.cyl((0.034, -0.030, 0.002), (0.034, -0.030, 0.0085), 0.0105, Mat("#b01c1c", 0.35, 0, 3), 22, 0.0015); m.rect((0.019, -0.0600, 0.0003), (0.030, 0, 0), (0, 0.0110, 0), T, None, R["l_ret"]); [m.cyl((x, y, 0), (x, y, 0.0014), 0.0036, ZN, 10, 0.0005) for x in (-0.066, 0.066) for y in (-0.102, 0.102)]
    lx, ly = XS + 0.030, 0.832; m.slab(lx, ly, 0.034, 0.082, 0.006, ZF - 0.001, ZF + 0.005, Mat("#c7cbce", 0.3, 0.8), 0.0015); m.slab(lx, ly + 0.010, 0.022, 0.046, 0.005, ZF + 0.003, ZF + 0.013, PL, 0.003); m.cyl((lx, ly - 0.024, ZF + 0.004), (lx, ly - 0.024, ZF + 0.0085), 0.0085, CR, 20, 0.001); m.box(lx - 0.0009, lx + 0.0009, ly - 0.0285, ly - 0.0195, ZF + 0.008, ZF + 0.0088, DK, 0.0002)
    x0, x1, y0, y1 = cup; m.sweep(pc, (y0 + y1) / 2, x1 - x0 + 0.026, y1 - y0 + 0.026, 0.010, [(0, ZF - 0.0002), (0, ZF + 0.005), (0.002, ZF + 0.007), (0.011, ZF + 0.007), (0.0135, ZF + 0.0045), (0.0155, ZF - 0.006), (0.0155, ZF - 0.02)], AL, 6); m.well(x0, x1, y0, y1, ZF - 0.055, ZF - 0.002, DK, None)
    with m.push(mov(pc, y1 - 0.007, ZF - 0.013), rot("x", 0.10)): m.slab(0, -0.034, x1 - x0 - 0.010, 0.064, 0.004, -0.003, 0, Mat("#2a2d31", 0.16), 0.001)
    st("l_cup", pc, 0.459, 0.090, 0.0168); m.push(mov(pc, 0.30, ZF)); m.raw(text3d("%s" % ("ТА-6С" if kind == 0 else "ТА-5Н"), F_["bold"], 0.014, 0.0006, 0.0001, 2), Mat("#8a9096", 0.4)); m.pop()
    # тыл: табличка, кожух, ввод шнура
    m.push(rot("y", PI)); m.box(-0.08, 0.02, 0.60, 0.645, 0.3598, 0.3606, T, 0.0002, "b", None, R["plate"]); m.pop(); m.box(-0.405, -0.345, 0.135, 0.195, -0.368, -0.359, PL, 0.002)
    return m, g

for kind, name in ((0, "vend_snack"), (1, "vend_drink")):
    if "--one" in sys.argv and sys.argv[sys.argv.index("--one") + 1] != name: continue
    rng = np.random.default_rng(11 + kind); m, g = machine(kind); P, N, U, At, F, G = m.cat(); alb = At[:, :3] * A.sample(U)
    print(name, "граней", len(F), "вершин", len(P), "по меткам", m.tally(), flush=True)
    if NOB: led, ao = np.where((P[:, 2:3] < ZF - 0.01) & (P[:, 1:2] > VY0) & (P[:, 0:1] < VX1 + 0.01), 0.5, 0.0) * np.ones(3), np.ones(len(P))
    else: led, ao = shop_bake.bake(P, N, At, F, alb, spp=24 if FAST else 128, spp_ao=24 if FAST else 64)
    ins = (P[:, 2] < ZF - 0.012) & (P[:, 2] > -0.24) & (P[:, 0] > VX0 - 0.012) & (P[:, 0] < VX1 + 0.012) & (P[:, 1] > VY0 - 0.014) & (At[:, 6] == 0); k = np.percentile(led[ins].mean(1), 97) if not NOB else 1.0; print("  подсветка: 97 % =", round(float(k), 4), "средняя", round(float(led[ins].mean()), 4), "| снаружи", round(float(led[~ins].mean()), 5), "| затенение среднее", round(float(ao.mean()), 3), flush=True)
    L = np.hstack([np.clip(led / k, 0, 1), ao[:, None]]); q = weld(P, N, U, At, F, L); gp, gn, gu, ga, gf, _ = g.cat()
    save("%s/%s.bin" % (BIN, name), [("body", q[0], q[1], q[2], q[3], q[5], q[4]), ("glass", gp, gn, gu, ga, np.ones((len(gp), 4)), gf)]); print("  после сварки вершин", len(q[0]), flush=True)
