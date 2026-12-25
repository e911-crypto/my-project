"""Раскладка островков карты света: место ищется по занятости, мелочь ложится в проёмы больших стен. pack(tri, RES, k) → [(x, y)] или None."""
import numpy as np, cv2
PAD = 2; C = 2
def stamps(tri, k):
    """tri — треугольники островка в метрах (n,3,2), начало в (0,0). Маска занятых клеток вместе с полем."""
    q = tri * k + 0.5 + PAD; w = int(np.ceil(q[..., 0].max())) + 1 + PAD; h = int(np.ceil(q[..., 1].max())) + 1 + PAD; cw, ch = -(-w // C), -(-h // C); m = np.zeros((ch * C, cw * C), 'u1')
    for t in q: cv2.fillConvexPoly(m, np.round((t - 0.5) * 16).astype('i4'), 1, shift=4)
    m = cv2.dilate(m, np.ones((2 * PAD + 1, 2 * PAD + 1), 'u1')); return m.reshape(ch, C, cw, C).max((1, 3)), cw, ch
def pack(tris, RES, k, order):
    N = RES // C; occ = np.zeros((N, N), 'u1'); pos = [None] * len(tris); area = 0; st = {}
    for i in order: st[i] = stamps(tris[i], k); area += int(st[i][0].sum())
    if area > 0.97 * N * N or max(s[1] for s in st.values()) > N or max(s[2] for s in st.values()) > N: return None
    I = None; low = {}
    for i in order:
        m, cw, ch = st[i]; key = (cw, ch); solid = m.mean() > 0.92 or cw * ch < 400
        if solid:                                                       # прямоугольник: по интегральной сумме
            I = cv2.integral(occ); s = I[ch:, cw:] - I[:-ch, cw:] - I[ch:, :-cw] + I[:-ch, :-cw]; f = s == 0
        else: f = cv2.filter2D(occ.astype('f4'), -1, m.astype('f4'), anchor=(0, 0), borderType=cv2.BORDER_CONSTANT)[:N - ch + 1, :N - cw + 1] < 0.5
        r = f.any(1)
        if not r.any(): return None
        y = int(r.argmax()); x = int(f[y].argmax()); occ[y:y + ch, x:x + cw] |= m; pos[i] = (x * C + PAD, y * C + PAD)
    return pos
def best(tris, RES, lo, tries=6):
    """Наибольшая плотность: от заведомо годной lo."""
    order = sorted(range(len(tris)), key=lambda i: -(np.prod(np.ptp(tris[i].reshape(-1, 2), axis=0) + 0.02))); p = None; hi = lo * 1.9
    while p is None: p = pack(tris, RES, lo, order); lo = lo if p is not None else lo * 0.93
    for _ in range(tries):
        m = (lo + hi) / 2; q = pack(tris, RES, m, order)
        if q is not None: lo, p = m, q
        else: hi = m
    return p, lo
