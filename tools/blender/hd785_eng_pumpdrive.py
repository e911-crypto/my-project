"""Приводы топливных насосов SAA12V140E-3 (HD785-7), рис. 89 (A4080-001001), и установка насоса R.H., рис. 77 (A4010-001006). 22.12.2026.

Заменяет детали fuel_drive_* и муфту насоса из hd785_fuelpump (вал без конусов и шпонок, муфта без шлицев, нет упорных пластин, штифтов,
стопорных колец). Места, зубья колёс и фаза зацепления — прежние (hd785_geartrain). Размеры и источники — docs/measure/eng_pumpdrive.md.
Оси привода, мм: a — назад от задней плоскости картера шестерён, b — наружу, c — вверх.
"""
import hd785_fuelpump as HFP
import hd785_fuelpump_in as HPI
import hd785_geartrain as HG
import hd785_wheel as HW
from hd785_eng_lib import *  # noqa: F401,F403

FIG, FIG_P = "A4080-001001", "A4010-001006"
A_, C_ = V(1, 0, 0), V(0, 1, 0)
# цепочки по длине a, мм: R.H. — вал, задняя втулка, муфты; L.H. — пластина сзади, шлицы заодно с валом
CH = {"fh": dict(bush=(-4.0, 36.0), plate=(-16.0, -10.02), cav=((-15.0, 67.0, 25.2), (66.0, 155.0, 34.5)), hub=(68.5, 89.5), cpl=(68.8, 131.2), rings=(90.0, 107.6), spl=None),
      "fl": dict(bush=(-62.0, -30.0), plate=(0.02, 6.0), cav=((-67.0, 1.0, 25.2), (0.0, 19.0, 40.0), (18.0, 87.0, 34.5)), hub=None, cpl=(16.4, 63.2), rings=(39.7,), spl=(16.8, 29.5))}
SG, SM_, SR = 32, 1.6, 26.6                       # шлицы муфт: число, модуль, наружный радиус втулки (ОЦЕНКА по Ø кольца 04065-05520 — отверстие Ø55)
KEY = dict(D=19.0, b=5.0, h=7.5, out=2.4)          # сегментная шпонка 04010-00519: 5 × 19 (ОЦЕНКА h по DIN 6888)


def frame_of(key):
    cy, cz = HFP.SPEC[key]["c"]; s = HFP.SPEC[key]["s"]; O = V(HG.X_GK * 1e3, cy * 1e3, cz * 1e3); return O, V(0, 0, s)


def spline(outer, gap=0.0, n=SG):
    """Контур прямобочных шлицев (y, z): наружный венец (outer) или отверстие с зазором gap."""
    p = 2 * math.pi / n; r1, r0 = (SR, SR - 1.8) if outer else (SR + 0.35, SR - 1.8 + 0.35); P = []; h1, h0 = 0.21, 0.27
    w = gap / SR
    for k in range(n):
        c = k * p
        for r, a in ((r0, c - h0 * p - w), (r1, c - h1 * p - w), (r1, c + h1 * p + w), (r0, c + h0 * p + w)):
            P.append((r * math.cos(a), r * math.sin(a)))
    return P


def bore_key(r, out, n=48):
    """Отверстие радиуса r с пазом под шпонку вверх."""
    w = KEY["b"] / 2 + 0.03; a0 = math.asin(w / r); P = [(r * math.cos(a), r * math.sin(a)) for a in np.linspace(a0, 2 * math.pi - a0, n)]; return P + [(r + out, -w), (r + out, w)]


def key_cut(c, r):
    """Диск шпонки: центр на высоте r + out − h + D/2 над осью (вверх), ось — поперёк."""
    return c + C_ * (r + KEY["out"] - KEY["h"] + KEY["D"] / 2)


def key_ob(k, pn, c, r, tz):
    """Сегментная шпонка: сегмент диска, срезан плоскостью верха."""
    q = key_cut(c, r); y1 = c[1] + r + KEY["out"]; h = y1 - q[1]; R = KEY["D"] / 2; a0 = math.asin(h / R)
    P = [(R * math.cos(a), R * math.sin(a)) for a in np.linspace(math.pi - a0, 2 * math.pi + a0, 26)]; bm = bmesh.new(); plate(bm, q - tz * KEY["b"] / 2, A_, C_, tz, P, KEY["b"], r=0.0); k.ob("key", pn, bm)


def snap(k, pn, c, a, R, t=2.0):
    """Стопорное кольцо для отверстия: разрез с двумя ушами с отверстиями внутрь."""
    u, v, a = frame(a); w0, w1 = math.radians(14), math.radians(346); out = [(R * math.cos(x), R * math.sin(x)) for x in np.linspace(w0, w1, 60)]
    f = lambda x: R - 2.2 - 2.4 * abs(math.sin(x / 2)); inn = [(f(x) * math.cos(x), f(x) * math.sin(x)) for x in np.linspace(w1 - 0.22, w0 + 0.22, 48)]
    ear = lambda s_: [((R - 7.5) * math.cos(s_ * (w0 + 0.20)), (R - 7.5) * math.sin(s_ * (w0 + 0.20))), ((R - 7.5) * math.cos(s_ * (w0 + 0.01)), (R - 7.5) * math.sin(s_ * (w0 + 0.01)))]
    P = out + ear(-1)[::-1] + inn + ear(1); q = [((R - 4.6) * math.cos(s_ * (w0 + 0.10)), (R - 4.6) * math.sin(s_ * (w0 + 0.10)), 1.0) for s_ in (1, -1)]
    bm = bmesh.new(); plate(bm, V(c), u, v, a, P, t, q, r=0.0); k.ob("snap_ring", pn, bm, "black")


def horseshoe(k, pn, c, a, ri, ro, rb, t):
    """Упорная пластина — подкова с тремя ушами под болты М8 (рис. 89: прорезь вверх)."""
    u, v, a = frame(a, C_); rr = lambda x: ro - 5.0 + 5.0 * max(max(math.cos(x - w), 0) ** 14 for w in HB_)
    out = [(rr(x) * math.cos(x), rr(x) * math.sin(x)) for x in np.linspace(math.radians(24), math.radians(336), 72)]
    inn = [(ri * math.cos(x), ri * math.sin(x)) for x in np.linspace(math.radians(270), math.radians(90), 30)]
    bm = bmesh.new(); plate(bm, V(c), u, v, a, rpoly(out, 0.01, 1) + inn, t, [(rb * math.cos(w), rb * math.sin(w), 4.4) for w in HB_], r=0.0); k.ob("thrust_plate", pn, bm)
    return [V(c) + (u * math.cos(w) + v * math.sin(w)) * rb for w in HB_]


HB_ = [math.radians(q) for q in (60, 180, 300)]     # болты пластины, угол от прорези (вверх)


def housing(k, key, O, n):
    sp = HFP.SPEC[key]; L = sp["L"]; ch = CH[key]; F = HFP.Frame(key); rt = sp["r_tube"]; pn = sp["housing"]
    ax = lambda a, r, L_, b=0.0, c=0.0: ((a, b, c), (1, 0, 0), r, L_)
    H = [ax(a0, r, a1 - a0) for a0, a1, r in ch["cav"]]
    if key == "fh":                                                                                # пластина 13 — на носке, болты внутрь корпуса; масляный ход к передней втулке с кольцами 17
        H += [ax(-10.5, 3.4, 16.0, *hb(q, 32.5)) for q in HB_]
        for q in OIL:
            b, c = 65.0 * math.sin(math.radians(q)), 65.0 * math.cos(math.radians(q)); H += [ax(-0.5, 3.0, 11.5, b, c), ((8.0, b, c), (0, -b / 65.0, -c / 65.0), 3.0, 41.0)]
    else:                                                                                          # пластина 32 — сзади в расточке
        H += [((0.5, *hb(q, 31.0)), (-1, 0, 0), 3.4, 15.0) for q in HB_]
    H += [ax(-0.5, 4.02, 9.5, *PIN)]                                                                # гнездо штифта
    a_, u_, h_ = OIL_A[key]; H += [((a_, u_[0] * (h_ + 1.0), u_[1] * (h_ + 1.0)), (0, -u_[0], -u_[1]), 3.4, 22.0)]
    if key == "fl":
        H += [((PORT_L[0], 0, PORT_L[1] + 1.0), (0, 0, -1), 4.25, 34.0), ax(L - 20.0, 5.5, 30.0, EAR_L[1], EAR_L[2])]
    else:                                                                                          # обход бобышки, болта и шайбы впускного коллектора у верха заднего фланца
        w_ = lambda q: ((-505.5 - O[0]), ((349.33 - 0.42262 * (q - 1.0)) - O[1]), (-(398.466 + 0.90631 * (q - 1.0)) - O[2]) * n[2]); p0_, p1_ = w_(-60.0), w_(12.0)
        H += [((p0_[0], p0_[2], p0_[1]), nrm(V(0, p1_[2] - p0_[2], p1_[1] - p0_[1])), 11.8, 72.0)]
    if key == "fh":
        H += [ax(L - 20.0, 4.25, 30.0, b, c) for b, c in EARS]
    G = [((a, 0.0, h + 1.0), (0, 0, -1), 7.1, 14.0) for a, h in PLUGS[key]] + [((a, 0.0, h + 1.0), (0, 0, -1), 10.08, 3.0) for a, h in PLUGS[key]]                               # гнёзда пробок 4 / 26

    def fn(Q):
        d = HFP.housing_field(Q, key)
        if key == "fh":
            d = np.minimum(d, np.maximum(SD.cyl(Q, (0, 0, 0), 0, 38.0, 60.0, 80.0), -SD.cyl(Q, (0, 0, 0), 0, 25.0, 0, 90)))   # прежняя расточка R 32 начиналась на 8 мм раньше
            d = np.minimum(d, SD.cyl(Q, (0, 0, 0), 0, 42.0, 66.0, 140.0))
        if key == "fh":                                                                            # ушки под кронштейн 6219-71-4340 трубок питания (рис. 86, болты 13)
            for b, c in EARS:
                d = SD.smin(d, SD.cyl(Q, (0, b, c), 0, 12.0, L - 12.45, L, 0.6), 3.0)
        if key == "fl":
            d = SD.smin(d, SD.cyl(Q, (0, EAR_L[1], EAR_L[2]), 0, 11.0, L - 12.0, L, 0.6), 3.0)
            d = SD.smin(d, SD.cyl(Q, (OIL_A[key][0], 0, 0), 1, 11.0, 30.0, OIL_A[key][2], 1.0), 3.0)
        for a, h in PLUGS[key]:
            d = SD.smin(d, SD.cyl(Q, (a, 0, 0), 2, 12.0, 30.0, h, 1.0), 3.0)
        d = fsub(Q, d, H + G + [((a, 0.0, h - 12.0), (0, 0, -1), 3.0, h - 34.0) for a, h in PLUGS[key]])
        if key == "fh":                                                                            # канавки колец 17 в плоскости фланца
            for q in OIL:
                b, c = 65.0 * math.sin(math.radians(q)), 65.0 * math.cos(math.radians(q)); r = np.hypot(Q[:, 1] - b, Q[:, 2] - c); d = np.maximum(d, -np.maximum(np.abs(r - 11.1) - 1.35, Q[:, 0] - 2.3))
        r = np.hypot(Q[:, 1], Q[:, 2])
        for q in HPI.pump_bolts_bc(sp["rot"]) + ([B7] if key == "fh" else []):                                                      # резьба болтов насоса — заново (полость изменена)
            d = np.maximum(d, -SD.cyl(Q, (0, q[0], q[1]), 0, 4.25, L - 13.0, L + 5.0))
        return np.maximum(d, -np.maximum(np.maximum(r - 41.0, (L - 17.5) - Q[:, 0]), Q[:, 0] - L - 5.0))
    g = SD.Grid(F.O, F.E, np.array([sp["nose"] - 4.0, -92.0, -92.0]) / 1000.0, np.array([L + 3.0, 92.0, 92.0]) / 1000.0, 0.0013)
    k.ob("housing", pn, g.mesh_fn(fn, 1e3), "steel", CI)


B7 = (-62.0 * math.sin(math.radians(50.0)), -62.0 * math.cos(math.radians(50.0)))   # болт 7 рис. 77 (b, c): восьмое место фланца насоса R.H., 230° от верха
hb = lambda w, r: (r * math.sin(w), r * math.cos(w))
OIL = (62.0, 88.0)                                 # два масляных отверстия фланца R.H. с кольцами 17 (рис. 89: у верхнего наружного угла)
EARS = ((81.5, -29.0), (82.5, 19.0))               # ушки заднего фланца R.H.: (b, c)
EAR_L = (70.0, 70.0, 47.0)                         # ушко переднего торца заднего фланца L.H. под кронштейн 6219-71-4530 (рис. 87): a, b, c
PIN = (-64.0, 6.0)                                 # штифт 3 / 25 (b, c)
PLUGS = {"fh": ((52.0, 53.0), (84.0, 53.0)), "fl": ((57.4, 58.0),)}   # пробки 4 (×2) и 26 сверху на трубе корпуса: a, высота торца бобышки
OIL_A = {"fh": (112.5, (0.0, 1.0), 52.0), "fl": (38.0, (1.0, 0.0), 57.0)}   # маслоотвод (болт 21 / 39): a, направление (b, c), высота бобышки
PORT_L = (36.9, 57.0)                              # L.H.: верхняя бобышка — вход масла по трубке 6219-71-5830 (рис. 87)


def drive(coll, M, key):
    sp = HFP.SPEC[key]; ch = CH[key]; O, n = frame_of(key); P = lambda a, b=0.0, c=0.0: O + A_ * a + n * b + C_ * c; L = sp["L"]; rh = key == "fh"
    k = K(coll, M, FIG, "fuel_drive_"); housing(k, key, O, n); g0, g1 = sp["gear_a"]; ga = (g0 + g1) / 2; RG, RT = 17.5, 15.4      # конус вала под колесо: у выступа, у гайки
    # ---- вал: резьба M20, конус с пазом, шейки, канавка под упорную пластину, задний конус с пазом и резьбой М12 (R.H.) или шлицы (L.H.)
    bm = bmesh.new(); FST.stud(bm, mv(P(g0 - 14.0)), dv(A_), 0.020, 0.01458, conv=HF._bl); p0, p1 = ch["plate"]; e = 0.12
    pr = [(0, g0 + 0.6), (RT - 0.6, g0 + 0.6), (RT + 0.1, g0 + 1.3), (RG, g1), (22.0, g1 + 0.02)]
    if rh:
        h0, h1 = ch["hub"]; pr += [(22.0, p0 - e), (18.0, p0 - e), (18.0, p1 + e), (22.0, p1 + e), (22.0, h0 - 1.5), (10.0, h0 - 0.02), (8.48, h0), (6.65, h1 - 1.0), (0, h1 - 1.0)]
        rev(bm, P(0), A_, pr, 48, False); FST.stud(bm, mv(P(h1 - 0.98)), dv(A_), 0.012, 0.0095, conv=HF._bl); cut(bm, [(key_cut(P((h0 + h1) / 2), 7.5) - n * 2.53, n, KEY["D"] / 2 + 0.05, 5.06)], 40)
    else:
        s0, s1 = ch["spl"]; pr += [(22.0, p0 - e), (18.0, p0 - e), (18.0, p1 + e), (22.0, p1 + e), (22.0, s0 - 0.02), (0, s0 - 0.02)]
        rev(bm, P(0), A_, pr, 48, False); plate(bm, P(s0), C_, V(0, 0, 1), A_, spline(True), s1 - s0, r=0.0)
    cut(bm, [(key_cut(P(ga), (RG + RT) / 2) - n * 2.53, n, KEY["D"] / 2 + 0.05, 5.06)], 40)
    k.ob("shaft", sp["shaft"], bm, "steel_light")
    key_ob(k, "04010-00519", P(ga), (RG + RT) / 2, V(0, 0, 1))
    for i, a0 in enumerate(ch["bush"]):                                                            # втулки с масляными отверстиями Ø6 (рис. 89: два)
        bm = bmesh.new(); rev(bm, P(a0), A_, [(22.05, 0.6), (22.6, 0), (24.6, 0), (25.15, 0.6), (25.15, 29.4), (24.6, 30), (22.6, 30), (22.05, 29.4)], 60)
        w = [math.radians(q) for q in (OIL[0], OIL[1])] if rh else [0.0, math.pi / 2]; cut(bm, [(P(a0 + 12.0) + (n * math.sin(q) + C_ * math.cos(q)) * 27.0, -(n * math.sin(q) + C_ * math.cos(q)), 3.0, 8.0) for q in w], 16)
        k.ob("bushing", "6210-21-1790", bm, "bronze", CU)
    # ---- колесо: венец прежней фазы, выборки в диске, ступица, отверстия, конус и паз
    if sp["mesh"] == "cam":
        ph = HG._phase(HG.cam_c(-1), 36, 0.0, sp["c"], sp["N"])
    else:
        ci = HG.idler_c(1); ph = HG._phase(ci, HG.N_BIG, HG._phase((0.0, 0.0), 36, 0.0, ci, HG.N_BIG), sp["c"], sp["N"])
    prof = [(1e3 * r * math.cos(a), 1e3 * r * math.sin(a)) for r, a in HW._gear_profile(sp["N"], sp["N"] * HG.M_G / 2, HG.M_G, phase=ph)]; W = g1 - g0; Rp = sp["N"] * HG.M_G * 500
    hol = [(56.0 * math.cos(q), 56.0 * math.sin(q), 12.0) for q in (0.6, 0.6 + math.pi)] if rh else []; hol += [(42.0 * math.cos(q), 42.0 * math.sin(q), 4.3) for q in (2.2, 2.2 + math.pi)]
    bm = bmesh.new(); plate(bm, P(g0), C_, V(0, 0, 1), A_, prof, W, hol + [bore_key(RT - 0.4, (RG - RT) / 2 + KEY["out"] + 0.8)], r=0.0)
    for a, s_ in ((g0 - 1.0, 1), (g1 + 1.0, -1)):                                                  # выборки диска с обеих сторон
        dp = 7.5 if rh else 9.0; rh0 = 25.2 if s_ < 0 else 28.0; cut_rev(bm, P(a), A_ * s_, [(rh0, 0), (Rp - 16.0, 0), (Rp - 18.0, dp), (rh0 + 2.0 if s_ > 0 else rh0, dp)], 72)
    cut_rev(bm, P(0), A_, [(0, g0 - 1.0), (RT + 0.02 - (RG - RT) / W, g0 - 1.0), (RG + 0.02 + (RG - RT) / W, g1 + 1.0), (0, g1 + 1.0)], 48, False)
    k.ob("gear", sp["gear"], bm); bm = bmesh.new(); FST.ring_washer(bm, mv(P(g0 - 0.02)), dv(-A_), 0.0106, 0.021, 0.00298, conv=HF._bl); k.ob("washer", "205-25-71270", bm, "zinc")
    bm = bmesh.new(); FST.ring_washer(bm, mv(P(g0 - 3.02)), dv(-A_), 0.01035, 0.019, 0.003, conv=HF._bl); FST.nut(bm, mv(P(g0 - 6.04)), dv(-A_), 0.020, 0.0078, conv=HF._bl); k.ob("nut", "6265-71-9580", bm, "zinc")
    # ---- упорная пластина, болты с внутренним шестигранником, шайбы 6215-71-3170
    out = -A_ if rh else A_; pf = P(p0 if rh else p1); pts = horseshoe(k, "6219-71-3160", P(p0), A_, 18.3, 39.0 if rh else 38.2, 32.5 if rh else 31.0, p1 - p0)
    for h in pts:
        h = h + A_ * ((pf - P(p0)) @ A_); bm = bmesh.new(); FST.ring_washer(bm, mv(h + out * 0.02), dv(out), 0.0043, 0.0066, 0.0016, conv=HF._bl); k.ob("washer", "6215-71-3170", bm, "zinc"); k.bolt("01252-60820", h + out * 1.64, out)
    # ---- муфта со шлицами, стопорные кольца
    c0, c1 = ch["cpl"]; RO = 33.0; bm = bmesh.new(); plate(bm, P(c0), C_, V(0, 0, 1), A_, [(RO * math.cos(q), RO * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 73)[:-1]], c1 - c0, [spline(False, 0.12)], r=0.8)
    for a in ch["rings"]:
        cut_rev(bm, P(a), A_, [(22.0, 0), (29.0, 0), (29.0, 2.1), (22.0, 2.1)], 72)
    k.ob("coupling", "6266-71-3130" if rh else "6266-71-3230", bm)
    for a in ch["rings"]:
        snap(k, "04065-05520", P(a + 0.05), A_, 28.9)
    if rh:
        h0, h1 = ch["hub"]; tap_hub(k, "6219-71-3140", O, h0, h1, 8.5, 6.65); key_ob(k, "04010-00519", P((h0 + h1) / 2), 7.5, V(0, 0, 1))
        bm = bmesh.new(); FST.nut(bm, mv(P(h1 + 0.02)), dv(A_), 0.012, 0.008, conv=HF._bl); k.ob("nut", "6219-71-3150", bm, "zinc")
    # ---- кольцо фланца, штифт, пробки, болты, маслопровод
    k.oring("07000-72100" if rh else "6219-71-3280", P(-2.3), A_, 52.5, 2.2)
    bm = bmesh.new(); rev(bm, P(-8.0, *PIN), A_, [(0, 0), (3.4, 0), (4.0, 0.6), (4.0, 16.0), (3.4, 16.6), (0, 16.6)], 24, False); k.ob("dowel", "6553-71-3720", bm); k.need("gearcase@6219-21-3110", P(0.0, *PIN), -A_, 4.0, 9.0, "гнездо штифта 6553-71-3720")
    for a, h in PLUGS[key]:
        plug(k, "6215-81-9510", "6215-81-9710", P(a, 0, h), C_)
    if rh:
        for q in OIL:
            k.oring("07000-72020", P(1.22, 65.0 * math.sin(math.radians(q)), 65.0 * math.cos(math.radians(q))), A_, 11.1, 1.2)
    for b, c in HFP.flange_bc(key):
        k.bolt("01010-81230" if rh else "01010-81035", P(HFP.T_FL + 0.02, b, c), A_, None if rh else "01643-31032")
    a_, u_, h_ = OIL_A[key]; ou = n * u_[0] + C_ * u_[1]; p = P(a_) + ou * (h_ + 0.02); bm = bmesh.new(); FST.ring_washer(bm, mv(p), dv(ou), 0.0045, 0.008, 0.0015, conv=HF._bl); k.ob("seal_washer", "07005-00612", bm, "bronze", CU)
    bm = bmesh.new(); FST.bolt(bm, mv(p + ou * 1.52), dv(ou), 0.008, 0.014, conv=HF._bl); k.ob("oil_bolt", "6219-71-3170", bm, "zinc")


def tap_hub(k, pn, O, a0, a1, r0, r1, tag="coupling"):
    """Втулка 6219-71-3140: прямые шлицы снаружи, конус r0 (a0) → r1 (a1), паз под шпонку 04010-00519."""
    rm = (r0 + r1) / 2; bm = bmesh.new(); plate(bm, O + A_ * a0, C_, V(0, 0, 1), A_, spline(True), a1 - a0, [bore_key(min(r0, r1) - 0.3, rm - min(r0, r1) + 0.3 + KEY["out"] + 0.4)], r=0.0)
    e = (r1 - r0) / (a1 - a0); cut_rev(bm, O, A_, [(0, a0 - 1.0), (r0 + 0.02 - e, a0 - 1.0), (r1 + 0.02 + e, a1 + 1.0), (0, a1 + 1.0)], 48, False); k.ob(tag, pn, bm)


def pump_mount(coll, M):
    """Рис. 77: шпонка 1, муфта 2 на валу правого насоса, болты 7 с проставками 8, перепускные трубки 4."""
    O, n = frame_of("fh"); L = HFP.SPEC["fh"]["L"]; k = K(coll, M, FIG_P, "fuel_pump_"); a0, a1 = L - 40.0, L - 19.0; tap_hub(k, "6219-71-3140", O, a0, a1, 6.65, 8.5)
    c = O + A_ * (a0 + a1) / 2; key_ob(k, "04010-00519", c, 7.5, V(0, 0, 1)); p7 = O + A_ * (L + 12.02) + n * B7[0] + C_ * B7[1]; k.spacer("6151-71-2980", p7, A_, 5.4, 9.0, 10.0); bm = bmesh.new(); FST.bolt(bm, mv(p7 + A_ * 10.02), dv(A_), 0.010, 0.038, conv=HF._bl); k.ob("bolt", "6934-72-3980", bm, "zinc")
    k.need("fuel_pump_housing@ND094110-0230", p7, -A_, 5.6, 13.0, "отверстие фланца насоса под болт 6934-72-3980"); k.need("fuel_pump_camshaft", key_cut(c, 7.5) - n * 2.53, n, KEY["D"] / 2 + 0.05, 5.06, "паз сегментной шпонки 04010-00519")


def build(coll, M):
    drop(coll, "fuel_drive_|A4080-001001", "fuel_pump_coupling@6219-71-3140|A4010-001006")
    for key in ("fh", "fl"):
        drive(coll, M, key)
    pump_mount(coll, M); purge(); return coll
