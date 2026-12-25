"""Птицы: грач, степной орёл, журавль, ласточка, голубь, скворец → assets/models/birds/<имя>.glb. Крылья расправлены, нос — в −z; машет шейдер bird.gdshader.
UV.y: 0 — тело, 0,5 — хвост, 1 — крыло (пропуск света у перьев — UV.x). Размеры — справочники-определители, форма перьев — ОЦЕНКА."""
import sys, math, numpy as np
sys.path.insert(0, __file__.rsplit('/', 1)[0]); import glbw
OUT = sys.argv[1]; rng = np.random.default_rng(5)
class M:
    def __init__(s): s.v = []; s.f = []; s.c = []; s.u = []; s.n = 0
    def add(s, v, f, c, u):
        v = np.asarray(v, float); s.v.append(v); s.f.append(np.asarray(f) + s.n); s.c.append(np.broadcast_to(np.asarray(c, float), (len(v), 3))); s.u.append(np.broadcast_to(np.asarray(u, float), (len(v), 2))); s.n += len(v)
    def grid(s, P, c, u, wrap=False):
        a, b = P.shape[:2]; q = np.arange(a * b).reshape(a, b); f = []
        for i in range(a - 1):
            for j in range(b if wrap else b - 1): k = (j + 1) % b; f += [(q[i, j], q[i + 1, j], q[i + 1, k]), (q[i, j], q[i + 1, k], q[i, k])]
        s.add(P.reshape(-1, 3), f, c.reshape(-1, 3) if isinstance(c, np.ndarray) and c.ndim == 3 else c, u)
def lerp(a, b, t): return a + (b - a) * t
def interp(tab, t): tab = np.array(tab, float); return np.array([np.interp(t, tab[:, 0], tab[:, k]) for k in range(1, tab.shape[1])]).T
def tube(m, prof, col, seg=18, n=34, uv=(0, 0)):
    """prof: (z, y центра, полуширина, полувысота)"""
    p = np.array(prof, float); t = np.linspace(0, 1, n); s = np.linspace(0, 1, len(p)); zz = np.interp(t, s, p[:, 0]); d = interp(np.c_[s, p[:, 1:]], t)
    for _ in range(2): d[1:-1] = (d[:-2] + 2 * d[1:-1] + d[2:]) / 4
    a = np.linspace(0, 2 * math.pi, seg, endpoint=False); P = np.stack([np.outer(d[:, 1], np.cos(a)), d[:, 0:1] + np.outer(d[:, 2], np.sin(a)), np.repeat(zz[:, None], seg, 1)], -1)
    c = np.array([[col(z, math.sin(x)) for x in a] for z in zz]); m.grid(P, c, uv, True)
def feather(m, root, ang, L, w, side, y, colf, kind, finger=0.0, bend=0.0, tip=0.10, n=9, cup=0.10):
    """перо: корень (x, z), угол от «назад» к «наружу», длина, ширина; colf(t, q) — цвет"""
    t = np.r_[np.linspace(0, 1 - tip, n - 4), 1 - tip * np.array([0.62, 0.32, 0.10, 0.0])]; ww = w * np.minimum(1.0, 0.45 + 1.5 * t) * (1 - finger * np.clip((t - 0.48) / 0.12, 0, 1)); q = np.clip((t - (1 - tip)) / tip, 0, 1); ww *= np.sqrt(np.clip(1 - q ** 2.2, 0, 1)) * 0.97 + 0.03
    dx, dz = math.sin(ang), math.cos(ang); P = []; C = []
    for ti, wi in zip(t, ww):
        r = []
        for k, off in enumerate((-0.5, -0.12, 0.0, 0.5)):      # опахало впереди стержня уже
            o = off * wi; a = ti * L; x = root[0] + dx * a + dz * o * -1; z = root[1] + dz * a + dx * o; r.append((side * x, y + bend * ti ** 2 * L - cup * abs(off) * wi, z)); C.append(colf(ti, off))
        P.append(r)
    m.grid(np.array(P), np.array(C).reshape(len(t), 4, 3), (0.75, kind))
def wing(m, S, side):
    b = S['span'] / 2 - S['xs']; x0 = S['xs']; z0 = S['zs']; c0 = S['chord']; yw = S['yw']; wr, hd = 0.44, 0.60
    lead = lambda u: z0 - np.interp(u, [-0.15, 0.0, 0.2, wr, hd, 1], [0.02, 0.0, 0.05, 0.115, 0.085, 0.0]) * b      # передний край: сгиб кисти вынесен вперёд
    U = np.r_[np.linspace(-0.12, hd, 17), hd + 0.02]; a = np.linspace(0, 2 * math.pi, 16, endpoint=False); P = []; C = []
    for i, u in enumerate(U):      # мясистая часть и кроющие перья
        cc = c0 * np.interp(u, [-0.12, 0.0, wr, hd], [0.62, 0.66, 0.50, 0.20]) * (1 if i < len(U) - 1 else 0.3); th = cc * np.interp(u, [0, wr, hd], [0.16, 0.10, 0.09]); r = []
        for an in a:
            s = 0.5 - 0.5 * math.cos(an); h = math.sin(an) * th * (0.25 + 1.0 * math.sqrt(max(s, 0)) * (1 - s) * 1.6); y = yw + h + th * 0.55 * math.sin(math.pi * s); r.append((side * (x0 + u * b), y, lead(u) + s * cc)); C.append(S['covert'](u, s, math.sin(an) > 0) * rng.uniform(0.9, 1.1))
        P.append(r)
    m.grid(np.array(P), np.array(C).reshape(len(U), 16, 3), (0.15, 1), True)
    n2 = S['n2']; n1 = 10
    for i in range(n2):
        t = i / (n2 - 1); u = lerp(-0.02, wr - 0.015, t); L = c0 * lerp(0.80, 0.84, t); jit = rng.uniform(0.97, 1.03); feather(m, (x0 + u * b, lead(u) + c0 * 0.22), lerp(-0.02, 0.10, t), L * jit, b * (wr + 0.02) / n2 * 1.75, side, yw + 0.0025 * b * (i % 2) - 0.0015 * b, S['sec'](t), 1, bend=-0.02, tip=0.16)
    # первостепенные: концы лежат на контуре конца крыла
    for j in range(n1):
        t = j / (n1 - 1); u = lerp(wr, hd, t ** 0.9); a = lerp(0.12, S.get('fan', 1.36), t ** 0.92); reach = (1 - hd) * b / math.sin(S.get('fan', 1.36)); prof = np.interp(t, [0, 0.35, 0.65, 0.85, 1], S['prim']); L = lerp(c0 * 0.84, reach, min(1, t * 1.25)) * prof
        feather(m, (x0 + u * b, lead(u) + c0 * lerp(0.20, 0.03, t)), a, L, b * 0.080 * S.get('pw', 1.0), side, yw + 0.0030 * b * j / n1, S['pri'](t), 1, finger=S['finger'] * float(np.clip((t - 0.35) / 0.25, 0, 1)), bend=S.get('tipup', 0.05) * t, tip=0.10 if S['finger'] > 0.1 else 0.22, n=11)
def tail(m, S):
    n = 12; z = S['tz']; L = S['tl']
    for i in range(n):
        q = (i - (n - 1) / 2) / ((n - 1) / 2); s = 1 if q > 0 else -1; k = abs(q); feather(m, (k * S['tw'] * 0.25, z), k * S['tfan'], L * S['tprof'](k), S['tw'] / n * 2.6, s, S['ty'] - 0.0012 * k * L * 4, S['tcol'](k), 0.5, bend=-0.02, tip=0.14)
def beak(m, z, y, L, r, col, hook=0.0):
    t = np.linspace(0, 1, 8); a = np.linspace(0, 2 * math.pi, 10, endpoint=False); P = np.array([[(r * (1 - q) ** 0.8 * math.cos(x) * 0.75, y - hook * q ** 3 * L + r * (1 - q) ** 0.8 * math.sin(x), z - L * q) for x in a] for q in t]); m.grid(P, np.array(col, float), (0, 0), True)
def ball(m, c, r, col):
    a = np.linspace(0, 2 * math.pi, 10, endpoint=False); h = np.linspace(-math.pi / 2, math.pi / 2, 7); m.grid(np.array([[(c[0] + r * math.cos(k) * math.cos(x), c[1] + r * math.sin(k), c[2] + r * math.cos(k) * math.sin(x)) for x in a] for k in h]), np.array(col, float), (0, 0), True)
def leg(m, a, b, r, col):
    a, b = np.array(a, float), np.array(b, float); an = np.linspace(0, 2 * math.pi, 6, endpoint=False); m.grid(np.array([[a + (b - a) * t + np.array([math.cos(x), math.sin(x), 0]) * r for x in an] for t in (0, 0.33, 0.66, 1)]), np.array(col, float), (0, 0), True)
C = lambda *c: np.array(c, float)
def flat(c, dark=None, edge=0.0):
    """цвет пера: стержень темнее, к концу — dark"""
    c = np.array(c, float); d = c if dark is None else np.array(dark, float)
    return lambda t, q: lerp(c, d, np.clip((t - 0.55) / 0.35, 0, 1)) * (0.75 if q == 0.0 else 1.0) * (1 + edge * (abs(q) == 0.5))
bk = C(0.012, 0.012, 0.015); K = {}
K['rook'] = dict(span=0.92, xs=0.045, zs=-0.075, chord=0.175, yw=0.022, n2=11, finger=0.42, prim=[1, 1.0, 1.02, 1.03, 0.93], covert=lambda u, s, up: bk * (1.25 if up else 1.0), sec=lambda t: flat(bk * 1.1, bk * 0.9, 0.3), pri=lambda t: flat(bk, bk * 0.8, 0.3),
    tz=0.115, tl=0.165, tw=0.10, tfan=0.30, ty=0.004, tprof=lambda k: 1 - 0.16 * k, tcol=lambda k: flat(bk, bk * 0.85, 0.3),
    body=[(-0.215, 0.012, 0.010, 0.010), (-0.205, 0.014, 0.022, 0.021), (-0.180, 0.016, 0.029, 0.029), (-0.150, 0.012, 0.030, 0.031), (-0.110, 0.004, 0.042, 0.043), (-0.05, -0.004, 0.055, 0.055), (0.02, -0.006, 0.055, 0.052), (0.08, 0.0, 0.040, 0.034), (0.13, 0.004, 0.024, 0.016), (0.17, 0.004, 0.012, 0.006)], bcol=lambda z, up: C(0.16, 0.15, 0.145) if z < -0.200 else bk * (1.2 if up > 0 else 1.0), beak=(-0.206, 0.012, 0.058, 0.0125, C(0.13, 0.125, 0.12), 0.06), eye=(0.022, 0.022, -0.190, 0.0045))
br = C(0.115, 0.072, 0.044); dk = C(0.034, 0.025, 0.019)
K['eagle'] = dict(span=2.05, xs=0.085, zs=-0.14, chord=0.41, yw=0.045, n2=16, finger=0.50, prim=[1, 1.02, 1.03, 1.02, 0.86], tipup=0.10, covert=lambda u, s, up: lerp(br, br * 1.5, s) if up else br * (1.7 if s > 0.75 else 0.95), sec=lambda t: flat(br * 0.75, dk, 0.2), pri=lambda t: flat(lerp(br * 0.9, C(0.12, 0.10, 0.08), 0.4), dk, 0.2),
    tz=0.235, tl=0.27, tw=0.21, tfan=0.52, ty=0.008, tprof=lambda k: 1 - 0.06 * k, tcol=lambda k: flat(br * 0.7, dk, 0.2),
    body=[(-0.37, 0.022, 0.014, 0.014), (-0.355, 0.024, 0.034, 0.033), (-0.31, 0.026, 0.045, 0.045), (-0.25, 0.018, 0.052, 0.054), (-0.17, 0.004, 0.082, 0.082), (-0.06, -0.012, 0.102, 0.100), (0.05, -0.012, 0.098, 0.090), (0.16, 0.0, 0.070, 0.058), (0.25, 0.008, 0.042, 0.030), (0.32, 0.008, 0.02, 0.01)], bcol=lambda z, up: br * (1.35 if z < -0.25 else 1.0) * (1.1 if up > 0 else 0.9), beak=(-0.355, 0.020, 0.058, 0.020, C(0.05, 0.045, 0.04), 0.35), eye=(0.033, 0.036, -0.335, 0.007))
gr = C(0.24, 0.25, 0.265); bl = C(0.02, 0.02, 0.022)
K['crane'] = dict(span=2.15, xs=0.085, zs=-0.13, chord=0.36, yw=0.045, n2=16, finger=0.38, prim=[1, 1.0, 1.02, 1.03, 0.92], covert=lambda u, s, up: gr * (0.95 if up else 1.1), sec=lambda t: flat(gr * 0.7, bl * 1.6), pri=lambda t: flat(bl * 1.4, bl),
    tz=0.25, tl=0.17, tw=0.16, tfan=0.25, ty=0.012, tprof=lambda k: 1 - 0.10 * k, tcol=lambda k: flat(gr * 0.8, bl * 2),
    body=[(-0.86, 0.030, 0.010, 0.010), (-0.84, 0.032, 0.026, 0.027), (-0.80, 0.032, 0.029, 0.030), (-0.76, 0.026, 0.021, 0.022), (-0.60, 0.012, 0.022, 0.023), (-0.42, 0.004, 0.028, 0.030), (-0.28, 0.0, 0.055, 0.058), (-0.12, -0.012, 0.098, 0.100), (0.04, -0.014, 0.098, 0.094), (0.18, 0.0, 0.066, 0.056), (0.28, 0.010, 0.03, 0.02)], bcol=lambda z, up: (bl * 1.3 if z < -0.80 or (z < -0.45 and up < 0.25) else (C(0.42, 0.42, 0.42) if z < -0.5 else gr)), beak=(-0.845, 0.028, 0.105, 0.012, C(0.20, 0.17, 0.10), 0.02), eye=(0.024, 0.040, -0.825, 0.005), legs=((0.035, -0.02, 0.18), (0.022, 0.012, 0.66), 0.0085))
nb = C(0.012, 0.018, 0.055); cr = C(0.50, 0.42, 0.34)
K['swallow'] = dict(span=0.335, xs=0.014, zs=-0.022, chord=0.050, yw=0.007, n2=8, finger=0.0, fan=1.30, prim=[0.92, 0.95, 1.0, 1.03, 1.08], pw=0.95, tipup=0.02, covert=lambda u, s, up: nb if up else cr * 0.8, sec=lambda t: flat(C(0.03, 0.03, 0.035), C(0.02, 0.02, 0.022)), pri=lambda t: flat(C(0.03, 0.03, 0.035), C(0.016, 0.016, 0.018)),
    tz=0.036, tl=0.055, tw=0.036, tfan=0.30, ty=0.002, tprof=lambda k: 0.80 + 1.15 * k ** 6, tcol=lambda k: flat(C(0.02, 0.022, 0.04), C(0.015, 0.016, 0.02)),
    body=[(-0.066, 0.004, 0.004, 0.004), (-0.062, 0.005, 0.008, 0.008), (-0.054, 0.005, 0.0105, 0.0105), (-0.044, 0.004, 0.0105, 0.011), (-0.028, 0.0, 0.0145, 0.0145), (-0.008, -0.001, 0.016, 0.0155), (0.014, 0.0, 0.0135, 0.012), (0.034, 0.001, 0.009, 0.006), (0.05, 0.002, 0.004, 0.002)], bcol=lambda z, up: nb if up > -0.1 else (C(0.20, 0.035, 0.012) if z < -0.050 else (nb if z < -0.040 else cr)), beak=(-0.062, 0.0035, 0.007, 0.0032, C(0.015, 0.015, 0.015), 0.1), eye=(0.0082, 0.007, -0.058, 0.0016))
pg = C(0.20, 0.215, 0.245); wh = C(0.55, 0.55, 0.55)
K['pigeon'] = dict(span=0.67, xs=0.040, zs=-0.050, chord=0.130, yw=0.014, n2=10, finger=0.10, prim=[0.95, 0.98, 1.0, 1.04, 1.03], covert=lambda u, s, up: (pg if s < 0.8 else pg * 0.35) if up else wh * 0.8, sec=lambda t: flat(pg * 1.05, pg * 0.35), pri=lambda t: flat(pg * 0.9, pg * 0.35),
    tz=0.088, tl=0.115, tw=0.085, tfan=0.34, ty=0.003, tprof=lambda k: 1 - 0.05 * k, tcol=lambda k: flat(pg * 0.9, pg * 0.2),
    body=[(-0.158, 0.012, 0.006, 0.006), (-0.150, 0.013, 0.015, 0.0155), (-0.132, 0.014, 0.019, 0.020), (-0.110, 0.008, 0.021, 0.024), (-0.075, -0.002, 0.040, 0.042), (-0.025, -0.008, 0.052, 0.050), (0.03, -0.006, 0.046, 0.041), (0.08, 0.001, 0.028, 0.021), (0.115, 0.003, 0.012, 0.007)], bcol=lambda z, up: C(0.09, 0.10, 0.125) if z < -0.115 else (C(0.05, 0.13, 0.10) if z < -0.080 else (wh * 0.9 if (0.03 < z < 0.085 and up > 0) else pg)), beak=(-0.150, 0.011, 0.020, 0.0055, C(0.05, 0.05, 0.05), 0.15), eye=(0.0155, 0.018, -0.140, 0.003))
st = C(0.022, 0.020, 0.024)
K['starling'] = dict(span=0.385, xs=0.022, zs=-0.030, chord=0.072, yw=0.008, n2=9, finger=0.0, prim=[0.92, 0.95, 1.0, 1.06, 1.05], tipup=0.02, covert=lambda u, s, up: st * (1.3 if up else 1.6), sec=lambda t: flat(C(0.06, 0.05, 0.042), C(0.03, 0.026, 0.024), 0.5), pri=lambda t: flat(C(0.06, 0.05, 0.042), C(0.028, 0.025, 0.024), 0.5),
    tz=0.052, tl=0.062, tw=0.046, tfan=0.26, ty=0.002, tprof=lambda k: 0.93 + 0.07 * k, tcol=lambda k: flat(C(0.05, 0.042, 0.038), C(0.026, 0.024, 0.022), 0.4),
    body=[(-0.098, 0.006, 0.004, 0.004), (-0.092, 0.007, 0.010, 0.010), (-0.080, 0.007, 0.0135, 0.014), (-0.064, 0.004, 0.015, 0.016), (-0.042, 0.0, 0.024, 0.025), (-0.012, -0.003, 0.028, 0.028), (0.02, -0.002, 0.025, 0.022), (0.05, 0.001, 0.015, 0.011), (0.07, 0.002, 0.006, 0.004)], bcol=lambda z, up: st * rng.choice([1.0, 1.0, 1.0, 3.5]), beak=(-0.093, 0.0055, 0.026, 0.0042, C(0.16, 0.11, 0.02), 0.03), eye=(0.0105, 0.009, -0.085, 0.002))
def normals(v, f):
    n = np.zeros_like(v); a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; g = np.cross(b - a, c - a)
    for k in range(3): np.add.at(n, f[:, k], g)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
for name, S in K.items():
    m = M(); tube(m, S['body'], S['bcol']); beak(m, *S['beak'][:4], S['beak'][4], S['beak'][5]); e = S['eye']
    for s in (1, -1): ball(m, (s * e[0] * 0.93, e[1], e[2]), e[3], (0.004, 0.004, 0.004)); wing(m, S, s)
    tail(m, S)
    if 'legs' in S:
        a, b, r = S['legs']
        for s in (1, -1): leg(m, (s * a[0], a[1], a[2]), (s * b[0], b[1], b[2]), r, (0.03, 0.03, 0.03)); leg(m, (s * b[0], b[1], b[2]), (s * b[0] * 1.2, b[1] - 0.01, b[2] + 0.10), r * 0.5, (0.03, 0.03, 0.03))
    v = np.concatenate(m.v); f = np.concatenate(m.f); u = np.concatenate(m.u); c = np.concatenate(m.c); n = normals(v, f)
    f = f[:, ::-1]; n = -n      # лицевая сторона — наружу
    b = (np.abs(v[:, 0]) < 0.03 * S['span']) & (u[:, 1] == 0) & (v[:, 1] > S['body'][5][1] + S['body'][5][3] * 0.5); s = 1 if n[b, 1].mean() > 0 else -1
    if s < 0: f = f[:, ::-1]; n = -n
    col = np.c_[np.clip(c, 0, 1) ** 0.5 * 255, np.full(len(c), 255)].round().astype('u1')      # корень: у чёрных перьев хватает ступеней яркости
    glbw.write(f"{OUT}/{name}.glb", {name: [('bird', v, n, u, col, f)]}); print(name, len(v), 'вершин', len(f), 'треугольников; размах', round(np.ptp(v[:, 0]), 2), 'длина', round(np.ptp(v[:, 2]), 2))
