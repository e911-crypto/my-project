"""Тела персонажей для игры (Blender, bpy → GLB со скелетом).
Одно тело на пол: анатомические сечения торса, рук, ног; кисти с пятью пальцами (по 3 фаланги, кости на каждую); спецодежда (куртка, рукава, брюки,
ботинки на шнуровке с носком, подошвой и каблуком, каска с подвеской) — всё привязано к одному скелету (≈65 костей). Поза в покое — А-поза.
Материалы названы по назначению (m_main, m_zone, m_yoke, m_reflect, m_skin, m_boot, m_sole, m_helmet), цвета задаются в игре по виду спецодежды.
Голова с лицом по фото — отдельная модель (heads_game.py), в игре крепится к кости head.
Запуск: PYTHONPATH=<bpy> python3 body.py [male|female] [--render]   →  game/assets/bodies/<пол>.glb
Оси: X — вправо, −Y — вперёд (лицо), Z — вверх; линия зрачков 1,74 м."""
import sys, os, math, random
import bpy, bmesh
from mathutils import Vector, Matrix

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
OUT = os.path.join(ROOT, "game/assets/bodies")
EYE = 1.74

def sp(v, n=2.4):
    return math.copysign(abs(v) ** (2.0 / n), v)
def sm(a, b, x):
    if a == b: return 0.0
    t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t

MATS = ["m_main", "m_zone", "m_yoke", "m_reflect", "m_skin", "m_boot", "m_sole", "m_helmet", "m_lace", "m_nail"]
COLORS = {"m_main": (0.07, 0.27, 0.2), "m_zone": (0.96, 0.76, 0.05), "m_yoke": (0.07, 0.27, 0.2), "m_reflect": (0.84, 0.85, 0.86), "m_skin": (0.8, 0.62, 0.5),
          "m_boot": (0.07, 0.055, 0.045), "m_sole": (0.03, 0.03, 0.03), "m_helmet": (0.95, 0.95, 0.95), "m_lace": (0.02, 0.02, 0.02), "m_nail": (0.85, 0.7, 0.65)}
ROUGH = {"m_main": 0.85, "m_zone": 0.8, "m_yoke": 0.85, "m_reflect": 0.3, "m_skin": 0.55, "m_boot": 0.5, "m_sole": 0.9, "m_helmet": 0.3, "m_lace": 0.8, "m_nail": 0.35}
def mi(name): return MATS.index(name)

def lin(c): return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c)

# ------------------------------------------------------------------ скелет
class Rig:
    def __init__(self): self.bones = {}; self.order = []
    def add(self, name, head, tail, parent=None):
        self.bones[name] = (Vector(head), Vector(tail), parent); self.order.append(name)

# Пропорции по антропометрии (Drillis–Contini 1966; ANSUR II), рост модели 1,86 м: акромион 0,818H, локоть 0,63H, запястье 0,485H,
# большой вертел/тазобедренный сустав 0,53H, колено 0,285H (0,53 м), подбородок 0,87H, глаза 0,936H. Ширина плеч (бидельтовидная) 0,26H у мужчин, 0,25H у женщин.
HIP_Z = 0.98; KNEE_Z = 0.53; SH_Z = 1.47; ARM_DEG = 4.0; UA = 0.345; FA = 0.27
SH_X = {False: 0.19, True: 0.183}
def build_rig(fem):
    R = Rig(); sh = SH_X[fem]
    R.add("pelvis", (0, 0.01, HIP_Z), (0, 0.01, HIP_Z + 0.07))
    R.add("spine", (0, 0.0, HIP_Z + 0.07), (0, 0.0, 1.22), "pelvis")
    R.add("chest", (0, 0.0, 1.22), (0, 0.0, 1.49), "spine")
    R.add("neck", (0, 0.02, 1.5), (0, 0.02, 1.6), "chest")
    R.add("head", (0, 0.02, 1.6), (0, 0.02, 1.86), "neck")
    for sd, sg in (("L", 1.0), ("R", -1.0)):
        S = Vector((sg * sh, 0, SH_Z)); d = Vector((sg * math.sin(math.radians(ARM_DEG)), 0, -math.cos(math.radians(ARM_DEG))))
        E = S + d * UA; W = E + d * FA; Hd = W + d * 0.095
        R.add("upperarm." + sd, S, E, "chest"); R.add("forearm." + sd, E, W, "upperarm." + sd); R.add("hand." + sd, W, Hd, "forearm." + sd)
        for fi, (name, off, lens) in enumerate(FINGERS):
            base = Hd + Vector((0, off, 0)) - d * MCP_DROP[name]; prev = "hand." + sd; p = base
            for j, L in enumerate(lens):
                q = p + d * L; R.add("%s%d.%s" % (name, j + 1, sd), p, q, prev); prev = "%s%d.%s" % (name, j + 1, sd); p = q
        hs = 0.9 if fem else 1.0
        tp = Hd - d * 0.06 + Vector((0, -0.03 * hs, 0)) + Vector((-sg, 0, 0)) * 0.004; tdir = (d * 0.55 + Vector((0, -0.62, 0)) + Vector((-sg, 0, 0)) * 0.2).normalized(); prev = "hand." + sd
        for j, L in enumerate((0.03, 0.028, 0.024)):
            nm = "thumb%d.%s" % (j + 1, sd); tq = tp + tdir * L; R.add(nm, tp, tq, prev); prev = nm; tp = tq; tdir = (tdir + Vector((-sg, 0, 0)) * 0.12 + d * 0.02).normalized()
        H = Vector((sg * (0.112 if fem else 0.10), 0, HIP_Z)); K = Vector((H.x, 0.0, KNEE_Z)); A = Vector((H.x, 0.0, 0.07))
        R.add("thigh." + sd, H, K, "pelvis"); R.add("shin." + sd, K, A, "thigh." + sd)
        R.add("foot." + sd, A, (H.x, -0.15, 0.03), "shin." + sd); R.add("toe." + sd, (H.x, -0.15, 0.03), (H.x, -0.25, 0.03), "foot." + sd)
    return R

# пальцы: имя, смещение по Y (вперёд — минус), длины фаланг; большой палец отдельно (см. ниже)
MCP_DROP = {"index": 0.005, "middle": 0.0, "ring": 0.006, "pinky": 0.016}   # смещение сустава к запястью (м): по чертежу кисти
FAN = {"index": 0.07, "middle": 0.0, "ring": -0.05, "pinky": -0.14}            # веер пальцев в покое (рад.)
FINGERS = [("index", -0.027, (0.040, 0.024, 0.019)), ("middle", -0.009, (0.044, 0.027, 0.020)), ("ring", 0.009, (0.040, 0.025, 0.019)), ("pinky", 0.025, (0.032, 0.019, 0.016))]

# ------------------------------------------------------------------ геометрия
class Mesh:
    def __init__(self, name, rig):
        self.name = name; self.bm = bmesh.new(); self.rig = rig; self.dl = self.bm.verts.layers.deform.verify()
        self.gi = {b: i for i, b in enumerate(rig.order)}
    def vert(self, co, w):
        v = self.bm.verts.new(co)
        for b, val in w.items(): v[self.dl][self.gi[b]] = val
        return v
    def face(self, vs, mat):
        try: f = self.bm.faces.new(vs); f.material_index = mat; f.smooth = True; return f
        except ValueError: return None
    def finish(self, parent_rig_obj, subsurf=1):
        me = bpy.data.meshes.new(self.name); self.bm.to_mesh(me); self.bm.free()
        for m in MATS: me.materials.append(MATERIALS[m])
        o = bpy.data.objects.new(self.name, me); bpy.context.scene.collection.objects.link(o)
        for b in self.rig.order: o.vertex_groups.new(name=b)
        o.parent = parent_rig_obj; md = o.modifiers.new("Armature", 'ARMATURE'); md.object = parent_rig_obj
        if subsurf:
            sb = o.modifiers.new("sub", 'SUBSURF'); sb.levels = subsurf; sb.render_levels = subsurf
        return o

def tube(M, pts, rad, wts, mat, seg=20, n=2.4, mats=None, cap=(False, False), flip=False):
    """Трубка по точкам pts; rad[i] = (a, bf, bb, dy): полуширина, глубина вперёд/назад, сдвиг вперёд. wts[i] — веса костей кольца.
    mats[i] — материал на сегменте i→i+1 (по умолчанию mat)."""
    rings = []
    for i, c in enumerate(pts):
        c = Vector(c); a_ = Vector(pts[max(i - 1, 0)]); b_ = Vector(pts[min(i + 1, len(pts) - 1)]); t = (b_ - a_).normalized()
        v = Vector((0, -1, 0)); u = v.cross(t).normalized()
        a, bf, bb, dy = rad[i]; ring = []
        for k in range(seg):
            th = 2 * math.pi * k / seg; cs, sn = math.cos(th), math.sin(th)
            p = c + u * a * sp(cs, n) + v * (dy + (bf if sn > 0 else bb) * sp(sn, n))
            ring.append(M.vert(p, wts[i]))
        rings.append(ring)
    faces = []
    for i in range(len(rings) - 1):
        for k in range(seg):
            f = M.face((rings[i][k], rings[i][(k + 1) % seg], rings[i + 1][(k + 1) % seg], rings[i + 1][k]), (mats[i] if mats else mat))
            if f: faces.append(f)
    for ri, end in ((0, cap[0]), (-1, cap[1])):
        if end:
            ctr = M.vert(sum((Vector(v.co) for v in rings[ri]), Vector()) / seg, wts[ri]); r = rings[ri]
            for k in range(seg):
                f = M.face((r[k], r[(k + 1) % seg], ctr), mat)
                if f: faces.append(f)
    if faces:   # нормали наружу: проверка по первой грани относительно оси трубки
        bmesh.ops.recalc_face_normals(M.bm, faces=faces)
        f0 = faces[len(faces) // 2]; ctr = f0.calc_center_median(); axis = Vector(pts[len(pts) // 2])
        c2 = Vector(pts[min(len(pts) - 1, len(pts) // 2 + 1)]); t = (c2 - axis).normalized(); rel = ctr - axis; rel -= t * rel.dot(t)
        if f0.normal.dot(rel) < 0 != flip: bmesh.ops.reverse_faces(M.bm, faces=faces)
    return rings

# ------------------------------------------------------------------ данные анатомии
KM = [(0.84, 0.15, 0.113, 0.0), (0.93, 0.168, 0.121, 0.0), (0.99, 0.172, 0.122, 0.0), (1.07, 0.162, 0.114, 0.0), (1.15, 0.151, 0.108, 0.0),
      (1.24, 0.153, 0.114, 0.0), (1.31, 0.16, 0.12, 0.004), (1.37, 0.168, 0.128, 0.008), (1.43, 0.174, 0.122, 0.004), (1.475, 0.19, 0.108, 0.0),
      (1.505, 0.186, 0.094, 0.0), (1.535, 0.125, 0.078, 0.0), (1.565, 0.078, 0.064, 0.0), (1.6, 0.056, 0.056, 0.0)]
KF = [(0.84, 0.17, 0.115, 0.0), (0.93, 0.198, 0.128, 0.0), (0.99, 0.2, 0.13, 0.0), (1.07, 0.178, 0.116, 0.0), (1.15, 0.131, 0.098, 0.0),
      (1.24, 0.128, 0.098, 0.002), (1.30, 0.138, 0.112, 0.010), (1.37, 0.146, 0.134, 0.024), (1.42, 0.15, 0.128, 0.016), (1.47, 0.172, 0.104, 0.004),
      (1.50, 0.168, 0.09, 0.0), (1.53, 0.115, 0.074, 0.0), (1.56, 0.07, 0.06, 0.0), (1.6, 0.05, 0.05, 0.0)]
def torso_prof(z, fem):
    K = KF if fem else KM
    if z <= K[0][0]: return K[0][1:]
    for p, q in zip(K, K[1:]):
        if z <= q[0]:
            t = sm(p[0], q[0], z); return tuple(lerp(p[i], q[i], t) for i in (1, 2, 3))
    return K[-1][1:]
def torso_w(z):
    if z >= 1.42: return {"chest": 1.0}
    if z >= 1.25: t = (z - 1.25) / 0.17; return {"chest": t, "spine": 1 - t}
    if z >= 1.08: t = (z - 1.08) / 0.17; return {"spine": t, "pelvis": 1 - t}
    return {"pelvis": 1.0}

def arm_pts(sg, fem, ext=0.0):
    S = Vector((sg * SH_X[fem], 0, SH_Z)); d = Vector((sg * math.sin(math.radians(ARM_DEG)), 0, -math.cos(math.radians(ARM_DEG))))
    return S, d, S + d * UA, S + d * (UA + FA)

def sleeves(M, fem, ease, zone_cuff, tone=1.0):
    ar = 0.9 if fem else 1.0
    for sd, sg in (("L", 1.0), ("R", -1.0)):
        S, d, E, W = arm_pts(sg, fem)
        # плечо: дельтовидная, двуглавая, локоть
        sp_ = [(-0.03, 0.03), (0.0, 0.044), (0.03, 0.05), (0.06, 0.053), (0.12, 0.052), (0.2, 0.047), (0.27, 0.043), (0.345, 0.04)]
        pts = [S + d * s for s, _ in sp_]; rad = [((r + ease) * ar, (r + ease) * ar, (r + ease) * ar, 0.0) for _, r in sp_]
        wt = [{"chest": 0.7, "upperarm." + sd: 0.3}, {"chest": 0.4, "upperarm." + sd: 0.6}, {"chest": 0.15, "upperarm." + sd: 0.85}, {"upperarm." + sd: 1.0}, {"upperarm." + sd: 1.0}, {"upperarm." + sd: 1.0}, {"upperarm." + sd: 0.85, "forearm." + sd: 0.15}, {"upperarm." + sd: 0.5, "forearm." + sd: 0.5}]
        tube(M, pts, rad, wt, mi("m_main"), seg=18, cap=(True, False))
        fa = [(0.0, 0.040), (0.055, 0.043), (0.12, 0.042), (0.19, 0.035), (0.25, 0.03), (0.27, 0.031)]
        pts = [E + d * s for s, _ in fa]; rad = [((r + ease + (0.006 if i == len(fa) - 1 else 0)) * ar, (r + ease + (0.006 if i == len(fa) - 1 else 0)) * ar, (r + ease) * ar, 0.0) for i, (_, r) in enumerate(fa)]
        wt = [{"upperarm." + sd: 0.5, "forearm." + sd: 0.5}] + [{"forearm." + sd: 1.0}] * 4 + [{"forearm." + sd: 0.9, "hand." + sd: 0.1}]
        mats = [mi("m_main")] * 4 + [mi(zone_cuff)]
        tube(M, pts, rad, wt, mi("m_main"), seg=18, mats=mats, cap=(False, False))
        # световозвращающая полоса на рукаве
        s0 = 0.10; pts = [E + d * s for s in (s0, s0 + 0.04)]; r_ = (0.043 + ease + 0.004) * ar
        tube(M, pts, [(r_, r_, r_, 0)] * 2, [{"forearm." + sd: 1.0}] * 2, mi("m_reflect"), seg=18)

def jacket(M, fem, kind, bw):
    """Куртка: торс по сечениям + кокетка/воротник/пояс/полосы по виду спецодежды."""
    z0, z1 = 0.95, 1.58; zs = [z0 + (z1 - z0) * i / 30.0 for i in range(31)]
    pts = []; rad = []; wts = []; mats = []
    for z in zs:
        a, rz, cz = torso_prof(z, fem); e = 0.012
        belly = (0.02 * (bw - 1.0) * sm(1.35, 1.1, z) * sm(0.9, 1.0, z) if bw > 1.1 else 0.0)
        pts.append((0, 0.0, z)); rad.append((a * bw + e, rz + cz + e + belly, rz - cz + e + 0.004 * sm(1.05, 0.95, z), cz + belly * 0.5))
        wts.append(torso_w(z))
    for i in range(len(zs) - 1):
        zc = (zs[i] + zs[i + 1]) / 2
        m = mi("m_main")
        if kind == "itr":
            if zc < 0.998: m = mi("m_zone")                          # жёлтый пояс куртки
            elif 1.395 < zc < 1.44: m = mi("m_reflect")              # полоса по груди и спине
            elif zc > 1.555: m = mi("m_zone")                        # воротник
        else:
            if zc > 1.555: m = mi("m_main")
            elif 1.425 < zc < 1.46: m = mi("m_reflect")
            elif 1.46 <= zc < 1.55: m = mi("m_zone")                 # оранжевая кокетка
        mats.append(m)
    tube(M, pts, rad, wts, mi("m_main"), seg=40, n=2.6, mats=mats)
    # жёлтая кокетка на спине у ИТР: отдельный слой сзади
    if kind == "itr":
        yoke = []
        zs2 = [1.46 + 0.09 * i / 5 for i in range(6)]
        for z in zs2:
            a, rz, cz = torso_prof(z, fem); yoke.append(z)
    return

def trousers(M, fem, kind, bw):
    # таз
    zs = [0.84 + 0.30 * i / 8 for i in range(9)]
    pts = [(0, 0.0, z) for z in zs]; rad = []; wts = [{"pelvis": 1.0}] * len(zs)
    for z in zs:
        a, rz, cz = torso_prof(z, fem); rad.append((a * bw + 0.008, rz + cz + 0.008, rz - cz + 0.012 + 0.014 * sm(1.0, 0.88, z), cz))
    tube(M, pts, rad, wts, mi("m_main"), seg=36, n=2.6)
    ar = 0.92 if fem else 0.95
    for sd, sg in (("L", 1.0), ("R", -1.0)):
        x = sg * (0.112 if fem else 0.10)
        zs = [1.0, 0.94, 0.86, 0.77, 0.67, 0.58, 0.53, 0.49, 0.44, 0.38, 0.30, 0.22, 0.14, 0.09]
        R = [0.100, 0.099, 0.094, 0.086, 0.076, 0.066, 0.060, 0.059, 0.060, 0.058, 0.050, 0.043, 0.041, 0.050]
        dyk = [0.0, 0.0, 0.004, 0.004, 0.0, -0.004, -0.004, -0.006, -0.014, -0.012, -0.006, 0.0, 0.0, 0.0]
        pts = [(x, 0.0, z) for z in zs]; rad = []; wt = []; mats = []
        for z, r, dy in zip(zs, R, dyk):
            e = 0.008
            rad.append(((r + e) * ar, (r + e) * ar + (0.004 if 0.55 < z < 0.86 else 0), (r + e) * ar, dy))
            if z > 0.93: wt.append({"thigh." + sd: 0.6, "pelvis": 0.4})
            elif z > 0.57: wt.append({"thigh." + sd: 1.0})
            elif z > 0.49: t = (0.57 - z) / 0.08; wt.append({"thigh." + sd: 1 - t * 0.5, "shin." + sd: t * 0.5 + 0.0})
            else: wt.append({"shin." + sd: 1.0})
        for i in range(len(zs) - 1):
            zc = (zs[i] + zs[i + 1]) / 2
            mats.append(mi("m_reflect") if (kind != "" and (0.205 < zc < 0.245 or (kind == "itr" and 0.285 < zc < 0.325))) else mi("m_main"))
        tube(M, pts, rad, wt, mi("m_main"), seg=24, mats=mats)

def boots(M, fem):
    """Рабочий ботинок: голенище, подъём на шнуровке, защитный носок, подошва с протектором, каблук."""
    fs = 0.92 if fem else 1.0
    for sd, sg in (("L", 1.0), ("R", -1.0)):
        x = sg * (0.112 if fem else 0.10)
        # голенище
        zs = [0.20, 0.17, 0.13, 0.095, 0.065]
        pts = [(x, 0.02, z) for z in zs]; rad = [(0.049 * fs, 0.05 * fs, 0.052 * fs, 0.0), (0.05 * fs, 0.052 * fs, 0.054 * fs, 0.0), (0.05 * fs, 0.054 * fs, 0.056 * fs, 0.0), (0.052 * fs, 0.058 * fs, 0.058 * fs, 0.0), (0.054 * fs, 0.06 * fs, 0.058 * fs, 0.0)]
        wt = [{"shin." + sd: 1.0}, {"shin." + sd: 1.0}, {"shin." + sd: 0.5, "foot." + sd: 0.5}, {"foot." + sd: 1.0}, {"foot." + sd: 1.0}]
        tube(M, pts, rad, wt, mi("m_boot"), seg=22, mats=[mi("m_boot")] * 4)
        # стопа: сечения вдоль −Y (пятка → носок): (y, полуширина, низ, верх)
        prof = [(0.085, 0.040, 0.012, 0.070), (0.06, 0.046, 0.010, 0.095), (0.02, 0.052, 0.008, 0.105), (-0.03, 0.054, 0.008, 0.088), (-0.08, 0.055, 0.008, 0.072),
                (-0.13, 0.057, 0.008, 0.064), (-0.18, 0.052, 0.008, 0.056), (-0.225, 0.04, 0.010, 0.046), (-0.245, 0.024, 0.012, 0.036)]
        rings = []
        for (y, hw, zb, zt) in prof:
            hw *= fs; ring = []; cz = (zb + zt) / 2; hh = (zt - zb) / 2
            for k in range(22):
                th = 2 * math.pi * k / 22; cs, sn = math.cos(th), math.sin(th)
                px = x + hw * sp(cs, 3.2); pz = cz + hh * sp(sn, 3.0) + 0.0
                ring.append(M.vert((px, y, pz), {"foot." + sd: 1.0 if y > -0.15 else 0.5, "toe." + sd: 0.0 if y > -0.15 else 0.5}))
            rings.append(ring)
        faces = []
        for i in range(len(rings) - 1):
            for k in range(22):
                k2 = (k + 1) % 22; zc = (rings[i][k].co.z + rings[i + 1][k].co.z + rings[i][k2].co.z) / 3
                f = M.face((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]), mi("m_sole") if zc < 0.032 else mi("m_boot"))
                if f: faces.append(f)
        for ring in (rings[0], rings[-1]):
            c = M.vert(sum((Vector(v.co) for v in ring), Vector()) / 22, {"foot." + sd: 1.0})
            for k in range(22):
                f = M.face((ring[k], ring[(k + 1) % 22], c), mi("m_boot"))
                if f: faces.append(f)
        bmesh.ops.recalc_face_normals(M.bm, faces=faces)
        if faces[0].normal.dot(faces[0].calc_center_median() - Vector((x, 0, 0.05))) < 0: bmesh.ops.reverse_faces(M.bm, faces=faces)
        # подошва — выступающая пластина и каблук
        for (y0, y1, hw) in ((-0.24, 0.09, 0.057), ):
            sole = [(y0, hw * 0.7), (-0.19, hw), (-0.05, hw), (0.05, hw * 0.92), (y1, hw * 0.72)]
            vs_t = []; vs_b = []
            for (y, h) in sole:
                vs_t.append((M.vert((x - h * fs, y, 0.020), {"foot." + sd: 1.0}), M.vert((x + h * fs, y, 0.020), {"foot." + sd: 1.0})))
                vs_b.append((M.vert((x - h * fs, y, -0.004), {"foot." + sd: 1.0}), M.vert((x + h * fs, y, -0.004), {"foot." + sd: 1.0})))
            for i in range(len(sole) - 1):
                M.face((vs_t[i][0], vs_t[i][1], vs_t[i + 1][1], vs_t[i + 1][0]), mi("m_sole")); M.face((vs_b[i][1], vs_b[i][0], vs_b[i + 1][0], vs_b[i + 1][1]), mi("m_sole"))
                M.face((vs_t[i][0], vs_t[i + 1][0], vs_b[i + 1][0], vs_b[i][0]), mi("m_sole")); M.face((vs_t[i][1], vs_b[i][1], vs_b[i + 1][1], vs_t[i + 1][1]), mi("m_sole"))
            M.face((vs_t[0][1], vs_t[0][0], vs_b[0][0], vs_b[0][1]), mi("m_sole")); M.face((vs_t[-1][0], vs_t[-1][1], vs_b[-1][1], vs_b[-1][0]), mi("m_sole"))
        # шнуровка: поперечные стяжки по подъёму
        for i in range(5):
            y = -0.075 + i * 0.022; z = 0.105 - 0.015 * (i / 4.0) * 1.6 + 0.0
            pts = [(x - 0.03 * fs, y, z - 0.012), (x + 0.03 * fs, y, z - 0.012)]
            tube(M, [(x - 0.034 * fs, y, 0.083 - i * 0.004), (x + 0.034 * fs, y, 0.083 - i * 0.004)], [(0.0045, 0.0045, 0.0045, 0)] * 2, [{"foot." + sd: 1.0}] * 2, mi("m_lace"), seg=6, cap=(True, True))

def hands(M, fem):
    hs = 0.9 if fem else 1.0
    for sd, sg in (("L", 1.0), ("R", -1.0)):
        S, d, E, W = arm_pts(sg, fem); Hd = W + d * 0.095
        # ладонь: уплощённая трубка от запястья
        pts = [W + d * s for s in (-0.01, 0.02, 0.055, 0.095)]
        rad = [(0.026 * hs, 0.021 * hs, 0.021 * hs, 0), (0.039 * hs, 0.023 * hs, 0.021 * hs, -0.003), (0.043 * hs, 0.019 * hs, 0.017 * hs, -0.002), (0.040 * hs, 0.014 * hs, 0.013 * hs, 0)]
        tube(M, pts, rad, [{"forearm." + sd: 0.5, "hand." + sd: 0.5}] + [{"hand." + sd: 1.0}] * 3, mi("m_skin"), seg=14, cap=(False, True))
        # длинные пальцы со сгибом: расслабленная кисть, пальцы чуть согнуты внутрь
        curl = [0.5, 0.9, 0.75]; inward = Vector((-sg, 0, 0))
        for name, off, lens in FINGERS:
            p = Hd + Vector((0, off, 0)) - d * MCP_DROP[name]; dirv = (d + Vector((sg * FAN[name], 0, 0))).normalized(); jp = []
            for j, L in enumerate(lens):
                bone = "%s%d.%s" % (name, j + 1, sd); q = p + dirv * L; r0 = 0.0092 * hs * (1.0 - 0.1 * j); r1 = 0.0085 * hs * (1.0 - 0.12 * j) if j < 2 else 0.0058 * hs
                tube(M, [p, p + dirv * L * 0.5, q], [(r0, r0, r0, 0), (r0 * 0.98, r0 * 0.98, r0 * 0.98, 0), (r1, r1, r1, 0)], [{bone: 1.0}] * 3, mi("m_skin"), seg=10, cap=(j == 0 and False, j == 2))
                if j == 2:   # ноготь
                    tube(M, [q - dirv * L * 0.55 + Vector((0, -r1 * 0.6, 0)), q + Vector((0, -r1 * 0.6, 0))], [(r1 * 0.9, 0.0012, 0.0012, 0)] * 2, [{bone: 1.0}] * 2, mi("m_nail"), seg=8)
                p = q; dirv = (dirv + inward * curl[j] * (0.55 + 0.1 * off * (-1 if sg > 0 else 1) * 10) + Vector((0, -0.12 * (j + 1) * 0.5, 0))).normalized()
        # большой палец
        p = Hd - d * 0.06 + Vector((0, -0.03 * hs, 0)) + inward * 0.004; dirv = (d * 0.55 + Vector((0, -0.62, 0)) + inward * 0.2).normalized()
        for j, L in enumerate((0.03, 0.028, 0.024)):
            bone = "thumb%d.%s" % (j + 1, sd)
            q = p + dirv * L; r0 = (0.0138 - 0.0012 * j) * hs
            tube(M, [p, p + dirv * L * 0.5, q], [(r0, r0, r0, 0), (r0 * 0.98, r0 * 0.98, r0 * 0.98, 0), (r0 * 0.9, r0 * 0.9, r0 * 0.9, 0)], [{bone: 1.0}] * 3, mi("m_skin"), seg=10, cap=(False, j == 2))
            p = q; dirv = (dirv + inward * 0.12 + d * 0.02).normalized()

def neck_skin(M, fem, nk):
    zs = [1.48, 1.52, 1.56, 1.60, 1.64]; r = (0.05 if fem else 0.056) * nk
    pts = [(0, 0.02, z) for z in zs]; rad = [(r * 1.15, r * 1.1, r * 1.1, 0.0), (r, r, r, 0.0), (r * 0.95, r * 0.95, r * 0.95, 0.0), (r * 0.95, r * 0.95, r * 0.95, 0.0), (r * 0.97, r * 0.97, r * 0.97, 0.0)]
    tube(M, pts, rad, [{"neck": 0.5, "chest": 0.5}, {"neck": 1.0}, {"neck": 1.0}, {"neck": 0.5, "head": 0.5}, {"head": 1.0}], mi("m_skin"), seg=24)

def helmet(M, fem):
    """Каска (СОМЗ-55): эллиптический купол с толщиной стенки 4 мм, ободок, козырёк, рёбра жёсткости, внутренняя подвеска. Крепится к кости head."""
    z0 = EYE + 0.034; cy = 0.012; tilt = math.radians(-6.0)
    prof = [(0.118, -0.012), (0.122, 0.008), (0.120, 0.034), (0.113, 0.062), (0.101, 0.088), (0.080, 0.109), (0.051, 0.122), (0.020, 0.128), (0.0, 0.129)]
    mx = Matrix.Rotation(tilt, 4, 'X')
    def T(p): v = mx @ Vector(p); return v + Vector((0, cy, z0))
    outer = []; inner = []
    for (r, h) in prof:
        seg = 40; ro = []; ri = []
        for k in range(seg):
            th = 2 * math.pi * k / seg; cs, sn = math.cos(th), math.sin(th)
            ro.append(M.vert(T((r * 0.88 * cs, -r * 1.06 * sn, h)), {"head": 1.0}))
            ri.append(M.vert(T(((r - 0.004) * 0.88 * cs, -(r - 0.004) * 1.06 * sn, h - 0.003)), {"head": 1.0}))
        outer.append(ro); inner.append(ri)
    faces = []
    for rings in (outer, inner):
        for i in range(len(rings) - 1):
            for k in range(40):
                f = M.face((rings[i][k], rings[i][(k + 1) % 40], rings[i + 1][(k + 1) % 40], rings[i + 1][k]), mi("m_helmet"))
                if f: faces.append(f)
    for k in range(40):   # кромка (толщина стенки) внизу
        f = M.face((outer[0][k], outer[0][(k + 1) % 40], inner[0][(k + 1) % 40], inner[0][k]), mi("m_helmet"))
        if f: faces.append(f)
    # купол замкнут вершиной; нормали: внешний слой наружу, внутренний внутрь
    n_out = len(outer) - 1
    f_out = faces[: n_out * 40]; f_in = faces[n_out * 40: 2 * n_out * 40]
    bmesh.ops.recalc_face_normals(M.bm, faces=f_out)
    if f_out[20].normal.dot(f_out[20].calc_center_median() - Vector((0, cy, z0))) < 0: bmesh.ops.reverse_faces(M.bm, faces=f_out)
    bmesh.ops.recalc_face_normals(M.bm, faces=f_in)
    if f_in[20].normal.dot(f_in[20].calc_center_median() - Vector((0, cy, z0))) > 0: bmesh.ops.reverse_faces(M.bm, faces=f_in)
    # козырёк: уплощённый эллипсоид впереди
    vs = []
    for i in range(6):
        v_ = math.pi * i / 5
        row = []
        for k in range(20):
            th = 2 * math.pi * k / 20
            row.append(M.vert(T((0.105 * math.sin(v_) * math.cos(th), -(0.07 + 0.085 * math.sin(v_) * math.sin(th) + (0.0 if True else 0)) - 0.03, -0.012 + 0.006 * math.cos(v_))), {"head": 1.0}))
        vs.append(row)
    brim = []
    for i in range(5):
        for k in range(20):
            f = M.face((vs[i][k], vs[i][(k + 1) % 20], vs[i + 1][(k + 1) % 20], vs[i + 1][k]), mi("m_helmet"))
            if f: brim.append(f)
    if brim:
        bmesh.ops.recalc_face_normals(M.bm, faces=brim)
    # рёбра жёсткости
    for off in (-0.03, 0.0, 0.03):
        pts = []
        for q in range(11):
            a = lerp(-1.32, 1.32, q / 10.0); pts.append(T((off, -math.sin(a) * 0.12 * 1.06, math.cos(a) * 0.126 * (0.93 if off else 1.0) + 0.001)))
        tube(M, pts, [(0.0055, 0.0055, 0.0055, 0)] * 11, [{"head": 1.0}] * 11, mi("m_helmet"), seg=6)
    # подвеска: оголовье и четыре ленты
    band = [T((0.088 * math.cos(th), -0.1 * math.sin(th), 0.002)) for th in [2 * math.pi * k / 24 for k in range(24)]]
    tube(M, band + [band[0]], [(0.006, 0.006, 0.006, 0)] * 25, [{"head": 1.0}] * 25, mi("m_lace"), seg=6)

MATERIALS = {}
def make_materials():
    for m in MATS:
        mt = bpy.data.materials.new(m); mt.use_nodes = True; b = mt.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = (*lin(COLORS[m]), 1.0); b.inputs["Roughness"].default_value = ROUGH[m]
        MATERIALS[m] = mt

def build(sex, kind="itr", bw=1.0, nk=1.0, helmet_on=True):
    bpy.ops.wm.read_factory_settings(use_empty=True); make_materials()
    fem = sex == "female"; rig = build_rig(fem)
    arm = bpy.data.armatures.new("Armature"); ao = bpy.data.objects.new("Armature", arm); bpy.context.scene.collection.objects.link(ao)
    bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT')
    for name in rig.order:
        h, t, par = rig.bones[name]; b = arm.edit_bones.new(name); b.head = h; b.tail = t
        if par: b.parent = arm.edit_bones[par]
    bpy.ops.object.mode_set(mode='OBJECT')
    M = Mesh("body", rig)
    jacket(M, fem, kind, bw); sleeves(M, fem, 0.011, "m_zone" if kind == "itr" else "m_main"); trousers(M, fem, kind, bw)
    boots(M, fem); hands(M, fem)   # шею даёт голова (GLB): единая кожа без стыка
    if helmet_on: helmet(M, fem)
    M.finish(ao, subsurf=1)
    return ao

def render_test(path, ao):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.device = 'CPU'
    sc.render.resolution_x = 1400; sc.render.resolution_y = 900
    w = bpy.data.worlds.new("w"); w.use_nodes = True; sc.world = w; w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.5, 0.55, 0.62, 1.0)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 60
    for nm, loc, e in (("k", (-2.5, -3.5, 3.0), 600), ("f", (3, -2.5, 1.2), 250), ("r", (0, 3.5, 3), 300)):
        l = bpy.data.lights.new(nm, 'AREA'); l.energy = e; l.size = 2.0; o = bpy.data.objects.new(nm, l); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector((0, 0, 0.9)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, 0))
    for nm, pos, tg in (("front", (0.0, -5.6, 1.0), (0, 0, 0.93)), ("side", (5.6, 0.0, 1.0), (0, 0, 0.93)), ("upper", (1.1, -1.9, 1.35), (0.1, 0, 1.2)), ("hand", (0.75, -0.8, 0.95), (0.23, 0, 0.84))):
        cam.location = pos; cam.rotation_euler = (Vector(tg) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = path.replace(".png", "_%s.png" % nm); bpy.ops.render.render(write_still=True)

# цели (м) для роста 1,86: ширина силуэта вместе с руками и одеждой (ANSUR II + 0,03 м запас на одежду), глубина корпуса
TARGET = {False: {1.50: ("плечи (бидельтовидная)", 0.52), 1.37: ("грудь вместе с руками", 0.50), 1.15: ("талия вместе с руками", 0.45), 0.99: ("таз (вертелы)", 0.41)},
          True: {1.50: ("плечи (бидельтовидная)", 0.48), 1.37: ("грудь вместе с руками", 0.46), 1.15: ("талия вместе с руками", 0.39), 0.99: ("таз (вертелы)", 0.43)}}
def measure(sex):
    dg = bpy.context.evaluated_depsgraph_get(); o = bpy.data.objects["body"].evaluated_get(dg); me = o.to_mesh()
    vs = [(v.co.x, v.co.y, v.co.z) for v in me.vertices]; o.to_mesh_clear()
    for z, (nm, tgt) in sorted(TARGET[sex == "female"].items(), reverse=True):
        band = [v for v in vs if abs(v[2] - z) < 0.012 and (z > 1.2 or abs(v[0]) < 0.3)]
        w = max(v[0] for v in band) - min(v[0] for v in band)
        print("  %-26s z=%.2f  модель %.3f м   цель %.3f м   %+.0f мм" % (nm, z, w, tgt, (w - tgt) * 1000))

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sexes = [a for a in args if a in ("male", "female")] or ["male", "female"]
    for sex in sexes:
        for kind in ("itr", "work"):
            ao = build(sex, kind)
            if "--measure" in sys.argv and kind == "itr": print(sex); measure(sex)
            if "--render" in sys.argv and kind == "itr": render_test(os.path.join(ROOT, "shots/faces/body_%s.png" % sex), ao)
            os.makedirs(OUT, exist_ok=True)
            path = os.path.join(OUT, "%s_%s.glb" % (sex, kind))
            bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_apply=True, export_yup=True, export_skins=True)
            print("ГОТОВО", sex, kind, "костей:", len(ao.data.bones), "размер:", os.path.getsize(path) // 1024, "КБ")
