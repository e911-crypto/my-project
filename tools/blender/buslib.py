"""Общие детали автобусов (ПАЗ, вахтовый КАМАЗ): оболочка кузова по сечениям, прозрачное стекло,
сиденья, руль, колёса с протектором, запекание и экспорт. Координаты Godot (см. mlib)."""
import math, os
import bpy, bmesh
import mlib
from mlib import *
from mathutils import Vector, Matrix


def glass_mat(name="glass_clear", color=(0.05, 0.07, 0.08), alpha=0.3):
    """Прозрачное (alpha blend) стекло — через окна виден салон."""
    m = mat(name, color, 0.03, 0.0)
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Alpha"].default_value = alpha
    for attr, val in (("surface_render_method", 'BLENDED'), ("blend_method", 'BLEND')):
        try: setattr(m, attr, val)
        except Exception: pass
    m.diffuse_color = (*color, alpha)
    return m


def lerp_tab(tab, z):
    if z <= tab[0][0]: return tab[0][1]
    for (z0, v0), (z1, v1) in zip(tab[:-1], tab[1:]):
        if z <= z1: return v0 + (v1 - v0) * (z - z0) / (z1 - z0)
    return tab[-1][1]


def rrect(w, yb, yt, rt, rb=0.04, n=6):
    """Сечение (x, y): прямоугольник с полушириной w, скругления крыши rt и низа rb."""
    h = yt - yb
    rt = max(0.004, min(rt, w * 0.98, h * 0.49)); rb = max(0.004, min(rb, w * 0.98, h * 0.49))
    pts = []
    for (cx, cy, a0, r) in ((w - rb, yb + rb, -90, rb), (w - rt, yt - rt, 0, rt), (-w + rt, yt - rt, 90, rt), (-w + rb, yb + rb, 180, rb)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def ring_solid(coll, name, zs, sec, material, smooth=40.0):
    """Замкнутое тело из сечений sec(z) -> [(x, y)] (одинаковое число точек), с торцевыми крышками."""
    bm = bmesh.new()
    rings = [[bm.verts.new(B(x, y, z)) for (x, y) in sec(z)] for z in zs]
    n = len(rings[0])
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(rings[0]); bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = mlib._mesh_obj(name, bm)
    return mlib._finish(obj, coll, material, 0, smooth_angle=smooth)


def corner_w(z, z0, z1, W, r):
    """Полуширина кузова со скруглёнными в плане углами радиуса r."""
    if z > z1 - r: d = z - (z1 - r)
    elif z < z0 + r: d = (z0 + r) - z
    else: return W
    return W - r + math.sqrt(max(0.0, r * r - d * d))


def frame_rect(coll, name, x, y0, y1, z0, z1, mt, w=0.035, t=0.008):
    """Резиновый уплотнитель окна на борту (x — плоскость борта)."""
    yc, zc = (y0 + y1) / 2, (z0 + z1) / 2
    box(coll, name, (t, w, z1 - z0 + w), (x, y0, zc), mt, bevel=0.003)
    box(coll, name, (t, w, z1 - z0 + w), (x, y1, zc), mt, bevel=0.003)
    box(coll, name, (t, y1 - y0 - w, w), (x, yc, z0), mt, bevel=0.003)
    box(coll, name, (t, y1 - y0 - w, w), (x, yc, z1), mt, bevel=0.003)


def frame_rect_z(coll, name, z, x0, x1, y0, y1, mt, w=0.035, t=0.008):
    """То же для торцевой стенки (z — плоскость стенки)."""
    xc, yc = (x0 + x1) / 2, (y0 + y1) / 2
    box(coll, name, (x1 - x0 + w, w, t), (xc, y0, z), mt, bevel=0.003)
    box(coll, name, (x1 - x0 + w, w, t), (xc, y1, z), mt, bevel=0.003)
    box(coll, name, (w, y1 - y0 - w, t), (x0, yc, z), mt, bevel=0.003)
    box(coll, name, (w, y1 - y0 - w, t), (x1, yc, z), mt, bevel=0.003)


def seat_row(coll, xs, yf, z, cush, frame, wall_x=None, leg_x=None, w=0.44, h=0.44, handle_x=None, face=1):
    """Ряд сидений (центры xs) лицом к +z (face=1) или −z: подушка, спинка, рама, стойка у прохода, кронштейн к борту."""
    s = face
    for x in xs:
        box(coll, "seat_cushion", (w - 0.02, 0.11, 0.44), (x, yf + h, z + s * 0.02), cush, bevel=0.035)
        box(coll, "seat_back", (w - 0.02, 0.62, 0.09), (x, yf + h + 0.36, z - s * 0.21), cush, rot=(-s * 0.16, 0, 0), bevel=0.035)
    x0, x1 = min(xs) - w / 2 + 0.03, max(xs) + w / 2 - 0.03
    for dz in (-0.12, 0.12):
        box(coll, "seat_frame", (x1 - x0, 0.05, 0.04), ((x0 + x1) / 2, yf + h - 0.08, z + s * dz), frame, bevel=0.01)
    if leg_x is not None:
        box(coll, "seat_leg", (0.06, h - 0.1, 0.06), (leg_x, yf + (h - 0.1) / 2, z), frame, bevel=0.01)
        box(coll, "seat_leg_foot", (0.08, 0.02, 0.36), (leg_x, yf + 0.01, z), frame, bevel=0.005)
    if wall_x is not None:
        xa = x1 if wall_x > 0 else x0
        box(coll, "seat_wall_bracket", (abs(wall_x - xa) + 0.02, 0.07, 0.3), ((wall_x + xa) / 2, yf + h - 0.09, z), frame, bevel=0.01)
    if handle_x is not None:
        top = yf + h + 0.36 + 0.31 * math.cos(0.16); zt = z - s * 0.21 - s * 0.31 * math.sin(0.16)
        tube(coll, "rails_seat_handle", [(handle_x - 0.1, top - 0.02, zt), (handle_x - 0.1, top + 0.08, zt), (handle_x + 0.1, top + 0.08, zt), (handle_x + 0.1, top - 0.02, zt)], 0.012, frame, seg=8)


def driver_seat(coll, x, yf, z, cush, frame, h=0.5):
    box(coll, "cab_seat_base", (0.36, h - 0.08, 0.36), (x, yf + (h - 0.08) / 2, z), frame, bevel=0.02)
    box(coll, "cab_seat_cushion", (0.5, 0.13, 0.5), (x, yf + h, z + 0.02), cush, bevel=0.05)
    box(coll, "cab_seat_back", (0.5, 0.66, 0.12), (x, yf + h + 0.4, z - 0.24), cush, rot=(-0.2, 0, 0), bevel=0.05)
    box(coll, "cab_seat_headrest", (0.3, 0.18, 0.1), (x, yf + h + 0.84, z - 0.33), cush, rot=(-0.2, 0, 0), bevel=0.04)


def steering(coll, c, tilt, mt, column_len=0.5, r=0.22):
    """Руль: c — центр, tilt — наклон плоскости обода от горизонтали (рад); колонка уходит вперёд-вниз."""
    d = Vector((0, -math.cos(tilt), math.sin(tilt)))       # ось колонки (от руля к полу) ⟂ плоскости обода
    u = Vector((1, 0, 0)); v = d.cross(u).normalized()
    C = Vector(c)
    ring = [tuple(C + u * (r * math.cos(2 * math.pi * i / 32)) + v * (r * math.sin(2 * math.pi * i / 32))) for i in range(33)]
    tube(coll, "cab_steering_rim", ring, 0.017, mt, seg=8)
    for a in (0, 2.3, 3.98):
        p = C + u * (r * math.cos(a + 1.5708 + 3.1416)) + v * (r * math.sin(a + 1.5708 + 3.1416))
        tube(coll, "cab_steering_spoke", [tuple(C + d * 0.03), tuple(p)], 0.012, mt, seg=6)
    tube(coll, "cab_steering_column", [tuple(C), tuple(C + d * column_len)], 0.03, mt, seg=10)
    return tuple(C + d * column_len)


def wheel(coll, prefix, R, TW, RR, disc_mat, rubber, steel, kind="road", nut_n=10, disc_holes=8):
    """Колесо в начале координат, ось x, наружная (лицевая) сторона диска — +x."""
    hw = TW / 2
    if kind == "road":
        RO = R - 0.012
        rc, hh = (RO + RR) / 2, (RO - RR) / 2
        sg = lambda v: (abs(v) ** 0.3) * (1 if v >= 0 else -1)
        pts = [(RR, -hw * 0.75)]
        for i in range(29):
            t = -0.9 * math.pi + 1.8 * math.pi * i / 28
            pts.append((rc + hh * sg(math.cos(t)), hw * sg(math.sin(t))))
        pts.append((RR, hw * 0.75))
        revolve(coll, prefix + "_tire", pts, (0, 0, 0), rubber, seg=64, smooth=50)
        # протектор: 4 дорожки блоков между 3 продольными канавками + плечевые блоки
        n = 44
        lanes = [(-0.33, 0.2), (-0.11, 0.19), (0.11, 0.19), (0.33, 0.2)]
        for i in range(n):
            for k, (c, wf) in enumerate(lanes):
                a = 2 * math.pi * (i + (0.5 if k % 2 else 0)) / n
                box(coll, prefix + "_tread", (TW * wf, 0.024, 2 * math.pi * R / n * 0.78), (c * TW, math.cos(a) * (RO + 0.0), math.sin(a) * (RO + 0.0)),
                    rubber, rot=(a, 0, 0), bevel=0.004, seg=1)
    else:
        RO = R - 0.03
        rc, hh = (RO + RR) / 2, (RO - RR) / 2
        sg = lambda v: (abs(v) ** 0.35) * (1 if v >= 0 else -1)
        pts = [(RR, -hw * 0.7)]
        for i in range(33):
            t = -0.88 * math.pi + 1.76 * math.pi * i / 32
            pts.append((rc + hh * sg(math.cos(t)), hw * sg(math.sin(t))))
        pts.append((RR, hw * 0.7))
        revolve(coll, prefix + "_tire", pts, (0, 0, 0), rubber, seg=64, smooth=50)
        n = 20
        for i in range(n):
            for sd in (-1, 1):
                a = 2 * math.pi * (i + (0.5 if sd > 0 else 0)) / n
                box(coll, prefix + "_lug", (TW * 0.52, 0.055, 0.14), (sd * TW * 0.24, math.cos(a) * (R - 0.022), math.sin(a) * (R - 0.022)), rubber, rot=(a, 0, 0), local_ry=sd * 0.45, bevel=0.015)
                box(coll, prefix + "_lug_shoulder", (0.05, 0.1, 0.12), (sd * TW * 0.47, math.cos(a) * (RO - 0.04), math.sin(a) * (RO - 0.04)), rubber, rot=(a, 0, 0), bevel=0.015)
    revolve(coll, prefix + "_rim", [(RR - 0.02, -TW * 0.42), (RR + 0.022, -TW * 0.41), (RR + 0.022, -TW * 0.37), (RR - 0.01, -TW * 0.34),
                                     (RR - 0.01, TW * 0.34), (RR + 0.022, TW * 0.37), (RR + 0.022, TW * 0.41), (RR - 0.02, TW * 0.42)], (0, 0, 0), disc_mat, seg=64, smooth=40)
    rh = RR * 0.62
    revolve(coll, prefix + "_disc", [(RR - 0.01, TW * 0.3), (RR - 0.03, TW * 0.16), (rh + 0.03, TW * 0.1), (rh * 0.72, TW * 0.18), (rh * 0.62, TW * 0.26), (0.0, TW * 0.26)], (0, 0, 0), disc_mat, seg=64, smooth=35)
    for i in range(disc_holes):
        a = 2 * math.pi * i / disc_holes
        cyl(coll, prefix + "_disc_hole", RR * 0.13, 0.02, (TW * 0.17, math.cos(a) * (rh + RR) / 2 * 0.98, math.sin(a) * (rh + RR) / 2 * 0.98), M_GRILLE(), 'x', 14, 0.004)
    for i in range(nut_n):
        a = 2 * math.pi * i / nut_n
        cyl(coll, prefix + "_nut", 0.017, 0.05, (TW * 0.27, math.cos(a) * rh * 0.55, math.sin(a) * rh * 0.55), steel, 'x', 6, 0.003)
    cyl(coll, prefix + "_hubcap", rh * 0.33, 0.08, (TW * 0.28, 0, 0), steel, 'x', 20, 0.012)


def M_GRILLE():
    return mat("grille_core", (0.02, 0.02, 0.022), 0.6, 0.5)


def is_glass(o):
    return o.type == 'MESH' and o.data.materials and o.data.materials[0].name.startswith("glass_clear")


def _white_cols(o):
    if not o.data.color_attributes: o.data.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT')
    ca = o.data.color_attributes[0]; o.data.color_attributes.active_color = ca
    for d in ca.data: d.color = (1, 1, 1, 1)


def bake_all(colls, wheel_objs, samples, dirt=(1.4, 0.3)):
    """AO и грязь в цвет вершин; стекло не затеняет салон (скрыто при запекании) и получает белый цвет вершин."""
    glass = [o for o in bpy.data.objects if is_glass(o)]
    for g in glass: g.hide_render = True
    for c in colls:
        objs = [o for o in c.objects if o.type == 'MESH' and not is_glass(o)]
        bake_ao_and_dirt(c, samples=samples, dirt_height=dirt[0], dirt_amount=dirt[1], objs=objs)
    if wheel_objs:
        bake_ao_and_dirt(None, samples=samples, dirt_height=1.2, dirt_amount=0.35, objs=[o for o in wheel_objs if not is_glass(o)])
    for g in glass: g.hide_render = False; _white_cols(g)


def place(src, pos, rot_y=0.0):
    out = []
    for o in src.objects:
        d = o.copy(); d.data = o.data
        d.matrix_world = Matrix.Translation(B(*pos)) @ Matrix.Rotation(rot_y, 4, 'Z') @ o.matrix_world
        bpy.context.scene.collection.objects.link(d); out.append(d)
    return out


def shift(coll, p, sgn):
    for o in coll.objects: o.matrix_world = Matrix.Translation(sgn * B(*p)) @ o.matrix_world


def mirror_unit(coll, base, arm_pts, head, mt, glass_mt, size=(0.22, 0.38, 0.06)):
    """Зеркало: кронштейн-труба от точки base через arm_pts; корпус (ш, в, глубина), стекло смотрит назад (−z)."""
    tube(coll, "cab_mirror_arm", [base] + arm_pts, 0.015, mt, seg=8)
    box(coll, "cab_mirror", size, head, mt, bevel=0.015)
    box(coll, "cab_mirror_glass", (size[0] - 0.04, size[1] - 0.04, 0.008), (head[0], head[1], head[2] - size[2] / 2 - 0.002), glass_mt, bevel=0.003)


def densify(obj, step=0.22):
    """Сетка разрезов по x, y, z: равномерная плотность вершин для запекания AO (без полос на больших гранях)."""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(obj.data)
    lo = [min(v.co[i] for v in bm.verts) for i in range(3)]; hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
    for ax in range(3):
        no = [0, 0, 0]; no[ax] = 1
        c = lo[ax] + step
        while c < hi[ax] - 0.02:
            co = [0, 0, 0]; co[ax] = c
            g = bm.verts[:] + bm.edges[:] + bm.faces[:]
            bmesh.ops.bisect_plane(bm, geom=g, plane_co=co, plane_no=no, dist=0.002)
            c += step
    bm.to_mesh(obj.data); bm.free(); obj.data.update()


def paint_inner(obj, material, test):
    """Внутренние грани оболочки (центр грани в координатах Godot удовлетворяет test) — материалом обшивки салона."""
    obj.data.materials.append(material); idx = len(obj.data.materials) - 1
    mw = obj.matrix_world; k = 0
    for p in obj.data.polygons:
        if test(mlib._g(mw @ p.center)): p.material_index = idx; k += 1
    return k
