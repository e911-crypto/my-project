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

def hair_ribbons(B, style, m_hair, rnd, count=560, width=0.0125):
    """Свисающие пряди длинных волос: ленты лежат по поверхности причёски (поперёк — по касательной к голове), сечение выпуклое
    (три точки), нижний край подрезан по ровной линии с лёгкой волной — без «лесенки»."""
    strands = [s for s in H.gen_strands(B, style, rnd) if len(s) >= 5]
    rnd.shuffle(strands); strands = strands[:count]
    ends = sorted(float(st[-1][2]) for st in strands)
    z_hem = ends[int(len(ends) * 0.62)] if ends else -0.2            # линия подрезки: длиннее неё пряди укорачиваются
    bm = bmesh.new()
    for st in strands:
        pts = [Vector(p) for p in st[::max(1, len(st) // 16)]] + [Vector(st[-1])]
        ang = math.atan2(pts[0].x, pts[0].y - B.cy)
        zc = z_hem + 0.004 * math.sin(ang * 5.0) + rnd.uniform(-0.002, 0.002)
        cut = []
        for i, p in enumerate(pts):
            if p.z >= zc or i == 0: cut.append(p)
            else:
                a = cut[-1]; t = (a.z - zc) / max(1e-6, a.z - p.z); cut.append(a.lerp(p, max(0.0, min(1.0, t)))); break
        pts = cut
        if len(pts) < 3: continue
        L, C, R = [], [], []
        wk = rnd.uniform(0.9, 1.25)
        for i, p in enumerate(pts):
            a = pts[max(i - 1, 0)]; b = pts[min(i + 1, len(pts) - 1)]
            t = (b - a); t = t.normalized() if t.length > 1e-6 else Vector((0, 0, -1))
            n = Vector((p.x, p.y - B.cy, 0.0)); n = n.normalized() if n.length > 1e-4 else Vector((0, 1, 0))     # наружу от оси головы
            side = t.cross(n); side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
            w = width * wk * (1.0 - 0.3 * i / max(1, len(pts) - 1))
            L.append(bm.verts.new(p - side * w)); C.append(bm.verts.new(p + n * w * 0.32)); R.append(bm.verts.new(p + side * w))
        for i in range(len(pts) - 1):
            for q0, q1 in ((L, C), (C, R)):
                f = bm.faces.new((q0[i], q1[i], q1[i + 1], q0[i + 1])); f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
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
    bm = bmesh.new(); vm = {}; order = []
    for a, b, c in F.tris:
        if mask(a) and mask(b) and mask(c):
            vs = []
            for i in (a, b, c):
                if i not in vm: vm[i] = bm.verts.new(tuple(P[i])); order.append(i)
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
    o = link(me, "beard", [material("beard", color, 0.75)])
    W = jaw_weight(F); o.shape_key_add(name="Basis"); kj = o.shape_key_add(name="jaw")      # борода двигается вместе с челюстью
    for v in me.vertices:
        if v.index < len(order) and W[order[v.index]] > 0.001: kj.data[v.index].co = jaw_move(v.co.copy(), float(W[order[v.index]]))
    return o

# ------------------------------------------------------------------ мимика: моргание, челюсть, глаза
EYES = {"R": {"up": [246, 161, 160, 159, 158, 157, 173], "lo": [7, 163, 144, 145, 153, 154, 155], "c": (33, 133), "iris": 468, "rim": (469, 470, 471, 472)},
        "L": {"up": [466, 388, 387, 386, 385, 384, 398], "lo": [249, 390, 373, 374, 380, 381, 382], "c": (263, 362), "iris": 473, "rim": (474, 475, 476, 477)}}
LIP_LOW = [146, 91, 181, 84, 17, 314, 405, 321, 375, 77, 90, 180, 85, 16, 315, 404, 320, 307, 96, 89, 179, 86, 15, 316, 403, 319, 325, 95, 88, 178, 87, 14, 317, 402, 318, 324]
LIP_UPP = [185, 40, 39, 37, 0, 267, 269, 270, 409, 184, 74, 73, 72, 11, 302, 303, 304, 408, 183, 42, 41, 38, 12, 268, 271, 272, 407, 191, 80, 81, 82, 13, 312, 311, 310, 415]
LIP_CORNER = [61, 76, 62, 78, 291, 306, 292, 308]
LIP_LOW_OUT = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291]
JAW_HINGE = Vector((0.0, 0.012, -0.022)); JAW_ANGLE = 0.20        # ось височно-нижнечелюстного сустава и угол полного открытия рта (рад.)

def _curve(P, idx):
    pts = sorted([(float(P[i, 0]), float(P[i, 1]), float(P[i, 2])) for i in idx])
    xs = np.array([q[0] for q in pts]); ys = np.array([q[1] for q in pts]); zs = np.array([q[2] for q in pts])
    return (lambda x: float(np.interp(x, xs, ys))), (lambda x: float(np.interp(x, xs, zs))), float(xs[0]), float(xs[-1])

def eye_params(F):
    """Центр и радиус глазного яблока, размер радужки — по векам и точкам радужки с фотографии."""
    out = {}
    for sd, E in EYES.items():
        P = F.P; c0, c1 = E["c"]
        yu, zu, x0, x1 = _curve(P, E["up"] + [c0, c1]); yl, zl, _, _ = _curve(P, E["lo"] + [c0, c1])
        w = x1 - x0; r = max(0.0100, min(0.0128, 0.43 * w))
        cx = min(max(float(P[E["iris"], 0]), x0 + 0.3 * w), x1 - 0.3 * w)
        ir = float(np.mean([np.linalg.norm(P[k, [0, 2]] - P[E["iris"], [0, 2]]) for k in E["rim"]]))
        ir = max(0.215 * w, min(0.24 * w, ir * 1.1))                             # диаметр радужки ≈ 0,43–0,48 длины глазной щели
        lo_, hi_ = zl(cx) + ir - 0.0012, zu(cx) - ir + 0.0020                     # верхнее веко прикрывает край радужки на ~2 мм
        cz = min(max(float(P[E["iris"], 2]), lo_), hi_) if lo_ <= hi_ else 0.5 * (zu(cx) + zl(cx)) + 0.0004
        cy = min(yu(cx), yl(cx)) + r - 0.0008                                   # полюс глаза на 0,8 мм впереди кромки век
        out[sd] = {"c": Vector((cx, cy, cz)), "r": r, "iris": min(ir, r * 0.56), "x0": x0, "x1": x1, "yu": yu, "zu": zu, "yl": yl, "zl": zl, "w": w}
    return out

def jaw_weight(F):
    """Вес нижней челюсти для каждой из 468 точек лица: нижняя губа и подбородок двигаются, верхняя губа и уголки рта — нет."""
    P = F.P; W = np.zeros(468, dtype=np.float32)
    xa, xb = float(P[78, 0]), float(P[308, 0]); xm = 0.5 * (xa + xb); hw = max(1e-4, 0.5 * abs(xb - xa))
    _, zo, xo0, xo1 = _curve(P, LIP_LOW_OUT)
    zc = 0.5 * (float(P[61, 2]) + float(P[291, 2]))
    def lipfall(x): return float(max(0.0, 1.0 - (abs(x - xm) / hw) ** 3))
    up = set(LIP_UPP) | set(LIP_CORNER); low = set(LIP_LOW)
    for i in range(468):
        x, y, z = (float(v) for v in P[i])
        if i in up: continue
        if i in low: W[i] = lipfall(x); continue
        if xo0 <= x <= xo1:
            d = zo(x) - z
            if d > 0: W[i] = lipfall(x) + (1.0 - lipfall(x)) * smooth(0.0, 0.012, d)
        else:
            d = zc - (abs(x - xm) - 0.5 * (xo1 - xo0)) * 1.0 - z
            W[i] = smooth(0.0, 0.022, d)
    return W

def jaw_move(p, w, k=1.0):
    from mathutils import Matrix
    return JAW_HINGE + Matrix.Rotation(JAW_ANGLE * w * k, 3, 'X') @ (p - JAW_HINGE)

def animate_face(o, F, EP):
    """Сглаживание сетки лица запекается, затем добавляются формы «blink» (моргание) и «jaw» (открытый рот)."""
    W = jaw_weight(F); vg = o.vertex_groups.new(name="jaw"); n0 = len(o.data.vertices)
    for i in range(468):
        if W[i] > 0.001: vg.add([i], float(W[i]), 'REPLACE')
    for k, ri in enumerate(F.ring):                                             # край лица, уходящий под челюсть
        for j, kk in ((468 + 2 * k, 0.8), (468 + 2 * k + 1, 0.4)):
            if j < n0 and W[ri] > 0.001: vg.add([j], float(W[ri]) * kk, 'REPLACE')
    sub = o.modifiers.new("sub", "SUBSURF"); sub.levels = 2; sub.render_levels = 2; sub.boundary_smooth = 'ALL'
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    o.modifiers.clear(); old = o.data; o.data = me; bpy.data.meshes.remove(old)
    gi = o.vertex_groups["jaw"].index
    wj = [0.0] * len(me.vertices)
    for v in me.vertices:
        for g in v.groups:
            if g.group == gi: wj[v.index] = g.weight
    # веки не должны проваливаться в глазное яблоко: точки внутри сферы выталкиваются вперёд
    def out_of_eye(p):
        for E in EP.values():
            C = E["c"]; R = E["r"] + 0.0006; dx = p.x - C.x; dz = p.z - C.z; q = R * R - dx * dx - dz * dz
            if q > 0 and p.y > C.y - math.sqrt(q) and p.y < C.y: p = Vector((p.x, C.y - math.sqrt(q), p.z))
        return p
    for v in me.vertices: v.co = out_of_eye(v.co.copy())
    o.shape_key_add(name="Basis"); kb = o.shape_key_add(name="blink"); kj = o.shape_key_add(name="jaw")
    for v in me.vertices:
        p = v.co.copy(); q = p.copy()
        for E in EP.values():
            if E["x0"] - 0.0005 <= p.x <= E["x1"] + 0.0005:
                zu, zl = E["zu"](p.x), E["zl"](p.x); gap = max(0.0, zu - zl); s = E["w"] / 0.029; t = p.z - zu
                if t >= -0.3 * gap - 0.0005:
                    if t < 0.013 * s:
                        w = 1.0 - smooth(0.0, 0.013 * s, max(t, 0.0))
                        q = Vector((p.x, p.y + (E["yl"](p.x) - E["yu"](p.x)) * w, p.z - gap * 0.94 * w))
                elif zl - p.z < 0.007 * s:
                    w = 1.0 - smooth(0.0, 0.007 * s, max(zl - p.z, 0.0)); q = Vector((p.x, p.y, p.z + gap * 0.06 * w))
        kb.data[v.index].co = out_of_eye(q)
        kj.data[v.index].co = jaw_move(p, wj[v.index]) if wj[v.index] > 0.001 else p
    o.vertex_groups.clear()

LASH_K = {"zhakhina": 0.8, "ivanova": 1.0}      # длина ресниц по фото: у Сабины естественные, у Лизы — выразительные

def lash_texture():
    """Текстура ресниц (общая, процедурная): отдельные тёмные волоски от кромки века (низ) к кончикам (верх),
    разной длины, сужаются к концу и наклонены к внешнему уголку глаза."""
    from PIL import Image, ImageDraw, ImageFilter
    path = os.path.join(H.ROOT, "game/assets/textures/lashes.png")
    if os.path.exists(path) and os.path.getsize(path) > 0 and "--newlashes" not in sys.argv: return path
    # тонкие отдельные волоски (не «гребёнка»): реже, тоньше, у корня не сливаются в полосу, кончики прозрачнее
    W_, H_ = 1024, 192; im = Image.new("RGBA", (W_, H_), (30, 22, 18, 0)); d = ImageDraw.Draw(im); rr = random.Random(11)
    for k in range(115):
        u0 = rr.uniform(8, W_ - 8); ln = rr.uniform(0.55, 1.0) * (H_ - 10); sl = rr.uniform(0.15, 0.35) * ln
        n = 14; pts = [(u0 + sl * (t / n) ** 1.7, H_ - 3 - ln * (t / n)) for t in range(n + 1)]
        for t in range(n):
            wdt = 2.4 * (1.0 - t / n) ** 0.8 + 0.7; a = int(235 * (1.0 - 0.7 * (t / n) ** 1.5))
            d.line([pts[t], pts[t + 1]], fill=(28, 20, 17, a), width=max(1, int(round(wdt))))
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    os.makedirs(os.path.dirname(path), exist_ok=True); im.save(path); return path

def build_lashes(F, EP, fem):
    """Ресницы верхнего века: лента прядей вдоль кромки, загнутых вперёд и вверх, у внешнего уголка длиннее;
    форма «blink» опускает их вместе с кромкой века (при закрытом глазе ресницы смотрят вперёд-вниз)."""
    img = bpy.data.images.load(lash_texture())
    m = bpy.data.materials.new("lashes"); m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF"); bsdf.inputs["Roughness"].default_value = 0.6
    t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = img; t.extension = 'EXTEND'
    m.node_tree.links.new(t.outputs["Color"], bsdf.inputs["Base Color"]); m.node_tree.links.new(t.outputs["Alpha"], bsdf.inputs["Alpha"])
    try: m.blend_method = 'CLIP'; m.alpha_threshold = 0.35
    except Exception: pass
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new(); rows_all = []; closed = []
    N = 20; L0 = (0.0088 if fem else 0.0065) * float(LASH_K.get(F.pid, 1.0))
    for sd, E in EP.items():
        x0, x1, w = E["x0"], E["x1"], E["w"]
        gap = lambda x: max(0.0, E["zu"](x) - E["zl"](x))
        cols = []
        for i in range(N):
            x = x0 + w * (0.08 + 0.9 * i / (N - 1))
            t_out = (x1 - x) / w if sd == "R" else (x - x0) / w          # 1 — у внешнего уголка
            L = L0 * (0.7 + 0.45 * t_out) * (0.75 + 0.25 * math.sin(math.pi * min(1.0, (x - x0) / w)))
            side = -1.0 if sd == "R" else 1.0
            root = Vector((x, E["yu"](x) - 0.0004, E["zu"](x) + 0.0002))
            b = Vector((side * 0.12 * t_out, -0.8, 0.62)).normalized(); c = Vector((side * 0.2 * t_out, -0.42, 0.9)).normalized()
            mid = root + b * L * 0.5; tip = mid + c * L * 0.5
            dz = -gap(x) * 0.94; dy = (E["yl"](x) - E["yu"](x))
            rc = root + Vector((0.0, dy, dz)); mc = rc + Vector((0.0, -0.95, -0.2)).normalized() * L * 0.5; tc = mc + Vector((0.0, -0.8, -0.5)).normalized() * L * 0.5
            u = (i / (N - 1)) if sd == "L" else 1.0 - i / (N - 1)
            cols.append(([root, mid, tip], [rc, mc, tc], u))
        vs = [[bm.verts.new(p) for p in col[0]] for col in cols]
        for i in range(N - 1):
            for r in range(2):
                f = bm.faces.new((vs[i][r], vs[i + 1][r], vs[i + 1][r + 1], vs[i][r + 1]))
                for lp, (ci, rr_) in zip(f.loops, ((i, r), (i + 1, r), (i + 1, r + 1), (i, r + 1))):
                    lp[uvl].uv = (cols[ci][2], rr_ / 2.0)
        for col, vv in zip(cols, vs):
            for k in range(3): closed.append((vv[k], col[1][k]))
    bm.verts.index_update(); cmap = {v.index: pc for v, pc in closed}
    me = bpy.data.meshes.new("lashes"); bm.to_mesh(me); bm.free()
    o = link(me, "lashes", [m])
    o.shape_key_add(name="Basis"); kb = o.shape_key_add(name="blink")
    for v in me.vertices: kb.data[v.index].co = cmap[v.index]
    return o

def build_eyes(F, EP, m_white, m_bg):
    """Глазные яблоки (отдельные объекты eye_L / eye_R с началом координат в центре глаза — в игре поворачиваются) и подложка в уголках."""
    img = np.asarray(__import__("PIL.Image", fromlist=["Image"]).open(F.tex_path).convert("RGB")).astype(np.float32) / 255.0
    hh, ww = img.shape[:2]
    for sd, E in EP.items():
        EE = EYES[sd]; cols = []
        for k in EE["rim"]:
            uv = 0.5 * F.uv[EE["iris"]] + 0.5 * F.uv[k]; px = int(uv[0] * (ww - 1)); py = int((1.0 - uv[1]) * (hh - 1))
            cols.append(img[max(0, py - 2):py + 3, max(0, px - 2):px + 3].reshape(-1, 3))
        ic = np.median(np.concatenate(cols), axis=0); lum = float(ic @ np.array([0.299, 0.587, 0.114]))
        ic = np.clip(ic * (min(0.30, max(0.12, lum)) / max(lum, 1e-3)), 0.02, 0.5)
        m_iris = material("iris_" + sd, tuple(float(v) for v in ic), 0.35); m_pupil = material("pupil_" + sd, (0.01, 0.01, 0.012), 0.2)
        m_limb = material("limbus_" + sd, tuple(float(v) * 0.45 for v in ic), 0.4)
        r = E["r"]; a_i = math.asin(min(0.95, E["iris"] / r)); a_p = a_i * 0.36
        bm = bmesh.new(); segs = 28; rings = []
        angs = [0.0, a_p * 0.5, a_p, a_p + 0.012, (a_p + a_i) * 0.5, a_i - 0.03, a_i, a_i + 0.035] + [a_i + 0.035 + (math.pi * 0.62 - a_i - 0.035) * k / 6 for k in range(1, 7)]
        top = bm.verts.new((0, -r, 0))
        for a in angs[1:]:
            rings.append([bm.verts.new((r * math.sin(a) * math.cos(2 * math.pi * k / segs), -r * math.cos(a), r * math.sin(a) * math.sin(2 * math.pi * k / segs))) for k in range(segs)])
        def mat_of(a): return 1 if a <= a_p + 1e-6 else (2 if a <= a_i - 0.03 + 1e-6 else (3 if a <= a_i + 0.035 + 1e-6 else 0))
        for k in range(segs):
            f = bm.faces.new((top, rings[0][(k + 1) % segs], rings[0][k])); f.material_index = 1; f.smooth = True
        for j in range(len(rings) - 1):
            for k in range(segs):
                f = bm.faces.new((rings[j][k], rings[j][(k + 1) % segs], rings[j + 1][(k + 1) % segs], rings[j + 1][k])); f.material_index = mat_of(angs[j + 2]); f.smooth = True
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new("eye_" + sd); bm.to_mesh(me); bm.free()
        o = link(me, "eye_" + sd, [m_white, m_pupil, m_iris, m_limb]); o.location = E["c"]
    # подложка: уплощённые полуэллипсоиды за уголками глаз (слёзное мясцо и склера в тени)
    bm = bmesh.new()
    for sd, E in EP.items():
        C = E["c"] + Vector((0, 0.002, 0)); rx = E["w"] * 0.5; ry = E["r"] * 0.42; rz = E["r"] * 0.8; rows = []
        for i in range(7):
            v = -math.pi / 2 + math.pi * i / 6
            rows.append([bm.verts.new((C.x + rx * math.cos(v) * math.cos(math.pi * k / 10), C.y - ry * math.cos(v) * math.sin(math.pi * k / 10), C.z + rz * math.sin(v))) for k in range(11)])
        for i in range(6):
            for k in range(10): bm.faces.new((rows[i][k], rows[i][k + 1], rows[i + 1][k + 1], rows[i + 1][k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum(f.normal.y for f in bm.faces) > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new("eye_bg"); bm.to_mesh(me); bm.free(); link(me, "eye_bg", [m_bg])

def build_mouth(F):
    """Полость рта, верхние зубы (неподвижны), нижние зубы и язык (двигаются с челюстью — форма «jaw»)."""
    P = F.P; xa, xb = float(P[78, 0]), float(P[308, 0]); xm = 0.5 * (xa + xb); hw = 0.5 * abs(xb - xa)
    yl = max(float(P[13, 1]), float(P[14, 1])) + 0.0025; zl = 0.5 * (float(P[13, 2]) + float(P[14, 2]))
    dyc = max(0.008, 0.5 * (float(P[78, 1]) + float(P[308, 1])) - (yl - 0.0025) + 0.003)     # уголки рта глубже середины: полость и зубы идут дугой
    m_cav = material("mouth_dark", (0.10, 0.03, 0.03), 0.9); m_teeth = material("teeth", (0.88, 0.86, 0.80), 0.3); m_tongue = material("tongue", (0.62, 0.30, 0.30), 0.6)
    bm = bmesh.new(); jawv = []
    # полость: задняя половина эллипсоида, нормали внутрь (к зрителю)
    rows = []
    for i in range(9):
        v = -math.pi / 2 + math.pi * i / 8
        rows.append([bm.verts.new((xm + hw * 0.96 * math.cos(v) * math.cos(math.pi * k / 12), yl + 0.0035 + dyc * (math.cos(v) * math.cos(math.pi * k / 12)) ** 2 + 0.034 * math.cos(v) * math.sin(math.pi * k / 12), zl - 0.004 + 0.014 * math.sin(v))) for k in range(13)])
    for i in range(8):
        for k in range(12):
            f = bm.faces.new((rows[i][k], rows[i + 1][k], rows[i + 1][k + 1], rows[i][k + 1])); f.material_index = 0
    for i in range(4):                                    # нижняя половина полости опускается с челюстью
        jawv += rows[i]
    def arch(t): return xm + t * hw * 0.84, yl + 0.0005 + dyc * t * t
    def teeth(z_top, z_bot, moving, thick=0.0022):
        n = 14; fr = []; bk = []
        for i in range(n + 1):
            t = -1.0 + 2.0 * i / n; x, y = arch(t); k = 1.0 - 0.35 * abs(t) ** 2
            zt, zb = z_top, z_top + (z_bot - z_top) * k
            fr.append((bm.verts.new((x, y, zt)), bm.verts.new((x, y, zb)))); bk.append((bm.verts.new((x, y + thick, zt)), bm.verts.new((x, y + thick, zb))))
        for i in range(n):
            for quad in ((fr[i][0], fr[i][1], fr[i + 1][1], fr[i + 1][0]), (fr[i][1], bk[i][1], bk[i + 1][1], fr[i + 1][1]), (bk[i][0], bk[i + 1][0], bk[i + 1][1], bk[i][1])):
                f = bm.faces.new(quad); f.material_index = 1
        if moving:
            for a, b in fr + bk: jawv.extend([a, b])
    teeth(zl + 0.0075, zl - 0.0042, False)               # верхние: кромка чуть ниже линии смыкания губ
    teeth(zl - 0.0110, zl + 0.0002, True)                # нижние
    # язык
    trows = []
    for i in range(6):
        v = -math.pi / 2 + math.pi * i / 5
        trows.append([bm.verts.new((xm + hw * 0.62 * math.cos(v) * math.cos(2 * math.pi * k / 12), yl + 0.019 + 0.017 * math.cos(v) * math.sin(2 * math.pi * k / 12), zl - 0.0085 + 0.0045 * math.sin(v))) for k in range(12)])
    for i in range(5):
        for k in range(12):
            f = bm.faces.new((trows[i][k], trows[i][(k + 1) % 12], trows[i + 1][(k + 1) % 12], trows[i + 1][k])); f.material_index = 2
    for row in trows: jawv += row
    faces_t = [f for f in bm.faces if f.material_index != 0]
    bmesh.ops.recalc_face_normals(bm, faces=faces_t)
    bm.verts.index_update(); jset = set(v.index for v in jawv)
    me = bpy.data.meshes.new("mouth_in"); bm.to_mesh(me); bm.free()
    o = link(me, "mouth_in", [m_cav, m_teeth, m_tongue])
    o.shape_key_add(name="Basis"); kj = o.shape_key_add(name="jaw")
    for v in me.vertices:
        if v.index in jset: kj.data[v.index].co = jaw_move(v.co.copy(), 1.0)
    return o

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

def render_anim(pid, fo):
    """Проверочный лист мимики: спокойное лицо, моргание, открытый рот, взгляд в сторону."""
    from PIL import Image
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 40; sc.cycles.device = 'CPU'; sc.render.resolution_x = 760; sc.render.resolution_y = 900
    w = bpy.data.worlds.new("w"); w.use_nodes = True; sc.world = w; w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.45, 0.48, 0.52, 1.0)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85
    extra = [cam]
    for nm, loc, e in (("k", (-0.5, -0.9, 0.45), 30), ("f", (0.7, -0.8, 0.0), 14), ("r", (0.0, 0.6, 0.5), 12)):
        l = bpy.data.lights.new(nm, 'AREA'); l.energy = e; l.size = 0.6; lo = bpy.data.objects.new(nm, l); sc.collection.objects.link(lo); lo.location = loc
        lo.rotation_euler = (Vector((0, 0, -0.03)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); extra.append(lo)
    kb = fo.data.shape_keys.key_blocks; mo = bpy.data.objects["mouth_in"].data.shape_keys.key_blocks; eyes = [bpy.data.objects["eye_L"], bpy.data.objects["eye_R"]]
    tiles = []
    for nm, pos, blink, jaw, yaw in (("спокойно", (0.0, -0.78, -0.02), 0, 0, 0), ("моргание", (0.0, -0.78, -0.02), 1, 0, 0), ("рот", (0.0, -0.78, -0.02), 0, 0.7, 0), ("взгляд", (0.28, -0.72, -0.02), 0, 0.3, 0.32)):
        kb["blink"].value = blink; kb["jaw"].value = jaw; mo["jaw"].value = jaw
        for e in eyes: e.rotation_euler = (0, 0, yaw)
        cam.location = pos; cam.rotation_euler = (Vector((0, 0, -0.035)) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        fp = os.path.join(H.ROOT, "shots/faces/_anim_%s_%d.png" % (pid, len(tiles))); sc.render.filepath = fp; bpy.ops.render.render(write_still=True); tiles.append(fp)
    kb["blink"].value = 0; kb["jaw"].value = 0; mo["jaw"].value = 0
    for e in eyes: e.rotation_euler = (0, 0, 0)
    for o in extra: bpy.data.objects.remove(o)
    ims = [Image.open(t) for t in tiles]; sheet = Image.new("RGB", (760 * 4, 900))
    for i, im in enumerate(ims): sheet.paste(im, (760 * i, 0))
    sheet.save(os.path.join(H.ROOT, "shots/faces/anim_%s.png" % pid))
    for t in tiles: os.remove(t)

# ------------------------------------------------------------------ головы без фотографии (остальные сотрудники)
BASE_SKIN = (0.90, 0.76, 0.66)          # светлая основа: в игре умножается на тон кожи сотрудника
GENERIC = {   # вариант: (пол, причёска, веса смешения формы лица по исходным головам — ни один вариант не повторяет конкретного человека)
    "generic_m1": (False, "crew",  {"opperman": 0.3, "tomchuk": 0.3, "petrov": 0.2, "kolodin": 0.2}),
    "generic_m2": (False, "buzz",  {"rasskazov": 0.25, "vokhtomin": 0.25, "romanko": 0.25, "kazaev": 0.25}),
    "generic_m3": (False, "crew",  {"dosbergenov": 0.3, "erkabaev": 0.25, "kazaev": 0.25, "petrov": 0.2}),
    "generic_m4": (False, "short_fringe", {"kolodin": 0.3, "romanko": 0.2, "opperman": 0.25, "vokhtomin": 0.25}),
    "generic_f1": (True, "bob",       {"zhakhina": 0.34, "ivanova": 0.33, "chepeleva": 0.33}),
    "generic_f2": (True, "long_wavy", {"ivanova": 0.4, "chepeleva": 0.4, "zhakhina": 0.2}),
}
BROWS = ([70, 63, 105, 66, 107, 55, 65, 52, 53, 46], [300, 293, 334, 296, 336, 285, 295, 282, 283, 276])
LIPS_OUT = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185]
def generic_face(gid, data):
    """Лицо без фотографии: форма — взвешенное среднее нескольких голов, текстура нарисована (брови, губы, линия ресниц)."""
    from PIL import Image, ImageDraw, ImageFilter
    fem, style, mix = GENERIC[gid]
    Fs = {k: Face(k, data[k], data["_tess"], data["_oval"]) for k in mix}
    F = next(iter(Fs.values())); F.P = sum(Fs[k].P * w for k, w in mix.items()) / sum(mix.values())
    P = F.P; x0, x1 = float(P[:468, 0].min()) - 0.012, float(P[:468, 0].max()) + 0.012; z0, z1 = float(P[:468, 2].min()) - 0.012, float(P[:468, 2].max()) + 0.012
    F.uv = np.stack([(P[:, 0] - x0) / (x1 - x0), (P[:, 2] - z0) / (z1 - z0)], axis=1)
    A = np.concatenate([P[:468], np.ones((468, 1))], axis=1); F.proj, *_ = np.linalg.lstsq(A, F.uv[:468], rcond=None)
    F.width = float(np.abs(P[F.ring, 0]).max()); F.chin_z = float(P[152, 2]); F.chin_y = float(P[152, 1]); F.top_z = float(P[10, 2]); F.skin = BASE_SKIN
    S = 1024; im = Image.new("RGB", (S, S), tuple(int(255 * c) for c in BASE_SKIN)); d = ImageDraw.Draw(im)
    def px(i): return (float(F.uv[i, 0]) * (S - 1), (1.0 - float(F.uv[i, 1])) * (S - 1))
    lip = (196, 118, 112) if fem else (188, 132, 120)
    d.polygon([px(i) for i in LIPS_OUT], fill=lip)
    d.line([px(i) for i in (61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291)], fill=tuple(int(c * 0.9) for c in lip), width=3)
    for br in BROWS:
        up = br[:5]; lo = br[5:]; d.polygon([px(i) for i in up] + [px(i) for i in reversed(lo)], fill=(70, 55, 46))
    for sd in ("R", "L"):
        E = EYES[sd]; c0, c1 = E["c"]
        up = sorted([c0, c1] + E["up"], key=lambda i: F.uv[i, 0]); lo = sorted([c0, c1] + E["lo"], key=lambda i: F.uv[i, 0])
        d.line([px(i) for i in up], fill=(48, 36, 32), width=7 if fem else 5); d.line([px(i) for i in lo], fill=(150, 112, 100), width=3)
    im = im.filter(ImageFilter.GaussianBlur(2.2))
    os.makedirs(H.TEX, exist_ok=True); F.tex_path = os.path.join(H.TEX, gid + "_photo.jpg"); im.save(F.tex_path, quality=95)
    p = {"hair": style, "hc": (0.72, 0.72, 0.72), "fem": fem, "neck": 0.95 if fem else 1.1, "gain": 1.0, "neck_len": 0.4, "volume": 1.3}
    return F, p

def npc_params(pid, rec):
    """Параметры головы для сгенерированного лица (несуществующий человек): причёска по номеру, цвет волос — с изображения над лбом."""
    fem = bool(rec.get("fem", False)); k = sum(ord(c) for c in pid)
    style = ("bob", "long_wavy")[k % 2] if fem else ("crew", "buzz", "short_fringe", "crew", "side_combed")[k % 5]
    hc = tuple(float(min(0.75, max(0.02, v))) for v in rec.get("hc", (0.15, 0.1, 0.07)))
    return {"hair": style, "hc": hc, "fem": fem, "neck": 0.95 if fem else 1.05 + 0.03 * (k % 5), "gain": 1.0, "neck_len": 0.45, "outfit": "workwear", "volume": 1.3}

def make_game(pid, data):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rnd = random.Random(sum(ord(c) for c in pid))
    if pid in GENERIC: F, p = generic_face(pid, data)
    else:
        if pid.startswith("npc_"): PEOPLE[pid] = npc_params(pid, data[pid])
        p = PEOPLE[pid]; F = Face(pid, data[pid], data["_tess"], data["_oval"])
    B = Body(F, p)
    img = bpy.data.images.load(F.tex_path)
    m_face = material("face", F.skin, 0.6, img); m_skin = material("skin", F.skin, 0.6)
    m_scalp = material("scalp", tuple(0.55 * a + 0.45 * b for a, b in zip(p["hc"], F.skin)) if p["hair"] in ("buzz", "receding", "crew") else p["hc"], 0.8)
    m_hair = material("hair", p["hc"], 0.55)
    EP = eye_params(F)
    fo = H.build_face(F, m_face, B, open_holes=True); animate_face(fo, F, EP)
    build_eyes(F, EP, material("eye_white", (0.78, 0.76, 0.74), 0.3), material("eye_bg", (0.62, 0.45, 0.42), 0.6)); build_mouth(F)
    if "--lashes" in sys.argv: build_lashes(F, EP, p["fem"])         # ресницы — по ключу (по умолчанию как раньше)
    H.build_skull(B, m_skin, m_scalp, p["hair"], m_face); H.build_ears(B, m_skin)
    build_neck(B, m_skin); hair_shell(B, p["hair"], m_hair)
    if p.get("beard"): beard_shell(F, p["beard"])
    if p["hair"] in ("bob", "long_wavy"): hair_ribbons(B, p["hair"], m_hair, rnd)
    if pid != "chepeleva":   # все, кто в каске, — волосы строго под ней
        for o in bpy.data.objects:
            if o.type == 'MESH' and o.name in ("hair_shell", "hair_ribbons"): print("   волосы прижаты к каске:", o.name, clip_to_helmet(o), "вершин")
    if "--render" in sys.argv: render_anim(pid, fo)
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, pid + ".glb"), export_format='GLB', export_apply=True, export_yup=True)
    tris = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
    print("ГОТОВО", pid, "полигонов:", tris, "размер файла:", os.path.getsize(os.path.join(OUT, pid + ".glb")) // 1024, "КБ")

if __name__ == "__main__":
    data = json.load(open(sys.argv[1]))
    for a in sys.argv[2:]:                                   # --npc=файл.json — размеченные сгенерированные лица (npc_m01, npc_f01, …)
        if a.startswith("--npc="): data.update(json.load(open(a[6:])))
    ids = [a for a in sys.argv[2:] if a in PEOPLE or a in GENERIC or (a.startswith("npc_") and a in data)]
    if "--allnpc" in sys.argv: ids = sorted(k for k in data if k.startswith("npc_"))
    if not ids: ids = list(PEOPLE.keys())
    for pid in ids: make_game(pid, data)
