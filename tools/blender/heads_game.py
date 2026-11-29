"""Головы персонажей для игры (GLB): та же геометрия, что в портретах heads2.py, но без бюста, с волосами в виде
меша (оболочка на коже головы + ленты прядей для длинных причёсок) — волосяные кривые Cycles в glTF не экспортируются.
Начало координат — центр головы на линии зрачков; лицо смотрит в −Y Blender (в Godot — +Z).
Запуск: PYTHONPATH=<bpy> python3 heads_game.py landmarks.json [id ...]   →  game/assets/heads/<id>.glb"""
import sys, os, json, math, random
import bpy, bmesh
from mathutils import Vector
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heads2 as H
from heads2 import smooth, material, link, Face, Body, PEOPLE

OUT = os.path.join(H.ROOT, "game/assets/heads")

def build_neck(B, m_skin):
    """Шея от основания черепа до ворота: сечения из Body.section (суперэллипс), без бюста."""
    z0 = B.F.chin_z + 0.085; z1 = B.F.chin_z - 0.13        # верх шеи глубоко внутри черепа (торец не виден), низ уходит под воротник куртки
    k = B.p["neck"]; rmax = 0.052 * k; rmaxy = 0.056 * k    # обхват шеи ≈ 36 см у мужчин; без «юбки» трапеций
    bm = bmesh.new(); seg = 28; rings = []
    for i in range(13):
        z = z0 + (z1 - z0) * i / 12.0
        yc, rx, ry = B.section(z)
        top = 1.0 - 0.18 * smooth(0.0, 1.0, 1.0 - i / 4.0) if i < 4 else 1.0    # у основания черепа шея чуть уже и плавно входит в голову
        rx = min(rx, rmax) * top; ry = min(ry, rmaxy) * top
        rings.append([bm.verts.new((math.sin(2 * math.pi * k / seg) * rx, yc + math.cos(2 * math.pi * k / seg) * ry, z)) for k in range(seg)])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(seg): bm.faces.new((r0[k], r0[(k + 1) % seg], r1[(k + 1) % seg], r1[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("neck"); bm.to_mesh(me); bm.free()
    return link(me, "neck", [m_skin])

def hair_shell(B, style, m_hair):
    """Оболочка волос на волосистой части головы: толщина по типу причёски, сходит на нет у границы."""
    th = {"buzz": 0.0035, "crew": 0.006, "receding": 0.005, "short_fringe": 0.011, "side_combed": 0.016, "bob": 0.012, "long_wavy": 0.012}[style]
    th *= B.p.get("volume", 1.0) ** 0.6
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=64, radius=1.0)
    keep = {}
    for v in bm.verts:
        d = v.co.normalized(); m = H.hair_margin(B, d, style)
        t = th * (0.55 + 0.9 * smooth(0.2, 0.95, d.z)) if style in ("short_fringe", "side_combed", "bob", "long_wavy") else th
        t = -0.004 + (t + 0.004) * smooth(-0.05, 0.16, m)
        n = np.sin(d.x * 61.0 + d.z * 37.0) * np.sin(d.y * 47.0 - d.z * 29.0)
        v.co = B.skull(d) + d * (t + 0.0006 * float(n)); keep[v] = m
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if min(keep[v] for v in f.verts) <= -0.04], context='FACES')
    me = bpy.data.meshes.new("hair_shell"); bm.to_mesh(me); bm.free()
    return link(me, "hair_shell", [m_hair])

def hair_ribbons(B, style, m_hair, rnd, count=420, width=0.0135):
    """Свисающие пряди длинных волос лентами (по прядям из gen_strands)."""
    strands = [s for s in H.gen_strands(B, style, rnd) if len(s) >= 5]
    rnd.shuffle(strands)
    bm = bmesh.new()
    for st in strands[:count]:
        pts = [Vector(p) for p in st[::max(1, len(st) // 14)]] + [Vector(st[-1])]
        L, R = [], []
        for i, p in enumerate(pts):
            a = pts[max(i - 1, 0)]; b = pts[min(i + 1, len(pts) - 1)]
            t = (b - a); t = t.normalized() if t.length > 1e-6 else Vector((0, 0, -1))
            side = t.cross(Vector((0, -1, 0)))
            side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
            w = width * (1.0 - 0.45 * i / max(1, len(pts) - 1)) * rnd.uniform(0.85, 1.25)
            L.append(bm.verts.new(p - side * w)); R.append(bm.verts.new(p + side * w))
        for i in range(len(pts) - 1): bm.faces.new((L[i], R[i], R[i + 1], L[i + 1]))
    me = bpy.data.meshes.new("hair_ribbons"); bm.to_mesh(me); bm.free()
    return link(me, "hair_ribbons", [m_hair])

def beard_shell(F, color):
    """Борода и усы: слой поверх сетки лица — подбородок и челюсть ниже нижней губы, щёки у уголков рта, усы над верхней губой.
    Рот остаётся открытым; толщина 3,5 мм с шумом, на краях сходит на нет."""
    P = F.P; z_low = P[17, 2]; z_mouth = P[14, 2]; z_up = P[0, 2]; z_nose = P[2, 2]
    def mask(i):
        x, z = abs(P[i, 0]), P[i, 2]
        if z < z_low - 0.001: return 1.0
        if x > 0.032 and z < z_mouth + 0.012 + 0.02 * smooth(0.04, 0.08, x): return 1.0
        if x < 0.034 and z_up + 0.001 < z < z_nose - 0.004: return 1.0
        return 0.0
    bm = bmesh.new(); vm = {}
    for a, b, c in F.tris:
        if mask(a) and mask(b) and mask(c):
            vs = []
            for i in (a, b, c):
                if i not in vm: vm[i] = bm.verts.new(tuple(P[i]))
                vs.append(vm[i])
            try: bm.faces.new(vs)
            except ValueError: pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum(f.normal.y for f in bm.faces) > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    for v in bm.verts:
        n = v.normal if v.normal.length > 0 else Vector((0, -1, 0))
        k = 0.0035 + 0.0009 * math.sin(v.co.x * 330.0) * math.sin(v.co.z * 290.0)
        v.co += n * k
    me = bpy.data.meshes.new("beard"); bm.to_mesh(me); bm.free()
    return link(me, "beard", [material("beard", color, 0.75)])

HELMET_PROF = [(-0.012, 0.118), (0.008, 0.122), (0.034, 0.120), (0.062, 0.113), (0.088, 0.101), (0.109, 0.080), (0.122, 0.051), (0.128, 0.020), (0.129, 0.0)]   # как в body.py: helmet()
def clip_to_helmet(obj, clearance=0.008):
    """Волосы не должны выходить за внутреннюю поверхность каски: точки выше ободка прижимаются внутрь эллипсоида каски
    (центр (0, 0.012, 0.034), наклон −6°, оси 0,88 и 1,06). Ниже ободка (локоны на шее и висках) волосы не трогаем."""
    from mathutils import Matrix
    mx = Matrix.Rotation(math.radians(-6.0), 3, 'X'); mxi = mx.inverted(); c = Vector((0, 0.012, 0.034))
    def rin(h):
        h = max(HELMET_PROF[0][0], min(HELMET_PROF[-1][0], h))
        for (h0, r0), (h1, r1) in zip(HELMET_PROF, HELMET_PROF[1:]):
            if h <= h1: return (r0 + (r1 - r0) * (h - h0) / (h1 - h0)) - clearance
        return 0.0
    n = 0
    for v in obj.data.vertices:
        q = mxi @ (v.co - c)
        if q.z < -0.004: continue
        hh = min(q.z, 0.121); r = max(0.004, rin(hh))
        k = math.sqrt((q.x / (0.88 * r)) ** 2 + (q.y / (1.06 * r)) ** 2)
        if k > 1.0 or q.z > hh:
            if k > 1.0: q.x /= k; q.y /= k
            q.z = hh; v.co = mx @ q + c; n += 1
    return n

def make_game(pid, data):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rnd = random.Random(sum(ord(c) for c in pid)); p = PEOPLE[pid]
    F = Face(pid, data[pid], data["_tess"], data["_oval"]); B = Body(F, p)
    img = bpy.data.images.load(F.tex_path)
    m_face = material("face", F.skin, 0.6, img); m_skin = material("skin", F.skin, 0.6)
    m_scalp = material("scalp", tuple(0.55 * a + 0.45 * b for a, b in zip(p["hc"], F.skin)) if p["hair"] in ("buzz", "receding", "crew") else p["hc"], 0.8)
    m_hair = material("hair", p["hc"], 0.55)
    H.build_face(F, m_face, B); H.build_skull(B, m_skin, m_scalp, p["hair"], m_face); H.build_ears(B, m_skin)
    build_neck(B, m_skin); hair_shell(B, p["hair"], m_hair)
    if p.get("beard"): beard_shell(F, p["beard"])
    if p["hair"] in ("bob", "long_wavy"): hair_ribbons(B, p["hair"], m_hair, rnd)
    if pid != "chepeleva":   # все, кто в каске, — волосы строго под ней
        for o in bpy.data.objects:
            if o.type == 'MESH' and o.name in ("hair_shell", "hair_ribbons"): print("   волосы прижаты к каске:", o.name, clip_to_helmet(o), "вершин")
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, pid + ".glb"), export_format='GLB', export_apply=True, export_yup=True)
    tris = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
    print("ГОТОВО", pid, "полигонов:", tris, "размер файла:", os.path.getsize(os.path.join(OUT, pid + ".glb")) // 1024, "КБ")

if __name__ == "__main__":
    data = json.load(open(sys.argv[1]))
    ids = [a for a in sys.argv[2:] if a in PEOPLE] or list(PEOPLE.keys())
    for pid in ids: make_game(pid, data)
