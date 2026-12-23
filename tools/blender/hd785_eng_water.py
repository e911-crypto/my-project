"""Выход охлаждающей жидкости из корпуса термостатов SAA12V140E-3 (HD785-7), 22.12.2026.

Рисунки: A5010-006003 (рис. 110) поз. 1–4 — трубы отвода 6215-11-6180 / 6190, прокладки, болты; B0000-015001 (рис. 153) поз. 1–4 — патрубок перепуска
561-03-8A210 с кольцом и болтами. Размеры и места — hd785_thermostat (таблица docs/measure/thermostat_A1730.md, «Переобмер»); рукав 5 и хомуты 6
рис. 153 — hd785_coolant_pipes. Воздухоотвод (рис. 110 поз. 5–16): по 6 ушей на ряд на верхней плоскости головок со стороны развала; трубка идёт
вдоль торца головок (местная z −125: зазор ≥ 5 мм), мимо болтов головок и крышек. Места отверстий в головках — ОЦЕНКА.
Узел воздухоотвода (рис. 12, A1530-003004 поз. 19, 20, 27–36): блок 30 на кронштейне 27 над кожухом; сюда приходят трубки 32 / 33 от рукавов 13 / 12 и водяные
трубки турбин 17 / 18, отсюда со штуцеров 34 уходят рукава 09483-10316 к радиатору. VENT_HOSE_END — концы этих рукавов.
Оси двигателя, мм.
"""
import hd785_thermostat as TH
from hd785_eng_lib import *  # noqa: F401,F403

FIG_W, FIG_B, FIG_T = "A5010-006003", "B0000-015001", "A1530-003004"
P_ = lambda a, b, c: V(TH.eng(a, b, c)) * 1e3                       # корпус термостатов (a, b, c) → оси двигателя, мм


def _bead(bm, c, a, r, leg):
    torus(bm, c, a, r, leg, 48, 10)


def outlets(coll, M):
    k = K(coll, M, FIG_W, "ew_"); T = TH.TUBE_O; U, W, B = V(-1, 0, 0), V(0, 1, 0), V(0, 0, -1); c1 = TH.C_CASE[1]; w2, l2 = TH.FL_O[0] / 2, TH.FL_O[1] / 2
    out = rpoly([(-l2, -w2), (l2, -w2), (l2, w2), (-l2, w2)], 13.0, 6)                     # фланец: вдоль двигателя 86, поперёк 104
    hs = [(sa * TH.BP_O[1], sb * TH.BP_O[0], 5.6) for sa in (1, -1) for sb in (1, -1)]
    for s, pn in ((-1, "6215-11-6180"), (1, "6215-11-6190")):                             # 6180 — L.H., 6190 — R.H.
        o = P_(TH.A_SEAT, s * TH.BO[0], c1); bm = bmesh.new()
        plate(bm, o, U, B, W, out, 0.98, hs + [(0.0, 0.0, 29.0)], r=0.0); k.ob("gasket", "6215-11-6831", bm, "rubber", RB)
        bm = bmesh.new(); plate(bm, o + W, U, B, W, out, T["t"], hs + [(0.0, 0.0, T["ro"] + 0.02)], r=1.5)
        path = [P_(*q) for q in TH.tube_axis(s)[0]]; pipe(bm, [path[0] + W * 0.4] + path[1:], T["ro"], T["ri"], 40)
        _bead(bm, o + W * (T["t"] + 1.0), W, T["ro"] + 0.6, 3.0)                          # шов трубы с фланцем
        e, d = path[-1], nrm(path[-1] - path[-2]); rev(bm, e - d * 16.0, d, [(T["ro"] - 0.3, 0), (T["ro"] + 1.6, 1.5), (T["ro"] + 2.2, 4.0), (T["ro"] + 1.6, 6.5), (T["ro"] - 0.3, 8.0)], 40)   # валик под рукав
        k.ob("outlet_tube", pn, bm)
    for ba, bb in TH.BOLT4:
        k.bolt("01011-81030", P_(ba, bb, c1 + 1.0 + T["t"]), W)                           # резьба — в корпусе термостатов (hd785_thermostat.housing_f)


def bypass(coll, M):
    k = K(coll, M, FIG_B, "ew_"); n = V(0, 0, 1); U, W = V(-1, 0, 0), V(0, 1, 0); o = P_(TH.END_A, TH.B_END, TH.END_C); L = TH.BYPASS_L * 1e3; t = 14.0; ro, ri = 30.25, 27.05
    a2, c2 = TH.BP_E[0] + 12.0, TH.BP_E[1] + 11.0; bm = bmesh.new()
    plate(bm, o + n * 0.02, U, W, n, rpoly([(-a2, -c2), (a2, -c2), (a2, c2), (-a2, c2)], 11.0, 6), t, [(sa * TH.BP_E[0], sc * TH.BP_E[1], 5.6) for sa in (1, -1) for sc in (1, -1)] + [(0.0, 0.0, 26.0)], r=1.5)
    g = bmesh.new(); rev(g, o + n * 0.02 - n * 1.0, n, [(34.6, 0), (41.0, 0), (41.0, 4.9), (34.6, 4.9)], 48); boolean(bm, g, "DIFFERENCE")      # канавка кольца 07000-52075 (75 × 5,7)
    pipe(bm, [o + n * (t + 0.03), o + n * L], ro, ri, 40); _bead(bm, o + n * (t + 0.02), n, ro + 0.6, 3.0)
    rev(bm, o + n * (L - 16.0), n, [(ro - 0.3, 0), (ro + 1.6, 1.5), (ro + 2.2, 4.0), (ro + 1.6, 6.5), (ro - 0.3, 8.0)], 40); k.ob("bypass_tube", "561-03-8A210", bm)
    k.oring("07000-52075", o + n * 2.05, n, 37.8, 2.0)                                      # сечение 5,7 сжато до канавки 4 — кольцо круглого сечения Ø4, объём условный
    for sa in (1, -1):
        for sc in (1, -1):
            if sa < 0 and sc > 0:
                continue                                                                    # это отверстие занимает болт 7 рис. 110 (кронштейн трубки 10) — тот же 01010-81035
            k.bolt("01010-81035", o + U * sa * TH.BP_E[0] + W * sc * TH.BP_E[1] + n * (t + 0.02), n, "01643-31032")


X_E, Z_E, Z_LN, Z_LF, H_E = 27.5, -98.0, -98.6, -125.0, 6.2                     # ухо на головке: местные x, z; дорожка трубки; высота оси уха (прокладка 1,2 + 5)
RV, RVI = 3.5, 2.5                                                # трубка Ø7 (болт-штуцер 07206-30710 — под трубку 7)


def head_fr(s):
    """Головки ряда спереди назад: функции (местные x, высота над верхом, z) → оси двигателя, мм, и направление вверх."""
    import hd785_block as HB
    import hd785_head as HH
    out = []
    for i in sorted(range(6), key=lambda q: HB.bank_x(q, s)):
        M4 = HH.head_matrix(s, i); f = lambda x, h, z, M4=M4: (lambda b: V(b.x, b.z, -b.y) * 1e3)(M4 @ Vector((x / 1e3, -z / 1e3, HH.HT + h / 1e3))); out.append(f)
    return out


def vent_front(s):
    """Передняя трубка воздухоотвода (10 — L.H., 11 — R.H.): верхнее ухо стопки, точки, конец под рукав и направление."""
    f = head_fr(s)[0]; g = 1.0 if s > 0 else -1.0; h2 = H_E + JB[10]["T"] + 1.2; c = f(X_E, h2, Z_E); th = math.radians(35.0)
    q = f(X_E - g * 18.9, h2, Z_LF); w = f(-g * 95.0, h2, Z_LF); y = TH.Y0 * 1e3 + TH.C_CASE[1] - 1.0; xb = TH.X_F * 1e3 - 13.5
    if s > 0:                                                                                # над левым краем кожуха к болту 7 на фланце патрубка 8A210
        zb = TH.Z0 * 1e3 - TH.B_END + 14.0 + SP16 + 1.6; P = [q, w, V(-600.0, y + 13.0, 158.0), V(xb + 24.0, y + 10.0, zb), V(xb - 14.0, y + 10.0, zb), V(xb - 14.0, y + 48.0, zb)]
    else:                                                                                    # к заднему болту 1 кожуха («a»)
        P = [q, w, V(-616.0, y + 12.0, -160.0), V(xb + 16.5, y + VT + RV + 0.02, -175.0), V(xb + 16.5, y + 48.0, -175.0)]
    return c, P, xb, y


SP16, VT = 5.0, TH.VENT_T                                         # проставка 16 (417-823-1460) толщиной 5 — ОЦЕНКА; полоса трубки 11


def vents(coll, M):
    k = K(coll, M, FIG_W, "ew_"); hp = []
    for s in (1, -1):
        F = head_fr(s); g = 1.0 if s > 0 else -1.0; th = math.radians(86.0); up = nrm(F[0](0, 10, 0) - F[0](0, 0, 0)); bm = bmesh.new(); prev = None
        dl = lambda f, sx: nrm(f(X_E + sx * math.sin(th) * 10, H_E, Z_E - math.cos(th) * 10) - f(X_E, H_E, Z_E))
        for i, f in enumerate(F):                                                              # трубка 9: шесть ушей, между ними дуги по дорожке
            c = f(X_E, H_E, Z_E); D = ([dl(f, -g)] if i > 0 else []) + ([dl(f, g)] if i < 5 else []); st = eye(bm, c, up, D, 10, RV)
            if i > 0:
                p, fp = prev; L = lambda ff, dx, h: ff(X_E + g * dx, h, Z_LN)
                pipe(bm, fillet([p, L(fp, 21.0, H_E), L(fp, 42.0, H_E), L(fp, 70.0, 17.0), L(f, -70.0, 17.0), L(f, -42.0, H_E), L(f, -21.0, H_E), st[0]], [10, 14, 20, 20, 20, 14, 10]), RV, RVI, 16)
            prev = (st[-1], f)
        k.ob("vent_tube", "6219-11-6510", bm)
        for i, f in enumerate(F):
            if i:
                k.banjo("07206-30710", "07003-01015", f(X_E, H_E, Z_E), up, 10, host="head_body")
            else:                                                                             # спереди в стопке ещё ухо трубки 10 / 11 — длинный болт 6
                k.banjo("6215-11-6560", "07003-01015", f(X_E, H_E + (JB[10]["T"] + 1.2) / 2, Z_E), up, 10, n=2, host="head_body")
        # ---- передняя трубка 10 / 11 с кронштейном и рукавом
        c, P, xb, y = vent_front(s); bm = bmesh.new(); st = eye(bm, c, up, nrm(P[0] - c), 10, RV); path = fillet([st] + P, [10, 14, 14, 12, 14])
        pipe(bm, path, RV, RVI, 16); e, d = path[-1], nrm(path[-1] - path[-2])
        rev(bm, e - d * 26.0, d, [(RV + 0.02, 0), (4.4, 0), (5.0, 1.0), (5.0, 21.0), (5.5, 22.0), (5.5, 24.0), (4.6, 28.0), (RV + 0.02, 28.0)], 28)      # напаянный ниппель Ø10 под рукав
        if s > 0:
            z0 = TH.Z0 * 1e3 - TH.B_END + 14.0; yh = TH.Y0 * 1e3 + TH.END_C + TH.BP_E[1]; h_ = P[3][1] - RV + 0.3 - (yh - 11.0)
            plate(bm, V(xb - 11.0, yh - 11.0, z0 + SP16), V(1, 0, 0), V(0, 1, 0), V(0, 0, 1), rpoly([(0, 0), (22, 0), (22, h_), (0, h_)], [9, 9, 1, 1]), 3.2, [(11.0, 11.0, 5.6)])
            k.ob("vent_front", "6219-11-6530", bm); k.spacer("417-823-1460", V(xb, yh, z0 + 0.02), V(0, 0, 1), 5.5, 10.0, SP16 - 0.04)
            k.bolt("01010-81035", V(xb, yh, z0 + SP16 + 3.2), V(0, 0, 1), "01643-31032")
        else:
            plate(bm, V(xb, y + 0.01, TH.Z0 * 1e3 - 170.5), V(1, 0, 0), V(0, 0, -1), V(0, 1, 0), rpoly([(-11, -11), (11, -11), (11, 25.0), (-11, 25.0)], [9, 9, 2, 2]), VT - 0.02, [(0.0, 0.0, 5.6)])
            k.ob("vent_front", "6219-61-6580", bm)
        # ---- рукав 12 / 13 от ниппеля до трубки 33 / 32: внутренний Ø 10, наружный Ø 17 — ОЦЕНКА
        H = hose_line(s, e, d); bm = bmesh.new(); hpth = fillet(H, 34.0); pipe(bm, hpth, 8.5, 5.6, 24); k.ob("vent_hose", "6219-61-6710" if s < 0 else "6219-61-6730", bm, "rubber", RB)
        hp.append(hpth); u = nrm(hpth[-1] - hpth[-2])
        for q, dq in ((hpth[0] + d * 13.0, d), (hpth[-1] - u * 13.0, u)):
            hose_clamp(k, "07281-00197", q, dq, 8.5)
    return hp


def hose_line(s, e=None, d=None):
    """Ось рукава 12 (R, прямой 95 мм) / 13 (L, с гибом) от ниппеля трубки 11 / 10."""
    if e is None:
        P = vent_front(s)[1]; e = P[-1]; d = nrm(P[-1] - P[-2])
    a0 = e - d * 24.0
    return [a0, e + d * 71.0] if s < 0 else [a0, e + d * 26.0, e + d * 26.0 + nrm(V(0.30, 0.55, -0.78)) * 66.0]


# ---------------- блок воздухоотвода на кронштейне (рис. 12)
JX, JY, JW, JD, JH = -649.0, 796.0, 32.0, (-671.0, -627.0), 28.0          # середина болтов 28 по x; низ блока; полуширина; глубина; высота — рис. 12, 2,11 мм/пкс, ОЦЕНКА
P_Y, GX, RZ = JY + 14.0, -652.0, 15.0                                    # высота осей каналов, поперечный канал, задние гнёзда z ±
TILT34 = math.radians(20.0)                                              # ниппели штуцеров 34 наклонены наружу (рис. 12)
T14 = JB[14]["T"]; W14 = JB[14]["w"][2]


def _n34(s):
    """Штуцер 34: центр уха на задней грани блока, направление ниппеля."""
    return V(JD[1] + W14 + T14 / 2, P_Y, s * RZ), V(0.0, math.cos(TILT34), s * math.sin(TILT34))


VENT_HOSE_END = {n: (tuple((_n34(s)[0] + _n34(s)[1] * 27.0) / 1e3), tuple(_n34(s)[1])) for n, s in (("L", 1), ("R", -1))}   # нижний торец рукава 09483-10316: ниппель Ø11 входит на 55 мм


def junction(coll, M):
    k = K(coll, M, FIG_T, "ew_"); Y_, X_, Z_ = V(0, 1, 0), V(1, 0, 0), V(0, 0, 1); yb = TH.Y0 * 1e3 + TH.C_CASE[1] + 1.0 + TH.TUBE_O["t"]; tb = 11.8
    # ---- кронштейн 27: основание на фланцах отводов, две стенки с перемычкой, верхняя полка (отливка)
    yt = JY - 6.0; Z0_ = TH.Z0 * 1e3; XB = TH.X_F * 1e3 - 12.5; ZB = (Z0_ - 37.0, Z0_ + 37.0)              # болты 28 — в гнёздах болтов 4 кожуха термостатов (BOLT4: a 12,5; b ±37)
    def fb(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]; bx = lambda lo, hi, r=1.5: SD.box(P, (V(lo) + V(hi)) / 2, (V(hi) - V(lo)) / 2, r)
        base = bx((JX - 11.0, yb, Z0_ - 49.0), (JX + 15.0, yb + tb, Z0_ + 49.0), 3.0); top = bx((JD[0], yt, -JW), (JD[1], JY, JW), 2.0)
        h = np.clip((y - yb) / (yt - yb), 0, 1); wz = 26.0 + 4.0 * h; z = P[:, 2] - Z0_ * (1.0 - h)                                  # задняя стенка и два боковых ребра
        web = np.maximum(np.maximum(np.abs(z) - wz, np.abs(x - (JX + 9.5)) - 3.5), np.maximum(yb + 2.0 - y, y - JY + 1.0))
        rib = np.maximum(np.maximum(np.abs(np.abs(z) - wz + 3.0) - 3.0, np.maximum(JX - 9.0 - 10.0 * h - x, x - JX - 12.0)), np.maximum(yb + 2.0 - y, y - JY + 1.0))
        d = SD.smin(SD.smin(base, np.minimum(web, rib), 5.0), top, 4.0); d = np.maximum(d, np.maximum(yb - y, y - JY)); z = P[:, 2]
        for zz in ZB:
            d = np.maximum(d, -np.maximum(np.hypot(x - XB, z - zz) - 5.6, np.abs(y - yb - 10.0) - 30.0)); d = np.maximum(d, -np.maximum(np.hypot(x - XB, z - zz) - 11.5, np.maximum(yb + tb - y, y - yt + 14.0)))
        for xx in (JD[0] + 6.5, JD[1] - 9.5):
            d = np.maximum(d, -np.maximum(np.hypot(x - xx, z) - 3.4, np.abs(y - JY) - 30.0))                # резьба М8 болтов 31 в полке и приливе
        return d
    k.ob("vent_bracket", "6219-61-8360", sdf((JD[0] - 4, yb - 3, -53), (JD[1] + 4, JY + 3, 57), 1.0, fb), "steel", CI)
    for zz in ZB:
        k.bolt("01011-81045", V(XB, yb + tb, zz), Y_, "01643-31032")
    # ---- блок 30: поперечный канал со штуцерами 19 по бокам и два задних гнезда под болты-штуцеры 35
    bm = bmesh.new(); plate(bm, V(JD[0], JY + 0.02, 0.0), X_, Z_, Y_, rpoly([(0, -JW), (JD[1] - JD[0], -JW), (JD[1] - JD[0], JW), (0, JW)], 3.0), JH, r=1.0)
    for s in (1, -1):
        cut(bm, [(V(GX, P_Y, s * JW), V(0, 0, -s), 6.0, 17.0)]); cut(bm, [(V(JD[1], P_Y, s * RZ), -X_, 6.0, 17.0)])
        cut(bm, [(V(JD[1] - 16.0, P_Y, s * RZ), -X_, 3.5, abs(GX - JD[1]) - 16.0)], 20)
    cut(bm, [(V(GX, P_Y, JW - 16.0), -Z_, 3.5, 2 * JW - 32.0)], 20); cut(bm, [(V(x, JY + JH, 0.0), -Y_, 4.5, JH) for x in (JD[0] + 6.5, JD[1] - 9.5)])
    k.ob("vent_block", "6215-61-8450", bm)
    for x in (JD[0] + 6.5, JD[1] - 9.5):
        k.bolt("01435-00850", V(x, JY + JH + 0.02, 0.0), Y_)
    for s, pn in ((1, "6219-61-8370"), (-1, "6219-61-8380")):                                         # 32 — к рукаву 13 (L.H.), 33 — к рукаву 12 (R.H.)
        c = V(GX, P_Y, s * (JW + W14 + T14 / 2)); H = hose_line(s); u = nrm(H[-1] - H[-2]); e = H[-1] - u * 26.0
        P = [c, V(GX, 768.0, c[2])] + ([V(-640.0, 768.0, -150.0), V(e[0], 762.0, e[2]), e] if s < 0 else [V(-640.0, 762.0, 92.0), e + u * 34.0, e])
        k.tube("vent_pipe", pn, P, 5.0, 3.5, [16.0, 22.0, 18.0] if s < 0 else [16.0, 22.0, 26.0], ends=((c, V(0, 0, s), 14), None)); k.banjo("07206-31014", "07003-01419", c, V(0, 0, s), 14)
        q, n = _n34(s); bm = bmesh.new(); st = eye(bm, q, X_, n, 14, 5.5); pipe(bm, [st, q + n * 82.0], 5.5, 3.8, 24)
        rev(bm, q + n * 76.0, n, [(5.4, 0), (6.1, 1.2), (6.1, 2.4), (5.4, 4.5)], 28); k.ob("vent_nipple", "6141-71-1710", bm)
        # болт-штуцер 35 длинный: за ухом 34 на нём же ухо водяной трубки турбины 17 / 18
        k.banjo("6127-71-5710", "07003-01419", q + X_ * (T14 + W14) / 2, X_, 14, n=2)


def hose_clamp(k, pn, c, d, r, w=9.0):
    """Червячный хомут на рукаве: лента 0,8 мм и корпус с винтом М5."""
    d = nrm(d); u = perp(d); v = np.cross(d, u); bm = bmesh.new(); rev(bm, c - d * w / 2, d, [(r + 0.02, 0), (r + 0.82, 0), (r + 0.82, w), (r + 0.02, w)], 32)
    plate(bm, V(c) + u * (r + 0.84) - d * (w / 2 + 0.5), v, d, u, rpoly([(-6.5, 0), (6.5, 0), (6.5, w + 1), (-6.5, w + 1)], 1.0), 6.5, r=0.4)
    FST.hex_body(bm, mv(V(c) + u * (r + 4.4) + v * 6.52), dv(v), 0.0047, 0.004, conv=HF._bl); k.ob("clamp", pn, bm, "zinc")


def build(coll, M):
    outlets(coll, M); bypass(coll, M); vents(coll, M); junction(coll, M); purge()
    return coll
