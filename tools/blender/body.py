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

MATS = ["m_main", "m_zone", "m_yoke", "m_reflect", "m_skin", "m_boot", "m_sole", "m_helmet", "m_lace", "m_nail", "m_logo_bg", "m_logo_fg",
        "m_lunula", "m_nail_tip", "m_metal", "m_sole2", "m_stitch", "m_lining", "m_helmet_in"]
COLORS = {"m_main": (0.07, 0.27, 0.2), "m_zone": (0.96, 0.76, 0.05), "m_yoke": (0.07, 0.27, 0.2), "m_reflect": (0.84, 0.85, 0.86), "m_skin": (0.8, 0.62, 0.5),
          "m_boot": (0.035, 0.035, 0.037), "m_sole": (0.03, 0.03, 0.03), "m_helmet": (0.95, 0.95, 0.95), "m_lace": (0.02, 0.02, 0.02), "m_nail": (0.85, 0.7, 0.65), "m_logo_bg": (0.94, 0.95, 0.96), "m_logo_fg": (0.04, 0.13, 0.44),
          "m_lunula": (0.93, 0.82, 0.78), "m_nail_tip": (0.95, 0.93, 0.88), "m_metal": (0.16, 0.16, 0.17),
          "m_sole2": (0.30, 0.30, 0.31), "m_stitch": (0.78, 0.78, 0.74), "m_lining": (0.45, 0.45, 0.46), "m_helmet_in": (0.07, 0.07, 0.075)}
ROUGH = {"m_main": 0.85, "m_zone": 0.8, "m_yoke": 0.85, "m_reflect": 0.3, "m_skin": 0.55, "m_boot": 0.5, "m_sole": 0.9, "m_helmet": 0.3, "m_lace": 0.8, "m_nail": 0.3, "m_logo_bg": 0.6, "m_logo_fg": 0.5, "m_lunula": 0.35, "m_nail_tip": 0.45, "m_metal": 0.4, "m_sole2": 0.9, "m_stitch": 0.8, "m_lining": 0.9, "m_helmet_in": 0.85}
def mi(name): return MATS.index(name)

def lin(c): return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c)

# ------------------------------------------------------------------ скелет
class Rig:
    def __init__(self): self.bones = {}; self.order = []
    def add(self, name, head, tail, parent=None):
        self.bones[name] = (Vector(head), Vector(tail), parent); self.order.append(name)

# Пропорции по антропометрии (Drillis–Contini 1966; ANSUR II), рост модели 1,86 м: акромион 0,818H, локоть 0,63H, запястье 0,485H,
# большой вертел/тазобедренный сустав 0,53H, колено 0,285H (0,53 м), подбородок 0,87H, глаза 0,936H. Ширина плеч (бидельтовидная) 0,26H у мужчин, 0,25H у женщин.
HIP_Z = 0.98; KNEE_Z = 0.53; SH_Z = 1.46; SH_ZF = 1.445; ARM_DEG = 4.0; UA = 0.345; FA = 0.27
SH_X = {False: 0.19, True: 0.183}
LEG_X = {False: (0.100, 0.088, 0.098), True: (0.094, 0.074, 0.068)}   # ось ноги по x: бедро, колено, щиколотка (по чертежам: бёдра и колени вплотную)
FEM_LEG = [(1.0, 0.094, 0.098), (0.94, 0.094, 0.098), (0.86, 0.094, 0.097), (0.77, 0.092, 0.089), (0.67, 0.088, 0.081), (0.58, 0.080, 0.071),
           (0.53, 0.074, 0.066), (0.49, 0.074, 0.064), (0.44, 0.075, 0.065), (0.38, 0.075, 0.064), (0.30, 0.072, 0.054), (0.22, 0.069, 0.046),
           (0.14, 0.067, 0.042), (0.075, 0.068, 0.052)]
def leg_x(fem, z):
    if fem:
        for (z0, c0, _), (z1, c1, _) in zip(FEM_LEG, FEM_LEG[1:]):
            if z >= z1: return lerp(c1, c0, (z - z1) / (z0 - z1))
        return FEM_LEG[-1][1]
    h, k, a = LEG_X[fem]
    if z >= HIP_Z: return h
    if z >= KNEE_Z: return lerp(k, h, (z - KNEE_Z) / (HIP_Z - KNEE_Z))
    return lerp(a, k, max(0.0, (z - 0.07) / (KNEE_Z - 0.07)))
def build_rig(fem):
    R = Rig(); sh = SH_X[fem]
    R.add("pelvis", (0, 0.01, HIP_Z), (0, 0.01, HIP_Z + 0.07))
    R.add("spine", (0, 0.0, HIP_Z + 0.07), (0, 0.0, 1.22), "pelvis")
    R.add("chest", (0, 0.0, 1.22), (0, 0.0, 1.49), "spine")
    R.add("neck", (0, 0.02, 1.5), (0, 0.02, 1.6), "chest")
    R.add("head", (0, 0.02, 1.6), (0, 0.02, 1.86), "neck")
    # «мягкие» кости (вторичное движение мягких тканей под одеждой: грудь, живот, ягодицы) — пружины считаются в игре
    R.add("soft_chest", (0, -0.10, 1.34), (0, -0.15, 1.34), "chest")
    R.add("soft_belly", (0, -0.10, 1.08), (0, -0.15, 1.08), "spine")
    R.add("soft_glute.L", (0.075, 0.08, 0.87), (0.075, 0.13, 0.87), "pelvis")
    R.add("soft_glute.R", (-0.075, 0.08, 0.87), (-0.075, 0.13, 0.87), "pelvis")
    for sd, sg in (("L", 1.0), ("R", -1.0)):
        S = Vector((sg * sh, 0, SH_ZF if fem else SH_Z)); d = Vector((sg * math.sin(math.radians(ARM_DEG)), 0, -math.cos(math.radians(ARM_DEG))))
        E = S + d * UA; W = E + d * FA; Hd = W + d * PALM_L
        R.add("upperarm." + sd, S, E, "chest"); R.add("forearm." + sd, E, W, "upperarm." + sd); R.add("hand." + sd, W, Hd, "forearm." + sd)
        for fi, (name, off, lens) in enumerate(FINGERS):
            base = Hd + Vector((0, off, 0)) - d * MCP_DROP[name]; prev = "hand." + sd; p = base
            for j, L in enumerate(lens):
                q = p + d * L; R.add("%s%d.%s" % (name, j + 1, sd), p, q, prev); prev = "%s%d.%s" % (name, j + 1, sd); p = q
        hs = 0.9 if fem else 1.0
        tp = THUMB_ROOT(Hd, d, Vector((-sg, 0, 0)), hs); tdir = THUMB_DIR(d, Vector((-sg, 0, 0))); prev = "hand." + sd
        for j, L in enumerate(THUMB_L):
            nm = "thumb%d.%s" % (j + 1, sd); tq = tp + tdir * L; R.add(nm, tp, tq, prev); prev = nm; tp = tq; tdir = (tdir + Vector((-sg, 0, 0)) * 0.12 + d * 0.02).normalized()
        H = Vector((sg * LEG_X[fem][0], 0, HIP_Z)); K = Vector((sg * LEG_X[fem][1], 0.0, KNEE_Z)); A = Vector((sg * LEG_X[fem][2], 0.0, 0.07))
        R.add("thigh." + sd, H, K, "pelvis"); R.add("shin." + sd, K, A, "thigh." + sd)
        R.add("foot." + sd, A, (A.x, -0.15, 0.03), "shin." + sd); R.add("toe." + sd, (A.x, -0.15, 0.03), (A.x, -0.25, 0.03), "foot." + sd)
    return R

# пальцы: имя, смещение по Y (вперёд — минус), длины фаланг; большой палец отдельно (см. ниже)
PALM_L = 0.095 * 0.82   # длина ладони (запястье → костяшки): укорочена по замечанию — кисть выглядела вытянутой
FING_K = 0.78           # пальцы короче (по замечанию «как у пришельцев») и относительно толще
MCP_DROP = {"index": 0.005, "middle": 0.0, "ring": 0.006, "pinky": 0.016}   # смещение сустава к запястью (м): по чертежу кисти
FAN = {"index": 0.07, "middle": 0.0, "ring": -0.05, "pinky": -0.14}            # веер пальцев в покое (рад.)
THUMB_L = (0.014, 0.013, 0.011)   # фаланги большого пальца (укорочены вдвое по замечанию: прежние 0,028/0,026/0,022 м)
def THUMB_DIR(d, inward):
    """Направление большого пальца в покое: прижат к кисти (≈22° от оси кисти вперёд), а не отставлен под прямым углом —
    тогда в игре для сгиба хватает малых поворотов и основание пальца не выходит из ладони (без дыры у запястья)."""
    return (d * 0.85 + Vector((0, -0.35, 0)) + inward * 0.2).normalized()
def THUMB_ROOT(Hd, d, inward, hs):
    """Корень большого пальца: внутри ладони (глубже к её середине), чтобы начало трубки пальца не выходило наружу у запястья щелью."""
    return Hd - d * 0.052 * PALM_L / 0.095 + Vector((0, -0.022 * hs, 0)) + inward * 0.006
FINGERS = [(n, o, tuple(L * FING_K for L in ls)) for n, o, ls in [("index", -0.027, (0.043, 0.026, 0.021)), ("middle", -0.009, (0.048, 0.029, 0.022)), ("ring", 0.009, (0.043, 0.027, 0.021)), ("pinky", 0.025, (0.034, 0.020, 0.017))]]

# ------------------------------------------------------------------ геометрия
class Mesh:
    def __init__(self, name, rig):
        self.name = name; self.bm = bmesh.new(); self.rig = rig; self.dl = self.bm.verts.layers.deform.verify()
        self.uvl = self.bm.loops.layers.uv.verify()        # развёртка: ткань и кожа ложатся по UV без искажений (м — 1:1)
        self.gi = {b: i for i, b in enumerate(rig.order)}
    def vert(self, co, w):
        v = self.bm.verts.new(co)
        for b, val in w.items(): v[self.dl][self.gi[b]] = val
        return v
    def face(self, vs, mat, uvs=None):
        try: f = self.bm.faces.new(vs); f.material_index = mat; f.smooth = True
        except ValueError: return None
        if uvs:
            for lp, uv in zip(f.loops, uvs): lp[self.uvl].uv = uv
        return f
    def finish(self, parent_rig_obj, subsurf=1):
        me = bpy.data.meshes.new(self.name); self.bm.to_mesh(me); self.bm.free()
        if len(me.color_attributes):                      # цвет вершин (параметры ткани) — активный и для экспорта
            me.color_attributes.active_color = me.color_attributes[0]; me.color_attributes.render_color_index = 0
        for m in MATS: me.materials.append(MATERIALS[m])
        o = bpy.data.objects.new(self.name, me); bpy.context.scene.collection.objects.link(o)
        for b in self.rig.order: o.vertex_groups.new(name=b)
        o.parent = parent_rig_obj; md = o.modifiers.new("Armature", 'ARMATURE'); md.object = parent_rig_obj
        if subsurf:
            sb = o.modifiers.new("sub", 'SUBSURF'); sb.levels = subsurf; sb.render_levels = subsurf
        return o

def densify(pts, rad, wts, mats, step):
    """Уплотнение трубки: между заданными кольцами — промежуточные с шагом step (м); радиусы и веса костей — линейно."""
    P = [Vector(q) for q in pts]; op = [P[0]]; orad = [tuple(rad[0])]; ow = [dict(wts[0])]; om = []
    for i in range(len(P) - 1):
        m = max(1, int(math.ceil((P[i + 1] - P[i]).length / step)))
        for k in range(1, m + 1):
            t = k / m; op.append(P[i].lerp(P[i + 1], t)); orad.append(tuple(lerp(x, y, t) for x, y in zip(rad[i], rad[i + 1])))
            w = {}
            for b_ in set(wts[i]) | set(wts[i + 1]):
                val = lerp(wts[i].get(b_, 0.0), wts[i + 1].get(b_, 0.0), t)
                if val > 0.001: w[b_] = val
            ow.append(w); om.append(mats[i] if mats else None)
    return op, orad, ow, (om if mats else None)

def fnoise(x, y, s=0.0):
    """Гладкий детерминированный шум (сумма синусов) для неровности складок ткани."""
    return math.sin(x * 1.7 + s * 3.1 + math.sin(y * 1.3 + s)) * 0.5 + math.sin(y * 2.3 - x * 0.7 + s * 1.7) * 0.3 + math.sin((x + y) * 3.1 + s * 5.3) * 0.2

def tube(M, pts, rad, wts, mat, seg=20, n=2.4, mats=None, cap=(False, False), flip=False, step=None, fold=None):
    """Трубка по точкам pts; rad[i] = (a, bf, bb, dy): полуширина, глубина вперёд/назад, сдвиг вперёд. wts[i] — веса костей кольца.
    mats[i] — материал на сегменте i→i+1 (по умолчанию mat). step — уплотнение колец (м); fold(s, th, p) — смещение ткани
    по радиусу (м) в точке p: складки; s — длина вдоль трубки от начала, th — угол кольца (sin>0 — перед).
    Развёртка: U — по окружности в метрах, V — вдоль трубки в метрах (масштаб 1:1 для текстуры ткани)."""
    if step: pts, rad, wts, mats = densify(pts, rad, wts, mats, step)
    rings = []; svals = [0.0]
    for i in range(1, len(pts)): svals.append(svals[-1] + (Vector(pts[i]) - Vector(pts[i - 1])).length)
    circ = []
    for i, c in enumerate(pts):
        c = Vector(c); a_ = Vector(pts[max(i - 1, 0)]); b_ = Vector(pts[min(i + 1, len(pts) - 1)]); t = (b_ - a_).normalized()
        v = Vector((0, -1, 0)); u = v.cross(t).normalized()
        a, bf, bb, dy = rad[i]; ring = []
        for k in range(seg):
            th = 2 * math.pi * k / seg; cs, sn = math.cos(th), math.sin(th)
            p = c + u * a * sp(cs, n) + v * (dy + (bf if sn > 0 else bb) * sp(sn, n))
            if fold:
                rd = p - (c + v * dy); rd = rd.normalized() if rd.length > 1e-7 else u
                p = p + rd * fold(svals[i], th, p)
            ring.append(M.vert(p, wts[i]))
        rings.append(ring); circ.append(math.pi * (a + (bf + bb) * 0.5))
    C = sum(circ) / len(circ)
    faces = []
    for i in range(len(rings) - 1):
        for k in range(seg):
            u0 = C * k / seg; u1 = C * (k + 1) / seg
            f = M.face((rings[i][k], rings[i][(k + 1) % seg], rings[i + 1][(k + 1) % seg], rings[i + 1][k]), (mats[i] if mats else mat),
                       ((u0, svals[i]), (u1, svals[i]), (u1, svals[i + 1]), (u0, svals[i + 1])))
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
# половина ширины корпуса (без рук) по высоте: мужчина — чертёж «А» (контур, вид спереди), женщина — трёхмерный чертёж (рост 1,86 м, запас на одежду 1,2 см)
KM = [(0.84, 0.158, 0.113, 0.0), (0.93, 0.17, 0.121, 0.0), (0.99, 0.166, 0.122, 0.0), (1.07, 0.152, 0.114, 0.0), (1.15, 0.143, 0.108, 0.0),
      (1.24, 0.138, 0.114, 0.0), (1.31, 0.15, 0.12, 0.004), (1.37, 0.158, 0.128, 0.008), (1.43, 0.166, 0.122, 0.004), (1.475, 0.19, 0.108, 0.0),
      (1.505, 0.186, 0.094, 0.0), (1.535, 0.125, 0.078, 0.0), (1.565, 0.078, 0.064, 0.0), (1.6, 0.056, 0.056, 0.0)]
KF = [(0.84, 0.18, 0.118, -0.006), (0.93, 0.188, 0.14, -0.014), (0.99, 0.17, 0.134, -0.010), (1.07, 0.153, 0.116, -0.004), (1.15, 0.127, 0.098, 0.0),
      (1.23, 0.1145, 0.096, 0.004), (1.30, 0.128, 0.114, 0.012), (1.37, 0.14, 0.136, 0.028), (1.42, 0.148, 0.13, 0.018), (1.465, 0.172, 0.108, 0.006),
      (1.495, 0.176, 0.094, 0.0), (1.52, 0.158, 0.08, 0.0), (1.55, 0.104, 0.068, 0.0), (1.575, 0.064, 0.058, 0.0), (1.6, 0.05, 0.05, 0.0)]
HIP_NEED = {False: 0.190, True: 0.204}   # полуширина куртки на бёдрах; у мужчин таз узкий, куртка висит прямо (верх штанин сужен под неё)
def hip_cover(A, z, fem):
    """Куртка не уже штанин: ниже талии полуширина плавно (от z 1,12 к 1,0) доводится до HIP_NEED — иначе верх штанин торчит
    из-под куртки по бокам плоскими «крыльями» с углами."""
    return A + max(0.0, HIP_NEED[fem] - A) * (sm(1.28, 1.0, z) if not fem else sm(1.12, 1.0, z))   # у мужчин переход длинный — без «талии»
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

# ------------------------------------------------------------------ складки ткани (по фото спецодежды: гармошка на сгибах,
# присборка над поясом и над ботинком, косые заломы у подмышек и в паху, свободное свисание). Смещение — по нормали, метры.
def fold_torso(p, seed=0.0):
    x, y, z = p.x, p.y, p.z
    ph = math.atan2(-y, x)                                          # +π/2 — перед, −π/2 — спина
    fr = max(0.0, math.sin(ph)); bk = max(0.0, -math.sin(ph)); sd = abs(math.cos(ph))
    off = 0.0
    e = sm(0.975, 1.005, z) * (1.0 - sm(1.07, 1.15, z))              # над поясом: ткань присборена по бокам и на спине
    r = math.sin(2 * math.pi * z / 0.031 + 2.0 * fnoise(ph * 3.0, z * 20, seed))
    off += 0.0027 * e * (0.3 + 0.7 * max(sd, bk)) * (r * 0.8 - 0.3)
    e2 = sm(1.0, 1.06, z) * (1.0 - sm(1.3, 1.4, z))                  # спереди ткань свисает от груди вертикальными заломами
    off += 0.0015 * e2 * fr * (math.sin(ph * 15 + 1.5 * fnoise(z * 7, ph * 2, seed + 1)) * 0.8 - 0.2)
    e3 = math.exp(-((z - 1.39) / 0.05) ** 2) * sd ** 2               # подмышки: косые складки
    off += 0.0022 * e3 * (math.sin(2 * math.pi * z / 0.036 + ph * 3.0) * 0.8 - 0.25)
    e4 = sm(1.2, 1.3, z) * (1.0 - sm(1.4, 1.46, z)) * bk              # спина: натяжение между лопатками
    off += 0.0012 * e4 * (math.sin(ph * 9 + z * 40) * 0.7 - 0.2)
    return off + 0.0005 * fnoise(ph * 9, z * 60, seed + 2)          # неровность полотна

def fold_sleeve(sg, seed, upper):
    """Рукав: гармошка у локтя (сильнее на внутреннем сгибе), косые заломы у подмышки, присборка над манжетой.
    На стыке плеча и предплечья смещение 0 — трубки смыкаются без щели."""
    L = 0.375
    def f(s, th, p):
        fr = max(0.0, math.sin(th)); inner = max(0.0, -sg * math.cos(th))
        de = (L - s) if upper else s                                 # расстояние до локтя вдоль рукава
        g = math.exp(-((de - 0.035) / 0.05) ** 2) * sm(0.0, 0.012, de)
        r = math.sin(2 * math.pi * s / 0.027 + 1.2 * th + 1.4 * fnoise(s * 30, th * 2, seed))
        off = 0.0034 * g * (0.4 + 0.6 * fr) * (r * 0.75 - 0.2)
        if upper:
            ga = math.exp(-((s - 0.07) / 0.05) ** 2) * inner ** 1.5
            off += 0.0022 * ga * (math.sin(2 * math.pi * (s / 0.045 + th * 0.45)) * 0.8 - 0.25)
        else:
            gc = sm(0.165, 0.215, s) * (1.0 - sm(0.245, 0.262, s))
            off += 0.0026 * gc * (math.sin(2 * math.pi * s / 0.019 + 1.8 * fnoise(th * 2.2, s * 25, seed + 2)) * 0.85 + 0.15)
        return off + 0.0006 * fnoise(s * 70, th * 5, seed + 3) * sm(0.0, 0.01, de)
    return f

def fold_leg(sg, seed):
    """Брючина: гармошка над ботинком (только наружу — ботинок не проступает), поперечные складки под коленом,
    веерные заломы в паху, свободное свисание по бедру и голени."""
    def f(s, th, p):
        z = p.z; fr = max(0.0, math.sin(th)); bk = max(0.0, -math.sin(th)); inner = max(0.0, -sg * math.cos(th))
        off = 0.0
        e = sm(0.07, 0.095, z) * (1.0 - sm(0.2, 0.27, z))
        off += 0.0036 * e * (math.sin(2 * math.pi * z / 0.024 + 1.7 * fnoise(th * 2.4, z * 30, seed)) * 0.5 + 0.5)
        ek = math.exp(-((z - 0.515) / 0.05) ** 2) * bk ** 1.2
        off += 0.0026 * ek * (math.sin(2 * math.pi * z / 0.022 + th * 1.3) * 0.8 - 0.2)
        ec = math.exp(-((z - 0.85) / 0.05) ** 2) * fr * (0.3 + 0.7 * inner)
        off += 0.002 * ec * (math.sin(2 * math.pi * (z / 0.03 - th * 0.22)) * 0.8 - 0.2)
        ed = sm(0.27, 0.35, z) * (1.0 - sm(0.75, 0.85, z))
        off += 0.0012 * ed * math.sin(th * 5 + fnoise(z * 6, th, seed + 1) * 2.0)
        return off + 0.0005 * fnoise(th * 7, z * 60, seed + 2) * sm(0.2, 0.3, z)
    return f

def arm_pts(sg, fem, ext=0.0):
    S = Vector((sg * SH_X[fem], 0, SH_ZF if fem else SH_Z)); d = Vector((sg * math.sin(math.radians(ARM_DEG)), 0, -math.cos(math.radians(ARM_DEG))))
    return S, d, S + d * UA, S + d * (UA + FA)

def sleeves(M, fem, ease, zone_cuff, tone=1.0):
    ar = 0.9 if fem else 1.0
    for sd, sg in (("L", 1.0), ("R", -1.0)):
        S, d, E, W = arm_pts(sg, fem)
        # плечо: дельтовидная, двуглавая, локоть
        sp_ = [(-0.03, 0.026), (0.0, 0.04), (0.03, 0.049), (0.06, 0.053), (0.12, 0.052), (0.2, 0.047), (0.27, 0.043), (0.345, 0.04)]
        pts = [S + d * s for s, _ in sp_]; rad = [((r + ease) * ar, (r + ease) * ar, (r + ease) * ar, 0.0) for _, r in sp_]
        wt = [{"chest": 0.7, "upperarm." + sd: 0.3}, {"chest": 0.4, "upperarm." + sd: 0.6}, {"chest": 0.15, "upperarm." + sd: 0.85}, {"upperarm." + sd: 1.0}, {"upperarm." + sd: 1.0}, {"upperarm." + sd: 1.0}, {"upperarm." + sd: 0.85, "forearm." + sd: 0.15}, {"upperarm." + sd: 0.5, "forearm." + sd: 0.5}]
        tube(M, pts, rad, wt, mi("m_main"), seg=32, cap=(True, False), mats=([mi("m_main")] * 4 + [mi("m_reflect")] + [mi("m_main")] * 2) if zone_cuff == "m_zone" else None,
             step=0.006, fold=fold_sleeve(sg, 1.0 + sg, True))
        fa = [(0.0, 0.040), (0.055, 0.043), (0.12, 0.042), (0.19, 0.035), (0.25, 0.03), (0.27, 0.031)]
        pts = [E + d * s for s, _ in fa]; rad = [((r + ease + (0.006 if i == len(fa) - 1 else 0)) * ar, (r + ease + (0.006 if i == len(fa) - 1 else 0)) * ar, (r + ease) * ar, 0.0) for i, (_, r) in enumerate(fa)]
        wt = [{"upperarm." + sd: 0.5, "forearm." + sd: 0.5}] + [{"forearm." + sd: 1.0}] * 4 + [{"forearm." + sd: 0.9, "hand." + sd: 0.1}]
        mats = [mi("m_main")] * 4 + [mi(zone_cuff)]
        tube(M, pts, rad, wt, mi("m_main"), seg=32, mats=mats, cap=(False, False), step=0.006, fold=fold_sleeve(sg, 1.0 + sg, False))
        # световозвращающая полоса на рукаве
        s0 = 0.10; pts = [E + d * s for s in (s0, s0 + 0.04)]; r_ = (0.043 + ease + 0.004) * ar
        tube(M, pts, [(r_, r_, r_, 0)] * 2, [{"forearm." + sd: 1.0}] * 2, mi("m_reflect"), seg=32)


def surf_patch(M, surf, wfun, z0, z1, t0, t1, mat, lift=0.003, nz=6, nt=12):
    """Накладная деталь одежды (карман, клапан, полоса, вставка) на поверхности: surf(z, th) → (точка, наружная нормаль).
    Угол th отсчитывается от +X; спереди th = π/2, сзади 3π/2. Деталь приподнята на lift (м) и повторяет кривизну ткани."""
    rows = []
    for i in range(nz + 1):
        z = lerp(z0, z1, i / nz); row = []
        for j in range(nt + 1):
            th = lerp(t0, t1, j / nt); pnt, nrm = surf(z, th)
            row.append(M.vert(pnt + nrm * lift, wfun(z)))
        rows.append(row)
    faces = []
    for i in range(nz):
        for j in range(nt):
            q = (rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j])
            uv = [((w.co.x - w.co.y) * 0.7071, w.co.z) for w in q]       # развёртка по месту (метры): ткань детали в масштабе основной
            f = M.face(q, mi(mat), uv)
            if f: faces.append(f)
    if faces:
        # лицевая сторона — наружу: голосование всех граней по нормали поверхности под каждой (у кольцевых лент и поясов
        # прежняя проверка по одной грани сравнивала с нормалью на противоположной стороне кольца — лента выворачивалась
        # наизнанку и в игре (с отсечением задних граней) пропадала)
        bmesh.ops.recalc_face_normals(M.bm, faces=faces)
        vote = 0.0
        for i in range(nz):
            for j in range(nt):
                f = next((ff for ff in faces if ff.is_valid and rows[i][j] in ff.verts and rows[i + 1][j + 1] in ff.verts), None)
                if f is None: continue
                _, nn = surf(lerp(z0, z1, (i + 0.5) / nz), lerp(t0, t1, (j + 0.5) / nt))
                f.normal_update(); vote += 1.0 if f.normal.dot(nn) > 0 else -1.0
        if vote < 0: bmesh.ops.reverse_faces(M.bm, faces=faces)

def torso_surf(fem, bw, e=0.012):
    """Поверхность куртки (как в jacket()): сечение — суперэллипс."""
    def surf(z, th):
        a, rz, cz = torso_prof(z, fem)
        belly = (0.02 * (bw - 1.0) * sm(1.35, 1.1, z) * sm(0.9, 1.0, z) if bw > 1.1 else 0.0)
        A = hip_cover(a * bw + e, z, fem); bf = rz + cz + e + belly; bb = rz - cz + e + 0.004 * sm(1.05, 0.95, z); dy = cz + belly * 0.5
        cs, sn = math.cos(th), math.sin(th); X = A * sp(cs, 2.6); Yv = (bf if sn > 0 else bb) * sp(sn, 2.6); B = bf if sn > 0 else bb
        n = Vector((X / (A * A), -(Yv / (B * B)), 0.0)); n = n.normalized() if n.length > 1e-6 else Vector((0, -1, 0))
        pt = Vector((X, -(dy + Yv), z))
        return pt + n * fold_torso(pt), n
    return surf

def jacket(M, fem, kind, bw):
    """Куртка: торс по сечениям + кокетка/воротник/пояс/полосы по виду спецодежды."""
    z0, z1 = 0.90, 1.58; zs = [z0 + (z1 - z0) * i / 30.0 for i in range(31)]
    pts = []; rad = []; wts = []; mats = []
    for z in zs:
        a, rz, cz = torso_prof(z, fem); e = 0.012
        belly = (0.02 * (bw - 1.0) * sm(1.35, 1.1, z) * sm(0.9, 1.0, z) if bw > 1.1 else 0.0)
        pts.append((0, 0.0, z)); rad.append((hip_cover(a * bw + e, z, fem), rz + cz + e + belly, rz - cz + e + 0.004 * sm(1.05, 0.95, z), cz + belly * 0.5))
        wts.append(torso_w(z))
    for i in range(len(zs) - 1):
        zc = (zs[i] + zs[i + 1]) / 2
        m = mi("m_main")
        if kind == "itr":
            if zc < 0.968: m = mi("m_zone")                          # жёлтый подгиб куртки
            elif zc > 1.555: m = mi("m_zone")                        # жёлтый стоячий воротник
        else:
            if zc > 1.555: m = mi("m_main")
            elif 1.425 < zc < 1.46: m = mi("m_reflect")
            elif 1.46 <= zc < 1.55: m = mi("m_zone")                 # оранжевая кокетка
        mats.append(m)
    tube(M, pts, rad, wts, mi("m_main"), seg=72, n=2.6, mats=mats, step=0.006, fold=lambda s_, th, p: fold_torso(p))
    if kind == "itr": jacket_itr_details(M, fem, bw)
    else: jacket_work_details(M, fem, bw)
    return

def jacket_itr_details(M, fem, bw):
    """Куртка ИТР по образцу заказчика: центральная планка на молнии, нагрудные карманы с жёлтыми клапанами, светоотражающие полосы
    над карманами и по спине, жёлтые боковые вставки, жёлтая кокетка на спине."""
    S = torso_surf(fem, bw); W = torso_w; P = math.pi; H = P / 2
    surf_patch(M, S, W, 1.0, 1.57, H - 0.13, H + 0.13, "m_main", 0.0045, nz=10, nt=4)          # планка
    surf_patch(M, S, W, 1.0, 1.57, H - 0.012, H + 0.012, "m_sole", 0.0058, nz=10, nt=1)        # молния
    for sg in (1, -1):
        def rng(a, b): return (H - sg * b, H - sg * a) if sg > 0 else (H + a, H + b)
        t0, t1 = rng(0.17, 1.02);  surf_patch(M, S, W, 1.382, 1.425, *rng(0.17, 1.12), "m_reflect", 0.0035, nz=2, nt=10)      # полоса над карманом
        if fem: continue                     # женская укороченная куртка — без нагрудных карманов (под грудью клапаны рвались)
        surf_patch(M, S, W, 1.285, 1.34, *rng(0.22, 1.0), "m_zone", 0.0042, nz=3, nt=8)        # жёлтый клапан кармана
        surf_patch(M, S, W, 1.10, 1.285, *rng(0.25, 0.97), "m_main", 0.0032, nz=6, nt=8)       # накладной карман
    for c in (0.0, P):                                                                           # жёлтые боковые вставки
        surf_patch(M, S, W, 0.968, 1.40, c - 0.2, c + 0.2, "m_zone", 0.0022, nz=8, nt=6)
    surf_patch(M, S, W, 1.455, 1.575, P + 0.1, 2 * P - 0.1, "m_zone", 0.0025, nz=5, nt=16)      # кокетка на спине
    surf_patch(M, S, W, 1.404, 1.446, P + 0.16, 2 * P - 0.16, "m_reflect", 0.0035, nz=2, nt=16) # полоса по спине

def jacket_work_details(M, fem, bw):
    """Куртка рабочих по образцу заказчика: тёмно-синяя, оранжевая кокетка, световозвращающая полоса под ней, планка с оранжевыми
    хлястиками, нагрудный накладной карман справа, два нижних кармана, пояс куртки."""
    S = torso_surf(fem, bw); W = torso_w; P = math.pi; H = P / 2
    surf_patch(M, S, W, 0.99, 1.555, H - 0.12, H + 0.12, "m_main", 0.004, nz=10, nt=4)             # планка
    for z in (1.345, 1.235, 1.125):                                                                  # оранжевые хлястики застёжки
        surf_patch(M, S, W, z - 0.013, z + 0.013, H + 0.07, H + 0.2, "m_zone", 0.0058, nz=1, nt=2)
    surf_patch(M, S, W, 1.29, 1.405, H + 0.3, H + 0.95, "m_main", 0.0034, nz=4, nt=6)               # нагрудный карман (справа у носящего)
    surf_patch(M, S, W, 1.395, 1.41, H + 0.3, H + 0.95, "m_main", 0.0046, nz=1, nt=6)               # верхний край кармана
    for sg in (1, -1):                                                                               # нижние карманы
        t0, t1 = (H - 1.05, H - 0.3) if sg > 0 else (H + 0.3, H + 1.05)
        surf_patch(M, S, W, 1.03, 1.2, t0, t1, "m_main", 0.0034, nz=5, nt=6)
    surf_patch(M, S, W, 0.955, 0.995, 0.0, 2 * P, "m_main", 0.004, nz=1, nt=36)                      # пояс куртки

def leg_surface(fem, sg, zs, cs_, rs, fold=None):
    def surf(z, th):
        z = max(zs[-1], min(zs[0], z))
        for i in range(len(zs) - 1):
            if z >= zs[i + 1]:
                t = (zs[i] - z) / (zs[i] - zs[i + 1]); r = lerp(rs[i], rs[i + 1], t); c = lerp(cs_[i], cs_[i + 1], t); break
        n = Vector((math.cos(th), -math.sin(th), 0.0))
        pt = Vector((sg * c + r * sp(math.cos(th), 2.4), -r * sp(math.sin(th), 2.4), z))
        return (pt + n * fold(0.0, th, pt) if fold else pt), n
    return surf

LOGO_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def add_logo(M, fem, kind, bw):
    """Небольшой логотип «ГРТ» на левой стороне груди (слева у носящего = +X): белая табличка и тёмно-синие буквы.
    Отдельный меш без сглаживания, чтобы буквы остались чёткими."""
    S = torso_surf(fem, bw); H = math.pi / 2
    z0 = 1.20 if kind == "itr" else 1.30; th0 = H - 0.62
    surf_patch(M, S, torso_w, z0 - 0.0165, z0 + 0.0165, th0 - 0.155, th0 + 0.155, "m_logo_bg", 0.0066, nz=3, nt=8)
    cu = bpy.data.curves.new("logo_txt", 'FONT'); cu.body = "ГРТ"; cu.font = bpy.data.fonts.load(LOGO_FONT)
    cu.extrude = 0.012; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.size = 1.0
    ob = bpy.data.objects.new("logo_txt", cu); bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); me = ev.to_mesh()
    C, n = S(z0, th0); t = Vector((-n.y, n.x, 0.0)).normalized(); up = Vector((0, 0, 1)); sc = 0.0158 / 0.73
    vs = []
    for v in me.vertices:
        pos = C + t * (v.co.x * sc) + up * (v.co.y * sc) + n * (0.0074 + v.co.z * sc)
        vs.append(M.vert(pos, torso_w(pos.z)))
    for pg in me.polygons: M.face([vs[i] for i in pg.vertices], mi("m_logo_fg"))
    ev.to_mesh_clear(); bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)

def trousers(M, fem, kind, bw):
    # таз
    zs = [0.84 + 0.30 * i / 8 for i in range(9)]
    pts = [(0, 0.0, z) for z in zs]; rad = []; wts = [{"pelvis": 1.0}] * len(zs)
    for z in zs:
        a, rz, cz = torso_prof(z, fem); rad.append((a * bw + 0.003 + 0.005 * sm(0.96, 0.86, z), rz + cz + 0.004 + 0.004 * sm(0.96, 0.86, z), rz - cz + 0.006 + 0.014 * sm(1.0, 0.88, z), cz))
    tube(M, pts, rad, wts, mi("m_main"), seg=48, n=2.6, step=0.012)
    ar = 0.92 if fem else 0.95
    for sd, sg in (("L", 1.0), ("R", -1.0)):
        x = sg * (0.112 if fem else 0.10)
        zs = [1.0, 0.94, 0.86, 0.77, 0.67, 0.58, 0.53, 0.49, 0.44, 0.38, 0.30, 0.22, 0.14, 0.075]
        R = [0.078, 0.080, 0.088, 0.086,   # верх штанины сужен: снаружи не шире мужского таза (≈0,19 м), уходит под куртку
              0.076, 0.066, 0.060, 0.059, 0.060, 0.058, 0.050, 0.043, 0.041, 0.052]
        if fem: R = [(r - 0.008) / 0.92 for z_, c_, r in FEM_LEG]   # радиусы женских ног заданы уже с запасом на одежду (см. FEM_LEG)
        dyk = [0.0, 0.0, 0.004, 0.004, 0.0, -0.004, -0.004, -0.006, -0.014, -0.012, -0.006, 0.0, 0.0, 0.0]
        pts = [(sg * leg_x(fem, z), 0.0, z) for z in zs]; rad = []; wt = []; mats = []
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
        FL = fold_leg(sg, 3.0 + sg)
        tube(M, pts, rad, wt, mi("m_main"), seg=40, mats=mats, step=0.007, fold=FL)
        if kind != "":
            def lw0(z):
                if z > 0.49: return {"thigh." + sd: 1.0}
                return {"shin." + sd: 1.0}
            LS0 = leg_surface(fem, sg, zs, [leg_x(fem, z) for z in zs], [a_[0] for a_ in rad], FL)
            for (za, zb) in (((0.115, 0.165), (0.215, 0.265)) if kind == "itr" else ((0.235, 0.29), )):      # ИТР — две полосы по голени, рабочие — одна
                surf_patch(M, LS0, lw0, za, zb, 0.0, 2 * math.pi, "m_reflect", 0.0035, nz=2, nt=28)
            if kind == "work":                                                                         # накладки на коленях в цвет ткани
                surf_patch(M, LS0, lw0, 0.44, 0.62, math.pi / 2 - 0.95, math.pi / 2 + 0.95, "m_main", 0.0032, nz=5, nt=10)
        if kind == "itr":
            def lw(z):
                if z > 0.93: return {"thigh." + sd: 0.6, "pelvis": 0.4}
                if z > 0.57: return {"thigh." + sd: 1.0}
                if z > 0.49: t = (0.57 - z) / 0.08; return {"thigh." + sd: 1 - t * 0.5, "shin." + sd: t * 0.5}
                return {"shin." + sd: 1.0}
            LS = leg_surface(fem, sg, zs, [leg_x(fem, z) for z in zs], [a_[0] for a_ in rad], FL); o = 0.0 if sg > 0 else math.pi
            surf_patch(M, LS, lw, 0.775, 0.835, o - 0.46, o + 0.46, "m_zone", 0.0045, nz=2, nt=8)     # карго-карман: жёлтый клапан
            surf_patch(M, LS, lw, 0.64, 0.775, o - 0.42, o + 0.42, "m_main", 0.0035, nz=5, nt=8)       # карман
            surf_patch(M, LS, lw, 0.43, 0.63, math.pi / 2 - 0.85, math.pi / 2 + 0.85, "m_sole", 0.003, nz=6, nt=10)   # чёрные наколенники

def boots(M, fem):
    """Рабочий ботинок: голенище, подъём на шнуровке, защитный носок, подошва с протектором, каблук."""
    fs = 0.92 if fem else 1.0
    for sd, sg in (("L", 1.0), ("R", -1.0)):
        x = sg * LEG_X[fem][2]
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

def catmull(pts, per=5):
    """Плавная кривая Катмулла–Рома через точки pts (первая и последняя дублируются)."""
    P = [pts[0]] + list(pts) + [pts[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(per):
            t = k / per; t2 = t * t; t3 = t2 * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(Vector(pts[-1])); return out

def smooth_digit(M, joints, r0, r1, bones, mat, nail_out=None, nail_w=0.7, buried=0.012, root_bone=None, root_taper=1.0):
    """Один палец одним плавным трубчатым мешем: кривая через суставы, утолщения в суставах, закруглённый кончик,
    веса костей плавно перетекают через суставы. joints = [основание, сустав1, сустав2, кончик]; bones — 3 кости.
    root_bone/root_taper (большой палец): утопленная в ладонь часть сужается к своему началу до root_taper·r0, а её вес
    плавно переходит от кости кисти к кости пальца — палец «вырастает» из ладони бугром, край трубки не выходит наружу."""
    base_dir = (joints[1] - joints[0]).normalized()
    pre = joints[0] - base_dir * buried
    line = catmull([pre] + list(joints), per=6)
    # длина вдоль пальца от основания (s=0 в joints[0]); участок «внутри ладони» даёт s<0
    seg_end = []; acc = 0.0
    for a, b in zip(joints, joints[1:]): acc += (b - a).length; seg_end.append(acc)
    total = seg_end[-1]
    s_of = []; s = -buried
    for i, q in enumerate(line):
        if i: s += (q - line[i - 1]).length
        s_of.append(s)
    scale = (total + buried) / max(1e-6, s_of[-1] + buried) if s_of[-1] != total else 1.0
    s_of = [x * scale if x > 0 else x for x in s_of]
    pts = []; rad = []; wts = []
    for q, sv in zip(line, s_of):
        u = max(0.0, sv) / total
        r = r0 + (r1 - r0) * u
        if sv < 0.0 and root_taper < 1.0: r *= root_taper + (1.0 - root_taper) * sm(-buried, 0.0, sv)
        for je in seg_end[:-1]: r += 0.0005 * math.exp(-((sv - je) / 0.0045) ** 2)          # утолщения суставов
        rad.append((r * 0.9, r, r * 0.97, 0.0)); pts.append(q)
        b1, b2, b3 = bones; w = {}
        j1, j2 = seg_end[0], seg_end[1]; bl = 0.007
        w1 = 1.0 - sm(j1 - bl, j1 + bl, sv); w3 = sm(j2 - bl, j2 + bl, sv); w2 = 1.0 - w1 - w3
        wh = (1.0 - sm(-buried, 0.004, sv)) if root_bone else 0.0
        for b, wv in ((root_bone, wh), (b1, w1 * (1.0 - wh)), (b2, w2), (b3, w3)):
            if b and wv > 0.001: w[b] = wv
        wts.append(w)
    # закруглённый кончик: три кольца с радиусом по полусфере
    tip = Vector(line[-1]); tdir = (line[-1] - line[-2]).normalized(); rt = rad[-1][1]
    for t in (0.55, 0.85, 0.99):
        pts.append(tip + tdir * (rt * 0.9 * t)); k = math.sqrt(max(0.0, 1 - t * t)); rad.append((rt * 0.9 * k, rt * k, rt * 0.97 * k, 0.0)); wts.append({bones[2]: 1.0})
    tube(M, pts, rad, wts, mi(mat), seg=12, n=2.2, cap=(False, True))
    if nail_out is not None:   # ноготь на тыльной стороне у кончика
        a = tip - tdir * 0.011 + nail_out * rt * 0.82; b = tip - tdir * 0.0015 + nail_out * rt * 0.7
        tube(M, [a, b], [(0.0011, rt * nail_w, rt * nail_w, 0.0)] * 2, [{bones[2]: 1.0}] * 2, mi("m_nail"), seg=10, n=2.0)

def hands(M, fem):
    """Кисть по чертежам: ладонь (длина = длине среднего пальца, правило «а = б»), дуга пястных суставов, бугор большого пальца,
    пальцы — один плавный меш на палец, расслабленный изгиб внутрь к ладони, лёгкий веер."""
    hs = 0.9 if fem else 1.0
    for sd, sg in (("L", 1.0), ("R", -1.0)):
        S, d, E, W = arm_pts(sg, fem); Hd = W + d * PALM_L; inward = Vector((-sg, 0, 0)); outward = -inward
        # ладонь: плоская в направлении «вперёд–назад» (ось Y), тонкая по X (к бедру); ширина по костяшкам ≈ 8 см
        ps = [(-0.014, 0.0158, 0.025, 0.023, 0.0), (0.0, 0.0165, 0.027, 0.025, -0.001), (0.024, 0.0185, 0.034, 0.028, -0.004), (0.052, 0.0185, 0.039, 0.032, -0.003),
              (0.082, 0.0160, 0.041, 0.035, 0.0), (0.098, 0.0125, 0.038, 0.033, 0.0)]
        tube(M, [W + d * (q[0] * PALM_L / 0.095) for q in ps], [(q[1] * hs, q[2] * hs, q[3] * hs, q[4] * hs) for q in ps],
             [{"forearm." + sd: 0.5, "hand." + sd: 0.5}] + [{"hand." + sd: 1.0}] * 5, mi("m_skin"), seg=18, n=2.3, cap=(False, True))
        # пальцы
        TH = [0.22, 0.52, 0.30]   # расслабленный изгиб: добавочные углы в суставах (рад.)
        for name, off, lens in FINGERS:
            base = Hd + Vector((0, off * hs, 0)) - d * MCP_DROP[name]
            dirv = (d + Vector((0, -FAN[name], 0))).normalized(); js = [base]; q = base
            for j, L in enumerate(lens):
                th = TH[j] * (1.0 + 0.12 * (name == "pinky")); dirv = (dirv * math.cos(th) + inward * math.sin(th)).normalized()
                q = q + dirv * L * hs; js.append(q)
            r0 = {"index": 0.0095, "middle": 0.0098, "ring": 0.0092, "pinky": 0.0078}[name] * hs * 1.06
            smooth_digit(M, js, r0, r0 * 0.68, ["%s%d.%s" % (name, k, sd) for k in (1, 2, 3)], "m_skin", nail_out=outward)
        # большой палец: от бугра у запястья; плавная дуга
        tp = THUMB_ROOT(Hd, d, inward, hs); td = THUMB_DIR(d, inward)
        js = [tp]; q = tp
        for j, L in enumerate(THUMB_L):
            q = q + td * L * hs; js.append(q); td = (td + inward * 0.16 + d * 0.05).normalized()
        smooth_digit(M, js, 0.0150 * hs, 0.0105 * hs, ["thumb1." + sd, "thumb2." + sd, "thumb3." + sd], "m_skin", nail_out=outward, nail_w=0.85, buried=0.024, root_bone="hand." + sd, root_taper=0.35)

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
                # внутренняя стенка — тёмная матовая (как у настоящей каски), снизу не белеет у висков
                f = M.face((rings[i][k], rings[i][(k + 1) % 40], rings[i + 1][(k + 1) % 40], rings[i + 1][k]), mi("m_helmet" if rings is outer else "m_helmet_in"))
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

def soft_weights(M, fem):
    """Доля веса вершин у «мягких» костей: эллипсоидные зоны груди (спереди), живота, ягодиц; прежние веса пропорционально уменьшаются."""
    zones = [("soft_chest", Vector((0, -0.13, 1.34)), Vector((0.13, 0.08, 0.09)), 0.42 if fem else 0.22, lambda c: c.y < -0.03 and 1.2 < c.z < 1.47),
             ("soft_belly", Vector((0, -0.13, 1.08)), Vector((0.12, 0.08, 0.08)), 0.28, lambda c: c.y < -0.03 and 0.95 < c.z < 1.2),
             ("soft_glute.L", Vector((0.075, 0.12, 0.87)), Vector((0.08, 0.07, 0.08)), 0.42, lambda c: c.y > 0.02 and c.x > -0.01 and 0.76 < c.z < 0.98),
             ("soft_glute.R", Vector((-0.075, 0.12, 0.87)), Vector((0.08, 0.07, 0.08)), 0.42, lambda c: c.y > 0.02 and c.x < 0.01 and 0.76 < c.z < 0.98)]
    hard = {mi(m) for m in ("m_skin", "m_nail", "m_helmet", "m_helmet_in", "m_boot", "m_sole", "m_lace")}
    for v in M.bm.verts:
        if any(f.material_index in hard for f in v.link_faces): continue
        dw = v[M.dl]; c = v.co
        for nm, ctr, rr, wmax, ok in zones:
            if not ok(c): continue
            q = Vector(((c.x - ctr.x) / rr.x, (c.y - ctr.y) / rr.y, (c.z - ctr.z) / rr.z)).length_squared
            w = wmax * math.exp(-q)
            if w < 0.01: continue
            for k in list(dw.keys()): dw[k] = dw[k] * (1.0 - w)
            dw[M.gi[nm]] = dw.get(M.gi[nm], 0.0) + w

def cloth_weights(M, fem):
    """Цвет вершин — параметры ткани для шейдера одежды в игре:
    R — подвижность на ветру и по инерции (подол куртки, низ брючин, манжеты; у плеч, пояса и воротника 0),
    G — зона заломов у локтей, B — у колен, A — в паху/на поясе (гармошка появляется при сгибе сустава)."""
    cl = M.bm.loops.layers.color.new("Col")
    hard = {mi(m) for m in ("m_skin", "m_nail", "m_helmet", "m_helmet_in", "m_boot", "m_sole", "m_lace", "m_logo_bg", "m_logo_fg")}
    elbows = []; knees = []
    for sg in (1.0, -1.0):
        S_, d_, E_, W_ = arm_pts(sg, fem); elbows.append(E_)
        knees.append(Vector((sg * LEG_X[fem][1], 0.0, KNEE_Z)))
    hips = [Vector((sg * 0.09, -0.07, 0.9)) for sg in (1.0, -1.0)]
    for f in M.bm.faces:
        rigid = f.material_index in hard
        for lp in f.loops:
            co = lp.vert.co
            if rigid: lp[cl] = (0.0, 0.0, 0.0, 0.0); continue
            dw = lp.vert[M.dl]; gi = M.gi
            arm_w = sum(dw.get(gi[b], 0.0) for b in ("forearm.L", "forearm.R", "upperarm.L", "upperarm.R"))
            leg_w = sum(dw.get(gi[b], 0.0) for b in ("shin.L", "shin.R", "thigh.L", "thigh.R"))
            z = co.z
            if arm_w > 0.5:
                fa = sum(dw.get(gi[b], 0.0) for b in ("forearm.L", "forearm.R"))
                r = 0.28 * fa
            elif leg_w > 0.5 and z < 0.84:
                r = 0.75 * sm(0.58, 0.1, z)
            else:
                r = (1.0 - sm(0.92, 1.08, z)) * (1.0 if z > 0.88 else 0.0)        # подол куртки
                r = max(r, 0.25 * sm(1.3, 1.0, z) * (1.0 if co.y > 0.0 else 0.0) * (1.0 if z > 0.88 else 0.0))   # спинка куртки — парусит
            g = max(math.exp(-((co - e).length / 0.065) ** 2) for e in elbows) if arm_w > 0.3 else 0.0
            b = max(math.exp(-((co - k).length / 0.075) ** 2) for k in knees) if leg_w > 0.3 else 0.0
            a = max(math.exp(-((co - h).length / 0.09) ** 2) for h in hips)
            lp[cl] = (min(1.0, r), g, b, a)

MATERIALS = {}
def make_materials():
    for m in MATS:
        mt = bpy.data.materials.new(m); mt.use_nodes = True; b = mt.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = (*lin(COLORS[m]), 1.0); b.inputs["Roughness"].default_value = ROUGH[m]
        mt.diffuse_color = (*lin(COLORS[m]), 1.0)          # цвет в предпросмотре Workbench
        MATERIALS[m] = mt

def build(sex, kind="itr", bw=1.0, nk=1.0, helmet_on=True):
    bpy.ops.wm.read_factory_settings(use_empty=True); make_materials()
    if kind == "work":   # рабочая спецодежда: тёмно-синяя с оранжевой кокеткой (в игре цвета задаются заново по должности)
        for nm, col in (("m_main", (0.11, 0.17, 0.42)), ("m_yoke", (0.11, 0.17, 0.42)), ("m_zone", (0.97, 0.48, 0.12))):
            MATERIALS[nm].node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (*lin(col), 1.0)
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
    soft_weights(M, fem); cloth_weights(M, fem)
    M.finish(ao, subsurf=1)      # плотная исходная сетка со складками + сглаживание
    L = Mesh("logo", rig); add_logo(L, fem, kind, bw); L.finish(ao, subsurf=0)      # логотип ГРТ — отдельный меш без сглаживания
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
    for nm, pos, tg in (("front", (0.0, -5.6, 1.0), (0, 0, 0.93)), ("side", (5.6, 0.0, 1.0), (0, 0, 0.93)), ("back", (0.0, 5.6, 1.0), (0, 0, 0.93)), ("upper", (1.1, -1.9, 1.35), (0.1, 0, 1.2)), ("logo", (0.3, -1.0, 1.26), (0.09, 0, 1.23)), ("hand", (0.75, -0.8, 0.95), (0.23, 0, 0.84)), ("hand2", (1.05, -0.25, 0.9), (0.23, 0, 0.8)), ("hips", (0.0, -1.7, 1.0), (0, 0, 0.98))):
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
            if "--render" in sys.argv and kind == ("work" if "--work" in sys.argv else "itr"): render_test(os.path.join(ROOT, "shots/faces/body_%s.png" % sex), ao)
            os.makedirs(OUT, exist_ok=True)
            path = os.path.join(OUT, "%s_%s.glb" % (sex, kind))
            bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_apply=True, export_yup=True, export_skins=True,
                                      export_vertex_color='ACTIVE', export_all_vertex_colors=True, export_active_vertex_color_when_no_material=True)
            print("ГОТОВО", sex, kind, "костей:", len(ao.data.bones), "размер:", os.path.getsize(path) // 1024, "КБ")
