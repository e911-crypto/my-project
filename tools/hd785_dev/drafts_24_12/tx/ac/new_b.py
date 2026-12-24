# ================================================================ кронштейны
def feet(sx):
    """Лапы по бобышкам рамы: верхняя и нижняя передние (2 болта), задняя (3 болта): вид, |x| грани бобышки, z отверстий, высоты."""
    b = FD.ACC_BOSSES[sx]; return [("up", FD.ACC_X[0], b[0][0], (b[0][1], b[1][1])), ("lo", FD.ACC_X[1], b[2][0], (b[2][1], b[3][1])), ("rear", FD.ACC_X[2], b[4][0], tuple(q[1] for q in b[4:7]))]


PATCH = {"up": 0.088, "lo": 0.088, "rear": 0.061}   # Т13 нахлёст лап на тыльной грани листа
FOOT = {"up": 0.044, "lo": 0.075}; HOLE = 0.026      # длина передних полок от гиба, отверстия от гиба
REAR = {1: (0.018, 0.047), -1: (0.024, 0.097)}      # задняя лапа: отверстия от гиба, ширина полки


def patch_y(sx, kind, ys):
    m = sum(ys) / len(ys)
    return (m - 0.056, m + 0.056) if kind != "rear" else ((1.4505 if sx < 0 else m - 0.0965), m + 0.0965)


def in_patch(sx, u, y):
    """Проходит ли болт хомута (u, y) сквозь нахлёст лапы (тогда гайка — на лапе)."""
    for kind, x, z, ys in feet(sx):
        a, b = patch_y(sx, kind, ys)
        if a < y < b and (u > -PATCH[kind] if kind != "rear" else u < -LEN[sx] + PATCH[kind]):
            return kind
    return None


def weld(q, sx, pts, r=0.0021):
    """Валик углового шва вдоль линии (u, y, w)."""
    H.solid(q.add("hyd_cast"), [S(sx, *p) for p in pts], r, 8)


def leg(q, sx, kind, x, z, ys, hb):
    y0, y1 = patch_y(sx, kind, ys); n = PATCH[kind]; blk = "hyd_cast"; t = T_B; hol = [(u, y) for u, y in hb if in_patch(sx, u, y) == kind]
    if kind != "rear":
        zb = z - HOLE; P = X.path2([(-n, -2 * t), (0.004, -2 * t), loc(sx, x, zb), loc(sx, x, zb + FOOT[kind])], 0.008, 5); L = P[-1][0]; sh = L - FOOT[kind] + HOLE
        cont = X.rpoly([(0, y0), (L, y0), (L, y1), (0, y1)], [0.012, 0.010, 0.017, 0.012], 5); hs = [X.circ(u + n, y, 0.0068, 20) for u, y in hol]; ue = -n
        edge = [(ue - 0.0008, y0 + 0.010, -t - 0.0008), (ue - 0.0008, y1 - 0.010, -t - 0.0008)]; run = (ue + 0.010, -0.002)
    else:
        g, wd = REAR[sx]; zb = z + g; u0 = -LEN[sx]; P = X.path2([(u0 + n, -t), (u0 - 0.002, -t), loc(sx, x + t, zb), loc(sx, x + t, zb - wd)], 0.008, 5); L = P[-1][0]; sh = L - wd + g; m0 = sum(ys) / 3 - 0.0965
        cont = X.rpoly([(0, y0), (n - 0.004, y0), (n + 0.030, m0), (L, m0), (L, y1), (0, y1)] if sx > 0 else [(0, y0), (n - 0.004, y0), (n + 0.030, m0), (L - 0.052, m0), (L, m0 + 0.056), (L, y1), (0, y1)], 0.012, 5)
        if sx > 0:
            cont = X.rpoly([(0, y0), (L, y0), (L, y1), (0, y1)], 0.012, 5)
        hs = [X.circ(u0 + n - u, y, 0.0068, 20) for u, y in hol]; ue = u0 + n; edge = [(ue + 0.0008, y0 + 0.010, -t - 0.0008), (ue + 0.0008, y1 - 0.010, -t - 0.0008)]; run = (u0 + 0.012, ue - 0.010)
    X.bent(q.add(blk), cont, hs + [X.circ(sh, y, 0.0068, 20) for y in ys], t, P, lambda a, b, v: S(sx, a, v, b), r=0.0005)
    weld(q, sx, edge)
    for y, d in ((y0, -1), (y1, 1)):
        weld(q, sx, [(run[0], y + d * 0.0008, -t - 0.0008), (run[1], y + d * 0.0008, -t - 0.0008)])
    if kind == "lo":                                                                                                # Т12 бобышка с двумя резьбами на наружной грани полки (под хомут рис. 421)
        ex, ez = EX_(sx), EZ_(sx); c = S(sx, *(lambda uw: (uw[0], sum(ys) / 2, uw[1]))(loc(sx, x + t - 0.0002, z + 0.024)))
        X.plate(q.add(blk), c, ez, UP, ex, X.rpoly([(-0.0125, -0.025), (0.0125, -0.025), (0.0125, 0.025), (-0.0125, 0.025)], 0.0015, 2), 0.0157, [X.circ(0, s * 0.018, 0.0043, 18) for s in (-1, 1)], r=0.0008)
        for s in (-1, 1):
            H.solid(q.add(blk), [c + ez * (s * 0.0133) + ex * 0.0010 - UP * 0.023, c + ez * (s * 0.0133) + ex * 0.0010 + UP * 0.023], 0.0021, 8)


def nut_w(q, p, a, d=10):
    s, h, b = {10: (0.017, 0.008, 0.0044), 12: (0.019, 0.0100, 0.0052)}[d]; H.hexa(q.add("hyd_zinc"), p, a, s, h, bore=b)


def bracket(coll, M, sx):
    """561-43-8B910 (правый, рис. 414) / 561-43-8B310 (левый, рис. 419): гнутый лист, планки хомутов, языки, лапы, ушки и гайки крышки, справа — плита."""
    pn, fig = (("561-43-8B910", F1) if sx < 0 else ("561-43-8B310", F6)); q = H.Part(coll, M, "bracket", pn, fig); y0, y1 = Y_BR[sx]; f = OUT(sx); blk = "hyd_cast"; Ln = LEN[sx]; t = T_B
    hb = [(u + s * XS, y) for u, _, yy in ACC[sx] for y in yy for s in (-1, 1)]; ue = U_EAR + 0.012
    ears = [c for y in Y_EAR[sx] for c in ((0.0, y + 0.018, 0.006), (ue, y + 0.018, 0.009), (ue, y - 0.018, 0.009), (0.0, y - 0.018, 0.006))]      # (u, y, R) сверху вниз
    if sx > 0:
        P = X.path2([(0.040, 0.0), (-Ln + t, 0.0), (-Ln + t, W_FL[sx])], 0.005, 5); SE = P[-1][0]; c = [(SE, y0, 0.012), (SE, y1, 0.012), (0.040, y1, 0.012)] + [(0.040 - u, y, r) for u, y, r in ears] + [(0.040, y0, 0.012)]
        X.bent(q.add(blk), X.rpoly([p[:2] for p in c], [p[2] for p in c], 4), [X.circ(0.040 - u, y, 0.0068, 20) for u, y in hb] + [X.circ(0.040 - U_EAR, y, 0.0055, 18) for y in Y_EAR[sx]] + [X.circ(SE - W_FL[sx] + 0.016, y, 0.0055, 18) for y in Y_FL[sx]], t, P, lambda a, b, v: S(sx, a, v, b), r=0.0006)
    else:
        us = -0.385; rb = 0.006; P = X.path2([(0.0, y0), (0.0, Y_TOP), (0.300, Y_TOP)], rb, 6); sy = lambda y: y - y0; sw = lambda w: Y_TOP - rb - y0 + rb * math.pi / 2 + (w - rb)
        c = [(0.0, us + 0.0002, 0.0), (sy(y1), us + 0.0002, 0.0), (sy(y1), U_ST, 0.025), (sy(Y_TOP - 0.008), U_ST, 0.0), (sw(0.002), -0.226, 0.010), (sw(0.010), -0.262, 0.012), (sw(0.024), -0.303, 0.015), (sw(0.048), -0.331, 0.015), (sw(0.075), -0.337, 0.015),
             (sw(0.203), -0.337, 0.010), (sw(0.203), -0.099, 0.004), (sw(0.128), -0.095, 0.020), (sw(0.092), -0.080, 0.018), (sw(0.070), -0.052, 0.014), (sw(0.068), -0.018, 0.004), (sw(0.010), -0.018, 0.006), (sy(Y_TOP - 0.022), 0.0, 0.010)]
        c += [(sy(y), u, r) for u, y, r in ears] + [(0.0, 0.0, 0.012)]
        X.bent(q.add(blk), X.rpoly([p[:2] for p in c], [p[2] for p in c], 4), [X.circ(sy(y), u, 0.0068, 20) for u, y in hb if u > us] + [X.circ(sy(y), U_EAR, 0.0055, 18) for y in Y_EAR[sx]] + [X.circ(sw(w), u, 0.0065, 20) for u, w in CUSH]
               + [X.circ(sw(CV_B0 + b * mm), CV_A0 + a * mm, 0.0140, 28) for a, b in LUG], t, P, lambda a, b, v: S(sx, v, b, a), r=0.0006)
        P = X.path2([(us, 0.0), (-Ln + t, 0.0), (-Ln + t, W_FL[sx])], 0.005, 5); SE = P[-1][0]
        X.bent(q.add(blk), X.rpoly([(0, y0), (SE, y0), (SE, y1), (0, y1)], [0.0, 0.012, 0.012, 0.0], 4), [X.circ(us - u, y, 0.0068, 20) for u, y in hb if u < us] + [X.circ(SE - W_FL[sx] + 0.016, y, 0.0055, 18) for y in Y_FL[sx]], t, P, lambda a, b, v: S(sx, a, v, b), r=0.0006)
    for y in Y_EAR[sx]:
        nut_w(q, S(sx, U_EAR, y, W_B + 0.0001), -f)
    for y in Y_FL[sx]:
        nut_w(q, S(sx, -Ln + t - 0.0001, y, 0.016), FW)
    # планки под хомуты: слева одна на оба аккумулятора, справа — своя у каждого; языки под аккумуляторами
    A = ACC[sx]; strips = [((A[0][0] - 0.080, A[1][0] + 0.080), y, [u for u, _, _ in A]) for y in A[0][2]] if sx > 0 else [((u - 0.080, u + 0.080), y, [u]) for u, _, yy in A for y in yy]
    for (ua, ub), y, uu in strips:
        X.plate(q.add(blk), S(sx, 0, 0, -0.0001), FW, UP, f, X.rpoly([(ua, y - 0.019), (ub, y - 0.019), (ub, y + 0.019), (ua, y + 0.019)], 0.004, 3), T_PAD - 0.0004, [X.circ(u + s * XS, y, 0.0068, 20) for u in uu for s in (-1, 1)], r=0.0006)
        for s in (-1, 1):
            weld(q, sx, [(ua + 0.006, y + s * 0.0196, 0.0010), (ub - 0.006, y + s * 0.0196, 0.0010)])
    for (ua, ub), yt, d in ([((-0.329, -0.073), 1.283, 0.030)] if sx > 0 else [((-0.397, -0.259), 1.438, 0.027), ((-0.208, -0.074), 1.399, 0.027)]):
        X.plate(q.add(blk), S(sx, 0, yt - t, 0), FW, f, UP, X.rpoly([(ua, -0.0002), (ub, -0.0002), (ub - 0.010, d), (ua + 0.010, d)], [0.0, 0.0, 0.008, 0.008], 4), t, r=0.0005)
        for y in (yt + 0.0010, yt - t - 0.0010):
            weld(q, sx, [(ua + 0.003, y, 0.0010), (ub - 0.003, y, 0.0010)])
    for kind, x, z, ys in feet(sx):
        leg(q, sx, kind, x, z, ys, hb)
    if sx > 0:                                                                                                          # полосы под хомуты рукавов у верхней кромки
        for u0, u1, ya, yb in ((-0.068, -0.044, 2.133, 2.263), (-0.221, -0.193, 2.141, 2.230)):
            X.plate(q.add(blk), S(sx, 0, 0, -0.0001), FW, UP, f, X.rpoly([(u0, ya), (u1, ya), (u1, yb), (u0, yb)], 0.008, 4), t, [X.circ((u0 + u1) / 2, yb - 0.013, 0.0055, 18)], r=0.0006); nut_w(q, S(sx, (u0 + u1) / 2, yb - 0.013, t - 0.0002), f)
            weld(q, sx, [(u0 - 0.0008, ya + 0.008, 0.0008), (u0 - 0.0008, 2.172, 0.0008)]); weld(q, sx, [(u1 + 0.0008, ya + 0.008, 0.0008), (u1 + 0.0008, 2.172, 0.0008)])
        return q.done()
    for u, y in ((-0.398, 2.005), (-0.048, 1.906)):                                                                      # гайки под хомуты рис. 421
        nut_w(q, S(sx, u, y, -0.0001), f)
    top = Y_TOP + t
    for u, w in CUSH:
        nut_w(q, S(sx, u, top - 0.0001, w), UP)
    for u, w in BLOCK_B:
        H.lathe(q.add(blk), S(sx, u, top - 0.0002, w), UP, H.ring(0.0110, 0, H_POST + 0.0002, 0.0044, 0.0008), 28, True); H.lathe(q.add(blk), S(sx, u, top - 0.0001, w), UP, [(0.0108, 0), (0.0142, 0), (0.0110, 0.0032)], 28, True)
    # косынка под передним краем плиты с гайкой M10; полоса вниз от кромки выреза (назначение — НЕТ ДАННЫХ)
    X.plate(q.add(blk), S(sx, -0.0235, 0, 0), f, UP, FW, X.rpoly([(-0.0002, Y_TOP + 0.0002), (0.052, Y_TOP + 0.0002), (0.052, Y_TOP - 0.005), (0.006, Y_TOP - 0.066), (-0.0002, Y_TOP - 0.066)], [0, 0, 0.002, 0.004, 0], 3), t, r=0.0005); nut_w(q, S(sx, -0.0191, 2.276, 0.0135), FW)
    weld(q, sx, [(-0.0243, Y_TOP - 0.063, 0.0010), (-0.0243, Y_TOP - 0.008, 0.0010)]); weld(q, sx, [(-0.0243, Y_TOP - 0.0008, 0.008), (-0.0243, Y_TOP - 0.0008, 0.050)])
    X.plate(q.add(blk), S(sx, -0.0235, 0, 0), f, UP, FW, X.rpoly([(0.0545, Y_TOP - 0.120), (0.0670, Y_TOP - 0.120), (0.0670, Y_TOP + 0.0002), (0.0545, Y_TOP + 0.0002)], [0.004, 0.004, 0, 0], 3), t, r=0.0005)
    # консоли хомутов: рукава 2 / 3 — полка под 47° к листу, рукав 8 — полка вперёд
    n = V2(C23N); e = V2(C23E); hx = V2(C23H)
    for y in Y_C23:
        k = (-0.241 - hx[0]) / e[0]; B = (hx[0] + e[0] * k, hx[1] + e[1] * k); P = X.path2([(-0.209, t), (-0.241, t), B, (hx[0] - e[0] * 0.013, hx[1] - e[1] * 0.013)], 0.007, 5); L = P[-1][0]
        X.bent(q.add(blk), X.rpoly([(0, y - 0.016), (L, y - 0.016), (L, y + 0.016), (0, y + 0.016)], [0.004, 0.012, 0.012, 0.004], 4), [X.circ(L - 0.013, y, 0.0065, 18)], t, P, lambda a, b, v: S(sx, a, v, b), r=0.0005)
        nut_w(q, S(sx, hx[0] - n[0] * (t - 0.0001), y, hx[1] - n[1] * (t - 0.0001)), -S(sx, n[0], 0, n[1]), 12); weld(q, sx, [(-0.2082, y - 0.013, 0.0010), (-0.2082, y + 0.013, 0.0010)])
        for s in (-1, 1):
            weld(q, sx, [(-0.212, y + s * 0.0168, 0.0010), (-0.232, y + s * 0.0168, 0.0010)])
    wt = C8[1] - RT8
    for y in Y_C8:
        P = X.path2([(-0.027, t), (-0.049, t), (-0.049, wt - t), (-0.014, wt - t)], 0.006, 5); L = P[-1][0]
        X.bent(q.add(blk), X.rpoly([(0, y - 0.0165), (L, y - 0.0165), (L, y + 0.0165), (0, y + 0.0165)], [0.004, 0.012, 0.012, 0.004], 4), [X.circ(L - 0.012, y, 0.0065, 18)], t, P, lambda a, b, v: S(sx, a, v, b), r=0.0005)
        nut_w(q, S(sx, C8B, y, wt - t + 0.0001), -f, 12); weld(q, sx, [(-0.0262, y - 0.013, 0.0010), (-0.0262, y + 0.013, 0.0010)])
        for s in (-1, 1):
            weld(q, sx, [(-0.030, y + s * 0.0173, 0.0010), (-0.041, y + s * 0.0173, 0.0010)])
    return q.done()


def V2(p):
    return (float(p[0]), float(p[1]))


COV = {-1: (((0.0, 0.0), (0.0, 0.1815), (-0.284, 0.1815), (-0.4229, 0.110), (-0.4229, 0.0)), (1.2275, 2.207), (0.064, 0.050)),              # Т23, Т24: сечение снаружи (u, w), высоты, срез наружного нижнего края
       1: (((0.0, 0.0), (0.0, 0.094), (-0.079, 0.164), (-0.273, 0.164), (-0.3598, 0.094), (-0.3598, 0.0)), (1.257, 2.154), None)}


def cover(coll, M, sx):
    """Крышки 561-43-94521 (правая) / 561-43-94421 (левая), рис. 421: гранёный кожух из листа 2,3 мм с донышком; спереди 3 ушка, сзади болты сквозь стенку."""
    pn = "561-43-94521" if sx < 0 else "561-43-94421"; q = H.Part(coll, M, "cover", pn, F9); f = OUT(sx); t = 0.0023; sec, (ya, yb), cham = COV[sx]; blk = "hyd_cast"; w0 = 0.0004
    # линия изнутри: ход спереди назад — толщина влево от хода … наружная сторона сечения справа, поэтому ход сзади вперёд
    out = [(sec[-1][0], w0)] + [p for p in sec[1:-1]][::-1] + [(sec[0][0], w0)]; ins = offset_in(out, t); P = X.path2(ins, 0.006, 4); SE = P[-1][0]
    low = lambda w: ya + (0.0 if not cham else max(0.0, (w - (0.1815 - t - cham[1])) / cham[1]) * cham[0])
    pts = [(p[0], low(p[2])) for p in P]
    if cham:                                                                                                                # точки перелома нижней кромки там, где стенка уходит за начало среза
        wk = 0.1815 - t - cham[1]; add = []
        for a, b in zip(P[:-1], P[1:]):
            if (a[2] - wk) * (b[2] - wk) < 0:
                k = (wk - a[2]) / (b[2] - a[2]); add.append((a[0] + (b[0] - a[0]) * k, ya))
        pts = sorted(pts + add)
    hr = [(P[0][0] + 0.016 - w0, y) for y in Y_FL[sx]]; X.bent(q.add(blk), X.clean(pts + [(SE, yb), (0.0, yb)]), [X.circ(s, y, 0.0055, 18) for s, y in hr], t, P, lambda a, b, v: S(sx, a, v, b), r=0.0004)
    for y in Y_EAR[sx]:
        X.plate(q.add(blk), S(sx, 0, 0, w0), FW, UP, f, X.rpoly([(-0.0022, y - 0.018), (U_EAR + 0.016, y - 0.018), (U_EAR + 0.016, y + 0.018), (-0.0022, y + 0.018)], [0.0, 0.009, 0.009, 0.0], 4), t, [X.circ(U_EAR, y, 0.0055, 18)], r=0.0004)
        weld(q, sx, [(0.0006, y - 0.016, w0 + t + 0.0006), (0.0006, y + 0.016, w0 + t + 0.0006)], 0.0015)
    flo = offset_in(out, 0.0003); wk = 0.1815 - t - (cham[1] if cham else -1.0); fl = []
    for a, b in zip(flo, flo[1:] + flo[:1]):
        if a[1] <= wk:
            fl.append(a)
        if (a[1] - wk) * (b[1] - wk) < 0:
            k = (wk - a[1]) / (b[1] - a[1]); fl.append((a[0] + (b[0] - a[0]) * k, wk))
    X.plate(q.add(blk), S(sx, 0, ya + 0.0003, 0), FW, f, UP, X.ccw(fl), t, r=0.0004)
    if cham:                                                                                                                # скос наружного нижнего края
        ln = math.hypot(*cham); ev = S(sx, 0, cham[0] / ln, cham[1] / ln); nn = S(sx, 0, cham[1] / ln, -cham[0] / ln); kr = (flo[2][0] - flo[1][0]) / (flo[2][1] - flo[1][1]) if abs(flo[2][1] - flo[1][1]) > 1e-6 else 0.0
        ub = flo[1][0] + (wk - flo[1][1]) * kr if sx < 0 else 0.0
        X.plate(q.add(blk), S(sx, 0, ya + 0.0003, wk), FW, ev, nn * -1.0, [(ub, 0.0), (-0.0004, 0.0), (-0.0004, ln - 0.0004), (flo[2][0], ln - 0.0004)], t, r=0.0004)
    res = [q.done()]
    for y in Y_EAR[sx]:
        res += H.bolt(coll, M, F9, "01010-81020", "01643-31032", 0.010, 0.020, S(sx, U_EAR, y, w0 + t), f)
    for y in Y_FL[sx]:
        res += H.bolt(coll, M, F9, "01010-81020", "01643-31032", 0.010, 0.020, S(sx, sec[-1][0], y, 0.016), -FW)
    return res


def offset_in(poly, d):
    """Ломаная сечения крышки (сзади — наружу — вперёд), сдвинутая внутрь на d; концы остаются на w первой точки."""
    n = len(poly); L = []
    for a, b in zip(poly[:-1], poly[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy); nx, ny = dy / l, -dx / l; L.append(((a[0] + nx * d, a[1] + ny * d), (dx / l, dy / l)))
    out = [L[0][0]]
    for (p, r), (p2, r2) in zip(L[:-1], L[1:]):
        dt = r[0] * r2[1] - r[1] * r2[0]; k = ((p2[0] - p[0]) * r2[1] - (p2[1] - p[1]) * r2[0]) / dt; out.append((p[0] + r[0] * k, p[1] + r[1] * k))
    p, r = L[-1]; k = (poly[-1][1] - p[1]) / r[1]; out.append((p[0] + r[0] * k, poly[-1][1])); out[0] = (out[0][0], poly[0][1]); return out


