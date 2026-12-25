"""Помощники для зданий промплощадки (поверх mlib): пакетная геометрия, стены с проёмами,
профлист, окна, двери, перила, лестницы, надписи кириллицей, мелкие типовые детали.
Координаты Godot: x, y — вверх, z; y = 0 — грунт. Главный фасад смотрит в −z."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mlib
from mlib import B, mat, collection, export_glb, preview, plan, profile, tube, sphere, bake_ao_and_dirt, _rot_matrix
import bpy, bmesh
from mathutils import Vector, Matrix

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
MT = {}

def glass_mat(name, color, alpha, rough=0.03):
    m = mat(name, color, rough, 0.0)
    bsdf = m.node_tree.nodes.get("Principled BSDF"); bsdf.inputs["Alpha"].default_value = alpha
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    try: m.blend_method = 'BLEND'
    except Exception: pass
    return m

def setup():
    """Сброс сцены и набор материалов."""
    mlib.reset(); mlib._MATS.clear(); MT.clear()
    d = dict(
        panel=mat("bld_panel_white", (0.6, 0.62, 0.63), 0.55),
        panel_grey=mat("bld_panel_grey", (0.42, 0.45, 0.48), 0.55),
        panel_blue=mat("bld_panel_blue", (0.04, 0.16, 0.42), 0.5),
        panel_beige=mat("bld_panel_beige", (0.66, 0.58, 0.42), 0.6),
        seam=mat("bld_seam", (0.30, 0.31, 0.33), 0.6),
        concrete=mat("bld_concrete", (0.42, 0.41, 0.39), 0.9),
        concrete_l=mat("bld_concrete_light", (0.55, 0.54, 0.51), 0.9),
        asphalt=mat("bld_floor_dark", (0.16, 0.16, 0.17), 0.85),
        floor=mat("bld_floor", (0.36, 0.37, 0.37), 0.7),
        tile=mat("bld_tile", (0.62, 0.58, 0.5), 0.5),
        roof=mat("bld_roof", (0.16, 0.19, 0.24), 0.6, 0.3),
        roof_grey=mat("bld_roof_grey", (0.38, 0.4, 0.42), 0.5, 0.5),
        pvc=mat("bld_pvc_white", (0.85, 0.85, 0.83), 0.4),
        galv=mat("bld_galv", (0.52, 0.54, 0.56), 0.4, 0.8),
        steel=mat("bld_steel_dark", (0.14, 0.15, 0.16), 0.5, 0.7),
        alu_dark=mat("bld_alu_dark", (0.035, 0.037, 0.041), 0.42, 0.35),   # алюминиевый профиль, порошковая окраска «антрацит»
        frame=mat("bld_frame_blue", (0.05, 0.12, 0.3), 0.5, 0.2),
        stainless=mat("bld_stainless", (0.7, 0.71, 0.72), 0.25, 0.9),
        black=mat("bld_black", (0.02, 0.02, 0.022), 0.6),
        rubber=mat("bld_rubber", (0.03, 0.03, 0.03), 0.9),
        yellow=mat("bld_yellow", (0.85, 0.55, 0.02), 0.5),
        red=mat("bld_red", (0.55, 0.03, 0.02), 0.45),
        green=mat("bld_green", (0.05, 0.3, 0.1), 0.5),
        blue=mat("bld_blue", (0.03, 0.15, 0.5), 0.45),
        sky=mat("bld_sky", (0.0, 0.42, 0.62), 0.5),
        orange=mat("bld_orange", (0.8, 0.25, 0.02), 0.5),
        white=mat("bld_white", (0.85, 0.85, 0.85), 0.5),
        wood=mat("bld_wood", (0.32, 0.19, 0.09), 0.7),
        wood_l=mat("bld_wood_light", (0.6, 0.45, 0.27), 0.6),
        cork=mat("bld_cork", (0.45, 0.3, 0.16), 0.9),
        dark=mat("bld_interior_dark", (0.05, 0.06, 0.07), 0.9),
        blind=mat("bld_blinds", (0.7, 0.69, 0.64), 0.7),
        brown=mat("bld_door_brown", (0.2, 0.1, 0.06), 0.5),
        door=mat("bld_door_grey", (0.3, 0.33, 0.36), 0.45, 0.3),
        lamp=mat("bld_lamp", (0.95, 0.95, 0.85), 0.2, emission=(1.0, 0.95, 0.8)),
        lamp_red=mat("bld_lamp_red", (0.8, 0.05, 0.02), 0.2, emission=(1.0, 0.05, 0.02)),
        lamp_amber=mat("bld_lamp_amber", (0.9, 0.45, 0.02), 0.2, emission=(1.0, 0.5, 0.0)),
        lcd=mat("bld_lcd", (0.05, 0.3, 0.12), 0.2, emission=(0.1, 0.9, 0.3)),
        water=glass_mat("bld_water", (0.1, 0.13, 0.1), 0.8, 0.08),
        glass=glass_mat("bld_glass", (0.10, 0.16, 0.2), 0.38),
        glass_dark=glass_mat("bld_glass_dark", (0.03, 0.05, 0.07), 0.82),
        poly=glass_mat("bld_polycarbonate", (0.35, 0.45, 0.5), 0.55, 0.3),
    )
    # отделка интерьеров: в игре материал «int_<ключ>» заменяется фототекстурой (game/scripts/world/tex_lib.gd);
    # здесь — средний цвет текстуры для превью и запекания затенения
    for k, col, r, mtl in (("tile_int", (0.72, 0.69, 0.63), 0.35, 0.0), ("tile_floor", (0.58, 0.58, 0.57), 0.35, 0.0), ("tile_wall", (0.86, 0.87, 0.87), 0.2, 0.0),
                           ("tile_antiskid", (0.45, 0.43, 0.41), 0.7, 0.0), ("lino", (0.42, 0.3, 0.2), 0.5, 0.0), ("lino_old", (0.5, 0.45, 0.38), 0.55, 0.0),
                           ("wood_light", (0.74, 0.6, 0.44), 0.55, 0.0), ("wood_pine", (0.62, 0.44, 0.24), 0.45, 0.0), ("laminate", (0.55, 0.42, 0.3), 0.4, 0.0),
                           ("plaster", (0.78, 0.78, 0.76), 0.85, 0.0), ("plaster_paint", (0.82, 0.84, 0.86), 0.8, 0.0), ("concrete_shop", (0.5, 0.5, 0.48), 0.85, 0.0),
                           ("concrete_paint", (0.42, 0.48, 0.44), 0.7, 0.0), ("steel_plate", (0.55, 0.56, 0.58), 0.45, 0.85), ("fabric", (0.5, 0.5, 0.56), 0.95, 0.0),
                           ("leather", (0.3, 0.18, 0.1), 0.5, 0.0), ("profile", (0.75, 0.77, 0.8), 0.45, 0.6), ("granite", (0.55, 0.55, 0.53), 0.4, 0.0)):
        d["int_" + k] = mat("int_" + k, col, r, mtl)
    MT.update(d)
    return MT

# ---------------------------------------------------------------- пакетная геометрия
class Geo:
    """Копит детали с одним именем в одной сетке (быстро запекается и экспортируется)."""
    def __init__(s, coll):
        s.c = coll; s.bat = {}
    def _b(s, name, m, bv=None):
        if name not in s.bat: s.bat[name] = [bmesh.new(), [], 0.0]
        b = s.bat[name]
        if m not in b[1]: b[1].append(m)
        if bv is not None: b[2] = bv
        return b[0], b[1].index(m)
    def _tag(s, verts, mi):
        fs = set()
        for v in verts: fs.update(v.link_faces)
        for f in fs: f.material_index = mi
    def boxm(s, name, m, M, bv=None):
        bm, mi = s._b(name, m, bv)
        r = bmesh.ops.create_cube(bm, size=1.0, matrix=M); s._tag(r['verts'], mi)
    def e(s, name, m, x0, x1, y0, y1, z0, z1, bv=None):
        """Параллелепипед по границам."""
        M = Matrix.Translation(B((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @ Matrix.Diagonal((abs(x1 - x0), abs(z1 - z0), abs(y1 - y0), 1))
        s.boxm(name, m, M, bv)
    def box(s, name, m, size, pos, rot=(0, 0, 0), bv=None):
        M = Matrix.Translation(B(*pos)) @ _rot_matrix(rot) @ Matrix.Diagonal((size[0], size[2], size[1], 1))
        s.boxm(name, m, M, bv)
    def beam(s, name, m, p0, p1, w, h, bv=None):
        """Брус между двумя точками: w — поперёк по горизонтали, h — по «высоте»."""
        a, b = B(*p0), B(*p1); d = b - a; L = d.length; x = d / L
        y = Vector((0, 1, 0)) if abs(x.z) > 0.999 else Vector((0, 0, 1)).cross(x).normalized()
        z = x.cross(y)
        R = Matrix((x, y, z)).transposed().to_4x4()
        s.boxm(name, m, Matrix.Translation((a + b) / 2) @ R @ Matrix.Diagonal((L, w, h, 1)), bv)
    def cyl(s, name, m, p0, p1, r, seg=10, r2=None, bv=None):
        bm, mi = s._b(name, m, bv)
        a, b = B(*p0), B(*p1); d = b - a
        M = Matrix.Translation((a + b) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        r_ = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=d.length, matrix=M)
        s._tag(r_['verts'], mi)
    def prism(s, name, m, r0, r1, bv=None):
        """Призма между двумя кольцами точек (одинаковой длины)."""
        bm, mi = s._b(name, m, bv)
        a = [bm.verts.new(B(*p)) for p in r0]; b = [bm.verts.new(B(*p)) for p in r1]; n = len(a)
        fs = [bm.faces.new(a[::-1]), bm.faces.new(b)]
        for i in range(n): fs.append(bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])))
        for f in fs: f.material_index = mi
    def slab(s, name, m, pts, t, bv=None):
        """Плита по 3–4+ точкам (плоский контур) толщиной t (по нормали, по центру)."""
        v = [Vector(p) for p in pts]
        n = (v[1] - v[0]).cross(v[2] - v[0]).normalized() * (t / 2)
        s.prism(name, m, [tuple(p - n) for p in v], [tuple(p + n) for p in v], bv)
    def w(s, name, m, ax, n0, n1, u0, u1, y0, y1, bv=None):
        """Брусок в координатах стены: ax='x' — стена вдоль x (плоскость z=n), ax='z' — вдоль z (плоскость x=n)."""
        if ax == 'x': s.e(name, m, u0, u1, y0, y1, n0, n1, bv)
        else: s.e(name, m, n0, n1, y0, y1, u0, u1, bv)
    def wall(s, name, m, ax, c, sg, t, a0, a1, y0, y1, ops=()):
        """Стена: наружная грань в плоскости c, нормаль наружу sg, толщина t внутрь; ops — проёмы (u0,u1,v0,v1)."""
        for (u0, u1) in ucols(a0, a1, ops):
            for (v0, v1) in spans((u0 + u1) / 2, y0, y1, ops): s.w(name, m, ax, c, c - sg * t, u0, u1, v0, v1)
    def corr(s, name, m, ax, c, sg, t, a0, a1, y0, y1, ops=(), pitch=0.3, depth=0.035):
        """Профлист/гофра: трапециевидная волна наружу от плоскости c."""
        def off(u):
            f = (u / pitch) % 1.0
            if f < 0.35: return depth
            if f < 0.45: return depth * (0.45 - f) / 0.1
            if f < 0.9: return 0.0
            return depth * (f - 0.9) / 0.1
        P = (lambda u, n, y: (u, y, n)) if ax == 'x' else (lambda u, n, y: (n, y, u))
        for (u0, u1) in ucols(a0, a1, ops):
            ks = []
            for k in range(int(math.floor(u0 / pitch)) - 1, int(math.ceil(u1 / pitch)) + 1):
                for f in (0.0, 0.35, 0.45, 0.9):
                    u = (k + f) * pitch
                    if u0 + 1e-4 < u < u1 - 1e-4: ks.append(u)
            us = [u0] + sorted(ks) + [u1]
            ring = [(u, c + sg * off(u)) for u in us] + [(u1, c - sg * t), (u0, c - sg * t)]
            for (v0, v1) in spans((u0 + u1) / 2, y0, y1, ops):
                s.prism(name, m, [P(u, n, v0) for u, n in ring], [P(u, n, v1) for u, n in ring])
    def done(s):
        out = []
        for name, (bm, mats, bv) in s.bat.items():
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
            ob = bpy.data.objects.new(name, me)
            for m in mats: me.materials.append(m)
            s.c.objects.link(ob)
            bpy.context.view_layer.objects.active = ob; ob.select_set(True)
            if bv > 0:
                md = ob.modifiers.new("bevel", 'BEVEL'); md.width = bv; md.segments = 3 if name.startswith(("furn_", "san_", "kitchen_", "hall_", "int_")) else 1   # мебель и интерьер — скругления в 3 сегмента
                md.limit_method = 'ANGLE'; md.angle_limit = math.radians(40)
                bpy.ops.object.modifier_apply(modifier=md.name)
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40)); ob.select_set(False)
            out.append(ob)
        s.bat = {}
        return out

def spans(u, y0, y1, ops):
    cov = sorted([(max(o[2], y0), min(o[3], y1)) for o in ops if o[0] - 1e-6 < u < o[1] + 1e-6 and o[3] > y0 and o[2] < y1])
    out = []; y = y0
    for a, b in cov:
        if a > y + 1e-6: out.append((y, a))
        y = max(y, b)
    if y1 > y + 1e-6: out.append((y, y1))
    return out

def ucols(a0, a1, ops):
    us = sorted({a0, a1} | {u for o in ops for u in (o[0], o[1]) if a0 < u < a1})
    return list(zip(us[:-1], us[1:]))

def WP(ax, u, n, y):
    return (u, y, n) if ax == 'x' else (n, y, u)

def frame_at(pos, ry):
    """Локальная система таблички/детали: f(lx, ly, lz) → точка; lz — наружу (по нормали)."""
    X = (math.cos(ry), 0.0, -math.sin(ry)); N = (math.sin(ry), 0.0, math.cos(ry))
    return lambda lx, ly, lz=0.0: (pos[0] + X[0] * lx + N[0] * lz, pos[1] + ly, pos[2] + X[2] * lx + N[2] * lz)

def ry_of(ax, sg):
    """Угол поворота для детали, смотрящей наружу стены."""
    if ax == 'x': return 0.0 if sg > 0 else math.pi
    return math.pi / 2 if sg > 0 else -math.pi / 2

# ---------------------------------------------------------------- надписи
_font = [None, None]
def T(C, name, txt, size, pos, ry, m, depth=0.02, maxw=None):
    """Объёмный текст (DejaVu Sans Bold — кириллица), центр в pos, смотрит по нормали ry (0 → +z)."""
    if _font[0] is None or _font[1] != id(bpy.data):
        pass
    f = bpy.data.fonts.get("DejaVuSans-Bold") or bpy.data.fonts.load(FONT_PATH)
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = txt; cu.font = f; cu.size = size; cu.extrude = depth / 2
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.resolution_u = 2
    ob = bpy.data.objects.new(name, cu); C.objects.link(ob)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.convert(target='MESH'); ob = bpy.context.view_layer.objects.active
    xs = [v.co.x for v in ob.data.vertices]
    if xs:
        wd = max(xs) - min(xs); cx = (max(xs) + min(xs)) / 2
        ys = [v.co.y for v in ob.data.vertices]; cy = (max(ys) + min(ys)) / 2
        k = min(1.0, maxw / wd) if (maxw and wd > 0) else 1.0
        ob.data.transform(Matrix.Diagonal((k, k, 1, 1)) @ Matrix.Translation((-cx, -cy, 0)))
    ob.matrix_world = Matrix.Translation(B(*pos)) @ _rot_matrix((0, ry, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
    ob.data.materials.append(m); ob.select_set(False)
    return ob

def sign(G, C, txt, pos, w, h, ry, mb, mt, th=None, name="sign", border=None, depth=0.016):
    """Табличка с текстом: центр pos на плоскости стены, толщина 0,04 наружу."""
    f = frame_at(pos, ry)
    G.box(name + "_board", mb, (w, h, 0.04), f(0, 0, 0.02), (0, ry, 0))
    if border: G.box(name + "_board", border, (w + 0.08, h + 0.08, 0.03), f(0, 0, 0.015), (0, ry, 0))
    lines = txt.split("\n"); th = th or h * 0.5 / len(lines)
    for i, ln in enumerate(lines):
        ly = (len(lines) - 1) / 2 - i
        T(C, name + "_text", ln, th, f(0, ly * th * 1.5, 0.04 + depth / 2 - 0.003), ry, mt, depth, maxw=w * 0.9)

# ---------------------------------------------------------------- окна и двери
def window(G, ax, c, sg, u0, u1, v0, v1, mull=1, trans=None, glass=None, blind=0.0, fm=None, sill=True, name="window"):
    fw = 0.055; fm = fm or MT["pvc"]; glass = glass or MT["glass"]
    nA, nB = c - sg * 0.05, c - sg * 0.11
    fr = name + "_frame"
    G.w(fr, fm, ax, nA, nB, u0, u0 + fw, v0, v1); G.w(fr, fm, ax, nA, nB, u1 - fw, u1, v0, v1)
    G.w(fr, fm, ax, nA, nB, u0 + fw, u1 - fw, v0, v0 + fw); G.w(fr, fm, ax, nA, nB, u0 + fw, u1 - fw, v1 - fw, v1)
    for i in range(mull):
        u = u0 + (u1 - u0) * (i + 1) / (mull + 1)
        G.w(fr, fm, ax, nA, nB, u - fw / 2, u + fw / 2, v0 + fw, v1 - fw)
    if trans: G.w(fr, fm, ax, nA, nB, u0 + fw, u1 - fw, trans - fw / 2, trans + fw / 2)
    G.w(name + "_glass", glass, ax, c - sg * 0.075, c - sg * 0.085, u0 + fw, u1 - fw, v0 + fw, v1 - fw)
    if sill: G.w(name + "_sill", MT["galv"], ax, c + sg * 0.05, c - sg * 0.06, u0 - 0.04, u1 + 0.04, v0 - 0.025, v0)
    if blind > 0: G.w(name + "_blinds", MT["blind"], ax, c - sg * 0.135, c - sg * 0.145, u0, u1, v1 - (v1 - v0) * blind, v1)

LIGHTS = []          # точки потолочных светильников интерьера (x, y, z в координатах Godot) → <здание>.lights.json
DOOR_SEP = [False]   # True — створки выносятся в отдельные сетки (<здание>_doors.glb) и открываются в игре
OPENINGS = []        # дверные и открытые проёмы (ось, плоскость стены, u0, u1, низ) — здесь плинтус прерывается
DOORS = []           # [{"geo": Geo, "coll": коллекция створки, "hinge": (x, y, z) в координатах Godot}]

def door(G, ax, c, sg, u0, u1, v0, v1, m=None, leaves=1, glaz=None, name="door", fm=None, hside=1):
    """Дверь в проёме: коробка, полотно(а) утоплены, ручки, отбойная пластина. glaz: None | 'top' | 'full'.
    При DOOR_SEP каждая створка строится в своей коллекции; петля — у края, противоположного ручке."""
    m = m or MT["door"]; fm = fm or MT["steel"]; fw = 0.06; OPENINGS.append((ax, c, u0 - 0.07, u1 + 0.07, v0))
    G.w(name + "_frame", fm, ax, c - sg * 0.02, c - sg * 0.13, u0, u0 + fw, v0, v1)
    G.w(name + "_frame", fm, ax, c - sg * 0.02, c - sg * 0.13, u1 - fw, u1, v0, v1)
    G.w(name + "_frame", fm, ax, c - sg * 0.02, c - sg * 0.13, u0 + fw, u1 - fw, v1 - fw, v1)
    G.w(name + "_threshold", MT["galv"], ax, c + sg * 0.02, c - sg * 0.13, u0, u1, v0 - 0.02, v0 + 0.015)
    a, b = u0 + fw, u1 - fw; lw = (b - a) / leaves
    G0 = G
    for i in range(leaves):
        l0, l1 = a + lw * i + 0.006, a + lw * (i + 1) - 0.006
        nA, nB = c - sg * 0.06, c - sg * 0.11
        hs = hside if leaves == 1 else (1 if i == 0 else -1)
        G = G0
        if DOOR_SEP[0]:
            lc = collection("doorleaf_%d" % len(DOORS)); G = Geo(lc)
            hu_ = l0 + 0.04 if hs > 0 else l1 - 0.04   # ось маятниковой петли внутри полотна: при повороте в обе стороны полотно не входит в коробку
            #                                  # петля — с противоположной ручке стороны
            DOORS.append({"geo": G, "coll": lc, "hinge": WP(ax, hu_, c - sg * 0.085, v0)})
        if glaz == 'full':
            for (p, q, r_, t_) in ((l0, l0 + 0.07, v0 + 0.02, v1 - fw), (l1 - 0.07, l1, v0 + 0.02, v1 - fw), (l0, l1, v0 + 0.02, v0 + 0.2), (l0, l1, v1 - fw - 0.08, v1 - fw), (l0, l1, v0 + 1.0, v0 + 1.07)):
                G.w(name + "_leaf", m, ax, nA, nB, p, q, r_, t_)
            G.w(name + "_glass", MT["glass"], ax, c - sg * 0.08, c - sg * 0.09, l0 + 0.07, l1 - 0.07, v0 + 0.2, v1 - fw - 0.08)
        else:
            G.w(name + "_leaf", m, ax, nA, nB, l0, l1, v0 + 0.02, v1 - fw - 0.006, 0.004)
            G.w(name + "_leaf", MT["galv"], ax, c - sg * 0.055, c - sg * 0.115, l0 + 0.02, l1 - 0.02, v0 + 0.04, v0 + 0.25)
            if glaz == 'top':
                G.w(name + "_pane", MT["glass"], ax, c - sg * 0.052, c - sg * 0.118, l0 + 0.15, l1 - 0.15, v0 + 1.15, v1 - fw - 0.2)
        # ручка-скоба
        hu = l1 - 0.09 if hs > 0 else l0 + 0.09
        for n_ in (c - sg * 0.02, c - sg * 0.15):
            G.cyl(name + "_handle", MT["stainless"], WP(ax, hu, n_, v0 + 0.9), WP(ax, hu, n_, v0 + 1.25), 0.014, 8)
            for hy in (v0 + 0.93, v0 + 1.22):
                G.cyl(name + "_handle", MT["stainless"], WP(ax, hu, n_, hy), WP(ax, hu, c - sg * 0.085, hy), 0.01, 6)

# ---------------------------------------------------------------- перила, лестницы
def railing(G, pts, h=1.1, m=None, name="rails", post=1.2, r=0.02, mid=1, kick=False):
    m = m or MT["yellow"]
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        a, b = Vector(a), Vector(b); L = (b - a).length
        n = max(1, int(round(L / post)))
        for k in range(0 if i == 0 else 1, n + 1):
            p = a + (b - a) * (k / n)
            G.cyl(name, m, tuple(p), (p.x, p.y + h, p.z), r, 8)
        up = Vector((0, h, 0))
        G.cyl(name, m, tuple(a + up), tuple(b + up), r * 1.15, 8)
        for k in range(mid):
            um = Vector((0, h * (k + 1) / (mid + 1), 0))
            G.cyl(name, m, tuple(a + um), tuple(b + um), r * 0.8, 8)
        if kick: G.beam(name, m, tuple(a + Vector((0, 0.06, 0))), tuple(b + Vector((0, 0.06, 0))), 0.01, 0.12)

def stairs(G, p0, d, width, rise, n, m=None, name="stairs", tread=0.27, rails=(1, 1), rail_h=1.0, rm=None):
    """Металлическая лестница: p0 — середина низа на грунте, d=(dx,dz) — направление подъёма,
    n подступёнков; возвращает точку верха (середина кромки площадки)."""
    m = m or MT["steel"]; rm = rm or MT["yellow"]
    dx, dz = d; px, pz = -dz, dx
    run = tread * (n - 1); rs = rise / n
    def P(al, side, y): return (p0[0] + dx * al + px * side, p0[1] + y, p0[2] + dz * al + pz * side)
    for i in range(n - 1):
        y = rs * (i + 1); al = tread * (i + 0.5)
        G.beam(name + "_tread", MT["galv"], P(al, -width / 2, y - 0.02), P(al, width / 2, y - 0.02), tread - 0.02, 0.04)
    for sd in (-1, 1):
        G.beam(name + "_stringer", m, P(-0.1, sd * (width / 2 + 0.02), -0.0), P(run + 0.05, sd * (width / 2 + 0.02), rise - 0.05), 0.04, 0.22)
    for sd, on in zip((-1, 1), rails):
        if on: railing(G, [P(0.0, sd * (width / 2 + 0.02), 0.05), P(run, sd * (width / 2 + 0.02), rise)], rail_h, rm, name="rails_stairs", post=1.1)
    return P(run, 0, rise)

def grating(G, x0, x1, y, z0, z1, m=None, name="stairs_grating", pitch=0.06, along='x', t=0.03):
    """Решётчатый настил: рамка и полосы."""
    m = m or MT["galv"]
    G.e(name, m, x0, x1, y - t, y, z0, z0 + 0.03); G.e(name, m, x0, x1, y - t, y, z1 - 0.03, z1)
    G.e(name, m, x0, x0 + 0.03, y - t, y, z0, z1); G.e(name, m, x1 - 0.03, x1, y - t, y, z0, z1)
    if along == 'x':
        n = int((z1 - z0) / pitch)
        for i in range(1, n): G.e(name, m, x0, x1, y - t, y - 0.004, z0 + (z1 - z0) * i / n - 0.006, z0 + (z1 - z0) * i / n + 0.006)
    else:
        n = int((x1 - x0) / pitch)
        for i in range(1, n): G.e(name, m, x0 + (x1 - x0) * i / n - 0.006, x0 + (x1 - x0) * i / n + 0.006, y - t, y - 0.004, z0, z1)

# ---------------------------------------------------------------- типовые мелочи
def flood(G, pos, ry, tilt=0.5, s=1.0, name="light_flood"):
    f = frame_at(pos, ry)
    G.box(name, MT["steel"], (0.42 * s, 0.3 * s, 0.14 * s), pos, (tilt, ry, 0), 0.01)
    c, sn = math.cos(tilt), math.sin(tilt)
    G.box(name + "_lens", MT["lamp"], (0.36 * s, 0.24 * s, 0.02), f(0, -sn * 0.07 * s, c * 0.07 * s), (tilt, ry, 0))
    G.cyl(name, MT["steel"], f(0, 0, -0.02), f(0, -0.05, -0.2 * s), 0.02, 6)

def ac_unit(G, pos, ry, name="equip_ac"):
    """Наружный блок кондиционера: pos — середина тыльной стороны на стене."""
    f = frame_at(pos, ry)
    G.box(name, MT["white"], (0.8, 0.55, 0.3), f(0, 0, 0.2), (0, ry, 0), 0.012)
    G.cyl(name + "_fan", MT["black"], f(-0.12, 0, 0.345), f(-0.12, 0, 0.356), 0.22, 16)
    G.cyl(name + "_fan", MT["galv"], f(-0.12, 0, 0.35), f(-0.12, 0, 0.362), 0.05, 8)
    for a in range(6):
        an = a * math.pi / 6
        G.beam(name + "_fan", MT["galv"], f(-0.12 - 0.22 * math.cos(an), -0.22 * math.sin(an), 0.36), f(-0.12 + 0.22 * math.cos(an), 0.22 * math.sin(an), 0.36), 0.008, 0.006)
    for sx in (-0.3, 0.3):
        G.beam(name + "_bracket", MT["steel"], f(sx, -0.3, 0.0), f(sx, -0.3, 0.4), 0.04, 0.04)
        G.beam(name + "_bracket", MT["steel"], f(sx, -0.3, 0.02), f(sx, -0.6, 0.02), 0.04, 0.04)
    G.cyl(name + "_pipe", MT["white"], f(0.34, 0.0, 0.03), f(0.34, 0.9, 0.03), 0.02, 6)
    # питание и дренаж: кабель петлёй из торца в стену через заглушку, трубка конденсата вниз по фасаду на скобах
    q = [(0.40, 0.02, 0.22), (0.435, 0.0, 0.21), (0.45, -0.20, 0.13), (0.445, -0.25, 0.04), (0.44, -0.18, 0.016), (0.44, 0.34, 0.012)]
    for a, b in zip(q, q[1:]): G.cyl(name + "_cable", MT["black"], f(*a), f(*b), 0.0065, 7)
    G.cyl(name + "_cable", MT["white"], f(0.44, 0.34, 0.0), f(0.44, 0.34, 0.022), 0.026, 12)
    q = [(0.05, -0.27, 0.22), (0.05, -0.34, 0.19), (-0.38, -0.37, 0.03), (-0.38, -1.10, 0.022)]
    for a, b in zip(q, q[1:]): G.cyl(name + "_drain", MT["galv"], f(*a), f(*b), 0.009, 7)
    for y in (-0.55, -0.95): G.box(name + "_clip", MT["steel"], (0.036, 0.012, 0.026), f(-0.38, y, 0.018), (0, ry, 0))

def bench(G, pos, ry, L=1.8, back=True, name="bench"):
    f = frame_at(pos, ry)
    for i in range(4):
        G.box(name, MT["wood"], (L, 0.035, 0.085), f(0, 0.45, -0.17 + i * 0.105), (0, ry, 0), 0.006)
    if back:
        for i in range(2):
            G.box(name, MT["wood"], (L, 0.1, 0.03), f(0, 0.65 + i * 0.14, -0.26), (0, ry, 0), 0.006)
    for sx in (-L / 2 + 0.2, L / 2 - 0.2):
        G.beam(name + "_legs", MT["steel"], f(sx, 0, 0.18), f(sx, 0.43, 0.18), 0.04, 0.04)
        G.beam(name + "_legs", MT["steel"], f(sx, 0, -0.24), f(sx, 0.88 if back else 0.43, -0.24), 0.04, 0.04)
        G.beam(name + "_legs", MT["steel"], f(sx, 0.41, -0.24), f(sx, 0.41, 0.2), 0.04, 0.04)

def urn(G, pos, name="urn", m=None, r=0.17, h=0.6):
    m = m or MT["steel"]
    G.cyl(name, m, (pos[0], pos[1] + 0.06, pos[2]), (pos[0], pos[1] + h, pos[2]), r, 12, r * 1.15)
    G.cyl(name, MT["black"], (pos[0], pos[1] + h - 0.01, pos[2]), (pos[0], pos[1] + h + 0.005, pos[2]), r * 1.0, 12)
    G.cyl(name, m, pos, (pos[0], pos[1] + 0.06, pos[2]), r * 0.5, 8)

def extinguisher(G, pos, name="equip_extinguisher", s=1.0):
    x, y, z = pos
    G.cyl(name, MT["red"], (x, y, z), (x, y + 0.45 * s, z), 0.075 * s, 10)
    G.cyl(name, MT["red"], (x, y + 0.45 * s, z), (x, y + 0.5 * s, z), 0.075 * s, 10, 0.03 * s)
    G.cyl(name, MT["black"], (x, y + 0.5 * s, z), (x, y + 0.58 * s, z), 0.025 * s, 6)
    G.box(name, MT["black"], (0.12 * s, 0.02 * s, 0.03 * s), (x + 0.03 * s, y + 0.59 * s, z))
    G.cyl(name, MT["black"], (x - 0.03 * s, y + 0.54 * s, z), (x - 0.09 * s, y + 0.2 * s, z), 0.012 * s, 6)

def no_smoking(G, pos, ry, r=0.3, name="sign_nosmoking"):
    f = frame_at(pos, ry)
    G.cyl(name, MT["red"], f(0, 0, 0.0), f(0, 0, 0.02), r, 24)
    G.cyl(name, MT["white"], f(0, 0, 0.02), f(0, 0, 0.026), r * 0.8, 24)
    G.box(name, MT["black"], (r * 0.8, r * 0.14, 0.006), f(-r * 0.05, 0, 0.029), (0, ry, 0))
    G.box(name, MT["orange"], (r * 0.14, r * 0.14, 0.007), f(r * 0.42, 0, 0.029), (0, ry, 0))
    G.box(name, MT["red"], (r * 1.75, r * 0.16, 0.008), f(0, 0, 0.033), (0, ry, math.pi / 4))

def fire_shield(G, C, pos, ry, name="equip_fireshield"):
    """Пожарный щит 1,4×1,2: pos — центр щита на стене."""
    f = frame_at(pos, ry)
    G.box(name, MT["red"], (1.4, 1.2, 0.03), f(0, 0, 0.015), (0, ry, 0))
    G.box(name, MT["white"], (1.3, 1.1, 0.032), f(0, 0, 0.017), (0, ry, 0))
    # ведро-конус, лопата, лом, багор, топор
    G.cyl(name + "_tools", MT["red"], f(-0.45, 0.15, 0.2), f(-0.45, -0.25, 0.2), 0.16, 12, 0.01)
    G.cyl(name + "_tools", MT["wood_l"], f(-0.1, 0.45, 0.06), f(-0.1, -0.2, 0.06), 0.018, 6)
    G.box(name + "_tools", MT["red"], (0.2, 0.28, 0.01), f(-0.1, -0.33, 0.06), (0, ry, 0))
    G.cyl(name + "_tools", MT["red"], f(0.15, 0.48, 0.06), f(0.15, -0.48, 0.06), 0.014, 6)
    G.cyl(name + "_tools", MT["red"], f(0.33, 0.48, 0.06), f(0.33, -0.48, 0.06), 0.012, 6)
    G.cyl(name + "_tools", MT["red"], f(0.33, 0.46, 0.06), f(0.42, 0.36, 0.06), 0.012, 6)
    G.cyl(name + "_tools", MT["wood_l"], f(0.55, 0.3, 0.06), f(0.55, -0.35, 0.06), 0.018, 6)
    G.box(name + "_tools", MT["red"], (0.2, 0.12, 0.02), f(0.52, 0.32, 0.06), (0, ry, 0))
    T(C, name + "_text", "ПЩ-1", 0.09, f(0, 0.52, 0.04), ry, MT["red"], 0.01)

def sand_box(G, C, pos, ry, name="equip_sandbox"):
    f = frame_at(pos, ry)
    G.box(name, MT["red"], (1.0, 0.7, 0.6), f(0, 0.35, 0), (0, ry, 0), 0.01)
    G.box(name, MT["red"], (1.06, 0.04, 0.66), f(0, 0.74, 0), (0.12, ry, 0), 0.008)
    T(C, name + "_text", "ПЕСОК", 0.16, f(0, 0.38, 0.305), ry, MT["white"], 0.01)

def downpipe(G, ax, c, sg, u, y_top, name="pipe_downspout"):
    n = c + sg * 0.09
    G.cyl(name, MT["galv"], WP(ax, u, n, 0.35), WP(ax, u, n, y_top), 0.05, 10)
    G.cyl(name, MT["galv"], WP(ax, u, n, 0.38), WP(ax, u, n + sg * 0.25, 0.15), 0.05, 10)
    G.cyl(name, MT["galv"], WP(ax, u, n, y_top - 0.25), WP(ax, u, n, y_top), 0.05, 10, 0.1)
    for y in (0.9, y_top * 0.5, y_top - 0.6):
        G.w(name, MT["steel"], ax, c, c + sg * 0.15, u - 0.07, u + 0.07, y, y + 0.03)

def vent_cap(G, pos, r=0.15, h=0.5, name="roof_vent"):
    x, y, z = pos
    G.cyl(name, MT["galv"], (x, y, z), (x, y + h, z), r, 12)
    G.cyl(name, MT["galv"], (x, y + h + 0.04, z), (x, y + h + 0.04 + r * 0.8, z), r * 1.7, 12, 0.02)
    G.cyl(name, MT["galv"], (x, y + h, z), (x, y + h + 0.05, z), r * 0.5, 6)
    G.cyl(name, MT["steel"], (x, y, z), (x, y + 0.05, z), r * 1.5, 12)

# ---------------------------------------------------------------- запекание
def bake(C, extra=(), samples=6):
    scn = bpy.context.scene
    w = bpy.data.worlds.new("bakew"); scn.world = w
    try: w.light_settings.distance = 1.6
    except Exception: pass
    if "ground" not in bpy.data.objects:
        bpy.ops.mesh.primitive_plane_add(size=300); g = bpy.context.active_object; g.name = "ground"
        g.data.materials.append(mat("ground", (0.42, 0.37, 0.31), 0.95))
    objs = [o for o in C.objects if o.type == 'MESH'] + [o for o in extra if o.type == 'MESH']
    gl = [o for o in objs if "glass" in o.name or "water" in o.name]
    for o in gl:
        o.hide_render = True
        if not o.data.color_attributes: o.data.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT')
        ca = o.data.color_attributes[0]; ca.data.foreach_set("color", [1.0] * (4 * len(o.data.vertices)))
    bake_ao_and_dirt(None, samples=samples, dirt_height=0.8, dirt_amount=0.28, objs=[o for o in objs if o not in gl])
    for o in gl: o.hide_render = False

def add_sun(az=145.0, el=50.0, energy=2.4):
    if "sun" in bpy.data.objects: return
    sd = bpy.data.lights.new("sun", 'SUN'); sd.energy = energy; sd.angle = math.radians(2)
    so = bpy.data.objects.new("sun", sd); bpy.context.scene.collection.objects.link(so)
    so.rotation_euler = (math.radians(el), 0, math.radians(az))

def facade(G, name, ax, c, sg, a0, a1, y0, y1, wins=(), others=(), m=None, t=0.15, seam=1.25, joint=2.5, rnd=None, mull=1, blinds=True, glass=None, fm=None):
    """Стена из сэндвич-панелей с окнами (рамы, отливы, жалюзи) и вертикальными швами."""
    m = m or MT["panel"]; ops = list(wins) + list(others)
    G.wall(name, m, ax, c, sg, t, a0, a1, y0, y1, ops)
    for (u0, u1, v0, v1) in wins:
        bl = rnd.choice((0.3, 0.5, 1.0, 0.0, 0.7, 0.4)) if (rnd and blinds) else 0.0
        window(G, ax, c, sg, u0, u1, v0, v1, mull=mull, blind=bl, glass=glass, fm=fm)
    if seam:
        u = a0 + seam
        while u < a1 - 0.05:
            isj = bool(joint) and abs(((u - a0) / joint) - round((u - a0) / joint)) < 1e-3
            wd = 0.06 if isj else 0.014
            for (v0, v1) in spans(u, y0, y1, ops):
                G.w("wall_seams", MT["panel_grey"] if isj else MT["seam"], ax, c, c + sg * (0.012 if isj else 0.004), u - wd / 2, u + wd / 2, v0, v1)
            u += seam

def render_view(path, target, cam, res=(1280, 800), samples=16, lens=40):
    """Превью: ровное небо без солнечного диска, солнце со стороны главного фасада, цвет вершин × материал."""
    mlib.use_vertex_colors_in_materials()
    scn = bpy.context.scene
    if "ground" not in bpy.data.objects:
        bpy.ops.mesh.primitive_plane_add(size=300); g = bpy.context.active_object; g.name = "ground"
        g.data.materials.append(mat("ground", (0.42, 0.37, 0.31), 0.95))
    w = bpy.data.worlds.get("pvw") or bpy.data.worlds.new("pvw"); scn.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.55, 0.7, 1.0, 1.0); bg.inputs[1].default_value = 0.9
    add_sun(energy=3.0)
    cd = bpy.data.cameras.new("cam"); cd.lens = lens
    co = bpy.data.objects.new("cam", cd); scn.collection.objects.link(co); scn.camera = co
    co.location = B(*cam)
    d = B(*target) - co.location; co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    scn.render.engine = 'CYCLES'; scn.cycles.samples = samples; scn.cycles.use_denoising = True
    scn.render.resolution_x, scn.render.resolution_y = res; scn.render.filepath = path
    scn.view_settings.view_transform = 'AgX'
    try: scn.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(co, do_unlink=True)
