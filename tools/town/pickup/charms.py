"""Подвески на салонное зеркало: python3 charms.py <выход.glb>. Узлы tumar, beads, fob, pennant; начало координат — точка подвеса, вниз −y, лицом к водителю −z. Размеры — ОЦЕНКА."""
import sys, numpy as np
from mesh_lib import Kit, rot, dens, unit
K = Kit(); T = np.linspace(0, 1, 40); rng = np.random.default_rng(3)
def hang(y1, m="cord", r=.0011, w=.011, part=None):      # петля через ножку зеркала и узел
    for s in (1, -1): K.tube(m, np.stack([s * w * np.sin(np.pi * T * .5 + np.pi / 2) * (1 - T * .0), .046 - .066 * T, .004 * np.cos(np.pi * T)], 1), r, 8)
    a = np.linspace(-np.pi / 2, np.pi / 2, 20); K.tube(m, np.stack([w * np.sin(a), .046 + .010 * np.cos(a), -.004 * np.sin(a) * 0 + .004 + 0 * a], 1), r, 8)
    K.lathe(m, [(0, -.0045), (.0030, -.0035), (.0040, 0), (.0030, .0035), (0, .0045)], (0, -.0205, 0), (0, 1, 0), 20, 70.)
    if part: K.node(part)      # шнур качается, петля с узлом — нет
    for p in (0, np.pi): L = np.linspace(-.0205, y1, 90); K.tube(m, np.stack([.0009 * np.cos(L * 900 + p), L, .0009 * np.sin(L * 900 + p)], 1), .0010, 7)      # витой шнур
def ring(m, c, R, r, ax=2): a = np.linspace(0, 2 * np.pi, 41)[:-1]; P = np.zeros((40, 3)); P[:, (ax + 1) % 3] = R * np.cos(a); P[:, (ax + 2) % 3] = R * np.sin(a); K.tube(m, P + np.array(c), r, 9, True)
def tassel(c, L, m="tassel", r=.0042, n=34):      # кисть: колпачок, перевязка, нити
    c = np.array(c, float); K.lathe(m, [(0, .003), (r * .75, .002), (r, -.002), (r * .9, -.0055), (r * .65, -.007)], c, (0, 1, 0), 20); ring("silver", c + [0, -.0068, 0], r * .74, .0007, 1)
    for i in range(n): a = i * 2.39996; q = r * np.sqrt((i + .5) / n); t = np.linspace(0, 1, 9); w = rng.normal(0, .0009, 2); l = L * rng.uniform(.90, 1.); K.tube(m, np.stack([c[0] + q * np.cos(a) * (.6 + .75 * t) + w[0] * t ** 2, c[1] - .0065 - l * t, c[2] + q * np.sin(a) * (.6 + .75 * t) + w[1] * t ** 2], 1), .00046, 5)
# тумар: кожаный треугольник, серебряная кайма, камень, прошивка, три кисти
K.node("tumar"); hang(-.052, part="tumar_a"); K.node("tumar_b"); ring("silver", (0, -.0555, 0), .0045, .0008, 2); h, w = .050, .032; o = -.0605
def tri(k):      # треугольник со скруглёнными углами, k — отступ внутрь
    A = np.array([(0, 0), (-w, -h), (w, -h)], float); c = A.mean(0); q = []
    for i in range(3):
        a, b, d = A[i - 1], A[i], A[(i + 1) % 3]; u, v = unit(a - b), unit(d - b); bi = unit(u + v); sn = np.linalg.norm(np.cross(np.r_[u, 0], np.r_[bi, 0])); R = .0045; cc = b + bi * (R + k) / sn; s0 = np.array([-u[1], u[0]]); s1 = np.array([v[1], -v[0]]); s0 *= np.sign((b - cc) @ s0) or 1; s1 *= np.sign((b - cc) @ s1) or 1; a0, a1 = np.arctan2(s0[1], s0[0]), np.arctan2(s1[1], s1[0]); a1 = a0 + (a1 - a0 + np.pi) % (2 * np.pi) - np.pi; t = np.linspace(a0, a1, 9); q += list(cc + R * np.stack([np.cos(t), np.sin(t)], 1))
    q = np.array(q); ar = np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]); return q if ar > 0 else q[::-1]
for s in (1, -1): K.plate("leather", tri(0), .00425, (0, o, s * .00425), (s, 0, 0), ch=.0022, back=False)
for s in (1, -1):
    L = dens(tri(.0052), .0018); K.tube("silver", np.c_[L[:, 0], L[:, 1] + o, np.full(len(L), s * .0044)], .0007, 7, True); L = dens(tri(.0022), .0024)
    for i in range(0, len(L) - 1, 2): K.tube("stitch", np.c_[L[i:i + 2, 0], L[i:i + 2, 1] + o, np.full(2, s * .0040)], .00032, 5)
    K.lathe("silver", [(.0074, 0), (.0072, .0012), (.0060, .0018), (.0055, .0010)], (0, o - .031, s * .0042), (0, 0, s), 40); K.lathe("stone", [(.0056, .0006), (.0050, .0020), (.0034, .0032), (.0016, .0038), (0, .0040)], (0, o - .031, s * .0042), (0, 0, s), 36)
    for a in np.arange(12) * np.pi / 6: K.lathe("silver", [(.0011, 0), (.0009, .0007), (0, .0011)], (.0100 * np.cos(a), o - .031 + .0100 * np.sin(a), s * .0042), (0, 0, s), 10)
for i, x in enumerate((-.020, 0, .020)): K.node("tumar_b"); ring("silver", (x, o - h - .0012, 0), .0022, .0005, 2); K.node(f"tumar_t{i}"); tassel((x, o - h - .0055, 0), .026)
# чётки: 33 бусины, разделители, удлинённая бусина и кисть
K.node("beads"); a = np.linspace(0, 1, 400); c_ = (1 - np.cos(2 * np.pi * a)) / 2; X = np.stack([(.0190 + .0060 * c_) * np.sin(2 * np.pi * a), .040 - .172 * c_, .0025 * np.sin(4 * np.pi * a)], 1); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]; sg = lambda y: "beads" if y > 0 else "beads_" + "abcd"[min(3, int(-y / .033))]      # звенья: чётки гнутся, а не качаются палкой
cut = [0] + [i for i in range(1, 400) if sg(X[i, 1]) != sg(X[i - 1, 1])] + [399]
for i, j in zip(cut[:-1], cut[1:]): K.node(sg(X[(i + j) // 2, 1])); K.tube("cord", X[max(0, i - 1):j + 1], .0006, 6)
at = lambda s: np.array([np.interp(s, d, X[:, k]) for k in range(3)]); n = 37
for i in range(n):
    s = d[-1] * (i + .5) / n; p, q = at(s), unit(at(s + .001) - at(s - .001))
    if p[1] > .012: continue      # у ножки зеркала нитка голая
    K.node(sg(p[1]))
    r = .0049 * rng.uniform(.97, 1.03); m, k = ("silver", .55) if i in (9, 27) else ("wood", .93); t = np.linspace(0, np.pi, 13); K.lathe(m, [(max(.0007, r * np.sin(x)), -r * k * np.cos(x)) for x in t], p, q, 22)
b = X[200]; K.node("beads_e"); K.lathe("wood", [(.0010, .004), (.0034, .002), (.0044, -.004), (.0040, -.012), (.0028, -.018), (.0038, -.021), (.0010, -.0235)], b, (0, 1, 0), 24); K.node("beads_t0"); tassel(b + [0, -.0270, 0], .040, r=.0046, n=44)
# брелок: ремешок с клёпкой, кольцо, настоящий подшипник с шариками
K.node("fob"); hang(-.022, "strap"); K.node("fob_a")
for z in (.0014, -.0014): K.rbox("strap", (0, -.050, z), (.0135, .056, .0022), .0010, 3)
for s in (1, -1):
    K.lathe("steel", [(.0032, 0), (.0030, .0009), (.0018, .0015), (0, .0017)], (0, -.034, s * .0025), (0, 0, s), 24)
    for x in (-.0052, .0052):
        for y in np.arange(-.074, -.026, .0032): K.tube("stitch", np.array([(x, y, s * .00262), (x, y + .0019, s * .00262)]), .00028, 5)
K.node("fob_b"); ring("steel", (0, -.0850, 0), .0088, .0009, 0); c = np.array([0, -.1090, 0.]); W = .0050; z = (0, 0, 1)
K.lathe("steel", [(.0126, -W), (.0126, -.0022), (.0132, -.0012), (.0135, 0), (.0132, .0012), (.0126, .0022), (.0126, W), (.0129, W + .0003), (.0157, W + .0003), (.0160, W), (.0160, -W), (.0157, -W - .0003), (.0129, -W - .0003), (.0126, -W)], c, z, 64)
K.lathe("steel", [(.0055, -W), (.0055, W), (.0058, W + .0003), (.0082, W + .0003), (.0085, W), (.0085, .0022), (.0079, .0012), (.0077, 0), (.0079, -.0012), (.0085, -.0022), (.0085, -W), (.0082, -W - .0003), (.0058, -W - .0003), (.0055, -W)], c, z, 56)
for i in range(8): a = i * np.pi / 4 + .2; t = np.linspace(0, np.pi, 11); K.lathe("steel", [(.0028 * np.sin(x), -.0028 * np.cos(x)) for x in t], c + .0106 * np.array([np.cos(a), np.sin(a), 0]), z, 18)
a = np.linspace(0, 2 * np.pi, 161)[:-1]
for s in (1, -1): K.tube("gold", np.stack([c[0] + .0106 * np.cos(a), c[1] + .0106 * np.sin(a), s * (.0016 + .0014 * np.abs(np.cos(4 * (a - .2))) ** .5)], 1), .00055, 6, True)
# вымпел: перекладина, полотнище, бахрома, кисти
K.node("pennant_a"); w, h, k = .042, .078, .030
a = np.linspace(np.radians(-62), np.radians(242), 40); L_ = np.stack([.0102 * np.cos(a), .0205 + .0102 * np.sin(a), .0012 * np.cos(a)], 1); K.tube("gold", np.concatenate([[(w * .96, -.024, 0), (.012, .0035, 0)], L_, [(-.012, .0035, 0), (-w * .96, -.024, 0)]]), .0009, 8); K.lathe("gold", [(0, -.0035), (.0024, -.0026), (.0032, 0), (.0024, .0026), (0, .0035)], (0, .0100, 0), (0, 1, 0), 18, 70.)
for s in (1, -1): K.lathe("gold", [(0, .0045), (.0026, .0032), (.0034, 0), (.0026, -.0032), (.0016, -.0040)], (s * (w + .0065), -.0265, 0), (s, 0, 0), 24, 60.); K.node("pennant_t0" if s > 0 else "pennant_t1"); tassel((s * (w + .003), -.031, 0), .022, "gold", .0030, 22); K.node("pennant_a")
K.tube("wood", np.array([(-w - .004, -.0265, 0), (w + .004, -.0265, 0)]), .0024, 20); u = np.linspace(-1, 1, 41); v = np.linspace(0, 1, 40)
low = lambda x: -.0265 - h - k * (1 - np.abs(x) / w)
P = np.array([[(x * w, -.0245 + (low(x * w) + .0245) * q, .0022 * np.sin(x * 5 + q * 2) * q) for q in v] for x in u])
K.node("pennant_b")
for s in (1, -1): K.surf("blue", P + [0, 0, -s * .0008], out=np.array([0, -.07, s * 1.]))
E_ = np.array([(x, low(x), .0022 * np.sin(x / w * 5 + 2)) for x in np.linspace(-w, w, 81)]); K.tube("gold", E_, .0011, 7); K.tube("gold", P[0], .0008, 6); K.tube("gold", P[-1], .0008, 6)
for i in range(0, 81): p = E_[i]; t = np.linspace(0, 1, 5); K.tube("gold", np.stack([p[0] + rng.normal(0, .0005) * t, p[1] - .0105 * t * rng.uniform(.92, 1.05), p[2] + rng.normal(0, .0006) * t], 1), .00042, 5)
K.export(sys.argv[1])
