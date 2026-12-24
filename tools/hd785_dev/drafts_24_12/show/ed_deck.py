import re
D='/home/user/my-project/tools/blender/'
def edit(fn,L):
    s=open(D+fn,encoding='utf8').read()
    for a,b,*n in L:
        n=n[0] if n else 1; assert s.count(a)==n,(fn,s.count(a),a[:90]); s=s.replace(a,b)
    open(D+fn,'w',encoding='utf8').write(s)
edit('hd785_deck.py',[
('Y_TOP, Y_MID, Y_PB = 4.18, 3.68, 3.03','Y_TOP, Y_MID, Y_PB = 4.18, 3.69, 3.03'),
('G1_X, G1_STUB = (-2.243, -1.690), 4.41','G1_X, G1_STUB = (-2.253, -1.715), 4.41      # рис. 638: пары отверстий переднего борта x −2,302 / −2,204 и −1,767 / −1,664 (IMG_1612 даёт то же); было −2,243, −1,690'),
('BR_TOP, BR_FOOT = (3.95, 4.38), (-2.32, 4.40)','BR_TOP, BR_FOOT = (3.95, 4.38), (-2.541, 4.366)   # лапа раскоса: 4 отверстия рис. 638 (80 × 68 мм), IMG_1612 то же; было (−2,32; 4,40), 70 × 70\nBR_D = [(dx, dz) for dx in (-0.040, 0.040) for dz in (-0.034, 0.034)]'),
('BCN_B = [(-2.630, 4.375), (-2.630, 4.475)]    # 2 болта М10×20 кронштейна маяка 561-85-81340 (рис. 241 поз. 3): отверстия и приварные гайки в 8A151 (22.12.2026, было — без гаек)',
 '# площадка маяка, рис. 638: литая накладка 22 мм с пазом под лапку планки 87920 и 4 резьбами М10 (рис. 241 поз. 3 — 4 болта); было: 2 болта прямо в листе\nBCN_B = [(x, z) for x in (-2.667, -2.620) for z in (4.502, 4.417)]; BCN_T = 0.022'),
('toe_feet() + BCN_B]','toe_feet()]'),('toe_feet() + CV6_B + BCN_B:','toe_feet() + CV6_B:'),
('    top += [_circ(BR_FOOT[0] + dx, BR_FOOT[1] + dz, 0.0065, 12)[::-1] for dx in (-0.035, 0.035) for dz in (-0.035, 0.035)]','    top += [_circ(BR_FOOT[0] + dx, BR_FOOT[1] + dz, 0.0065, 12)[::-1] for dx, dz in BR_D]'),
('''    for dx in (-0.035, 0.035):
        for dz in (-0.035, 0.035):
            wnut(bm, (BR_FOOT[0] + dx, DECK_T - TS, BR_FOOT[1] + dz), (0, -1, 0), 0.012, 0.010)
''','''    for dx, dz in BR_D:
        wnut(bm, (BR_FOOT[0] + dx, DECK_T - TS, BR_FOOT[1] + dz), (0, -1, 0), 0.012, 0.010)
    arc = lambda cx, cz, r, a0, a1, n=5: [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
    pad = arc(-2.665, 4.505, 0.010, 90, 180) + arc(-2.665, 4.496, 0.010, 180, 270) + arc(-2.655, 4.468, 0.018, 90, 0) + arc(-2.655, 4.450, 0.018, 0, -90) + arc(-2.665, 4.422, 0.010, 90, 180) + arc(-2.665, 4.415, 0.010, 180, 270) \\
        + [(-2.619, 4.405), (-2.605, 4.419), (-2.605, 4.501), (-2.619, 4.515)]
    _prism_xz(bm, pad, DECK_T - 0.0004, DECK_T + BCN_T, [_circ(x, z, 0.0048, 16)[::-1] for x, z in BCN_B])
'''),
('(x + 0.02, z - 0.025), (x + 0.02, z + 0.025), (pos + 0.006, z + 0.025)','(x + 0.02, z - 0.018), (x + 0.02, z + 0.018), (pos + 0.006, z + 0.018)'),
('(pos + 0.006, z - 0.025)','(pos + 0.006, z - 0.018)'),
('[(x - 0.025, z - 0.02), (x + 0.025, z - 0.02), (x + 0.025, pos), (x - 0.025, pos)]','[(max(x - 0.018, a0), z - 0.02), (x + 0.018, z - 0.02), (x + 0.018, pos), (max(x - 0.018, a0), pos)]'),
])
edit('hd785_cab_step.py',[
('def mirror_unit(coll, M, fig, c, nm, pn="561-54-8A610", w=0.300, h=0.460, bracket="561-54-8A150", cover="569-54-87140"):','def mirror_unit(coll, M, fig, c, nm, pn="561-54-8A610", w=0.300, h=0.460, bracket="561-54-8A150", cover="569-54-87140", Hc=0.405):'),
('W, Hc, D = w + 0.055, 0.405, 0.150; yb','W, D = w + 0.055, 0.150; yb'),
('P = path2([(-0.022, 0.030), (-0.022, 0.0), (0.022, 0.0), (0.022, 0.030)], 0.004, 3)','P = path2([(-0.0165, 0.030), (-0.0165, 0.0), (0.0165, 0.0), (0.0165, 0.030)], 0.004, 3)'),
('X.rect(-0.02, 0.0, 0.02, 0.032), 0.004','X.rect(-0.0160, 0.0, 0.0160, 0.032), 0.004'),
])
s=open(D+'hd785_deck_rails.py',encoding='utf8').read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:90]); s=s.replace(a,b)
r('YT, YM, YL = 4.180, 3.680, 3.290 ','YT, YM, YL = 4.180, 3.690, 3.200 ')
i=s.index('# ================================================================ зеркала L.H. ×2'); j=s.index('def round_mirror(coll, M):')
s=s[:i]+'''# ================================================================ зеркала на боковом поручне (рис. 655), z 4,1
def mirrors_rh(coll, M):
    """Два зеркала 561-54-8A611 (рис. 655): скобы 87120 (к трубам поручня, U-скобы 07283-33442) и 88390 (к зеркалу). Оси — IMG_1612 × IMG_1591 с поправкой
    по палубе: (−3,157; 4,12); стёкла повёрнуты к водителю на 42° / 34°. Было: 24°, кожух 0,355 × 0,405, U-скобы вдоль трубы (сквозь неё)."""
    out = []; A = V((-3.157, 0, 4.12)); zr = 4.253; hs = (YT - YM) / 2 - RR - 0.0005                 # z 4,253 — вырез планки 87920 под нижнюю U-скобу (рис. 643)
    d = V((XP - A.x, 0, zr - A.z)); Lr = d.length; d.normalize(); e = d.cross(EY).normalized(); q0 = RR + 0.005
    leg = [(Lr + s * q0 * d.x, s * q0 * e.x) for s in (-1, 1)]                                       # ноги U-скобы: поперёк трубы, в осях листа
    for ym, n in (((YT + YM) / 2, V((0.665, 0.0, -0.747))), ((YM + YL) / 2, V((0.565, 0.0, -0.825)))):
        ax0 = A + EY * ym; L, ax, v, H, yb = CS.mirror_unit(coll, M, GM, ax0 + n.normalized() * 0.060, n, pn="561-54-8A611", w=0.240, h=0.400, Hc=0.350); out += L
        y0, y1 = ym - hs, ym + hs; m = Lr * 0.50; m2 = m + 0.0005; far = Lr + 0.060                   # скоба 7 (88390) — к зеркалу, скоба 1 (87120) — к трубам, спинками друг к другу
        Q = path2([(-0.028, y0), (m, y0), (m, y1), (-0.028, y1)], 0.022, 6); S = Q[-1][0]; bm = bmesh.new()
        X.bent(bm, rpoly(rect(0, -0.032, S, 0.032), 0.012, 4), [circ(0.028, 0, 0.0085, 16), circ(S - 0.028, 0, 0.0085, 16)] + [circ(S / 2 + q, 0, 0.0085 if q > 0 else 0.0055, 14) for q in (-0.09, 0.09)], 0.008, Q,
               lambda a, b, q: V((A.x, 0, A.z)) + d * a + EY * b + e * q)
        out.append(X.obj(coll, M, "mirror_stay", "561-95-88390", GM, bm, "ext_black"))
        Q2 = path2([(far, y1), (m2, y1), (m2, y0), (far, y0)], 0.022, 6); S2 = Q2[-1][0]; bm = bmesh.new()
        X.bent(bm, rpoly(rect(0, -0.032, S2, 0.032), 0.012, 4), [circ(S2 / 2 - q, 0, 0.0085 if q > 0 else 0.0055, 14) for q in (-0.09, 0.09)] + [circ(s, w, 0.0055, 12) for a, w in leg for s in (far - a, S2 - far + a)], 0.008, Q2,
               lambda a, b, q: V((A.x, 0, A.z)) + d * a + EY * b + e * q)
        out.append(X.obj(coll, M, "mirror_stay", "561-54-87120", GM, bm, "ext_black"))
        o_ = V((A.x, 0, A.z)) + d * (m2 + 0.0082); b_ = V((A.x, 0, A.z)) + d * (m - 0.0082)
        out += X.bolt(coll, M, GM, "01010-81640", "01643-31645", 0.016, 0.040, o_ + EY * (ym + 0.09), d) + X.nut_w(coll, M, GM, "01580-11613", "01643-31645", 0.016, b_ + EY * (ym + 0.09), -d, 0.013)
        out += X.bolt(coll, M, GM, "01010-81035", "01643-31032", 0.010, 0.035, o_ + EY * (ym - 0.09), d) + X.nut_w(coll, M, GM, "01597-01009", "01643-31032", 0.010, b_ + EY * (ym - 0.09), -d)
        for y, s in ((ym + YT / 2 - YM / 2, -1), (ym - YT / 2 + YM / 2, 1)):                           # верхний конец скобы — под трубой, нижний — на трубе
            out += CS.u_clip(coll, M, GM, V((XP, y, zr)), EY * s, EX, "07283-33442", RR + 0.0088)
        for s, y in ((-1, y0), (1, y1)):
            out += X.nut_w(coll, M, GM, "01580-11613", "01643-31645", 0.016, V((A.x, y + s * 0.0002, A.z)), EY * s, 0.010)
    return out


'''+s[j:]
i=s.index('def round_mirror(coll, M):'); j=s.index('# ================================================================ маяк E0340 и мачта')
s=s[:i]+'''def round_mirror(coll, M):
    """Обзорное зеркало L3310 на пластине узла: центр (−2,125; 3,852; 4,81), стекло к водителю (IMG_1612: эллипс 21,5 × 65 пкс); наклон у машин разный (IMG_1591)."""
    c = V((-2.125, 3.852, 4.810)); n = V((0.970, -0.060, -0.220)).normalized(); h = c - n * 0.074; pl = XN + 0.066   # было n (0,976; −0,150; 0,160), стойка петлёй
    lo = V((pl, 3.605, ZPF + RR + 0.0200)); t = (h - lo).normalized(); md = lo + t * 0.165; out = []                     # прямая труба Ø22 от пластины к шарниру, раскос к верху пластины (IMG_1591)
    out += CS.round_mirror(coll, M, GR, c, n, [lo, h], [V((pl, 3.812, ZPF + RR + 0.0165)), md], [], stay_pn="561-54-81871", pn="23W-P86-2890")
    bm = bmesh.new(); X.plate(bm, V((XN, 3.700, ZPF + RR + 0.0022)), EX, EY, EZ, rpoly(rect(-0.006, -0.105, 0.080, 0.135), 0.008, 3), 0.006, [circ(q, w, 0.0055, 12) for q in (0.008, 0.044) for w in (0.045, 0.110)], r=0.001)
    out.append(X.obj(coll, M, "mirror_stay", "561-54-81871", GR, bm, "ext_black"))
    for q in (0.008, 0.044):
        for w in (0.045, 0.110):
            p = V((XN + q, 3.700 + w, ZPF + RR)); out += X.bolt(coll, M, GR, "01010-81025", "01643-31032", 0.010, 0.025, p + EZ * 0.0082, EZ) + X.nut_w(coll, M, GR, "01597-01009", "01643-31032", 0.010, p - EZ * 0.004, -EZ)
    return out


'''+s[j:]
r('for a in (-0.035, 0.035) for b in (-0.035, 0.035)], r=0.0015)','for a in (-0.034, 0.034) for b in (-0.040, 0.040)], r=0.0015)')
r('''    for a in (-0.035, 0.035):
        for b in (-0.035, 0.035):
            out += X.bolt(coll, M, G, "01010-81230"''','''    for a in (-0.034, 0.034):
        for b in (-0.040, 0.040):
            out += X.bolt(coll, M, G, "01010-81230"''')
i=s.index('def beacon(coll, M):'); j=s.index('def mast(coll, M):')
s=s[:i]+'''def beacon(coll, M):
    """Маяк 08154-12400 (рис. 241): колпак Ø138 × 0,143 со скруглённым верхом, основание Ø160, кронштейн 81340 на литой площадке палубы (4 болта), козырёк 81350.
    Место — площадка рис. 638 (z 4,46) и IMG_1612 × IMG_1591. Было: z 4,425, 2 болта в листе. Короб под полкой спереди — по IMG_1591 / 1612, номера в каталоге нет."""
    out = []; c = V((-2.793, 3.277, 4.484)); bm = bmesh.new()
    X.rev(bm, c, EY, [(0.0, -0.060), (0.060, -0.060), (0.066, -0.056), (0.068, -0.012), (0.080, -0.008), (0.080, 0.010), (0.076, 0.014), (0.0, 0.014)], 48)
    out.append(X.obj(coll, M, "beacon_base", "08154-12400", GB, bm, "ext_black", 1300.0))
    bm = bmesh.new()                                                  # белая табличка на пояске основания, к передне-правому углу
    for k in range(-4, 5):
        a = math.radians(121 + 6 * k); d = V((math.cos(a), 0, math.sin(a))); X.boxv(bm, c + EY * -0.005 + d * 0.0799 + d.cross(EY) * -0.0042, d, EY, d.cross(EY), 0.0006, 0.011, 0.0084)
    out.append(X.obj(coll, M, "beacon_label", "08154-12400", GB, bm, "ext_label", 1300.0))
    bm = bmesh.new(); X.rev(bm, c + EY * 0.0145, EY, [(0.0690, 0.0), (0.0720, 0.0), (0.0720, 0.030), (0.0695, 0.034), (0.0680, 0.040), (0.0625, 0.118), (0.0590, 0.130), (0.0500, 0.138), (0.0, 0.1405), (0.0, 0.1375), (0.0490, 0.135), (0.0565, 0.128), (0.0595, 0.117), (0.0650, 0.040)], 56)
    for k in range(32):                                               # вертикальное рифление нижнего пояса рассеивателя
        a = 2 * math.pi * k / 32; d = V((math.cos(a), 0, math.sin(a))); X.boxv(bm, c + EY * 0.018 + d * 0.0712 - d.cross(EY) * 0.0015, d, EY, d.cross(EY), 0.0022, 0.026, 0.003)
    out.append(X.obj(coll, M, "beacon_globe", "08154-10003", GB, bm, "ext_amber_lens", 1200.0))
    bm = bmesh.new(); X.rev(bm, c + EY * 0.0145, EY, [(0.0, 0.0), (0.030, 0.0), (0.030, 0.035), (0.012, 0.042), (0.012, 0.075), (0.008, 0.085), (0.0, 0.087)], 24)      # цоколь и лампа 08110
    n_ = 14; prof = [(0.036 * math.sin(math.radians(-70 + 140 * i / n_)), 0.034 * (1 - math.cos(math.radians(-70 + 140 * i / n_)))) for i in range(n_ + 1)]                 # вращающийся отражатель — параболическая пластина
    X.plate(bm, c + EY * 0.052 + V((-0.042, 0, 0)), EZ, EX, EY, [(a, b) for a, b in prof] + [(a, b - 0.002) for a, b in prof[::-1]], 0.070, r=0.0)
    out.append(X.obj(coll, M, "beacon_reflector", "08154-12400", GB, bm, "ext_steel", 1300.0))
    # кронштейн 2: лапа на площадке (4 болта), стенка по внутренней стороне планки 87920, полка с круглым концом наружу
    z0 = c.z; yf = DK.DECK_T + DK.BCN_T + 0.0002; ys = c.y - 0.0602; bm = bmesh.new(); xw = -2.6900; R = 0.068
    Q = path2([(-2.605, yf), (xw, yf), (xw, ys), (c.x - R, ys)], 0.008, 5) if False else path2([(-2.605, yf), (xw, yf), (xw, ys - 0.006), (c.x - R, ys - 0.006)], 0.006, 5)
    S = Q[-1][0]; sc = S - R; zb_ = [z - z0 for z in (4.4040, 4.5160)]
    ctr = [(0.0, zb_[0]), (0.080, zb_[0]), (0.096, -R), (sc, -R)] + [(sc + R * math.sin(math.pi * k / 16), -R * math.cos(math.pi * k / 16)) for k in range(1, 16)] + [(sc, R), (0.096, R), (0.080, zb_[1]), (0.0, zb_[1])]
    X.bent(bm, ctr, [circ(-2.605 - x, z - z0, 0.0055, 12) for x, z in DK.BCN_B] + [circ(sc, 0.0, 0.030, 24)], -0.006, Q, lambda a, b, q: V((a, b, z0 + q)))
    out.append(X.obj(coll, M, "beacon_bracket", "561-85-81340", GB, bm, "ext_black"))
    for x, z in DK.BCN_B:
        out += X.bolt(coll, M, GB, "01010-81020", "01643-31032", 0.010, 0.020, (x, yf + 0.0062, z), EY)
    # козырёк 5: стенка с передней отбортовкой и полукруглый верх; 2 болта М10×25 в приварные гайки стенки кронштейна
    xi = xw + 0.0063; yt = c.y + 0.172; zf = 4.5400; bm = bmesh.new()
    Q = path2([(xi, yf + 0.030), (xi, yt), (c.x - 0.080, yt)], 0.010, 5); S = Q[-1][0]; sc = S - 0.080; hr = 0.080
    ctr = [(0.0, -0.070), (0.16, -0.070), (0.24, -hr), (sc, -hr)] + [(sc + hr * math.sin(math.pi * k / 16), -hr * math.cos(math.pi * k / 16)) for k in range(1, 16)] + [(sc, hr), (S - 0.205, hr), (S - 0.215, zf - z0), (0.0, zf - z0)]
    X.bent(bm, ctr, [circ(0.020, z - z0, 0.0055, 12) for z in (4.440, 4.505)], -0.003, Q, lambda a, b, q: V((a, b, z0 + q)))
    X.plate(bm, V((xi + 0.0005, yf + 0.030, zf - 0.003)), EX, EY, EZ, [(0.0, 0.0), (0.030, 0.0), (0.030, 0.235), (0.018, 0.262), (0.0, 0.262)], 0.003, r=0.0005)
    out.append(X.obj(coll, M, "beacon_cover", "561-85-81350", GB, bm, "ext_black"))
    for z in (4.440, 4.505):
        out += X.bolt(coll, M, GB, "01010-81025", "01643-31032", 0.010, 0.025, (xi + 0.0032, yf + 0.050, z), EX)
    # короб под полкой: передняя стенка до внутренней стороны, дно и наружный торец — снаружи планки 87920
    bm = bmesh.new(); xo, xt, yb = -2.823, -2.7165, 3.155; yu = ys - 0.0064
    X.plate(bm, V((0, 0, 4.5495)), EX, EY, EZ, [(xo, yb), (xt, yb), (xt, 3.176), (-2.6900, 3.176), (-2.6900, yu), (xo, yu)], 0.003, [circ(-2.7260, 3.194, 0.0055, 14)], r=0.0006)
    X.plate(bm, V((xo, yb, 0)), EZ, EY, EX, [(4.4180, 0.0), (4.5497, 0.0), (4.5497, yu - yb), (4.4180, yu - yb)], 0.003, r=0.0006)
    X.plate(bm, V((0, yb, 0)), EX, EZ, EY * -1, [(xo + 0.0002, 4.4180), (xt, 4.4180), (xt, 4.5497), (xo + 0.0002, 4.5497)], 0.003, r=0.0006)
    out.append(X.obj(coll, M, "beacon_box", "НЕТ ДАННЫХ", GB, bm, "ext_black"))
    out += X.bolt(coll, M, GB, "01010-81016", "01643-31032", 0.010, 0.016, (-2.7260, 3.194, 4.5527), EZ)
    return out


'''+s[j:]
open(D+'hd785_deck_rails.py','w',encoding='utf8').write(s)
edit('hd785_ext_lib.py',[('p.inputs["Transmission Weight"].default_value = 0.55; p.inputs["IOR"].default_value = 1.35; p.inputs["Emission Color"].default_value = (0.9, 0.16, 0.0, 1.0); p.inputs["Emission Strength"].default_value = 0.10',
 'p.inputs["Transmission Weight"].default_value = 0.92; p.inputs["IOR"].default_value = 1.18; p.inputs["Emission Color"].default_value = (0.9, 0.16, 0.0, 1.0); p.inputs["Emission Strength"].default_value = 0.04')])
