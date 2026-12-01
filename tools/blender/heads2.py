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
from PIL import Image, ImageFilter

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
    "erkabaev":    {"hair": "short_fringe", "hc": (0.035, 0.035, 0.04), "cloth": (0.03, 0.16, 0.12), "fem": False, "neck": 1.1,  "gain": 1.0, "tint": (1.04, 1.0, 0.96), "neck_len": 0.4, "outfit": "itr"},
    "opperman":    {"hair": "receding",     "hc": (0.3, 0.24, 0.18),    "cloth": (0.03, 0.16, 0.12),   "fem": False, "neck": 1.0,  "gain": 1.0, "outfit": "itr"},
    "rasskazov":   {"hair": "side_combed",  "hc": (0.27, 0.21, 0.15),   "cloth": (0.05, 0.07, 0.2),    "fem": False, "neck": 1.05, "gain": 1.0, "tint": (1.07, 1.0, 0.93), "outfit": "workwear"},
    "vokhtomin":   {"hair": "buzz",         "hc": (0.17, 0.13, 0.1),    "cloth": (0.03, 0.16, 0.12), "fem": False, "neck": 1.12, "gain": 1.0, "outfit": "itr"},
    "zhakhina":    {"mouth_sym": True, "hair": "bob",          "hc": (0.16, 0.1, 0.07),    "cloth": (0.03, 0.16, 0.12),    "fem": True,  "neck_len": 0.4, "neck": 0.95, "gain": 1.08, "face_k": 0.87, "outfit": "itr", "volume": 2.0},
    "ivanova":     {"lip_fix": True, "mouth_sym": True, "hair": "long_wavy",    "hc": (0.52, 0.43, 0.3),    "cloth": (0.03, 0.16, 0.12), "fem": True,  "neck": 0.95, "gain": 1.0, "outfit": "itr"},
    "dosbergenov": {"hair": "crew",         "hc": (0.03, 0.03, 0.035),  "cloth": (0.03, 0.16, 0.12),    "fem": False, "neck": 0.92, "gain": 1.0, "lum": 150.0, "outfit": "itr"},
    "chepeleva":   {"hair": "long_wavy",    "hc": (0.17, 0.1, 0.07),    "cloth": (0.09, 0.09, 0.12),   "fem": True,  "neck": 0.9,  "gain": 1.0},
    "kolodin":     {"hair": "short_fringe", "hc": (0.2, 0.15, 0.1),     "cloth": (0.07, 0.09, 0.24),  "fem": False, "neck": 1.15, "gain": 1.0, "outfit": "workwear", "neck_len": 0.6},
    "tomchuk":     {"hair": "buzz",         "hc": (0.22, 0.17, 0.12),   "cloth": (0.07, 0.09, 0.24),  "fem": False, "neck": 1.0,  "gain": 1.0, "outfit": "workwear"},
    "petrov":      {"hair": "buzz",         "hc": (0.2, 0.2, 0.19),     "cloth": (0.07, 0.09, 0.24),  "fem": False, "neck": 1.1,  "gain": 1.0, "outfit": "workwear"},
    "kazaev":      {"hair": "buzz",         "hc": (0.025, 0.025, 0.03), "cloth": (0.07, 0.09, 0.24),  "fem": False, "neck": 1.05, "gain": 1.0, "outfit": "workwear", "beard": (0.025, 0.025, 0.03)},
    "romanko":     {"hair": "receding",     "hc": (0.62, 0.52, 0.36),   "cloth": (0.07, 0.09, 0.24),  "fem": False, "neck": 1.25, "gain": 1.0, "outfit": "workwear", "face_k": 1.05, "w": 1.0},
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
def mouth_symmetry(P):
    """Ровный рот: левая и правая половины губ и кожи вокруг рта усредняются зеркально относительно средней линии лица
    (уголки — на одной высоте, линия губ без перекоса); рисунок губ на фото следует за точками. За ~3–4 см от рта поправка
    плавно сходит на нет — остальное лицо не меняется."""
    X, Y, Z = P[:, 0], P[:, 1], P[:, 2]
    mid = float(np.mean(X[[0, 13, 14, 17, 164, 2]]))                   # средняя линия: губы, носогубная складка, основание носа
    zc = (Z[13] + Z[14]) / 2.0
    r = np.sqrt((X - mid) ** 2 + (Z - zc) ** 2)
    t = np.clip((r - 0.028) / 0.014, 0.0, 1.0); w = 1.0 - t * t * (3.0 - 2.0 * t)
    Q = P.copy(); n = min(468, len(P))
    for i in range(n):
        if w[i] <= 0.0: continue
        mi = np.array([2.0 * mid - X[i], Y[i], Z[i]])                   # зеркальное отражение точки
        d = np.linalg.norm(P[:n] - mi, axis=1); j = int(np.argmin(d))
        if d[j] > 0.006: continue                                       # нет пары — точка не трогается
        if j == i: tgt = np.array([mid, Y[i], Z[i]])
        else:
            ax = (abs(X[i] - mid) + abs(X[j] - mid)) / 2.0
            tgt = np.array([mid + np.sign(X[i] - mid) * ax, (Y[i] + Y[j]) / 2.0, (Z[i] + Z[j]) / 2.0])
        Q[i] = P[i] + w[i] * (tgt - P[i])
    return Q

def lip_depth_fix(P, dmax=0.0095, wc=0.3, up=0.010, lo=0.030):
    """Губы по анатомии. MediaPipe по одному фото сильно преувеличивает выступ губ: ≈20 мм вперёд от уголков рта вместо
    10–14 мм у живого лица, а подбородок оказывается на 12–15 мм позади нижней губы (норма 0–5) — профиль «уточкой»,
    губы «надуты». Губы целиком (их форма и рисунок по фото не меняются) и кожа под ними отводятся назад на величину
    лишнего выступа (не больше 9,5 мм); выше — к основанию носа и ниже — к подбородку поправка плавно сходит на нет,
    уголки рта смещаются на 30 % (лежат на дуге зубов). Бороздка под нижней губой сохраняется (3–4 мм).
    Подбор по нормам: tools/heads — замер выступа верхней/нижней губы, бороздки и подбородка."""
    X, Y, Z = P[:, 0], P[:, 1], P[:, 2]
    def ss(e0, e1, x):
        t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0); return t * t * (3.0 - 2.0 * t)
    xc = (X[61] + X[291]) / 2.0; zc = (Z[13] + Z[14]) / 2.0; hw = abs(X[291] - X[61]) / 2.0
    dz = Z - zc; ax = np.abs(X - xc)
    wz = np.where(dz > 0.007, 1.0 - ss(0.007, 0.007 + up, dz), np.where(dz < -0.010, 1.0 - ss(0.0, 1.0, (-0.010 - dz) / lo), 1.0))
    wx = np.where(ax <= hw, 1.0 - (1.0 - wc) * ss(0.3 * hw, hw, ax), wc * (1.0 - ss(hw, 1.7 * hw, ax)))
    prot = (Y[61] + Y[291]) / 2.0 - Y[0]                    # выступ верхней губы от уголков (−Y — к зрителю)
    d = min(dmax, max(0.0, (prot - 0.0135) / (1.0 - wc)))
    if d <= 0.0: return P
    P = P.copy(); P[:, 1] += d * wz * wx
    return P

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
        q = (q - mid) * s * p.get("face_k", 1.0)             # face_k — подгонка размера лица к голове
        self.P = np.stack([q[:, 0], -q[:, 2] - 0.072, q[:, 1]], axis=1)     # Blender: X, Y (−к зрителю), Z; зрачки на Y = −0.072
        if "--lipfix" in sys.argv or p.get("lip_fix"): self.P = lip_depth_fix(self.P)   # губы на естественной глубине — по ключу или параметру
        if p.get("mouth_sym"): self.P = mouth_symmetry(self.P)        # ровный рот (по просьбе заказчика)
        # текстура: вырезка лица из фотографии с запасом, коррекция яркости
        x0, x1 = lm[:468, 0].min(), lm[:468, 0].max(); y0, y1 = lm[:468, 1].min(), lm[:468, 1].max()
        mx, my = (x1 - x0) * 0.2, (y1 - y0) * 0.2
        bx0, bx1 = max(0.0, x0 - mx), min(1.0, x1 + mx); by0, by1 = max(0.0, y0 - my), min(1.0, y1 + my)
        im = Image.open(os.path.join(U, rec["file"])).convert("RGB").crop((int(bx0 * w), int(by0 * h), int(bx1 * w), int(by1 * h)))
        # выравнивание освещения: яркость кожи приводится к общей, цветовой оттенок помещения убирается (tint)
        a = np.asarray(im).astype(np.float32)
        uv0 = np.stack([(lm[:, 0] - bx0) / (bx1 - bx0), (lm[:, 1] - by0) / (by1 - by0)], axis=1)
        smp = np.concatenate([a[max(0, int(uv0[i, 1] * im.height) - 8):int(uv0[i, 1] * im.height) + 9, max(0, int(uv0[i, 0] * im.width) - 8):int(uv0[i, 0] * im.width) + 9].reshape(-1, 3) for i in (50, 280, 205, 425, 101, 330)])
        lum = float(np.median(smp @ np.array([0.299, 0.587, 0.114])))
        g = max(0.85, min(1.6, p.get("lum", 168.0) / max(lum, 1.0))) * p["gain"]
        a = a * g * np.array(p.get("tint", (1.0, 1.0, 1.0)), dtype=np.float32)
        im = Image.fromarray(np.clip(255.0 * (np.clip(a, 0, 255) / 255.0) ** (0.94 if g > 1.1 else 1.0), 0, 255).astype(np.uint8))
        # чёткость: текстура берётся в родном разрешении фото; нерезкая маска возвращает мелкий рельеф кожи, ресниц и губ, смазанный камерой
        im = im.filter(ImageFilter.UnsharpMask(radius=max(1.2, im.width / 900.0), percent=120, threshold=2))
        os.makedirs(TEX, exist_ok=True)
        self.tex_path = os.path.join(TEX, pid + "_photo.jpg"); im.save(self.tex_path, quality=97, subsampling=0)
        self.uv = np.stack([(lm[:, 0] - bx0) / (bx1 - bx0), 1.0 - (lm[:, 1] - by0) / (by1 - by0)], axis=1)
        A = np.concatenate([self.P[:468], np.ones((468, 1))], axis=1)
        self.proj, *_ = np.linalg.lstsq(A, self.uv[:468], rcond=None)      # (X, Y, Z, 1) → (u, v)
        arr = np.asarray(im).astype(np.float32) / 255.0
        cols = []
        for i in (50, 280, 205, 425, 101, 330, 151, 9):      # тон кожи — медиана по щекам и лбу
            px = int(self.uv[i, 0] * (im.width - 1)); py = int((1.0 - self.uv[i, 1]) * (im.height - 1))
            cols.append(arr[max(0, py - 6):py + 7, max(0, px - 6):px + 7].reshape(-1, 3))
        self.skin = tuple(float(v) for v in np.median(np.concatenate(cols), axis=0))
        self.ring_pending = arr, im.width, im.height        # тон кожи у края лица считается после построения контура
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
        arr, iw, ih = self.ring_pending; del self.ring_pending
        cols = []; cu = self.uv[4]
        for i in ring:                                       # виски и скулы (без подбородка и бороды): тон для черепа, ушей и шеи
            if self.P[i, 2] < -0.035 or self.P[i, 2] > self.top_z - 0.02: continue
            t = self.uv[i] + (cu - self.uv[i]) * 0.14
            px = int(t[0] * (iw - 1)); py = int((1.0 - t[1]) * (ih - 1))
            cols.append(arr[max(0, py - 5):py + 6, max(0, px - 5):px + 6].reshape(-1, 3))
        if cols:
            e = np.median(np.concatenate(cols), axis=0)
            self.skin = tuple(float(0.5 * x + 0.5 * y) for x, y in zip(self.skin, e))

    def project(self, co):
        return tuple(float(v) for v in np.array([co[0], co[1], co[2], 1.0]) @ self.proj)

# кольца век и внутренний контур губ в сетке лица (номера точек MediaPipe)
EYE_RING = {"R": [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246],
            "L": [263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466]}
LIP_IN = [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308, 415, 310, 311, 312, 13, 82, 81, 80, 191]

def build_face(F, m_face, B, open_holes=False):
    """open_holes=True — глазные щели и рот остаются открытыми (для игры: за ними глазные яблоки и полость рта); сглаживание не навешивается."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    centre_uv = F.uv[4]
    uv = F.uv.copy()
    for i in F.ring:
        if F.P[i, 2] < -0.045: uv[i] = uv[i] + (centre_uv - uv[i]) * 0.07       # низ лица: цвет берётся чуть внутрь, без фона
    vs = [bm.verts.new(tuple(F.P[i])) for i in range(468)]
    for a, b, c in F.tris:
        pa, pb, pc = Vector(F.P[a]), Vector(F.P[b]), Vector(F.P[c])
        if (pb - pa).cross(pc - pa).y > 0.0: b, c = c, b               # нормаль к зрителю (−Y)
        try: bm.faces.new((vs[a], vs[b], vs[c]))
        except ValueError: pass
    vuv = {vs[i]: tuple(uv[i]) for i in range(468)}
    centre = Vector((0.0, B.cy, B.cz))
    def on_skull(X, Z, inset):
        """Точка на передней поверхности черепа с заданными X, Z (чуть утоплена внутрь)."""
        zu = max(-0.97, min(0.97, (Z - B.cz) / B.rz)); taper = 1.0 - 0.3 * smooth(0.0, 1.0, -zu)
        xu = max(-0.97, min(0.97, X / (B.rx * taper)))
        yu = -math.sqrt(max(0.03, 1.0 - xu * xu - zu * zu))
        S = B.skull(Vector((xu, yu, zu)).normalized())
        return S + (centre - S).normalized() * inset
    # край лица: сверху и с боков сетка ложится на череп и уходит под него (лоб и виски — с фотографии),
    # снизу уходит под челюсть к шее
    sk1 = {}; sk2 = {}
    for i in F.ring:
        X, Y, Z = F.P[i]
        o = Vector((X, 0.0, Z + 0.03)); o = o.normalized() if o.length > 1e-6 else Vector((0, 0, 1))
        t = smooth(-0.04, F.chin_z + 0.01, Z)
        a1 = on_skull(X + o.x * 0.014, Z + o.z * 0.014, 0.0005); a2 = on_skull(X + o.x * 0.03, Z + o.z * 0.03, 0.004)
        a1 = Vector((a1.x, min(a1.y, Y + 0.012), a1.z))                 # переход без «ступеньки»: не дальше 12 мм за край лица
        b1 = Vector((X * 0.9, Y + 0.03, Z + 0.006)); b2 = Vector((X * 0.78, 0.012, Z + 0.018))
        p1 = a1.lerp(b1, t); p2 = a2.lerp(b2, t)
        sk1[i] = bm.verts.new(p1); sk2[i] = bm.verts.new(p2)
        edge_uv = uv[i] + (centre_uv - uv[i]) * 0.05
        vuv[sk1[i]] = tuple(np.array(F.project(p1)) * (1 - t) + edge_uv * t)
        vuv[sk2[i]] = tuple(np.array(F.project(p2)) * (1 - t) + edge_uv * t)
    n = len(F.ring)
    for k in range(n):
        a, b = F.ring[k], F.ring[(k + 1) % n]
        for q0, q1 in (((vs[a], vs[b]), (sk1[a], sk1[b])), ((sk1[a], sk1[b]), (sk2[a], sk2[b]))):
            try: bm.faces.new((q0[0], q0[1], q1[1], q1[0]))
            except ValueError: pass
    bmesh.ops.holes_fill(bm, edges=bm.edges[:], sides=24)                 # глазные щели и рот в сетке закрываются (текстура — с фото)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    if open_holes:
        for ring in (EYE_RING["R"], EYE_RING["L"], LIP_IN):
            rs = set(vs[i] for i in ring)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v in rs for v in f.verts)], context='FACES_ONLY')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum(f.normal.y for f in bm.faces) > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    for f in bm.faces:
        for loop in f.loops: loop[uvl].uv = vuv[loop.vert]
    me = bpy.data.meshes.new("face"); bm.to_mesh(me); bm.free()
    o = link(me, "face", [m_face])
    if not open_holes: sub = o.modifiers.new("sub", "SUBSURF"); sub.levels = 2; sub.render_levels = 2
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
        nf = p.get("neck_len", 0.8); up = 0.03 * (1.0 - nf)      # длина шеи: видимая часть от подбородка до ворота
        def zo(off): return cz + (off * nf if off > -0.03 else off + up) if off < 0 else cz + off
        self.sec = [
            (zo(0.065), 0.036, 0.058 * k, 0.060 * k),      # основание черепа (внутри головы)
            (zo(0.020), 0.032, 0.060 * k, 0.061 * k),      # верх шеи, под челюстью
            (zo(-0.008), 0.029, 0.062 * k, 0.062 * k),      # середина шеи (обхват ≈ 39 см у мужчин)
            (zo(-0.028), 0.027, 0.069 * k, 0.066 * k),      # основание шеи, начало трапеций
            (zo(-0.040), 0.027, 0.092 * sh, 0.074),         # скат трапеций
            (zo(-0.052), 0.028, 0.124 * sh, 0.084),
            (zo(-0.064), 0.029, 0.156 * sh, 0.092),         # надплечья
            (zo(-0.078), 0.030, 0.182 * sh, 0.098),         # акромион, ширина плеч ≈ 39 см
            (zo(-0.098), 0.029, 0.202 * sh, 0.104),         # дельтовидные
            (zo(-0.130), 0.027, 0.214 * sh, 0.109),
            (zo(-0.180), 0.025, 0.218 * sh, 0.113),
            (zo(-0.250), 0.024, 0.214 * sh, 0.115),
            (zo(-0.340), 0.024, 0.208 * sh, 0.114),
        ]
        self.neckline = cz - 0.034 * nf - 0.004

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
        fore = all(dirs[v].y < -0.36 and dirs[v].z < 0.72 and v.co.z > F.chin_z + 0.03 and abs(v.co.x) < F.width * 1.03 for v in f.verts)   # лоб и виски — с фотографии
        f.material_index = 2 if fore else (1 if hairy else 0)
        for loop in f.loops: loop[uvl].uv = F.project(loop.vert.co) if fore else (0.5, 0.5)
    me = bpy.data.meshes.new("skull"); bm.to_mesh(me); bm.free()
    return link(me, "skull", [m_skin, m_scalp, m_face])

def _tube(bm, pts, radii, seg=8):
    """Трубка по точкам (кольца перпендикулярны оси)."""
    rings = []
    for k, p in enumerate(pts):
        a = pts[max(k - 1, 0)]; b = pts[min(k + 1, len(pts) - 1)]
        t = (b - a).normalized(); up = Vector((1, 0, 0)) if abs(t.x) < 0.9 else Vector((0, 1, 0))
        u = t.cross(up).normalized(); w = t.cross(u)
        rings.append([bm.verts.new(p + (u * math.cos(2 * math.pi * i / seg) + w * math.sin(2 * math.pi * i / seg)) * radii[k]) for i in range(seg)])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(seg): bm.faces.new((r0[i], r0[(i + 1) % seg], r1[(i + 1) % seg], r1[i]))
    for ring, flip in ((rings[0], True), (rings[-1], False)):
        try: bm.faces.new(ring[::-1] if flip else ring)
        except ValueError: pass

def build_ears(B, m_skin):
    """Ушная раковина: пластина-основа с углублением, завиток по краю, противозавиток, мочка, козелок.
    Высота ≈ 62 мм (от уровня бровей до основания носа), ширина ≈ 32 мм, отстоит от головы на 20–25° задним краем."""
    objs = []
    def outline(t, k=1.0):      # контур уха в плоскости (a — назад, b — вверх)
        narrow = 1.0 - 0.38 * smooth(0.0, -1.0, math.sin(t))
        return 0.0155 * k * math.cos(t) * narrow, 0.031 * k * math.sin(t)
    for s in (-1, 1):
        bm = bmesh.new()
        ang = math.radians(20.0)
        x_att = abs(B.skull(Vector((1.0, 0.12, -0.33)).normalized()).x) - 0.0015      # боковая поверхность головы на уровне уха; основание уха утоплено
        def W(a, b, c):         # локальные координаты уха → мир: a назад, b вверх, c наружу; передний край прижат к голове
            a2 = a + 0.0155
            return Vector((s * (x_att + a2 * math.sin(ang) + c * math.cos(ang)), 0.008 + a2 * math.cos(ang) - c * math.sin(ang) * 0.3, -0.012 + b - 0.12 * a))
        # основа с углублением раковины
        N = 28; R = 6
        centre = bm.verts.new(W(-0.003, 0.002, -0.0035)); prev = None
        for r in range(1, R + 1):
            k = r / R; ring = []
            for i in range(N):
                t = 2 * math.pi * i / N; a, b = outline(t, k)
                ring.append(bm.verts.new(W(a, b, -0.0035 * (1.0 - k * k) + 0.0006)))
            if prev is None:
                for i in range(N): bm.faces.new((centre, ring[i], ring[(i + 1) % N]))
            else:
                for i in range(N): bm.faces.new((prev[i], ring[i], ring[(i + 1) % N], prev[(i + 1) % N]))
            prev = ring
        root = []                                               # корень уха: край основы уходит внутрь головы — ухо не «висит»
        for i in range(N):
            t = 2 * math.pi * i / N; a, b = outline(t, 0.9)
            root.append(bm.verts.new(W(a - 0.004, b, -0.009)))
        for i in range(N): bm.faces.new((prev[i], root[i], root[(i + 1) % N], prev[(i + 1) % N]))
        # завиток (helix): от мочки сзади через верх к ножке завитка спереди
        pts = []; rad = []
        for i in range(34):
            t = math.radians(-70.0 + 300.0 * i / 33.0); a, b = outline(t, 0.97)
            pts.append(W(a, b, 0.0022)); rad.append(0.0026 * (0.55 + 0.45 * math.sin(math.pi * i / 33.0)))
        _tube(bm, pts, rad)
        # противозавиток (antihelix)
        pts = []; rad = []
        for i in range(18):
            t = math.radians(-45.0 + 150.0 * i / 17.0); a, b = outline(t, 0.56)
            pts.append(W(a + 0.002, b, 0.0012)); rad.append(0.0021 * (0.5 + 0.5 * math.sin(math.pi * i / 17.0)))
        _tube(bm, pts, rad)
        # мочка и козелок
        for (ca, cb, cc), (ra, rb, rc) in (((0.001, -0.027, 0.001), (0.0065, 0.008, 0.0032)), ((-0.0125, 0.0, 0.002), (0.0035, 0.005, 0.003))):
            tmp = bmesh.new(); bmesh.ops.create_uvsphere(tmp, u_segments=12, v_segments=8, radius=1.0)
            vm = {v: bm.verts.new(W(ca + v.co.x * ra, cb + v.co.z * rb, cc + v.co.y * rc)) for v in tmp.verts}
            for f in tmp.faces: bm.faces.new([vm[v] for v in f.verts])
            tmp.free()
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new("ear"); bm.to_mesh(me); bm.free()
        o = link(me, "ear", [m_skin]); sol = o.modifiers.new("t", "SOLIDIFY"); sol.thickness = 0.0025
        sub = o.modifiers.new("sub", "SUBSURF"); sub.levels = 1; sub.render_levels = 1
        objs.append(o)
    return objs

def build_bust(B, m_skin, m_cloth, m_collar, p):
    bm = bmesh.new(); seg = 96; rings = []
    zs = []
    for a, b in zip(B.sec, B.sec[1:]):
        for k in range(5): zs.append(a[0] + (b[0] - a[0]) * k / 5.0)
    zs.append(B.sec[-1][0])
    outfit = p.get("outfit", "tshirt")
    nl = B.neckline
    for z in zs:
        yc, rx, ry = B.section(z); n = 2.0 + 0.3 * smooth(nl, nl - 0.06, z)
        cloth_k = 1.0 + 0.035 * smooth(nl + 0.004, nl - 0.012, z)            # ткань лежит поверх тела: ниже горловины сечение шире
        ring = []
        for i in range(seg):
            th = 2 * math.pi * i / seg; c, s_ = math.cos(th), math.sin(th)
            r = (abs(c) ** n + abs(s_) ** n) ** (-1.0 / n)
            front = smooth(0.1, 1.0, -c)
            dip = -(0.016 if outfit != "suit" else 0.03) * front * math.exp(-((z - nl) / 0.03) ** 2)      # вырез спереди ниже
            fold = 0.0022 * math.sin(th * 9.0 + z * 40.0) * smooth(nl - 0.03, nl - 0.12, z)                # лёгкие складки ткани
            ring.append(bm.verts.new((s_ * r * rx * cloth_k, yc + c * r * ry * cloth_k + fold * c, z + dip)))
        rings.append(ring)
    mats = [m_skin, m_cloth, m_collar]
    if outfit == "suit": mats += [material("shirt", (0.93, 0.93, 0.94), 0.6), material("tie", (0.05, 0.07, 0.17), 0.5)]
    if outfit == "jacket": mats += [material("stripe", (0.82, 0.83, 0.84), 0.35), material("inner", (0.85, 0.7, 0.1), 0.7)]
    if outfit == "workwear": mats += [material("w_orange", (0.98, 0.42, 0.03), 0.75), material("w_stripe", (0.8, 0.81, 0.82), 0.3), material("w_tee", (0.92, 0.92, 0.93), 0.7), material("w_placket", (0.04, 0.055, 0.16), 0.8)]
    if outfit == "itr":      # спецодежда ИТР по образцу заказчика: тёмно-зелёная, жёлтые вставки, световозвращающие полосы
        mats += [material("itr_yellow", (0.96, 0.76, 0.05), 0.75), material("itr_stripe", (0.8, 0.81, 0.82), 0.3), material("itr_placket", (0.03, 0.13, 0.1), 0.8)]
    for ri, (r0, r1) in enumerate(zip(rings, rings[1:])):
        zc = (zs[ri] + zs[ri + 1]) / 2.0
        for i in range(seg):
            j = (i + 1) % seg
            f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
            xc = (r0[i].co.x + r0[j].co.x) / 2.0; is_front = (r0[i].co.y + r0[j].co.y) / 2.0 < 0.0
            below = nl - zc
            mi = 0 if below < 0 else (2 if below < 0.012 else 1)
            if outfit == "suit" and below >= 0:
                if below < 0.02: mi = 3                                       # белый воротник рубашки под тёмно-синим джемпером
            if outfit == "jacket" and below >= 0:
                if 0.105 < below < 0.135: mi = 3                             # световозвращающая полоса
            if outfit == "itr" and below >= 0:
                ax = abs(xc)
                if below < 0.022: mi = 3                                                   # жёлтый воротник-стойка
                elif 0.082 < below < 0.108: mi = 4                                         # световозвращающая полоса по груди и спине
                elif not is_front and below < 0.082: mi = 3                                # жёлтая кокетка на спине
                elif is_front and 0.112 < below < 0.148 and 0.04 < ax < 0.135: mi = 3      # жёлтые клапаны нагрудных карманов
                elif is_front and ax < 0.017: mi = 5                                       # планка застёжки
                elif below > 0.3: mi = 3                                                   # жёлтый пояс куртки
            if outfit == "workwear" and below >= 0:
                ax = abs(xc)
                if is_front and ax < 0.034 * max(0.0, 1.0 - below / 0.07): mi = 5          # белая футболка в расстёгнутом вороте
                elif below < 0.02: mi = 2                                                 # тёмно-синий отложной воротник
                elif below < 0.078: mi = 3                                                # оранжевая кокетка на плечах, груди и спине
                elif below < 0.104: mi = 4                                                # световозвращающая полоса под кокеткой
                elif is_front and ax < 0.016: mi = 6                                      # планка застёжки
            f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("bust"); bm.to_mesh(me); bm.free()
    o = link(me, "bust", mats)
    sub = o.modifiers.new("sub", "SUBSURF"); sub.levels = 1; sub.render_levels = 1
    return o

def build_fur_collar(B, rnd):
    """Меховой воротник зимней куртки: валик на плечах вокруг шеи и короткий густой мех прядями."""
    F = B.F; z0 = F.chin_z - 0.045
    def ring_pt(u, v):      # u — вокруг шеи (0 — сзади), v — по сечению валика
        yc, rx, ry = B.section(z0); open_f = smooth(0.82, 1.0, abs(u - math.pi) / math.pi if False else 0.0)
        R = 1.0; c, s_ = math.cos(u), math.sin(u)
        front = smooth(0.3, 1.0, -c)                                          # спереди воротник расходится и опускается
        cx = s_ * (rx + 0.03); cy = yc + c * (ry + 0.028); cz = z0 - 0.03 * front
        rr = 0.027 * (1.0 - 0.35 * front)
        out = Vector((s_, c, 0)).normalized()
        return Vector((cx, cy, cz)) + out * math.cos(v) * rr + Vector((0, 0, 1)) * math.sin(v) * rr * 0.8, (out * math.cos(v) + Vector((0, 0, 1)) * math.sin(v)).normalized()
    bm = bmesh.new(); NU, NV = 64, 14; grid = []
    for i in range(NU):
        u = 2 * math.pi * i / NU
        grid.append([bm.verts.new(ring_pt(u, 2 * math.pi * j / NV)[0]) for j in range(NV)])
    for i in range(NU):
        for j in range(NV): bm.faces.new((grid[i][j], grid[(i + 1) % NU][j], grid[(i + 1) % NU][(j + 1) % NV], grid[i][(j + 1) % NV]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("fur_base"); bm.to_mesh(me); bm.free()
    link(me, "fur_base", [material("fur_base", (0.02, 0.02, 0.024), 1.0)])
    strands = []
    for _ in range(26000):
        u = rnd.uniform(0, 2 * math.pi); v = rnd.uniform(-0.4, math.pi + 0.4)
        p0, n = ring_pt(u, v)
        d = (n + Vector((rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), rnd.uniform(-0.5, 0.3)))).normalized(); L = rnd.uniform(0.012, 0.024)
        strands.append([p0, p0 + d * L * 0.5 + Vector((0, 0, -0.002)), p0 + d * L + Vector((rnd.uniform(-0.004, 0.004), rnd.uniform(-0.004, 0.004), -0.006))])
    hc = bpy.data.hair_curves.new("fur"); hc.add_curves([3] * len(strands))
    flat = np.array([c for st in strands for q in st for c in q], dtype=np.float32)
    hc.points.foreach_set("position", flat); hc.points.foreach_set("radius", np.full(len(flat) // 3, 0.00035, dtype=np.float32))
    hc.materials.append(hair_material((0.02, 0.02, 0.025), 0.75))
    o = bpy.data.objects.new("fur", hc); bpy.context.scene.collection.objects.link(o)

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
    count = {"buzz": 42000, "crew": 42000, "receding": 36000, "short_fringe": 34000, "side_combed": 30000, "bob": 36000, "long_wavy": 22000}[style]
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
            bob = style == "bob"
            if bob: z_end += 0.003 * math.sin(math.atan2(root.x, root.y + 0.001) * 3.0) + rnd.uniform(-0.002, 0.002)   # ровный срез каре без «лесенки»
            vol = B.p.get("volume", 1.0)                 # пышность причёски
            layer = rnd.uniform(0.002, 0.016) * vol; ph = rnd.uniform(0, 6.28); amp = (0.0025 if style == "bob" else 0.007) * rnd.uniform(0.6, 1.3) * vol ** 0.8
            if bob:      # каре: пряди лежат плавными слоями — общая волна, малый разброс, чтобы не было «проволоки»
                layer = (0.004 + 0.008 * smooth(-0.9, 0.3, root.z)) * vol + rnd.uniform(0.0, 0.0025)
                ph = 0.0; amp = 0.0007 * vol ** 0.5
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
                    p = B.skull(dd.normalized()) + dd.normalized() * (0.003 * vol + layer * smooth(0.95, -0.1, dd.normalized().z) + 0.006 * (vol - 1.0))
                else:                                      # свисает: держится снаружи шеи и плеч
                    p = p + Vector((0, 0, -step))
                    yc = B.section(p.z)[0] if p.z < cz_end + 0.01 else B.cy
                    th = math.atan2(p.x, p.y - yc); rad = math.hypot(p.x, p.y - yc)
                    need = B.radius(p.z, th) + 0.004 + layer
                    wave = amp * math.sin((0.05 - p.z) * 62.0 + ph) * smooth(0.0, -0.06, p.z)
                    rad = max(rad, need * smooth(0.06, -0.02, p.z) + rad * (1.0 - smooth(0.06, -0.02, p.z))) + wave
                    if bob: rad -= 0.02 * smooth(z_end + 0.085, z_end, p.z) ** 1.5      # концы каре плавно подвёрнуты внутрь дугой
                    px = math.sin(th) * rad; lim = B.rx + 0.022 + layer        # пряди падают вдоль шеи на грудь и спину, а не расходятся по плечам
                    px = max(-lim, min(lim, px)); py = yc + math.cos(th) * rad
                    if py < -0.01 and p.z > cz_end - 0.01 and abs(px) < B.F.width * 0.93:      # лицо остаётся открытым: пряди обрамляют его по бокам
                        px = (1.0 if px >= 0 else -1.0) * (B.F.width * 0.93 + layer * 0.5)
                    p = Vector((px, py, p.z))
                pts.append(p.copy())
            if len(pts) < 3: continue
        strands.append(pts)
    return strands

def build_hair(B, style, m_hair, rnd):
    strands = gen_strands(B, style, rnd)
    hc = bpy.data.hair_curves.new("hair")
    hc.add_curves([len(s) for s in strands])
    flat = np.array([c for s in strands for p in s for c in p], dtype=np.float32)
    base = {"bob": 0.00034, "long_wavy": 0.00025}.get(style, 0.00016)
    rad = np.concatenate([base * (1.0 - 0.55 * (np.arange(len(s)) / max(1, len(s) - 1)) ** 3) for s in strands]).astype(np.float32)   # кончики тоньше
    try:
        hc.points.foreach_set("position", flat); hc.points.foreach_set("radius", rad)
    except Exception:
        hc.attributes["position"].data.foreach_set("vector", flat)
        (hc.attributes.get("radius") or hc.attributes.new("radius", 'FLOAT', 'POINT')).data.foreach_set("value", rad)
    hc.materials.append(m_hair)
    o = bpy.data.objects.new("hair", hc); bpy.context.scene.collection.objects.link(o)
    return o

def hair_material(color, rough=0.32):
    m = bpy.data.materials.new("hair"); m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        if nd.type == 'BSDF_PRINCIPLED': nt.nodes.remove(nd)
    out = [nd for nd in nt.nodes if nd.type == 'OUTPUT_MATERIAL'][0]
    hb = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    try: hb.parametrization = 'COLOR'
    except Exception: pass
    hb.inputs["Color"].default_value = (*lin(color), 1.0); hb.inputs["Roughness"].default_value = rough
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
    build_face(F, m_face, B); build_skull(B, m_skin, m_scalp, p["hair"], m_face); build_ears(B, m_skin); build_bust(B, m_skin, m_cloth, m_collar, p)
    if p.get("fur"): build_fur_collar(B, rnd)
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
