p="tools/blender/hd785_hyd_sh_filter.py"; t=open(p).read()
def rep(a,b,n=1):
    global t
    assert t.count(a)==n,(t.count(a),a[:70]); t=t.replace(a,b)
def cut(a,b,new):
    global t
    i=t.index(a); j=t.index(b,i); t=t[:i]+new+t[j:]
cut("F_Y = (-1.045, -1.184)","F_X0 = ",'''# Узел стоит ПАРАЛЛЕЛЬНО низу лонжерона, с наклоном 9,5° (задний край выше). Рис. 396 (0,454 пкс/мм): кромка плиты 16 поднимается к заднему краю на 0,18, низ кронштейнов 15 / 14 — на 0,165 / 0,22,
# лонжерон — 0,168; план 9JY03222: между гайками U-болта 121 мм = 123 · cos. До 23.12.2026 плита стояла горизонтально и на 0,08 м ниже: высота y 1,372 снята с листа, где низ лонжерона 1,487 (у рамы 1,565).
# Детали узла строятся в «ровных» осях (x, Y, Z), затем поворачиваются вокруг оси заднего фильтра (A_Y, F_Z): LV — в мир, LI — обратно.
TILT = math.atan((FD.rail_bot(1.0) - FD.rail_bot(1.3)) / 0.3)
_CT, _ST = math.cos(TILT), math.sin(TILT)
A_Y = -1.036                                               # ось заднего фильтра: порт блока в плане 1,040 (верх блока +50 мм) и гайки 1,0525 (+80 мм) за вычетом наклона; ±5 мм
F_Y = (A_Y, A_Y - 0.137 / _CT)                             # передний: порт 1,178, гайки 1,1885 → 1,173
''')
cut("F_Z = FD.rail_bot(1.184)","PL = dict(",'''F_Z = FD.rail_bot(1.036) - 0.115                           # ось заднего фильтра y 1,451: на виде сбоку 9JY03222 она на 115 мм ниже низа лонжерона (1,372 против 1,487), ±10 мм; рис. 396 — 1,445


def _lp(Y, h):
    """Точка плана Y на высоте h над осью фильтров → Y в ровных осях узла."""
    return A_Y + (Y - A_Y + h * _ST) / _CT


def LV(p):
    """Ровные оси узла → мир (поворот на TILT вокруг оси заднего фильтра)."""
    p = np.asarray(p, float); y, z = p[..., 1] - A_Y, p[..., 2] - F_Z
    return np.stack([p[..., 0], A_Y + y * _CT - z * _ST, F_Z + y * _ST + z * _CT], -1)


def LI(p):
    """Мир → ровные оси узла."""
    p = np.asarray(p, float); y, z = p[..., 1] - A_Y, p[..., 2] - F_Z
    return np.stack([p[..., 0], A_Y + y * _CT + z * _ST, F_Z - y * _ST + z * _CT], -1)


''')
rep("y=(-1.302, -0.950)","y=(_lp(-1.302, 0.061), _lp(-0.950, 0.061))")
rep("(X_RI + 0.010, (-0.985, -1.265)), 15: (X_RO - 0.008, (-0.985, -1.265))","(X_RI + 0.010, (_lp(-0.985, 0.061), _lp(-1.265, 0.061))), 15: (X_RO - 0.008, (_lp(-0.985, 0.061), _lp(-1.265, 0.061)))")
cut("# кронштейны 14 / 15: планка рамы (Main","WEB = {",'''# кронштейны 14 / 15 — на приварных планках плит 561-46-82512 / 561-84-82850 рамы («Main Frame Bracket», рис. 396; hd785_frame_dims.HP_X, HP_PLANK): плоскость прилегания и направление болтов 35 (в планку)
TAB = {14: (FD.HP_X[14], +1.0), 15: (FD.HP_X[15], -1.0)}
TAB_H = {b: LI([(FD.HP_X[b], -z, y) for z, y in FD.HP_PLANK[b]]) for b in (14, 15)}      # три отверстия снизу вверх, ровные оси
''')
rep('''def inlet(k):
    """Входной торец фильтра k и его нормаль (внутрь машины)."""
    return np.array([F_X0, F_Y[k], F_Z]), np.array([-1.0, 0.0, 0.0])''','''def inlet_l(k):
    """Входной торец фильтра k и его нормаль (внутрь машины) — ровные оси узла."""
    return np.array([F_X0, F_Y[k], F_Z]), np.array([-1.0, 0.0, 0.0])


def inlet(k):
    """То же в мире."""
    C, n = inlet_l(k)
    return LV(C), n''')
# огибающая
cut("    d = _box_env(Wp, (PL[\"x\"][0]","    if os.path.exists(STATE):",'''    Lp = LI(Wp)
    d = _box_env(Lp, (PL["x"][0], PL["y"][0], PL["z"][0]), (PL["x"][1], PL["y"][1], PL["z"][1] + 0.019))
    for k, y in enumerate(F_Y):
        d = np.minimum(d, SD.capsule(Lp, (F_X0, y, F_Z), (F_X0 + F_L, y, F_Z), F_D / 2 + 0.001))
        x1 = F_X0 + F_L
        d = np.minimum(d, _box_env(Lp, (x1, y - BLK_HX / 1e3, F_Z + BLK_Z[0] / 1e3), (x1 + BLK_L[k] / 1e3 + 0.012, y + BLK_HX / 1e3, F_Z + BLK_Z[1] / 1e3 + 0.036)))
        d = np.minimum(d, _box_env(Lp, (F_X0 - 0.036, y - 0.048, F_Z - 0.032), (F_X0, y + 0.048, F_Z + 0.032)))
    for b, xw in WEB.items():
        d = np.minimum(d, _box_env(Lp, (xw - 0.0045, TAB_H[b][0][1], PL["z"][1]), (xw + 0.0045, PL["y"][1], PL["z"][1] + 0.14)))
        xt, s = TAB[b]
        d = np.minimum(d, _box_env(Lp, (xt - s * 0.022, TAB_H[b][0][1] - 0.02, TAB_H[b][0][2] - 0.02), (xt, TAB_H[b][2][1] + 0.02, TAB_H[b][2][2] + 0.02)))
''')
# построение
rep('''        nm = "hyd_sh_%s" % tag
''','''        nm = "hyd_sh_%s" % tag
        if grp[0]:
            bm.transform(TM)                                   # ровные оси узла → мир
''')
rep('''    def ob(tag, pn, bm, mat, rho, sub=False):
''','''    from mathutils import Matrix
    grp = [False]
    TM = Matrix.Translation((0, A_Y, F_Z)) @ Matrix.Rotation(TILT, 4, "X") @ Matrix.Translation((0, -A_Y, -F_Z))
    lvd = lambda v: np.array([v[0], v[1] * _CT - v[2] * _ST, v[1] * _ST + v[2] * _CT])      # направление → мир

    def ob(tag, pn, bm, mat, rho, sub=False):
''')
rep('flange_set("f%d" % k, C, nf, -ey, ez,','flange_set("f%d" % k, C, nf, lvd(-ey), lvd(ez),')
rep("    A_, X_, Z_ = ex, -ey, ez ","    grp[0] = True                                               # отсюда всё — в ровных осях узла\n    A_, X_, Z_ = ex, -ey, ez ")
rep("        O, _ = inlet(k)\n","        O, _ = inlet_l(k)\n")
i=t.index("    Y0 = TAB_Y - 0.026"); j=t.index("        def fbr(x, y, z):")
t=t[:i]+'''    HB = 16.0                                                    # высота приварной бобышки с резьбой M12 (рис. 396: кубик под косынкой)
    E0 = {14: 14.5, 15: 16.0}                                    # от ряда болтов 35 до переднего края полки (рис. 396 ≈ 18; у 14 край не доходит до косынки плиты рамы, z 1,350)
    for b, xw in WEB.items():
        xt, s = TAB[b]                                           # s — направление болта 35 в планку
        xf = (xt - xw) * 1e3 - s * BR_T / 2                      # середина полки относительно косынки
        H = TAB_H[b]; Y0 = min(q[1] for q in H) - 0.018; Ob_ = np.array([xw, Y0, zp1]); LY = (PL["y"][1] - 0.004 - Y0) * 1e3
        hp = [np.array([(q[1] - Y0) * 1e3, (q[2] - zp1) * 1e3]) for q in H]
        ud = (hp[2] - hp[0]) / np.linalg.norm(hp[2] - hp[0]); vd = np.array([ud[1], -ud[0]])            # вдоль ряда вверх; назад поперёк ряда
        pt = lambda h, u, v: tuple(h + ud * u + vd * v)
        body = [pt(hp[0], -20.0, -E0[b]), pt(hp[2], 18.0, -E0[b]), pt(hp[2], 18.0, 62.0), (LY, 40.0), (LY, 0.1), (hp[0][0] + 44.0, 0.1), pt(hp[0], -20.0, 26.0)]       # высота сзади 40, низ косынки — по плите 16 (рис. 396)
        xb = (B17[b][0] - xw) * 1e3
        nuts = [(xb, (yb - Y0) * 1e3) for yb in B17[b][1]]

'''+t[j:]
rep('''            jog = np.clip((y - 50.0) / 26.0, 0, 1)
            jog = jog * jog * (3 - 2 * jog)
            xc = xf * (1 - jog)                                  # средняя поверхность: полка → отгиб → косынка
            d = np.maximum(np.abs(x - xc) - BR_T / 2, SD.poly2d(Q, body))''','''            v_ = (y - hp[0][0]) * vd[0] + (z - hp[0][1]) * vd[1]
            jt = np.clip((v_ - 24.0) / 31.0, 0, 1)               # отгиб 24…55 мм за рядом болтов (рис. 396: 25…56)
            jog = jt * jt * (3 - 2 * jt)
            xc = xf * (1 - jog)                                  # средняя поверхность: полка → отгиб → косынка
            d = np.maximum(np.abs(x - xc) / np.sqrt(1.0 + (xf * 6.0 * jt * (1 - jt) / 31.0) ** 2) - BR_T / 2, SD.poly2d(Q, body))''')
rep('''            for z_ in zt:
                d = np.maximum(d, -np.maximum(np.hypot(y - 26.0, z - z_) - 6.75, np.abs(x - xf) - 12.0))''','''            for hy, hz in hp:
                d = np.maximum(d, -np.maximum(np.hypot(y - hy, z - hz) - 6.75, np.abs(x - xf) - 12.0))''')
rep('''        for zb in TAB_Z:
            q = np.array([xt, TAB_Y, zb]) - ex * s * BR_T / 1e3''','''        for h_ in H:
            q = np.array(h_) - ex * s * BR_T / 1e3''')
open(p,"w").write(t)
