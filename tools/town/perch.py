"""Голубь, сидящий на проводе → assets/models/birds/pigeon_sit.glb. Начало координат — на верху провода под лапами, клюв в −z, метры.
UV.x — доля пера (просвет), UV.y — сколько вершина поворачивает вместе с головой (0…1). Длина 0,33 м — определители; поза и рисунок пера — ОЦЕНКА."""
import sys, math, numpy as np
sys.path.insert(0, __file__.rsplit('/', 1)[0]); import glbw
OUT = sys.argv[1]; rng = np.random.default_rng(11); V, F, Cc, U, N = [], [], [], [], [0]
C = lambda *c: np.array(c, float); st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def add(P, c, u, wrap=False, flip=False):
    a, b = P.shape[:2]; q = np.arange(a * b).reshape(a, b); f = []
    for i in range(a - 1):
        for j in range(b if wrap else b - 1): k = (j + 1) % b; f += [(q[i, j], q[i + 1, j], q[i + 1, k]), (q[i, j], q[i + 1, k], q[i, k])]
    f = np.array(f); f = f[:, ::-1] if flip else f; V.append(P.reshape(-1, 3)); F.append(f + N[0]); Cc.append(np.broadcast_to(c, P.shape).reshape(-1, 3)); U.append(np.broadcast_to(u, P.shape[:2] + (2,)).reshape(-1, 2)); N[0] += a * b
def smooth(T, n):
    T = np.array(T, float); s = np.linspace(0, 1, len(T)); t = np.linspace(0, 1, n); D = np.stack([np.interp(t, s, T[:, k]) for k in range(T.shape[1])], 1)
    for _ in range(max(2, n // 9)): D[1:-1] = (D[:-2] + 2 * D[1:-1] + D[2:]) / 4
    return D
pg, dk, wh = C(.185, .200, .235), C(.045, .050, .062), C(.40, .41, .43)
# тело: (z, y, полуширина, полутолщина) от надхвостья к клюву
D = smooth([(.074, .010, .013, .009), (.056, .029, .027, .020), (.034, .053, .042, .035), (.010, .084, .052, .048), (-.014, .120, .053, .050), (-.030, .152, .046, .044), (-.037, .180, .032, .032), (-.040, .202, .0225, .0235), (-.046, .222, .0190, .0205), (-.057, .234, .0170, .0175), (-.068, .234, .0110, .0125), (-.075, .231, .0045, .0055)], 64)
ax = np.gradient(D[:, :2], axis=0); ax /= np.linalg.norm(ax, axis=1, keepdims=True); nz, ny = -ax[:, 1], ax[:, 0]      # поперёк оси: к груди
a = np.linspace(0, 2 * math.pi, 40, endpoint=False); P = np.stack([D[:, 2:3] * np.cos(a), D[:, 1:2] + ny[:, None] * D[:, 3:4] * np.sin(a), D[:, 0:1] + nz[:, None] * D[:, 3:4] * np.sin(a)], -1); y = P[..., 1]
ir = st(.142, .165, y) * (1 - st(.196, .212, y)); sw = .5 + .5 * np.sin(a * 2 + y * 90)[...]; neck = C(.030, .085, .055) * (1 - sw[..., None]) + C(.095, .040, .085) * sw[..., None]
c = pg * (1 - .12 * np.sin(a)[None, :, None]); c = c + (dk * 1.6 - c) * st(.130, .170, y)[..., None]; c = c + (neck - c) * ir[..., None]; c = c + (wh - c) * (st(.035, .02, y) * (P[..., 2] > .02) * .6)[..., None]
fe = 1 + .10 * np.sin(np.arange(64)[:, None] * 2.1 + 3 * np.sin(a * 9)) * (y < .19); add(P, c * fe[..., None] * rng.uniform(.96, 1.04, y.shape)[..., None], np.stack([0 * y, st(.165, .200, y)], -1), True)
# клюв, восковица, глаза
t = np.linspace(0, 1, 9)[:, None]; b = np.linspace(0, 2 * math.pi, 12, endpoint=False); r = .0052 * (1 - t) ** .7 + .0003; P = np.stack([r * np.cos(b) * .8, .2315 - .004 * t ** 2 + r * np.sin(b), -.0725 - .0195 * t + 0 * b], -1); add(P, C(.030, .028, .030), (0, 1), True)
def ball(o, r, c, sc=(1, 1, 1)):
    h = np.linspace(-math.pi / 2, math.pi / 2, 9)[:, None]; b = np.linspace(0, 2 * math.pi, 14, endpoint=False); add(np.stack([o[0] + r * sc[0] * np.cos(h) * np.cos(b), o[1] + r * sc[1] * np.sin(h) + 0 * b, o[2] + r * sc[2] * np.cos(h) * np.sin(b)], -1), c, (0, 1), True)
for s in (1, -1): ball((s * .0030, .2370, -.0748), .0040, C(.52, .50, .48), (1, .7, 1.2)); ball((s * .0142, .2370, -.0600), .0040, C(.42, .13, .03)); ball((s * .0160, .2370, -.0604), .0027, C(.004, .004, .004))
# сложенные крылья: ось пера от плеча к концу над хвостом, поперёк — по боку тела
for s in (1, -1):
    A = smooth([(.034, .168, -.024), (.0465, .144, .000), (.0475, .112, .024), (.0410, .078, .047), (.0300, .043, .070), (.0190, .012, .091), (.0110, -.016, .109), (.0070, -.030, .119)], 56); u = np.linspace(0, 1, 56); w = np.interp(u, [0, .08, .22, .42, .62, .80, .93, 1], [.006, .022, .036, .038, .028, .017, .009, .002]); T = np.gradient(A, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    n = np.stack([np.interp(u, [0, .5, 1], [.84, .80, .62]), np.interp(u, [0, .5, 1], [.20, .30, .50]), np.interp(u, [0, .5, 1], [.22, .42, .55])], 1); n -= T * (n * T).sum(1, keepdims=True); n /= np.linalg.norm(n, axis=1, keepdims=True); q = np.cross(T, n)
    q *= np.sign(q[:, 1:2] + q[:, 2:3] * .3); m = np.linspace(-1, 1, 25)      # +1 — к спине
    for lay, sg in ((.0050, 1), (-.0010, -1)):
        k = lay * (1 - np.abs(m) ** 3); P = A[:, None] + q[:, None] * (m * w[:, None])[..., None] + n[:, None] * (k * np.minimum(1, w / .02)[:, None] - (m * w[:, None]) ** 2 / .105)[..., None]
        if sg > 0:      # ряды кроющих: уступы вдоль крыла и продольные маховые у конца
            sc = np.mod(u[:, None] * 9 + .22 * np.cos(m * 14), 1.) * (1 - st(.55, .66, u))[:, None]; pr = np.mod((m + 1) * 3.5 + u[:, None] * .6, 1.) * st(.55, .70, u)[:, None]; P = P + n[:, None] * (.0011 * (sc + pr))[..., None]
        e = 1 - .22 * ((np.mod(u[:, None] * 9 + .22 * np.cos(m * 14), 1.) > .86) * (u[:, None] < .6)); cw = pg * 1.22 * e[..., None] * rng.uniform(.96, 1.04, (56, 25))[..., None]
        br = sum(st(c0 - .034, c0 - .022, u[:, None] + .07 * m) * (1 - st(c0 + .012, c0 + .024, u[:, None] + .07 * m)) for c0 in (.46, .60)) * st(.75, .45, m); cw = cw + (dk * .35 - cw) * np.clip(br, 0, 1)[..., None]; cw = cw + (dk * .75 - cw) * st(.68, .80, u)[:, None, None]
        P = P * [s, 1, 1]; add(P, cw if sg > 0 else pg, (.35, 0))
# хвост: перья веером вниз и назад, конец тёмный
for i in range(12):
    q = (i - 5.5) / 5.5; L = .112 * (1 - .06 * abs(q)); t = np.linspace(0, 1, 14); w = .0095 * np.minimum(1, .5 + 1.6 * t) * np.sqrt(np.clip(1 - np.clip((t - .90) / .10, 0, 1) ** 2, 0, 1)) + .0004; o = np.array([-.5, -.12, 0, .5]) * 2; an = q * .16
    x = q * .013 + np.sin(an) * L * t; P = np.stack([x[:, None] + o * w[:, None], .026 - .80 * L * t[:, None] - .0016 * abs(q) - .0006 * np.abs(o) + 0 * o, .058 + .62 * L * t[:, None] - .0010 * (i % 2) - .002 * abs(q) + 0 * o], -1); cc = pg * .95 + (dk * .5 - pg * .95) * st(.70, .80, t)[:, None]; add(P, np.repeat(cc[:, None], 4, 1) * np.array([1, 1, .7, 1])[None, :, None], (.75, 0))
# ноги и пальцы вокруг провода
def tube(L, r, c, n=10):
    L = np.array(L, float); T = np.gradient(L, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); u = np.cross(T, [1, .1, .05]); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(T, u); b = np.linspace(0, 2 * math.pi, n, endpoint=False); r = np.broadcast_to(r, len(L))[:, None, None]; add(L[:, None] + r * (u[:, None] * np.cos(b)[None, :, None] + v[:, None] * np.sin(b)[None, :, None]), c, (0, 0), True)
leg = C(.30, .070, .055)
for s in (1, -1):
    tube(smooth([(s * .017, .060, .006), (s * .017, .032, .002), (s * .017, .001, .000)], 10), .0030, leg); W = .019      # радиус пучка СИП
    for x, a1 in ((-.007, 1.9), (0., 2.2), (.007, 1.9)): g = np.linspace(0, a1, 12); tube(np.stack([s * .017 + x * np.minimum(1, g * 1.6), -W + (W + .0024) * np.cos(g), -(W + .0024) * np.sin(g)], 1), np.linspace(.0027, .0012, 12), leg)
    g = np.linspace(0, 1.2, 9); tube(np.stack([s * .017 + 0 * g, -W + (W + .0022) * np.cos(g), (W + .0022) * np.sin(g)], 1), np.linspace(.0024, .0011, 9), leg)
v, f, u, c = np.concatenate(V), np.concatenate(F), np.concatenate(U), np.concatenate(Cc); n = np.zeros_like(v); g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
for k in range(3): np.add.at(n, f[:, k], g)
n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
o = 0      # каждая часть смотрит наружу от своей оси
for p in V:
    k = len(p); w = n[o:o + k]; q = p - p.mean(0)
    if (w * q).sum() < 0: n[o:o + k] *= -1; h = (f[:, 0] >= o) & (f[:, 0] < o + k); f[h] = f[h][:, ::-1]
    o += k
col = np.c_[np.clip(c, 0, 1) ** .5 * 255, np.full(len(c), 255)].round().astype('u1'); glbw.write(f"{OUT}/pigeon_sit.glb", {'pigeon_sit': [('bird', v, n, u, col, f)]}); print('голубь', len(v), 'вершин', len(f), 'треугольников', v.min(0).round(3), v.max(0).round(3))
