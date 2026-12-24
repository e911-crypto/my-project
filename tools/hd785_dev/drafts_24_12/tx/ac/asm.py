import re,sys
R=sys.argv[1]; old=open(R+"/tx/ac/bak/hyd_accum_old.py.txt").read()
def block(name,end=None):
    a=old.index("def "+name+"("); b=re.search(r"\n(?=(def |# =====|[A-Z]))",old[a:]); return old[a:a+b.start()].rstrip()+"\n"
def sub(s,*prs):
    for a,b in prs:
        assert s.count(a)>=1,(a[:70],s.count(a)); s=s.replace(a,b)
    return s
A=open(R+"/tx/ac/new_a.py").read(); B=open(R+"/tx/ac/new_b.py").read()
B=B.replace("nn * -1.0, [(ub","nn, [(ub")
bar="# ================================================================ "
out=A+bar+"аккумулятор 721-32-10C71\n"+block("accumulator")+"\n\n"+bar+"хомут аккумулятора (рис. 416 / 420 поз. 1)\n"+block("band")+"\n\n"+B
jb=sub(block("joint_block"),("ports, size=0.050):","ports, size=0.050, fw=FW):"),("гнёзда ports [(ось, кольцо)].","гнёзда ports [(ось, кольцо)]; fw — ось боковой грани куба."),
 ("e, f = V((0, 0, 1)), a.cross(V((0, 0, 1))).normalized()","e = V(fw).normalized(); f = a.cross(e).normalized()"))
out+=bar+"штуцерные блоки\n"+jb+"\n\n"+block("check_valve")+"\n\n"
out+=bar+'''загрузочный клапан (мануал стр. 170–171; 1,82 пкс/мм)
CV_A0, CV_B0, CV_Y = -0.280, 0.044, 2.2905          # Т15 начало осей клапана: a → вперёд, b → наружу, c → вниз (верх клапана)
CV_C = 0.042                                        # середина толщины корпуса (плоскость D-D) под верхом
HP = {"P": (132, 0, 42), "ACC": (132, 65, 84), "PP": (37, 21, 84), "T": (0, 94, 42)}     # Т16 порты: торец бобышки (a, b, c), мм
LUG = [(158, 97), (62.5, 34.5)]                     # ушки под болты M10×70


def cvp(a, b, c):
    return S(-1, CV_A0 + a * mm, CV_Y - c * mm, CV_B0 + b * mm)


CUSH = [(-0.195, 0.181), (-0.191, 0.046), (-0.109, 0.051)]       # подвеска плиты 19 на верхней плите (u, w)
PL19 = [(-0.213, 0.198), (-0.235, 0.177), (-0.222, 0.027), (-0.090, 0.025), (-0.073, 0.041), (-0.099, 0.143), (-0.175, 0.193)]      # контур плиты 19 (рис. 417)
H_POST = 0.031
BLK = dict(u=(-0.188, -0.122), w=(0.0565, 0.1825), y=(Y_TOP + T_B + H_POST - 0.0002, Y_TOP + T_B + H_POST + 0.0418))     # Т18 блок 15
BLOCK_B = [(-0.133, 0.0695), (-0.133, 0.1695), (-0.177, 0.1195)]
# хомуты 22P-62-13540 (рис. 418): полоса 30 × 2,8 с полукруглыми концами и приварным сухарём под болт — длины болтов M12×60 / ×65 сходятся с полной толщиной
TH_CL, W_CL, R_CL3, R_CL8, D23 = 0.0028, 0.030, 0.0165, 0.0195, 0.0277; RT3, RT8 = R_CL3 + TH_CL, R_CL8 + TH_CL
C23E = (0.7317, -0.6816); C23N = (0.6816, 0.7317); C23H = (-0.2555, 0.1130); C23 = (C23H[0] + C23N[0] * RT3, C23H[1] + C23N[1] * RT3); Y_C23 = (1.655, 1.878)     # Т19
C8 = (-0.058, 0.109); C8B = -0.026; Y_C8 = (1.488, 1.875)                                # Т20 рукав 8: ось (u, w), болт u


'''
out+=block("charge_valve")+"\n\n"+block("_hexcut")+"\n\n"+bar+"сборки\n"
out+='''def bands(coll, M, sx, fig, pn, nut_fig):
    out = []
    for u, _, yy in ACC[sx]:
        for y in yy:
            o, ends = band(coll, M, fig, pn, sx, u, y); out.append(o)
            for p in ends:                                                                                              # там, где болт проходит лапу, гайка — на лапе
                out += H.nut(coll, M, fig, "421-40-12440", "01643-31232", 0.012, p - OUT(sx) * (T_B if in_patch(sx, p.z, y) else 0.0), -OUT(sx), wt=0.0032)
    return out


def mount_bolts(coll, M, sx):
    """Поз. 1, 2 рис. 421: 7 болтов M12×25 на сторону — 3 сзади и 2 + 2 спереди, все в бобышки башни рамы."""
    out = []; ex = EX_(sx)
    for kind, x, z, ys in feet(sx):
        u, w = loc(sx, x + T_B, z)
        for y in ys:
            out += H.bolt(coll, M, F9, "01010-81225", "01643-31232", 0.012, 0.025, S(sx, u, y, w), ex)
    return out


def ports2(coll, M, fig, el, ring, key):
    """Угольник / штуцер с кольцом в гнезде и кольцом в торце: el = (объект, торец, ось), ring = (номер, точка, ось), key = (номер кольца торца, код)."""
    return [el[0], H.boss_ring(coll, M, fig, *ring), H.orfs_ring(coll, M, fig, key[0], el[1], el[2], key[1])]


def build_accum_R(coll, M):
    """Правая сторона: H3530-011001 / 002 / 003 / 004 / 005 (трубка 1, рукава 2, 3, 8) и крепёж 011009. Рукава 13…16 идут к другим узлам — с их прокладкой."""
    H.mats(M); sx = -1; old = {o.name for o in coll.objects}; out = [bracket(coll, M, sx)]; Dn = V((0, -1, 0)); f = OUT(sx); bk = -FW
    for i, (u, yo, _) in enumerate(ACC[sx]):
        out += accumulator(coll, M, F2, S(sx, u, yo, W_A), UP, sx, "acc_piston_R%d" % (i + 1))
    out += bands(coll, M, sx, F3, "561-43-57970", F3) + mount_bolts(coll, M, sx) + cover(coll, M, sx)
    # штуцеры снизу (рис. 416, 418): задний повёрнут на 30°, угольник 14 — назад и наружу; передний — вдоль листа: угольник 8 вперёд, 11 — назад и вверх
    P1, P2 = (S(sx, u, yo, W_A) for u, yo, _ in ACC[sx]); d14 = bk * math.cos(math.radians(30)) + f * math.sin(math.radians(30)); R24, R18 = "07002-62434", "07002-61823"
    o, c1, s = joint_block(coll, M, F3, "561-43-84450", P1, Dn, [(d14, R24), (Dn, R18)], fw=d14); out += [o, H.boss_ring(coll, M, F3, R24, P1, Dn)]
    o, c2, s = joint_block(coll, M, F3, "561-43-84460", P2, Dn, [(FW, R18), (bk, R18), (Dn, R18)]); out += [o, H.boss_ring(coll, M, F3, R24, P2, Dn)]
    E14 = H.elbow(coll, M, F3, "02782-10522", c1 + d14 * s, d14, Dn, 5, R24); out += ports2(coll, M, F3, E14, (R24, c1 + d14 * s, d14), ("02896-61015", 5))
    E8 = H.elbow(coll, M, F3, "02782-10313", c2 + FW * s, FW, Dn, 3, R18); out += ports2(coll, M, F3, E8, (R18, c2 + FW * s, FW), ("02896-61009", 3))
    E11 = H.elbow(coll, M, F3, "02782-10314", c2 + bk * s, bk, UP * 0.927 + f * 0.375, 3, R18, H=0.053); out += ports2(coll, M, F3, E11, (R18, c2 + bk * s, bk), ("02896-61009", 3))
    N = []
    for c in (c1, c2):
        o, e = check_valve(coll, M, F3, c + Dn * s, Dn); out += o + [H.orfs_ring(coll, M, F3, "02896-61009", e, Dn, 3)]; N.append(e)
    # трубка 1 (561-43-94560): от обратного клапана заднего аккумулятора к угольнику 8 переднего, низ y 1,251; рукав 3 приходит в обратный клапан переднего
    q = H.Part(coll, M, "tube", "561-43-94560", F5); ends = (N[0], E8[1]); [H.swivel(q.add("hyd_zinc"), e, Dn, 3) for e in ends]; yb = 1.251; T1 = [N[0] + Dn * 0.0003, V((N[0].x, yb, N[0].z)), V((E8[1].x, yb, E8[1].z)), E8[1] + Dn * 0.0003]
    H.pipe(q.add("hyd_tube"), H.polyline(T1, 0.024, 8), 0.0060, 0.0042); out.append(q.done())
    out += valve_group(coll, M) + block_group(coll, M)                                                                   # плита 19 на трёх амортизаторах под верхней плитой, клапан снизу; блок 15 сверху
    out += hoses_R(coll, M, dict(E14=E14[1:], E8=E8[1:], E11=E11[1:], N=N, T1=T1, c=(c1, c2), d14=d14))
    place(coll, old, sx); return out


'''
vg=sub(block("valve_group"),("pl = X.rpoly([(2.405, 0.913), (2.624, 0.913), (2.632, 1.040), (2.604, 1.066), (2.440, 1.118), (2.405, 1.118)], 0.012, 4)","pl = X.rpoly(PL19, 0.010, 4)"),
 ("f * 0.80 - FW * 0.60","f * 0.50 - FW * 0.87"),("f + FW * 0.24","f * 0.50 + FW * 0.87"),
 ("[X.circ(p.z, -p.x, 0.0055, 18) for p in lg]","[X.circ(p.z, -p.x, 0.0055, 18) for p in lg]"))
bg=sub(block("block_group"),("wp = (w0 + 0.030, w1 - 0.030)","wp = (w0 + 0.038, w1 - 0.037)"))
out+=vg+"\n\n"+bg+"\n\n"
out+='''def block_clamp(coll, M, fig, pn, c, t, n, e, offs, R, end, bolt):
    """Половина хомута 22P-62-13540 (рис. 418): полоса с полукруглыми концами вокруг втулок и приварной сухарь с отверстием под болт. Одна втулка — второй конец плоский."""
    c, t, n, e = V(c), V(t).normalized(), V(n).normalized(), V(e).normalized(); g = 0.0004; w = W_CL; q = H.Part(coll, M, "clamp", pn, fig); two = len(offs) > 1; a0 = offs[0] - R
    pts = [(a0, g), (a0, R), (offs[-1] + R, R), (offs[-1] + R, g)] if two else [(a0, g), (a0, R), (end, R)]; P = X.path2(pts, [R - g - 1e-5] * (2 if two else 1), 10); S0 = P[-1][0]
    i = next(i for i in range(len(P) - 1) if P[i][1] - 1e-6 <= bolt <= P[i + 1][1] + 1e-6 and abs(P[i][2] - R) < 1e-6 and abs(P[i + 1][2] - R) < 1e-6); sb = P[i][0] + bolt - P[i][1]
    X.bent(q.add("hyd_zinc"), X.rpoly([(0, -w / 2), (S0, -w / 2), (S0, w / 2), (0, w / 2)], [0.0, 0.0 if two else 0.004, 0.0 if two else 0.004, 0.0], 3), [X.circ(sb, 0.0, 0.0065, 20)], TH_CL, P, lambda a, b, v: c + e * a + n * b + t * v, r=0.0006)
    ha, hb = (bolt - (offs[-1] - R - 0.0008), bolt + (offs[-1] - R - 0.0008)) if two else (offs[0] + R + 0.0020, end - 0.0006)
    X.plate(q.add("hyd_zinc"), c + n * g, e, t, n, X.rpoly([(ha, -w / 2 + 0.002), (hb, -w / 2 + 0.002), (hb, w / 2 - 0.002), (ha, w / 2 - 0.002)], 0.0012, 2), R - g + 0.0002, [X.circ(bolt, 0.0, 0.0065, 20)], r=0.0006)
    return q.done()


def obstacles(J, sheet=True, extra=(), caps=()):
    """Поле расстояний соседей рукавов справа (местные оси): аккумуляторы с хомутами, штуцеры, трубка 1, лист, плита, консоли, крышка, уложенные рукава."""
    import numpy as np
    A = ACC[-1]; N = J["N"]; ar = lambda p: np.array(p[:]); d14 = ar(J["d14"]); cu = [(ar(J["c"][0]), d14), (ar(J["c"][1]), np.array([0.0, 0.0, 1.0]))]; Dn = V((0, -1, 0))
    seg = [(a, b, 0.0062) for a, b in zip(J["T1"][:-1], J["T1"][1:])] + [(n + V((0, 0.036, 0)), n - V((0, 0.020, 0)), 0.0135) for n in N] + [(J["E8"][0] + V((0, 0.030, 0)), J["E8"][0] - V((0, 0.020, 0)), 0.0125)]
    for k, r in (("E14", 0.0165), ("E11", 0.0115), ("E8", 0.0115)):                                                      # колена угольников: от куба до оси выхода и к торцу
        P, a = J[k]; c = J["c"][0 if k == "E14" else 1]; o = P - a * ((P - c).dot(a)); seg += [(c, o, r), (o, P, r)]
    seg += list(caps)
    def box(P, lo, hi):
        lo, hi = np.array(lo), np.array(hi); q = np.abs(P - (lo + hi) / 2) - (hi - lo) / 2; return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0)
    B = [((-0.0535, y - 0.0165, 0.0), (-0.049, y + 0.0165, C8[1] - RT8)) for y in Y_C8] + [((-0.0535, y - 0.0165, C8[1] - RT8 - T_B), (-0.014, y + 0.0165, C8[1] - RT8)) for y in Y_C8] + [((-0.2455, y - 0.016, 0.0), (-0.241, y + 0.016, 0.0995)) for y in Y_C23]
    B += [((-0.337, Y_TOP, 0.0), (-0.099, Y_TOP + T_B, 0.203)), ((-0.337, Y_TOP, 0.0), (-0.018, Y_TOP + T_B, 0.069)), ((CV_A0, CV_Y - 0.084, CV_B0), (CV_A0 + 0.179, CV_Y, CV_B0 + 0.116))] + list(extra)
    B = [((lo[0], lo[1], lo[2]), (hi[0], hi[1], hi[2])) for lo, hi in B]
    ya = COV[-1][1][0] + 0.0026; yb = COV[-1][1][1]; cw = 0.1815 - 0.0023
    def phi(Q):
        x, y, u = Q[:, 0], Q[:, 1], Q[:, 2]; w = -x; d = np.full(len(Q), 9.0); L = np.stack([u, y, w], 1)
        for ua, yo, yy in A:
            r = np.hypot(w - W_A, u - ua); d = np.minimum(d, np.maximum(r - R_A, np.maximum(yo - y, y - yo - L_A))); d = np.minimum(d, np.maximum(np.maximum(r - 0.021, y - yo - L_A - 0.020), yo + L_A - y))
            for b in yy:
                h = np.abs(y - b) - 0.0205; d = np.minimum(d, np.maximum(r - R_A - 0.0032, h))
                for s in (-1, 1):
                    d = np.minimum(d, np.maximum(np.maximum(np.abs(u - ua - s * XS) - 0.0098, w - 0.0695), h + 0.0105))
        for c, e in cu:
            q = Q - c; g = np.array([e[2], 0.0, -e[0]]); d = np.minimum(d, np.max(np.stack([np.abs(q @ e), np.abs(q[:, 1]), np.abs(q @ g)], 1), 1) - 0.0252)
        for lo, hi in B:
            d = np.minimum(d, box(L, lo, hi))
        if sheet:
            d = np.minimum(d, np.where(y < Y_TOP, w + 0.02 * 0, 9.0))                                                    # наружная грань листа
        # крышка: наружная стенка, скошенная задняя грань, перед, зад, донышко и срез нижнего края; выше кромки — расстояние до неё
        k = math.hypot(0.1389, 0.0715); in_ = np.minimum.reduce([cw - w, ((cw - w) * 0.1389 + (u + 0.284) * 0.0715) / k, -0.0023 - u, u + 0.4206, y - ya, ((y - ya) * 0.050 - (w - (cw - 0.050)) * 0.064) / math.hypot(0.050, 0.064)])
        d = np.minimum(d, np.where(y <= yb, in_, np.hypot(np.maximum(in_, 0.0), y - yb)))
        for a, b, r in seg:
            a, b = ar(a), ar(b); e = b - a; t = np.clip(((Q - a) @ e) / max(e @ e, 1e-12), 0, 1); d = np.minimum(d, np.linalg.norm(Q - a - t[:, None] * e, axis=1) - r)
        return d
    return phi


'''
out+=block("tang")+"\n\n"+block("as_caps")+"\n\n"
out+='''def hoses_R(coll, M, J):
    """Рукава рис. 418: 2 (PP — угольник 11), 3 (ACC — обратный клапан переднего аккумулятора), 8 (блок — угольник 14) с хомутами 4–7, 9–12."""
    sx = -1; f = OUT(sx); Dn = V((0, -1, 0)); out = []; V7 = valve_group.ports; B7 = block_group.ports; key = "v12"
    u, w = C23; eS = S(sx, C23E[0], 0, C23E[1]); nS = S(sx, C23N[0], 0, C23N[1]); p3 = [S(sx, u, y, w) - eS * D23 for y in Y_C23]; p2 = [S(sx, u, y, w) + eS * D23 for y in Y_C23]
    cl3 = [(p3[i], p2[i], RT3) for i in range(2)]
    P, ap = V7["PP"]; A = H.End(*J["E11"]); B = H.End(P, ap, 45, Dn)                                                     # 2: прямой — угольник 11, 45° — PP клапана
    o, c2h, _ = H.hose(coll, M, F5, "02767-00308", "acc_R2", A, B, 3, 0.800, fr(A, B, 3, 0.800, p2, None, 1.02, 1.0), via=p2, phi=obstacles(J), phi_key=key); out += o
    P, ap = V7["ACC"]; B = H.End(P, ap); A = H.End(J["N"][1], Dn, 90, -FW * 0.853 + f * 0.523)                             # 3: прямой — ACC клапана, 90° — обратный клапан переднего снизу
    o, c3h, _ = H.hose(coll, M, F5, "02766-00311", "acc_R3", B, A, 3, 1.100, fr(B, A, 3, 1.100, p3[::-1], None, 1.06), via=p3[::-1] + [p3[0] - UP * 0.20], phi=obstacles(J, caps=as_caps(c2h, 0.009)), phi_key=key); out += o
    for i, y in enumerate(Y_C23):                                                                                           # 4–7: хомут на два рукава, болт M12×60 между ними
        c = S(sx, u, y, w)
        for g in (1, -1):
            out.append(block_clamp(coll, M, F5, "22P-62-13540", c, UP, nS * g, eS, (-D23, D23), R_CL3, None, 0.0))
        for p, h in ((p3[i], c3h), (p2[i], c2h)):
            out.append(H.cushion(coll, M, F5, "07095-10318", p, tang(h, p), 0.018, W_CL, R_CL3 - 0.009 - 0.0001))
        out += H.bolt(coll, M, F5, "01010-81260", "01643-31232", 0.012, 0.060, c + nS * RT3, nS)
    A = H.End(*B7["E4"]); E, a14 = J["E14"]; B = H.End(E, a14, 90, FW * 0.965 + f * 0.262); p8 = [S(sx, C8[0], y, C8[1]) for y in Y_C8]          # 8
    o, c8h, _ = H.hose(coll, M, F5, "02766-00513", "acc_R8", A, B, 5, 1.300, fr(A, B, 5, 1.300, p8[::-1], None, 1.02), via=p8[::-1] + [S(sx, -0.120, 1.345, 0.135)], phi=obstacles(J, caps=as_caps(c2h, 0.009) + as_caps(c3h, 0.009) + cl3), phi_key=key); out += o
    for y, c in zip(Y_C8, p8):                                                                                              # 9–12: хомут с одной втулкой, болт M12×65 впереди рукава
        for g in (1, -1):
            out.append(block_clamp(coll, M, F5, "22P-62-13540", c, UP, f * g, FW, (0.0,), R_CL8, 0.044, C8B - C8[0]))
        out.append(H.cushion(coll, M, F5, "07095-10524", c, tang(c8h, c), 0.024, W_CL, R_CL8 - 0.012 - 0.0001))
        out += H.bolt(coll, M, F5, "01010-81265", "01643-31232", 0.012, 0.065, S(sx, C8B, y, C8[1] + RT8), f)
    return out


'''
out+=block("fr")+"\n\n"
out+='''def build_accum_L(coll, M):
    """Левая сторона: H3530-011006 / 007 / 008 и крепёж 011009 (без рукавов 19, 20 к тормозному клапану кабины)."""
    H.mats(M); sx = 1; old = {o.name for o in coll.objects}; out = [bracket(coll, M, sx)]; Dn = V((0, -1, 0)); f = OUT(sx); R24, R18 = "07002-62434", "07002-61823"
    for i, (u, yo, _) in enumerate(ACC[sx]):
        out += accumulator(coll, M, F7, S(sx, u, yo, W_A), Dn, sx, "acc_piston_L%d" % (i + 1))
    out += bands(coll, M, sx, F8, "56D-43-57970", F8) + mount_bolts(coll, M, sx) + cover(coll, M, sx); N = []
    for (u, yo, _), an in zip(ACC[sx], (36.0, 90.0)):                                                                      # рис. 420: угольник заднего — вперёд и наружу (36° к листу), переднего — наружу
        P = S(sx, u, yo, W_A); d = FW * math.cos(math.radians(an)) + f * math.sin(math.radians(an))
        o, c, s = joint_block(coll, M, F8, "561-43-84450", P, UP, [(d, R24), (UP, R18)], fw=d); out += [o, H.boss_ring(coll, M, F8, R24, P, UP)]
        out += ports2(coll, M, F8, H.elbow(coll, M, F8, "02782-10628", c + d * s, d, UP, 6, R24), (R24, c + d * s, d), ("02896-61018", 6))
        o, e = check_valve(coll, M, F8, c + UP * s, UP, "415-62-11560"); out += o + [H.orfs_ring(coll, M, F8, "02896-61009", e, UP, 3)]; N.append(e)
    # трубка 11 (561-43-94440, рис. 420): тройник в 102 мм над передним клапаном, ветвь назад к заднему, выход ORFS 04 вверх с наклоном 14° наружу
    q = H.Part(coll, M, "tube", "561-43-94440", F8); [H.swivel(q.add("hyd_zinc"), e, UP, 3) for e in N]; bk = -FW; b0 = N[1] + UP * 0.102; h = 0.018; bm = q.add("hyd_zinc")
    X.plate(bm, b0 - UP * h, FW, V((-1, 0, 0)), UP, X.rpoly([(-h, -h), (h, -h), (h, h), (-h, h)], 0.002, 2), 2 * h, r=0.001); H.cut(bm, [H.cyl(b0 - UP * (h + 0.001), UP, 0.0042, 2 * h + 0.002, 20), H.cyl(b0 + UP * 0.0004, bk, 0.0041, h + 0.001, 20)])
    H.pipe(q.add("hyd_tube"), [N[1] + UP * 0.0003, b0 - UP * (h - 0.0001)], 0.0060, 0.0042)
    H.pipe(q.add("hyd_tube"), H.polyline([b0 + UP * 0.0004 + bk * (h - 0.0001), V((N[0].x, b0.y + 0.0004, N[0].z)), N[0] + UP * 0.0003], 0.024, 8), 0.0060, 0.0042)
    k = b0 + UP * 0.070; tl = (UP * 0.97 + f * 0.243).normalized(); top = k + tl * 0.086
    H.pipe(q.add("hyd_tube"), H.polyline([b0 + UP * (h - 0.0001), k, top - tl * 0.012], 0.030, 6), 0.0080, 0.0055); H.hexa(q.add("hyd_zinc"), top - tl * 0.0225, tl, 0.024, 0.0096, bore=0.0079); H.orfs_face(q.add("hyd_zinc"), top, tl, 4, 0.0)
    for p, a in ((b0 - UP * h, Dn), (b0 + bk * h, bk)):                                                                       # валики пайки трубок в блоке
        H.lathe(q.add("hyd_zinc"), p, a, [(0.0059, -0.0002), (0.0092, -0.0002), (0.0059, 0.0030)], 24, True)
    H.lathe(q.add("hyd_zinc"), b0 + UP * h, UP, [(0.0079, -0.0002), (0.0115, -0.0002), (0.0079, 0.0033)], 24, True); out.append(q.done())
    out.append(H.orfs_ring(coll, M, F8, "02896-61012", top, tl, 4))
    place(coll, old, sx); return out
'''
open("tools/blender/hd785_hyd_accum.py","w").write(out); print(len(out.splitlines()))
