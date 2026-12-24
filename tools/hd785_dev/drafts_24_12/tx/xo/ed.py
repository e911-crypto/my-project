p="tools/blender/hd785_hyd_crossover.py"; s=open(p).read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:70]); s=s.replace(a,b)
i=s.index("XC, ZC = 0.0, 2.850"); j=s.index("Y0 = Y_CROSS")
s=s[:i]+'''XC, ZC = 0.003, 2.842                               # Т6 место: рис. 395 (подушки кронштейна относительно болтов 1) и план 9JY03222 относительно пальцев цилиндров (z 2,647)
Y_CROSS = 1.103                                     # Т7 верх коробки рычага (hd785_steer_front: Y_LINK + H1)
H_BOSS, T_BR, H_BLK = 0.025, 0.009, 0.028           # Т8 бобышки коробки (hd785_steer_front.HYD_BOSS), лист кронштейна, подушки под корпус — рис. 395, 0,345 пкс/мм
D_CB, T_SH = 0.0135, 0.010                          # цековка подушки снизу под головку болта 11 (r) и полка под ней — ОЦЕНКА по длине болта M12×30
'''+s[j:]
i=s.index("PLAN = ["); j=s.index("# ------------------------------------------------ трубки цилиндров")
s=s[:i]+'''ZB = 2.841 - ZC                                      # ось болтов 1 (бобышки коробки ±0,104) от центра клапана
PLAN = [(x * mm, z * mm) for x, z in ((-149, -15), (-138, -25), (21, -23), (68, -94), (77, -100), (150, -100), (155, 28), (139, 44), (-49, 44), (-143, 20))]       # контур листа 3 от оси машины и оси болтов 1 — рис. 395
B1 = [(-0.104, 0.0), (0.104, 0.0)]                   # болты 1 M10×50


def build_bracket(coll, M):
    H.mats(M); out = []; O = V((0.0, Y_CROSS + H_BOSS, ZC + ZB)); mt = [XC + (BD / 2 - d) * mm for d in MNT]; zm = (SM - BS / 2) * mm - ZB
    q = H.Part(coll, M, "bracket", "561-88-86160", F6); bm = q.add("hyd_cast")
    X.plate(bm, O, EX, EZ, EY, X.rpoly(X.ccw(PLAN), 0.010, 4), T_BR, [X.circ(x, z, 0.0055, 20) for x, z in B1] + [X.circ(x, zm, D_CB, 28) for x in mt] + [X.circ(-0.135, 0.002, 0.0055, 20), X.circ(0.131, -0.085, 0.0055, 20), X.circ(0.086, 0.029, 0.0035, 12)], r=0.0008)
    for x in mt:                                                                                                  # подушки 34 × 34 × 28 под корпус, снизу цековка под болт 11
        sq = X.rpoly([(x - 0.017, zm - 0.017), (x + 0.017, zm - 0.017), (x + 0.017, zm + 0.017), (x - 0.017, zm + 0.017)], 0.002, 2); b2 = q.add("hyd_cast")
        X.plate(b2, O + EY * T_BR, EX, EZ, EY, sq, H_BLK, [X.circ(x, zm, 0.0068, 20)], r=0.0006)
        H.cut(b2, [H.cyl(O + EX * x + EZ * zm + EY * (T_BR - 0.001), EY, D_CB, H_BLK - T_SH + 0.001, 28)])
    P = X.path2([(0, 0), (0.0, 0.042), (0.0135, 0.071)], [0.006], 4); S = P[-1][0]                                 # стойка под клипсу у заднего левого угла
    X.bent(q.add("hyd_cast"), X.rpoly([(0, -0.0155), (S, -0.0155), (S, 0.0155), (0, 0.0155)], [0.0005, 0.007, 0.007, 0.0005], 4), [X.circ(S - 0.015, 0, 0.0055, 18)], 0.0045, P, lambda a, b, v: O + EY * (T_BR + b) + EX * (0.0915 + v) + EZ * (-0.0890 - a), r=0.0005)
    H.hexa(q.add("hyd_cast"), O + EY * T_BR + EX * 0.141 + EZ * 0.010, EY, 0.022, 0.020, bore=0.0044); out.append(q.done())
    for x, z in B1:                                                                                              # 1, 2
        out += H.bolt(coll, M, F6, "01010-81050", "01643-31032", 0.010, 0.050, O + EX * x + EZ * z + EY * T_BR, EY)
    for x in mt:                                                                                                  # 11, 12 — снизу в корпус
        out += H.bolt(coll, M, F6, "01010-81230", "01643-31232", 0.012, 0.030, O + EX * x + EZ * zm + EY * (T_BR + H_BLK - T_SH), -EY)
    return out


'''+s[j:]
i=s.index("H_TB, H_FL = 0.118"); j=s.index("def build_cyl_tubes")
s=s[:i]+'''H_TB = 0.108                                        # Т20 вынос оси трубки 28 от оси цилиндра назад — план 9JY03222 (|x| 0,60: z 2,500 при оси цилиндра 2,604), ±8 мм
FL_P = {(1, 0): (0.390, 1.150, 2.450), (1, 1): (0.455, 1.180, 2.470), (-1, 0): (-0.415, 1.165, 2.480), (-1, 1): (-0.475, 1.195, 2.450)}
# Т21 торцы фланцев трубок 29 (k 0) и 28 (k 1): план 9JY03222 (относительно пальцев) × изометрия рис. 395 (0,345 пкс/мм), ±20 мм; длины рукавов по каталогу сходятся при R 0,24…0,35 м
A30 = {1: 45.0, -1: 60.0}                            # Т23 выход угольника 30 от оси цилиндра вверх, ° — направление гайки трубки 29 на рис. 395
PHI = {(1, 0): 0.0, (1, 1): 0.0, (-1, 0): 0.0, (-1, 1): 0.0}   # Т22 поворот колена рукава у цилиндра от «вперёд» к оси машины, °


def cyl_port(sx, k):
    """Торец фланца трубки: k = 0 — трубка 29 (поршневая полость), 1 — 28 (штоковая). Точка, нормаль, станция вдоль оси."""
    P1, A, U, B = cyl_frame(sx); P = V(FL_P[sx, k]); return P, U, (P - P1).dot(A)


'''+s[j:]
i=s.index("        fig, p28, p29, p30, p31 = pn[sx]"); j=s.index("            sd = B; ld = A.cross(U)")
s=s[:i]+'''        fig, p28, p29, p30, p31 = pn[sx]; P1, A, U, B = cyl_frame(sx); bp = P1 + A * 0.14 + B * 0.089                 # торец бобышки днища (hd785_steer_cyl: t 0,14, 0,089 от оси)
        q30 = math.radians(A30[sx]); d30 = A * math.cos(q30) + U * math.sin(q30)
        o, Pe, ae = H.elbow(coll, M, fig, p30, bp, B, d30, 6, "07002-52434", H=0.045, L=0.045, tag="elbow"); out.append(o)
        out.append(H.boss_ring(coll, M, fig, "07002-52434", bp, B)); out.append(H.orfs_ring(coll, M, fig, "02896-51018", Pe, ae, 6))
        for k, pnt in ((0, p29), (1, p28)):
            Pf, n, t = cyl_port(sx, k); q = H.Part(coll, M, "steer_tube", pnt, fig)
            if k == 0:
                S0, a0 = Pe, ae
            else:                                                                                                    # бобышка у головки t 0,60: торец ORFS смотрит к днищу
                S0, a0 = P1 + A * 0.555 + B * H_TB, -A
            e = H.swivel(q.add("hyd_zinc"), S0, a0, 6); p0 = S0 + a0 * 0.0003
            if k == 0: pts = [p0, S0 + a0 * (e + 0.012), Pf - U * 0.062, Pf - U * 0.011]; rb = 0.034
            else: pts = [p0, P1 + A * ((0.61 - 0.231) / abs(A.x)) + B * H_TB, Pf - U * 0.100, Pf - U * 0.011]; rb = 0.055      # вдоль гильзы до |x| 0,61, косо вверх и в шейку фланца — рис. 395
            H.pipe(q.add("hyd_tube"), H.polyline(pts, rb, 10), ro, ri)
'''+s[j:]
i=s.index("        # плита 31 под трубками"); j=s.index("    return out\n",i)
s=s[:i]+'''        # плита 31 у шеек фланцев (L.H. — с уступом, R.H. — со срезанными углами) и две скобы 33 с гайками 35
        a, b = cyl_port(sx, 0)[0], cyl_port(sx, 1)[0]; w = (b - a); w -= U * w.dot(U); L2 = w.length / 2; e = w.normalized(); nb = U.cross(e).normalized(); nb = nb if nb.dot(B) > 0 else -nb; th = 0.006
        yc = min(a.dot(U), b.dot(U)) - 0.036; mid = (a + b) / 2; mid += U * (yc - mid.dot(U)); s1 = 1.0 if e.cross(U).dot(nb) > 0 else -1.0; ev, uv = e, U * s1
        hs = [X.circ(g * L2 + r * 0.019, 0.0, 0.0055, 18) for g in (-1, 1) for r in (-1, 1)]; bm = bmesh.new(); z1 = L2 + 0.030
        poly = [(-z1, -0.014), (z1, -0.014), (z1, 0.014), (0.004, 0.014), (-0.004, 0.022), (-z1, 0.022)] if sx > 0 else [(-z1, -0.006), (-z1 + 0.012, -0.016), (z1 - 0.012, -0.016), (z1, -0.006), (z1, 0.014), (-z1, 0.014)]
        X.plate(bm, mid + nb * (ro + 0.0002), ev, uv, ev.cross(uv).normalized(), X.rpoly(poly, 0.003, 3), th, hs, r=0.0006)
        if ev.cross(uv).dot(nb) < 0: raise ValueError("плита 31: тройка осей")
        out.append(X.obj(coll, M, "tube_plate", p31, fig, bm, "hyd_tube"))
        for g in (-1, 1):
            c = mid + e * (g * L2); o, ends = H.ubolt(coll, M, fig, "07283-32738", c, U, nb, 0.0272, 0.038, 0.010, 0.034); out.append(o)
            for h in ends:
                out += H.nut(coll, M, fig, "01597-01009", "01643-31032", 0.010, h + nb * (ro + 0.0002 + th), nb)
'''+s[j:]
open(p,"w").write(s)
p="tools/blender/hd785_steer_front.py"; s=open(p).read()
r("np.maximum(r - 0.0043, H1 + 0.002 - h))","np.maximum(r - 0.0043, H1 - 0.018 - h))"); r("с резьбой М10 на верхнем листе — план [159], рис. 514","с резьбой М10 × 43 (болт M10×50 кронштейна 561-88-86160, рис. 395) на верхнем листе — план [159], рис. 514")
open(p,"w").write(s)
