def eng_shelf(s):
    """Плоскость полки задней опоры двигателя: (o — верх полки у листа посередине между подушками, u внутрь, v вперёд вдоль полки, n вверх, вылет). Места подушек — hd785_mounts.REAR
    и поза двигателя hd785_engine_pose."""
    import hd785_mounts as MT
    import hd785_engine_pose as EP
    S = MT.REAR; f = lambda q: EP.matrix() @ Vector((q[0], q[1], MT.shelf_top(S))); a, b_ = f(S["h"][1]), f(S["h"][0]); p, q = Vector((0, a.z, -a.y)), Vector((0, b_.z, -b_.y))
    v = (q - p).normalized(); xw = D.RAIL_R_XI - PAD_T - 0.0003 - 0.020; m = (p + q) / 2
    return Vector((s * xw, m.y, m.z)), Vector((-s, 0, 0)), v, Vector((0, v.z, -v.y)), xw - 0.424


def eng_rear_bracket(s):
    """Поз. 1 / 2 рис. 442 (561-84-82820 / 561-46-82490): лист 20 мм к площадкам башни, задний край загнут внутрь (R 45), передний фланец — по наклонной линии, полка под подушки 287-01-18340."""
    import hd785_mounts as MT
    import hd785_ext_lib as XL
    b = _base(); m = bmesh.new(); t = 0.020; xf = D.RAIL_R_XI - PAD_T - 0.0003; z0 = 2.546; o, u, v, n, W = eng_shelf(s); S = MT.REAR
    P = XL.path2([(0.0, 0.0), (0.441, 0.0), (0.441, 0.145)], 0.045, 6); L = P[-1][0]; sb = L - 0.100
    top = lambda q: 1.795 + 0.2069 * min(q, 0.396) + 0.15 * max(0.0, min(q, sb) - 0.396)
    out = [(0.0, 1.765), (0.143, 1.540), (0.174, 1.523), (0.396, 1.571), (sb, 1.612), (L - 0.024, 1.650), (L, 1.672)] + [(L - 0.030 + 0.030 * math.cos(a), top(sb) - 0.030 + 0.030 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 7)] + [(sb, top(sb)), (0.396, top(0.396)), (0.0, 1.795)]
    hs, dw = rear_mount_frame(s); XL.bent(m, out, [XL.circ(z0 - z, y, 0.0105, 20) for z, y in hs] + [XL.circ(z0 - dw[0], dw[1], 0.0092, 20)], t, P, lambda a, c, w: (s * (xf - c), w, z0 - a), 0.0015)
    d = Vector((0, 1.540 - 1.765, -0.143)).normalized(); nf = Vector((0, -d.z, d.y)); of = Vector((s * (xf - 0.0004), 1.765, z0))                                       # передний фланец: вдоль линии гиба, толщиной назад-вверх
    b._prism_uv(m, of, (-s, 0, 0), d, nf, [(0.0, -0.022), (0.155, -0.022), (0.170, -0.008), (0.170, 0.150), (0.155, 0.172), (0.050, 0.258), (0.0, 0.264)], t)
    h2 = (EPM(S["h"][0]) - EPM(S["h"][1])).length / 2; xh = abs(o.x) - S["h"][0][1]; r = 0.030
    vf = (z0 - (1.765 - o.y) * d.z / d.y - 0.0235 - o.z) / v.z; vr = -(o.z - (z0 - 0.441 + t)) / v.z - 0.0005
    c = lambda x, y, a0: [(x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))) for a in np.linspace(a0, a0 + 90, 6)]
    pl = [(-0.0005, vr + 0.026), (0.0075, vr + 0.0075), (0.026, vr)] + c(W - r, vr + r, -90) + c(W - r, vf - r, 0) + [(-0.0005, vf)]
    b._prism_uv(m, o, u, v, -n, pl, MT.T_BR, [b._circ(xh, q, MT.R_LO + 0.0006, 40)[::-1] for q in (-h2, h2)])
    f = lambda x, w, k=0.0: o + u * x + v * w - n * k
    bead(m, [f(0, vr + 0.03), f(0, vf - 0.004)], 0.008); bead(m, [f(0.028, vr), f(W - 0.012, vr)], 0.007); bead(m, [f(0.006, vf), f(W - 0.012, vf)], 0.007)
    bead(m, [f(0, vr + 0.03, MT.T_BR), f(0, vf - 0.012, MT.T_BR)], 0.007); bead(m, [of + Vector((-s, 0, 0)) * t + nf * t + d * q for q in (0.004, 0.225)], 0.008)
    zl = 2.389; yl = o.y - MT.T_BR - 0.0010; X = sorted((s * 0.4245, s * 0.4365)); b._prism_zy(m, [(zl - 0.025, yl - 0.032), (zl - 0.012, yl - 0.046), (zl + 0.012, yl - 0.046), (zl + 0.025, yl - 0.032), (zl + 0.025, yl + 0.004), (zl - 0.025, yl + 0.001)], *X, [b._circ(zl, yl - 0.024, 0.007, 16)[::-1]])
    if s > 0: b._prism_uv(m, o + u * (W - 0.018) + n * 0.017 - v * 0.014, u, n, v, [(-0.015, -0.0175), (0.015, -0.0175), (0.015, 0.008), (0.008, 0.015), (-0.008, 0.015), (-0.015, 0.008)], 0.028, [b._circ(0, 0, 0.0042, 16)[::-1]])     # приварыш под болт поз. 18
    return m


def EPM(q):
    import hd785_mounts as MT
    import hd785_engine_pose as EP
    return EP.matrix() @ Vector((q[0], q[1], MT.shelf_top(MT.REAR)))


def _ribs(b, m, s, xw, zs, tg, polys):
    """Косынки кронштейна: многоугольники (вылет от листа внутрь, y), толщина вдоль z."""
    for z, q in zip(zs, polys): b._prism_uv(m, (s * xw, 0, z), (-s, 0, 0), (0, 1, 0), (0, 0, 1), q, tg)


def tx_rear_bracket(s):
    """Поз. 3 / 4 рис. 442 (561-46-82552 / 82561) — задняя опора КПП: плита 20 мм, полка с вырезом под кольцо хомута 561-16-62131 (на ней ушки хомута, рис. 273), две косынки, колодка с 2 резьбами."""
    b = _base(); m = bmesh.new(); t = 0.020; e = 0.0004; xf = D.RAIL_R_XI - PAD_T - 0.0003; xw = xf - t; X = sorted((s * xw, s * xf)); za, ya = D.TX_REAR; k = za - 0.101
    ol = [(-0.165, 1.424), (0.125, 1.362), (0.150, 1.362), (0.283, 1.440), (0.283, 1.645), (0.255, 1.674), (-0.108, 1.738), (-0.124, 1.728), (-0.172, 1.445)]
    b._prism_zy(m, ol, *X, [b._circ(q, v, 0.0105, 16)[::-1] for q, v in TXR_BOLTS] + [b._circ(*TXR_DOWEL, 0.0092, 16)[::-1], stadium([(0.046, 1.562), (0.168, 1.562)], 0.026)[::-1]])
    z0, z1, z2, z3 = k - 0.050, k - 0.030, k + 0.235, k + 0.255; w = 0.071; g = lambda tp: [(-e, 1.442), (0.030, 1.440), (0.148, ya - 0.037), (0.148, ya + 0.036), (0.024, tp), (-e, tp)]
    _ribs(b, m, s, xw, (z0, z2), 0.020, (g(1.675), g(1.648)))
    sh = [(-e, z1 - e), (0.145, z1 - e), (0.145, za - w), (0.060, za - w), (0.042, za - w + 0.018), (0.042, za + w - 0.018), (0.060, za + w), (0.145, za + w), (0.145, z2 + e), (-e, z2 + e)]
    b._prism_uv(m, (s * xw, ya, 0.0), (-s, 0, 0), (0, 0, 1), (0, -1, 0), sh, 0.025, [b._circ(x, za + q, 0.0090, 16)[::-1] for q in (-0.0865, 0.0865) for x in (0.082, 0.122)])
    q = lambda x, y, z: Vector((s * (xw - x), y, z))
    for y, l in ((ya, 0.008), (ya - 0.025, 0.007)): bead(m, [q(0, y, z1 + 0.004), q(0, y, z2 - 0.004)], l); bead(m, [q(0.006, y, z1), q(0.138, y, z1)], l - 0.001); bead(m, [q(0.006, y, z2), q(0.138, y, z2)], l - 0.001)
    for z, tp in ((z0, 1.675), (z3, 1.648)): bead(m, [q(0, 1.446, z), q(0, tp - 0.006, z)], 0.007)
    for z, tp in ((z1, 1.675), (z2, 1.648)): bead(m, [q(0, ya + 0.006, z), q(0, tp - 0.006, z)], 0.007)
    b._prism_uv(m, q(0.045, 0, z3 - e), (-s, 0, 0), (0, 1, 0), (0, 0, 1), [(0.0, 1.462), (0.035, 1.462), (0.035, 1.522), (0.0, 1.522)], 0.020, [b._circ(0.0175, y, 0.0042, 16)[::-1] for y in (1.477, 1.507)])
    return m


def tx_front_bracket(s, ol, holes):
    """Поз. 5 / 6 рис. 442 (561-46-82512 / 82522) — внутренняя плита передней опоры КПП: окна, полка с вырезом под палец головки 515-50-11731 (2 болта сверху, рис. 273), косынки, проушина снизу."""
    b = _base(); m = bmesh.new(); ti = D.TXF_T[0]; e = 0.0004; xf = D.RAIL_R_XI - 0.0003; xw = xf - ti; X = sorted((s * xw, s * xf)); zf, yf = D.TX_FRONT; ys = yf - 0.023; k = zf - 1.530
    def rr(z0, z1, y0, y1, r=0.018): return [(cz_ + r * math.cos(math.radians(a)), cy_ + r * math.sin(math.radians(a))) for cz_, cy_, a0 in ((z1 - r, y1 - r, 0), (z0 + r, y1 - r, 90), (z0 + r, y0 + r, 180), (z1 - r, y0 + r, 270)) for a in range(a0, a0 + 91, 18)]
    b._prism_zy(m, b._ccw(ol), *X, holes + [rr(1.485, 1.595, 1.593, 1.645)[::-1], rr(1.485, 1.595, 1.447, 1.503)[::-1]])
    z0, z1, z2, z3 = 1.412, 1.430, 1.646, 1.664; g = [(-e, 1.462), (0.119, ys - 0.016), (0.119, ys + 0.046), (0.016, 1.735), (-e, 1.735)]; _ribs(b, m, s, xw, (z0, z2), 0.018, (g, g)); w = 0.033
    sh = [(-e, z1 - e), (0.112, z1 - e), (0.112, zf - w), (0.062, zf - w), (0.050, zf - w + 0.012), (0.050, zf + w - 0.012), (0.062, zf + w), (0.112, zf + w), (0.112, z2 + e), (-e, z2 + e)]
    b._prism_uv(m, (s * xw, ys, 0.0), (-s, 0, 0), (0, 0, 1), (0, -1, 0), sh, 0.022, [b._circ(xw - D.TX_FRONT_X, zf + q, 0.0095, 16)[::-1] for q in (-0.056, 0.056)])
    q = lambda x, y, z: Vector((s * (xw - x), y, z))
    for y in (ys, ys - 0.022): bead(m, [q(0, y, z1 + 0.004), q(0, y, z2 - 0.004)], 0.007); bead(m, [q(0.006, y, z1), q(0.106, y, z1)], 0.006); bead(m, [q(0.006, y, z2), q(0.106, y, z2)], 0.006)
    for z in (z0, z3): bead(m, [q(0, 1.468, z), q(0, 1.730, z)], 0.006)
    for z in (z1, z2): bead(m, [q(0, ys + 0.006, z), q(0, 1.728, z)], 0.006)
    b._prism_zy(m, [(1.432, 1.322), (1.450, 1.303), (1.528, 1.290), (1.548, 1.302), (1.548, 1.372), (1.432, 1.392)], *sorted((s * (xw + e), s * (xw + 0.014))), [b._circ(1.490, 1.332, 0.011, 20)[::-1]])
    b._prism_uv(m, q(0.086, 0, z0 - 0.018), (-s, 0, 0), (0, 1, 0), (0, 0, 1), [(0.0, ys - 0.010), (0.032, ys - 0.010), (0.032, ys + 0.040), (0.0, ys + 0.040)], 0.0184, [b._circ(0.016, ys + 0.015, 0.0042, 16)[::-1]])      # приварыш на задней косынке
    return m


def tank_low(sx):
    """Резьбы нижних опор баков в наклонной грани «живота» (hd785_tanks.low_bolts): гидробак L.H. — М20, топливный R.H. — М16."""
    import hd785_tanks as TK
    P, n = TK.low_bolts("h" if sx > 0 else "f"); r = 0.00875 if sx > 0 else 0.0069
    return [(Vector((sx * x / 1000.0, y / 1000.0, z / 1000.0)), Vector((0, -n[1], -n[0])), r, 0.045) for x, z, y in P]
