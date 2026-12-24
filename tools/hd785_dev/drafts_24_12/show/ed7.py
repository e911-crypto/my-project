import re
p='/home/user/my-project/tools/blender/hd785_frame_v3.py'; s=open(p).read()
a=s.index("def rear_mount_frame(sx):"); b=s.index("def engine_front_bracket(bm, sx):")
s=s[:a]+'''# ---- места болтов кронштейнов рис. 442: снято с площадок на раме (калибровка рисунка — docs/measure/frame_audit.md), ±10 мм
PAD_T = 0.006                                                                                                    # привалочные площадки на стенке — ОЦЕНКА толщины
ENG_UP = [(2.298 + k * 0.0648, 1.825 - k * 0.0648 * 0.169) for k in (-2, -1, 0, 1, 2)]                            # верхний ряд поз. 1 / 2: средний — штифт 13, четыре — болты 14
ENG_LOW = [(2.209, 1.596), (2.309, 1.578)]
TXR_UP = [(-0.100, 1.700), (0.0015, 1.681), (0.100, 1.665), (0.198, 1.648)]                                       # 8 болтов поз. 12 кронштейнов 3 / 4
TXR_LOW = [(-0.143, 1.453), (-0.073, 1.440), (0.055, 1.417), (0.135, 1.398)]
TXR_BOLTS = TXR_UP + TXR_LOW; TXR_DOWEL = (0.091, 1.615)


def rear_mount_frame(sx):
    """Крепёж задней опоры двигателя (поз. 1 / 2) на башне: (6 болтов поз. 14, штифт поз. 13)."""
    return ENG_UP[:2] + ENG_UP[3:] + ENG_LOW, ENG_UP[2]


def stadium(pts, r, n=8):
    """Контур «овала» радиуса r вокруг цепочки точек (z, y), ход против часовой."""
    (z0, y0), (z1, y1) = pts[0], pts[-1]; a = math.atan2(y1 - y0, z1 - z0); q = [a - math.pi / 2 + math.pi * k / n for k in range(n + 1)]
    return [(z1 + r * math.cos(t), y1 + r * math.sin(t)) for t in q] + [(z0 - r * math.cos(t), y0 - r * math.sin(t)) for t in q]


def bracket_pads(bm, sx):
    """Привалочные площадки рамы под кронштейны поз. 1 / 2 и 3 / 4 (рис. 442): овалы вокруг рядов болтов, у КПП — с приливом под штифт."""
    b = _base(); xi = D.RAIL_R_XI; X = sorted((sx * (xi - PAD_T), sx * (xi + 0.012))); c = lambda P, r: [b._circ(z, y, r, 16)[::-1] for z, y in P]
    b._prism_zy(bm, stadium(ENG_UP, 0.030), *X, c(ENG_UP[:2] + ENG_UP[3:], 0.00875) + c([ENG_UP[2]], 0.0091)); b._prism_zy(bm, stadium(ENG_LOW, 0.028), *X, c(ENG_LOW, 0.00875))
    b._prism_zy(bm, stadium(TXR_LOW, 0.028), *X, c(TXR_LOW, 0.00875))
    q = arc(*TXR_UP[0], 0.030, 80, 260) + [(0.035, 1.647), (0.056, 1.628)] + arc(*TXR_DOWEL, 0.028, 200, 315) + arc(*TXR_UP[-1], 0.030, -100, 80); b._prism_zy(bm, q, *X, c(TXR_UP, 0.00875) + c([TXR_DOWEL], 0.0091))


'''+s[b:]
a=s.index("        # ---- поз. 1 / 2: полка"); b_=s.index("        # ---- поз. 5 + 7 / 6 + 8")
s=s[:a]+'''        # ---- поз. 1 / 2: гнутый лист к башне (задний край загнут внутрь, передний фланец по наклонной линии), полка под две подушки, проушина
        hs, dw = rear_mount_frame(s); m = eng_rear_bracket(s); xf = xi - PAD_T - e; t = 0.020; out.append(("561-84-82820" if s > 0 else "561-46-82490", m))
        for z, y in hs: bolt("01010-82050", "01643-32060", (s * (xf - t), y, z), -ax, 0.020, 0.050 - 0.004)
        m = bmesh.new(); b._cyl(m, (s * (xf - t - 0.001), dw[1], dw[0]), ax, 0.009, 0.040); out.append(("04020-01842", m))
        # ---- поз. 3 / 4: плита, полка с вырезом под кольцо хомута 561-16-62131 (рис. 273), две косынки
        out.append(("561-46-82552" if s > 0 else "561-46-82561", tx_rear_bracket(s)))
        for q, v in TXR_BOLTS: bolt("01010-82055", "01643-32060", (s * (xf - t), v, q), -ax, 0.020, 0.055 - 0.004)
        m = bmesh.new(); b._cyl(m, (s * (xf - t - 0.001), TXR_DOWEL[1], TXR_DOWEL[0]), ax, 0.009, 0.040); out.append(("04020-01842", m))
'''+s[b_:]
# поз. 5/6
s=s.replace("ol = [(1.385, 1.405), (1.420, 1.330), (1.715, 1.330), (1.655, 1.765), (1.425, 1.785), (1.385, 1.750)]","ol = [(1.388, 1.387), (1.634, 1.343), (1.664, 1.343), (1.690, 1.372), (1.684, 1.735), (1.388, 1.774)]")
a=s.index("        m = bmesh.new(); b._prism_zy(m, b._ccw(ol), *X(xi - ti - e, xi - e), hh + hp); q = D.TX_FRONT_X"); b_=s.index('        out.append(("561-46-82512" if s > 0 else "561-46-82522", m))')
s=s[:a]+'''        m = tx_front_bracket(s, ol, hh + hp)                                                     # внутренняя: два окна, полка с вырезом под головку траверсы, две косынки, проушина снизу
'''+s[b_:]
s=s.replace('''    zc, ys, hs, dw = rear_mount_frame(1); bolt("01010-81016", "01643-31032", (D.RAIL_R_XI - 0.0203, ys + 0.060, zc + 0.070), (-1, 0, 0), 0.010, 0.016, 0.0025)''','''    o, u, v, n, W = eng_shelf(1); P = o + u * (W - 0.018) + n * 0.017; bolt("01010-81016", "01643-31032", P + v * 0.0142, v, 0.010, 0.016, 0.0025)''')
s=s.replace("    # поз. 18 / 19: болт М10 кронштейна поз. 1 — в плиту, у верхней кромки (место — ОЦЕНКА)","    # поз. 18 / 19: болт М10 вдоль машины в приварыш на внутреннем крае полки поз. 1 (рис. 442: ось — назад; место ±20 мм)")
# новые функции кронштейнов
a=s.index("def brackets_118002():")
s=s[:a]+open('/tmp/claude-0/s/980377828174/scratchpad/w520/show/br442.py').read()+"\n\n"+s[a:]
# лонжерон: отверстия поз. 12 — в отливке под ним
s=s.replace("*X(xi, xi + W), thr + [b._circ(z, y, 0.00875, 16)[::-1] for z, y in TXR_BOLTS] + [b._circ(*TXR_DOWEL, 0.0091, 16)[::-1]])","*X(xi, xi + W), thr)")
# сверловка башни и живота
s=s.replace("zc, ys, hs, dw = rear_mount_frame(sx); ax = Vector((sx, 0, 0)); fr = Vector((0, 0, -1))","hs, dw = rear_mount_frame(sx); ax = Vector((sx, 0, 0)); fr = Vector((0, 0, -1))")
s=s.replace('''-ax, 0.0060, 0.030)])
        for key in ("C",):''','''-ax, 0.0060, 0.030)]
            + [(Vector((sx * 0.598, y, z)), ax, r, 0.040) for (z, y), r in [(h, 0.00875) for h in TXR_BOLTS] + [(TXR_DOWEL, 0.0091)]] + tank_low(sx))
        for key in ("C",):''')
s=s.replace("        engine_front_bracket(bm, sx)\n        rod_bracket","        engine_front_bracket(bm, sx); bracket_pads(bm, sx)\n        rod_bracket")
# бугор под платформой 8A140 и низ прохода выпуска
s=s.replace("SD.box(P, (1.03, 2.960, 2.0305), (0.040, 0.128, 0.150), 0.010))","SD.box(P, (1.03, 2.952, 2.0305), (0.040, 0.136, 0.150), 0.010))")
open(p,'w').write(s)
