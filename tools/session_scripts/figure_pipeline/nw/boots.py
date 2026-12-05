"""Рабочие ботинки (спецобувь): кожаный верх с усиленным подноском и задником, шнуровка на 6 пар люверсов, мягкий кант голенища,
двухслойная подошва (ПУ-промежуточный слой + протектор «ёлочкой») с каблуком. make_boot(xh, xt, y1, y0) -> V, F, M (M — индекс в MATS).
Система координат модели: пятка на y1, носок на y0 (вперёд = -Y), пол z=0."""
import math, numpy as np
MATS = ("shoe", "sole", "tread", "lace", "eyelet")
def _cap(u): return math.sqrt(max(0.0, 1 - u * u))
def make_boot(xh, xt, y1, y0):
    Lf = y1 - y0; V = []; F = []; M = []
    def add(vs, fs, m):
        b = len(V); V.extend([(float(v[0]), float(v[1]), float(v[2])) for v in vs])
        for i, f in enumerate(fs): F.append([b + j for j in f]); M.append(m[i] if isinstance(m, (list, tuple)) else m)
    def A(t):                                                        # полуширина верха
        if t < 0.10: a = 0.043 * _cap((0.10 - t) / 0.10) ** 0.8
        elif t > 0.86: a = 0.054 * _cap((t - 0.86) / 0.14) ** 0.75
        else: a = float(np.interp(t, [0.10, 0.30, 0.66, 0.86], [0.043, 0.046, 0.057, 0.054]))
        return max(a, 0.004)
    def B(t):                                                        # высота верха над рантом
        if t > 0.86: b = 0.058 * _cap((t - 0.86) / 0.14) ** 0.6
        else: b = float(np.interp(t, [0, 0.03, 0.07, 0.29, 0.335, 0.40, 0.52, 0.64, 0.75, 0.86], [0.150, 0.168, 0.172, 0.172, 0.150, 0.118, 0.080, 0.066, 0.061, 0.058]))
        return max(b, 0.008)
    XC = lambda t: xh + (xt - xh) * t
    YY = lambda t: y1 - Lf * t
    HS = lambda t: float(np.interp(t, [0, 0.3, 0.6, 0.9, 1.0], [0.030, 0.029, 0.021, 0.021, 0.027]))
    ZB = lambda t: float(np.interp(t, [0, 0.012, 0.30, 0.36, 0.50, 0.56, 0.9, 1.0], [0.006, 0, 0, 0.010, 0.010, 0, 0, 0.008]))
    EX = lambda t: float(np.interp(t, [0.5, 0.8], [0.75, 0.62]))
    def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
    def P0(t, th):
        cs = math.cos(th); sn = max(math.sin(th), 0.0); e = EX(t)
        return np.array([XC(t) + A(t) * math.copysign(abs(cs) ** e, cs), YY(t), HS(t) + B(t) * sn ** e])
    def NRM(t, th):
        dt = 2e-3; dh = 2e-3; t0 = min(max(t, dt), 1 - dt); h0 = min(max(th, dh), math.pi - dh)
        n = np.cross(P0(t0 + dt, h0) - P0(t0 - dt, h0), P0(t0, h0 + dh) - P0(t0, h0 - dh)); ln = np.linalg.norm(n)
        if ln < 1e-12: return np.array([0.0, 0.0, 1.0])
        n /= ln; c = np.array([XC(t), YY(t), HS(t) + 0.4 * B(t)])
        return n if n @ (P0(t, th) - c) > 0 else -n
    def PANEL(t, th):                                                # накладные детали верха: подносок и задник (выступают на толщину кожи)
        h = B(t) * max(math.sin(th), 0.0) ** EX(t)
        toe = sm((t - 0.735) / 0.012); heel = sm((0.245 - t) / 0.014) * sm((0.066 - h) / 0.006)
        return 0.0019 * max(toe, heel)
    def P(t, th, off=0.0):
        o = off + PANEL(t, th)
        return P0(t, th) + o * NRM(t, th) if o else P0(t, th)
    def TH(t, dx):                                                   # угол по смещению от гребня (dx > 0 — в сторону +X)
        c = min(1.0, abs(dx) / A(t)) ** (1.0 / EX(t)); return math.acos(math.copysign(c, dx))
    def PD(t, dx, off=0.0): return P(t, TH(t, dx), off)
    # ---------- верх
    ts = sorted(set(np.round(np.r_[np.linspace(0, 1, 61), 0.004, 0.012, 0.025, 0.975, 0.988, 0.996, np.linspace(0.225, 0.265, 5), np.linspace(0.725, 0.76, 6)], 5)))
    MT = 40; ths = [math.pi * j / (MT - 1) for j in range(MT)]
    vs = [P(t, th) for t in ts for th in ths]; fs = []
    for i in range(len(ts) - 1):
        for j in range(MT): fs.append([i * MT + j, i * MT + (j + 1) % MT, (i + 1) * MT + (j + 1) % MT, (i + 1) * MT + j])
    fs.append([j for j in range(MT)]); fs.append([(len(ts) - 1) * MT + j for j in range(MT)][::-1])
    add(vs, fs, 0)
    # ---------- подошва: промежуточный слой с рантом + протекторный слой
    YS = lambda t: y1 + 0.004 - (Lf + 0.010) * t
    us = sorted(set(np.round(np.r_[np.linspace(0, 1, 61), 0.004, 0.012, 0.988, 0.996], 5))); vs = []; fs = []; ms = []
    def WS(t): return A(t) + 0.0045
    def ZL(t): return ZB(t) + 0.005                                   # низ тела подошвы (ниже — грунтозацепы)
    for t in us:
        w0 = WS(t); w1 = w0 + 0.0022; w2 = w0 + 0.0030; hs = HS(t); zb = ZL(t); T = hs - zb; xc = XC(t); yy = YS(t)
        zz = [zb, zb + 0.42 * T, zb + 0.50 * T, hs - min(0.0045, 0.30 * T), hs - min(0.0035, 0.22 * T), hs]
        for sx, zi in ((-w1, 0), (-w1, 1), (-w0, 2), (-w0, 3), (-w2, 4), (-w2, 5), (w2, 5), (w2, 4), (w0, 3), (w0, 2), (w1, 1), (w1, 0)): vs.append((xc + sx, yy, zz[zi]))
    for i in range(len(us) - 1):
        for j in range(12): fs.append([i * 12 + j, i * 12 + (j + 1) % 12, (i + 1) * 12 + (j + 1) % 12, (i + 1) * 12 + j]); ms.append(2 if j in (0, 10, 11) else 1)
    fs.append(list(range(12))); ms.append(1); fs.append([(len(us) - 1) * 12 + j for j in range(12)][::-1]); ms.append(1)
    add(vs, fs, ms)
    HEX = [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]]
    bars = [0.035 + 0.050 * i for i in range(5)] + [0.585 + 0.050 * i for i in range(8)]
    for t in bars:                                                   # грунтозацепы «ёлочкой»
        wd = 0.027; dv = 0.016
        for sg in (-1, 1):
            q = []
            for (tt, xe) in ((t, sg), (t + wd, sg), (t + wd + dv, 0), (t + dv, 0)):
                tt = min(tt, 0.992); q.append((XC(tt) + xe * (WS(tt) + 0.0022), YS(tt), tt))
            vs = [(x_, y_, ZB(t_)) for x_, y_, t_ in q] + [(x_, y_, ZL(t_) + 0.0012) for x_, y_, t_ in q]
            add(vs, HEX, 2)
    # ---------- мягкий кант голенища
    tc = 0.172; cx, cyy, cz = XC(tc), YY(tc), HS(tc) + B(tc) - 0.010; rx, ry, rt = A(tc) * 0.80, 0.150 * Lf, 0.0105
    NU, NV = 32, 10; vs = []; fs = []
    for i in range(NU):
        u = 2 * math.pi * i / NU
        for j in range(NV):
            v = 2 * math.pi * j / NV; rr = 1 + rt * math.cos(v) / max(rx, ry)
            vs.append((cx + (rx + rt * math.cos(v)) * math.cos(u), cyy + (ry + rt * math.cos(v)) * math.sin(u), cz + rt * math.sin(v)))
    for i in range(NU):
        for j in range(NV): fs.append([i * NV + j, ((i + 1) % NU) * NV + j, ((i + 1) % NU) * NV + (j + 1) % NV, i * NV + (j + 1) % NV])
    add(vs, fs, 0)
    # ---------- берцы под люверсы (две накладные полосы вдоль шнуровки)
    T0, T1 = 0.332, 0.650; tl = np.r_[T0 - 0.006, np.linspace(T0, T1, 26), T1 + 0.006]; dxs = [0.0045, 0.0062, 0.0115, 0.017, 0.0228, 0.0245]; ofs = [0.0, 0.0023, 0.0026, 0.0026, 0.0023, 0.0]
    for sg in (-1, 1):
        vs = []; fs = []
        for i, t in enumerate(tl):
            e_ = 0.0 if i in (0, len(tl) - 1) else 1.0
            for d_, o_ in zip(dxs, ofs): vs.append(PD(t, sg * d_, o_ * e_ + 0.0002))
        n_ = len(dxs)
        for i in range(len(tl) - 1):
            for j in range(n_ - 1): fs.append([i * n_ + j, i * n_ + j + 1, (i + 1) * n_ + j + 1, (i + 1) * n_ + j])
        add(vs, fs, 0)
    # ---------- люверсы и шнурки
    def tube(pts, r, m, closed=False, ns=6):
        pts = [np.asarray(p, float) for p in pts]; n = len(pts); vs = []; fs = []
        for i, p in enumerate(pts):
            a_ = pts[(i - 1) % n] if (closed or i > 0) else p; b_ = pts[(i + 1) % n] if (closed or i < n - 1) else p
            tg = b_ - a_; tg /= max(np.linalg.norm(tg), 1e-9); ref = np.array([0.0, 0.0, 1.0]) if abs(tg[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
            u = np.cross(tg, ref); u /= np.linalg.norm(u); v = np.cross(tg, u)
            for k_ in range(ns):
                an = 2 * math.pi * k_ / ns; vs.append(p + r * (math.cos(an) * u + math.sin(an) * v))
        for i in range(n if closed else n - 1):
            for k_ in range(ns): fs.append([i * ns + k_, i * ns + (k_ + 1) % ns, ((i + 1) % n) * ns + (k_ + 1) % ns, ((i + 1) % n) * ns + k_])
        if not closed: fs.append(list(range(ns))[::-1]); fs.append([(n - 1) * ns + k_ for k_ in range(ns)])
        add(vs, fs, m)
    def blob(c, n, r, th_, m, nu=10, nv=5):                           # сплюснутый шарик (люверс, узел)
        n = np.asarray(n, float); n /= np.linalg.norm(n); ref = np.array([0.0, 1.0, 0.0]) if abs(n[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
        u = np.cross(n, ref); u /= np.linalg.norm(u); v = np.cross(n, u); vs = []; fs = []
        for j in range(nv + 1):
            ph = math.pi * j / nv
            for i in range(nu):
                an = 2 * math.pi * i / nu; vs.append(np.asarray(c) + r * math.sin(ph) * (math.cos(an) * u + math.sin(an) * v) + th_ * math.cos(ph) * n)
        for j in range(nv):
            for i in range(nu): fs.append([j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i])
        add(vs, fs, m)
    te = np.linspace(0.350, 0.630, 6); DXE = 0.0165; RL = 0.0017
    for t in te:
        for sg in (-1, 1): blob(PD(t, sg * DXE, 0.0030), NRM(t, TH(t, sg * DXE)), 0.0040, 0.0013, 4)
    def strand(ta, da, tb, db, h):
        return [PD(ta + (tb - ta) * s_, da + (db - da) * s_, 0.0036 + h * math.sin(math.pi * s_)) for s_ in np.linspace(0, 1, 9)]
    for i in range(len(te) - 1):
        tube(strand(te[i + 1], -DXE, te[i], DXE, 0.0016), RL, 3); tube(strand(te[i + 1], DXE, te[i], -DXE, 0.0046), RL, 3)
    tube(strand(te[-1], -DXE, te[-1], DXE, 0.0012), RL, 3)
    tk = te[0] - 0.030; K = PD(tk, 0.0005, 0.0062)                     # узел и бант
    for sg in (-1, 1): tube(strand(te[0], sg * DXE, tk, sg * 0.002, 0.0026), RL, 3)
    blob(K, NRM(tk, math.pi / 2), 0.0046, 0.0034, 3, 10, 6)
    for sg in (-1, 1):
        lp = []
        for ph in np.linspace(0, 2 * math.pi, 18)[:-1]:
            x_ = 0.027 * math.sin(ph / 2); w_ = 0.0075 * math.sin(ph)
            lp.append(PD(tk + (w_ + 0.55 * x_) / Lf, sg * (0.002 + 0.80 * x_), 0.0050))
        tube(lp, RL, 3, closed=True)
        tube([PD(tk + (0.004 + 0.036 * s_) / Lf, sg * (0.003 + 0.010 * s_ + 0.006 * s_ * s_), 0.0056 - 0.0012 * s_) for s_ in np.linspace(0, 1, 8)], RL, 3)
    return V, F, M
def boot_materials(bpy):
    def pm(name, rgb, rough, metal=0.0, spec=0.5):
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
        c = np.asarray(rgb, float) / 255; c = np.where(c < 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
        if "Specular IOR Level" in b.inputs: b.inputs["Specular IOR Level"].default_value = spec
        return m
    return [pm("shoe", (33, 30, 28), 0.46, 0.0, 0.6), pm("sole", (70, 68, 64), 0.85), pm("boot_tread", (26, 26, 26), 0.9), pm("boot_lace", (58, 54, 48), 0.95), pm("boot_eyelet", (150, 150, 155), 0.32, 1.0)]
def build_object(bpy, params, name="shoes"):
    """params: [(xh, xt, y1, y0), ...] по одному на ботинок"""
    V = []; F = []; M = []
    for prm in params:
        v, f, m = make_boot(*prm); b = len(V); V += v; F += [[b + i for i in q] for q in f]; M += m
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    for mt in boot_materials(bpy): me.materials.append(mt)
    for p, m in zip(me.polygons, M): p.material_index = m; p.use_smooth = m != 2
    return me
