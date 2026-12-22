"""Komatsu HD785-7 — салон: панель приборов K0200-348028…033 / 366033 / 366034 (рис. 549, 550, 551, 552, 553, 600, 601), 22.12.2026.

Все места (u, v) — в плоскости лица панели DASH (hd785_cabin_base), сняты с фото dash8 камерой; таблица — docs/measure/cab_interior.md, р. 10…40.
"""
import math
import os

import bpy  # раньше bmesh
import bmesh  # isort: skip

import hd785_cabin_base as B
import hd785_ext_lib as X
from hd785_cabin_base import DASH as D, EX, EY, EZ, Fr, J, Kit, PLA, RUB, STL, V, pl, rc, rr, sig, sym, text

G49, G50, G51, G52, G53, GDF, GCP, GAC = "K0200-348028", "K0200-348029", "K0200-348030", "K0200-348031", "K0200-348032", "K0200-366033", "K0200-366034", "K0200-348026"
UL, UR, VT, VB = -0.715, 0.2645, 0.090, -0.093                 # р. 11: лицо накладки 561-54-85300
UC = -0.338                                                    # р. 13: ось проёма щитка
HALF0 = [(0.0, .2025), (.045, .199), (.085, .190), (.125, .174), (.155, .151), (.173, .124), (.184, .098), (.187, .076), (.181, .056), (.166, .0435), (.130, .0390), (.050, .0380)]          # проём в лице, замер по фото
HALF1 = [(0.0, .1875), (.045, .1855), (.085, .179), (.125, .1655), (.150, .146), (.167, .121), (.1765, .096), (.1785, .076), (.1725, .058), (.158, .0470), (.122, .0430), (.047, .0420)]      # у щитка (w −0,055)
HOOD = [(0.0, .212), (.040, .2095), (.085, .201), (.117, .192), (.146, .1815), (.170, .1715), (.190, .164), (.220, .158), (.240, .157)]                          # верх козырька
VBT, VBB, WB = 0.157, 0.092, -0.020                            # р. 12: верхняя полоса: верх, низ, отступ от лица
USPL, UB1 = 0.271, 0.557                                       # стык верхних крышек, правый край
WM = -0.055                                                    # щиток утоплен


def opening(half):
    r = [(UC + a, b) for a, b in half]; l = [(UC - a, b) for a, b in half[1:]]
    return B.smooth(r + l[::-1], 4)


def interp(T, x):
    x = abs(x)
    for (a, b), (c, d) in zip(T[:-1], T[1:]):
        if a <= x <= c:
            t = (x - a) / (c - a); t = t; return b + (d - b) * t
    return T[-1][1]


R1, R2, NB, NT = 0.010, 0.009, 0.030, 0.030
S0 = (NT - R1) + math.pi / 2 * R1


def SV(v):
    """Высота v на лице → длина s заготовки (верхняя полка NT, гиб R1, лицо, гиб R2, нижняя полка NB)."""
    return S0 + (VT - R1 - v)


SEND = SV(VB + R2) + math.pi / 2 * R2 + (NB - R2)


def cover_main(k):
    """561-54-85300 Cover: гнутая накладка с проёмами щитка, арки колонки, клавиш, радио, монитора; ниже — блок A/C."""
    P = X.path2([(VT, -NT), (VT, 0.0), (VB, 0.0), (VB, -NB)], [R1, R2], 6)
    op = opening(HALF0); low = [q for q in op if q[1] < VT - R1 - 0.002]
    rt = sorted([q for q in low if q[0] > UC], key=lambda q: -q[1]); lf = sorted([q for q in low if q[0] <= UC], key=lambda q: q[1])
    i = op.index(rt[0]); n = len(op); chain = []; j = i
    while op[j % n] in low:
        chain.append(op[j % n]); j += 1
    if len(chain) < len(low) - 1:
        chain = []; j = i
        while op[j % n] in low:
            chain.append(op[j % n]); j -= 1
    a0, a1 = -0.492, -0.236                                    # арка под колонку (рис. 550; в кадре закрыта рулём) — ОЦЕНКА ±15 мм
    arch = X.rpoly([(SEND, a0), (SV(0.022), a0), (SV(0.022), a1), (SEND, a1)], [0.0, 0.050, 0.050, 0.0], 8)
    out = [(SEND, UL)] + arch + [(SEND, UR), (0.0, UR), (0.0, chain[0][0] + 0.001)] + [(SV(v), u) for u, v in chain] + [(0.0, chain[-1][0] - 0.001), (0.0, UL)]
    H = lambda poly: [(SV(v), u) for u, v in poly]
    hol = []
    for r, cols in ((0.0505, 4), (0.0045, 4)):                 # левый блок: 2 × 4, шаг 26,5 мм
        hol.append(H(rr(-0.6805, r - 0.0195, -0.5775, r + 0.0195, 0.002)))
    hol += [H(X.circ(-0.654, -0.044, 0.0150, 24)), H(rr(-0.6275, -0.0645, -0.5785, -0.0245, 0.002)), H(X.circ(-0.554, 0.0045, 0.0085, 20))]
    hol += [H(rr(-0.133, 0.0355, -0.1085, 0.0745, 0.002)), H(X.circ(-0.063, 0.055, 0.0205, 32)), H(rr(-0.2165, -0.0155, -0.0245, 0.0245, 0.002))]
    hol += [H(rr(-0.212, -0.0765, -0.0225, -0.0235, 0.003)), H(rr(0.033, -0.0665, 0.2805 - 0.049, 0.0585, 0.006)), H(rr(0.2345, -0.0695, 0.2625, 0.0545, 0.003))]
    bm = bmesh.new(); X.bent(bm, out, hol, 0.003, P, lambda a, b, u: D.at(u, a, b), 0.0008)
    for a in (-0.5745, -0.5325):                               # выдавки под дополнительные клавиши (рис. 550; фото — квадраты слева от колонки)
        c = rr(a, -0.0645, a + 0.038, -0.0245, 0.002); pl(bm, D, c, 0.0003, [X.offset(c, 0.0006)], r=0.0, w=-0.0001)
    # кромка арки и правый торец
    q = X.rpoly([(a0, VB + 0.004), (a0, 0.022), (a1, 0.022), (a1, VB + 0.004)], [0, .05, .05, 0], 8); B.wall(bm, D, q, 0.003, -0.028, -0.0005)
    # рамка проёма щитка: дуга над полкой (на рис. 550 — часть накладки 1)
    oo = X.offset(op, -0.0065); pl(bm, D, oo, 0.012, [X.offset(op, 0.0002)], 0.002, w=-0.0165)
    k("dash_cover", "561-54-85300", bm, "int_plastic", 1150 * 0.9)
    bm = bmesh.new(); B.funnel(bm, D, opening(HALF0), -0.0015, opening(HALF1), WM - 0.004, 0.002)
    k("dash_meter_tunnel", "561-54-85300", bm, "int_black")
    # нижний блок: панель A/C, пепельница, скос с прикуривателем (лицо утоплено на 12 мм)
    f = D.sub(0, 0, -0.012)
    P2 = X.path2([(-0.088, 0.0), (-0.214, 0.0), (-0.232, -0.024), (-0.262, -0.040)], [0.014, 0.01], 6); s = lambda v: -0.088 - v
    bm = bmesh.new()
    X.bent(bm, [(0.0, 0.034), (P2[-1][0], 0.034), (P2[-1][0], UR), (0.0, UR)], [[(s(v), u) for u, v in rr(0.0605, -0.1615, 0.2445, -0.1085, 0.002)], [(s(v), u) for u, v in rr(0.0635, -0.2065, 0.2415, -0.1650, 0.002)]], 0.003, P2, lambda a, b, u: f.at(u, a, b), 0.0008)
    prof = [(-0.088, -0.001), (-0.212, -0.001), (-0.231, -0.025), (-0.262, -0.041), (-0.262, -0.100), (-0.088, -0.100)]
    for u in (0.0310, UR - 0.0032):
        X.plate(bm, f.at(u, 0, 0), D.v, D.n, D.u, X.rpoly(prof, 0.010), 0.0032, r=0.001)
    k("dash_cover_low", "561-54-85300", bm, "int_plastic")
    return hol


def cover_top(k, pn, tag, us, ends, vents):
    """Верхняя крышка 56B-54-15932 / 15942: дека к стеклу, скруглённая кромка, полоса с решётками, козырёк щитка."""
    y0 = 3.745; z0 = 4.222                                     # р. 14: передний край деки — ОЦЕНКА
    rings = []
    for u in us:
        du = u - UC; hump = interp(HOOD, du) if abs(du) < 0.24 else VBT
        vb = VBB
        if abs(du) < 0.187:
            vb = max(VBB, interp([(a, b + 0.0075) for a, b in HALF0[:8]], du))
        T0 = D.at(u, VBT, WB); T1 = D.at(u, hump, WB); r = min(0.012, 0.55 * (hump - vb)); pts = []
        end = V((T0.x, y0, z0)); th = 0.003
        for i in range(9):                                     # дека
            t = i / 9.0; base = end.lerp(T0, t); lift = (T1 - T0) * (t ** 1.4) if hump > VBT + 1e-5 else V()
            pts.append(base + lift)
        d1 = (pts[-1] - pts[-2]).normalized(); dn = -D.v; cr = T1
        a, b = cr - d1 * r, cr + dn * min(r, 0.6 * (hump - vb))
        for i in range(5):                                     # скруглённая кромка
            t = i / 4.0; pts.append(a * (1 - t) ** 2 + cr * 2 * t * (1 - t) + b * t * t)
        e = D.at(u, vb, WB); pts += [b.lerp(e, 0.5), e]
        inn = []
        for i, p in enumerate(pts):
            q = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; q.normalize(); n = V((0, q.z, -q.y)); n = n if n.dot(V((0, -1, 0.35))) > 0 else -n; inn.append(p + n * th)
        rings.append(pts + inn[::-1])
    bm = bmesh.new(); vs = [[bm.verts.new(B._bl(p)) for p in q] for q in rings]; m = len(vs[0])
    for a, b in zip(vs[:-1], vs[1:]):
        for j in range(m):
            l = (j + 1) % m; bm.faces.new((a[j], a[l], b[l], b[j]))
    bm.faces.new(vs[0][::-1]); bm.faces.new(vs[-1])
    for u0, u1 in vents:
        c = bmesh.new(); pl(c, D, rr(u0, 0.0985, u1, 0.1505, 0.003), 0.05, r=0.0, w=-0.045); B.cut(bm, c)
    k(tag, pn, bm, "int_plastic", smooth=40)


def grille(k, pn, name, u0, u1, wins):
    """Решётка обдува 20Y-979-2161 / 22U-979-2381: рамка, 6 поворотных ламелей, вертикальные створки за ними, рычажок (фото детали)."""
    f = D.sub(0, 0.1245, WB); bm = bmesh.new(); h = 0.0310
    hw = [rr(a, -0.0205, b, 0.0205, 0.004) for a, b in wins]
    pl(bm, f, rr(u0, -h, u1, h, 0.005), 0.0045, hw, 0.0015, w=0.0)
    for a, b in wins:
        B.funnel(bm, f, rr(a, -0.0205, b, 0.0205, 0.004), 0.0010, rr(a + 0.002, -0.0195, b - 0.002, 0.0195, 0.004), -0.042, 0.0015)
        n = max(5, int((b - a) / 0.0135))
        for i in range(n):                                     # вертикальные створки
            x = a + (b - a) * (i + 0.5) / n; pl(bm, Fr(f.at(x, 0, -0.030), f.n, f.v), rr(-0.010, -0.0188, 0.010, 0.0188, 0.0), 0.0010, r=0.0)
    k("dash_grille_" + name, pn, bm, "int_black")
    for w, (a, b) in enumerate(wins):
        for i in range(6):
            v = -0.0205 + 0.041 * (i + 0.5) / 6; p = f.at(0, v, -0.0065); bm = bmesh.new()
            g = Fr(f.at(a + 0.0012, v, -0.0065), f.v, f.n); pl(bm, g, X.stadium(0, 0, 0.0105, 0.0016, math.pi / 2, 4), b - a - 0.0024, r=0.0)
            if i == 3:                                         # рычажок
                pl(bm, f, rc((a + b) / 2, v, 0.013, 0.0045, 0.002), 0.009, r=0.001, w=-0.003)
            o = k("dash_louver_" + name, pn, bm, "int_black"); nd = "int_vent_%s%s_%d" % (name, "ab"[w] if len(wins) > 1 else "", i + 1)
            J(o, nd, "rot", p, f.u, -30, 30, "Ламель решётки обдува: наклон потока вверх-вниз; 6 ламелей окна поворачиваются вместе рычажком ламели 4", None, {"прямо": 0})


# ------------------------------------------------------------------ клавиши
def bezel(k, f, pn, w=0.0262, h=0.0405, iw=0.0195, ih=0.0325):
    bm = bmesh.new(); pl(bm, f, rc(0, 0, w, h, 0.0015), 0.0052, [rc(0, 0, iw, ih, 0.0015)], 0.0012, w=-0.0002)
    B.funnel(bm, f, rc(0, 0, iw, ih, 0.0015), 0.003, rc(0, 0, iw, ih, 0.0015), -0.024, 0.0014)
    pl(bm, f, rc(0, 0, iw + 0.002, ih + 0.002, 0.002), 0.002, w=-0.0245)
    return k("sw_bezel", pn, bm, "int_gloss")


def rocker(k, f, pn, node, name, symbol, func, det, style="50", on="", src="рис. 553", momentary=False, lit="int_lens_off"):
    """Клавиша: рамка, качающаяся часть (узел node, ±5° вокруг горизонтальной оси), знак, окно-лампа. style 50 / 60 / 70 / exh."""
    bezel(k, f, pn); piv = f.at(0, 0, -0.004)
    if style in ("50", "exh"):                                  # в модели клавиша стоит в «выкл.»: верх наружу на 5°
        f = f.sub(0, 0, -0.004, tx=5.0).sub(0, 0, 0.004)
    g = Fr(f.at(-0.0092, 0, 0), f.v, f.n); bm = bmesh.new()
    if style == "70":
        prof = [(-0.0155, -0.010), (-0.0155, 0.0035), (-0.0125, 0.0062), (0.0125, 0.0062), (0.0155, 0.0035), (0.0155, -0.010)]
    elif style == "60":
        prof = [(-0.0155, -0.010), (-0.0155, 0.0055), (-0.0050, 0.0048), (0.0050, 0.0048), (0.0155, 0.0055), (0.0155, -0.010)]
    else:
        prof = [(-0.0155, -0.010), (-0.0155, 0.0068), (0.0, 0.0032), (0.0155, 0.0068), (0.0155, -0.010)]
    pl(bm, g, X.rpoly(prof, 0.0010, 3), 0.0184, r=0.0008)
    lo, hi = (0.0, 4.0) if momentary and style != "60" else ((-5.0, 5.0) if style == "60" else (0.0, 10.0))
    o = k("sw_rocker", pn, bm, "int_gloss"); J(o, node, "rot", piv, -f.u if style != "70" else f.u, lo, hi, func, None, det)
    up = f.sub(0, 0.0078, 0.0051, tx=13.0); dn = f.sub(0, -0.0078, 0.0051, tx=-13.0)

    def glyph(fr, s, size, mat="int_mark_g", b=0.0):
        m = bmesh.new(); sym(m, fr, s, size, 0, b); q = k("sw_mark", pn, m, mat); J(q, node); sig(q, name + ": подсветка знака", "lights.position", "", 0, 1, src=src, color="зелёный", node=node, kind="backlight"); return q

    def lens(fr, w, h, b=0.0):
        m = bmesh.new(); pl(m, fr, rc(0, b, w, h, 0.0006), 0.0004, r=0.0); q = k("sw_lamp", pn, m, lit); J(q, node); sig(q, name + ": включено", on or node.replace("int_sw_", "switch."), "", 0, 1, src=src, color="оранжевый", node=node); return q
    if style == "50":
        glyph(dn, symbol, 0.0115, "int_orange" if symbol == "hazard" else "int_mark_g", -0.0005); lens(up, 0.0062, 0.0040, 0.0020)
    elif style == "exh":
        glyph(up, "I", 0.008, "int_mark", 0.002); glyph(dn, "O", 0.008, "int_mark", -0.002); m = bmesh.new(); sym(m, f.sub(0, 0, 0.0040), "gexh", 0.0095, w=0.0008); q = k("sw_mark", pn, m, "int_mark_g"); J(q, node)
    elif style == "70":
        m = bmesh.new(); pl(m, f.sub(0, 0, 0.0062), rc(0, 0, 0.0125, 0.0125, 0.0006), 0.0002, r=0.0); q = k("sw_window", pn, m, "int_smoke"); J(q, node); glyph(f.sub(0, 0, 0.0065), symbol, 0.0110)
    elif style == "60":
        for s, b, t in ((symbol[0], 0.0098, 0.0058), (symbol[1], 0.0, 0.0051), (symbol[2], -0.0098, 0.0058)):
            fr = f.sub(0, b, t); m = bmesh.new(); pl(m, fr, X.rc(0, 0, 0.012, 0.0072, 0.0006) if hasattr(X, "rc") else rc(0, 0, 0.012, 0.0072, 0.0006), 0.0002, r=0.0); q = k("sw_window", pn, m, "int_smoke"); J(q, node)
            if s in "12":
                m = bmesh.new(); text(m, fr, s, 0.0045, w=0.0003); q = k("sw_mark", pn, m, "int_mark_g"); J(q, node)
            elif s == "sq":
                m = bmesh.new(); pl(m, fr, rc(0, 0, 0.0036, 0.0036, 0.0), 0.0003, r=0.0, w=0.0003); q = k("sw_mark", pn, m, "int_mark_g"); J(q, node)
            else:
                m = bmesh.new(); sym(m, fr, s, 0.0070, w=0.0003); q = k("sw_mark", pn, m, "int_mark_g"); J(q, node)
    return o


def blank(k, f, fig):
    bm = bmesh.new(); pl(bm, f, rc(0, 0, 0.0262, 0.0405, 0.0015), 0.0030, r=0.0010, nr=3); pl(bm, f, rc(0, 0, 0.022, 0.034, 0.001), 0.012, r=0.0, w=-0.0118)
    for s in (-1, 1):
        pl(bm, f, rc(0, s * 0.0162, 0.010, 0.0016, 0.0003), 0.016, r=0.0, w=-0.0158)
    k("sw_blank", "56B-06-16761", bm, "int_black", fig=fig)


def switches(k):
    P1 = "23W-05-15850"; onoff = {"выкл.": 0, "вкл.": 10}; F = lambda u, v: D.sub(u, v, 0.0)
    cu = [-0.6675 + 0.0258 * i + 0.0005 for i in range(4)]; r1, r2, r3 = 0.0505, 0.0045, -0.0445
    k.fig = G53
    rocker(k, F(cu[0], r1), P1, "int_sw_side_lamp", "Боковой рабочий свет", "side", "Боковые фонари: фиксируется I / O", onoff, src="рис. 553 поз. 19")
    k.fig = GDF
    rocker(k, F(cu[1], r1), P1, "int_sw_defroster", "Обогрев лобового стекла", "defrost", "Обогрев стекла через реле 569-06-65610: фиксируется. Место — ОЦЕНКА", onoff, src="рис. 600 поз. 17")
    rocker(k, F(cu[2], r1), P1, "int_sw_mirror_heat", "Обогрев зеркал", "mirror", "Обогрев зеркал: фиксируется. Место — ОЦЕНКА", onoff, src="рис. 600 поз. 11")
    k.fig = G53
    rocker(k, F(cu[3], r1), "23W-05-15870", "int_sw_lamp_test", "Проверка ламп", "ltest", "Проверка монитора: пока нажата, лампы горят, стрелки проходят шкалу, внизу номер программы; возвратная", {"отпущена": 0, "нажата": 4}, "70", src="рис. 553 поз. 5", momentary=True)
    rocker(k, F(cu[0], r2), P1, "int_sw_beacon", "Проблесковый маяк", "beacon", "Проблесковый маяк: фиксируется", onoff, src="рис. 553 поз. 22")
    rocker(k, F(cu[1], r2), P1, "int_sw_fog", "Противотуманный свет", "fog", "Противотуманные фары: работают при включённых габаритах (ОЦЕНКА); фиксируется", onoff, src="рис. 553 поз. 20")
    rocker(k, F(cu[2], r2), "23W-05-15860", "int_sw_mon1", "Режим монитора 1", ["dia", "1", "sq"], "Переключатель режимов 1 монитора: вверх — ◇ (вход в меню, выбор), вниз — ■ (сброс, отмена); обе стороны возвратные", {"■": -5, "нейтр.": 0, "◇": 5}, "60", src="[М] стр. 282", momentary=True)
    rocker(k, F(cu[3], r2), "23W-05-15860", "int_sw_mon2", "Режим монитора 2", ["gt", "2", "lt"], "Переключатель режимов 2 монитора: вверх — «>» (дальше, код неисправности), вниз — «<» (назад); обе стороны возвратные", {"<": -5, "нейтр.": 0, ">": 5}, "60", src="[М] стр. 282", momentary=True)
    for u in (cu[2] - 0.0005, cu[3] - 0.0005):
        blank(k, F(u, r3), G53)
    bm = bmesh.new(); X.rev(bm, F(-0.654, r3).at(0, 0, 0), D.n, [(0.0, 0.0), (0.0185, 0.0), (0.0185, 0.002), (0.0165, 0.0045), (0.0130, 0.0050), (0.0, 0.0050)], 32); X.rev(bm, F(-0.654, r3).at(0, 0, -0.008), D.n, [(0.0, 0.0), (0.0145, 0.0), (0.0145, 0.008), (0.0, 0.008)], 24)
    k("sw_cap_round", "09415-01610", bm, "int_black")
    # яркость подсветки 569-06-61711: корпус за панелью, ручка с рифлением
    f = F(-0.554, 0.0045); bm = bmesh.new(); X.boxv(bm, f.at(-0.018, -0.018, -0.048), f.u, f.v, f.n, 0.036, 0.036, 0.040); X.rev(bm, f.at(0, 0, -0.008), f.n, [(0.0, 0.0), (0.0060, 0.0), (0.0060, 0.009), (0.0, 0.009)], 20); k("sw_rheostat_body", "569-06-61711", bm, "int_zinc", STL * 0.3)
    bm = bmesh.new(); knob_ribbed(bm, f, 0.0075, 0.017, 18); o = k("sw_rheostat_knob", "569-06-61711", bm, "int_black")
    J(o, "int_sw_rheostat", "rot", f.at(0, 0, 0), -f.n, 0, 270, "Яркость ночной подсветки щитка и знаков: по часовой — ярче. Угол 270° — ОЦЕНКА", None, {"мин.": 0, "макс.": 270})
    bm = bmesh.new(); sym(bm, f.sub(0, 0, 0.0172), "light", 0.0085); o = k("sw_mark", "569-06-61711", bm, "int_mark"); J(o, "int_sw_rheostat")
    # правый блок
    cr = [-0.2035 + 0.0278 * i for i in range(7)]; v = 0.0045
    rocker(k, F(-0.1208, 0.055), P1, "int_sw_hazard", "Аварийная сигнализация", "hazard", "Аварийная сигнализация: мигают все указатели поворота; фиксируется", onoff, src="рис. 553 поз. 4")
    blank(k, F(cr[0], v), G53)
    rocker(k, F(cr[1], v), P1, "int_sw_asr", "Противобуксовочная ASR", "asr", "ASR: 0 — выключена, 1 — включена (лампа 39); фиксируется", onoff, src="рис. 553 поз. 21")
    rocker(k, F(cr[2], v), P1, "int_sw_arsc", "Автозамедлитель ARSC", "arsc", "ARSC: система включена — лампа 41 READY; скорость задаётся рычажком на колонке; фиксируется", onoff, src="рис. 553 поз. 4")
    rocker(k, F(cr[3], v), "(без номера)", "int_sw_exh_brake", "Моторный тормоз", "gexh", "Моторный тормоз (выпуск): лампа 45. Назначение клавиши «O» на фото — ОЦЕНКА", onoff, "exh", src="фото dash8, разъём EXH")
    blank(k, F(cr[4], v), G53)
    rocker(k, F(cr[5], v), P1, "int_sw_aiss", "AISS LOW", "aiss", "Холостой ход: выкл. — AUTO (обороты выбирает контроллер), вкл. — LOW; фиксируется", onoff, src="рис. 553 поз. 4")
    rocker(k, F(cr[6], v), "23W-05-15870", "int_sw_power", "Режим мощности", "power", "Режим мощности: каждое нажатие меняет «мощный / экономичный»; при включении — экономичный; лампа 34; возвратная", {"отпущена": 0, "нажата": 4}, "70", src="рис. 553 поз. 5", momentary=True)
    # аварийное рулевое: кольцо 56B-06-16810, кнопка 568-95-11362
    f = F(-0.063, 0.055); bm = bmesh.new()
    prof = [(0.0160, -0.020), (0.0200, -0.020), (0.0200, 0.0), (0.0232, 0.0), (0.0238, 0.002), (0.0236, 0.006), (0.0222, 0.0088), (0.0202, 0.0095), (0.0182, 0.0085), (0.0170, 0.0060), (0.0160, 0.0050)]
    ring_rev(bm, f, prof, 40); k("sw_emerg_ring", "56B-06-16810", bm, "int_gloss")
    bm = bmesh.new(); ring_rev(bm, f, [(0.0128, -0.012), (0.0150, -0.012), (0.0150, 0.0065), (0.0142, 0.0078), (0.0128, 0.0078)], 36); X.rev(bm, f.at(0, 0, -0.052), f.n, [(0.0, 0.0), (0.0155, 0.0), (0.0155, 0.040), (0.0, 0.040)], 28)
    k("sw_emerg_body", "568-95-11362", bm, "int_chrome", STL * 0.4)
    bm = bmesh.new(); X.rev(bm, f.at(0, 0, -0.010), f.n, [(0.0, 0.0), (0.0124, 0.0), (0.0124, 0.0135), (0.0112, 0.0150), (0.0, 0.0155)], 32); o = k("sw_emerg_btn", "568-95-11362", bm, "int_btn_red")
    J(o, "int_sw_emerg_steer", "lin", f.at(), -f.n, 0, 0.004, "Аварийное рулевое: нажать — насос аварийного рулевого работает (лампа 26, подсветка кнопки). Включается и сам ≈ через 1 с после снятия стояночного тормоза; ход 4 мм — ОЦЕНКА", None, {"отпущена": 0, "нажата": 0.004})
    sig(o, "Аварийное рулевое: подсветка кнопки", "steering.emergency_active", "", 0, 1, src="рис. 553 поз. 2", color="красный", node="int_sw_emerg_steer")
    bm = bmesh.new(); sym(bm, f.sub(0, 0, 0.0057), "wheel", 0.0165, h=0.0004); o = k("sw_mark", "568-95-11362", bm, "int_white"); J(o, "int_sw_emerg_steer")


def ring_rev(bm, f, prof, seg):
    """Кольцо вращения с отверстием: замкнутый профиль (r, w)."""
    R = []
    for i in range(seg):
        a = 2 * math.pi * i / seg; c, s = math.cos(a), math.sin(a); R.append([f.at(r * c, r * s, w) for r, w in prof])
    B.loft(bm, R, closed=True)


def knob_ribbed(bm, f, r, h, n, w0=0.0):
    c = [((r if k % 4 < 2 else r * 0.90) * math.cos(2 * math.pi * k / (4 * n)), (r if k % 4 < 2 else r * 0.90) * math.sin(2 * math.pi * k / (4 * n))) for k in range(4 * n)]
    pl(bm, f, c, h, r=0.0, w=w0); X.rev(bm, f.at(0, 0, w0 + h - 0.0005), f.n, [(0.0, 0.0), (r * 0.88, 0.0), (r * 0.80, 0.0007), (0.0, 0.0007)], 24)


# ------------------------------------------------------------------ радио
def button(k, f, pn, node, poly, h, mat, func, travel=0.0012, w=0.0, r=0.0006):
    bm = bmesh.new(); pl(bm, f, poly, h, r=r, w=w); o = k("btn", pn, bm, mat); c = f.at(sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly), w)
    J(o, node, "lin", c, -f.n, 0, travel, func, None, {"отпущена": 0, "нажата": travel}); return o


def label(k, f, pn, items, mat="int_mark", node=None, h=0.0002):
    """Надписи одним телом: items = [(строка, размер, a, b)] или ("@знак", размер, a, b)."""
    bm = bmesh.new()
    for s, z, a, b in items:
        if s[0] == "@":
            sym(bm, f, s[1:], z, a, b, h=h)
        else:
            text(bm, f, s, z, a, b, h=h, res=2)
    o = k("label", pn, bm, mat)
    if node:
        J(o, node)
    return o


def radio(k):
    k.fig = G52; f0 = D.sub(-0.1172, -0.050, 0.0); pn = "56D-06-37130"
    bm = bmesh.new(); op = rc(0, 0, 0.1800, 0.0520, 0.002)
    pl(bm, f0, rc(0, 0, 0.1885, 0.0525, 0.003), 0.0032, [op], 0.0010); B.funnel(bm, f0, op, 0.0012, op, -0.030, 0.0013); k("radio_frame", "56B-06-26150", bm, "int_plastic")
    f = f0.sub(0, 0, -0.0055); bm = bmesh.new(); pl(bm, f, rc(0, 0, 0.1786, 0.0506, 0.0015), 0.0060, r=0.0008, w=-0.0060); X.boxv(bm, f.at(-0.089, -0.025, -0.150), f.u, f.v, f.n, 0.178, 0.050, 0.144)
    k("radio_body", pn, bm, "int_plastic_dk", 700)
    # раскладка по фото comfort7: 745 × 205 пкс лица = 178 × 50 мм → 0,239 мм/пкс
    gp = lambda x, y: ((x - 372) * 0.239e-3, (104 - y) * 0.239e-3)
    bm = bmesh.new()
    for L in ([gp(4, 88), gp(742, 88)], [gp(158, 2), gp(158, 88)], [gp(585, 2), gp(585, 88)], [gp(585, 88), gp(585, 203)]):
        pl(bm, f, B.ribbon(L, 0.0005), 0.0003, r=0.0)
    k("radio_lines", pn, bm, "int_black")
    B1 = "int_plastic"; tri = lambda x, y, d: [gp(x - 30, y - 20 * d), gp(x + 30, y - 20 * d), gp(x + 6, y + 26 * d), gp(x - 6, y + 26 * d)]
    for nd, x, d, s in (("vol_dn", 48, 1, "Громкость −"), ("vol_up", 118, -1, "Громкость +")):
        button(k, f, pn, "int_radio_" + nd, tri(x, 52, d), 0.0012, B1, s + ": возвратная")
        bm = bmesh.new(); q = [gp(x - 9, 52 - 8 * d), gp(x + 9, 52 - 8 * d), gp(x, 52 + 12 * d)]; pl(bm, f, q, 0.0002, r=0.0, w=0.0012); J(k("label", pn, bm, "int_mark"), "int_radio_" + nd)
    for i in range(6):
        x = 206 + 66 * i; button(k, f, pn, "int_radio_p%d" % (i + 1), rr(*gp(x - 31, 72), *gp(x + 31, 38), 0.001), 0.0012, B1, "Программа %d: нажать — выбрать, держать — записать" % (i + 1))
        label(k, f.sub(0, 0, 0.0012), pn, [(str(i + 1), 0.0040, *gp(x, 55))], node="int_radio_p%d" % (i + 1))
    for nd, x, d, s in (("tune_dn", 625, 1, "Настройка / часы −"), ("tune_up", 700, -1, "Настройка / часы +")):
        button(k, f, pn, "int_radio_" + nd, rr(*gp(x - 32, 72), *gp(x + 32, 38), 0.001), 0.0012, B1, s + ": возвратная")
        bm = bmesh.new(); q = [gp(x - 9, 55 - 8 * d), gp(x + 9, 55 - 8 * d), gp(x, 55 + 11 * d), gp(x - 9, 55 - 8 * d)]; pl(bm, f, X.offset(q[:3], -0.0003), 0.0002, [X.offset(q[:3], 0.0004)], r=0.0, w=0.0012); J(k("label", pn, bm, "int_mark"), "int_radio_" + nd)
    c = gp(82, 146); button(k, f, pn, "int_radio_power", X.circ(c[0], c[1], 0.0075, 28), 0.0015, B1, "Питание радио: вкл. / выкл.; возвратная"); label(k, f.sub(0, 0, 0.0015), pn, [("@pwr", 0.0065, *c)], node="int_radio_power")
    for nd, x, t, s in (("band", 452, "AM/FM", "Диапазон AM / FM, вход AUX"), ("disp", 535, "DISP", "Индикация часы / частота; с TIME ADJ — установка часов"), ("sound", 660, "SOUND", "Тембр и баланс; держать — AUTO PRESET")):
        button(k, f, pn, "int_radio_" + nd, rr(*gp(x - 32, 164), *gp(x + 32, 132), 0.0008), 0.0012, B1, s + "; возвратная"); label(k, f.sub(0, 0, 0.0012), pn, [(t, 0.0026, *gp(x, 148))], node="int_radio_" + nd)
    label(k, f, pn, [("VOLUME", 0.0028, *gp(82, 14)), ("PRESET", 0.0028, *gp(372, 14)), ("TUNING/TIME", 0.0028, *gp(662, 14)), ("AUX", 0.0024, *gp(452, 113)), ("TIME ADJ", 0.0024, *gp(535, 113)), ("AUTO PRESET", 0.0024, *gp(660, 113))])
    bm = bmesh.new(); o0 = gp(620, 192); X.logo(bm, "KOMATSU", f.at(o0[0], o0[1], 0.0), f.u, f.v, f.n, 0.026, 0.0002); k("label", pn, bm, "int_white")
    bm = bmesh.new(); pl(bm, f, rr(*gp(176, 178), *gp(382, 102), 0.0015), 0.0010, r=0.0004); k("radio_lcd_frame", pn, bm, "int_black")
    bm = bmesh.new(); pl(bm, f, rr(*gp(184, 172), *gp(374, 108), 0.0006), 0.0002, r=0.0, w=0.0010); o = k("radio_lcd", pn, bm, "int_lcd"); sig(o, "Радио: часы / частота", "radio.display_text", "", 0, 0, src="[J26] стр. 7", kind="display")
    bm = bmesh.new(); text(bm, f, "12:00", 0.0088, *gp(279, 140), w=0.0013, fnt="DejaVuSansMono-Bold"); o = k("radio_lcd_text", pn, bm, "int_lcd_seg"); o["text"] = "12:00"; sig(o, "Радио: строка", "radio.display_text", "", 0, 0, src="[J26] стр. 7", kind="display")


# ------------------------------------------------------------------ монитор заднего вида
def rear_monitor(k):
    k.fig = G50; pn = "561-54-85300"
    f = D.sub(0.1405, -0.0015, 0.0); a = rr(-0.1075, -0.065, 0.091, 0.060, 0.006); b = rc(0.0, 0.0, 0.1690, 0.1170, 0.003)
    bm = bmesh.new(); B.funnel(bm, f, a, -0.0008, b, -0.026, 0.002); k("rvm_recess", pn, bm, "int_plastic")
    fm = f.sub(0, 0, -0.030); pm = "(без номера)"
    bm = bmesh.new(); s = rc(0, 0, 0.1524, 0.0914, 0.001); pl(bm, fm, rc(0, 0, 0.1670, 0.1150, 0.003), 0.0060, [s], 0.0015); X.boxv(bm, fm.at(-0.082, -0.056, -0.024), fm.u, fm.v, fm.n, 0.164, 0.112, 0.0235); k("rvm_case", pm, bm, "int_black", fig="W3155-002001")
    bm = bmesh.new(); pl(bm, fm, rc(0, 0, 0.1522, 0.0912, 0.001), 0.0010, r=0.0, w=0.0006); o = k("rvm_screen", pm, bm, "int_screen", B.GLS, fig="W3155-002001"); sig(o, "Монитор заднего вида: изображение камеры", "camera.rear.image", "", 0, 1, src="[J26] стр. 7; [М] стр. 275", kind="display", note="экран 152,4 × 91,4 мм (7″, 15:9); при выкл. — чёрный")
    rvm_image(k, fm)
    g = D.sub(0.2482, -0.0075, 0.0); bm = bmesh.new(); ovs = [X.stadium(0, y, 0.0415, 0.0185, math.pi / 2, 8) for y in (0.0320, -0.0305)]
    pl(bm, g, rc(0, 0, 0.0325, 0.1270, 0.003), 0.0030, [X.offset(q, -0.0002) for q in ovs], 0.0012)
    k("rvm_sw_panel", "561-54-85300", bm, "int_plastic_dk")
    for y, nd, nm, s1, s2, fn, dt, sg in ((0.0320, "int_sw_rvm_bright", "Яркость монитора", "sun+", "sun-", "Яркость монитора заднего вида: вверх — ярче, вниз — темнее; возвратная", {"−": -6, "нейтр.": 0, "+": 6}, "camera.rear.brightness"),
                                          (-0.0305, "int_sw_rvm_mode", "Режим монитора", "truckon", "truck", "Режим монитора заднего вида: вверх — изображение всегда, вниз — только на заднем ходу; фиксируется", {"только R": -6, "всегда": 6}, "camera.rear.mode")):
        h = g.sub(0, y, 0.0); bm = bmesh.new(); st = X.stadium(0, 0, 0.0530, 0.0295, math.pi / 2, 10)
        pl(bm, h, st, 0.0062, [X.offset(X.stadium(0, 0, 0.0415, 0.0185, math.pi / 2, 10), -0.0004)], 0.0024, w=0.0, nr=4); k("rvm_sw_ring", "(без номера)", bm, "int_black")
        bm = bmesh.new(); m = Fr(h.at(-0.0089, 0, 0), h.v, h.n); pl(bm, m, X.rpoly([(-0.0202, -0.010), (-0.0202, 0.0052), (0, 0.0026), (0.0202, 0.0052), (0.0202, -0.010)], 0.0012, 3), 0.0178, r=0.0035, nr=3)
        o = k("rvm_rocker", "(без номера)", bm, "int_gloss"); J(o, nd, "rot", h.at(0, 0, -0.004), -h.u, -6, 6, fn, None, dt); sig(o, nm, sg, "", -1, 1, src="[М] стр. 275", kind="input")
        for s, sn in ((s1, 1), (s2, -1)):
            bm = bmesh.new(); sym(bm, h.sub(0, sn * 0.0118, 0.0043, tx=sn * 7.4), s, 0.0092); J(k("sw_mark", "(без номера)", bm, "int_mark"), nd)


# ------------------------------------------------------------------ кондиционер, пепельница, замок, прикуриватель
def aircon(k):
    k.fig = GAC; pn = "561-07-81142"; f = D.sub(0.1525, -0.135, -0.0135); q = lambda x, y: ((x - 720) * 0.155e-3, (292 - y) * 0.155e-3)
    bm = bmesh.new(); pl(bm, f, rc(0, 0, 0.1828, 0.0515, 0.0015), 0.0050, r=0.0008, w=-0.0050); X.boxv(bm, f.at(-0.080, -0.024, -0.070), f.u, f.v, f.n, 0.160, 0.048, 0.0655); k("ac_panel", pn, bm, "int_plastic_dk", 900)
    bm = bmesh.new(); L = []
    for x0, y0, x1, y1 in ((180, 225, 405, 155), (180, 320, 405, 250), (1115, 225, 1275, 155), (1115, 320, 1275, 250), (1115, 412, 1275, 345)):
        a, b = q(x0, y0), q(x1, y1); c = rr(a[0], a[1], b[0], b[1], 0.0050, 6); pl(bm, f, c, 0.0002, [X.offset(c, 0.0003)], r=0.0)
    a, b = q(430, 428), q(1010, 148); c = rr(a[0], a[1], b[0], b[1], 0.0025, 5); pl(bm, f, c, 0.0002, [X.offset(c, 0.0005)], r=0.0); k("ac_lines", pn, bm, "int_mark")
    for nd, x, y, s, t in (("defrost", 367, 190, "defrost", "Обдув стекла (дефростер): вкл. / выкл."), ("mode", 367, 285, "face", "Режим выдува по кругу: лицо → лицо и ноги → ноги"), ("recirc", 1155, 190, "recirc", "Рециркуляция / наружный воздух"), ("ac", 1155, 285, "ac", "Компрессор кондиционера A/C: вкл. / выкл."), ("main", 1152, 378, "pwr", "Общий выключатель кондиционера")):
        c = q(x, y); button(k, f, pn, "int_ac_" + nd, X.circ(c[0], c[1], 0.0055, 24), 0.0016, "int_mark", t + "; возвратная"); label(k, f.sub(0, 0, 0.0016), pn, [("A/C", 0.0024, *c) if nd == "ac" else ("@" + s, 0.0072, *c)], "int_black", "int_ac_" + nd)
    for nd, x, y, d, t in (("fan_up", 1068, 222, 1, "Вентилятор ▲: LO → M1 → M2 → HI"), ("fan_dn", 1068, 340, -1, "Вентилятор ▼: HI → M2 → M1 → LO")):
        c = q(x, y); button(k, f, pn, "int_ac_" + nd, X.circ(c[0], c[1], 0.0042, 20), 0.0014, "int_plastic_dk", t + "; возвратная"); bm = bmesh.new(); pl(bm, f, [(c[0] - 0.0022, c[1] - 0.0014 * d), (c[0] + 0.0022, c[1] - 0.0014 * d), (c[0], c[1] + 0.0022 * d)], 0.0002, r=0.0, w=0.0014); J(k("label", pn, bm, "int_mark"), "int_ac_" + nd)
    for nd, x, d, t in (("temp_dn", 650, -1, "Температура ◄ холоднее, 8 ступеней"), ("temp_up", 790, 1, "Температура ► теплее, 8 ступеней")):
        c = q(x, 385); button(k, f, pn, "int_ac_" + nd, X.circ(c[0], c[1], 0.0045, 20), 0.0014, "int_plastic_dk", t + "; возвратная"); bm = bmesh.new(); pl(bm, f, [(c[0] - 0.0014 * d, c[1] - 0.0024), (c[0] - 0.0014 * d, c[1] + 0.0024), (c[0] + 0.0022 * d, c[1])], 0.0002, r=0.0, w=0.0014); J(k("label", pn, bm, "int_mark"), "int_ac_" + nd)
    label(k, f, pn, [("HI", 0.0026, *q(1068, 170)), ("LO", 0.0026, *q(1068, 395)), ("@fan", 0.0070, *q(1068, 283))])
    for x0, x1, m in ((480, 605, "int_blue"), (835, 955, "int_scale_red")):
        bm = bmesh.new(); a, b = q(x0, 400), q(x1, 375); pl(bm, f, rr(a[0], a[1], b[0], b[1], 0.0005), 0.0002, r=0.0); k("ac_bar", pn, bm, m)
    a, b = q(460, 322), q(970, 183); bm = bmesh.new(); pl(bm, f, rr(a[0], a[1], b[0], b[1], 0.001), 0.0004, r=0.0); o = k("ac_lcd", pn, bm, "int_lcd"); sig(o, "Кондиционер: ЖК", "hvac.power", "", 0, 1, src="[М] стр. 272", kind="display")
    # сегменты: температура 8, вентилятор 4, знаки 5 ([М] стр. 272: 308…422 × 232…272 пкс рисунка)
    g = lambda x, y: (a[0] + (x - 283) / (428 - 283) * (b[0] - a[0]), a[1] + (272 - y) / 44.0 * (b[1] - a[1]))
    for i in range(8):
        bm = bmesh.new(); p0, p1 = g(329 + 6.0 * i, 263), g(333.6 + 6.0 * i, 247); pl(bm, f, X.rect(p0[0], p0[1], p1[0], p1[1]), 0.0002, r=0.0, w=0.0005); o = k("ac_seg_temp", pn, bm, "int_lcd_seg"); sig(o, "Кондиционер: ступень температуры %d" % (i + 1), "hvac.temp_level", "ступень", 1, 8, {"виден при": ">= %d" % (i + 1)}, src="[М] стр. 272", kind="segment", node="ac_temp_%d" % (i + 1))
    for i in range(4):
        bm = bmesh.new(); p0, p1 = g(390, 268 - 8.4 * i), g(393 + 2.3 * (i + 1), 268 - 8.4 * i - 7.0); pl(bm, f, X.rect(p0[0], p0[1], p1[0], p1[1]), 0.0002, r=0.0, w=0.0005); o = k("ac_seg_fan", pn, bm, "int_lcd_seg"); sig(o, "Кондиционер: ступень вентилятора %d" % (i + 1), "hvac.fan_level", "ступень", 0, 4, {"виден при": ">= %d" % (i + 1), "1": "LO", "2": "M1", "3": "M2", "4": "HI"}, src="[М] стр. 272", kind="segment", node="ac_fan_%d" % (i + 1))
    for s, x, y, z, nm, sg in (("defrost", 294, 241, 0.0068, "дефростер", "hvac.defrost"), ("face", 297, 260, 0.0072, "режим «лицо»", "hvac.mode_face"), ("foot", 309, 260, 0.0072, "режим «ноги»", "hvac.mode_foot"), ("recirc", 411, 243, 0.0080, "рециркуляция", "hvac.recirculation"), ("ac", 411, 260, 0.0068, "A/C", "hvac.ac_on")):
        bm = bmesh.new(); sym(bm, f, s, z, *g(x, y), w=0.0005, h=0.0002); o = k("ac_icon", pn, bm, "int_lcd_seg"); sig(o, "Кондиционер: " + nm, sg, "", 0, 1, src="[М] стр. 272", kind="segment", node="ac_icon_" + s)
    # пепельница YMGT169-00170A: ящик под панелью A/C (рис. 550 поз. 2)
    k.fig = G50; f = D.sub(0.1525, -0.1858, -0.0125); bm = bmesh.new(); pl(bm, f, rc(0, 0, 0.1765, 0.0400, 0.002), 0.0035, r=0.0012); pl(bm, f, rr(-0.0800, 0.0135, 0.0800, 0.0165, 0.001), 0.0020, r=0.0008, w=0.0035)
    c0 = rc(0, 0, 0.170, 0.034, 0.003); pl(bm, f, c0, 0.0020, r=0.0, w=-0.0600); B.funnel(bm, f, X.offset(c0, 0.0018), -0.0585, X.offset(c0, 0.0018), 0.0004, 0.0018)
    o = k("ashtray", "YMGT169-00170A", bm, "int_plastic"); J(o, "int_ashtray", "lin", f.at(), D.n, 0, 0.050, "Пепельница: выдвинуть на себя; ход 50 мм — ОЦЕНКА", None, {"закрыта": 0, "открыта": 0.050})
    # выступ замка зажигания (часть накладки 561-54-85300) и замок 08086-40000
    f = D.sub(-0.0065, -0.133, 0.0); bm = bmesh.new(); hq = rc(0, -0.0015, 0.0350, 0.0330, 0.002)
    B.loft(bm, [[f.at(*p, w) for p in rc(0, 0, a, b, r, 5)] for a, b, r, w in ((0.0760, 0.0720, 0.008, -0.075), (0.0745, 0.0700, 0.008, -0.030), (0.0690, 0.0620, 0.007, -0.006), (0.0660, 0.0590, 0.006, -0.0010), (0.0640, 0.0570, 0.005, 0.0))])
    c = bmesh.new(); pl(c, f, hq, 0.040, r=0.0, w=-0.030); B.cut(bm, c); c = bmesh.new(); X.rev(c, f.sub(0, -0.001).at(0, 0, -0.10), f.n, [(0.0, 0.0), (0.0148, 0.0), (0.0148, 0.12), (0.0, 0.12)], 28); B.cut(bm, c); k("ign_boss", "561-54-85300", bm, "int_plastic")
    k.fig = G53; h = f.sub(0, -0.0015, -0.0120); bm = bmesh.new(); pl(bm, h, rc(0, 0, 0.0342, 0.0322, 0.002), 0.002, r=0.0005, w=-0.002); k("ign_plate", "08086-40000", bm, "int_black")
    bm = bmesh.new(); X.rev(bm, h.at(0, 0, -0.045), h.n, [(0.0, 0.0), (0.0145, 0.0), (0.0145, 0.030), (0.0110, 0.032), (0.0110, 0.0500), (0.0135, 0.0500), (0.0135, 0.0530), (0.0125, 0.0545), (0.0088, 0.0545), (0.0088, 0.0530), (0.0, 0.0530)], 32); k("ign_body", "08086-40000", bm, "int_chrome", STL * 0.5)
    bm = bmesh.new(); X.rev(bm, h.at(0, 0, 0.0081), h.n, [(0.0, 0.0), (0.0083, 0.0), (0.0083, 0.0018), (0.0, 0.0018)], 28); o = k("ign_rotor", "08086-40000", bm, "int_zinc", STL)
    J(o, "int_ignition", "rot", h.at(), -h.n, 0, 90, "Замок зажигания: ВЫКЛ. — ВКЛ. — ПУСК (возвратный в ВКЛ.). Пуск — только при рычаге КПП в N. Углы 0 / 45 / 90° и возврат — ОЦЕНКА; отдельное положение ACC не подтверждено", None, {"ВЫКЛ.": 0, "ВКЛ.": 45, "ПУСК": 90})
    sig(o, "Замок зажигания", "engine.key_position", "", 0, 2, {"0": "OFF", "1": "ON", "2": "START"}, src="[М] стр. 282; рис. 553 поз. 1", kind="input")
    bm = bmesh.new(); m = Fr(h.at(-0.0009, 0, 0.0090), h.v, h.n); pl(bm, m, X.rpoly([(-0.0042, 0.0), (0.0042, 0.0), (0.0042, 0.012), (0.0125, 0.016), (0.0135, 0.030), (0.0080, 0.036), (-0.0080, 0.036), (-0.0135, 0.030), (-0.0125, 0.016), (-0.0042, 0.012)], 0.0025, 4), 0.0018, [X.circ(0, 0.0295, 0.0030, 14)], 0.0003); J(k("ign_key", "08086-40000", bm, "int_zinc", STL), "int_ignition")
    # прикуриватель 20Y-06-23472 на скосе
    f = D.sub(0.2130, -0.2405, -0.0320, tx=-38.0); bm = bmesh.new(); pl(bm, f, rc(0, 0, 0.0520, 0.0370, 0.003), 0.0030, [rc(0, 0, 0.0350, 0.0290, 0.002)], 0.001); k("lighter_frame", "561-54-85300", bm, "int_plastic")
    bm = bmesh.new(); ring_rev(bm, f, [(0.0112, -0.040), (0.0125, -0.040), (0.0125, 0.0020), (0.0150, 0.0020), (0.0152, 0.0044), (0.0112, 0.0044)], 32); k("lighter_ring", "20Y-06-23472", bm, "int_chrome", STL * 0.4); bm = bmesh.new(); pl(bm, f, rc(0, 0, 0.0350, 0.0290, 0.002), 0.0012, [X.circ(0, 0, 0.0126, 28)], 0.0003, w=0.0002); k("lighter_socket", "20Y-06-23472", bm, "int_black")
    bm = bmesh.new(); X.rev(bm, f.at(0, 0, -0.034), f.n, [(0.0, 0.0), (0.0095, 0.0), (0.0095, 0.034), (0.0072, 0.036), (0.0072, 0.046), (0.0098, 0.050), (0.0118, 0.056), (0.0112, 0.062), (0.0080, 0.0665), (0.0, 0.0680)], 32); o = k("lighter_plug", "20Y-06-23472", bm, "int_chrome", STL * 0.4)
    J(o, "int_lighter", "lin", f.at(), -f.n, 0, 0.007, "Прикуриватель: вдавить — нагрев; через ≈ 15 с (ОЦЕНКА) выскакивает сам. Ход 7 мм — ОЦЕНКА", None, {"ожидание": 0, "нагрев": 0.007}); sig(o, "Прикуриватель", "cab.lighter", "", 0, 1, src="рис. 553 поз. 12", kind="input")


# ------------------------------------------------------------------ бардачок, полка, торцы, обдув стекла, каркас
def right_side(k):
    k.fig = G50
    P = X.path2([(0.0835, -0.022), (0.0835, 0.0), (0.0625, 0.0030), (0.0605, 0.0012), (-0.0700, 0.0062), (-0.0735, 0.0085), (-0.0935, -0.0070), (-0.0935, -0.0110)], [0.006, 0.02, 0.001, 0.02, 0.002, 0.003, 0.002], 4)
    S = P[-1][0]; s = lambda v: (0.022 - 0.006) + math.pi / 2 * 0.006 + (0.0835 - 0.006 - v); u0, u1 = 0.2672, 0.6245
    slot = [(s(v), u) for u, v in rr(0.3720, 0.0290, 0.5280, 0.0545, 0.003)]
    bm = bmesh.new(); X.bent(bm, [(0, u0), (S, u0), (S, u1), (0, u1)], [slot], 0.003, P, lambda a, b, u: D.at(u, a, b), 0.0008)
    prof = [(b, c) for _, b, c, _ in P]
    for u in (u0 + 0.0002, u1 - 0.0032):
        X.plate(bm, D.at(u, 0, 0), D.v, D.n, D.u, X.clean([(a, b - 0.0010) for a, b in prof] + [(-0.0915, -0.0110), (-0.0660, -0.045), (0.0825, -0.045)]), 0.0030, r=0.0005)
    B.funnel(bm, D, rr(0.3720, 0.0290, 0.5280, 0.0545, 0.003), 0.0002, rr(0.3740, 0.0290, 0.5260, 0.0525, 0.003), -0.022, 0.002); pl(bm, D, rr(0.3730, 0.0280, 0.5270, 0.0535, 0.003), 0.002, r=0.0, w=-0.0235)
    o = k("glove_lid", "56B-54-15972", bm, "int_plastic"); hp = D.at(0, -0.0920, -0.0095)
    J(o, "int_glove_lid", "rot", hp, D.u, 0, 60, "Крышка бардачка: потянуть за щель — откидывается вниз на шипах нижней кромки (фото детали). Угол 60° — ОЦЕНКА", None, {"закрыта": 0, "открыта": 60})
    bm = bmesh.new(); w = 0.2500; g = D.sub(0.3245, -0.0350, 0.0046, tx=2.2); X.logo(bm, "KOMATSU", g.at(), g.u, g.v, g.n, w, 0.0016); J(k("glove_logo", "56B-54-15972", bm, "int_plastic"), "int_glove_lid")
    # ящик и нижняя полка 561-54-15920
    bm = bmesh.new(); a = rr(0.2760, -0.0800, 0.6140, 0.0700, 0.006); b = rr(0.2860, -0.0700, 0.6040, 0.0600, 0.008); B.funnel(bm, D, a, -0.0270, b, -0.150, 0.0025); pl(bm, D, X.offset(b, -0.0020), 0.0025, r=0.0, w=-0.1520); k("glove_bin", "561-54-15920", bm, "int_plastic_dk")
    f = D.sub(0, 0, -0.012); bm = bmesh.new(); op = rr(0.2875, -0.1930, 0.5360, -0.0990, 0.010)
    out = X.rpoly([(0.2680, -0.0900), (0.2680, -0.2170), (0.5450, -0.2170), (0.5690, -0.1950), (0.5690, -0.0900)], [0.0, 0.004, 0.02, 0.02, 0.0], 5)
    pl(bm, f, out, 0.0200, [op], 0.0060, w=-0.0200, nr=4); inn = rr(0.2950, -0.1850, 0.5280, -0.1020, 0.010); lin = bmesh.new(); B.funnel(lin, f, op, -0.0060, inn, -0.095, 0.0025); pl(lin, f, X.offset(inn, -0.0020), 0.0025, r=0.0, w=-0.0970); k("glove_shelf_liner", "561-54-15920", lin, "int_beige", smooth=40)      # внутри полка бежевая (фото dash8, a.jpg)
    B.loft(bm, [[f.at(*p, w) for p in q] for q, w in ((out, -0.0195), (X.offset(out, 0.004), -0.040), (X.offset(out, 0.012), -0.055), (X.offset(out, 0.012), -0.060), (X.offset(out, 0.016), -0.060), (X.offset(out, 0.016), -0.054), (X.offset(out, 0.008), -0.039), (X.offset(out, 0.004), -0.0195))], closed=True)
    k("glove_shelf", "561-54-15920", bm, "int_plastic", smooth=40)
    for u in (0.3400, 0.4480):
        bm = bmesh.new(); X.rev(bm, f.at(u, -0.135, -0.0945), f.n, [(0.0, 0.0), (0.0095, 0.0), (0.0095, 0.0015), (0.0080, 0.0028), (0.0, 0.0030)], 24); k("shelf_cap", "09415-00506", bm, "int_black", RUB)
    # торцы 569-54-85951 / 85961 (рис. 550: пятиугольная боковина с 4 винтами; правый — выше, с выступом под полосу)
    L = lambda pts: [((D.at(0, v, w)).z, (D.at(0, v, w)).y) for v, w in pts]
    dk = lambda x: (4.222, 3.745)
    for pn, x, pts, s in (("569-54-85951", 1.885 - UL, [(VBT - 0.004, WB + 0.001), (VT, WB), (VT, 0.0), (VB + 0.004, 0.0), (VB, -0.028), (VB - 0.02, -0.12)], 1), ("569-54-85961", 1.885 - 0.5575, [(VBT - 0.004, WB + 0.001), (0.0905, WB), (0.0905, -0.028), (-0.060, -0.030), (-0.100, -0.082), (-0.205, -0.086), (-0.200, -0.12)], -1)):
        poly = L(pts) + [(4.150, 3.46 if s > 0 else 3.44), (4.215, 3.60), (4.222, 3.745)]; w = 0.022 if s > 0 else 0.040
        bm = bmesh.new(); X.plate(bm, (x, 0, 0) if s > 0 else (x - w, 0, 0), EZ, EY, EX, X.rpoly(X.ccw(poly), 0.010, 4), w, r=0.007, nr=4); k("dash_end", pn, bm, "int_plastic")
        for z, y in ((4.02, 3.76), (4.15, 3.71), (4.03, 3.62), (4.13, 3.56)):
            k.screw("01245-00616", 0.006, 0.016, (x + s * w if s > 0 else x - w, y, z), (s, 0, 0), wpn="01643-70623")
    # полоса обдува стекла 561-54-85483: два поля щелей, 4 винта, две торцевые накладки
    k.fig = G51; a = V((0, 3.7425, 4.216)); d = V((0, -0.35, 1.0)).normalized(); fs = Fr((1.885 + 0.690, a.y, a.z), (-1, 0, 0), d); LL = 1.335
    sl = [rr(u0 + 0.0125 * i, 0.012, u0 + 0.0125 * i + 0.0095, 0.018, 0.0015, 2) for u0 in (0.09, 0.80) for i in range(35)]
    bm = bmesh.new(); pl(bm, fs, X.rect(0, 0, LL, 0.034), 0.0020, sl, 0.0006); k("defrost_strip", "561-54-85483", bm, "int_black")
    for x in (-0.001, LL + 0.001):
        bm = bmesh.new(); pl(bm, fs, rr(x - 0.004, -0.004, x + 0.004, 0.038, 0.002), 0.0050, r=0.0015, w=-0.0012); k("defrost_end", "421-54-22520", bm, "int_black", RUB)
    for x in (0.03, 0.62, 0.70, LL - 0.03):
        k.screw("01245-00616", 0.006, 0.016, fs.at(x, 0.007, 0.002), fs.n, wpn="01643-70623")
    # винты верхних крышек (по 2…3 вдоль деки), низа накладки и полки
    k.fig = G50
    for u in (-0.66, -0.12, 0.235, 0.310, 0.520):
        p = V((1.885 - u, 3.745, 4.222)).lerp(D.at(u, VBT, WB), 0.10); n = (D.at(0, VBT, WB) - V((1.885, 3.745, 4.222))).cross(V((1, 0, 0))).normalized(); n = n if n.y > 0 else -n; k.screw("01245-00616", 0.006, 0.016, p + n * 0.0002, n, wpn="01643-70623")
    for u in (-0.695, -0.53, -0.215, -0.08):
        k.screw("01245-00616", 0.006, 0.016, D.at(u, VB, -0.016), -D.v, wpn="01643-70623")
    for u in (0.055, 0.245):
        k.screw("01245-00616", 0.006, 0.016, D.at(u, -0.262, -0.0525) + D.v * 0.0055, D.n, wpn="01643-70623")
    for u in (0.30, 0.52):
        k.screw("01245-00616", 0.006, 0.016, D.at(u, -0.2065, -0.0120), D.n, wpn="01643-70623")


def ducts(k):
    """561-07-82112 Duct: короба за решётками и общая труба под декой (рис. 551 поз. 1); за щитком труба упрощена — ОЦЕНКА."""
    k.fig = G51; bm = bmesh.new()
    for a, b in ((-0.6885, -0.5775), (-0.0960, 0.1400), (0.4410, 0.5510)):
        c = rr(a - 0.001, 0.0995, b + 0.001, 0.1495, 0.004); d = rr(a + 0.004, 0.0880, b - 0.004, 0.1330, 0.004); B.funnel(bm, D, c, WB - 0.0430, d, -0.1300, 0.0018); pl(bm, D, X.offset(X.ccw(d), -0.0012), 0.0020, r=0.0, w=-0.1322)
    X.boxv(bm, (1.340, 3.6800, 4.1090), EX, EY, EZ, 1.235, 0.0520, 0.0700); k("dash_duct", "561-07-82112", bm, "int_black")


def rvm_image(k, fm):
    """Слой изображения монитора заднего вида: отдельная деталь int_rvm_image с развёрткой 0…1 и светящимся материалом int_rvm_picture. Картинка
    data/hd785_cab_rvm.jpg — снимок камерой модели (hd785_rear_panel) на задние колёса, зеркально; игра подставляет сюда живой вид камеры."""
    m = bpy.data.materials.get("int_rvm_picture")
    if m is None:
        m = bpy.data.materials.new("int_rvm_picture"); m.use_nodes = True; n = m.node_tree; b = n.nodes["Principled BSDF"]; t = n.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "hd785_cab_rvm.jpg")); t.image.pack()
        n.links.new(t.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 0.42; b.inputs["Base Color"].default_value = (0.004, 0.004, 0.005, 1.0); b.inputs["Roughness"].default_value = 0.45; b.inputs["Specular IOR Level"].default_value = 0.10
    k.M["int_rvm_picture"] = m; w, h = 0.1500, 0.0900; bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); Q = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]; t = 0.0002
    lo, hi = ([bm.verts.new(B._bl(fm.at(a, b, z))) for a, b in Q] for z in (0.0017, 0.0017 + t))
    for f in [hi, lo[::-1]] + [(lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]) for i in range(4)]:
        f = bm.faces.new(f)
        for l in f.loops:
            g = min(range(4), key=lambda i: (min((l.vert.co - lo[i].co).length, (l.vert.co - hi[i].co).length))); l[uv].uv = (Q[g][0] / w + 0.5, Q[g][1] / h + 0.5)
    o = k("rvm_image", "(без номера) Image", bm, "int_rvm_picture", 1.0, fig="W3155-002001"); o["display_layer"] = "camera.rear.image"; o["note"] = "слой изображения: включён — виден; выключен — скрыть деталь"
    return o


def carcass(k):
    """561-86-88210 Instrument Panel: стальной каркас за облицовкой — задний лист, полки, боковины, нижняя балка, 6 болтов M10×20."""
    k.fig = G49; bm = bmesh.new(); x0 = 1.885 - 0.56; Lx = 0.56 + 0.70
    P = X.path2([(3.735, 4.165), (3.735, 4.205), (3.470, 4.205), (3.470, 4.175)], 0.006, 4)
    X.bent(bm, [(0, 0), (P[-1][0], 0), (P[-1][0], Lx), (0, Lx)], [], 0.0023, P, lambda y, z, u: V((x0 + u, y, z)), 0.0005)
    P = X.path2([(3.560, 4.196), (3.560, 3.905), (3.585, 3.905)], 0.006, 4)                                # поддон под проводкой слева и в середине
    for a, b in ((1.950, 2.095), (2.395, 1.885 + 0.695)):
        X.bent(bm, [(0, 0), (P[-1][0], 0), (P[-1][0], b - a), (0, b - a)], [], 0.0020, P, lambda y, z, u: V((a + u, y, z)), 0.0005)
    k("dash_frame", "561-86-88210", bm, "int_steel_dk", STL)
    for x in (1.36, 1.62, 1.90, 2.10, 2.40, 2.55):
        k.screw("01010-81020", 0.010, 0.020, (x, 3.4965, 4.2028), (0, 0, -1), "hex", "int_zinc", "01643-31032")


def build(coll, M):
    k = Kit(coll, M, G50); B.mats(M)
    cover_main(k)
    us = [UL - 0.0005, -0.66, -0.60] + [UC + q for q in [-0.24, -0.225, -0.21, -0.195, -0.188, -0.1865, -0.184, -0.18, -0.173, -0.165, -0.155, -0.145, -0.135, -0.125, -0.112, -0.1, -0.085, -0.07, -0.055, -0.04, -0.02]]
    us = us + [2 * UC - q for q in us[3:][::-1]]; us = sorted(us + [UC, -0.08, 0.0, 0.10, 0.20, USPL - 0.0008])
    cover_top(k, "56B-54-15932", "dash_top_L", us, None, [(-0.6890, -0.5770), (-0.0975, 0.1415)])
    cover_top(k, "56B-54-15942", "dash_top_R", [USPL + 0.0008, 0.35, 0.45, UB1], None, [(0.4405, 0.5510)])
    grille(k, "22U-979-2381", "L", -0.6935, -0.5725, [(-0.6865, -0.5795)]); grille(k, "20Y-979-2161", "C", -0.1020, 0.1460, [(-0.0940, 0.0170), (0.0270, 0.1380)]); grille(k, "22U-979-2381", "R", 0.4355, 0.5560, [(0.4430, 0.5490)])
    switches(k); radio(k); rear_monitor(k); aircon(k); right_side(k); ducts(k); carcass(k)
    return k.out
