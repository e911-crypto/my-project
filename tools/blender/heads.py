"""Головы персонажей по фотографиям заказчика (Blender, bpy).
Для каждого человека: сетка головы с рельефом лица (нос, глазницы, надбровья, губы, подбородок, скулы),
фронтальная проекция текстуры лица (tools/faces/align_faces.py), уши, шея, причёска по типу.
Результат: портрет (PNG) и модель (GLB) для игры.
Запуск: PYTHONPATH=<bpy> python3 heads.py [id ...]
Координаты Blender: X — вправо на портрете, −Y — к зрителю (лицо), Z — вверх; линия глаз — Z = 0."""
import sys, os, json, math, random
import bpy, bmesh
from mathutils import Vector, noise

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
TEX = os.path.join(ROOT, "game/assets/heads/tex")
OUT_GLB = os.path.join(ROOT, "game/assets/heads")
OUT_PNG = os.path.join(ROOT, "shots/faces")
K = 0.064 / 250.0          # метров на пиксель текстуры (расстояние между зрачками 64 мм = 250 px)
SIZE = 1024 * K            # сторона текстуры в метрах
EY = 430.0

def lin(c):   # sRGB → линейное
    return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c)

# причёска: тип, цвет (sRGB), одежда (sRGB), полнота щёк
PEOPLE = {
    "erkabaev":    {"name": "Еркабаев А.Е.",    "hair": "short_fringe", "hc": (0.05, 0.05, 0.06), "cloth": (0.05, 0.05, 0.06), "cheek": 0.8, "neck": 1.12, "w": 1.06},
    "opperman":    {"name": "Опперман В.В.",    "hair": "receding",     "hc": (0.34, 0.27, 0.2),  "cloth": (0.07, 0.09, 0.2),  "cheek": 0.3, "neck": 1.0, "shirt": True},
    "rasskazov":   {"name": "Рассказов И.И.",   "hair": "side_combed",  "hc": (0.3, 0.24, 0.17),  "cloth": (0.95, 0.4, 0.05),  "cheek": 0.5, "neck": 1.05},
    "vokhtomin":   {"name": "Вохтомин А.П.",    "hair": "buzz",         "hc": (0.2, 0.15, 0.11),  "cloth": (0.05, 0.05, 0.06), "cheek": 0.6, "neck": 1.12, "w": 1.04},
    "zhakhina":    {"name": "Жахина С.Ж.",      "hair": "bob",          "hc": (0.19, 0.12, 0.085), "cloth": (0.32, 0.14, 0.18), "cheek": 0.8, "neck": 0.92, "w": 1.08},
    "ivanova":     {"name": "Иванова Е.В.",     "hair": "long_wavy",    "hc": (0.7, 0.6, 0.44),   "cloth": (0.05, 0.05, 0.06), "cheek": 0.6, "neck": 0.92},
    "dosbergenov": {"name": "Досбергенов Н.Т.", "hair": "crew",         "hc": (0.04, 0.04, 0.05), "cloth": (0.14, 0.24, 0.27), "cheek": 0.1, "neck": 0.95, "fur": True},
    "chepeleva":   {"name": "Чепелева Т.",      "hair": "long_wavy",    "hc": (0.2, 0.12, 0.08),  "cloth": (0.1, 0.1, 0.13),   "cheek": 0.2, "neck": 0.9},
}

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def material(name, color, rough=0.6, image=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*lin(color), 1.0); bsdf.inputs["Roughness"].default_value = rough
    if image is not None:
        t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = image; t.extension = 'EXTEND'
        m.node_tree.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    return m

def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

class Head:
    def __init__(self, pid, info):
        self.pid = pid; self.p = PEOPLE[pid]
        self.hw = info["a"] * K * 1.06 * self.p.get("w", 1.0)   # полуширина головы по скулам
        self.chin = (info["chin"] - EY) * K               # подбородок ниже линии глаз
        self.hairline = (EY - info["top"]) * K            # линия волос выше линии глаз
        self.top = 0.118; self.front = 0.094; self.back = 0.104
        self.cz = (self.top - self.chin - 0.006) / 2.0; self.H = (self.top + self.chin + 0.006) / 2.0

    def base(self, d, inflate=0.0, jaw=True):
        """Точка поверхности головы по единичному направлению d (без деталей лица)."""
        x, y, z = d
        f = 1.0; fy = 1.0
        zz = z
        if z < 0.0:            # нижняя половина: профиль челюсти — суперэллипс (U-образный подбородок, а не клин)
            t = min(0.999, -z); n = 3.0
            k = min(2.4, ((1.0 - t ** n) ** (1.0 / n)) / max(1e-4, math.sqrt(1.0 - t * t)))
            f = k; fy = 1.0 + 0.55 * (k - 1.0)
            if jaw: f *= 1.0 - (0.2 - 0.1 * self.p["cheek"]) * smoothstep(0.25, 1.0, t)
        if z > 0.5: f *= 1.0 - 0.06 * smoothstep(0.5, 1.0, z)
        dep = self.front if y < 0 else self.back
        g = fy * (1.0 - (0.12 * smoothstep(0.2, 1.0, -z) if y < 0 else 0.34 * smoothstep(0.1, 1.0, -z)))   # затылок переходит в шею
        P = Vector((x * self.hw * f, y * dep * g, self.cz + zz * self.H))
        if inflate: P += Vector((x / self.hw, y / dep, z / self.H)).normalized() * inflate
        return P

    def face_detail(self, P, d):
        """Рельеф лица на передней полусфере."""
        if d[1] > 0.1: return P
        w = smoothstep(0.1, -0.35, d[1])
        X, Y, Z = P
        ck = self.p["cheek"]
        X *= 1.0 + 0.07 * ck * math.exp(-((Z + 0.045) / 0.04) ** 2) * w               # полнота щёк
        dy = 0.0
        if abs(X) < 0.035 and -0.056 < Z < 0.02:                                       # нос: переносица → кончик
            t = (0.02 - Z) / 0.06
            amp = (0.004 + 0.021 * t ** 1.5) if Z > -0.04 else 0.025 * max(0.0, (Z + 0.056) / 0.016)
            sx = 0.0065 + 0.0085 * t
            dy -= amp * math.exp(-(X / sx) ** 2)
        for s in (-1, 1):                                                              # глазницы
            dy += 0.0065 * math.exp(-((X - s * 0.032) / 0.017) ** 2 - (Z / 0.011) ** 2)
        dy -= 0.0035 * math.exp(-((Z - 0.017) / 0.008) ** 2) * (1.0 if abs(X) < 0.06 else 0.0)      # надбровья
        dy -= 0.0045 * math.exp(-((Z + 0.071) / 0.009) ** 2 - (X / 0.027) ** 2)                      # губы
        dy -= 0.006 * math.exp(-((Z + self.chin - 0.014) / 0.015) ** 2 - (X / 0.03) ** 2)            # подбородок
        dy -= 0.004 * ck * (math.exp(-((X - 0.04) / 0.022) ** 2) + math.exp(-((X + 0.04) / 0.022) ** 2)) * math.exp(-((Z + 0.04) / 0.03) ** 2)
        return Vector((X, Y + dy * w, Z))

def sphere_dirs(u=96, v=64):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    return bm

def obj_from(bm, name, mats, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    if smooth:
        for poly in me.polygons: poly.use_smooth = True
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o

def build_head(h, m_face, m_skin):
    bm = sphere_dirs()
    uvl = bm.loops.layers.uv.new("UVMap")
    for vert in bm.verts:
        d = vert.co.normalized()
        vert.co = h.face_detail(h.base(d), d)
    for face in bm.faces:
        c = face.calc_center_median()
        front = c.y < 0.012
        face.material_index = 0 if front else 1
        for loop in face.loops:
            co = loop.vert.co
            loop[uvl].uv = (co.x / SIZE + 0.5, (1.0 - EY / 1024.0) + co.z / SIZE) if front else (0.01, 0.99)
    return obj_from(bm, "head", [m_face, m_skin])

def build_ears_neck(h, m_skin, m_cloth, with_shoulders, p):
    objs = []
    for s in (-1, 1):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * 0.006 + s * (h.hw * 0.97 + 0.003) + s * 0.005 * max(0.0, v.co.y), v.co.y * 0.015 + 0.016, v.co.z * 0.027 - 0.016))
        objs.append(obj_from(bm, "ear", [m_skin]))
    bm = bmesh.new(); r = 0.047 * p["neck"]
    bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=r * 1.12, radius2=r, depth=0.17)
    for v in bm.verts: v.co += Vector((0, 0.022, -h.chin - 0.045))
    objs.append(obj_from(bm, "neck", [m_skin]))
    if with_shoulders:   # плечи и ворот — только для портрета
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=1.0)
        for v in bm.verts:
            z = v.co.z
            v.co = Vector((v.co.x * 0.235 * (1.0 - 0.25 * max(0.0, z) ** 2), v.co.y * 0.115 + 0.03, z * 0.12 - h.chin - 0.18))
        objs.append(obj_from(bm, "shoulders", [m_cloth]))
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=32, radius1=r * 1.5, radius2=r * 1.06, depth=0.035)
        for v in bm.verts: v.co += Vector((0, 0.024, -h.chin - 0.072))
        col_mat = m_cloth
        if p.get("shirt"): col_mat = material("shirt", (0.92, 0.92, 0.93), 0.6)
        if p.get("fur"): col_mat = material("fur", (0.03, 0.03, 0.035), 1.0)
        o = obj_from(bm, "collar", [col_mat]); objs.append(o)
        sm = o.modifiers.new("s", "SOLIDIFY"); sm.thickness = 0.03 if p.get("fur") else 0.006
    return objs

def hair_margin(h, d, style):
    """Запас над границей волосистой части (в единичных координатах): > 0 — волосы.
    Линия волос задана по азимуту: лоб → висок → над ухом → затылок."""
    x, y, z = d
    hl = (h.hairline - h.cz) / h.H                       # линия волос на лбу
    if style == "short_fringe": hl -= 0.07               # чёлка прикрывает верх лба
    phi = math.degrees(math.atan2(abs(x), -y))           # 0° — лицо, 90° — ухо, 180° — затылок
    if style == "receding": hl += 0.16 * math.exp(-((phi - 32.0) / 14.0) ** 2)          # залысины по бокам лба
    ear_top = 0.1
    if phi < 48.0: line = hl
    elif phi < 78.0: line = hl + (ear_top - 0.22 - hl) * smoothstep(48.0, 78.0, phi)    # висок: опускается к уху
    elif phi < 100.0: line = ear_top - 0.22 + 0.22 * smoothstep(78.0, 90.0, phi)        # над ухом
    else: line = ear_top - (ear_top + 0.5) * smoothstep(100.0, 165.0, phi)              # к затылку и шее
    return z - line

def hair_region(h, d, style):
    return hair_margin(h, d, style) > 0.0

def build_hair_cap(h, style, m_hair, rnd):
    th = {"buzz": 0.003, "crew": 0.005, "receding": 0.004, "short_fringe": 0.009, "side_combed": 0.016, "bob": 0.014, "long_wavy": 0.016}[style]
    bm = sphere_dirs(160, 110)
    keep = {}
    for v in bm.verts:
        d = v.co.normalized()
        inr = hair_region(h, d, style)
        t = th
        if style == "short_fringe":                       # короткая текстурная стрижка с чёлкой вперёд
            t *= 1.0 + 0.5 * smoothstep(0.2, 0.9, d.z) + 0.35 * smoothstep(-0.2, -0.8, d.y)
        if style == "side_combed":                        # объём сверху, зачёс набок
            t *= 0.55 + 1.0 * smoothstep(0.3, 0.95, d.z) + 0.25 * d.x * smoothstep(0.2, 0.9, d.z)
        if style in ("bob", "long_wavy"): t *= 0.8 + 0.5 * smoothstep(0.2, 0.9, d.z)
        edge = hair_margin(h, d, style)                   # у границы толщина сходит на нет, за границей поверхность уходит под кожу
        t = -0.004 + (t + 0.004) * smoothstep(-0.06, 0.16, edge)
        P = h.base(d, t)
        n = noise.noise(Vector((d.x * 30.0, d.y * 30.0, d.z * 30.0))) + 0.5 * noise.noise(Vector((d.x * 70.0, d.y * 70.0, d.z * 70.0)))
        spik = {"short_fringe": 0.0013, "side_combed": 0.001, "buzz": 0.0003, "crew": 0.0005, "receding": 0.0004}.get(style, 0.0008)
        P += d * (n * spik * smoothstep(0.0, 0.1, edge))
        v.co = P; keep[v] = inr
    return obj_from(bm, "hair", [m_hair])   # замкнутая оболочка: вне волосистой части она скрыта под кожей, граница получается ровной

def build_hair_long(h, style, m_hair, rnd):
    """Полотна длинных волос: от макушки вниз по бокам и сзади, обрамляют лицо."""
    length = (h.chin + 0.10) if style == "bob" else (h.chin + 0.27)
    amp = 0.0015 if style == "bob" else 0.008
    cols, rows = 72, 40
    bm = bmesh.new(); grid = []
    for i in range(cols + 1):
        th = math.radians(-124.0 + 248.0 * i / cols)      # 0° — затылок; ±124° — пряди у лица, перед ушами
        sx, sy = math.sin(th), math.cos(th)
        col = []
        for j in range(rows + 1):
            t = j / rows
            z = 0.05 - t * (0.05 + length)
            flare = 1.0 + 0.10 * smoothstep(0.0, 0.5, t) - (0.16 * smoothstep(0.75, 1.0, t) if style == "bob" else 0.0)
            rx = (h.hw + 0.011) * flare; ry = ((h.back if sy > 0 else h.front * 0.8) + 0.011) * flare
            wave = amp * math.sin(t * 16.0 + i * 0.55) * smoothstep(0.15, 0.5, t) + 0.004 * noise.noise(Vector((i * 0.4, j * 0.25, 1.7)))
            front = smoothstep(0.80, 1.0, abs(th) / math.radians(124.0))      # передние пряди ложатся на плечи и чуть вперёд
            x = sx * (rx + wave); y = sy * (ry + wave) - front * 0.018 * t
            if z > 0.0:        # верх полотна уходит под «шапку» волос
                kk = 1.0 - 0.1 * smoothstep(0.0, 0.05, z); x *= kk; y *= kk
            col.append(bm.verts.new((x, y, z)))
        grid.append(col)
    for i in range(cols):
        for j in range(rows):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    o = obj_from(bm, "hair_long", [m_hair])
    sm = o.modifiers.new("s", "SOLIDIFY"); sm.thickness = 0.012; sm.offset = 0.0
    return o

def setup_render(h):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 40
    try: sc.cycles.use_denoising = True
    except Exception: pass
    sc.render.resolution_x = 1200; sc.render.resolution_y = 1500; sc.render.film_transparent = False
    sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new("w"); w.use_nodes = True; sc.world = w
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.42, 0.45, 0.5, 1.0); w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.75
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = 85
    target = Vector((0, 0.01, -0.075)); pos = Vector((0.22, -1.3, -0.02))
    cam.location = pos; cam.rotation_euler = (target - pos).to_track_quat('-Z', 'Y').to_euler()
    for name, loc, energy, size in (("key", (-0.5, -0.8, 0.5), 11, 0.8), ("fill", (0.7, -0.6, 0.1), 4, 1.0), ("rim", (0.2, 0.8, 0.5), 9, 0.5)):
        l = bpy.data.lights.new(name, 'AREA'); l.energy = energy; l.size = size
        o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (target - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

def make(pid, info):
    reset()
    rnd = random.Random(hash(pid) & 0xffff)
    p = PEOPLE[pid]; h = Head(pid, info)
    img = bpy.data.images.load(os.path.join(TEX, pid + ".png"))
    b, g, r = info["skin_bgr"]; skin_c = (r / 255.0, g / 255.0, b / 255.0)
    m_face = material("face", skin_c, 0.55, img); m_skin = material("skin", skin_c, 0.55)
    m_hair = material("hair", p["hc"], 0.5); m_cloth = material("cloth", p["cloth"], 0.8)
    head = build_head(h, m_face, m_skin)
    extra = build_ears_neck(h, m_skin, m_cloth, True, p)
    style = p["hair"]
    hair = [build_hair_cap(h, style, m_hair, rnd)]
    if style in ("bob", "long_wavy"): hair.append(build_hair_long(h, style, m_hair, rnd))
    # портрет
    os.makedirs(OUT_PNG, exist_ok=True)
    setup_render(h)
    bpy.context.scene.render.filepath = os.path.join(OUT_PNG, pid + ".png")
    bpy.ops.render.render(write_still=True)
    # модель для игры: без плеч и ворота
    for o in list(bpy.context.scene.collection.objects):
        if o.name.startswith(("shoulders", "collar")) or o.type in ('CAMERA', 'LIGHT'): bpy.data.objects.remove(o, do_unlink=True)
    try:
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT_GLB, pid + ".glb"), export_format='GLB', export_apply=True, export_yup=True)
    except Exception as e:
        print("GLB не экспортирован:", e)
    print("ГОТОВО", pid)

if __name__ == "__main__":
    info = json.load(open(os.path.join(TEX, "info.json")))
    ids = [a for a in sys.argv[1:] if a in PEOPLE] or list(PEOPLE.keys())
    for pid in ids: make(pid, info[pid])
