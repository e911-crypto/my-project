"""Портретные бюсты персонажей по фотографиям заказчика (Blender, bpy) — вторая версия.
Форма лица снимается с фотографии: сетка MediaPipe Face Landmarker (478 точек, с глубиной), приведённая к анфасу.
Текстура лица — сама фотография (UV = положение точки на снимке). Череп, уши, шея, трапеции и плечи строятся
по анатомическим сечениям; волосы — отдельными прядями (hair curves) по типу причёски.
Запуск: PYTHONPATH=<bpy> python3 heads2.py landmarks.json [id ...]
Оси Blender: X — вправо на портрете, −Y — к зрителю, Z — вверх; линия зрачков — Z = 0, ось ушей — Y ≈ 0."""
import sys, os, json, math, random
import numpy as np
import bpy, bmesh
from mathutils import Vector
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
U = "/root/.claude/uploads/83ff0ee6-57b6-59a3-9e42-da0c7213531e/"
TEX = os.path.join(ROOT, "game/assets/heads/tex")
OUT_PNG = os.path.join(ROOT, "shots/faces")

def lin(c):
    return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c)
def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))) if a != b else 0.0
    return t * t * (3 - 2 * t)

# причёска, цвет волос и одежды (sRGB), пол, шея, усиление яркости фото
PEOPLE = {
    "erkabaev":    {"hair": "short_fringe", "hc": (0.035, 0.035, 0.04), "cloth": (0.045, 0.045, 0.05), "fem": False, "neck": 1.1,  "gain": 1.0},
    "opperman":    {"hair": "receding",     "hc": (0.3, 0.24, 0.18),    "cloth": (0.06, 0.08, 0.18),   "fem": False, "neck": 1.0,  "gain": 1.0, "shirt": True},
    "rasskazov":   {"hair": "side_combed",  "hc": (0.27, 0.21, 0.15),   "cloth": (0.9, 0.36, 0.04),    "fem": False, "neck": 1.05, "gain": 1.05},
    "vokhtomin":   {"hair": "buzz",         "hc": (0.17, 0.13, 0.1),    "cloth": (0.045, 0.045, 0.05), "fem": False, "neck": 1.12, "gain": 1.0},
    "zhakhina":    {"hair": "bob",          "hc": (0.16, 0.1, 0.07),    "cloth": (0.3, 0.13, 0.17),    "fem": True,  "neck": 0.95, "gain": 1.38},
    "ivanova":     {"hair": "long_wavy",    "hc": (0.52, 0.43, 0.3),    "cloth": (0.045, 0.045, 0.05), "fem": True,  "neck": 0.95, "gain": 1.0},
    "dosbergenov": {"hair": "crew",         "hc": (0.03, 0.03, 0.035),  "cloth": (0.12, 0.2, 0.23),    "fem": False, "neck": 0.92, "gain": 1.0, "fur": True},
    "chepeleva":   {"hair": "long_wavy",    "hc": (0.17, 0.1, 0.07),    "cloth": (0.09, 0.09, 0.12),   "fem": True,  "neck": 0.9,  "gain": 1.0},
}

def material(name, color, rough=0.6, image=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*lin(color), 1.0); bsdf.inputs["Roughness"].default_value = rough
    if image is not None:
        t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = image; t.extension = 'EXTEND'
        m.node_tree.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    return m

def link(me, name, mats, smooth_shade=True):
    for m in mats: me.materials.append(m)
    if smooth_shade:
        for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

# ------------------------------------------------------------------ лицо по фотографии
class Face:
    def __init__(self, pid, rec, tess, oval):
        self.pid = pid; p = PEOPLE[pid]
        lm = np.array(rec["lm"]); w, h = rec["w"], rec["h"]
        pts = np.stack([(lm[:, 0] - 0.5) * w, -(lm[:, 1] - 0.5) * h, -lm[:, 2] * w], axis=1)   # x вправо, y вверх, z к камере
        R = np.array(rec["M"])[:3, :3]; Uu, _, Vt = np.linalg.svd(R); R = Uu @ Vt
        best = None
        for Rc in (R.T, R, np.eye(3)):                      # приведение к анфасу: выбирается вариант с ровной линией глаз
            q = pts @ Rc.T
            e1, e2 = q[468], q[473]; mid = (e1 + e2) / 2.0
            err = abs(e1[1] - e2[1]) + abs(e1[2] - e2[2]) + abs(q[4][0] - mid[0])
            if best is None or err < best[0]: best = (err, q)
        q = best[1]
        e1, e2 = q[468], q[473]
        if e1[0] > e2[0]: e1, e2 = e2, e1
        s = 0.063 / np.linalg.norm(e2 - e1)                 # расстояние между зрачками 63 мм
        mid = (e1 + e2) / 2.0
        q = (q - mid) * s
        self.P = np.stack([q[:, 0], -q[:, 2] - 0.072, q[:, 1]], axis=1)     # Blender: X, Y (−к зрителю), Z; зрачки на Y = −0.072
        # текстура: вырезка лица из фотографии с запасом, коррекция яркости
        x0, x1 = lm[:468, 0].min(), lm[:468, 0].max(); y0, y1 = lm[:468, 1].min(), lm[:468, 1].max()
        mx, my = (x1 - x0) * 0.2, (y1 - y0) * 0.2
        bx0, bx1 = max(0.0, x0 - mx), min(1.0, x1 + mx); by0, by1 = max(0.0, y0 - my), min(1.0, y1 + my)
        im = Image.open(U + rec["file"]).convert("RGB").crop((int(bx0 * w), int(by0 * h), int(bx1 * w), int(by1 * h)))
        if p["gain"] != 1.0:
            a = np.asarray(im).astype(np.float32) * p["gain"]
            im = Image.fromarray(np.clip(255.0 * (np.clip(a, 0, 255) / 255.0) ** 0.92, 0, 255).astype(np.uint8))
        os.makedirs(TEX, exist_ok=True)
        self.tex_path = os.path.join(TEX, pid + "_photo.jpg"); im.save(self.tex_path, quality=95)
        self.uv = np.stack([(lm[:, 0] - bx0) / (bx1 - bx0), 1.0 - (lm[:, 1] - by0) / (by1 - by0)], axis=1)
        A = np.concatenate([self.P[:468], np.ones((468, 1))], axis=1)
        self.proj, *_ = np.linalg.lstsq(A, self.uv[:468], rcond=None)      # (X, Y, Z, 1) → (u, v)
        arr = np.asarray(im).astype(np.float32) / 255.0
        cols = []
        for i in (50, 280, 205, 425, 101, 330, 151, 9):      # тон кожи — медиана по щекам и лбу
            px = int(self.uv[i, 0] * (im.width - 1)); py = int((1.0 - self.uv[i, 1]) * (im.height - 1))
            cols.append(arr[max(0, py - 6):py + 7, max(0, px - 6):px + 7].reshape(-1, 3))
        self.skin = tuple(float(v) for v in np.median(np.concatenate(cols), axis=0))
        # треугольники сетки: тройки взаимно связанных точек
        adj = {}
        for a, b in tess: adj.setdefault(a, set()).add(b); adj.setdefault(b, set()).add(a)
        tris = set()
        for a, b in tess:
            for c in adj[a] & adj[b]: tris.add(tuple(sorted((a, b, c))))
        self.tris = list(tris)
        # контур лица по порядку
        nxt = {}
        for a, b in oval: nxt.setdefault(a, []).append(b); nxt.setdefault(b, []).append(a)
        ring = [oval[0][0]]; prev = None
        while True:
            cand = [n for n in nxt[ring[-1]] if n != prev]
            if not cand or cand[0] == ring[0]: break
            prev = ring[-1]; ring.append(cand[0])
        self.ring = ring
        self.width = float(np.abs(self.P[ring, 0]).max())
        self.chin_z = float(self.P[152, 2]); self.chin_y = float(self.P[152, 1])
        self.top_z = float(self.P[10, 2])

    def project(self, co):
        return tuple(float(v) for v in np.array([co[0], co[1], co[2], 1.0]) @ self.proj)

def build_face(F, m_face):
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    centre_uv = F.uv[4]
    uv = F.uv.copy()
    for i in F.ring: uv[i] = uv[i] + (centre_uv - uv[i]) * 0.07        # край лица: цвет берётся чуть внутрь, без фона
    vs = [bm.verts.new(tuple(F.P[i])) for i in range(468)]
    def face(idx, uvs):
        try: f = bm.faces.new([vs[i] if isinstance(i, int) else i for i in idx])
        except ValueError: return
        for loop, t in zip(f.loops, uvs): loop[uvl].uv = t
    for a, b, c in F.tris:
        pa, pb, pc = Vector(F.P[a]), Vector(F.P[b]), Vector(F.P[c])
        if (pb - pa).cross(pc - pa).y > 0.0: b, c = c, b               # нормаль к зрителю (−Y)
        face((a, b, c), (uv[a], uv[b], uv[c]))
    # «юбка» по контуру лица: уходит назад под череп и под челюсть к шее — без щели между лицом и головой
    sk = {}
    for i in F.ring:
        X, Y, Z = F.P[i]
        up = (X * 1.01, Y + 0.05, Z)
        t = smooth(-0.045, F.chin_z, Z)
        dn = (X * 0.78, 0.012, Z + 0.018)
        sk[i] = bm.verts.new(tuple(up[k] * (1 - t) + dn[k] * t for k in range(3)))
    n = len(F.ring)
    for k in range(n):
        a, b = F.ring[k], F.ring[(k + 1) % n]
        ua = uv[a] + (centre_uv - uv[a]) * 0.05; ub = uv[b] + (centre_uv - uv[b]) * 0.05
        pa, pb = Vector(F.P[a]), Vector(F.P[b]); pc = sk[a].co
        if (pb - pa).cross(pc - pa).dot(Vector((pa.x, 0, pa.z - F.chin_z * 0.4))) < 0: face((a, sk[a], sk[b], b), (ua, ua, ub, ub))
        else: face((a, b, sk[b], sk[a]), (ua, ub, ub, ua))
    vuv = {vs[i]: tuple(uv[i]) for i in range(468)}
    for i in F.ring: vuv[sk[i]] = tuple(uv[i] + (centre_uv - uv[i]) * 0.05)
    bmesh.ops.holes_fill(bm, edges=bm.edges[:], sides=24)                 # глазные щели и рот в сетке закрываются (текстура — с фото)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    for f in bm.faces:
        for loop in f.loops: loop[uvl].uv = vuv[loop.vert]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("face"); bm.to_mesh(me); bm.free()
    o = link(me, "face", [m_face])
    sub = o.modifiers.new("sub", "SUBSURF"); sub.levels = 2; sub.render_levels = 2
    return o

# ------------------------------------------------------------------ череп, шея, плечи
class Body:
    def __init__(self, F, p):
        self.F = F; self.p = p
        self.rx = max(0.071, F.width + 0.003); self.ryf = 0.084; self.ryb = 0.098
        self.top = 0.118; self.cz = 0.02; self.rz = self.top - self.cz; self.cy = 0.012
        zu = max(-0.9, min(0.9, (F.top_z - self.cz) / self.rz))
        self.ryf = max(0.07, min(0.1, (self.cy - float(F.P[10, 1]) - 0.0025) / math.sqrt(1.0 - zu * zu)))   # лоб черепа — на 2,5 мм позади верха лица
        k = p["neck"]; sh = 0.86 if p["fem"] else 1.0
        cz = F.chin_z                                       # подбородок (≈ −0.11…−0.12)
        # сечения шеи и плечевого пояса: (высота, смещение центра назад, полуширина, полуглубина)
        self.sec = [
            (cz + 0.065, 0.036, 0.058 * k, 0.060 * k),      # основание черепа (внутри головы)
            (cz + 0.020, 0.032, 0.060 * k, 0.061 * k),      # верх шеи, под челюстью
            (cz - 0.008, 0.029, 0.062 * k, 0.062 * k),      # середина шеи (обхват ≈ 39 см у мужчин)
            (cz - 0.028, 0.027, 0.070 * k, 0.066 * k),      # основание шеи, начало трапеций
            (cz - 0.040, 0.027, 0.098 * sh, 0.076),         # скат трапеций
            (cz - 0.052, 0.029, 0.140 * sh, 0.088),         # надплечья
            (cz - 0.068, 0.030, 0.184 * sh, 0.098),         # плечи (акромион), ширина ≈ 39 см
            (cz - 0.095, 0.028, 0.212 * sh, 0.106),         # дельтовидные
            (cz - 0.160, 0.025, 0.224 * sh, 0.112),
            (cz - 0.240, 0.024, 0.222 * sh, 0.116),
            (cz - 0.330, 0.024, 0.218 * sh, 0.116),
        ]
        self.neckline = cz - 0.034

    def skull(self, d):
        x, y, z = d
        taper = 1.0 - 0.3 * smooth(0.0, 1.0, -z)            # затылок сужается к шее
        ry = self.ryf if y < 0 else self.ryb
        return Vector((x * self.rx * taper, self.cy + y * ry * taper, self.cz + z * self.rz))

    def section(self, z):
        s = self.sec
        if z >= s[0][0]: return s[0][1:]
        for a, b in zip(s, s[1:]):
            if z >= b[0]:
                t = smooth(0.0, 1.0, (a[0] - z) / (a[0] - b[0]))
                return tuple(a[i] + (b[i] - a[i]) * t for i in (1, 2, 3))
        return s[-1][1:]

    def radius(self, z, th):
        """Расстояние от оси тела до поверхности на высоте z по азимуту th (0 — назад, ±π/2 — в стороны): для укладки волос."""
        sx, sy = abs(math.sin(th)), abs(math.cos(th))
        if z > self.F.chin_z + 0.01:
            zz = max(-0.999, min(0.999, (z - self.cz) / self.rz)); k = math.sqrt(1 - zz * zz)
            rx = max(self.rx * (k if z > 0 else 0.97), self.rx * 0.9 if z < 0 else 0.0); ry = (self.ryb if math.cos(th) > 0 else self.ryf) * max(k, 0.75 if z < 0 else 0.0)
        else:
            _, rx, ry = self.section(z)
        return 1.0 / math.sqrt((sx / max(rx, 1e-4)) ** 2 + (sy / max(ry, 1e-4)) ** 2)

def build_skull(B, m_skin, m_scalp, style, m_face):
    F = B.F
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=64, radius=1.0)
    uvl = bm.loops.layers.uv.new("UVMap")
    marg = {}; dirs = {}
    for v in bm.verts:
        d = v.co.normalized(); marg[v] = hair_margin(B, d, style); dirs[v] = d; v.co = B.skull(d)
    for f in bm.faces:
        hairy = min(marg[v] for v in f.verts) > 0.0
        # лоб над сеткой лица (до линии волос) берётся с фотографии — без шва «маска на манекене»
        fore = all(dirs[v].y < -0.5 and v.co.z > F.chin_z + 0.03 and abs(v.co.x) < F.width * 0.97 for v in f.verts)
        f.material_index = 2 if fore else (1 if hairy else 0)
        for loop in f.loops: loop[uvl].uv = F.project(loop.vert.co) if fore else (0.5, 0.5)
    me = bpy.data.meshes.new("skull"); bm.to_mesh(me); bm.free()
    return link(me, "skull", [m_skin, m_scalp, m_face])

def build_ears(B, m_skin):
    objs = []
    for s in (-1, 1):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1.0)
        for v in bm.verts:
            x, y, z = v.co
            out = 0.0 + 0.006 * smooth(-0.6, 1.0, y)        # задний край уха отстоит от головы
            v.co = Vector((s * (B.rx * 0.955 + out + x * 0.0025), 0.034 + y * 0.012 - 0.004 * z, -0.018 + z * 0.027 * (1.0 - 0.2 * smooth(0.0, -1.0, z))))
        me = bpy.data.meshes.new("ear"); bm.to_mesh(me); bm.free(); objs.append(link(me, "ear", [m_skin]))
    return objs

def build_bust(B, m_skin, m_cloth, m_collar):
    bm = bmesh.new(); seg = 56; rings = []
    zs = []
    for a, b in zip(B.sec, B.sec[1:]):
        for k in range(4): zs.append(a[0] + (b[0] - a[0]) * k / 4.0)
    zs.append(B.sec[-1][0])
    for z in zs:
        yc, rx, ry = B.section(z); n = 2.0 + 0.5 * smooth(B.neckline, B.neckline - 0.05, z)      # плечевой пояс — более «прямоугольное» сечение
        ring = []
        for i in range(seg):
            th = 2 * math.pi * i / seg; c, s_ = math.cos(th), math.sin(th)
            r = (abs(c) ** n + abs(s_) ** n) ** (-1.0 / n)
            dip = -0.016 * smooth(0.1, 1.0, -c) * math.exp(-((z - B.neckline) / 0.03) ** 2)      # вырез горловины спереди ниже
            ring.append(bm.verts.new((s_ * r * rx, yc + c * r * ry, z + dip)))
        rings.append(ring)
    for ri, (r0, r1) in enumerate(zip(rings, rings[1:])):
        zc = (zs[ri] + zs[ri + 1]) / 2.0
        mi = 0 if zc > B.neckline else (2 if zc > B.neckline - 0.011 else 1)
        for i in range(seg):
            j = (i + 1) % seg
            f = bm.faces.new((r0[i], r0[j], r1[j], r1[i])); f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("bust"); bm.to_mesh(me); bm.free()
    o = link(me, "bust", [m_skin, m_cloth, m_collar])
    sub = o.modifiers.new("sub", "SUBSURF"); sub.levels = 1; sub.render_levels = 1
    return o

# ------------------------------------------------------------------ волосы
def hair_margin(B, d, style):
    """> 0 — волосистая часть. Линия волос по азимуту: лоб → висок → над ухом → затылок."""
    x, y, z = d
    hl = (B.F.top_z + 0.014 - B.cz) / B.rz
    if style == "short_fringe": hl -= 0.1
    if style == "side_combed": hl += 0.05                   # зачёс открывает лоб
    if style in ("bob", "long_wavy"): hl += 0.06            # пряди начинаются выше линии волос на фото
    phi = math.degrees(math.atan2(abs(x), -y))
    if style == "receding": hl += 0.17 * math.exp(-((phi - 30.0) / 13.0) ** 2)
    ear_top = 0.02
    if phi < 50.0: line = hl
    elif phi < 80.0: line = hl + (ear_top - 0.12 - hl) * smooth(50.0, 80.0, phi)
    elif phi < 102.0: line = ear_top - 0.12 + 0.14 * smooth(80.0, 92.0, phi)
    else: line = ear_top - (ear_top + 0.62) * smooth(102.0, 170.0, phi)
    return z - line

def gen_strands(B, style, rnd):
    count = {"buzz": 42000, "crew": 42000, "receding": 36000, "short_fringe": 34000, "side_combed": 30000, "bob": 20000, "long_wavy": 22000}[style]
    strands = []
    cz_end = B.F.chin_z
    tries = 0
    while len(strands) < count and tries < count * 12:
        tries += 1
        u = rnd.uniform(-1, 1); a = rnd.uniform(0, 2 * math.pi); r = math.sqrt(1 - u * u)
        d = Vector((r * math.cos(a), r * math.sin(a), u))
        m = hair_margin(B, d, style)
        if m <= 0.0: continue
        root = B.skull(d)
        e = 0.01
        n = (B.skull((d + Vector((e, 0, 0))).normalized()) - root).cross(B.skull((d + Vector((0, e, 0))).normalized()) - root)
        if n.length < 1e-9: n = d.copy()
        n.normalize()
        if n.dot(d) < 0: n = -n
        def tang(v):
            t = v - n * v.dot(n)
            return t.normalized() if t.length > 1e-6 else Vector((0, 0, -1))
        down = tang(Vector((0, 0, -1))); fwd = tang(Vector((0, -1, 0))); side = tang(Vector((1.0 if d.x >= 0 else -1.0, 0, 0)))
        jit = lambda s: Vector((rnd.uniform(-s, s), rnd.uniform(-s, s), rnd.uniform(-s, s)))
        pts = [root - n * 0.001]
        if style in ("buzz", "crew", "receding"):
            L = {"buzz": 0.0045, "crew": 0.009, "receding": 0.006}[style] * rnd.uniform(0.7, 1.2) * (0.5 + 0.5 * smooth(0.0, 0.12, m))
            dirv = (n * 0.75 + down * 0.45 + jit(0.25)).normalized()
            pts += [root + dirv * L * 0.5, root + (dirv * 0.7 + down * 0.3) * L]
        elif style in ("short_fringe", "side_combed"):
            top = smooth(0.35, 0.85, d.z)
            if style == "short_fringe":
                flow = (fwd * (0.9 * top + 0.25) + down * (1.0 - 0.7 * top)).normalized(); L = rnd.uniform(0.018, 0.034) * (0.45 + 0.55 * smooth(0.0, 0.2, m) + 0.35 * top)
            else:
                comb = tang(Vector((1.0, -0.25, 0)))       # зачёс набок
                flow = (comb * top + down * (1.0 - 0.8 * top) - fwd * 0.15).normalized(); L = rnd.uniform(0.018, 0.032) * (0.4 + 0.6 * smooth(0.0, 0.2, m) + 0.25 * top)
            p = root.copy(); steps = 5
            for k in range(steps):
                t = (k + 1) / steps
                dirv = (n * max(0.0, 0.7 - 1.3 * t) + flow * (0.4 + t) + jit(0.18)).normalized()
                p = p + dirv * (L / steps)
                dd = Vector(((p.x) / B.rx, (p.y - B.cy) / (B.ryf if p.y < B.cy else B.ryb), (p.z - B.cz) / B.rz))
                if dd.length < 1.02: p = B.skull(dd.normalized()) + dd.normalized() * 0.003 * (1 + rnd.random())
                pts.append(p.copy())
        else:   # длинные волосы: по голове от пробора в стороны и вниз, затем свободно свисают с лёгкой волной
            z_end = (cz_end - 0.06) if style == "bob" else (cz_end - rnd.uniform(0.11, 0.17))
            if style == "bob": z_end += rnd.uniform(-0.012, 0.012)
            layer = rnd.uniform(0.002, 0.016); ph = rnd.uniform(0, 6.28); amp = (0.0025 if style == "bob" else 0.007) * rnd.uniform(0.6, 1.3)
            p = root.copy(); step = 0.012; guard = 0
            while p.z > z_end and guard < 70:
                guard += 1
                dd = Vector((p.x / B.rx, (p.y - B.cy) / (B.ryf if p.y < B.cy else B.ryb), (p.z - B.cz) / B.rz))
                if p.z > 0.035 and dd.length < 1.25:       # по поверхности головы (до уровня бровей), ниже — свободно
                    nn = dd.normalized()
                    dwn = Vector((0, 0, -1)) - nn * (-nn.z); sd = Vector((1.0 if p.x >= 0 else -1.0, 0, 0)); sd = sd - nn * sd.dot(nn)
                    frontness = smooth(0.1, -0.5, nn.y) * smooth(0.2, 0.75, nn.z)
                    dirv = (dwn.normalized() * (1.0 - 0.75 * frontness) + sd.normalized() * 1.1 * frontness + Vector((0, 0.35 * frontness, 0))).normalized()
                    p = p + dirv * step
                    dd = Vector((p.x / B.rx, (p.y - B.cy) / (B.ryf if p.y < B.cy else B.ryb), (p.z - B.cz) / B.rz))
                    p = B.skull(dd.normalized()) + dd.normalized() * (0.003 + layer * smooth(0.6, -0.1, dd.normalized().z))
                else:                                      # свисает: держится снаружи шеи и плеч
                    p = p + Vector((0, 0, -step))
                    yc = B.section(p.z)[0] if p.z < cz_end + 0.01 else B.cy
                    th = math.atan2(p.x, p.y - yc); rad = math.hypot(p.x, p.y - yc)
                    need = B.radius(p.z, th) + 0.004 + layer
                    wave = amp * math.sin((0.05 - p.z) * 62.0 + ph) * smooth(0.0, -0.06, p.z)
                    rad = max(rad, need * smooth(0.06, -0.02, p.z) + rad * (1.0 - smooth(0.06, -0.02, p.z))) + wave
                    if style == "bob": rad -= 0.012 * smooth(z_end + 0.05, z_end, p.z)      # концы каре подвёрнуты внутрь
                    px = math.sin(th) * rad; lim = B.rx + 0.022 + layer        # пряди падают вдоль шеи на грудь и спину, а не расходятся по плечам
                    p = Vector((max(-lim, min(lim, px)), yc + math.cos(th) * rad, p.z))
                pts.append(p.copy())
            if len(pts) < 3: continue
        strands.append(pts)
    return strands

def build_hair(B, style, m_hair, rnd):
    strands = gen_strands(B, style, rnd)
    hc = bpy.data.hair_curves.new("hair")
    hc.add_curves([len(s) for s in strands])
    flat = np.array([c for s in strands for p in s for c in p], dtype=np.float32)
    rad = np.full(len(flat) // 3, 0.00022 if style in ("bob", "long_wavy") else 0.00016, dtype=np.float32)
    try:
        hc.points.foreach_set("position", flat); hc.points.foreach_set("radius", rad)
    except Exception:
        hc.attributes["position"].data.foreach_set("vector", flat)
        (hc.attributes.get("radius") or hc.attributes.new("radius", 'FLOAT', 'POINT')).data.foreach_set("value", rad)
    hc.materials.append(m_hair)
    o = bpy.data.objects.new("hair", hc); bpy.context.scene.collection.objects.link(o)
    return o

def hair_material(color):
    m = bpy.data.materials.new("hair"); m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        if nd.type == 'BSDF_PRINCIPLED': nt.nodes.remove(nd)
    out = [nd for nd in nt.nodes if nd.type == 'OUTPUT_MATERIAL'][0]
    hb = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    try: hb.parametrization = 'COLOR'
    except Exception: pass
    hb.inputs["Color"].default_value = (*lin(color), 1.0); hb.inputs["Roughness"].default_value = 0.4
    nt.links.new(hb.outputs[0], out.inputs["Surface"])
    return m

# ------------------------------------------------------------------ сцена и рендер
def setup_render(B):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 56
    try: sc.cycles.use_denoising = True
    except Exception: pass
    sc.render.resolution_x = 1200; sc.render.resolution_y = 1500
    sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new("w"); w.use_nodes = True; sc.world = w
    bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.36, 0.39, 0.44, 1.0); bg.inputs["Strength"].default_value = 0.8
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = 90
    target = Vector((0, 0.0, B.F.chin_z * 0.55)); pos = Vector((0.07, -1.55, -0.02))
    cam.location = pos; cam.rotation_euler = (target - pos).to_track_quat('-Z', 'Y').to_euler()
    for name, loc, energy, size in (("key", (-0.45, -1.0, 0.45), 14, 0.9), ("fill", (0.8, -0.8, 0.1), 5, 1.1), ("rim", (0.3, 0.9, 0.6), 12, 0.5)):
        l = bpy.data.lights.new(name, 'AREA'); l.energy = energy; l.size = size
        o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (target - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

def make(pid, data):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rnd = random.Random(sum(ord(c) for c in pid))
    p = PEOPLE[pid]
    F = Face(pid, data[pid], data["_tess"], data["_oval"]); B = Body(F, p)
    img = bpy.data.images.load(F.tex_path)
    m_face = material("face", F.skin, 0.6, img); m_skin = material("skin", F.skin, 0.6)
    m_scalp = material("scalp", tuple(0.55 * a + 0.45 * b for a, b in zip(p["hc"], F.skin)) if p["hair"] in ("buzz", "receding", "crew") else p["hc"], 0.8)
    m_cloth = material("cloth", p["cloth"], 0.85)
    m_collar = material("collar", (0.92, 0.92, 0.93) if p.get("shirt") else tuple(min(1.0, c * 1.25 + 0.01) for c in p["cloth"]), 0.8)
    build_face(F, m_face); build_skull(B, m_skin, m_scalp, p["hair"], m_face); build_ears(B, m_skin); build_bust(B, m_skin, m_cloth, m_collar)
    if p.get("fur"):   # чёрный меховой воротник зимней куртки — валик вокруг основания шеи
        bpy.ops.mesh.primitive_torus_add(major_radius=0.1, minor_radius=0.03, major_segments=48, minor_segments=16, location=(0, 0.03, F.chin_z - 0.05))
        t = bpy.context.active_object; t.scale = (1.25, 1.0, 0.75); t.data.materials.append(material("fur", (0.025, 0.025, 0.03), 1.0))
        for poly in t.data.polygons: poly.use_smooth = True
    build_hair(B, p["hair"], hair_material(p["hc"]), rnd)
    os.makedirs(OUT_PNG, exist_ok=True)
    setup_render(B)
    bpy.context.scene.render.filepath = os.path.join(OUT_PNG, pid + ".png")
    bpy.ops.render.render(write_still=True)
    print("ГОТОВО", pid, "треугольников лица:", len(F.tris), "контур:", len(F.ring))

if __name__ == "__main__":
    data = json.load(open(sys.argv[1]))
    ids = [a for a in sys.argv[2:] if a in PEOPLE] or list(PEOPLE.keys())
    for pid in ids: make(pid, data)
