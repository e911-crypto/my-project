p="tools/blender/hd785_cowl.py"; t=open(p).read()
def r(a,b,n=1):
    global t
    assert t.count(a)==n,(t.count(a),a[:90]); t=t.replace(a,b)
r('''    hatch = rpoly(rect(*HATCH), 0.02, 3)
    top_h = [hatch] + [circ(x, z, 0.0055, 12) for x, z in HATCH_B]''','''    x0, z0, x1, z1 = HATCH; c = 0.074                                  # углы проёма срезаны ушками под болты 3 (рис. 659)
    hatch = [(x0 + c, z0), (x1 - c, z0), (x1, z0 + c), (x1, z1 - c), (x1 - c, z1), (x0 + c, z1), (x0, z1 - c), (x0, z0 + c)]
    nuts = [(x, z, 0.010) for x, z in HATCH_B] + [(q.x, q.z, 0.010) for q in board_bolts()] + [(q.x, q.z, 0.012) for q in rail_bolts()]     # приварные гайки под верхом: в листе 3,5 мм болту М10 / М12 не за что держаться — ОЦЕНКА (до 24.12.2026 18 болтов стояли в сплошном листе)
    top_h = [hatch] + [circ(x, z, d / 2 + 0.0005, 14) for x, z, d in nuts]''')
r("X.bent(bm, rpoly(c, 0.012, 3), [circ(S - (abs(x) - 0.925), y, 0.0062, 14) for x, y in STUD_F if x * s > 0],",
  "X.bent(bm, rpoly(c, 0.012, 3), [circ(S - (abs(x) - 0.925), y, h, 14) for x, y, h in [(x, y, 0.0062) for x, y in STUD_F + STUD_G if abs(x) > 0.93] + [(x, y, 0.0065) for x, y in BOLT_G] if x * s > 0],")
r("    # нижняя и верхняя перемычки за решёткой",'''    for x, z, d in nuts:
        FST.nut(bm, V((x, YT - TG + 0.0002, z)), -EY, d, 0.8 * d, conv=_bl)
    for x, y in BOLT_G:                                               # гайки болтов 23 решётки на стойках
        FST.nut(bm, V((x, y, ZF - TG + 0.0002)), -EZ, 0.012, 0.0096, conv=_bl)
    # нижняя и верхняя перемычки за решёткой''')
a=t.index("# люк над горловинами радиатора"); b=t.index("CAP_B = [")
t=t[:a]+'''# люк над горловинами радиатора (x −0,353 / −0,226, z 4,78), рис. 659 при 180 пкс/м: крышка 0,382 × 0,182, её передняя кромка — на 42 мм позади гиба верха, в одном ряду с передними болтами поручня 20 и бортика 7
# (точки 4,873…4,878). Было 4,677…4,847: болты люка попадали в верхний щиток радиатора (z 4,690…4,697), а бортик 7 с болтами стоял на крышке (24.12.2026). Место ±15 мм — ОЦЕНКА
COVER = (-0.473, 4.703, -0.088, 4.885)
HATCH = (COVER[0] + 0.010, COVER[1] + 0.010, COVER[2] - 0.010, COVER[3] - 0.010)
HATCH_B = [(x, z) for x in (COVER[0] + 0.0295, COVER[2] - 0.0295) for z in (COVER[1] + 0.0295, COVER[3] - 0.0295)]
'''+t[b:]
r('''def snap(coll, M, x, y, z):''','''def snap(coll, M, x, y, z, tb=TG):''')
r("FST.ring_washer(bm, p - EZ * TG, -EZ,","FST.ring_washer(bm, p - EZ * tb, -EZ,")
r("FST.nut(bm, p - EZ * (TG + 0.0018), -EZ,","FST.nut(bm, p - EZ * (tb + 0.0018), -EZ,")
r("        out += snap(coll, M, x, y, zg)\n","        out += snap(coll, M, x, y, zg, TG if abs(x) < 0.93 else 2 * TG + 0.0004)        # крайние кнопки нижнего ряда — сквозь решётку и стойку\n")
r("rpoly(rect(-0.525, 4.660, -0.080, 4.866), 0.015, 4)","rpoly(rect(*COVER), 0.012, 4)")
a=t.index("def boards(coll, M):"); b=t.index("HR = dict(")
t=t[:a]+'''ZB = 4.900                                                          # лицо бортиков: болты в ряду переднего края люка (рис. 659); по фото было 4,850
BOARDS = (("561-54-87860", [(-1.012, 4.560), (-1.012, 4.735), (-0.888, ZB), (-0.006, ZB)], (0.150, 0.758, 1.216)), ("561-54-87850", [(0.006, ZB), (0.904, ZB)], (0.06, 0.45, 0.84)))


def board_feet(pts, feet, t=0.0035):
    """Лапки бортика: (точка, вдоль, внутрь) по расстояниям вдоль листа."""
    P = path2(pts, 0.014, 4); out = []
    for s in feet:
        i = next(i for i in range(1, len(P)) if P[i][0] >= s); k = (s - P[i - 1][0]) / max(1e-9, P[i][0] - P[i - 1][0]); w = P[i][3]
        out.append((V((P[i - 1][1] + (P[i][1] - P[i - 1][1]) * k, YT, P[i - 1][2] + (P[i][2] - P[i - 1][2]) * k)), V((math.cos(w), 0, math.sin(w))), V((math.sin(w), 0, -math.cos(w)))))
    return P, out


def board_bolts(t=0.0035):
    return [p + EY * 0.0042 + n * (0.027 - t * 0.5) for _, pts, feet in BOARDS for p, e, n in board_feet(pts, feet)[1]]


def boards(coll, M):
    """Бортики 561-54-87860 (R.H., с загнутым концом) и 87850 (L.H.): лицо z 4,90, y 3,399…3,492, скос верхнего угла у концов."""
    out = []; t = 0.0035; y0, y1 = YT + 0.004, YT + 0.097
    for pn, pts, feet in BOARDS:
        P, FT = board_feet(pts, feet); S = P[-1][0]; bm = bmesh.new(); h = y1 - y0
        if pn.endswith("60"):
            c = [(0, 0), (S, 0), (S, h), (0.150, h), (0.110, h - 0.045), (0.010, h - 0.045), (0, h - 0.055)]
        else:
            c = [(0, 0), (S, 0), (S, h - 0.055), (S - 0.055, h), (0, h)]
        X.bent(bm, c, (), t, P, lambda a, b, v: V((a, y0 + v, b)))
        for p, e, n in FT:
            X.plate(bm, p + EY * 0.0002 - n * (t * 0.5), e, n, EY, rpoly([(-0.024, 0), (0.024, 0), (0.024, 0.046), (-0.024, 0.046)], [0, 0, 0.008, 0.008], 3), 0.004, [circ(0, 0.027, 0.0055, 12)], r=0.0008)
        out.append(X.obj(coll, M, "plate", pn, G, bm, "ext_black"))
        for p, e, n in FT:
            out += X.bolt(coll, M, G, "01010-81025", "01643-31032", 0.010, 0.025, p + EY * 0.0042 + n * (0.027 - t * 0.5), EY)
    return out


'''+t[b:]
r("HR = dict(z=4.810,","HR = dict(z=4.878,")
r("                # поручень 20 (IMG_1612 × IMG_1591)","                # поручень 20 (IMG_1612 × IMG_1591); z передних стоек — рис. 659, ряд переднего края люка (по фото выходило 4,810: ОЦЕНКА ±15 мм)")
r('''def handrail(coll, M):''','''def rail_feet():
    h = HR
    return [(h["xl"], h["zl"], EZ), (-h["x"], h["z"], EX), (h["x"], h["z"], EX), (h["xr"] + 0.014, h["zr"], EZ)]


def rail_bolts():
    return [V((x, YT + 0.0082, z)) + e * q for x, z, e in rail_feet() for q in (-0.043, 0.043)]


def handrail(coll, M):''')
r('''    feet = [(h["xl"], h["zl"], EZ), (-h["x"], h["z"], EX), (h["x"], h["z"], EX), (h["xr"] + 0.014, h["zr"], EZ)]\n''','''    feet = rail_feet()\n''')
r('''    for x, z, e in feet:
        for q in (-0.043, 0.043):
            out += X.bolt(coll, M, G, "01010-81230", "01643-31232", 0.012, 0.030, V((x, YT + 0.0082, z)) + e * q, EY)''','''    for p in rail_bolts():
        out += X.bolt(coll, M, G, "01010-81230", "01643-31232", 0.012, 0.030, p, EY)''')
open(p,"w").write(t)
