"""Перенос мокапа CMU (BVH, бесплатно для любых проектов — mocap.cs.cmu.edu) на скелет персонажей игры → цикл анимации JSON.
Метод (как ретаргетинг в игровых движках): из BVH считаются мировые положения суставов по кадрам; таз и грудь получают
полную ориентацию (по линии бёдер/плеч и оси позвоночника), руки и ноги — минимальный поворот кости от позы,
унаследованной от родителя, к направлению сегмента в мокапе (без лишнего скручивания). Курс клипа выравнивается
по средней ориентации таза (+Z — вперёд, +X — левая сторона, как у моделей игры). Из клипа вырезается один цикл
шага (между двумя касаниями левой пятки) и замыкается в петлю. В JSON — локальные повороты костей в том виде,
в каком их принимает Worker._wr (поворот в осях модели относительно позы родителя), вертикальное «покачивание» таза
и длина цикла (м) для продвижения фазы по пройденному пути — ступни не скользят.
Запуск: python3 retarget.py <клип.bvh> <тело.glb> <выход.json> [--fps=30]"""
import sys, json, struct, math
import numpy as np

# ------------------------------------------------------------------ BVH
def load_bvh(path):
    toks = open(path).read().split()
    i = 0; joints = []; stack = []
    def nxt():
        nonlocal i; t = toks[i]; i += 1; return t
    while True:
        t = nxt()
        if t in ("ROOT", "JOINT"):
            name = nxt(); nxt()  # {
            j = {"name": name, "parent": stack[-1] if stack else -1, "offset": None, "channels": [], "end": None}
            joints.append(j); stack.append(len(joints) - 1)
        elif t == "End":
            nxt(); nxt(); assert nxt() == "OFFSET"
            off = [float(nxt()) for _ in range(3)]; joints[stack[-1]]["end"] = off; nxt()  # }
        elif t == "OFFSET": joints[stack[-1]]["offset"] = [float(nxt()) for _ in range(3)]
        elif t == "CHANNELS":
            n = int(nxt()); joints[stack[-1]]["channels"] = [nxt() for _ in range(n)]
        elif t == "}": stack.pop()
        elif t == "MOTION": break
    nxt(); nf = int(nxt()); nxt(); nxt(); ft = float(nxt())
    data = np.array([float(x) for x in toks[i:]]).reshape(nf, -1)
    return joints, data, ft

def rot_axis(ax, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    if ax == "X": return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if ax == "Y": return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

def fk(joints, data):
    """Мировые положения суставов и матрицы поворота по кадрам."""
    nf = data.shape[0]; nj = len(joints)
    P = np.zeros((nf, nj, 3)); R = np.zeros((nf, nj, 3, 3))
    for f in range(nf):
        c = 0
        for k, j in enumerate(joints):
            pos = np.array(j["offset"], dtype=float); rot = np.eye(3)
            for ch in j["channels"]:
                v = data[f, c]; c += 1
                if ch.endswith("position"): pos = pos + 0 if False else pos
                if ch == "Xposition": pos[0] = v
                elif ch == "Yposition": pos[1] = v
                elif ch == "Zposition": pos[2] = v
                elif ch.endswith("rotation"): rot = rot @ rot_axis(ch[0], v)
            if j["parent"] < 0: P[f, k] = pos; R[f, k] = rot
            else:
                p = j["parent"]; P[f, k] = P[f, p] + R[f, p] @ np.array(j["offset"]); R[f, k] = R[f, p] @ rot
    return P, R

# ------------------------------------------------------------------ скелет игры (из GLB)
def load_rig(path):
    b = open(path, "rb").read(); off = 12; js = None
    while off < len(b):
        ln, tp = struct.unpack("<II", b[off:off + 8])
        if tp == 0x4E4F534A: js = json.loads(b[off + 8:off + 8 + ln])
        off += 8 + ln
    nodes = js["nodes"]; par = {}
    for i, n in enumerate(nodes):
        for c in n.get("children", []): par[c] = i
    def qm(q):
        x, y, z, w = q
        return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    def gm(i):
        n = nodes[i]; M = np.eye(4); M[:3, :3] = qm(n.get("rotation", [0, 0, 0, 1])) * np.array(n.get("scale", [1, 1, 1])); M[:3, 3] = n.get("translation", [0, 0, 0])
        return gm(par[i]) @ M if i in par else M
    skin = js["skins"][0]; rig = {}
    names = [nodes[j]["name"] for j in skin["joints"]]
    for j in skin["joints"]:
        n = nodes[j]["name"]; G = gm(j)
        pj = par.get(j); pn = nodes[pj]["name"] if pj is not None and pj in skin["joints"] else None
        rig[n] = {"pos": G[:3, 3], "y": G[:3, 1] / np.linalg.norm(G[:3, 1]), "parent": pn}
    return rig

# ------------------------------------------------------------------ кватернионы
def q_from_m(m):
    t = np.trace(m)
    if t > 0:
        s = math.sqrt(t + 1.0) * 2; return np.array([(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, 0.25 * s])
    i = int(np.argmax([m[0, 0], m[1, 1], m[2, 2]]))
    if i == 0:
        s = math.sqrt(1 + m[0, 0] - m[1, 1] - m[2, 2]) * 2; return np.array([0.25 * s, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s, (m[2, 1] - m[1, 2]) / s])
    if i == 1:
        s = math.sqrt(1 + m[1, 1] - m[0, 0] - m[2, 2]) * 2; return np.array([(m[0, 1] + m[1, 0]) / s, 0.25 * s, (m[1, 2] + m[2, 1]) / s, (m[0, 2] - m[2, 0]) / s])
    s = math.sqrt(1 + m[2, 2] - m[0, 0] - m[1, 1]) * 2; return np.array([(m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, 0.25 * s, (m[1, 0] - m[0, 1]) / s])

def m_from_q(q):
    x, y, z, w = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])

def swing(a, b):
    """Минимальный поворот, переводящий единичный вектор a в b (матрица)."""
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); v = np.cross(a, b); c = float(np.dot(a, b))
    if c < -0.9999:
        ax = np.cross(a, [1, 0, 0]);
        if np.linalg.norm(ax) < 1e-6: ax = np.cross(a, [0, 1, 0])
        ax /= np.linalg.norm(ax); return 2 * np.outer(ax, ax) - np.eye(3)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx / (1 + c)

def frame_from(x, y):
    """Ортонормированный базис: x — боковая ось, y — «вверх» (ортогонализуется), z = x × y."""
    x = x / np.linalg.norm(x); y = y - x * np.dot(x, y); y /= np.linalg.norm(y); z = np.cross(x, y)
    return np.stack([x, y, z], axis=1)

def slerp(q0, q1, t):
    if np.dot(q0, q1) < 0: q1 = -q1
    d = float(np.clip(np.dot(q0, q1), -1, 1))
    if d > 0.9995: q = q0 + (q1 - q0) * t; return q / np.linalg.norm(q)
    th = math.acos(d); return (math.sin((1 - t) * th) * q0 + math.sin(t * th) * q1) / math.sin(th)

# ------------------------------------------------------------------ перенос
# кость игры → (сустав начала, сустав конца) в мокапе CMU
SEG = {"thigh.L": ("LeftUpLeg", "LeftLeg"), "shin.L": ("LeftLeg", "LeftFoot"), "foot.L": ("LeftFoot", "LeftToeBase"),
       "thigh.R": ("RightUpLeg", "RightLeg"), "shin.R": ("RightLeg", "RightFoot"), "foot.R": ("RightFoot", "RightToeBase"),
       "spine": ("LowerBack", "Spine1"), "chest": ("Spine1", "Neck1"), "neck": ("Neck1", "Head"),   # у CMU сустав Neck совпадает со Spine1
       "upperarm.L": ("LeftArm", "LeftForeArm"), "forearm.L": ("LeftForeArm", "LeftHand"), "hand.L": ("LeftHand", "LeftHandIndex1"),
       "upperarm.R": ("RightArm", "RightForeArm"), "forearm.R": ("RightForeArm", "RightHand"), "hand.R": ("RightHand", "RightHandIndex1")}
ORDER = ["pelvis", "spine", "chest", "neck", "head", "upperarm.L", "forearm.L", "hand.L", "upperarm.R", "forearm.R", "hand.R",
         "thigh.L", "shin.L", "foot.L", "thigh.R", "shin.R", "foot.R"]

def retarget(bvh, glb, out, fps=30.0, idle=None, cyc=0, smooth=0.0, amp=None):
    joints, data, ft = load_bvh(bvh); P, _ = fk(joints, data)
    ji = {j["name"]: k for k, j in enumerate(joints)}
    rig = load_rig(glb)
    nf = P.shape[0]
    # курс клипа: средняя ориентация таза (влево = LeftUpLeg − RightUpLeg) → +X; вперёд → +Z
    lat = P[:, ji["LeftUpLeg"]] - P[:, ji["RightUpLeg"]]; lat[:, 1] = 0
    lm = lat.mean(axis=0); yaw = math.atan2(lm[2], lm[0])                       # угол боковой оси от +X
    Ry = rot_axis("Y", math.degrees(yaw))                                          # поворот вокруг Y: lm → +X
    P = P @ Ry.T
    # масштаб: длина ноги мокапа → ноги игры (для вертикали таза и длины шага)
    leg_m = np.linalg.norm(P[0, ji["LeftUpLeg"]] - P[0, ji["LeftLeg"]]) + np.linalg.norm(P[0, ji["LeftLeg"]] - P[0, ji["LeftFoot"]])
    leg_g = np.linalg.norm(rig["thigh.L"]["pos"] - rig["shin.L"]["pos"]) + np.linalg.norm(rig["shin.L"]["pos"] - rig["foot.L"]["pos"])
    k = leg_g / leg_m
    if idle is not None:
        # стойка: окно клипа без переступаний; таз смещается по мокапу относительно середины между щиколотками
        a = int(idle[0] / ft); b = min(nf - 1, int((idle[0] + idle[1]) / ft)); stride = 0.0; dur = (b - a) * ft
        print("стойка: кадры %d…%d, %.2f с" % (a, b, dur))
    else:
        # цикл: касания левой пятки — максимумы выноса левой стопы вперёд относительно таза
        fwd = P[:, ji["LeftFoot"], 2] - P[:, ji["Hips"], 2]
        peaks = [f for f in range(3, nf - 3) if fwd[f] == max(fwd[f - 3:f + 4]) and fwd[f] > np.percentile(fwd, 70)]
        if len(peaks) < 2: raise SystemExit("в клипе нет полного цикла шага")
        print("циклов шага в клипе:", len(peaks) - 1, "(касания пятки, кадры:", peaks, ")")
        cyc = min(cyc, len(peaks) - 2)                        # --cyc=N: цикл из середины записи (первый — разгон с места)
        a, b = peaks[cyc], peaks[cyc + 1]
        hips_z = P[:, ji["Hips"], 2]; stride = abs(hips_z[b] - hips_z[a]) * k
        dur = (b - a) * ft
        print("цикл: кадры %d…%d, %.2f с, шаг-цикл %.2f м, скорость %.2f м/с" % (a, b, dur, stride, stride / dur))
    mid0 = ((P[a:b, ji["LeftFoot"]] + P[a:b, ji["RightFoot"]]) * 0.5 - P[a:b, ji["Hips"]]).mean(axis=0)
    # покоевые направления костей игры (оси модели) и рамка таза/груди
    rest_dir = {n: rig[n]["y"] for n in rig}
    rL = rig["thigh.L"]["pos"]; rR = rig["thigh.R"]["pos"]
    pel_rest = frame_from(rL - rR, rig["spine"]["pos"] - rig["pelvis"]["pos"])
    sh_rest = rig["upperarm.L"]["pos"] - rig["upperarm.R"]["pos"]
    n_out = max(2, int(round(dur * fps)))
    frames = []; root = []; root_xz = []
    hy0 = P[a:b, ji["Hips"], 1].mean()
    for s in range(n_out):
        t = a + (b - a) * s / n_out; f0 = int(math.floor(t)); f1 = min(f0 + 1, nf - 1); u = t - f0
        Q = P[f0] * (1 - u) + P[f1] * u
        J = lambda nm: Q[ji[nm]]
        delta = {}; local = {}
        # таз — полная ориентация
        pel_m = frame_from(J("LeftUpLeg") - J("RightUpLeg"), J("Spine") - J("Hips"))
        delta["pelvis"] = pel_m @ pel_rest.T
        local["pelvis"] = delta["pelvis"]
        for bn in ORDER[1:]:
            par = rig[bn]["parent"]; dp = delta.get(par, np.eye(3))
            if bn == "head":
                delta[bn] = delta["neck"]; local[bn] = np.eye(3); continue
            s0, s1 = SEG[bn]; tgt = J(s1) - J(s0)
            cur = dp @ rest_dir[bn]
            d = swing(cur, tgt) @ dp
            if bn == "chest":                                                     # скручивание груди — по линии плеч
                ax = tgt / np.linalg.norm(tgt); sl = d @ sh_rest; sm = J("LeftArm") - J("RightArm")
                a1 = sl - ax * np.dot(ax, sl); a2 = sm - ax * np.dot(ax, sm)
                if np.linalg.norm(a1) > 1e-6 and np.linalg.norm(a2) > 1e-6:
                    d = swing(a1, a2) @ d
            delta[bn] = d; local[bn] = dp.T @ d
        frames.append([q_from_m(local[bn]).tolist() for bn in ORDER])
        if idle is not None:                                  # стопы на месте: таз — туда же, куда в мокапе (относительно стоп)
            rel = (Q[ji["LeftFoot"]] + Q[ji["RightFoot"]]) * 0.5 - Q[ji["Hips"]] - mid0
            root_xz.append([float(-rel[0] * k), float(-rel[2] * k)])
    # амплитуда (--amp=ноги,руки): размах костей ног/рук вокруг среднего по циклу (0,88 — шаг короче на 12 %, мягче)
    if amp:
        for i, bn in enumerate(ORDER):
            grp = bn.split(".")[0]
            a_ = amp[0] if grp in ("thigh", "shin", "foot") else (amp[1] if grp in ("upperarm", "forearm", "hand") else None)
            if a_ is None or abs(a_ - 1.0) < 1e-6: continue
            qs = [np.array(frames[f][i]) for f in range(n_out)]
            qs = [q if np.dot(q, qs[0]) >= 0 else -q for q in qs]
            mean = np.mean(qs, axis=0); mean /= np.linalg.norm(mean)
            for f in range(n_out): frames[f][i] = np.asarray(slerp(mean, qs[f], a_)).tolist()
        stride *= amp[0]
        print("амплитуда: ноги ×%.2f, руки ×%.2f, шаг-цикл %.2f м" % (amp[0], amp[1], stride))
    # сглаживание (--smooth=σ кадров): гауссово окно по кругу цикла — убирает дрожь записи, движения мягче
    if smooth > 0.0 and n_out > 4:
        r = int(math.ceil(smooth * 2.5)); wts = [math.exp(-0.5 * (d / smooth) ** 2) for d in range(-r, r + 1)]
        nb_ = len(ORDER); sm = []
        for f in range(n_out):
            row = []
            for i in range(nb_):
                q0 = np.array(frames[f][i]); acc = np.zeros(4)
                for d, w_ in zip(range(-r, r + 1), wts):
                    q = np.array(frames[(f + d) % n_out][i]) if idle is None else np.array(frames[min(max(f + d, 0), n_out - 1)][i])
                    if np.dot(q, q0) < 0: q = -q
                    acc += w_ * q
                row.append((acc / np.linalg.norm(acc)).tolist())
            sm.append(row)
        frames = sm
        print("сглажено: σ = %.1f кадра" % smooth)
    # замыкание петли: последние 15 % цикла плавно переходят в первый кадр
    nb = max(2, int(n_out * (0.22 if idle is not None else 0.15)))
    for s in range(n_out - nb, n_out):
        w = (s - (n_out - nb) + 1) / (nb + 1)
        frames[s] = [np.asarray(slerp(np.array(frames[s][i]), np.array(frames[0][i]), w)).tolist() for i in range(len(ORDER))]
        if root_xz: root_xz[s] = [root_xz[s][0] * (1 - w) + root_xz[0][0] * w, root_xz[s][1] * (1 - w) + root_xz[0][1] * w]
    # высота таза — по опорной стопе: прямая кинематика скелета игры с окончательными поворотами, подошва ниже всех — на земле
    for fr in frames:
        dl = {}
        for i, bn in enumerate(ORDER):
            m = m_from_q(np.array(fr[i])); par = rig[bn]["parent"]
            dl[bn] = (dl[par] @ m) if par in dl else m
        pos = {"pelvis": rig["pelvis"]["pos"].copy()}
        for bn in ["spine", "chest", "neck", "head", "thigh.L", "shin.L", "foot.L", "toe.L", "thigh.R", "shin.R", "foot.R", "toe.R"]:
            par = rig[bn]["parent"]
            if par not in pos: continue
            pos[bn] = pos[par] + dl.get(par, np.eye(3)) @ (rig[bn]["pos"] - rig[par]["pos"])
        sole = []
        for sd in ("L", "R"):
            for jn in ("foot." + sd, "toe." + sd):                 # щиколотка и подушечка стопы над своей высотой в покое
                if jn in pos: sole.append(pos[jn][1] - rig[jn]["pos"][1])
        root.append(float(-min(sole)) if sole else 0.0)
    json.dump({"bones": ORDER, "fps": fps, "frames": frames, "root_y": root, "root_xz": root_xz, "stride": stride, "dur": dur,
               "src": bvh.split("/")[-1], "license": "CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu), free for any use"},
              open(out, "w"), separators=(",", ":"))
    print("записано", out, "кадров", n_out)

if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    fps = float(next((x.split("=")[1] for x in sys.argv if x.startswith("--fps=")), 30))
    idl = next((x.split("=")[1] for x in sys.argv if x.startswith("--idle=")), None)      # --idle=начало,длительность (с)
    cyc = int(next((x.split("=")[1] for x in sys.argv if x.startswith("--cyc=")), 0))
    smooth = float(next((x.split("=")[1] for x in sys.argv if x.startswith("--smooth=")), 0))
    am = next((x.split("=")[1] for x in sys.argv if x.startswith("--amp=")), None)       # --amp=ноги,руки
    retarget(a[0], a[1], a[2], fps, [float(v) for v in idl.split(",")] if idl else None, cyc, smooth, [float(v) for v in am.split(",")] if am else None)
