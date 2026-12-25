# Общее для пушистых зверей: поле расстояний → шкурка, скелет, веса, волоски-записи, запись glb + *_fur.bin (их читают fur_strand.gdshader и scripts/world/fur_coat.gd). Всё в мм; x — влево, y — вверх, z — вперёд.
import numpy as np, json, struct, zlib
from skimage.measure import marching_cubes
from scipy.spatial import cKDTree
V = lambda *a: np.array(a, float); unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9); sst = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)); srgb = lambda *c: np.array(c, float) / 255
def rot(v, ax, a): return v * np.cos(a) + np.cross(ax, v) * np.sin(a) + ax * (v @ ax)[..., None] * (1 - np.cos(a))
def noise(p, f, seed):
    r = np.random.default_rng(seed); o = 0
    for _ in range(7): k = r.normal(0, f, p.shape[-1]); o = o + np.sin(p @ k + r.random() * 6.283)
    return o / 7 ** 0.5
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * 0.25
def dist(pr, p):
    if pr[0] == 'e':
        c, r = pr[1][:2]; q = p - c
        if len(pr[1]) > 2: a = pr[1][2]; ca, sa = np.cos(a), np.sin(a); q = np.stack([q[..., 0], q[..., 1] * ca + q[..., 2] * sa, -q[..., 1] * sa + q[..., 2] * ca], -1)      # поворот вокруг x: нос вниз — плюс
        k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / (r * r), axis=-1); return k0 * (k0 - 1) / np.maximum(k1, 1e-7)
    a, b, ra, rb = pr[1]; ab = b - a; t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1); return np.linalg.norm(p - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)
def sdf(p, prims):
    d = None
    for pr in prims: e = dist(pr, p); d = e if d is None else smin(d, e, pr[3])
    return d
def grad(f, p, h): return unit(np.stack([f(p + h * (np.arange(3) == i)) - f(p - h * (np.arange(3) == i)) for i in range(3)], -1))
def mesh(f, lo, hi, h):
    ax = [np.arange(lo[i], hi[i] + h, h) for i in range(3)]; g = np.stack(np.meshgrid(*ax, indexing='ij'), -1); D = np.stack([f(g[i]) for i in range(len(ax[0]))]); v, fa, _, _ = marching_cubes(D, 0.0, spacing=(h, h, h)); v = v + np.array(lo, float)
    for _ in range(2): n = grad(f, v, h * 0.2); v = v - n * f(v)[:, None]
    n = grad(f, v, h * 0.3); return v, n, orient(v, n, fa)
def orient(v, n, f): q = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return f if (q * n[f[:, 0]]).sum() > 0 else f[:, ::-1]
def grid(nu, nv): i, k = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing='ij'); a = (i * nv + k).reshape(-1); return np.concatenate([np.stack([a, a + 1, a + nv], 1), np.stack([a + 1, a + nv + 1, a + nv], 1)])
def tube(pts, rad, nr=8):
    pts = np.asarray(pts, float); T = unit(np.gradient(pts, axis=0)); a = unit(np.cross(T, V(0.13, 0.98, 0.21))); b = np.cross(T, a); h = np.linspace(0, 2 * np.pi, nr + 1); n = a[:, None] * np.cos(h)[None, :, None] + b[:, None] * np.sin(h)[None, :, None]; v = (pts[:, None] + n * np.asarray(rad, float)[:, None, None]).reshape(-1, 3); n = n.reshape(-1, 3); return v, n, orient(v, n, grid(len(pts), nr + 1))
def sphere(c, r, nu=28, nv=41, pole=V(0, 1, 0), half=False):
    pole = unit(pole); a = unit(np.cross(pole, V(0.31, 0.2, 0.93))); b = np.cross(pole, a); T, H = np.meshgrid(np.linspace(0, np.pi / 2 if half else np.pi, nu), np.linspace(0, 2 * np.pi, nv), indexing='ij'); n = (pole * np.cos(T)[..., None] + (a * np.cos(H)[..., None] + b * np.sin(H)[..., None]) * np.sin(T)[..., None]).reshape(-1, 3); return c + n * r, n, orient(c + n * r, n, grid(nu, nv))
class Beast:
    def __init__(s, bones, spread, seed=77): s.bones = bones; s.bi = {b[0]: i for i, b in enumerate(bones)}; s.sp = spread; s.R = np.random.default_rng(seed); s.pr = {}; s.fur = []; s.meta = {}
    def rigid(s, n, b): j = np.zeros((n, 4), int); j[:, 0] = s.bi[b]; w = np.zeros((n, 4)); w[:, 0] = 1; return j, w
    def weights(s, p, prims):
        B = {}
        for pr in prims: e = dist(pr, p); B[pr[2]] = np.minimum(B[pr[2]], e) if pr[2] in B else e
        nm = list(B); D = np.stack([B[b] for b in nm], -1); D = np.exp(-(D - D.min(-1, keepdims=True)) / np.array([s.sp.get(b, s.sp['*']) for b in nm])); i = np.argsort(-D, -1)[:, :4]; w = np.take_along_axis(D, i, -1); w = np.where(w < 0.02, 0, w); w /= w.sum(-1, keepdims=True); i = np.array([s.bi[b] for b in nm])[i]; g = 4 - w.shape[-1]; return np.pad(i, ((0, 0), (0, g))), np.pad(w, ((0, 0), (0, g)))
    def add(s, m, v, n, col, f, jw, uv=None, tan=None):
        col = np.asarray(col, float); col = np.broadcast_to(col, (len(v), 3)) if col.ndim == 1 else col; col = np.c_[col, np.ones(len(v))] if col.shape[1] == 3 else col; e = s.pr.setdefault(m, [[], [], [], [], [], [], [], [], 0])
        for i, x in enumerate((v, n, col, np.asarray(f) + e[8], jw[0], jw[1], np.zeros((len(v), 2)) if uv is None else uv, np.zeros((len(v), 4)) if tan is None else tan)): e[i].append(x)
        e[8] += len(v)
    def scatter(s, v, n, f, dens, N):
        a, b, c = (v[f[:, i]] for i in range(3)); ar = np.linalg.norm(np.cross(b - a, c - a), axis=1) * 0.5 * dens[f].mean(1); i = s.R.choice(len(f), N, p=ar / ar.sum()); r1 = np.sqrt(s.R.random(N)); r2 = s.R.random(N); bc = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1); return (v[f[i]] * bc[..., None]).sum(1), unit((n[f[i]] * bc[..., None]).sum(1))
    def strands(s, p, n, d, L, e0, e1, hw, colf, jw, bend=None): N = len(p); fl = lambda x: np.broadcast_to(np.asarray(x, float), (N,)); s.fur.append((p, n, d, fl(L), fl(e0), fl(e1), fl(hw), np.zeros_like(p) if bend is None else bend, [np.clip(colf(t), 0, 1) for t in (0.0, 0.40, 0.70, 1.0)], jw[0], jw[1]))
    def clump(s, p, n, d, L, every, k0, sd):
        N = len(p); tip = p + (n * 0.35 + d * 0.9) * L[:, None]; c = s.R.choice(N, max(N // every, 1), replace=False); _, k = cKDTree(p[c]).query(p); own = c[k]; return (tip[own] - tip) / np.maximum(L, 1e-3)[:, None] * np.clip(s.R.normal(k0, sd, N), 0, 1)[:, None]
    def whiskers(s, p, d, L, hw, col, jw, bend, seg=9):      # усы — лента с касательной, seg звеньев
        N = len(p); n = unit(np.cross(d, V(0, 1, 0))); pts = [p]; T = []
        for k in range(seg): dr = unit(d + bend * ((k + 0.5) / seg)); pts.append(pts[-1] + dr * (L / seg)[:, None]); T.append(dr)
        T = [T[0]] + [unit(T[k] + T[k + 1]) for k in range(seg - 1)] + [T[-1]]; M = 2 * seg + 1; v = np.zeros((N, M, 3)); tt = np.zeros((N, M, 4)); uv = np.zeros((N, M, 2))
        for i in range(M): k = i // 2 if i < 2 * seg else seg; v[:, i] = pts[k]; tt[:, i, :3] = T[k]; tt[:, i, 3] = 1 if i % 2 == 0 else -1; uv[:, i, 0] = k / seg; uv[:, i, 1] = hw
        F = [q for k in range(seg - 1) for q in ((2 * k, 2 * k + 1, 2 * k + 2), (2 * k + 1, 2 * k + 3, 2 * k + 2))] + [(2 * seg - 2, 2 * seg - 1, 2 * seg)]; f = (np.arange(N)[:, None, None] * M + np.array(F)[None]).reshape(-1, 3); rp = lambda a: np.repeat(a, M, 0); s.add('whisker', v.reshape(-1, 3), rp(n), rp(col), f, (rp(jw[0]), rp(jw[1])), uv.reshape(-1, 2), tt.reshape(-1, 4))
    def save(s, out, sc=1.0, two=('whisker', 'ear', 'lid')):
        J = {'asset': {'version': '2.0', 'generator': 'fur'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [], 'meshes': [], 'materials': [], 'accessors': [], 'bufferViews': [], 'buffers': [{}], 'skins': []}; B = bytearray(); q = 1e-3 * sc
        def acc(a, typ, tgt=None, norm=False, mm=False):
            while len(B) % 4: B.append(0)
            w = {'buffer': 0, 'byteOffset': len(B), 'byteLength': a.nbytes}; w.update({'target': tgt} if tgt else {}); J['bufferViews'].append(w); B.extend(a.tobytes()); x = {'bufferView': len(J['bufferViews']) - 1, 'componentType': {'f4': 5126, 'u4': 5125, 'u1': 5121}[a.dtype.str[1:]], 'count': a.size if typ == 'SCALAR' else len(a), 'type': typ}; x.update({'normalized': True} if norm else {}); x.update({'min': a.min(0).tolist(), 'max': a.max(0).tolist()} if mm else {}); J['accessors'].append(x); return len(J['accessors']) - 1
        J['nodes'].append({'name': 'beast', 'children': [1]})
        for nm, par, x in s.bones: y = x - (s.bones[s.bi[par]][2] if par else 0); J['nodes'].append({'name': nm, 'translation': [round(float(t) * q, 7) for t in y]}); ch = [1 + k for k, b in enumerate(s.bones) if b[1] == nm]; J['nodes'][-1].update({'children': ch} if ch else {})
        ib = np.tile(np.eye(4), (len(s.bones), 1, 1)); ib[:, 3, :3] = [-b[2] * q for b in s.bones]; J['skins'].append({'joints': [1 + i for i in range(len(s.bones))], 'skeleton': 1, 'inverseBindMatrices': acc(ib.astype('<f4').reshape(-1, 16), 'MAT4')}); st = {}
        for m, e in s.pr.items():
            v, n, c, f, jj, ww, uv, tn = (np.concatenate(e[i]) for i in range(8)); J['materials'].append({'name': m, 'doubleSided': m in two, 'pbrMetallicRoughness': {}}); w8 = np.round(ww * 255).astype(int); w8[:, 0] += 255 - w8.sum(1)
            at = {'POSITION': acc((v * q).astype('<f4'), 'VEC3', 34962, mm=True), 'NORMAL': acc(unit(n).astype('<f4'), 'VEC3', 34962), 'COLOR_0': acc(np.round(np.clip(c, 0, 1) * 255).astype('u1'), 'VEC4', 34962, True), 'TEXCOORD_0': acc(uv.astype('<f4'), 'VEC2', 34962), 'JOINTS_0': acc(jj.astype('u1'), 'VEC4', 34962), 'WEIGHTS_0': acc(w8.astype('u1'), 'VEC4', 34962, True)}
            if m == 'whisker': at['TANGENT'] = acc(tn.astype('<f4'), 'VEC4', 34962)
            J['meshes'].append({'name': m, 'primitives': [{'attributes': at, 'indices': acc(f.reshape(-1).astype('<u4'), 'SCALAR', 34963), 'material': len(J['materials']) - 1}]}); J['nodes'].append({'name': 'm_' + m, 'mesh': len(J['meshes']) - 1, 'skin': 0}); J['nodes'][0]['children'].append(len(J['nodes']) - 1); st[m] = (len(v), len(f))
        while len(B) % 4: B.append(0)
        J['buffers'][0]['byteLength'] = len(B); js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); open(out, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(B)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(B), 0x004E4942) + bytes(B)); s.meta['bones'] = {b[0]: [round(float(x) * sc, 3) for x in b[2]] for b in s.bones}; json.dump(s.meta, open(out.replace('.glb', '.json'), 'w'))
        cat = lambda i: np.concatenate([np.asarray(f[i], float) for f in s.fur]); N = len(cat(3)); o = s.R.permutation(N); p, n, d, L, e0, e1, hw, bd = (cat(i)[o] for i in range(8)); ck = [np.concatenate([np.asarray(f[8][t], float) for f in s.fur])[o] for t in range(4)]; jj = cat(9)[o].astype('u1'); ww = np.round(cat(10)[o] * 255).astype(int); ww[:, 0] += 255 - ww.sum(1)
        A = np.zeros((N, 5, 4), '<f2'); A[:, 0, :3] = p * sc; A[:, 0, 3] = L * sc; A[:, 1, :3] = n; A[:, 1, 3] = hw * sc; A[:, 2, :3] = d; A[:, 2, 3] = e0; A[:, 3, :3] = bd; A[:, 3, 3] = e1; A[:, 4, 0] = s.R.random(N); C = np.zeros((N, 6, 4), 'u1')
        for t in range(4): C[:, t, :3] = np.round(ck[t] * 255); C[:, t, 3] = 255
        C[:, 4] = jj; C[:, 5] = ww.astype('u1'); TW = 3840
        def tex(X): k = X.shape[1]; h = -(-N * k // TW); Y = np.zeros((h * TW, 4), X.dtype); Y[:N * k] = X.reshape(-1, 4); return Y.tobytes(), h
        (a, ha), (b, hb) = tex(A), tex(C); z = zlib.compress(a + b, 9); open(out.replace('.glb', '_fur.bin'), 'wb').write(struct.pack('<5I', N, TW, ha, hb, len(a) + len(b)) + z); print(out.split('/')[-1], 'волосков', N, 'шерсть', round(len(z) / 1e6, 2), 'МБ, модель', round(len(B) / 1e6, 2), 'МБ', st)
