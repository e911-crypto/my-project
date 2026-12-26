"""Рабочие перчатки ХБ с латексным обливом: python3 glove.py <выход.npz>. Лежат ладонью вниз одна на другой. Форма — рука из капсул, сращённая воксельной сеткой."""
import bpy, sys, numpy as np
from mathutils import Vector, noise
def cap(P, r0, r1, n=26):      # капсула вдоль ломаной с переменным радиусом
    bm = []; P = np.array(P, float); t = np.linspace(0, 1, n); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s /= s[-1]
    for q in t: bm.append((np.array([np.interp(q, s, P[:, k]) for k in range(3)]), r0 + (r1 - r0) * q))
    return bm
def hand(seed, bend):
    rng = np.random.default_rng(seed); B = []; z = lambda y, k: .0 + k * max(0, y) ** 2 * 60 * bend
    for i, (x, y1, a, r) in enumerate([(-.031, .083, -.17, .0098), (-.0105, .094, -.04, .0104), (.0105, .088, .07, .0102), (.030, .068, .20, .0090)]):
        a += rng.normal(0, .05); L = np.linspace(0, 1, 6); y = .040 + (y1 - .0) * L; curl = rng.uniform(.5, 1.5) * bend
        P = np.stack([x + np.sin(a) * (y1) * L + .004 * np.sin(L * 3 + seed), .044 + y1 * np.cos(a) * L, .002 + .030 * curl * L ** 2 * (1 - .75 * L)], 1); B += cap(P, r * 1.08, r * .92)
    B += cap([(-.036, -.012, .000), (-.060, .020, .004), (-.071, .050, .010)], .0125, .0098)      # большой палец
    for x in np.linspace(-.031, .031, 7): B += cap([(x * .82, -.050, .001), (x * 1.0, .0, .002 + .003 * np.cos(x * 60)), (x, .046, .002)], .0118, .0120, 16)
    for x in np.linspace(-.030, .030, 9): B += cap([(x, -.052, 0), (x * 1.0, -.082, .0), (x * 1.10, -.112, .0)], .0085, .0080, 14)      # манжета
    bpy.ops.wm.read_factory_settings(use_empty=True); mb = bpy.data.metaballs.new("m"); mb.resolution = .028; mb.render_resolution = .028; mb.threshold = .25; o = bpy.data.objects.new("m", mb); bpy.context.scene.collection.objects.link(o)
    for c, r in B: e = mb.elements.new(); e.co = np.array(c) * 10; e.radius = r * 15.5; e.stiffness = 1.1
    bpy.context.view_layer.update(); d = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(d)); V = np.array([v.co[:] for v in me.vertices]) / 10; me.calc_loop_triangles(); F = np.array([t.vertices[:] for t in me.loop_triangles])
    return V, F
def finish(V, F, seed, base, warp):
    V = V.copy(); V[:, 2] = np.where(V[:, 2] < 0, V[:, 2] * .30, V[:, 2] * .52)      # ткань без руки опадает
    for f, a in ((38, .0030), (85, .0014), (190, .0006)): V[:, 2] += [a * noise.noise(Vector((p[0] * f + seed * 7, p[1] * f * .6, .3))) for p in V]
    cu = np.clip((-.058 - V[:, 1]) / .05, 0, 1); V[:, 2] += .0011 * cu * np.sin(V[:, 0] * 2 * np.pi / .0032) * (cu > 0)      # резинка манжеты в рубчик
    V[:, 2] -= V[:, 2].min(); V[:, 2] += warp(V[:, 0], V[:, 1]) + base
    N = np.zeros_like(V); g = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for k in range(3): np.add.at(N, F[:, k], g)
    return V, N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12), F
def split(V, N, F, f, U):      # граница облива проходит по изолинии: треугольник режется, а не относится целиком к одной стороне
    f = np.where(np.abs(f) < 1e-7, 1e-7, f); P = [np.concatenate([V, N, U, f[:, None]], 1)]; n = len(V); new = {}; out = []; add = []
    def mid(a, b):
        nonlocal n
        k = (min(a, b), max(a, b))
        if k not in new: t = f[a] / (f[a] - f[b]); q = P[0][a] * (1 - t) + P[0][b] * t; q[-1] = 0; add.append(q); new[k] = n; n += 1
        return new[k]
    for a, b, c in F:
        s = [f[a] > 0, f[b] > 0, f[c] > 0]
        if sum(s) in (0, 3): out.append((a, b, c)); continue
        q = [a, b, c]; k = s.index(True) if sum(s) == 1 else s.index(False); a, b, c = q[k], q[(k + 1) % 3], q[(k + 2) % 3]; x, y = mid(a, b), mid(a, c); out += [(a, x, y), (x, b, c), (x, c, y)]
    A = np.concatenate([P[0], np.array(add)]); return A[:, :3], A[:, 3:6], np.array(out), A[:, 9], A[:, 6:9]
R = {}
for i, (sd, b) in enumerate(((3, .8), (8, 1.1))):
    V, F = hand(sd, b)
    if i == 1: V[:, 2] = -V[:, 2] + .012; F = F[:, ::-1]      # верхняя — ладонью вверх
    zz = V[:, 2].copy(); w_ = np.array([.004 * noise.noise(Vector((p[0] * 45, p[1] * 45, sd))) for p in V]); lat = np.minimum(np.maximum((.0015 + w_ - zz) if i == 0 else (zz - .0105 - w_), V[:, 1] - .098 - 3 * w_), V[:, 1] + .047 - w_)      # облив: ладонь и кончики пальцев, >0 — внутри
    V, N, F = finish(V, F, sd, .0, lambda x, y: x * 0); a = (.12, -.42)[i]; c, s = np.cos(a), np.sin(a); M = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]); U = V.copy(); V, N = V @ M.T, N @ M.T; V[:, :2] += ((-.018, 0), (.030, -.012))[i]; V, N, F, lat, U = split(V, N, F, lat, U); R["U%d" % i] = U; R["L%d" % i] = lat; R["V%d" % i], R["N%d" % i], R["F%d" % i] = V, N, F; print(i, len(V), len(F), V.min(0).round(3), V.max(0).round(3))
# верхняя ложится на нижнюю: поднять по высоте нижней под каждой точкой, сгладить
from scipy.interpolate import griddata; from scipy.ndimage import gaussian_filter, maximum_filter
g = np.arange(-.16, .16, .002); H = np.zeros((160, 160)); V0 = R["V0"]; ix = np.clip(((V0[:, :2] + .16) / .002).astype(int), 0, 159); np.maximum.at(H, (ix[:, 0], ix[:, 1]), V0[:, 2]); H = gaussian_filter(maximum_filter(H, 5), 3.2)
V1 = R["V1"]; ix = np.clip(((V1[:, :2] + .16) / .002).astype(int), 0, 159); V1[:, 2] += H[ix[:, 0], ix[:, 1]] * .97 + .0006
np.savez(sys.argv[1], **R)
