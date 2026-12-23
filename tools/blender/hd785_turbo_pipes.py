"""Трубки турбокомпрессоров: масло A1530-003003 (рис. 10, поз. 4–14, 25–35) и вода A1530-003004 (рис. 12, поз. 1–18, 21–26).

Оси двигателя, мм: x назад, y вверх, z к левому борту. Блок 30, болты-штуцеры 35 и штуцеры 34 — в hd785_eng_water.junction.
Источники: рис. 10 и 12; фото komatsu.com 6162-63-8570 (соединитель 9 / 12: шаг болтов 43, бобышка Ø26, М14), 6219-51-8150 (трубка 7:
рукав в оплётке ≈ 415 мм и стальной конец ≈ 180 мм), 6219-61-8320 (трубка 5: ухо, рукав, S-гиб, гайка), 6505-67-5910 (площадки корпуса).
ОЦЕНКА: место слива «b» (на рис. 10 точка попадает под головку, взят просвет между цилиндрами 4 и 5), точка «a» L.H. (X −204, чтобы обойти
заглушку 18), трассы, места кронштейнов 21, длины проставки 28 и муфт 1."""
import math

import bmesh
import numpy as np

import hd785_block as HB
import hd785_frame as HF
import hd785_eng_lib as L
import hd785_turbo as HT
from hd785_eng_lib import K, V, JB, nrm, pipe, fillet, rev, cut, rpoly, eye, sdf, boolean
import hd785_sdf as SD
import hd785_eng_water as EW


def weld_nut(bm, p, a, d=10):
    """Гайка, приваренная к листу кронштейна (часть детали)."""
    L.FST.nut(bm, L.mv(V(p)), L.dv(nrm(a)), d / 1e3, 0.8 * d / 1e3, conv=HF._bl)

FO, FW = "A1530-003003", "A1530-003004"
AX = {1: (796.5, 139.6), -1: (805.5, -158.7)}                       # оси роторов (y, z), чертёж мануала
XT = -22.0                                                          # x = t + XT
X_, Y_, Z_ = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
HP = math.hypot(HT.W_BOLT[1][0] - HT.W_BOLT[0][0], HT.W_BOLT[1][1] - HT.W_BOLT[0][1]) / 2     # половина шага болтов водяных отверстий
GK = 0.8                                                            # прокладки
T14, W14 = JB[14]["T"], JB[14]["w"][2]
GAP_A = {1: (1, 108.0, 157.0), -1: (1, 104.0, 150.0)}               # точка «a»: цилиндр 2, назад от его оси, наружу от оси ряда
GAP_B = {1: (3, 95.5, 96.0, 26.0), -1: (3, 103.5, 96.0, 26.0)}     # точка «b»: цилиндр 4, назад, наружу, смещение болта 34 — НАРУЖУ от отверстия (рис. 10: на блоке отверстие болта дальше от развала; было −26, к развалу)
# трассы в осях ряда (x, наружу, над плоскостью головок), мм: подбор по облаку соседей (зазор ≥ 4,3) — просвет между штуцерами форсунок и трубками впрыска
RT_B = {1: ((163.5, 60.2, 236.2), (174.8, 73.4, 97.5), 30.2), -1: ((234.2, 61.0, 237.1), (223.4, 72.9, 100.7), 37.4)}                 # слив: S-гиб над фланцем, как у трубок 30 / 31 на рис. 10
RT_A = {1: (115.0, (-217.8, 127.5, 113.4), (-207.9, 100.7, 170.0)), -1: (108.0, (-182.2, 126.2, 118.5), (-174.7, 99.2, 185.5))}      # подвод: стальной конец трубки 7
R_DR = (8.65, 6.65)                                                 # трубка слива Ø17,3 × 2: по рис. 10 — 14…18 мм от шага болтов фланца 42 и болта М10 (было Ø22)
NIP = 10.0                                                          # шестигранник ниппеля 8
PN_DR = {1: "6219-51-8110", -1: "6219-51-8120"}


def plate(bm, o, eu, ev, en, poly, t, holes=(), r=0.4):
    """L.plate с проверкой правой тройки осей: при левой ось v и контур отражаются."""
    if np.dot(np.cross(eu, ev), en) < 0:
        ev = -V(ev); poly = [(a, -b) for a, b in poly][::-1]; holes = [(h[0], -h[1]) + tuple(h[2:]) for h in holes]
    return L.plate(bm, o, eu, ev, en, poly, t, holes, r)


def clip(k, pn, *a, **kw):
    """Скоба с номером детали (K.pclip разбирает только номера 04434)."""
    ob = k.ob; k.ob = lambda tag, p, bm, *b, **c: ob(tag, pn if tag == "clip" else p, bm, *b, **c)
    try:
        return k.pclip("04434-51510", *a, **kw)
    finally:
        k.ob = ob


def bk(s, x, lat, h):
    """Точка (мм) в осях ряда: x двигателя, lat — наружу от оси развала вдоль плоскости головок, h — над ней."""
    c, q = math.cos(HB.ALPHA), math.sin(HB.ALPHA); u = h + HB.L_DECK * 1e3
    return V(x, u * c - lat * q, s * (lat * c + u * q))


def dk(s, i, lx, lz, h=0.0):
    """Точка над плоскостью головок (мм): lx — назад от оси цилиндра (местная x головки у правого ряда развёрнута), h — вверх по нормали."""
    return V(HB.deck_pt(s, i, s * lx / 1e3, lz / 1e3, 0.0)) * 1e3 + nrm(HB.bank_ax(s)) * h


def cover_line(L_, z, s):
    """y точки на высоте L_ по нормали ряда при данном |z|."""
    return (L_ - abs(z) * math.sin(HB.ALPHA)) / math.cos(HB.ALPHA)


def frame_side(s, sd, up):
    """Площадка корпуса подшипников: s — ряд, sd — наружная нормаль по z, up = ±1 — верхнее / нижнее отверстие. (центр, b вдоль болтов, n)."""
    y, z = AX[s]; q, t = HT.W_PORT; b = nrm(V(-(HT.W_BOLT[0][1] - HT.W_BOLT[1][1]), up * (HT.W_BOLT[1][0] - HT.W_BOLT[0][0]), 0.0))
    return V(t + XT, y + up * q, z + sd * HT.SIDE_P), b, V(0, 0, sd)


def rounded(u, v, r, n=5):
    return rpoly([(-u, -v), (u, -v), (u, v), (-u, v)], r, n)


def gasket(k, pn, c, b, n, hole=8.5):
    a = np.cross(n, b); bm = bmesh.new(); plate(bm, c + n * 0.02, b, a, n, rounded(31.0, 9.5, 9.0), GK - 0.04, [(0, 0, hole), (-HP, 0, 5.5), (HP, 0, 5.5)], r=0.1); k.ob("gasket", pn, bm, "black", 1800.0)


def joint(k, c, b, n):
    """Соединитель 6162-63-8570: литой фланец с двумя ушами и бобышкой под болт-штуцер М14; c — на прокладке."""
    a = np.cross(n, b); E = np.array([b, a, n]).T; yo = -10.7 * np.sign(a[0])                # бобышка смещена от линии болтов к компрессору (−x)
    def fn(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        lug = SD.hull_circles([(-HP, 0, 9.5), (HP, 0, 9.5), (-7.0, yo, 11.0), (7.0, yo, 11.0)], 24)
        d = np.maximum(SD.poly2d(np.stack([x, y], 1), lug), np.abs(z - 11.0) - 11.0); yb = y - yo
        d = SD.smin(d, np.maximum(np.hypot(x, yb) - 13.0, np.abs(z - 24.0) - 24.0), 5.0)
        for s in (-HP, HP):
            d = np.maximum(d, -np.maximum(np.hypot(x - s, y) - 9.0, 20.0 - z)); d = np.maximum(d, -(np.hypot(x - s, y) - 5.5))
        d = np.maximum(d, -np.maximum(np.hypot(x, yb) - 6.0, 26.0 - z))                                  # резьба М14
        t = np.clip((z - 6.0) / 21.0, 0, 1); d = np.maximum(d, -np.maximum(np.hypot(x, y - yo * t) - 5.0, z - 28.0))    # канал от отверстия корпуса к бобышке
        return np.maximum(d, np.maximum(-z, z - 48.0))
    k.ob("joint", "6162-63-8570", sdf((-35, -27, -2), (35, 27, 50), 0.9, fn, c, E), "steel", L.CI)
    for q in (-HP, HP):
        k.bolt("01252-61035", c + b * q + n * 20.0, n)
    return c + n * 48.0 + a * yo


def nut_end(bm, p, d, S=24.0, l=20.0, ri=0.0, dp=0.0, rt=0.0):
    """Накидная гайка у конца трубки: p — торец, d — от штуцера вдоль трубки; ri, dp — гнездо под штуцер, rt — проход трубки."""
    q = bmesh.new(); L.FST.hex_body(q, L.mv(p), L.dv(d), S / 1.5e3, l / 1e3, conv=HF._bl)
    if dp and rt:
        L.cut_rev(q, V(p), nrm(d), [(0, -1.3), (ri, -1.3), (ri, dp), (rt, dp), (rt, l + 1.7), (0, l + 1.7)], 40, False)
    elif dp:
        cut(q, [(V(p) - nrm(d) * 1.0, d, ri, dp + 1.0)])
    me = L.bpy.data.meshes.new("nut"); q.to_mesh(me); q.free(); bm.from_mesh(me); L.bpy.data.meshes.remove(me)


def sleeve(bm, p, d, r, l, ri):
    rev(bm, p, d, [(ri, 0), (r - 0.8, 0), (r, 0.8), (r, l - 0.8), (r - 0.8, l), (ri, l)], 28)


def tube_ends(bm, path, r, ri, Le=45.0):
    """Трубка целиком; толстый рукав (r > 6) за Le мм до последней точки переходит в стальной конец Ø10 с муфтой."""
    if r <= 6:
        return pipe(bm, path, r, ri, 20)
    P = [V(q) for q in path]; ln = 0.0
    while ln + np.linalg.norm(P[-1] - P[-2]) < Le:
        ln += np.linalg.norm(P[-1] - P[-2]); P.pop()
    d = nrm(P[-1] - P[-2]); m = P[-1] - d * (Le - ln); tail = [m] + [V(q) for q in path[len(P) - 1:]]
    pipe(bm, P[:-1] + [m], r, ri, 20); pipe(bm, tail, 5.0, 3.6, 20); sleeve(bm, m - d * 16.0, d, r + 2.0, 20.0, r - 0.2)


def oil_supply(k, s):
    y, z = AX[s]; so = float(s); n = V(0, 0, so); yf = y + HT.PORT_Q + 0.8 + 9.5; x0 = XT + HT.PORT_T
    h = V(x0, yf, z + so * 57.0)                                                          # торец штуцера фланца 15 / 19
    i, lx, lz = GAP_A[s]; p = dk(s, i, lx, lz); a = nrm(HB.bank_ax(s)); inb = nrm(np.cross(a, X_)); inb = inb if inb[2] * so < 0 else -inb
    c = p + a * (NIP + W14 + T14 / 2)                                                     # центр уха
    # ---- рукав 7: гайка и муфта у фланца, муфта и шестигранник соединения внизу, стальной конец с ухом
    zc = {1: 387.0, -1: 412.9}[s]; J = V(p[0] + 4.0, 632.0, so * 372.0); xc = {1: -135.0, -1: -110.0}[s]
    H = [h + n * 40.0, V(x0, yf, so * zc), V(xc, 735.0, so * zc), V(J[0], 690.0, so * 383.0), J]
    path = fillet(H, [75.0, 75.0, 60.0]); d1 = nrm(V(path[-1]) - V(path[-2]))
    bm = bmesh.new(); pipe(bm, path, 7.5, 4.5, 24); nut_end(bm, h - n * 9.0, n, 22.0, 20.0, 8.6, 9.3); sleeve(bm, h + n * 11.05, n, 10.0, 28.0, 7.3)
    sleeve(bm, J - d1 * 28.0, d1, 10.0, 30.0, 7.3); nut_end(bm, J + d1 * 2.0, d1, 22.0, 12.0)
    l1, e2, e3 = RT_A[s]
    st = eye(bm, c, a, inb, 14, 6.0); pipe(bm, fillet([st, bk(s, p[0], l1, NIP + W14 + T14 / 2), bk(s, *e2), bk(s, *e3), J + d1 * 30.0, J + d1 * 13.0], [18.0, 30.0, 30.0, 25.0]), 6.0, 4.5, 20)
    k.ob("oil_tube", "6219-51-8150", bm, "steel_light")
    print("TURBO_PIPES: трубка 7 ряд %+d, рукав %.0f мм" % (s, sum(np.linalg.norm(V(path[q + 1]) - V(path[q])) for q in range(len(path) - 1))))
    # ---- ниппель 8 с кольцом 9, болт-штуцер 10 с шайбами 11
    bm = bmesh.new(); L.FST.hex_body(bm, L.mv(p + a * 0.02), L.dv(a), 22.0 / 1.5e3, (NIP - 0.04) / 1e3, conv=HF._bl)
    rev(bm, p + a * 0.03, -a, [(0, 0), (8.4, 0), (8.4, 14.0), (0, 14.0)], 32, False); cut(bm, [(p + a * NIP, -a, 6.05, 17.0), (p, -a, 4.0, 15.0)])
    k.ob("oil_nipple", "6162-73-4670", bm); k.oring("07002-21423", p - a * 1.1, a, 9.6, 1.1)
    k.need("cylinder_block", p, -a, 8.5, 17.0, "ниппель 8 трубки 7 (точка «a»)"); k.need("cylinder_block", p, -a, 10.8, 2.4, "фаска под кольцо 9"); k.need("cylinder_block", p - a * 14.0, -a, 4.0, 22.0, "масляный канал «a»")
    k.banjo("07206-31014", "07005-01412", c, a, 14)
    # ---- кронштейн 12, хомуты 13, болт 14 — на участке вдоль плоскости
    hc = NIP + W14 + T14 / 2; cl = p + inb * 19.0; bx = 13.0; Q = cl + X_ * bx
    bm = bmesh.new(); plate(bm, cl + X_ * 6.5 + a * 0.02, X_, inb, a, rounded(16.0, 7.0, 4.0), 4.0, [(bx - 6.5, 0, 5.5)]); k.ob("oil_bracket", "6219-51-8161", bm)
    for up, pn in ((0, "6934-52-6811"), (1, "6934-52-6811")):
        lo, hi = (4.05, hc - 0.3) if not up else (hc + 0.3, hc + 11.0); bm = bmesh.new()
        plate(bm, cl + a * lo, X_, inb, a, rpoly([(-9, -7), (22, -7), (22, 7), (-9, 7)], 2.0), hi - lo, [(bx, 0, 5.5)]); cut(bm, [(cl + a * hc - inb * 20.0, inb, 6.05, 40.0)], 28)
        k.ob("oil_clamp", pn, bm, "rubber", L.RB)
    k.bolt("01435-01040", Q + a * (hc + 11.02), a); k.need("cylinder_block", Q, -a, 4.25, 20.0, "резьба М10 под болт 14")
    # ---- скоба 25 на патрубке впуска: L.H. проставка 28 с болтом 29, R.H. пластина 26 с двумя болтами 27
    f = V(0, 0, -so); seg = [(np.linalg.norm(V(path[q + 1]) - V(path[q])), q) for q in range(len(path) - 1) if abs(path[q][2] - path[q + 1][2]) < 0.01]
    ln, ic = max(seg); C = (V(path[ic]) + V(path[ic + 1])) / 2; t = nrm(V(path[ic + 1]) - V(path[ic])); print("TURBO_PIPES: скоба 25 на прямой %.0f мм, x %.0f y %.0f" % (ln, C[0], C[1]))
    e = nrm(np.cross(t, f)); e = e if e[0] < 0 else -e; top, base = clip(k, "6151-53-8280", C, t, f, e, D=15, bore=10); k.bolt("01435-01055" if s > 0 else "01435-01020", top, f)
    if s > 0:
        g = V(base[0], base[1], so * 427.0); k.spacer("6142-22-4640", g, f, 5.5, 9.0, 427.0 - abs(base[2]) - 0.02)
        k.need("intake_connector", g, V(0, 0, so), 4.25, 24.0, "резьба М10 под болт 29", (10.0, 26.0))
    else:
        g = V(base) - f * 4.52; q = g + Y_ * 42.0; bm = bmesh.new(); plate(bm, g + Y_ * 21.0, Y_, X_, f, rounded(31.0, 10.0, 6.0), 4.5, [(-21.0, 0, 5.5), (21.0, 0, 5.5)]); weld_nut(bm, g + f * 0.02, -f); k.ob("oil_plate", "6212-65-6390", bm)
        k.bolt("01435-01020", q + f * 4.52, f); k.need("intake_connector", q, V(0, 0, so), 4.25, 18.0, "резьба М10 под болт 27", (10.0, 22.0))


def oil_drain(k, s):
    y, z = AX[s]; so = float(s); x0 = XT + HT.PORT_T; dn = V(0, -1, 0); c = V(x0, y - HT.PORT_Q, z)
    bm = bmesh.new(); plate(bm, c - Y_ * GK, Z_, X_, Y_, rounded(30.0, 13.0, 6.0), GK - 0.02, [(0, 0, 11.2), (-21, 0, 5.5), (21, 0, 5.5)], r=0.1); k.ob("gasket", "6151-51-8151", bm, "black", 1800.0)
    f = c - Y_ * GK; bm = bmesh.new(); plate(bm, f - Y_ * 10.0, Z_, X_, Y_, rounded(30.0, 13.0, 7.0), 9.98, [(0, 0, 6.65), (-21, 0, 5.5), (21, 0, 5.5)])
    for q in (-21.0, 21.0):
        k.bolt("01010-81025", f - Y_ * 10.0 + Z_ * q, dn)
    i, lx, lz, off = GAP_B[s]; p = dk(s, i, lx, lz); a = nrm(HB.bank_ax(s)); b = nrm(dk(s, i, lx, lz + 1.0) - p); zr = 264.0; yr = cover_line(732.0, zr, s)
    t1, t2, h3 = RT_B[s]; ro, ri = R_DR
    P = [f - Y_ * 9.0, V(x0, y - HT.PORT_Q - 30.0, z), V(x0, yr, so * zr), V(t1[0], yr, so * zr), bk(s, *t1), bk(s, *t2), bk(s, p[0], lz, h3), p + a * 7.0]
    path = fillet(P, [22.0, 34.0, 34.0, 34.0, 26.0, 22.0]); pipe(bm, path, ro, ri, 24)
    x1 = (x0 + t1[0]) / 2; prof = [(ro - 0.6, 0.0)] + [(11.6 if q % 2 else 9.4, 3.0 + 3.2 * q) for q in range(24)] + [(ro - 0.6, 3.0 + 3.2 * 23 + 3.0)]
    rev(bm, V(x1 - 40.0, yr, so * zr), X_, prof, 28)                                       # гофрированный участок трубки
    lug = SD.hull_circles([(0, 0, 16.0), (off, 0, 10.5)], 40)
    plate(bm, p + a * 0.02, b, X_, a, [(float(u), float(v)) for u, v in lug], 8.0, [(0, 0, 6.65), (off, 0, 5.5)])
    rev(bm, p + a * 0.5, -a, [(6.7, 0), (10.9, 0), (10.9, 12.0), (6.7, 12.0)], 32)
    k.ob("oil_drain", PN_DR[s], bm, "steel_light"); k.oring("07000-72021", p - a * 1.5, a, 12.4, 1.2)
    k.bolt("01435-01020", p + b * off + a * 8.04, a); k.need("cylinder_block", p, -a, 11.1, 14.0, "слив масла турбины «b»"); k.need("cylinder_block", p, -a, 13.8, 2.9, "канавка кольца 33")
    k.need("cylinder_block", p + b * off, -a, 4.25, 15.0, "резьба М10 под болт 34")
    k.need("cylinder_block", p - a * 13.0, -a, 9.0, 40.0, "канал слива в картер")


def blanks(k, s):
    for sd in (1, -1):
        c, b, n = frame_side(s, sd, -1); a = np.cross(n, b); gasket(k, "6164-62-8241", c, b, n); bm = bmesh.new()
        plate(bm, c + n * GK, b, a, n, rounded(31.0, 9.5, 9.0), 4.5, [(-HP, 0, 5.5), (HP, 0, 5.5)]); k.ob("blank", "6164-62-8230", bm)
        for q in (-HP, HP):
            k.bolt("01010-E1020", c + b * q + n * (GK + 4.52), n)


def water_in(k, s):
    """Подвод воды: муфта 1 на средней крышке развала, ниппель 3, трубка 5 / 6, болт-штуцер 7, соединитель 9."""
    c, b, n = frame_side(s, -s, 1); gasket(k, "6164-62-8241", c, b, n); e = joint(k, c + n * GK, b, n); o = e + n * (W14 + T14 / 2); k.banjo("07206-31014", "07003-01419", o, n, 14)
    xu = {1: 6.0, -1: -76.0}[s]; y0 = 495.0 + 1.5; Lu = 100.0
    ring = lambda pn, y, ri, ro: (lambda q: (rev(q, V(xu, y + 0.02, 0), Y_, [(ri, 0), (ro, 0), (ro, 1.46), (ri, 1.46)], 36), k.ob("seal_washer", pn, q, "bronze", L.CU)))(bmesh.new())
    ring("07003-02026", 495.0, 10.2, 13.0); bm = bmesh.new()
    L.FST.hex_body(bm, L.mv(V(xu, y0, 0)), L.dv(Y_), 27.0 / 1.5e3, Lu / 1e3, conv=HF._bl); rev(bm, V(xu, y0 + 0.01, 0), -Y_, [(0, 0), (9.9, 0), (9.9, 15.0), (0, 15.0)], 32, False)
    cut(bm, [(V(xu, y0 + Lu, 0), -Y_, 7.05, 16.0), (V(xu, y0 + Lu - 15.0, 0), -Y_, 5.0, Lu + 5.0)]); k.ob("water_union", "6219-61-8710", bm)
    y1 = y0 + Lu; ring("07003-01621", y1, 8.2, 10.5); y2 = y1 + 1.5; bm = bmesh.new()
    L.FST.hex_body(bm, L.mv(V(xu, y2, 0)), L.dv(Y_), 22.0 / 1.5e3, 8.0 / 1e3, conv=HF._bl); rev(bm, V(xu, y2 + 0.01, 0), -Y_, [(0, 0), (6.95, 0), (6.95, 12.0), (0, 12.0)], 28, False)
    rev(bm, V(xu, y2 + 7.99, 0), Y_, [(0, 0), (7.9, 0), (7.9, 11.0), (5.5, 14.0), (0, 14.0)], 28, False); cut(bm, [(V(xu, y2 + 23.0, 0), -Y_, 3.5, 40.0)]); k.ob("water_nipple", "07211-51016", bm)
    yt = y2 + 23.0; bm = bmesh.new(); st = eye(bm, o, n, V(0, -1, 0), 14, 5.0); nut_end(bm, V(xu, y2 + 9.0, 0), Y_, 24.0, 20.0, 8.1, 13.6, 5.02)
    lo, hi = V(xu, yt, 0.0), V(o[0], o[1], o[2]); ym = (yt + hi[1]) / 2
    if s < 0:                                                             # трубка 6: S-гиб под ухом, рукав внизу
        P = [st, V(o[0], ym + 62.0, o[2]), V(xu, ym + 12.0, 0.0), lo]; hs = (V(xu, yt + 22.0, 0), Y_)
    else:                                                                 # трубка 5: рукав под ухом, S-гиб у гайки
        P = [st, V(o[0], yt + 92.0, o[2]), V(xu, yt + 42.0, 0.0), lo]; hs = (V(o[0], yt + 108.0, o[2]), Y_)
    pipe(bm, fillet(P, 24.0), 5.0, 3.6, 20); hl = 46.0
    sleeve(bm, hs[0], hs[1], 9.0, 16.0, 4.9); sleeve(bm, hs[0] + hs[1] * (hl - 1.0), hs[1], 9.0, 16.0, 4.9); sleeve(bm, hs[0] + hs[1] * 15.0, hs[1], 7.2, hl - 15.0, 4.9)
    k.ob("water_tube", {1: "6219-61-8320", -1: "6219-61-8330"}[s], bm, "steel_light")


def water_out(k, s):
    """Отвод воды: соединитель 12, ниппель 15, рукав 17 (L.H.) / трубка 18 (R.H.) вперёд к блоку 30, кронштейны 21 на патрубке впуска."""
    so = float(s); c, b, n = frame_side(s, s, 1); gasket(k, "6164-62-8241", c, b, n); e = joint(k, c + n * GK, b, n)
    bm = bmesh.new(); rev(bm, e + n * 0.02, n, [(7.2, 0), (10.5, 0), (10.5, 1.46), (7.2, 1.46)], 32); k.ob("seal_washer", "07003-01419", bm, "bronze", L.CU); g = e + n * 1.5
    bm = bmesh.new(); L.FST.hex_body(bm, L.mv(g), L.dv(n), 22.0 / 1.5e3, 9.0 / 1e3, conv=HF._bl); rev(bm, g + n * 0.01, -n, [(0, 0), (5.95, 0), (5.95, 12.0), (0, 12.0)], 28, False)
    rev(bm, g + n * 8.99, n, [(0, 0), (6.9, 0), (6.9, 10.0), (5.0, 13.0), (0, 13.0)], 28, False); cut(bm, [(g + n * 23.0, -n, 3.5, 40.0)]); k.ob("water_nipple", "07212-50814", bm)
    q, _ = EW._n34(s); o = q + X_ * (T14 + W14); r, ri = (7.0, 4.5) if s > 0 else (5.0, 3.6)
    z1 = abs(g[2]) + 42.0; zb = 393.0; yb = 831.6 if s > 0 else 829.6                             # высота — по бобышкам патрубка впуска (y 785): было 790, болты кронштейнов 21 попадали под патрубок
    g0 = V(g[0], g[1], so * (abs(g[2]) + 23.0)); tail = [V(-315.0, yb, so * zb), V(-520.0, yb, so * zb), V(o[0], o[1] - 6.0, so * 330.0), V(o[0], o[1], so * 60.0)]
    if s > 0:                                                             # выходной патрубок компрессора L.H. поднят на 47°: рукав обходит его снизу-снаружи
        P = [g0, V(g[0], g[1], 352.0), V(g[0], 772.0, 352.0), V(-245.0, 772.0, 352.0)] + tail; Rb = [24.0, 24.0, 60.0, 60.0, 60.0, 60.0, 20.0]
    else:
        P = [g0, V(g[0], g[1], so * z1), V(-245.0, g[1], so * z1)] + tail; Rb = [18.0, 60.0, 60.0, 60.0, 60.0, 20.0]
    bm = bmesh.new(); st = eye(bm, o, X_, V(0, 0, so), 14, 5.0); path = fillet(P + [st], Rb); tube_ends(bm, path, r, ri)
    nut_end(bm, g + n * 10.0, n, 21.0, 20.0, 7.1, 12.6, r + 0.02 if r < 6 else 6.0)
    k.ob("water_hose" if s > 0 else "water_tube", "6219-61-8340" if s > 0 else "6215-61-8470", bm, "rubber" if s > 0 else "steel_light", 1500.0 if s > 0 else L.ST)
    for x in ((-459.0,) if s > 0 else (-362.0, -449.0)):                                    # кронштейны 21: лист уголком на внутренней стенке патрубка
        D = 2 * r; cc = V(x, yb, so * zb); top, base = clip(k, "6151-51-8540", cc, X_, Y_, V(0, 0, -so), D=int(D), bore=10); W = so * 427.0; yl = base[1]
        zi = base[2] - so * 12.0; a1 = abs(W) - abs(zi) - 4.02; w = V(x, yl - 38.0, W - so * 4.04); bm = bmesh.new()
        L.strip(bm, [(0.0, 0.0), (a1, 0.0), (a1, -52.0)], [4.0], 25.0, 4.0, V(x, yl - 4.0, zi), V(0, 0, so), Y_, -X_ * so)
        cut(bm, [(V(x, yl + 1.0, base[2]), -Y_, 5.5, 8.0), (w - V(0, 0, so) * 1.0, V(0, 0, so), 5.5, 8.0)]); weld_nut(bm, V(x, yl - 3.98, base[2]), -Y_)      # лист 4 мм: резьба — в приварной гайке (ОЦЕНКА)
        k.ob("water_bracket", "6934-71-5860", bm); k.bolt("01010-81020", top, Y_, "01643-31032"); k.bolt("01010-81025", w, V(0, 0, -so), "01643-31032")
        k.need("intake_connector", V(x, yl - 38.0, W), V(0, 0, so), 4.30 if x == -362.0 else 4.25, 20.0, "резьба М10 под болт 22 в бобышке патрубка")      # металла до канала 31 мм; у −362 было отверстие 16 мм


def build(coll, M):
    k = K(coll, M, FO, "tp_")
    for s in (1, -1):
        oil_supply(k, s); oil_drain(k, s); blanks(k, s)
    k = K(coll, M, FW, "tp_")
    for s in (1, -1):
        water_in(k, s); water_out(k, s)
