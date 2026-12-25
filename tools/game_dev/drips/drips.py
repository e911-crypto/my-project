"""Места, с которых в дождь капает вода, — по самой геометрии модели.
Нижняя кромка: ребро, от которого обе соседние грани уходят вверх (низ поручня, кромка навеса, порог, полка рамы). Берутся только кромки,
до которых доходит дождь: над ними (в ячейке 5 см и соседних) нет ничего выше чем на 0,45 м. Для каждой точки считается высота падения до
ближайшей поверхности той же модели; ниже ничего нет — капля летит до земли.
python drips.py <папка с .bin/.json> <куда.bin> [вид …] — на выходе один файл: заголовок JSON и точки float32 x,y,z,падение,расход."""
import json, os, struct, sys
import numpy as np

STEP = 0.03          # шаг точек вдоль кромки, м
CELL = 0.05          # ячейка карты «что сверху и что снизу», м
COVER = 0.45         # выше этого над кромкой — уже укрытие, м
LIMIT = 14000        # точек на машину


def sample(T):
    """Точки по поверхности с шагом не больше ячейки — для карты высот."""
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    e = np.maximum(np.linalg.norm(b - a, axis=1), np.maximum(np.linalg.norm(c - a, axis=1), np.linalg.norm(c - b, axis=1)))
    k = np.clip(np.ceil(e / (CELL * 0.8)).astype(int), 1, 160)
    out = []
    for n in np.unique(k):
        q = T[k == n]
        i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing='ij')
        w = i + j <= n
        u, v = (i[w] / n).astype('f4'), (j[w] / n).astype('f4')
        for s in range(0, len(q), max(1, 4000000 // len(u))):
            r = q[s:s + max(1, 4000000 // len(u))]
            out.append((r[:, None, 0] * (1 - u - v)[None, :, None] + r[:, None, 1] * u[None, :, None] + r[:, None, 2] * v[None, :, None]).reshape(-1, 3))
    return np.concatenate(out)


def cells(P, o, nx):
    i = np.floor((P[:, [0, 2]] - o) / CELL).astype(np.int64)
    return i[:, 0] * nx + i[:, 1]


def edges(T):
    """Нижние кромки: начало, конец."""
    V = np.round(T.reshape(-1, 3) / 0.001).astype(np.int64)
    key = (V[:, 0] + 10 ** 6) * (1 << 42) + (V[:, 1] + 10 ** 6) * (1 << 21) + (V[:, 2] + 10 ** 6)
    _, first, ids = np.unique(key, return_index=True, return_inverse=True)
    P = T.reshape(-1, 3)[first]
    F = ids.reshape(-1, 3)
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    A = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    opp = np.concatenate([F[:, 2], F[:, 0], F[:, 1]])
    lo, hi = A.min(1), A.max(1)
    ek = lo * (len(P) + 1) + hi
    o = np.argsort(ek, kind='stable')
    ek, lo, hi, opp = ek[o], lo[o], hi[o], opp[o]
    s = np.flatnonzero(np.r_[True, ek[1:] != ek[:-1]])
    p, q = P[lo], P[hi]
    d = q - p
    ln = np.linalg.norm(d, axis=1) + 1e-9
    # высота противоположной вершины над прямой ребра в её ближайшей точке
    r = P[opp] - p
    t = np.clip((r * d).sum(1) / ln ** 2, 0, 1)
    f = r - d * t[:, None]
    up = f[:, 1] / (np.linalg.norm(f, axis=1) + 1e-9)
    umin, umax = np.minimum.reduceat(up, s), np.maximum.reduceat(up, s)
    ok = (umin > -0.02) & (umax > 0.12) & (np.abs(d[s, 1]) / ln[s] < 0.60) & (ln[s] > 0.004)
    return p[s][ok], q[s][ok]


def points(T, rng, grid=STEP):
    a, b = edges(T)
    if len(a) == 0:
        return np.zeros((0, 3), 'f4')
    ln = np.linalg.norm(b - a, axis=1)
    n = np.floor(ln / grid + rng.random(len(ln))).astype(int)
    i = np.repeat(np.arange(len(n)), n)
    u = rng.random(len(i))
    P = a[i] + (b[i] - a[i]) * u[:, None]
    g = np.floor(P / grid).astype(np.int64)      # в одной ячейке остаётся самая нижняя точка
    k = (g[:, 0] + 10 ** 5) * (1 << 40) + (g[:, 1] + 10 ** 5) * (1 << 20) + (g[:, 2] + 10 ** 5)
    o = np.lexsort((P[:, 1], k))
    return P[o[np.r_[True, k[o][1:] != k[o][:-1]]]]


def solve(T, own, rng, ground=0.0, limit=LIMIT):
    """T — треугольники в общих осях, own — номер подвижного узла треугольника. Возвращает точки и их узлы."""
    S = sample(T)
    o = S[:, [0, 2]].min(0) - 4 * CELL
    nx = int((S[:, 2].max() - o[1]) / CELL) + 8
    ck = cells(S, o, nx)
    nn = int(ck.max()) + 8 * nx
    top = np.full(nn, -1e9, 'f4')
    np.maximum.at(top, ck, S[:, 1])
    ys = np.round((S[:, 1] + 1000.0) / 0.01).astype(np.int64)
    col = np.unique(ck * 400000 + ys)
    P, G = [], []
    for g in np.unique(own):
        p = points(T[own == g], rng)
        P.append(p)
        G.append(np.full(len(p), g))
    P, G = np.concatenate(P), np.concatenate(G)
    c = cells(P, o, nx)
    free = np.zeros(len(P), bool)
    for dx in (-2, -1, 0, 1, 2):
        for dz in (-2, -1, 0, 1, 2):
            free |= top[c + dx * nx + dz] <= P[:, 1] + COVER
    P, G, c = P[free], G[free], c[free]
    k = c * 400000 + np.round((P[:, 1] - 0.03 + 1000.0) / 0.01).astype(np.int64)
    i = np.searchsorted(col, k) - 1
    hit = (i >= 0) & (col[np.maximum(i, 0)] // 400000 == c)
    yb = np.where(hit, (col[np.maximum(i, 0)] % 400000) * 0.01 - 1000.0, -1e9)
    fall = np.where(hit, P[:, 1] - yb, -1.0)
    keep = (P[:, 1] > ground + 0.12) & ((fall < 0) | (fall > 0.06))
    P, G, fall = P[keep], G[keep], fall[keep]
    # расход: чем ниже точка своей кромки против соседей, тем больше к ней стекает
    q = np.floor(P / 0.30).astype(np.int64)
    kk = (q[:, 0] + 10 ** 5) * (1 << 40) + (q[:, 1] + 10 ** 5) * (1 << 20) + (q[:, 2] + 10 ** 5)
    _, inv = np.unique(kk, return_inverse=True)
    m = np.full(inv.max() + 1, 1e9)
    np.minimum.at(m, inv, P[:, 1])
    low = np.exp(-(P[:, 1] - m[inv]) / 0.02)
    flow = np.clip(rng.random(len(P)) ** 3 * (0.25 + 0.75 * low), 0.01, 1.0)
    if len(P) > limit:
        w = np.argsort(-(flow + rng.random(len(P)) * 0.4))[:limit]
        P, G, fall, flow = P[w], G[w], fall[w], flow[w]
    return P, G, fall, flow


def main():
    d, out = sys.argv[1], sys.argv[2]
    names = sys.argv[3:] or sorted(f[:-5] for f in os.listdir(d) if f.endswith('.json') and os.path.exists(d + '/' + f[:-5] + '.bin'))
    head, data, at = {}, [], 0
    for nm in names:
        j = json.load(open(d + '/' + nm + '.json', encoding='utf8'))
        T = np.fromfile(d + '/' + nm + '.bin', 'f4').reshape(-1, 3, 3)
        if len(T) == 0:
            continue
        own = np.zeros(len(T), int)
        for i, p in enumerate(j['parts']):
            own[p['from']:p['from'] + p['n']] = i
        ok = np.isfinite(T).all((1, 2)) & (np.abs(T).max((1, 2)) < 900)
        P, G, fall, flow = solve(T[ok], own[ok], np.random.default_rng(len(nm)), 0.0)
        rec = []
        for i, p in enumerate(j['parts']):
            s = G == i
            if not s.any():
                continue
            x = np.array(p['x'])
            B, t = x[:9].reshape(3, 3).T, x[9:]          # столбцы — оси узла
            L = (P[s] - t) @ np.linalg.inv(B).T
            data.append(np.column_stack([L, fall[s], flow[s]]).astype('f4'))
            rec.append([p['name'], at, int(s.sum())])
            at += int(s.sum())
        head[nm] = rec
        print(nm, 'граней', len(T), 'точек', len(P), 'до земли', int((fall < 0).sum()), {r[0] or 'корпус': r[2] for r in rec})
    h = json.dumps(head, ensure_ascii=False).encode('utf8')
    with open(out + '.tmp', 'wb') as f:
        f.write(struct.pack('<I', len(h)) + h + np.concatenate(data).tobytes())
    os.replace(out + '.tmp', out)
    print('всего точек', at, 'файл', os.path.getsize(out) // 1024, 'КБ')


if __name__ == '__main__':
    main()
