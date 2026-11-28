"""Общий построитель легковых пикапов/внедорожников (Hilux, L200, Патриот) на базе mlib.

Кузов задаётся аналитической поверхностью по таблицам вдоль z (Godot: x — левый борт, y — вверх, z — вперёд):
  ширина в плане w(z) со скруглением носа, низ ys(z), линия окон belt(z), капот/крылья YH(z) (передок),
  верх «оранжереи» YT(z) (лобовое, крыша), полуширина крыши WT(z) и радиус перехода боковина→крыша RT(z).
Детали (двери, капот, борт) — лоскуты той же поверхности, поэтому стыкуются без зазоров и пересечений.
Каждая открывающаяся деталь строится в своей коллекции на месте, при экспорте сдвигается так,
что начало координат лежит на оси петель."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *
import bpy, bmesh
from mathutils import Matrix, Vector

def lt(tab, z):
    if z <= tab[0][0]: return tab[0][1]
    for (z0, v0), (z1, v1) in zip(tab[:-1], tab[1:]):
        if z <= z1: return v0 + (v1 - v0) * (z - z0) / (z1 - z0)
    return tab[-1][1]

def lin(a, b, n):
    return [a + (b - a) * i / (n - 1) for i in range(n)]

def glass_mat(name, color, alpha):
    m = mat(name, color, 0.03, 0.0)
    bsdf = m.node_tree.nodes.get("Principled BSDF"); bsdf.inputs["Alpha"].default_value = alpha
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    try: m.blend_method = 'BLEND'
    except Exception: pass
    return m

class Car:
    def __init__(s, K):
        s.K = K
        s.cols = {}
        s.hinges = {}
    # ---------------- поверхность ----------------
    def w(s, z):
        K = s.K; W = lt(K.WTAB, z) if hasattr(K, "WTAB") else K.W
        c = K.ZN - K.RPN
        if z > c: return W - K.RPN + math.sqrt(max(0.0, K.RPN ** 2 - (z - c) ** 2))
        c = K.ZT + K.RPT
        if z < c: return W - K.RPT + math.sqrt(max(0.0, K.RPT ** 2 - (z - c) ** 2))
        return W
    def front(s, z):
        return z > s.K.ZWS0
    def params(s, z, top=None):
        """Сечение: W, ys, belt, wt, rt, ytop, crown."""
        K = s.K; W = s.w(z) - K.BULGE
        ys = lt(K.YS, z)
        if top == "hood" or (top is None and z > K.ZWS0):
            ytop = lt(K.YH, z); rt = K.RTH; wt = W; crown = lt(K.CRH, z)
            belt = min(lt(K.YB, z), ytop - rt - 0.02)
        else:
            ytop = lt(K.YT, max(z, K.ZT)); rt = lt(K.RT, z); wt = min(lt(K.WT, z), W); crown = K.CROWN
            belt = min(lt(K.YB, z), ytop - rt - 0.02)
        return W, ys, belt, wt, rt, ytop, crown
    def side_x(s, z, y, top=None):
        W, ys, belt, wt, rt, ytop, crown = s.params(z, top)
        rb = s.K.RB; ytr = ytop - rt
        if y < ys + rb:
            a = math.asin(min(1.0, (ys + rb - y) / rb)); return W - rb + rb * math.cos(a)
        if y <= belt:
            t = (y - (ys + belt) / 2) / max(0.01, (belt - ys) / 2)
            return W + s.K.BULGE * (1 - t * t)
        if y <= ytr:
            return W + (wt - W) * (y - belt) / max(0.001, ytr - belt)
        a = math.asin(min(1.0, (y - ytr) / rt)); return wt - rt + rt * math.cos(a)
    def top_y(s, z, x, top=None):
        W, ys, belt, wt, rt, ytop, crown = s.params(z, top)
        c = wt - rt; ax = abs(x)
        if ax <= c: return ytop + crown * (1 - (ax / c) ** 2)
        return ytop - rt + math.sqrt(max(0.0, rt * rt - (ax - c) ** 2))
    def ytr(s, z):
        W, ys, belt, wt, rt, ytop, crown = s.params(min(z, s.K.ZWS0), "cab")
        return ytop - rt
    def upper_pt(s, z, sp, off=0.0):
        """Верхняя часть сечения: sp 0..0.3 — дуга перехода, 0.3..1 — крыша до оси."""
        W, ys, belt, wt, rt, ytop, crown = s.params(z, "cab")
        c = wt - rt
        if sp <= 0.3:
            a = math.radians(90 * sp / 0.3)
            return (c + (rt + off) * math.cos(a), ytop - rt + (rt + off) * math.sin(a))
        x = c * (1 - (sp - 0.3) / 0.7)
        return (x, ytop + crown * (1 - (x / c) ** 2) + off)
    def SH(s, z, y):
        K = s.K
        r = min(1.0, max(0.0, (z - (K.ZN - 0.35)) / 0.35))
        return z - r * max(0.0, y - K.NSY) * K.NSL
    def nose_z(s, x):
        K = s.K; c = K.W - K.BULGE - K.RPN; ax = abs(x)
        if ax <= c: return K.ZN
        return K.ZN - K.RPN + math.sqrt(max(0.0, K.RPN ** 2 - (ax - c) ** 2))
    def face_z(s, x, y):
        return s.SH(s.nose_z(x), y)
    def plan_pt(s, u, off=0.0):
        """Точка контура носа в плане по длине дуги u от оси (x>0): плоский торец → скругление → боковина."""
        K = s.K; c = K.W - K.BULGE - K.RPN; Lq = math.pi / 2 * K.RPN
        if u <= c: return (u, K.ZN + off, 0.0)
        if u <= c + Lq:
            f = (u - c) / K.RPN
            return (c + (K.RPN + off) * math.sin(f), K.ZN - K.RPN + (K.RPN + off) * math.cos(f), f)
        return (K.W - K.BULGE + off, K.ZN - K.RPN - (u - c - Lq), math.pi / 2)
    def face_strip(s, coll, name, u0, u1, y0, y1, material, off=0.0, thick=0.02, nu=10, ny=4, sx=1, rake=True):
        f0 = y0 if callable(y0) else (lambda u, v=y0: v)
        f1 = y1 if callable(y1) else (lambda u, v=y1: v)
        rows = []
        for u in lin(u0, u1, nu):
            row = []
            for y in lin(f0(u), f1(u), ny):
                x, z, f = s.plan_pt(u, off - thick / 2)
                row.append((sx * x, y, s.SH(z, y) if rake else z))
            rows.append(row)
        return loft(coll, name, rows, material, thickness=thick, smooth=50)
    def fpos(s, x, y, out=0.0):
        """Позиция на торце носа + поворот (rx, ry) для деталей, приставленных к облицовке."""
        K = s.K; c = K.W - K.BULGE - K.RPN; ax = abs(x)
        f = 0.0 if ax <= c else math.asin(min(1.0, (ax - c) / K.RPN))
        z = s.face_z(x, y)
        ry = (f if x > 0 else -f)
        return (x + math.sin(ry) * out, y, z + math.cos(f) * out), (-math.atan(K.NSL) if y > K.NSY else 0.0, ry, 0)
    # ---------------- сечения и лоскуты ----------------
    def section(s, z, top=None, ylo=None, yhi=None):
        W, ys, belt, wt, rt, ytop, crown = s.params(z, top)
        rb = s.K.RB; ytr = ytop - rt
        half = []
        if ylo is None:
            half += [(0.0, ys), ((W - rb) * 0.5, ys)]
            for i in range(5):
                a = math.radians(-90 + 90 * i / 4); half.append((W - rb + rb * math.cos(a), ys + rb + rb * math.sin(a)))
            y0 = ys + rb
        else:
            half += [(0.0, ylo), ((W - rb) * 0.5, ylo), (s.side_x(z, ylo, top), ylo)]; y0 = ylo
        if yhi is not None:
            for y in lin(y0, yhi, 7)[1:]: half.append((s.side_x(z, y, top), y))
            half += [((W) * 0.5, yhi), (0.0, yhi)]
            return half
        for y in lin(y0, belt, 5)[1:]: half.append((s.side_x(z, y, top), y))
        for y in lin(belt, ytr, 3)[1:]: half.append((s.side_x(z, y, top), y))
        for i in range(1, 7):
            a = math.radians(90 * i / 6); half.append((wt - rt + rt * math.cos(a), ytr + rt * math.sin(a)))
        c = wt - rt
        for i in range(1, 6):
            x = c * (1 - i / 5); half.append((x, ytop + crown * (1 - (x / c) ** 2)))
        return half
    def closed_loft(s, coll, name, zs, secf, material, shear=True, smooth=32):
        bm = bmesh.new(); rows = []
        for z in zs:
            half = secf(z)
            full = half + [(-x, y) for (x, y) in reversed(half[1:-1])]
            rows.append([bm.verts.new(B(x, y, s.SH(z, y) if shear else z)) for (x, y) in full])
        n = len(rows[0])
        for a, b in zip(rows[:-1], rows[1:]):
            for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        bm.faces.new(rows[0]); bm.faces.new(list(reversed(rows[-1])))
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(name, me); ob.data.materials.append(material); coll.objects.link(ob)
        bpy.context.view_layer.objects.active = ob; ob.select_set(True)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(smooth)); ob.select_set(False)
        return ob
    def side_patch(s, coll, name, z0, z1, ylo, yhi, material, off=0.0, thick=0.03, nz=8, ny=6, sx=1, top=None):
        f0 = ylo if callable(ylo) else (lambda z, v=ylo: v)
        f1 = yhi if callable(yhi) else (lambda z, v=yhi: v)
        rows = []
        for z in lin(z0, z1, nz):
            a, b = f0(z), f1(z)
            if b < a + 0.002: b = a + 0.002
            rows.append([(sx * (s.side_x(z, y, top) + off - thick / 2), y, s.SH(z, y)) for y in lin(a, b, ny)])
        return loft(coll, name, rows, material, thickness=thick, smooth=40)
    def top_patch(s, coll, name, z0, z1, s0, s1, material, off=0.0, thick=0.03, nz=8, ns=8, mirror=True, sx=1):
        rows = []
        for z in lin(z0, z1, nz):
            pts = [s.upper_pt(z, sp, off - thick / 2) for sp in lin(s0, s1, ns)]
            if mirror:
                row = [(-x, y, z) for (x, y) in pts] + [(x, y, z) for (x, y) in reversed(pts[:-1])]
            else:
                row = [(sx * x, y, z) for (x, y) in pts]
            rows.append(row)
        return loft(coll, name, rows, material, thickness=thick, smooth=40)
    def col(s, name):
        if name not in s.cols: s.cols[name] = collection(s.K.name + "_" + name)
        return s.cols[name]

    # ================= основной кузов =================
    def build_body(s, M):
        K = s.K; C = s.col("body"); P = M["paint"]; BK = M["black"]; IN = M["interior"]
        g = 0.006
        # передок (крылья, облицовка) — сплошное тело под капотом
        zc0 = K.ZDF1 + g
        zs = lin(zc0, K.ZN - 0.36, 16) + lin(K.ZN - 0.34, K.ZN, 10)
        def clip_sec(z):
            sec = s.section(z, "hood")
            return [(x, max(y, lt(K.YSC, z))) for (x, y) in sec]
        clip = s.closed_loft(C, "body_front_clip", zs, clip_sec, P)
        for sx in (-1, 1):
            cut(clip, cyl(C, "cut", K.ARCH, 0.7, (sx * (K.WX + 0.2), K.R, K.FZ), P, 'x', 48, 0.0))
        # пороги под передком позади арки
        for sx in (-1, 1):
            za = K.FZ - math.sqrt(max(0.0, K.ARCH ** 2 - (lt(K.YSC, K.ZDF1) - K.R) ** 2)) - 0.01
            s.side_patch(C, "body_rocker_front", zc0, za, lambda z: lt(K.YS, z), lambda z: lt(K.YSC, z) + 0.001, P, sx=sx, thick=0.03, nz=3, ny=3)
        # треугольник-«парус» у основания стойки A (черный)
        for sx in (-1, 1):
            s.side_patch(C, "cab_sail", zc0, K.ZWS0, lambda z: lt(K.YB, z) + 0.002, lambda z: max(lt(K.YB, z) + 0.004, s.ytr(z) - 0.006), BK, sx=sx, thick=0.02, nz=4, ny=3, top="cab")
        # стойки A, лобовое стекло, жабо
        for sx in (-1, 1):
            s.top_patch(C, "cab_pillar_a", K.ZWS1, K.ZWS0, 0.0, K.APIL, P, thick=0.03, nz=10, ns=6, mirror=False, sx=sx)
        s.top_patch(C, "glass_windshield", K.ZWS1, K.ZWS0, K.APIL + 0.005, 1.0, M["glass"], off=-0.006, thick=0.008, nz=10, ns=8)
        rows = []
        zc = K.ZH0 - 0.004
        for t in (0.0, 1.0):
            row = []
            for sp in lin(K.APIL, 1.0, 8):
                x, y = s.upper_pt(K.ZWS0, sp, -0.01)
                yy = y if t == 1.0 else s.top_y(zc, x * 0.98, "hood") + 0.003
                row.append((x if t else x * 0.98, yy, K.ZWS0 + 0.004 if t else zc))
            full = [(-p[0], p[1], p[2]) for p in row] + [p for p in reversed(row[:-1])]
            rows.append(full)
        loft(C, "cab_cowl", rows, BK, thickness=0.008)
        # крыша
        zr0 = K.ZDR0 - g if K.kind == "pickup" else K.ZT
        s.top_patch(C, "cab_roof", zr0, K.ZWS1, 0.0, 1.0, P, thick=0.03, nz=12, ns=8)
        # стойка B
        for sx in (-1, 1):
            s.side_patch(C, "cab_pillar_b_low", K.ZDR1 + g, K.ZDF0 - g, K.YD, lambda z: lt(K.YB, z), P, sx=sx, thick=0.06, nz=3, ny=5)
            s.side_patch(C, "cab_pillar_b", K.ZDR1 + g, K.ZDF0 - g, lambda z: lt(K.YB, z), lambda z: s.ytr(z) - 0.006, BK, sx=sx, thick=0.06, nz=3, ny=5)
            # пороги
            s.side_patch(C, "body_sill", K.ZDR0 - g, K.ZDF1 + g, lambda z: lt(K.YS, z), K.YD - g, P, sx=sx, thick=0.08, nz=10, ny=3)
            zb0 = K.ZCB if K.kind == "pickup" else K.ZT
            sk = s.side_patch(C, "body_sill_rear", zb0, K.ZDR0 - g, lambda z: lt(K.YS, z), K.FRY1 + 0.006, P, sx=sx, thick=0.08, nz=10, ny=3, top="cab")
            cut(sk, cyl(C, "cut", K.ARCH, 0.7, (sx * (K.WX + 0.2), K.R, K.RZ), P, 'x', 48, 0.0))
        # пол салона
        FW = K.W - 0.1
        box(C, "cab_floor", (2 * FW, 0.04, K.ZDF1 - K.ZDR0), (0, K.YFL - 0.02, (K.ZDF1 + K.ZDR0) / 2), IN, bevel=0.0)
        box(C, "cab_tunnel", (0.3, 0.16, K.ZDF1 - K.ZDF0 - 0.1), (0, K.YFL + 0.08, (K.ZDF1 + K.ZDF0) / 2 + 0.05), IN, bevel=0.03)
        # задняя часть кабины
        if K.kind == "pickup":
            zs = lin(K.ZCB, K.ZDR0 - g, 6)
            cb = s.closed_loft(C, "cab_back", zs, lambda z: s.section(z, "cab", ylo=K.FRY1 + 0.006), P, shear=False)
            for sx in (-1, 1):
                cut(cb, cyl(C, "cut", K.ARCH, 0.7, (sx * (K.WX + 0.2), K.R, K.RZ), P, 'x', 48, 0.0))
            yb = lt(K.YB, K.ZCB); yt = lt(K.YT, K.ZCB)
            hw = lt(K.WT, K.ZCB) - 0.16
            box(C, "cab_rear_window_frame", (2 * hw + 0.05, yt - yb - 0.12, 0.012), (0, (yb + yt) / 2, K.ZCB - 0.004), BK, bevel=0.01)
            box(C, "glass_rear", (2 * hw, yt - yb - 0.17, 0.012), (0, (yb + yt) / 2, K.ZCB - 0.009), M["glass_dark"], bevel=0.006)
            box(C, "cab_back_trim", (2 * (K.W - 0.12), yb - K.YFL, 0.02), (0, (yb + K.YFL) / 2, K.ZDR0 - g + 0.011), IN, bevel=0.0)
        else:
            s.build_suv_rear(M)
        s.build_interior(M)

    # ================= салон =================
    def build_interior(s, M):
        K = s.K; C = s.col("body"); IN = M["interior"]; ST = M["seat"]; BK = M["black"]
        y0 = K.YFL; belt = lt(K.YB, K.ZDF0)
        zd = K.ZDF1 - 0.01
        # торпедо
        prof = [(zd, y0 + 0.25), (zd, belt - 0.02), (zd - 0.25, belt + 0.02), (zd - 0.42, belt - 0.02), (zd - 0.47, belt - 0.12),
                (zd - 0.40, belt - 0.30), (zd - 0.30, y0 + 0.25)]
        profile(C, "cab_dashboard", prof, 2 * (K.W - 0.13), 0.0, IN, bevel=0.03)
        box(C, "cab_dash_trim", (2 * (K.W - 0.16), 0.03, 0.02), (0, belt - 0.16, zd - 0.452), M["trim"], bevel=0.008)
        # щиток приборов и экран мультимедиа
        dx = K.DRV_X
        box(C, "cab_cluster_hood", (0.36, 0.06, 0.14), (dx, belt + 0.03, zd - 0.37), IN, bevel=0.02)
        box(C, "cab_cluster", (0.32, 0.12, 0.012), (dx, belt - 0.04, zd - 0.43), M["screen"], rot=(-0.25, 0, 0), bevel=0.004)
        box(C, "cab_screen_bezel", (0.26, 0.17, 0.03), (0, belt + 0.05, zd - 0.43), BK, rot=(-0.2, 0, 0), bevel=0.01)
        box(C, "cab_screen", (0.23, 0.14, 0.01), (0, belt + 0.05, zd - 0.447), M["screen"], rot=(-0.2, 0, 0), bevel=0.003)
        for xx in (-0.17, 0.17, -(K.W - 0.27), K.W - 0.27):
            box(C, "cab_vent", (0.1, 0.05, 0.012), (xx, belt - 0.09, zd - 0.445), BK, bevel=0.004)
        # центральная консоль, рычаг КПП
        box(C, "cab_console", (0.24, 0.32, 0.5), (0, y0 + 0.24, zd - 0.6), IN, bevel=0.04)
        box(C, "cab_console_rear", (0.22, 0.2, 0.45), (0, y0 + 0.18, zd - 1.08), IN, bevel=0.04)
        cyl(C, "cab_gear_boot", 0.045, 0.04, (0, y0 + 0.415, zd - 0.62), BK, 'y', 16, 0.01, r2=0.03)
        cyl(C, "cab_gear_lever", 0.01, 0.16, (0, y0 + 0.5, zd - 0.62), M["trim"], 'y', 10, 0.003)
        sphere(C, "cab_gear_knob", 0.03, (0, y0 + 0.6, zd - 0.62), BK, scale=(1, 1.2, 1))
        cyl(C, "cab_handbrake", 0.018, 0.18, (0, y0 + 0.41, zd - 0.95), BK, 'z', 10, 0.005, rot=(0.3, 0, 0))
        # руль
        sz = zd - 0.62; sy = belt - 0.03; tilt = 0.42
        torus_ring(C, "cab_steering_wheel", 0.19, 0.016, (dx, sy, sz), BK, tilt)
        cyl(C, "cab_steering_hub", 0.06, 0.06, (dx, sy, sz + 0.02), BK, 'z', 20, 0.01, rot=(-tilt, 0, 0))
        for a in (0.0, 2.2, -2.2):
            p1 = (dx + 0.17 * math.sin(a), sy + 0.17 * math.cos(a) * math.cos(tilt), sz + 0.17 * math.cos(a) * math.sin(tilt))
            tube(C, "cab_steering_spoke", [(dx, sy, sz), p1], 0.014, BK, seg=6)
        tube(C, "cab_steering_column", [(dx, sy - 0.02, sz + 0.05), (dx, sy - 0.17, sz + 0.37)], 0.035, IN, seg=10)
        # педали
        for i, px in enumerate((dx + 0.14, dx, dx - 0.13)):
            if K.AUTO and i == 0: continue
            w = 0.1 if i < 2 else 0.065
            box(C, "cab_pedal", (w, 0.08, 0.015), (px, y0 + 0.13, zd - 0.25), BK, rot=(0.5, 0, 0), bevel=0.004)
            tube(C, "cab_pedal_arm", [(px, y0 + 0.16, zd - 0.24), (px, y0 + 0.36, zd - 0.12)], 0.007, BK, seg=6)
        # передние сиденья
        zs = getattr(K, "ZFS", K.ZDF0 + 0.17)
        for sx in (-1, 1):
            x = sx * abs(dx)
            box(C, "seat_front_rail", (0.4, 0.04, 0.5), (x, y0 + 0.02, zs), BK, bevel=0.005)
            box(C, "seat_front_cushion", (0.5, 0.13, 0.52), (x, y0 + 0.2, zs + 0.03), ST, bevel=0.05, seg=3)
            box(C, "seat_front_base", (0.42, 0.13, 0.42), (x, y0 + 0.07, zs), IN, bevel=0.02)
            box(C, "seat_front_back", (0.5, 0.6, 0.13), (x, y0 + 0.55, zs - 0.29), ST, rot=(-0.22, 0, 0), bevel=0.05, seg=3)
            box(C, "seat_front_headrest", (0.26, 0.17, 0.09), (x, y0 + 0.93, zs - 0.38), ST, rot=(-0.12, 0, 0), bevel=0.035)
            for dxh in (-0.07, 0.07):
                cyl(C, "seat_headrest_post", 0.007, 0.07, (x + dxh, y0 + 0.83, zs - 0.36), M["trim"], 'y', 8, 0.0)
        # задний диван
        zr = K.ZRS
        box(C, "seat_rear_base", (2 * (K.W - 0.2), 0.16, 0.45), (0, y0 + 0.08, zr + 0.04), IN, bevel=0.02)
        box(C, "seat_rear_cushion", (2 * (K.W - 0.2), 0.13, 0.52), (0, y0 + 0.225, zr + 0.06), ST, bevel=0.05, seg=3)
        box(C, "seat_rear_back", (2 * (K.W - 0.2), 0.58, 0.13), (0, y0 + 0.6, zr - 0.25), ST, rot=(-0.18, 0, 0), bevel=0.05, seg=3)
        for xx in (-0.45, 0.0, 0.45):
            box(C, "seat_rear_headrest", (0.24, 0.15, 0.08), (xx, y0 + 0.95, zr - 0.31), ST, rot=(-0.1, 0, 0), bevel=0.03)
        # потолок
        s.top_patch(C, "cab_headliner", (K.ZDR0 if K.kind == "pickup" else K.ZT + 0.06) + 0.02, K.ZWS1 - 0.02, 0.05, 1.0, M["headliner"], off=-0.045, thick=0.01, nz=6, ns=6)

    # ================= двери =================
    def build_door(s, M, key, z0, z1, sx, mirror=False, handle_z=None):
        K = s.K; g = 0.005; C = s.col("door_" + key); P = M["paint"]; BK = M["black"]
        za, zb = z0 + g, z1 - g
        belt = lambda z: lt(K.YB, z)
        ftop = lambda z: s.ytr(z) - 0.008
        s.side_patch(C, "door_panel", za, zb, K.YD, belt, P, sx=sx, thick=0.045, nz=10, ny=8)
        # нижняя кромка арки (задние двери у пикапов вырезаны по арке)
        # рамка окна (черная)
        fw = 0.05
        s.side_patch(C, "door_frame_top", za, zb, lambda z: max(belt(z) + 0.001, ftop(z) - fw), ftop, BK, sx=sx, thick=0.035, nz=12, ny=3)
        s.side_patch(C, "door_frame_rear", za, za + fw, belt, lambda z: ftop(z) - fw - 0.001, BK, sx=sx, thick=0.035, nz=2, ny=4)
        s.side_patch(C, "door_frame_front", zb - fw, zb, belt, lambda z: max(belt(z) + 0.003, ftop(z) - fw - 0.001), BK, sx=sx, thick=0.035, nz=2, ny=4)
        s.side_patch(C, "door_belt_trim", za, zb, lambda z: belt(z) - 0.012, belt, BK, sx=sx, off=0.004, thick=0.012, nz=6, ny=2)
        s.side_patch(C, "glass_door", za + fw + 0.002, zb - fw - 0.002, lambda z: belt(z) + 0.002, lambda z: max(belt(z) + 0.004, ftop(z) - fw - 0.002), M["glass"], off=-0.02, thick=0.006, nz=10, ny=4)
        # обшивка двери изнутри
        zm = (za + zb) / 2; xin = s.side_x(zm, 0.9) - 0.06
        box(C, "door_trim", (0.03, belt(zm) - K.YD - 0.06, zb - za - 0.08), (sx * xin, (belt(zm) + K.YD) / 2, zm), M["interior"], bevel=0.01)
        box(C, "door_armrest", (0.08, 0.05, (zb - za) * 0.5), (sx * (xin - 0.05), K.YD + 0.38, zm), M["interior"], bevel=0.015)
        # ручка
        hz = handle_z if handle_z is not None else za + 0.15
        hy = belt(hz) - 0.09
        hx = s.side_x(hz, hy)
        box(C, "door_handle_recess", (0.008, 0.06, 0.17), (sx * (hx + 0.002), hy, hz), BK, bevel=0.003)
        box(C, "door_handle", (0.025, 0.035, 0.15), (sx * (hx + 0.017), hy, hz), M["handle"], bevel=0.01)
        if mirror:
            mz = zb - 0.12; my = belt(mz) + 0.07; mx = s.side_x(mz, my)
            box(C, "mirrors_base", (0.04, 0.09, 0.14), (sx * (mx + 0.02), my, mz), BK, bevel=0.012)
            tube(C, "mirrors_arm", [(sx * (mx + 0.03), my, mz - 0.02), (sx * (mx + 0.12), my + 0.03, mz - 0.03)], 0.018, BK, seg=8)
            box(C, "mirrors_housing", (0.2, 0.15, 0.09), (sx * (mx + 0.2), my + 0.05, mz - 0.04), M["mirror_cap"], bevel=0.035, seg=3)
            box(C, "mirrors_glass", (0.18, 0.13, 0.008), (sx * (mx + 0.205), my + 0.05, mz - 0.088), M["chrome"], bevel=0.003)
            box(C, "mirrors_turn", (0.08, 0.015, 0.02), (sx * (mx + 0.25), my + 0.005, mz - 0.01), M["amber"], bevel=0.004)
        # ось петель: передняя кромка, по наружной поверхности
        hy0 = (K.YD + belt(zb)) / 2
        s.hinges["door_" + key] = (sx * s.side_x(zb, hy0), hy0, zb)

    # ================= капот =================
    def build_hood(s, M):
        K = s.K; C = s.col("hood"); P = M["paint"]
        rows = []
        for z in lin(K.ZH0, K.ZH1, 16):
            hw = min(K.HW, s.w(z) - 0.08)
            row = []
            for x in lin(-hw, hw, 17):
                y = s.top_y(z, x, "hood") + 0.017
                row.append((x, y, s.SH(z, y)))
            rows.append(row)
        loft(C, "hood_panel", rows, P, thickness=0.028, smooth=40)
        s.hinges["hood"] = (0.0, s.top_y(K.ZH0, 0, "hood") + 0.017, K.ZH0)

    # ================= корма внедорожника =================
    def build_suv_rear(s, M):
        """Полая задняя часть универсала: боковины с арками, задняя стенка с проёмом, пол багажника."""
        K = s.K; C = s.col("body"); P = M["paint"]; BK = M["black"]; g = 0.006
        z0, z1 = K.ZT + 0.04, K.ZDR0 - g
        for sx in (-1, 1):
            sp = s.side_patch(C, "body_rear_side", z0, z1, K.FRY1 + 0.006, lambda z: s.ytr(z) - 0.004, P, sx=sx, thick=0.04, nz=12, ny=8, top="cab")
            cut(sp, cyl(C, "cut", K.ARCH, 0.4, (sx * (K.WX + 0.2), K.R, K.RZ), P, 'x', 48, 0.0))
            xi = K.WX - K.TW / 2 - 0.05
            xo = s.side_x(K.RZ, 0.9) - 0.04
            box(C, "body_cargo_tub_top", (xo - xi, 0.03, 2 * K.ARCH + 0.04), (sx * (xi + xo) / 2, K.R + K.ARCH + 0.016, K.RZ), M["interior"], bevel=0.0)
            box(C, "body_cargo_tub_inner", (0.02, K.R + K.ARCH + 0.03 - K.FRY1, 2 * K.ARCH + 0.04), (sx * (xi - 0.01), (K.R + K.ARCH + 0.03 + K.FRY1) / 2, K.RZ), M["interior"], bevel=0.0)
        rw = s.closed_loft(C, "body_rear_wall", lin(K.ZT, K.ZT + 0.04, 2), lambda z: s.section(z, "cab", ylo=K.FRY1 + 0.006), P, shear=False)
        s.rear_win = (s.side_x(K.ZT, 1.5, "cab") - 0.2, lt(K.YB, K.ZT) + 0.05, lt(K.YT, K.ZT) - 0.11)
        hw, ya, yb = s.rear_win
        cut(rw, box(C, "cut", (2 * hw, yb - ya, 0.2), (0, (ya + yb) / 2, K.ZT + 0.02), P, bevel=0.0))
        box(C, "body_cargo_floor", (2 * (K.WX - K.TW / 2 - 0.06), 0.03, z1 - z0), (0, K.YFL + 0.02, (z0 + z1) / 2), M["bedliner"], bevel=0.0)
        box(C, "body_cargo_floor_under", (2 * (K.WX - K.TW / 2 - 0.06), K.YFL - K.FRY1 + 0.004, z1 - z0), (0, (K.YFL + K.FRY1) / 2 + 0.003, (z0 + z1) / 2), BK, bevel=0.0)

    # ================= бортовая платформа пикапа =================
    def build_bed(s, M, name_txt):
        K = s.K; C = s.col("body"); P = M["paint"]; BK = M["black"]; g = 0.006
        zf = K.ZCB - 0.04; zt = K.ZT + K.TGT + g
        ybed = lambda z: lt(K.YB, z)
        bt = 0.05
        for sx in (-1, 1):
            sp = s.side_patch(C, "body_bed_side", zt - K.TGT - g, zf, lambda z: lt(K.YS, z), lambda z: ybed(z) - 0.004, P, sx=sx, thick=bt, nz=14, ny=6)
            cut(sp, cyl(C, "cut", K.ARCH, 0.4, (sx * (K.WX + 0.2), K.R, K.RZ), P, 'x', 48, 0.0))
            xo = s.side_x(K.RZ, 1.0); xi = xo - 0.07
            yb = lt(K.YB, K.RZ); zr1 = K.ZT + K.TGT + 0.008
            box(C, "body_bed_rail", (0.085, 0.03, zf - zr1), (sx * (xo - 0.04), yb + 0.012, (zf + zr1) / 2), M["rail_cap"], bevel=0.008)
            h = yb - 0.006 - K.YBF
            box(C, "body_bed_inner", (0.02, h, zf - zt - 0.02), (sx * (xi - 0.01), K.YBF + h / 2, (zf + zt) / 2), P, bevel=0.0)
            box(C, "body_bed_tub", (0.17, 0.22, 2 * K.ARCH - 0.04), (sx * (xi - 0.105), K.YBF + 0.11, K.RZ), M["bedliner"], bevel=0.06, seg=3)
            # стойка у заднего борта
            box(C, "body_bed_post", (0.03, lt(K.YB, K.ZT) - K.YTG0 - 0.01, 0.05), (sx * (xo - 0.065), (lt(K.YB, K.ZT) + K.YTG0) / 2 - 0.005, K.ZT + K.TGT + 0.035), P, bevel=0.008)
        box(C, "body_bed_floor", (2 * (K.W - 0.1), 0.03, zf - zt), (0, K.YBF - 0.015, (zf + zt) / 2), M["bedliner"], bevel=0.0)
        for i in range(8):
            xx = -0.7 + 1.4 * i / 7
            box(C, "body_bed_rib", (0.04, 0.012, zf - zt - 0.1), (xx, K.YBF + 0.006, (zf + zt) / 2), M["bedliner"], bevel=0.004)
        box(C, "body_bed_front", (2 * (K.W - 0.1), lt(K.YB, zf) - K.YBF, 0.04), (0, (lt(K.YB, zf) + K.YBF) / 2, zf - 0.02), P, bevel=0.01)
        box(C, "body_bed_under", (2 * (K.WX - K.TW / 2 - 0.04), K.YBF - 0.032 - K.FRY1, zf - zt), (0, (K.YBF - 0.032 + K.FRY1) / 2 + 0.001, (zf + zt) / 2), BK, bevel=0.0)
        # задний борт
        T = s.col("tailgate")
        hw = s.side_x(K.ZT, 1.0) - 0.075
        ytop = lt(K.YB, K.ZT) - 0.004
        box(T, "tailgate_panel", (2 * hw, ytop - K.YTG0, K.TGT), (0, (ytop + K.YTG0) / 2, K.ZT + K.TGT / 2), P, bevel=0.012)
        box(T, "tailgate_cap", (2 * hw - 0.02, 0.012, K.TGT - 0.006), (0, ytop + 0.006, K.ZT + K.TGT / 2), M["rail_cap"], bevel=0.004)
        box(T, "tailgate_handle_bezel", (0.24, 0.07, 0.01), (0, ytop - 0.08, K.ZT - 0.004), BK, bevel=0.004)
        box(T, "tailgate_handle", (0.18, 0.03, 0.012), (0, ytop - 0.085, K.ZT - 0.01), M["handle"], bevel=0.004)
        text3d(T, "tailgate_badge", name_txt, 0.14, (0, (ytop + K.YTG0) / 2 - 0.02, K.ZT - 0.006), (0, math.pi, 0), M["badge"], depth=0.006)
        box(T, "tailgate_inner", (2 * hw - 0.08, ytop - K.YTG0 - 0.08, 0.02), (0, (ytop + K.YTG0) / 2, K.ZT + K.TGT + 0.011), M["paint"], bevel=0.006)
        s.hinges["tailgate"] = (0.0, K.YTG0, K.ZT + K.TGT / 2)

    # ================= рама и подвеска =================
    def build_chassis(s, M, front_solid=False):
        K = s.K; C = s.col("body"); BK = M["black"]; ST = M["steel"]
        y0, y1 = K.FRY0, K.FRY1
        for sx in (-1, 1):
            box(C, "frame_rail", (0.07, y1 - y0, K.FRZ1 - K.FRZ0), (sx * K.FRX, (y0 + y1) / 2, (K.FRZ0 + K.FRZ1) / 2), BK, bevel=0.008)
        for z in lin(K.FRZ0 + 0.05, K.FRZ1 - 0.05, 6):
            box(C, "frame_cross", (2 * K.FRX - 0.07, 0.07, 0.06), (0, (y0 + y1) / 2, z), BK, bevel=0.006)
        for sx in (-1, 1):
            for z in (K.FZ, K.RZ):
                ws = (sx * K.WX, K.R, z)
                # ступица/кулак (неподвижная часть) и суппорт
                cyl(C, "frame_hub", 0.065, 0.03, (sx * (K.WX - 0.018), K.R, z), ST, 'x', 18, 0.005)
                cyl(C, "frame_knuckle", 0.085, 0.06, (sx * (K.WX - 0.065), K.R, z), BK, 'x', 18, 0.01)
                a = math.radians(35)
                box(C, "frame_caliper", (0.065, 0.06, 0.11), (sx * (K.WX + 0.002), K.R + 0.125 * math.cos(a), z - 0.125 * math.sin(a)), M["caliper"], rot=(-a, 0, 0), bevel=0.015)
            if not front_solid:
                # передняя независимая подвеска: рычаги + койловер
                kx = K.WX - 0.065
                for dz in (-0.16, 0.16):
                    tube(C, "frame_lower_arm", [(sx * (kx - 0.03), K.R - 0.07, K.FZ), (sx * (K.FRX + 0.04), y0 - 0.02, K.FZ + dz)], 0.022, BK, seg=8)
                    tube(C, "frame_upper_arm", [(sx * (kx - 0.03), K.R + 0.075, K.FZ), (sx * (K.FRX + 0.04), y1 - 0.02, K.FZ + dz * 0.7)], 0.018, BK, seg=8)
                tube(C, "frame_coil", [(sx * (K.FRX + 0.12), K.R - 0.06, K.FZ - 0.05), (sx * (K.FRX + 0.07), lt(K.YSC, K.FZ - 0.2) - 0.005, K.FZ - 0.05)], 0.05, M["spring"], seg=12)
                tube(C, "frame_tie_rod", [(sx * (kx - 0.02), K.R, K.FZ - 0.13), (sx * 0.15, K.R + 0.02, K.FZ - 0.15)], 0.012, ST, seg=6)
            # рессоры/пружины сзади
            L = 1.2
            box(C, "frame_leaf_spring", (0.06, y0 - (K.R + 0.055), L), (sx * K.FRX, (y0 + K.R + 0.055) / 2, K.RZ), ST, bevel=0.006)
            for dz in (-L / 2, L / 2):
                box(C, "frame_spring_hanger", (0.05, 0.06, 0.05), (sx * K.FRX, y0 - 0.02, K.RZ + dz), BK, bevel=0.006)
            box(C, "frame_ubolt", (0.08, 0.1, 0.07), (sx * K.FRX, K.R + 0.03, K.RZ), BK, bevel=0.01)
            tube(C, "frame_rear_shock", [(sx * (K.FRX - 0.09), K.R - 0.03, K.RZ + 0.12), (sx * (K.FRX - 0.07), y0 + 0.02, K.RZ + 0.32)], 0.024, BK, seg=8)
        # мосты
        box(C, "axle_rear", (2 * (K.WX - 0.1), 0.1, 0.1), (0, K.R, K.RZ), ST, bevel=0.03)
        sphere(C, "axle_rear_diff", 0.14, (0.0, K.R, K.RZ + 0.03), ST, scale=(1.0, 0.95, 1.1))
        if front_solid:
            box(C, "axle_front", (2 * (K.WX - 0.1), 0.1, 0.1), (0, K.R, K.FZ), ST, bevel=0.03)
            sphere(C, "axle_front_diff", 0.14, (-0.12, K.R, K.FZ - 0.02), ST, scale=(1.0, 0.95, 1.1))
            for sx in (-1, 1):
                tube(C, "frame_front_coil", [(sx * K.FRX, K.R + 0.05, K.FZ), (sx * K.FRX, K.FRY0 - 0.003, K.FZ)], 0.06, M["spring"], seg=12)
                tube(C, "frame_radius_arm", [(sx * K.FRX, K.R - 0.04, K.FZ - 0.05), (sx * K.FRX, y0 - 0.03, K.FZ - 0.9)], 0.02, BK, seg=8)
            tube(C, "frame_panhard", [(0.55, K.R + 0.02, K.FZ + 0.1), (-K.FRX, y0 - 0.02, K.FZ + 0.1)], 0.018, BK, seg=8)
        else:
            box(C, "axle_front_diff", (0.3, 0.2, 0.3), (0.06, K.R + 0.05, K.FZ), ST, bevel=0.04)
            for sx in (-1, 1):
                tube(C, "axle_front_shaft", [(sx * 0.15, K.R + 0.03, K.FZ), (sx * (K.WX - 0.1), K.R, K.FZ)], 0.025, ST, seg=8)
        # валы, бак, выпуск
        tube(C, "frame_driveshaft", [(0.0, K.R + 0.04, K.RZ + 0.12), (0.0, y0 - 0.06, K.FRZ1 * 0.3)], 0.035, ST, seg=10)
        tube(C, "frame_driveshaft", [(0.06, K.R + 0.06, K.FZ - 0.16), (0.03, y0 - 0.06, K.FRZ1 * 0.3 + 0.2)], 0.03, ST, seg=10)
        box(C, "frame_transfer", (0.28, 0.2, 0.36), (0.02, y0 - 0.06, K.FRZ1 * 0.3 + 0.38), ST, bevel=0.03)
        box(C, "frame_fuel_tank", (0.3, 0.18, 0.6), (0.23, y0 - 0.09, K.ZDR0 + 0.25), BK, bevel=0.04)
        cyl(C, "frame_muffler", 0.1, 0.6, (-0.6, y0 - 0.1, (K.ZDR0 + K.RZ) / 2 + 0.25), ST, 'z', 18)
        tube(C, "frame_exhaust", [(-0.25, y0 - 0.08, K.FZ - 0.3), (-0.6, y0 - 0.1, K.ZDF0), (-0.6, y0 - 0.1, (K.ZDR0 + K.RZ) / 2 + 0.55)], 0.028, ST, seg=8)
        tube(C, "frame_exhaust", [(-0.6, y0 - 0.1, (K.ZDR0 + K.RZ) / 2 - 0.05), (-0.62, y0 - 0.12, K.RZ - 0.35), (-0.6, K.R + 0.05, K.ZT + 0.35)], 0.028, ST, seg=8)
        for z in ((K.ZDR0 + K.RZ) / 2 + 0.05, (K.ZDR0 + K.RZ) / 2 + 0.45):
            box(C, "frame_exhaust_hanger", (0.025, 0.1, 0.025), (-0.6, y0 + 0.0, z), BK, bevel=0.0)
        box(C, "frame_exhaust_hanger_bar", (abs(-0.6 + K.FRX) + 0.04, 0.025, 0.025), ((-0.6 - K.FRX) / 2, y0 + 0.04, (K.ZDR0 + K.RZ) / 2 + 0.25), BK, bevel=0.0)

    # ================= колесо =================
    def build_wheel(s, M, spokes=6, style="alloy"):
        K = s.K; Wc = s.col("wheel"); RB = M["rubber"]; DISC = M["rim"]
        R, TW, RR = K.R, K.TW, K.RR
        RO = R - 0.014
        rc, hh, hw = (RO + RR) / 2, (RO - RR) / 2, TW / 2
        pts = [(RR, -hw * 0.75)]
        for i in range(33):
            t = -0.88 * math.pi + 1.76 * math.pi * i / 32
            pts.append((rc + hh * (abs(math.cos(t)) ** 0.3) * (1 if math.cos(t) >= 0 else -1), hw * (abs(math.sin(t)) ** 0.3) * (1 if math.sin(t) >= 0 else -1)))
        pts.append((RR, hw * 0.75))
        revolve(Wc, "wheel_tire", pts, (0, 0, 0), RB, seg=64, smooth=50)
        text3d_ring = None
        n = 34
        for i in range(n):
            for sd in (-1, 1):
                a = 2 * math.pi * (i + (0.5 if sd > 0 else 0)) / n
                box(Wc, "wheel_tread_block", (TW * 0.36, 0.024, 0.06), (sd * TW * 0.26, math.cos(a) * (R - 0.012), math.sin(a) * (R - 0.012)), RB, rot=(a, 0, 0), local_ry=sd * 0.18, bevel=0.006)
                box(Wc, "wheel_tread_shoulder", (0.03, 0.04, 0.045), (sd * TW * 0.47, math.cos(a + 0.05) * (R - 0.03), math.sin(a + 0.05) * (R - 0.03)), RB, rot=(a + 0.05, 0, 0), bevel=0.008)
            a = 2 * math.pi * i / n
            box(Wc, "wheel_tread_center", (TW * 0.14, 0.022, 0.04), (0, math.cos(a) * (R - 0.012), math.sin(a) * (R - 0.012)), RB, rot=(a, 0, 0), bevel=0.005)
        # обод (бочка) и лицевая часть
        revolve(Wc, "wheel_rim", [(RR - 0.018, -TW * 0.45), (RR + 0.016, -TW * 0.44), (RR + 0.016, -TW * 0.40), (RR - 0.01, -TW * 0.37),
                                  (RR - 0.01, TW * 0.30), (RR + 0.012, TW * 0.38), (RR + 0.02, TW * 0.44), (RR - 0.015, TW * 0.46), (RR - 0.03, TW * 0.40)], (0, 0, 0), DISC, seg=64, smooth=40)
        revolve(Wc, "wheel_center", [(0.11, TW * 0.22), (0.105, TW * 0.30), (0.075, TW * 0.34), (0.0, TW * 0.345)], (0, 0, 0), DISC, seg=40, smooth=40)
        for i in range(spokes):
            a = 2 * math.pi * i / spokes
            rmid = (0.1 + RR - 0.02) / 2; L = RR - 0.02 - 0.09
            for da in ((-0.06, 0.06) if style == "split" else (0.0,)):
                aa = a + da
                box(Wc, "wheel_spoke", (0.04, L, 0.05 if style == "split" else 0.075), (TW * 0.30, math.cos(aa) * rmid, math.sin(aa) * rmid), DISC, rot=(aa, 0, 0), taper=(1.0, 1.0 if style == "split" else 0.75), bevel=0.012)
        for i in range(6):
            a = 2 * math.pi * (i + 0.5) / 6
            cyl(Wc, "wheel_nut", 0.011, 0.03, (TW * 0.35, math.cos(a) * 0.06, math.sin(a) * 0.06), M["steel_light"], 'x', 6, 0.002)
        cyl(Wc, "wheel_cap", 0.035, 0.015, (TW * 0.35, 0, 0), M["badge"], 'x', 20, 0.004)
        # тормозной диск (вращается с колесом)
        revolve(Wc, "wheel_brake_disc", [(0.075, -0.01), (0.155, -0.01), (0.155, 0.014), (0.075, 0.014)], (0, 0, 0), M["rotor"], seg=48, smooth=30)
        cyl(Wc, "wheel_brake_hat", 0.072, 0.04, (0.03, 0, 0), M["rotor"], 'x', 32, 0.005)

    # ================= сборка и экспорт =================
    def place(s, src, pos, rot_y=0.0):
        out = []
        for o in src.objects:
            d = o.copy(); d.data = o.data
            d.matrix_world = Matrix.Translation(B(*pos)) @ Matrix.Rotation(rot_y, 4, 'Z') @ o.matrix_world
            bpy.context.scene.collection.objects.link(d); out.append(d)
        return out

    def finish(s, outdir, previews):
        K = s.K
        GAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "game", "assets", "models", K.name)
        os.makedirs(GAME, exist_ok=True); os.makedirs(outdir, exist_ok=True)
        Wc = s.cols["wheel"]
        wl = []
        for sx in (-1, 1):
            for z in (K.FZ, K.RZ):
                wl.append(s.place(Wc, (sx * K.WX, K.R, z), 0.0 if sx > 0 else math.pi))
        for o in Wc.objects: o.hide_render = True
        AO = int(os.environ.get("AO_SAMPLES", "16"))
        parts = [o for n, c in s.cols.items() if n != "wheel" for o in c.objects if o.type == 'MESH']
        bake_ao_and_dirt(None, samples=AO, dirt_height=0.9, dirt_amount=0.18, objs=parts)
        bake_ao_and_dirt(None, samples=AO, dirt_height=1.0, dirt_amount=0.25, objs=[o for o in wl[2] if o.type == 'MESH'])
        for o in Wc.objects: o.hide_render = False
        for n, c in s.cols.items():
            fn = os.path.join(GAME, "%s_%s.glb" % (K.name, n))
            h = s.hinges.get(n)
            if h:
                T = Matrix.Translation(-B(*h))
                for o in c.objects: o.matrix_world = T @ o.matrix_world
            export_glb(c, fn)
            if h:
                T = Matrix.Translation(B(*h))
                for o in c.objects: o.matrix_world = T @ o.matrix_world
        print("EXPORT OK", GAME)
        for n, h in s.hinges.items(): print("HINGE", n, tuple(round(v, 3) for v in h))
        if os.environ.get("PREVIEW", "1") == "1":
            for o in Wc.objects: o.hide_render = True
            sm = int(os.environ.get("PREVIEW_SAMPLES", "24"))
            for (fname, tgt, cam, kw) in previews:
                preview(os.path.join(outdir, fname), tgt, cam, samples=sm, **kw)
            print("PREVIEW OK")

def torus_ring(coll, name, R, r, pos, material, tilt):
    """Обод руля: кольцо в плоскости, наклонённой на tilt (смотрит на водителя, назад)."""
    pts = []
    for i in range(33):
        a = 2 * math.pi * i / 32
        pts.append((pos[0] + R * math.sin(a), pos[1] + R * math.cos(a) * math.cos(tilt), pos[2] + R * math.cos(a) * math.sin(tilt)))
    return tube(coll, name, pts, r, material, seg=8)

def car_mats(paint_rgb, rim_rgb=(0.55, 0.56, 0.58), clear=0.5):
    M = std_mats()
    M["paint"] = mat("paint_body", paint_rgb, 0.3, 0.0, clearcoat=clear)
    M["black"] = mat("plastic_black", (0.018, 0.018, 0.02), 0.55)
    M["glass"] = glass_mat("glass_clear", (0.05, 0.07, 0.08), 0.35)
    M["glass_dark"] = glass_mat("glass_tinted", (0.02, 0.025, 0.03), 0.8)
    M["interior"] = mat("interior_plastic", (0.035, 0.035, 0.038), 0.7)
    M["seat"] = mat("seat_fabric", (0.045, 0.045, 0.05), 0.9)
    M["headliner"] = mat("headliner", (0.35, 0.34, 0.32), 0.9)
    M["trim"] = mat("trim_silver", (0.5, 0.5, 0.52), 0.35, 0.8)
    M["screen"] = mat("screen", (0.01, 0.015, 0.03), 0.15, 0.0, emission=(0.05, 0.12, 0.25))
    M["handle"] = mat("handle_black", (0.02, 0.02, 0.022), 0.4)
    M["mirror_cap"] = M["black"]
    M["rim"] = mat("rim_alloy", rim_rgb, 0.3, 0.85)
    M["rotor"] = mat("brake_rotor", (0.28, 0.27, 0.26), 0.45, 0.9)
    M["caliper"] = mat("brake_caliper", (0.08, 0.08, 0.085), 0.5, 0.5)
    M["spring"] = mat("coil_spring", (0.06, 0.06, 0.07), 0.5, 0.3)
    M["rail_cap"] = M["black"]
    M["bedliner"] = mat("bedliner", (0.03, 0.03, 0.032), 0.95)
    M["badge"] = M["chrome"]
    return M
