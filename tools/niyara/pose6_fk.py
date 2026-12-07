"""Скелетная деформация модели Reom своими средствами (numpy), без арматуры Blender.
Кости позы — иерархия метарига Rigify (таз → позвоночник → голова; ноги; ключица → плечо → предплечье → кисть → пальцы).
Деформирующие кости DEF-* привязаны к костям позы; сегменты-скрутки (плечо, бедро, предплечье) получают долю скручивания.
Смешивание — двойные кватернионы (DQS) либо линейное (LBS).

    rig = Rig(co)                      # co — вершины базовой сетки в исходной стойке
    T = rig.fk(pose, root_t)           # pose: имя кости → матрица 3×3 (поворот в осях исходной стойки вокруг начала кости)
    P = rig.skin(co, rig.Wd, T)        # деформированные вершины
    Wg = rig.transfer(Pg)              # веса для вершин одежды/волос по ближайшим вершинам тела
"""
import sys, math, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work")
import reomlib as RL
from scipy.spatial import cKDTree

FACE = ("brow", "lid", "lip", "cheek", "nose", "jaw", "chin", "forehead", "temple", "ear", "teeth", "tongue", "eye", "face")
I3 = np.eye(3)
def rot(axis, ang):
    """Поворот на угол ang (рад) вокруг оси axis."""
    a = np.asarray(axis, float); a = a / np.linalg.norm(a); c, s = math.cos(ang), math.sin(ang); x, y, z = a
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s], [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s], [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])
RX = lambda d: rot((1, 0, 0), math.radians(d)); RY = lambda d: rot((0, 1, 0), math.radians(d)); RZ = lambda d: rot((0, 0, 1), math.radians(d))
def rotvec(v):
    v = np.asarray(v, float); n = np.linalg.norm(v); return I3.copy() if n < 1e-12 else rot(v / n, n)
def mat2quat(R):
    t = np.trace(R)
    if t > 0: s = math.sqrt(t + 1.0) * 2; q = [0.25 * s, (R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s]
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]: s = math.sqrt(1.0 + R[0, 0] - R[1, 1] - R[2, 2]) * 2; q = [(R[2, 1] - R[1, 2]) / s, 0.25 * s, (R[0, 1] + R[1, 0]) / s, (R[0, 2] + R[2, 0]) / s]
    elif R[1, 1] > R[2, 2]: s = math.sqrt(1.0 + R[1, 1] - R[0, 0] - R[2, 2]) * 2; q = [(R[0, 2] - R[2, 0]) / s, (R[0, 1] + R[1, 0]) / s, 0.25 * s, (R[1, 2] + R[2, 1]) / s]
    else: s = math.sqrt(1.0 + R[2, 2] - R[0, 0] - R[1, 1]) * 2; q = [(R[1, 0] - R[0, 1]) / s, (R[0, 2] + R[2, 0]) / s, (R[1, 2] + R[2, 1]) / s, 0.25 * s]
    q = np.array(q); return q / np.linalg.norm(q)
def qmul(a, b):
    w1, x1, y1, z1 = a; w2, x2, y2, z2 = b
    return np.array([w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2])
def swing_twist(R, a):
    """R = swing · twist(a, θ): θ — скручивание вокруг оси кости a."""
    q = mat2quat(R); th = 2 * math.atan2(float(np.dot(q[1:], a)), float(q[0]))
    if th > math.pi: th -= 2 * math.pi
    if th < -math.pi: th += 2 * math.pi
    return R @ rot(a, -th), th
MIR = np.diag([-1.0, 1.0, 1.0])
def mirror(R): return MIR @ R @ MIR                          # тот же поворот для зеркальной стороны

class Rig:
    def __init__(self, co):
        self.co0 = np.asarray(co, float).copy(); n = len(co); J = RL.joints(self.co0); W = RL.weights(); self.J = J; B = {}; T = {}
        def add(name, par, head, tail): B[name] = (par, np.array(head, float)); T[name] = np.array(tail, float)
        add("spine", None, J["spine_head"], J["spine_tail"]); prev = "spine"
        for k in range(1, 7): nm = "spine.%03d" % k; add(nm, prev, J[prev + "_tail"], J[nm + "_tail"]); prev = nm
        for sd in "LR":
            add("thigh." + sd, "spine", J["thigh.%s_head" % sd], J["thigh.%s_tail" % sd]); add("shin." + sd, "thigh." + sd, J["thigh.%s_tail" % sd], J["shin.%s_tail" % sd])
            add("foot." + sd, "shin." + sd, J["shin.%s_tail" % sd], J["foot.%s_tail" % sd]); add("toe." + sd, "foot." + sd, J["foot.%s_tail" % sd], J["toe.%s_tail" % sd])
            add("shoulder." + sd, "spine.003", J["shoulder.%s_head" % sd], J["shoulder.%s_tail" % sd]); add("upper_arm." + sd, "shoulder." + sd, J["upper_arm.%s_head" % sd], J["upper_arm.%s_tail" % sd])
            add("forearm." + sd, "upper_arm." + sd, J["upper_arm.%s_tail" % sd], J["forearm.%s_tail" % sd]); add("hand." + sd, "forearm." + sd, J["forearm.%s_tail" % sd], J["hand.%s_tail" % sd])
            for f, pk in (("f_index", "palm.01"), ("f_middle", "palm.02"), ("f_ring", "palm.03"), ("f_pinky", "palm.04")):
                add("%s.01.%s" % (f, sd), "hand." + sd, J["%s.%s_tail" % (pk, sd)], J["%s.01.%s_tail" % (f, sd)])
                add("%s.02.%s" % (f, sd), "%s.01.%s" % (f, sd), J["%s.01.%s_tail" % (f, sd)], J["%s.02.%s_tail" % (f, sd)]); add("%s.03.%s" % (f, sd), "%s.02.%s" % (f, sd), J["%s.02.%s_tail" % (f, sd)], J["%s.03.%s_tail" % (f, sd)])
            add("thumb.01." + sd, "hand." + sd, J["thumb.01.%s_head" % sd], J["thumb.01.%s_tail" % sd]); add("thumb.02." + sd, "thumb.01." + sd, J["thumb.01.%s_tail" % sd], J["thumb.02.%s_tail" % sd]); add("thumb.03." + sd, "thumb.02." + sd, J["thumb.02.%s_tail" % sd], J["thumb.03.%s_tail" % sd])
        self.B = B; self.tail = T; self.axis = {k: (T[k] - B[k][1]) / np.linalg.norm(T[k] - B[k][1]) for k in B}
        self.twist = {}                                          # кость позы → [(имя сегмента, доля скручивания)]
        for sd in "LR":
            self.twist["upper_arm." + sd] = [("upper_arm.%s#1" % sd, 0.25)]; self.twist["thigh." + sd] = [("thigh.%s#1" % sd, 0.25)]; self.twist["forearm." + sd] = [("forearm.%s#1" % sd, 0.25), ("forearm.%s#2" % sd, 0.75)]
        self.names = list(B) + [nm for v in self.twist.values() for nm, _ in v]; self.idx = {nm: i for i, nm in enumerate(self.names)}
        Wd = np.zeros((n, len(self.names))); unk = []
        for dn, (vi, ww) in W.items():
            if not dn.startswith("DEF-"): continue
            sk = self.def2skin(dn[4:])
            if sk is None: unk.append(dn); continue
            np.add.at(Wd[:, self.idx[sk]], vi, ww)
        tot = Wd.sum(1); zero = np.nonzero(tot < 1e-6)[0]
        if len(zero):                                            # вершины без весов — как у ближайшей вершины с весами
            ok = np.nonzero(tot >= 1e-6)[0]; _, nn = cKDTree(self.co0[ok]).query(self.co0[zero]); Wd[zero] = Wd[ok[nn]]
        self.Wd = Wd / Wd.sum(1, keepdims=True); self.unknown = unk; self.nzero = len(zero); self._kd = cKDTree(self.co0)
    def def2skin(self, b):
        p = b.split("."); sd = p[-1] if p[-1] in ("L", "R") else (p[-2] if len(p) > 1 and p[-2] in ("L", "R") else "")
        if b.startswith("upper_arm"): return "upper_arm.%s#1" % sd if b.count(".") == 1 else "upper_arm." + sd
        if b.startswith("thigh"): return "thigh.%s#1" % sd if b.count(".") == 1 else "thigh." + sd
        if b.startswith("forearm"): return "forearm.%s#1" % sd if b.count(".") == 1 else "forearm.%s#2" % sd
        if b.startswith("shin"): return "shin." + sd
        if b.startswith("palm"): return "hand." + sd
        if b.startswith("pelvis"): return "spine"
        if b.startswith("breast"): return "spine.003"
        if b.startswith(FACE): return "spine.006"
        return b if b in self.B else None
    def fk(self, pose, root_t=(0.0, 0.0, 0.0)):
        """→ (Rs [ns,3,3], ts [ns,3], G): точка p исходной стойки переходит в Rs[b] @ p + ts[b]; G — имя кости → (R, положение начала кости)."""
        G = {}; ns = len(self.names); Rs = np.zeros((ns, 3, 3)); ts = np.zeros((ns, 3))
        for nm, (par, head) in self.B.items():
            R = pose.get(nm, I3)
            if par is None: Rg = R; hg = head + np.asarray(root_t, float); Rp = I3
            else: Rp, hp = G[par]; Rg = Rp @ R; hg = Rp @ (head - self.B[par][1]) + hp
            G[nm] = (Rg, hg); i = self.idx[nm]; Rs[i] = Rg; ts[i] = hg - Rg @ head
            if nm in self.twist:
                sw, th = swing_twist(R, self.axis[nm])
                for tn, fr in self.twist[nm]: Rt = Rp @ sw @ rot(self.axis[nm], fr * th); j = self.idx[tn]; Rs[j] = Rt; ts[j] = hg - Rt @ head
        return Rs, ts, G
    @staticmethod
    def skin(P, Wd, T, dqs=True):
        Rs, ts = T[0], T[1]; P = np.asarray(P, float)
        if not dqs:
            out = np.zeros_like(P)
            for b in np.nonzero(Wd.sum(0) > 0)[0]: out += Wd[:, b:b + 1] * (P @ Rs[b].T + ts[b])
            return out
        Qr = np.array([mat2quat(R) for R in Rs]); Qd = np.array([0.5 * qmul(np.r_[0.0, t], q) for t, q in zip(ts, Qr)])
        piv = Wd.argmax(1); sg = np.sign(Qr @ Qr.T); sg[sg == 0] = 1.0; Ws = Wd * sg[piv]
        br = Ws @ Qr; bd = Ws @ Qd; nr = np.linalg.norm(br, axis=1, keepdims=True); br /= nr; bd /= nr
        w, v, dw, dv = br[:, :1], br[:, 1:], bd[:, :1], bd[:, 1:]
        return P + 2 * np.cross(v, np.cross(v, P) + w * P) + 2 * (w * dv - dw * v + np.cross(v, dv))
    def transfer(self, P, k=4):
        """Веса для произвольных точек (одежда, корни волос): по k ближайшим вершинам тела исходной стойки."""
        d, nn = self._kd.query(np.asarray(P, float), k=k); w = 1.0 / (d + 1e-4) ** 2; w /= w.sum(1, keepdims=True)
        return (self.Wd[nn] * w[:, :, None]).sum(1)
    def joint(self, G, name): return G[name][1]
    def tail_pos(self, G, name): R, h = G[name]; return R @ (self.tail[name] - self.B[name][1]) + h

def girth(P, c, axis, half=0.004):
    """Обхват сечения: точки в слое ±half вокруг плоскости (центр c, нормаль axis) → периметр выпуклой оболочки проекции, м."""
    from scipy.spatial import ConvexHull
    a = axis / np.linalg.norm(axis); d = (P - c) @ a; m = np.abs(d) < half
    if m.sum() < 6: return float("nan")
    u = np.cross(a, [1.0, 0.0, 0.0]) if abs(a[0]) < 0.9 else np.cross(a, [0.0, 1.0, 0.0]); u /= np.linalg.norm(u); v = np.cross(a, u); Q = np.c_[(P[m] - c) @ u, (P[m] - c) @ v]
    h = ConvexHull(Q); pts = Q[h.vertices]; return float(np.linalg.norm(np.roll(pts, -1, 0) - pts, axis=1).sum())
