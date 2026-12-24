import re
T='/home/user/my-project/tools/blender/'
def ed(fn, reps):
    s=open(T+fn,encoding='utf-8').read()
    for a,b in reps:
        assert s.count(a)==1,(fn,s.count(a),a[:90]); s=s.replace(a,b)
    open(T+fn,'w',encoding='utf-8').write(s); print(fn,len(reps))
ed('hd785_frame_dims.py',[
 ('''    """Низ переднего лонжерона. [МОД] (контур [С]): на [208] закрыт трубами, прямая не выделена."""
    return 1.180 + (z - 4.52) * (1.180 - 1.350) / (4.52 - 3.143)''',
  '''    """Низ переднего лонжерона (наружная грань нижней полки). [208] прямая 1,706 − 0,132 z, стр. 159 после поправки листа −23 мм 1,714 − 0,132 z; рис. 441 ниже прежнего на 43 мм, ±15 мм.
    22.12.2026: было 1,180 на z 4,52 и 1,340 на 3,222 [МОД] — на 0,055…0,065 м выше: прямую искали под трубами и не выделили."""
    return 1.710 - 0.1320 * z'''),
 ('BUMPER_Y = (1.050, 1.345) ','BUMPER_Y = (1.090, 1.345) '),
 ('[208], один вид — 1,087 / 1,337: низ расходится на 37 мм при точности ±20, принято по двум источникам','высота 0,250: [208] 1,080…1,087 / 1,329…1,337, стр. 159 1,12 / 1,36 (лист выше на 23 мм), рис. 440 0,24, IMG_1591 0,24. 22.12.2026: был низ 1,050'),
])
ed('hd785_exterior.py',[
 ('BY0, BY1, BZ = 1.050, 1.345, 5.012 ','BY0, BY1, BZ = 1.090, 1.345, 5.012 '),
 ('было 1,45 и низ 1,10)','было 1,45 и низ 1,10; 22.12.2026 низ 1,050 → 1,090: высота 0,25 по стр. 208, 159, рис. 440 и IMG_1591)'),
 ('BWIN = (1.166, 1.536, 1.078, 1.224)','BWIN = (1.166, 1.536, 1.118, 1.266)'),
 ('CLR_B = ((0.232, 1.272), (0.232, 1.080), (0.820, 1.276), (0.820, 1.080))','CLR_B = ((0.232, 1.306), (0.232, 1.120), (0.820, 1.308), (0.820, 1.120))'),
 ('pts = [(0.205, 1.300), (0.205, 1.050), (0.244, 1.050), (0.244, 0.985), (0.802, 0.985), (0.802, 1.050), (0.848, 1.050), (0.848, 1.300)]',
  'pts = [(0.205, 1.334), (0.205, 1.090), (0.244, 1.090), (0.244, 1.025), (0.802, 1.025), (0.802, 1.090), (0.848, 1.090), (0.848, 1.334)]'),
 ('min(ys) >= 1.045 and','min(ys) >= 1.045 and'),
])
ed('hd785_stairway.py',[
 ('out = []; bm = bmesh.new(); t = 0.0045; z1 = 5.058; y1 = 1.0860; yb = 1.0225;','out = []; bm = bmesh.new(); t = 0.0045; z1 = 5.058; dy = D.BUMPER_Y[0] - 1.050; y1 = 1.0860 + dy; yb = 1.0225 + dy; yh = 1.053 + dy;   # dy — вместе с низом бампера (22.12.2026: 1,050 → 1,090)\n   '),
 ('[circ(1.053 - yb, x, 0.007, 14) for x in BS]','[circ(yh - yb, x, 0.007, 14) for x in BS]'),
 ('FST.nut(bm, V((x, 1.053, z1 - t))','FST.nut(bm, V((x, yh, z1 - t))'),
 ('EX, EZ, 1.053, 0.828, 0.572, 0.420,','EX, EZ, yh, 0.828 + dy, 0.572 + dy, 0.420,'),
])
ed('hd785_frame_v3.py',[
 ('(3.222, 1.332), (3.180, 1.318), (3.107, 1.302), (3.050, 1.250), (3.015, 1.170)','(3.222, 1.2847), (3.180, 1.284), (3.107, 1.276), (3.050, 1.236), (3.015, 1.165)'),
 ('''def engine_front_bracket(bm, sx):
    """Сварной кронштейн передней опоры двигателя на внутренней стенке лонжерона (рис. 440 / 441): форма и место — hd785_mounts."""
    import hd785_mounts as MT
    import hd785_engine_pose as EP
    t = MT._bracket(MT.FRONT, sx, D.RAIL_F_XI); t.transform(EP.matrix()); me = bpy.data.meshes.new("tmp"); t.to_mesh(me); t.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
''','''def engine_front_bracket(bm, sx):
    """Кронштейн передней опоры двигателя на внутренней стенке лонжерона, рис. 440 / 441 (docs/measure/engine_mounts_B0100.md): полка под подушки 569-01-81130 между двумя
    вертикальными стенками 16 мм; задняя стенка внизу загнута вперёд в дно, перёд между полкой и дном открыт. Места подушек — hd785_mounts.FRONT и поза двигателя, форма ±20 мм.
    22.12.2026: была полка с двумя косынками снизу (hd785_mounts._bracket) — с рис. 441 при увеличении не сверялась."""
    import hd785_mounts as MT
    import hd785_ext_lib as XL
    b = _base(); S = MT.FRONT; f = lambda q: EPM((q[0], q[1], MT.shelf_top(S))); a, c = f(S["h"][0]), f(S["h"][1])                     # перёд, зад: верх полки у отверстий
    P = lambda q: Vector((q.x, q.z, -q.y)); a, c = P(a), P(c); a, c = (a, c) if a.z > c.z else (c, a); v = (a - c).normalized(); v = Vector((0.0, v.y, v.z)).normalized(); n = Vector((0.0, v.z, -v.y))
    xh = abs(a.x); xi = D.RAIL_F_XI + 0.0004; xe = 0.517; t = 0.016; zf, zr = a.z + 0.093, c.z - 0.083                                  # лицо передней и зад задней стенки
    ys = lambda z: a.y + (z - a.z) * v.y / v.z; yb = D.rail_f_bot(zf) - 0.006; ytop = lambda z: D.rail_f_top(z) - 0.034; xb = 0.594; s = float(sx)

    def wall(z, low):                                                                                                                      # контур стенки (x, y): верх 35 мм у лонжерона, вогнутая дуга к полке
        y = ys(z); c1 = [(0.566 + 0.070 * math.sin(q), y + 0.002 + 0.046 * (1 - math.cos(q))) for q in np.linspace(math.pi / 2, 0.0, 9)]
        return [(xi, ytop(z)), (0.636, ytop(z))] + c1 + [(xe + 0.008, y + 0.0015), (xe, y - 0.006)] + low(y)
    front = wall(zf, lambda y: [(xe, y - 0.040)] + [(xe + 0.077 * (1 - math.cos(q)), y - 0.045 - 0.052 * math.sin(q)) for q in np.linspace(0.12, math.pi / 2, 8)] + [(xb, yb + 0.006), (xb + 0.006, yb), (xi, yb)])
    rear = wall(zr, lambda y: [(xe, y - 0.028)] + [(xe + 0.077 * (1 - math.cos(q)), y - 0.030 - 0.130 * math.sin(q)) for q in np.linspace(0.10, math.pi / 2, 9)] + [(xi, y - 0.160)])
    X_ = lambda q: XL.clean([(s * x, y) for x, y in q], 0.0008)
    XL.plate(bm, (0, 0, zf - t), (1, 0, 0), (0, 1, 0), (0, 0, 1), XL.ccw(X_(front)), t, r=0.0018)
    XL.plate(bm, (0, 0, zr), (1, 0, 0), (0, 1, 0), (0, 0, 1), XL.ccw(X_(rear)), t, r=0.0018)
    # низ задней стенки: гиб R 85 вперёд и дно до передней стенки
    yr = ys(zr) - 0.160; R_ = min(0.085, yr - yb - 0.010); out = [(zr, yr + 0.0004)] + [(zr + R_ - R_ * math.cos(q), yb + R_ - R_ * math.sin(q)) for q in np.linspace(0.0, math.pi / 2, 10)] + [(zf - t + 0.0004, yb)]
    inn = [(zr + t, yr + 0.0004)] + [(zr + R_ - (R_ - t) * math.cos(q), yb + R_ - (R_ - t) * math.sin(q)) for q in np.linspace(0.0, math.pi / 2, 10)] + [(zf - t + 0.0004, yb + t)]
    b._prism_zy(bm, b._ccw(out + inn[::-1]), *sorted((s * xb, s * xi)))
    # полка: между стенками, верх — плоскость под фланцами подушек
    o = Vector((s * xi, ys(zr + t - 0.0004), zr + t - 0.0004)); L = (zf - t + 0.0004 - o.z) / v.z; h = [(xi - xh, (q.z - o.z) / v.z) for q in (a, c)]
    XL.plate(bm, o, (-s, 0, 0), v, n, [(0.0, 0.0), (xi - xe - 0.001, 0.0), (xi - xe - 0.001, L), (0.0, L)] if s < 0 else [(0.0, 0.0), (xi - xe - 0.001, 0.0), (xi - xe - 0.001, L), (0.0, L)], -MT.T_BR, [XL.circ(u_, w_, MT.R_LO + 0.0006, 40) for u_, w_ in h])
    # швы: стенки и дно к лонжерону, полка к стенкам и лонжерону
    V_ = lambda x, y, z: Vector((s * x, y, z)); g = xi - 0.0004
    for z0, y0 in ((zf, yb), (zf - t, yb + t), (zr, yr), (zr + t, yr)): bead(bm, [V_(g, y0 + 0.004, z0), V_(g, ytop(z0) - 0.003, z0)], 0.007)
    bead(bm, [V_(g, y, z) for z, y in out[1:]], 0.007)
    for z0 in (zr + t, zf - t):
        bead(bm, [V_(x, ys(z0), z0) for x in (xe + 0.010, g - 0.006)], 0.006); bead(bm, [V_(x, ys(z0) - MT.T_BR / v.z, z0) for x in (xe + 0.010, g - 0.006)], 0.005)
    bead(bm, [V_(g, ys(z), z) for z in (zr + t + 0.004, zf - t - 0.004)], 0.007); bead(bm, [V_(x, yb + t, zf - t) for x in (xb + 0.006, g - 0.006)], 0.006)
'''),
])
ed('hd785_mounts.py',[
 ('H_UP, H_LO, R_UP, R_LO = 0.028, 0.022, 0.0465, 0.0385 ','H_UP, H_LO, R_UP, R_LO = 0.0293, 0.0230, 0.0490, 0.0385 '),
 ('(рис. 174, 3,215 мм/пкс)','(рис. 174, 3,367 мм/пкс по шагу 199 мм; было 3,215 по 190)'),
 ('plate=("561-01-81140", 0.203, 0.073)','plate=("561-01-81140", 0.2125, 0.0765)'),
 ('plate=("561-01-61141", 0.182, 0.067)','plate=("561-01-61141", 0.190, 0.070)'),
 ('''            put("frame_engine_%s_bracket" % ("front" if S is FRONT else "rear"), "(рама)", _bracket(S, s, HF.XI), "steel", fig="J3100-118001")
''',''),
])
