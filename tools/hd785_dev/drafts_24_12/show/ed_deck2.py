D='/home/user/my-project/tools/blender/'
def edit(fn,L):
    s=open(D+fn,encoding='utf8').read()
    for a,b in L:
        assert s.count(a)==1,(fn,s.count(a),a[:90]); s=s.replace(a,b)
    open(D+fn,'w',encoding='utf8').write(s)
edit('hd785_ext_lib.py',[
('p.inputs["Transmission Weight"].default_value = 0.92; p.inputs["IOR"].default_value = 1.18; p.inputs["Emission Color"].default_value = (0.9, 0.16, 0.0, 1.0); p.inputs["Emission Strength"].default_value = 0.04',
 'p.inputs["Transmission Weight"].default_value = 0.55; p.inputs["IOR"].default_value = 1.35; p.inputs["Emission Color"].default_value = (0.9, 0.16, 0.0, 1.0); p.inputs["Emission Strength"].default_value = 0.10'),
('"ext_led": (','"ext_amber_globe": ((0.95, 0.34, 0.015), 0.12, 0.0), "ext_led": ('),
('            if n == "ext_glass":\n','''            if n == "ext_amber_globe":                              # тонкий прозрачный колпак маяка: цветная прозрачность + блик (виден отражатель)
                nt = mt.node_tree; tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = (1.0, 0.62, 0.17, 1.0); mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.28
                nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(p.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], next(q for q in nt.nodes if q.type == "OUTPUT_MATERIAL").inputs[0])
            if n == "ext_glass":
'''),
])
edit('hd785_cab_step.py',[
('stay_pn="561-54-8A890", pn="569-54-8C330", R=0.145):','stay_pn="561-54-8A890", pn="569-54-8C330", R=0.145, br=0.008):'),
('        X.tube(bm, brace, 0.008, 0.03, 12)','        X.tube(bm, brace, br, 0.03, 12)'),
])
f='hd785_deck_rails.py'; s=open(D+f,encoding='utf8').read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:90]); s=s.replace(a,b)
# раскос: 2 болта
r('''    for q in (-0.0075, 0.0075):
        ear(bm, jb + EZ * q, EZ, -EX, 0.050, 0.020, 0.075, 0.004)
''','''    for q in (-0.0075, 0.0075):                                       # два болта друг над другом: рис. 642 поз. 14 — 2 шт., IMG_1591 (было один)
        X.plate(bm, jb + EZ * (q + 0.002), -EX, EY, -EZ, rpoly(rect(-0.020, -0.028, 0.050, 0.062), 0.011, 4), 0.004, [circ(0, w, 0.0065, 14) for w in (0.0, JB2)], r=0.001)
''')
r('YP0, YC = 3.026, 3.060\n','YP0, YC = 3.026, 3.060\nJB2 = 0.034                                                          # шаг двух болтов раскоса по высоте (IMG_1591: 40 пкс при 1200 пкс/м)\n')
r('ear(bm, jb, EZ, -EY, 0.05, 0.020, 0.040, 0.010) if False else X.plate(bm, jb - EZ * 0.005, EX, EY, EZ, rpoly(rect(-0.018, -0.050, 0.018, 0.020), 0.010, 4), 0.010, [circ(0, 0, 0.0065, 14)], r=0.001)',
  'X.plate(bm, jb - EZ * 0.005, EX, EY, EZ, rpoly(rect(-0.018, -0.050, 0.018, 0.054), 0.010, 4), 0.010, [circ(0, w, 0.0065, 14) for w in (0.0, JB2)], r=0.001)')
r('    out += joint(coll, M, jb, EZ, 0.0195)\n','    for w in (0.0, JB2):\n        out += joint(coll, M, jb + EY * w, EZ, 0.0195)\n')
# пластина обзорного зеркала — вдоль машины
i=s.index('    yp = 3.700; X.plate(bm, V((XN, yp, ZPF + RR - 0.004))'); j=s.index('\n',i)
print(s[j:j+200])
s=s[:i]+'''    o = V((XN + 0.003, 0, ZPF + RR - 0.004))                          # пластина обзорного зеркала: в плоскости вдоль машины, вперёд от стойки (рис. 653, IMG_1591); было — поперёк
    X.plate(bm, o, EZ, EY, -EX, [(0.0, 3.535), (0.020, 3.560), (0.084, 3.655), (0.088, 3.670), (0.088, 3.826), (0.080, 3.835), (0.0, 3.835)], 0.006, [circ(0.049 + a, b, 0.0055, 12) for a in (-0.016, 0.016) for b in RM_Y], r=0.001)
    X.plate(bm, o + V((-0.0005, 3.829, 0)), EZ, -EX, EZ.cross(-EX), rpoly(rect(0.0, 0.0, 0.088, 0.034), [0.002, 0.002, 0.018, 0.010], 4), 0.006, r=0.001)      # загнутый верх пластины'''+s[j:]
r('JB2 = 0.034 ','RM_Y = (3.662, 3.776)                                                # две U-скобы обзорного зеркала по высоте\nJB2 = 0.034 ')
i=s.index('def round_mirror(coll, M):'); j=s.index('# ================================================================ маяк E0340 и мачта')
s=s[:i]+'''def round_mirror(coll, M):
    """Обзорное зеркало L3310 (рис. 653): стойка-треугольник 81871 — нога в двух U-скобах на пластине узла, прямая труба к шарниру, перемычка (IMG_1591). Стекло к водителю:
    центр (−2,125; 3,852; 4,81), IMG_1612 — эллипс 21,5 × 65 пкс; наклон — ОЦЕНКА: шарнир шаровой, на двух фото зеркало повёрнуто по-разному."""
    c = V((-2.125, 3.852, 4.810)); n = V((0.970, -0.060, -0.220)).normalized(); h = c - n * 0.074; out = []; xt = XN + 0.003 + 0.017; zt = ZPF + RR + 0.045
    lo = V((xt, 3.607, zt + 0.010)); k = (3.800 - lo.y) / (h.y - lo.y)
    out += CS.round_mirror(coll, M, GR, c, n, [lo, h], [V((xt, 3.622, zt)), V((xt, 3.803, zt)), lo + (h - lo) * k], [], stay_pn="561-54-81871", pn="23W-P86-2890", br=0.011)
    for y in RM_Y:
        out += CS.u_clip(coll, M, GR, V((xt, y, zt)), -EX, EZ, "07283-32236", 0.0232, r=0.011)
        a = [(0.0112 * math.sin(math.radians(q)), 0.017 - 0.0112 * math.cos(math.radians(q))) for q in range(66, -67, -11)]      # седло 07283-52232 под трубу
        bm = bmesh.new(); X.plate(bm, V((XN + 0.0031, y - 0.010, zt)), EZ, EX, EY, [(-0.0102, 0.0), (0.0102, 0.0)] + a, 0.020, r=0.0)
        out.append(X.obj(coll, M, "clip_seat", "07283-52232", GR, bm, "ext_zinc"))
    return out


'''+s[j:]
# зеркала: своё место у каждого
r('out = []; A = V((-3.157, 0, 4.12)); zr = 4.253; hs = (YT - YM) / 2 - RR - 0.0005                 # z 4,253 — вырез планки 87920 под нижнюю U-скобу (рис. 643)\n    d = V((XP - A.x, 0, zr - A.z)); Lr = d.length; d.normalize(); e = d.cross(EY).normalized(); q0 = RR + 0.005\n    leg = [(Lr + s * q0 * d.x, s * q0 * e.x) for s in (-1, 1)]                                       # ноги U-скобы: поперёк трубы, в осях листа\n    for ym, n in (((YT + YM) / 2, V((0.665, 0.0, -0.747))), ((YM + YL) / 2, V((0.565, 0.0, -0.825)))):\n',
'''out = []; hs = (YT - YM) / 2 - RR - 0.0005; q0 = RR + 0.005
    # верхний узел стоит на 0,07 м дальше назад нижнего (оба фото); нижний — против выреза планки 87920 под U-скобу, z 4,253 (рис. 643)
    for ym, n, az, zr in (((YT + YM) / 2, V((0.665, 0.0, -0.747)), 4.065, 4.175), ((YM + YL) / 2, V((0.565, 0.0, -0.825)), 4.130, 4.253)):
        A = V((-3.157, 0, az)); d = V((XP - A.x, 0, zr - A.z)); Lr = d.length; d.normalize(); e = d.cross(EY).normalized()
        leg = [(Lr + s * q0 * d.x, s * q0 * e.x) for s in (-1, 1)]                                   # ноги U-скобы: поперёк трубы, в осях листа
''')
r('GM, ax0 + n.normalized() * 0.060, n, pn="561-54-8A611", w=0.240, h=0.400, Hc=0.350)','GM, ax0 + n.normalized() * 0.060 - EY * 0.011, n, pn="561-54-8A611", w=0.240, h=0.400, Hc=0.362)')
# маяк: тонкое основание на полке, колпак ниже
i=s.index('    out = []; c = V((-2.793, 3.277, 4.484)); bm = bmesh.new()'); j=s.index('    # кронштейн 2: лапа на площадке')
s=s[:i]+'''    out = []; c = V((-2.793, 3.2320, 4.484)); bm = bmesh.new()             # низ колпака; было 3,277 на высоком стакане — по обоим фото колпак сидит прямо на полке
    X.rev(bm, c, EY, [(0.0, -0.0150), (0.080, -0.0150), (0.084, -0.012), (0.084, -0.001), (0.080, 0.0), (0.0, 0.0)], 48)
    for a in (35, 155, 275):                                               # три ушка колпака с винтами
        d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a)))); X.boxv(bm, c - EY * 0.012 + d * 0.080 - d.cross(EY) * 0.007, d, EY, d.cross(EY), 0.014, 0.010, 0.014)
    out.append(X.obj(coll, M, "beacon_base", "08154-12400", GB, bm, "ext_black", 1300.0))
    bm = bmesh.new()                                                  # белая табличка на пояске основания, к передне-правому углу
    for k in range(-4, 5):
        a = math.radians(121 + 6 * k); d = V((math.cos(a), 0, math.sin(a))); X.boxv(bm, c + EY * -0.0115 + d * 0.0839 + d.cross(EY) * -0.0044, d, EY, d.cross(EY), 0.0006, 0.010, 0.0088)
    out.append(X.obj(coll, M, "beacon_label", "08154-12400", GB, bm, "ext_label", 1300.0))
    bm = bmesh.new(); X.rev(bm, c + EY * 0.0003, EY, [(0.0775, 0.0), (0.0800, 0.0), (0.0800, 0.030), (0.0770, 0.034), (0.0745, 0.038), (0.0655, 0.140), (0.0620, 0.154), (0.0520, 0.164), (0.0, 0.1680), (0.0, 0.1655), (0.0510, 0.1615), (0.0598, 0.1525), (0.0630, 0.139), (0.0720, 0.038)], 56)
    for k in range(48):                                               # вертикальное рифление нижнего пояса рассеивателя
        a = 2 * math.pi * k / 48; d = V((math.cos(a), 0, math.sin(a))); X.boxv(bm, c + EY * 0.003 + d * 0.0793 - d.cross(EY) * 0.0015, d, EY, d.cross(EY), 0.0022, 0.026, 0.003)
    out.append(X.obj(coll, M, "beacon_globe", "08154-10003", GB, bm, "ext_amber_globe", 1200.0))
    bm = bmesh.new(); X.rev(bm, c + EY * 0.0003, EY, [(0.0, 0.0), (0.034, 0.0), (0.034, 0.030), (0.014, 0.038), (0.012, 0.080), (0.008, 0.092), (0.0, 0.095)], 24)      # цоколь и лампа 08103-02460
    n_ = 14; prof = [(0.046 * math.sin(math.radians(-75 + 150 * i / n_)), 0.040 * (1 - math.cos(math.radians(-75 + 150 * i / n_)))) for i in range(n_ + 1)]                 # вращающийся отражатель — параболическая пластина
    X.plate(bm, c + EY * 0.046 + V((-0.030, 0, -0.024)), V((0.62, 0, -0.78)), V((0.78, 0, 0.62)), EY, [(a, b) for a, b in prof] + [(a, b - 0.002) for a, b in prof[::-1]], 0.092, r=0.0)
    out.append(X.obj(coll, M, "beacon_reflector", "08154-12400", GB, bm, "ext_steel", 1300.0))
'''+s[j:]
r('ys = c.y - 0.0602; bm = bmesh.new(); xw = -2.6900; R = 0.068','ys = c.y - 0.0152; bm = bmesh.new(); xw = -2.6900; R = 0.080')
r('[(0.0, zb_[0]), (0.080, zb_[0]), (0.096, -R), (sc, -R)]','[(0.0, zb_[0]), (sc, -R)]')
r('[(sc, R), (0.096, R), (0.080, zb_[1]), (0.0, zb_[1])]','[(sc, R), (0.150, R), (0.130, zb_[1]), (0.0, zb_[1])]')
r('yt = c.y + 0.172;','yt = 3.449;')
open(D+f,'w',encoding='utf8').write(s)
