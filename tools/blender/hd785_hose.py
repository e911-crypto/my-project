"""Резиновые рукава (РВД, всасывающие, низкого давления) HD785-7 — форма по физике материала (указание заказчика 20.12.2026).

Рукав — упругий стержень (Эйлер — Бернулли) постоянной длины. Форма — равновесие под собственным весом с маслом:
  E = Σ EI/ds · (1 − t_i·t_(i+1))   — изгиб (t — касательные отрезков, ds — шаг);
    + Σ w·ds·g·z_i                    — вес рукава с маслом;
    + k_s Σ (|e_i| − ds)²            — нерастяжимость (штраф, деформация ≤ 1e-4);
    + k_o Σ max(0, c − φ(x_i))²       — соседние детали (φ — поле расстояний, c — зазор с радиусом рукава).
Концы заделаны в обжимную муфту строго по оси фитинга (касательные заданы двумя закреплёнными узлами на каждом конце);
хомуты и клипсы — закреплённые узлы (точка и при необходимости направление). Минимум — L-BFGS (scipy) с аналитическим градиентом.
Проверки: наименьший радиус изгиба ≥ минимального по стандарту, прямой участок у муфты ≥ 1,5 Ø, длина ±0,5 %, зазоры.

Строение (сечение): внутренний слой (NBR), армирование (оплётки / навивки стальной проволоки), наружный слой (CR/NBR).
Размеры по типу и размеру (SAE J517 / ISO 18752, каталоги изготовителей) — ОЦЕНКА по типичным значениям, таблица — docs/measure/hose_physics.md.
Жёсткость на изгиб EI = E_eff · π/64 (D⁴ − d⁴), E_eff по типу (оплётка 25…40 МПа, навивка 70 МПа, всасывающий 30, низкого давления 8) —
ОЦЕНКА по усилию изгиба рукавов из справочных данных изготовителей.
Единицы — метры (на входе и выходе).
"""
import math

import numpy as np

# тип: (E_eff Па, ρ_eff стенки кг/м³, толщина внутреннего слоя / наружного слоя мм)
TYPES = {
    "R1": (25e6, 2200.0, 1.6, 1.0),      # SAE 100R1AT / EN 853 1SN: 1 оплётка
    "R2": (40e6, 2600.0, 1.8, 1.2),      # SAE 100R2AT / EN 853 2SN: 2 оплётки
    "4SP": (60e6, 3100.0, 2.0, 1.5),     # EN 856 4SP: 4 навивки
    "4SH": (70e6, 3300.0, 2.2, 1.6),     # EN 856 4SH: 4 навивки
    "R12": (65e6, 3200.0, 2.0, 1.5),     # SAE 100R12: 4 навивки
    "R4": (30e6, 2000.0, 2.5, 1.8),      # SAE 100R4: всасывающий, проволочная спираль
    "R6": (8e6, 1400.0, 1.5, 1.2),       # SAE 100R6: низкого давления, текстильная оплётка
    "4SH-C": (70e6, 3300.0, 2.2, 1.6),   # компактный многоспиральный (ISO 18752, радиус изгиба ≈ ½ SAE) — рукава Komatsu ВД (ОЦЕНКА)
}
# размер (dash, 1/16"): ID, OD, минимальный радиус изгиба мм, рабочее давление МПа — типичные значения каталогов (ОЦЕНКА)
SIZES = {
    "R1": {4: (6.4, 13.4, 100, 22.5), 6: (9.5, 17.4, 127, 18.0), 8: (12.7, 20.6, 178, 16.0), 10: (15.9, 23.7, 200, 13.0),
           12: (19.1, 28.6, 240, 10.5), 16: (25.4, 36.6, 300, 8.8)},
    "R2": {4: (6.4, 15.0, 100, 40.0), 6: (9.5, 19.1, 127, 33.0), 8: (12.7, 22.2, 178, 27.5), 10: (15.9, 25.4, 200, 25.0),
           12: (19.1, 29.4, 240, 21.5), 16: (25.4, 37.6, 300, 16.5), 20: (31.8, 48.5, 420, 12.5), 24: (38.1, 55.3, 500, 9.0),
           32: (50.8, 68.7, 630, 8.0)},
    "4SP": {6: (9.5, 21.3, 150, 44.5), 8: (12.7, 24.7, 180, 41.5), 10: (15.9, 28.6, 200, 35.0), 12: (19.1, 32.3, 240, 35.0),
            16: (25.4, 39.6, 300, 28.0)},
    "4SH": {12: (19.1, 32.0, 280, 42.0), 16: (25.4, 38.5, 340, 38.0), 20: (31.8, 46.0, 460, 32.5), 24: (38.1, 53.0, 560, 29.0),
            32: (50.8, 66.5, 700, 25.0)},
    "R12": {6: (9.5, 20.0, 130, 28.0), 8: (12.7, 23.7, 180, 28.0), 10: (15.9, 27.0, 200, 28.0), 12: (19.1, 31.0, 240, 28.0),
            16: (25.4, 37.6, 300, 28.0), 20: (31.8, 45.6, 420, 21.0), 24: (38.1, 53.0, 500, 17.5), 32: (50.8, 67.0, 630, 17.5)},
    "4SH-C": {16: (25.4, 38.5, 170, 38.0), 20: (31.8, 46.0, 230, 32.5), 24: (38.1, 53.0, 280, 29.0), 32: (50.8, 66.5, 350, 25.0)},
    "R4": {16: (25.4, 37.0, 125, 2.1), 20: (31.8, 44.5, 150, 1.7), 24: (38.1, 51.0, 175, 1.4), 32: (50.8, 64.5, 225, 1.0),
           40: (63.5, 78.0, 275, 0.7), 48: (76.2, 92.0, 350, 0.6), 64: (101.6, 124.0, 500, 0.4)},   # −64: всасывание насоса рулевого (ОЦЕНКА)
    "R6": {4: (6.4, 12.7, 65, 2.8), 6: (9.5, 17.5, 75, 2.8), 8: (12.7, 20.6, 100, 2.4), 10: (15.9, 24.6, 125, 2.4),
           12: (19.1, 28.6, 150, 2.1)},
}
RHO_OIL = 870.0


class Spec:
    """Свойства рукава: размеры сечения (м), EI (Н·м²), вес на метр с маслом (Н/м), минимальный радиус изгиба (м)."""

    def __init__(self, kind, dash):
        E, rho, t_in, t_cov = TYPES[kind]
        ID, OD, mbr, wp = SIZES[kind][dash]
        self.kind, self.dash = kind, dash
        self.ID, self.OD = ID / 1000.0, OD / 1000.0
        self.t_in, self.t_cov = t_in / 1000.0, t_cov / 1000.0
        self.mbr = mbr / 1000.0
        self.wp = wp
        self.EI = E * math.pi / 64.0 * (self.OD ** 4 - self.ID ** 4)
        m_wall = rho * math.pi / 4.0 * (self.OD ** 2 - self.ID ** 2)
        self.m_per_m = m_wall + RHO_OIL * math.pi / 4.0 * self.ID ** 2
        self.w = self.m_per_m * 9.81

    def props(self):
        return {"hose_type": self.kind, "dash": self.dash, "ID_mm": round(self.ID * 1000, 1), "OD_mm": round(self.OD * 1000, 1),
                "min_bend_R_mm": round(self.mbr * 1000), "work_pressure_MPa": self.wp, "EI_Nm2": round(self.EI, 3),
                "kg_per_m_with_oil": round(self.m_per_m, 3)}


# ----------------------------------------------------------------- равновесие
def solve_grow(A, dA, B, dB, L, spec, steps=8, **kw):
    """«Подача рукава»: длина растёт от 1,03 хорды (с учётом прямых участков у муфт) до L, каждый шаг — от предыдущей формы.
    Так находится естественная форма без ложных петель, которые даёт начальная кривая при коротком пролёте."""
    A, B = np.asarray(A, float), np.asarray(B, float)
    st = kw.get("straight") or 1.5 * spec.OD
    chord = np.linalg.norm((B + np.asarray(dB) * st) - (A + np.asarray(dA) * st)) + 2 * st
    L0 = min(L, max(chord * 1.03, 2 * st + 0.05))
    X = None
    rep = None
    for Li in np.linspace(L0, L, steps):
        X, rep = solve(A, dA, B, dB, float(Li), spec, X_init=X, **kw)
    return X, rep


def solve(A, dA, B, dB, L, spec, clamps=(), sdf=None, clear=0.004, ds=0.012, g=(0.0, 0.0, -9.81), straight=None, iters=4000, X_init=None):
    """A, B — точки выхода рукава из муфт (м); dA, dB — единичные направления ВНУТРЬ рукава (от муфты);
    L — длина гибкой части между муфтами (м); clamps — [(s доля длины 0…1, точка, направление | None)];
    sdf — поле расстояний соседей φ(P (N,3)) → (N,) м (> 0 снаружи); straight — длина прямого участка у муфты (по умолчанию 1,5 Ø).
    Возвращает (точки (N+1, 3), отчёт)."""
    from scipy.optimize import minimize
    A, B = np.asarray(A, float), np.asarray(B, float)
    dA = np.asarray(dA, float) / np.linalg.norm(dA)
    dB = np.asarray(dB, float) / np.linalg.norm(dB)
    straight = 1.5 * spec.OD if straight is None else straight
    n = max(12, int(math.ceil(L / ds)))
    ds = L / n
    gvec = np.asarray(g, float)
    # начальное приближение: кривая Эрмита с длиной ≈ L (подбор длины касательных)
    def herm(k):
        t = np.linspace(0, 1, n + 1)[:, None]
        h00, h10, h01, h11 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
        return h00 * A + h10 * (k * dA) + h01 * B + h11 * (-k * dB)
    lo_k, hi_k = 0.0, 20.0 * L
    for _ in range(60):
        k = 0.5 * (lo_k + hi_k)
        P = herm(k)
        if np.sum(np.linalg.norm(np.diff(P, axis=0), axis=1)) < L:
            lo_k = k
        else:
            hi_k = k
    X0 = herm(0.5 * (lo_k + hi_k)) if X_init is None else np.asarray(X_init, float)
    # перепараметризация по длине дуги (для X_init — растяжение предыдущей формы на новую длину)
    seg = np.linalg.norm(np.diff(X0, axis=0), axis=1)
    sc = np.r_[0, np.cumsum(seg)]
    st = np.linspace(0, sc[-1], n + 1)
    X0 = np.stack([np.interp(st, sc, X0[:, j]) for j in range(3)], 1)
    if X_init is not None:                                  # предыдущая форма короче: вынести середину вбок по провисанию
        mid = 0.5 * (A + B)
        X0 = mid + (X0 - mid) * (L / max(sc[-1], 1e-9)) ** 0.5
    # закреплённые узлы: концы, касательные (прямые участки у муфт), хомуты
    fixed = {}
    m_str = max(1, int(round(straight / ds)))
    for i in range(m_str + 1):
        fixed[i] = A + dA * ds * i
        fixed[n - i] = B + dB * ds * i
    for (s, P, d) in clamps:
        i = int(round(s * n))
        fixed[i] = np.asarray(P, float)
        if d is not None:
            d = np.asarray(d, float) / np.linalg.norm(d)
            fixed[i - 1] = fixed[i] - d * ds
            fixed[i + 1] = fixed[i] + d * ds
    for i, P in fixed.items():
        X0[i] = P
    free = np.array([i for i in range(n + 1) if i not in fixed])
    EIds = spec.EI / ds
    mg = spec.w * ds
    k_s = 2e3 * (EIds / ds + spec.w * L)            # штраф растяжения: деформация ~1e-4 при весе и изгибе
    k_o = 1e4 * (spec.w * L / max(clear, 1e-3))
    c_req = clear + spec.OD / 2.0

    def energy(xf):
        X = X0.copy()
        X[free] = xf.reshape(-1, 3)
        e = np.diff(X, axis=0)
        l = np.linalg.norm(e, axis=1)
        t = e / l[:, None]
        cosv = np.sum(t[:-1] * t[1:], axis=1)
        E = EIds * np.sum(1.0 - cosv) - mg * np.sum(X @ gvec) + k_s * np.sum((l - ds) ** 2)
        dE_dt = np.zeros_like(t)
        dE_dt[:-1] -= EIds * t[1:]
        dE_dt[1:] -= EIds * t[:-1]
        dE_de = (dE_dt - np.sum(dE_dt * t, axis=1)[:, None] * t) / l[:, None] + 2 * k_s * (l - ds)[:, None] * t
        G = np.zeros_like(X)
        G[:-1] -= dE_de
        G[1:] += dE_de
        G -= mg * gvec[None, :]
        if sdf is not None:
            Pf = X[free]
            ph = sdf(Pf)
            pen = np.maximum(0.0, c_req - ph)
            if pen.any():
                E += k_o * np.sum(pen ** 2)
                h = 5e-4
                grad = np.stack([(sdf(Pf + h * np.eye(3)[j]) - sdf(Pf - h * np.eye(3)[j])) / (2 * h) for j in range(3)], 1)
                G[free] += -2 * k_o * pen[:, None] * grad
        return E, G[free].ravel()
    res = minimize(energy, X0[free].ravel(), jac=True, method="L-BFGS-B", options={"maxiter": iters, "maxcor": 30, "ftol": 1e-14, "gtol": 1e-10})
    X = X0.copy()
    X[free] = res.x.reshape(-1, 3)
    return X, report(X, L, spec, sdf, clear, ds, res)


def report(X, L, spec, sdf=None, clear=0.0, ds=None, res=None):
    e = np.diff(X, axis=0)
    l = np.linalg.norm(e, axis=1)
    t = e / l[:, None]
    ang = np.arccos(np.clip(np.sum(t[:-1] * t[1:], axis=1), -1, 1))
    ds = ds or float(np.mean(l))
    R = np.where(ang > 1e-9, ds / np.maximum(ang, 1e-12), np.inf)
    rep = {"length_m": float(l.sum()), "length_err_pct": float(100 * (l.sum() - L) / L), "min_bend_R_m": float(R.min()),
           "mbr_m": spec.mbr, "bend_ok": bool(R.min() >= spec.mbr * 0.999), "sag_m": float(np.max(X[0, 2] + (X[-1, 2] - X[0, 2]) * np.linspace(0, 1, len(X)) - X[:, 2])),
           "converged": bool(res.success) if res is not None else None}
    if sdf is not None:
        ph = sdf(X)
        rep["min_clear_mm"] = float((ph.min() - spec.OD / 2.0) * 1000.0)
    return rep


# ----------------------------------------------------------------- геометрия
def frames(X):
    """Кадры минимального кручения (метод двойного отражения): касательные T и нормали N по узлам."""
    e = np.diff(X, axis=0)
    T = np.empty_like(X)
    T[0] = e[0]
    T[-1] = e[-1]
    T[1:-1] = e[:-1] + e[1:]
    T /= np.linalg.norm(T, axis=1)[:, None]
    a = np.array([0.0, 0.0, 1.0]) if abs(T[0, 2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    N = np.empty_like(X)
    N[0] = np.cross(T[0], a)
    N[0] /= np.linalg.norm(N[0])
    for i in range(len(X) - 1):
        v1 = X[i + 1] - X[i]
        c1 = v1 @ v1
        rL = N[i] - (2 / c1) * (v1 @ N[i]) * v1
        tL = T[i] - (2 / c1) * (v1 @ T[i]) * v1
        v2 = T[i + 1] - tL
        c2 = v2 @ v2
        N[i + 1] = rL - (2 / c2) * (v2 @ rL) * v2 if c2 > 1e-18 else rL
        N[i + 1] /= np.linalg.norm(N[i + 1])
    return T, N


def tube_layer(bm, X, r_in, r_out, nseg=32, ends=True):
    """Слой рукава: кольцевое сечение r_in…r_out вдоль средней линии X; торцы — кольца (замкнутая оболочка)."""
    from mathutils import Vector
    import bmesh
    T, N = frames(X)
    Bv = np.cross(T, N)
    th = np.arange(nseg) * 2 * math.pi / nseg
    outer, inner = [], []
    for i in range(len(X)):
        dirs = np.cos(th)[:, None] * N[i] + np.sin(th)[:, None] * Bv[i]
        outer.append([bm.verts.new(Vector(tuple(X[i] + r_out * d))) for d in dirs])
        inner.append([bm.verts.new(Vector(tuple(X[i] + r_in * d))) for d in dirs])
    for i in range(len(X) - 1):
        for k in range(nseg):
            k1 = (k + 1) % nseg
            bm.faces.new((outer[i][k], outer[i][k1], outer[i + 1][k1], outer[i + 1][k]))
            bm.faces.new((inner[i][k1], inner[i][k], inner[i + 1][k], inner[i + 1][k1]))
    for k in range(nseg):
        k1 = (k + 1) % nseg
        bm.faces.new((outer[0][k1], outer[0][k], inner[0][k], inner[0][k1]))
        bm.faces.new((outer[-1][k], outer[-1][k1], inner[-1][k1], inner[-1][k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def hose_layers(X, spec, gap=0.00005, nseg=32):
    """Три слоя: внутренний (NBR), армирование (сталь), наружный (CR) → список (имя, bmesh, материал, плотность)."""
    import bmesh
    ri, ro = spec.ID / 2.0, spec.OD / 2.0
    r1 = ri + spec.t_in
    r2 = ro - spec.t_cov
    return [("tube", tube_layer(bmesh.new(), X, ri, r1 - gap, nseg), "rubber", 1250.0),
            ("reinf", tube_layer(bmesh.new(), X, r1, r2 - gap, nseg), "steel", 7850.0 * 0.55),     # проволока в резине: доля стали ≈ 0,55
            ("cover", tube_layer(bmesh.new(), X, r2, ro, nseg), "rubber", 1300.0)]


def ferrule(bm, P, d, spec, L=None, n_crimp=8, nseg=48):
    """Обжимная муфта на конце рукава: P — торец рукава у фитинга, d — направление ВНУТРЬ рукава; обжим — n_crimp граней
    (кулачки пресса), на участке длиной L (по умолчанию 1,6 OD + 12 мм)."""
    from mathutils import Vector
    import bmesh
    L = L or (1.6 * spec.OD + 0.012)
    ro = spec.OD / 2.0
    t = max(0.0025, 0.12 * spec.OD)
    d = np.asarray(d, float) / np.linalg.norm(d)
    a = np.array([0.0, 0.0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(d, a); u /= np.linalg.norm(u)
    v = np.cross(d, u)
    th = np.arange(nseg) * 2 * math.pi / nseg
    crimp = 1.0 - 0.03 * np.cos(n_crimp * th)                       # следы кулачков обжима
    prof = [(0.0, ro + 0.0002), (0.0, ro + t * 0.85), (0.002, ro + t), (L * 0.15, ro + t), (L * 0.2, None), (L * 0.85, None), (L * 0.9, ro + t),
            (L - 0.002, ro + t), (L, ro + t * 0.7), (L, ro + 0.0002)]
    rings = []
    for (s, r) in prof:
        rr = (ro + t * 0.92) * crimp if r is None else np.full(nseg, r)
        rings.append([bm.verts.new(Vector(tuple(np.asarray(P) + d * s + rr[k] * (math.cos(th[k]) * u + math.sin(th[k]) * v)))) for k in range(nseg)])
    m = len(rings)
    for i in range(m):
        A_, B_ = rings[i], rings[(i + 1) % m]
        for k in range(nseg):
            bm.faces.new((A_[k], A_[(k + 1) % nseg], B_[(k + 1) % nseg], B_[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm, L


def solve_rod(A, dA, B, dB, L, spec, sdf=None, clear=0.004, ds=0.02, straight=None, iters=300, g=(0.0, 0.0, -9.81)):
    """Нерастяжимый стержень «по направлениям отрезков» (ВЕРСИЯ 2 решателя): длина точная по построению,
    конец B — жёсткое условие (SLSQP), энергия — изгиб EI, вес с маслом, поле соседей. Прямые участки у муфт закреплены.
    Возвращает (точки, отчёт)."""
    from scipy.optimize import minimize
    A, B = np.asarray(A, float), np.asarray(B, float)
    dA = np.asarray(dA, float) / np.linalg.norm(dA)
    dB = np.asarray(dB, float) / np.linalg.norm(dB)
    st = 1.5 * spec.OD if straight is None else straight
    n = max(10, int(round(L / ds)))
    ds = L / n
    m = max(1, int(round(st / ds)))
    k = n - 2 * m
    if k < 3:
        raise ValueError("рукав короче прямых участков у муфт")
    A1 = A + dA * m * ds
    B1 = B + dB * m * ds
    gvec = np.asarray(g, float)
    w = spec.w
    EIds = spec.EI / ds
    c_req = clear + spec.OD / 2.0
    # начальное приближение: Эрмит A1 → B1 с касательными dA, −dB, длина ≈ k·ds; направления отрезков
    def herm(s):
        t = np.linspace(0, 1, 4 * k + 1)[:, None]
        h00, h10, h01, h11 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
        return h00 * A1 + h10 * (s * dA) + h01 * B1 + h11 * (-s * dB)
    lo_s, hi_s = 0.0, 10.0 * L
    for _ in range(50):
        s = 0.5 * (lo_s + hi_s)
        P = herm(s)
        if np.sum(np.linalg.norm(np.diff(P, axis=0), axis=1)) < k * ds:
            lo_s = s
        else:
            hi_s = s
    P = herm(0.5 * (lo_s + hi_s))
    sc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    stt = np.linspace(0, sc[-1], k + 1)
    Q = np.stack([np.interp(stt, sc, P[:, j]) for j in range(3)], 1)
    u0 = np.diff(Q, axis=0)
    u0 /= np.linalg.norm(u0, axis=1)[:, None]
    TA = np.repeat(dA[None, :], m, 0)
    TB = np.repeat((-dB)[None, :], m, 0)

    def unpack(x):
        u = x.reshape(-1, 3)
        return u / np.linalg.norm(u, axis=1)[:, None], u

    def energy(x):
        t, u = unpack(x)
        T = np.vstack([TA, t, TB])
        bend = EIds * np.sum(1.0 - np.sum(T[:-1] * T[1:], axis=1))
        X = A + ds * np.vstack([np.zeros(3), np.cumsum(T, axis=0)])
        E = bend - w * ds * np.sum(X @ gvec) + 1e-2 * EIds * np.sum((np.linalg.norm(u, axis=1) - 1.0) ** 2)
        if sdf is not None:
            ph = sdf(X[m + 1:m + k])
            pen = np.maximum(0.0, c_req - ph)
            E += 1e3 * (w * L + EIds * ds) / max(clear, 1e-3) * np.sum(pen ** 2)
        return E

    def cons(x):
        t, _ = unpack(x)
        return A1 + ds * np.sum(t, axis=0) - B1
    res = minimize(energy, u0.ravel(), method="SLSQP", constraints=[{"type": "eq", "fun": cons}],
                   options={"maxiter": iters, "ftol": 1e-10})
    t, _ = unpack(res.x)
    T = np.vstack([TA, t, TB])
    X = A + ds * np.vstack([np.zeros(3), np.cumsum(T, axis=0)])
    rep = report(X, L, spec, sdf, clear, ds, res)
    rep["end_err_mm"] = float(np.linalg.norm(X[-1] - B) * 1000)
    return X, rep
