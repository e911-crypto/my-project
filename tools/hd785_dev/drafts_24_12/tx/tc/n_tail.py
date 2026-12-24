
def frame_in():
    """Оси муфты (hd785_couplings: x, y, s; s — к карданному валу) → координаты модуля."""
    import hd785_couplings as K
    return K.frame(B(U_PAD, 0.0, 0.0), B(-1.0, 0.0, 0.0), B(0.0, 0.0, 1.0))


def _axis(prof, seg=144, a0=0.0):
    """Тело вращения по [(u, r)] с полюсами на оси (сплошной вал) — в координатах модуля."""
    import hd785_couplings as K
    bm = K.lathe([(r, U_PAD - u) for u, r in prof], seg, a0=a0); bm.transform(frame_in())
    return bm


def _retainer_bm():
    """Держатель 6 (561-13-79372, рис. 251; разрез X 58…147): стакан манжет 7 и 8 с двумя ушами на носке корпуса, канавка кольца 9."""
    import hd785_couplings as K
    import hd785_sdf as SD
    P = U_PAD
    bm = _axis([(P + 0.0582, 0.0752), (P + 0.0590, 0.0862), (U_RF, 0.0862), (U_RF, 0.0935), (U_NOSE, 0.0935), (U_NOSE, 0.0895), (P + 0.1030, 0.0895), (P + 0.1030, 0.0846), (P + 0.1100, 0.0846), (P + 0.1100, 0.0895),
                (P + 0.1177, 0.0895), (P + 0.1187, 0.0862), (P + 0.1474, 0.0862), (P + 0.1474, 0.0787), (P + 0.1210, 0.0787), (P + 0.1210, 0.0772), (P + 0.0973, 0.0772), (P + 0.0973, 0.0705), (P + 0.0922, 0.0705),
                (P + 0.0922, 0.0748), (P + 0.0850, 0.0748), (P + 0.0753, 0.0800), (P + 0.0604, 0.0800), (P + 0.0604, 0.0752)], 144, 0.013)
    ears = bmesh.new(); T = frame_in()
    for sg in (1, -1):                                                                                    # ухо: дуга R 119, ширина 56 мм, стенка внутрь стакана
        poly = [(x, sg * y) for x, y in SD.hull_circles([(0.0185, 0.1080, 0.0095), (-0.0185, 0.1080, 0.0095), (0.0270, 0.0890, 0.0010), (-0.0270, 0.0890, 0.0010)], 32)]
        e = K.prism(poly if sg > 0 else poly[::-1], U_PAD - U_NOSE + 0.0001, U_PAD - U_RF); K.merge(ears, e)
    ears.transform(T)
    return K.cut(bm, ears, 'UNION')


def pto_phase(z_g, a, d):
    """Фаза зубьев ведомой шестерни: у линии центров её зуб стоит во впадине ведущей (и наоборот)."""
    wd, wg = 2 * math.pi / Z_DRV, 2 * math.pi / z_g
    f = ((a - PHI0) / wd) % 1.0                      # доля шага ведущей в точке зацепления (0,5 — середина зуба)
    b = a + math.pi                                   # направление на ведущую из центра ведомой
    return b - PHI0 - wg * ((0.5 - f) % 1.0)          # встречное вращение: доля шага ведомой g = 0,5 − f (было g = f — зубья входили друг в друга)


def _vol(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    v = 0.0
    for f in bm.faces:
        vs = [lp.vert.co for lp in f.loops]
        for k in range(1, len(vs) - 1):
            v += vs[0].dot(vs[k].cross(vs[k + 1]))
    bm.free()
    return abs(v) / 6.0


def _sphere(bm, c, r, nu, nv):
    """Шар (замкнутая сетка): полюса + nv−1 поясов по nu точек."""
    top = bm.verts.new(c + Vector((0, 0, r)))
    bot = bm.verts.new(c + Vector((0, 0, -r)))
    rings = []
    for i in range(1, nv):
        th = math.pi * i / nv
        rings.append([bm.verts.new(c + Vector((r * math.sin(th) * math.cos(2 * math.pi * k / nu),
                                                 r * math.sin(th) * math.sin(2 * math.pi * k / nu), r * math.cos(th))))
                      for k in range(nu)])
    for k in range(nu):
        m = (k + 1) % nu
        bm.faces.new((top, rings[0][k], rings[0][m]))
        bm.faces.new((bot, rings[-1][m], rings[-1][k]))
        for i in range(len(rings) - 1):
            bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][m], rings[i][m]))
    return bm


def _roller_bearing(u0, u1, r_in, r_out, n_roll):
    """Роликоподшипник: кольца с бортами и цилиндрические ролики (оболочки не пересекаются, зазор 0,3 мм)."""
    bm = bmesh.new()
    t = 0.28 * (r_out - r_in)
    rm = 0.5 * (r_in + r_out)
    rr = 0.5 * (r_out - r_in - 2 * t) - 0.0003
    rev(bm, [(u0, r_in), (u1, r_in), (u1, r_in + t), (u0, r_in + t)], 64)
    rev(bm, [(u0, r_out - t), (u1, r_out - t), (u1, r_out), (u0, r_out)], 64)
    for j in range(n_roll):
        a = 2 * math.pi * j / n_roll
        cv, cw = rm * math.cos(a), rm * math.sin(a)
        n = 16
        ring_pts = []
        for k in range(n):
            th = 2 * math.pi * k / n
            # окружность ролика в плоскости, перпендикулярной оси ролика (ось ролика ∥ u): смещение по радиусу и по касательной
            dr, dt = rr * math.cos(th), rr * math.sin(th)
            v = cv + dr * math.cos(a) - dt * math.sin(a)
            ww = cw + dr * math.sin(a) + dt * math.cos(a)
            ring_pts.append((v, ww))
        A = [bm.verts.new(B(u0 + 0.0015, v, ww)) for (v, ww) in ring_pts]
        Bq = [bm.verts.new(B(u1 - 0.0015, v, ww)) for (v, ww) in ring_pts]
        bm.faces.new(A[::-1]); bm.faces.new(Bq)
        for k in range(n):
            m = (k + 1) % n
            bm.faces.new((A[k], A[m], Bq[m], Bq[k]))
    return bm


def _lip_seal(u0, u1, r_in, r_out):
    """Манжета: металлический каркас + резиновая губка (одно тело профиля «Г» с губкой к валу)."""
    t = u1 - u0
    return rev(bmesh.new(), [(u0, r_out - 0.004), (u0, r_out), (u1, r_out), (u1, r_in + 0.004), (u1 - 0.25 * t, r_in),
                             (u1 - 0.55 * t, r_in), (u0 + 0.25 * t, r_in + 0.004), (u0 + 0.25 * t, r_out - 0.004)], 96)


def _oring_bm(u, r_mid, cs_r):
    prof = [(u + cs_r * math.cos(2 * math.pi * i / 16), r_mid + cs_r * math.sin(2 * math.pi * i / 16)) for i in range(16)]
    return rev(bmesh.new(), prof, 64)


def _find(coll, tag, pn):
    for o in coll.objects:
        if o.type == "MESH" and o.name.startswith("%s@%s@" % (tag, pn)):
            return o
    raise KeyError("%s@%s" % (tag, pn))


def _drill(HF, o, holes):
    """Сверловка с сохранением плотности детали (hd785_frame._drill пересчитывает массу по стали)."""
    rho = o["mass"] / max(_vol(o), 1e-12)
    HF._drill(o, holes)
    o["mass"] = float(_vol(o) * rho)


def _holes(pts, u, a, r, depth):
    return [((u, v, w), a, r, depth) for (v, w) in pts]