"""Нияра: математика позы (numpy). Кости — в координатах арматуры (объект арматуры в начале координат, мир = арматура).
FK: posed[b] = posed[parent] @ inv(rest[parent]) @ rest[b] @ basis[b]; задаём мировые повороты костей, базис считаем."""
import json, math, os, numpy as np

S = os.environ.get('S', '/tmp/claude-0/s/980377828174/scratchpad')      # рабочая папка (22.12.2026: из окружения)


def nrm(v):
    v = np.asarray(v, float); n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


def rot_axis(ax, ang):
    ax = nrm(ax); x, y, z = ax; c, s = math.cos(ang), math.sin(ang); C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
                     [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                     [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def rot_between(a, b):
    a, b = nrm(a), nrm(b); v = np.cross(a, b); s = np.linalg.norm(v); c = float(a @ b)
    if s < 1e-10:
        if c > 0: return np.eye(3)
        p = np.cross(a, [1, 0, 0]) if abs(a[0]) < 0.9 else np.cross(a, [0, 1, 0])
        return rot_axis(p, math.pi)
    return rot_axis(v, math.atan2(s, c))


def frame(a, b):
    """Ортонормированный базис: первый вектор вдоль a, второй — b без составляющей вдоль a."""
    a = nrm(a); b = nrm(np.asarray(b) - a * (a @ b)); return np.stack([a, b, np.cross(a, b)], 1)


def align2(a0, b0, a1, b1):
    """Поворот Q: Q a0 = a1 точно, Q b0 — как можно ближе к b1."""
    return frame(a1, b1) @ frame(a0, b0).T


def ang(a, b):
    return math.degrees(math.acos(max(-1.0, min(1.0, float(nrm(a) @ nrm(b))))))


def mat2quat(R):
    m = R; t = m[0, 0] + m[1, 1] + m[2, 2]
    if t > 0:
        s = math.sqrt(t + 1.0) * 2; w = 0.25 * s; x = (m[2, 1] - m[1, 2]) / s; y = (m[0, 2] - m[2, 0]) / s; z = (m[1, 0] - m[0, 1]) / s
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s = math.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2; w = (m[2, 1] - m[1, 2]) / s; x = 0.25 * s; y = (m[0, 1] + m[1, 0]) / s; z = (m[0, 2] + m[2, 0]) / s
    elif m[1, 1] > m[2, 2]:
        s = math.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2; w = (m[0, 2] - m[2, 0]) / s; x = (m[0, 1] + m[1, 0]) / s; y = 0.25 * s; z = (m[1, 2] + m[2, 1]) / s
    else:
        s = math.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2; w = (m[1, 0] - m[0, 1]) / s; x = (m[0, 2] + m[2, 0]) / s; y = (m[1, 2] + m[2, 1]) / s; z = 0.25 * s
    q = np.array([w, x, y, z]); return q / np.linalg.norm(q)


def twist_angle(D, axis):
    """Угол закрутки поворота D вокруг оси axis (разложение swing-twist)."""
    q = mat2quat(D); p = float(q[1:] @ nrm(axis))
    return 2 * math.atan2(p, q[0])


class Skel:
    def __init__(self, path=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rest.json')):
        J = json.load(open(path))
        self.rest = {n: np.array(v['M']) for n, v in J.items()}
        self.par = {n: v['par'] for n, v in J.items()}
        self.len = {n: v['len'] for n, v in J.items()}
        order, seen = [], set()

        def add(n):
            if n in seen: return
            if self.par[n]: add(self.par[n])
            seen.add(n); order.append(n)
        for n in J: add(n)
        self.order = order
        self.Rw = {}            # мировые повороты (3x3, включая покой)
        self.H = {}             # мировые головы
        self.root_head = self.rest['DEF-spine'][:3, 3].copy()

    def R0(self, n): return self.rest[n][:3, :3]

    def h0(self, n): return self.rest[n][:3, 3]

    def inherit(self, n):
        p = self.par[n]
        if p is None: return self.R0(n).copy()
        return self.Rw[p] @ self.R0(p).T @ self.R0(n)

    def head(self, n):
        p = self.par[n]
        if p is None: return self.root_head.copy()
        return self.Rw[p] @ (self.R0(p).T @ (self.h0(n) - self.h0(p))) + self.H[p]

    def tail(self, n): return self.H[n] + self.Rw[n][:, 1] * self.len[n]

    def solve(self, spec):
        """spec(n, skel) -> мировой поворот или None (наследовать). Порядок — от корня."""
        self.Rw, self.H = {}, {}
        for n in self.order:
            self.H[n] = self.head(n)
            R = spec(n, self)
            self.Rw[n] = R if R is not None else self.inherit(n)

    def basis(self):
        """Локальные кватернионы (w,x,y,z) и положение корня (в осях покоя корня)."""
        out = {}
        for n in self.order:
            p = self.par[n]
            if p is None:
                Rl = self.R0(n).T @ self.Rw[n]
                loc = self.R0(n).T @ (self.root_head - self.h0(n))
            else:
                Lr = self.R0(p).T @ self.R0(n)
                Rl = (self.Rw[p] @ Lr).T @ self.Rw[n]
                loc = np.zeros(3)
            out[n] = (mat2quat(Rl), loc)
        return out

    def mat(self, n):
        M = np.eye(4); M[:3, :3] = self.Rw[n]; M[:3, 3] = self.H[n]; return M

    def skin_mats(self):
        """Матрицы деформации (поза @ inv(покой)) — для собственного LBS."""
        return {n: self.mat(n) @ np.linalg.inv(self.rest[n]) for n in self.order}


def two_bone(S_, W_, L1, L2, pole):
    """Колено/локоть: точка E с |E-S|=L1, |W-E|=L2 в плоскости S, W, pole (по сторону pole)."""
    d = W_ - S_; D = np.linalg.norm(d); u = d / D
    D = min(D, (L1 + L2) * 0.9999)
    a = (L1 * L1 - L2 * L2 + D * D) / (2 * D); h = math.sqrt(max(L1 * L1 - a * a, 0.0))
    pv = np.asarray(pole, float) - S_; pv = nrm(pv - u * (pv @ u))
    return S_ + u * a + pv * h


def torus_sdf(P, C, N, R, r):
    """Знаковое расстояние до тора (обод руля): C — центр, N — ось, R — радиус осевой линии, r — радиус трубы."""
    Q = P - C; z = Q @ N; Qp = Q - np.outer(z, N); rho = np.linalg.norm(Qp, axis=1)
    return np.sqrt((rho - R) ** 2 + z ** 2) - r
