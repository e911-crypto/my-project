"""Komatsu HD785-7 — облицовка радиатора с решёткой M3110-028001 (рис. 659): кожух 1 (561-84-8B320) — П-образная рама из листа
(верхняя коробка + две ноги на бампере), решётка 21 (561-84-81830) — 6 полос сетки и верхняя полоса с табличкой 22
(09693-00630, KOMATSU), поручень 20 (561-54-81763) на планках 6 / 7, люк 2 (561-54-81150) над пробками радиатора,
кнопки 12 (409-03-19130) шторки, прокладки 16 под лапами. Таблица размеров — docs/measure/cooling_C0110.md («Облицовка»).

Оси машины: x — влево (+), y — вверх, z — вперёд; Blender X = x, Y = −z, Z = y.
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector
import hd785_frame as F
import hd785_fastener as FST
from hd785_frame import _bl, _circ, _prism_uv, _rev
from hd785_exhaust_pipe import fillet, sweep_solid, circle, tube
import hd785_radiator as R

STEEL, RUB = 7850.0, 1150.0
GM = "M3110-028001"
EX, EY, EZ = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

XO, XI = 1.108, 1.008                     # [«Наружная ширина»]: ±1,108 по брошюре и фото 1_front (22.12.2026: было ±1,18 «под выдуманные
                                           # боковые баки охладителей»); передняя полоса ноги 0,10 ([Ф] 25 / 570 ширины)
XG = XI - 0.04                             # полуширина рамы решётки (боковины XG…XI)
XF = 0.5 * (XI + XO)                       # ось лапы: отверстия болтов 15 (= hd785_frame.GUARD_FOOT_HOLES)
ZF, TG = 4.96, 0.0035                      # [«Передняя плоскость»]; лист 3,5 мм (масса 120 кг по [М1675])
YG0, YG1, ZGR = 3.18, 3.40, 4.36           # [«Верх»]: верхняя коробка, задняя кромка по [С]
Y_BUMP, N_SHIM = 1.345, 6                  # верх бампера; прокладки 16 (1 мм) — по 6 под каждой лапой
Y_FT = Y_BUMP + 0.001 * N_SHIM             # низ лапы
Y_LEG = Y_FT + 0.012                       # верх лапы (низ ног)
Z_DECK, Y_DECK0 = 4.625, 2.95              # перед палубы 8A140 (z 4,62 при |x| ≥ 1,15, y 3,02…3,10) — вырез ноги
Z_LEG_R = 4.88                             # задняя кромка боковины ноги: [С] стр. 19 — тёмная полоса боковины 152…183 пкс → z 4,90…4,98 (ОЦЕНКА ±0,02)


def z_web(y):
    """Передняя грань стенки стойки рамы (hd785_frame: (4,87; 1,345) → (4,486; 3,10))."""
    return 4.87 + (y - 1.345) * (4.486 - 4.87) / (3.10 - 1.345)


def bx(bm, x0, x1, y0, y1, z0, z1):
    F._box(bm, min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1))


def _o(coll, M, name, bm, mat, rho, smooth=True):
    return F._obj(coll, M, name, bm, mat, rho, smooth)


def guard(coll, M):
    """Кожух 1: ноги — передняя полоса, внутренняя стенка, наружная стенка до передней грани стойки рамы (у палубы — вырез до
    z 4,625), лапа с двумя отверстиями под болты 15; верхняя коробка — крыша с люком под крышку 2, лицевой лист со скруглением
    R 0,06, боковины, задний отгиб, поперечная диафрагма с полкой на щитках радиатора (болты 17)."""
    bm = bmesh.new()
    for s in (1, -1):
        bx(bm, s * XI, s * XO, Y_LEG, YG0, ZF - TG, ZF)                                     # передняя полоса ноги
        bx(bm, s * XI, s * (XI + TG), Y_LEG, YG0, 4.86, ZF - TG)                            # внутренняя стенка
        prof = [(ZF - TG, Y_LEG), (Z_LEG_R, Y_LEG), (Z_LEG_R, YG0), (ZF - TG, YG0)]          # 22.12.2026: была до передней грани стойки
                                                                                     # рамы (z 4,49…4,87); по [С] боковина 8 см
        F._prism_zy(bm, prof, *sorted((s * (XO - TG), s * XO)))                             # наружная стенка
        F._prism_xz(bm, [(s * XI, 4.875), (s * XO, 4.875), (s * XO, ZF), (s * XI, ZF)][::s], Y_FT, Y_LEG,
                    [_circ(s * XF, z, 0.0085, 16)[::-1] for z in (4.895, 4.935)])           # лапа
    # верхняя коробка
    R_N = 0.06
    hole = [(-0.32, 4.43), (-0.32, 4.60), (0.38, 4.60), (0.38, 4.43)][::-1]
    F._prism_xz(bm, [(-XO, ZGR), (XO, ZGR), (XO, ZF - R_N), (-XO, ZF - R_N)], YG1 - TG, YG1, [hole])
    bx(bm, -XO, XO, YG0, YG1 - R_N, ZF - TG, ZF)
    P = [Vector((0.0, YG1 - R_N + R_N * math.sin(math.pi / 2 * k / 8), ZF - R_N + R_N * math.cos(math.pi / 2 * k / 8))) for k in range(9)]
    for k in range(8):                                                                      # скругление: 8 граней
        a, b = P[k], P[k + 1]
        d = (b - a); n = Vector((0.0, d.z, -d.y)).normalized()
        _prism_uv(bm, a, EX, d.normalized(), -n, [(-XO, 0), (XO, 0), (XO, d.length), (-XO, d.length)], TG)
    for s in (1, -1):
        bx(bm, s * (XO - TG), s * XO, YG0, YG1 - TG, ZGR, ZF - TG)                          # боковины
    bx(bm, -XO + TG, XO - TG, YG1 - 0.08, YG1 - TG, ZGR, ZGR + TG)                          # задний отгиб
    bx(bm, -XO + TG, XO - TG, YG0 + 0.010, YG1 - TG, 4.628, 4.633)                          # диафрагма (22.12.2026: 4,615 → 4,628 —
                                                                                            # за гайками болтов крышки 2 и колпачками 19)
    F._prism_xz(bm, [(-XO + TG, 4.585), (XO - TG, 4.585), (XO - TG, 4.633), (-XO + TG, 4.633)], YG0, YG0 + 0.010,
                [_circ(x, 4.60, 0.0068, 16)[::-1] for x in (-0.45, 0.03, 0.45)])           # полка на щитках радиатора (22.12.2026:
                                                                                            # была z 4,55…4,62 — на головках болтов щитков)
    return _o(coll, M, "guard@561-84-8B320@%s" % GM, bm, "black", STEEL)


def grille(coll, M):
    """Решётка 21: рама из уголков, нижняя планка на бампере, верхняя сплошная полоса под табличку, 5 горизонтальных планок
    и 6 полос сетки (проволока Ø4: горизонтали через 22 мм, вертикали через 45 мм — по фото [Ф]); спереди по бокам — полки
    под болты 23 к ногам кожуха."""
    bm = bmesh.new()
    yb0, yb1, ytop = 1.35, 1.39, 3.00
    zg0, zg1 = 4.922, 4.955                                    # 22.12.2026: было 4,900…4,948 — заходило в конденсатор и маслоохладитель
                                                              # (перёд z 4,907 / 4,917; [М82] сбоку перёд узла ≈ 4,91)
    for s in (1, -1):
        bx(bm, s * XG, s * XI, yb0, YG0, zg0, zg1)                                          # боковины рамы
        for y in (1.55, 2.10, 2.65, 3.08):
            bx(bm, s * XG, s * (XI + 0.045), y - 0.04, y + 0.04, ZF, ZF + 0.006)           # полки под болты 23
    bx(bm, -XG, XG, yb0, yb1, zg0, zg1)
    bx(bm, -XG, XG, ytop, YG0, zg1 - 0.006, zg1)                                             # верхняя полоса
    bx(bm, -XG, XG, ytop, ytop + 0.006, zg0, zg1)
    hb = (ytop - yb1) / 6
    for k in range(1, 6):
        y = yb1 + hb * k
        bx(bm, -XG, XG, y - 0.015, y + 0.015, zg0, zg1)
    zc = 0.5 * (zg0 + zg1)
    for k in range(6):
        y0, y1 = yb1 + hb * k + (0.015 if k else 0.0), yb1 + hb * (k + 1) - (0.015 if k < 5 else 0.0)
        n = int((y1 - y0) / 0.022)
        for j in range(1, n):
            y = y0 + (y1 - y0) * j / n
            bx(bm, -XG, XG, y - 0.002, y + 0.002, zc - 0.002 + 0.002, zc + 0.002 + 0.002)
        for j in range(1, int(2 * XG / 0.045)):
            x = -XG + 2 * XG * j / int(2 * XG / 0.045)
            bx(bm, x - 0.002, x + 0.002, y0, y1, zc - 0.006, zc - 0.002)
    return _o(coll, M, "grille@561-84-81830@%s" % GM, bm, "black", STEEL * 0.18)    # 22.12.2026: 0,55 давало 330 кг узла при 165 по [М1675]


def logo(coll, M):
    """Табличка 22 (09693-00630) на верхней полосе решётки: чёрная пластина с выпуклыми белыми буквами KOMATSU (по фото [Ф]:
    буквы ≈ 0,075 м, ширина надписи ≈ 0,62 м; шрифт — жирный рубленый, ОЦЕНКА начертания)."""
    out = []
    bm = bmesh.new(); bx(bm, -0.36, 0.36, 3.035, 3.145, 4.955, 4.959)
    out.append(_o(coll, M, "plate@09693-00630@%s" % GM, bm, "black", STEEL))
    cu = bpy.data.curves.new("komatsu", "FONT"); cu.body = "KOMATSU"; cu.size = 0.105; cu.extrude = 0.0015
    cu.align_x = "CENTER"; cu.align_y = "CENTER"
    try:
        cu.font = bpy.data.fonts.load("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
    except Exception:
        pass
    t = bpy.data.objects.new("komatsu_txt", cu); bpy.context.scene.collection.objects.link(t)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(t, do_unlink=True); bpy.data.curves.remove(cu)
    bm = bmesh.new(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    xs = [v.co.x for v in bm.verts]; sc = 0.62 / (max(xs) - min(xs)); xm = 0.5 * (max(xs) + min(xs))   # по середине таблички
    for v in bm.verts:                                     # шрифт в плоскости XY → лицевая плоскость машины (x, y), выдавливание вперёд
        x, y, z = v.co
        v.co = _bl(((x - xm) * sc, 3.09 + y * sc, 4.9605 + z))     # 22.12.2026: было −x (зеркально) и без центровки (+7 см)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    out.append(_o(coll, M, "letters@09693-00630@%s" % GM, bm, "white", STEEL))
    return out


def handrail(coll, M):
    """Поручень 20 (561-54-81763): труба Ø34 П-образно по крыше — две задние стойки (x ±1,03, z 4,38; 22.12.2026: было ±1,10, z 4,42 — за
    кромкой суженной облицовки ±1,108 и на крышке люка 2), две передние (x ±0,40,
    z 4,87), верхний поручень y 3,95 и средний 3,68 ([Г0540]; высота — ОЦЕНКА); лапки стоек — на планках 6 (спереди) и 7 (сзади)."""
    bm = bmesh.new(); r = 0.017; yt, ym = 3.95, 3.68; y0 = YG1 + 0.008 + 0.008
    for y in (yt, ym):
        P = fillet([Vector((1.03, y, 4.38)), Vector((1.03, y, 4.87)), Vector((-1.03, y, 4.87)), Vector((-1.03, y, 4.38))], 0.08, 10, 0.03)
        tube(bm, P, r, r - 0.003, 20)
    for x, z in ((1.03, 4.38), (-1.03, 4.38), (0.40, 4.87), (-0.40, 4.87)):
        tube(bm, [Vector((x, y0, z)) + EY * (yt - y0) * k / 8 for k in range(9)], r, r - 0.003, 20)
        bx(bm, x - 0.04, x + 0.04, y0 - 0.008, y0, z - 0.017, z + 0.017)
    return _o(coll, M, "guard@561-54-81763@%s" % GM, bm, "steel", STEEL)


WELD_NUTS = []                             # (точка на внутренней грани листа, ось внутрь, d) — приварные гайки кожуха


def weld_nut(p, a, d):
    """Приварная гайка под листом кожуха (лист 3,5 мм — резьбы мало; 22.12.2026 проверка резьбы точками): шестигранник
    S = 1,6 d (M10 — 17, M12 — 19), высота 0,8 d, ОЦЕНКА; входит в деталь кожуха, резьба сверлится вместе с листом."""
    WELD_NUTS.append((Vector(p), Vector(a).normalized(), d))


def fasteners(coll, M, G, GR, B27, BAF):
    out = []
    # планки 6 (спереди) и 7 (сзади) на крыше, болты 8 / шайбы 9 (M10×25 ×6); болты 10 / шайбы 11 (M12×30 ×8) — лапки поручня
    pl = {}
    for pn, x0, x1, z0, z1 in (("561-54-87850", -0.55, 0.55, 4.83, 4.895), ("561-54-87860", -1.09, 1.09, 4.362, 4.398)):
        bm = bmesh.new(); bx(bm, x0, x1, YG1, YG1 + 0.008, z0, z1)
        pl[pn] = _o(coll, M, "plate@%s@%s" % (pn, GM), bm, "black", STEEL); out.append(pl[pn])
    for pn, xs, z in (("561-54-87850", (-0.50, 0.0, 0.50), 4.87), ("561-54-87860", (-0.70, 0.0, 0.70), 4.38)):
        for x in xs:
            out += R.bolt(coll, M, GM, "01010-81025", "01643-31032", 0.010, 0.025, Vector((x, YG1 + 0.008, z)), EY, thru=[pl[pn]], into=[G])
            weld_nut((x, YG1 - TG, z), -EY, 0.010)
    for x, z, pn in ((1.03, 4.38, "561-54-87860"), (-1.03, 4.38, "561-54-87860"), (0.40, 4.87, "561-54-87850"), (-0.40, 4.87, "561-54-87850")):
        for dx in (-0.025, 0.025):
            out += R.bolt(coll, M, GM, "01010-81230", "01643-31232", 0.012, 0.030, Vector((x + dx, YG1 + 0.016, z)), EY,
                          thru=[HR, pl[pn]], into=[G])
            weld_nut((x + dx, YG1 - TG, z), -EY, 0.012)
    # крышка 2 над люком, болты 3 / шайбы 4 (M10×20 ×4), колпачки 5
    bm = bmesh.new(); bx(bm, -0.36, 0.42, YG1, YG1 + 0.006, 4.40, 4.63)
    cv = _o(coll, M, "cover@561-54-81150@%s" % GM, bm, "black", STEEL); out.append(cv)
    for x in (-0.34, 0.40):
        for z in (4.415, 4.615):
            p = Vector((x, YG1 + 0.006, z))
            out += R.bolt(coll, M, GM, "01010-81020", "01643-31032", 0.010, 0.020, p, EY, thru=[cv], into=[G])
            weld_nut((x, YG1 - TG, z), -EY, 0.010)
            bm = bmesh.new(); _rev(bm, p + EY * 0.0016, EY, [(0.0001, 0.0), (0.0125, 0.0), (0.0125, 0.012), (0.009, 0.015), (0.0001, 0.015)], 24)
            out.append(_o(coll, M, "cap@09415-02512@%s" % GM, bm, "rubber", 1100.0))
    # болты 17 / шайбы 18 (M12×30 ×3) — полка кожуха к щиткам 1 / 4 и крыше кронштейна 27 радиатора, колпачки 19
    for x in (-0.45, 0.03, 0.45):
        p = Vector((x, YG0 + 0.010, 4.60))
        baf = [b for b in BAF if b.name.startswith("baffle@561-03-81813" if x > 0 else "baffle@561-03-81741")]
        out += R.bolt(coll, M, GM, "01010-81230", "01643-31232", 0.012, 0.030, p, EY, thru=[G] + baf, into=[B27])
        bm = bmesh.new(); _rev(bm, p + EY * 0.0025, EY, [(0.0001, 0.0), (0.016, 0.0), (0.016, 0.014), (0.012, 0.018), (0.0001, 0.018)], 24)
        out.append(_o(coll, M, "cap@09415-03614@%s" % GM, bm, "rubber", 1100.0))
    # лапы на бампере: прокладки 16 (×12), болты 15 / шайбы 14 (M16×40 ×4) в резьбу верхнего листа бампера
    for s in (1, -1):
        for k in range(N_SHIM):
            bm = bmesh.new(); F._prism_xz(bm, [(s * XI, 4.875), (s * XO, 4.875), (s * XO, ZF), (s * XI, ZF)][::s], Y_BUMP + 0.001 * k, Y_BUMP + 0.001 * (k + 1),
                                          [_circ(s * XF, z, 0.0085, 16)[::-1] for z in (4.895, 4.935)])
            out.append(_o(coll, M, "shim@561-54-81142@%s" % GM, bm, "zinc", STEEL))
        for z in (4.895, 4.935):
            out += R.bolt(coll, M, GM, "01010-81640", "01643-31645", 0.016, 0.040, Vector((s * XF, Y_LEG, z)), EY)
    # решётка к ногам кожуха: болты 23 / шайбы 24 (M12×30 ×8) сквозь полки рамы решётки в лицевые полосы ног; колпачки 25 на верхних
    for s in (1, -1):
        for y in (1.55, 2.10, 2.65, 3.08):
            p = Vector((s * (XI + 0.025), y, ZF + 0.006))
            out += R.bolt(coll, M, GM, "01010-81230", "01643-31232", 0.012, 0.030, p, EZ, thru=[GR], into=[G])
            weld_nut((s * (XI + 0.025), y, ZF - TG), -EZ, 0.012)
            if y > 3.0:
                bm = bmesh.new(); _rev(bm, p + EZ * 0.0025, EZ, [(0.0001, 0.0), (0.016, 0.0), (0.016, 0.014), (0.012, 0.018), (0.0001, 0.018)], 24)
                out.append(_o(coll, M, "cap@09415-03614@%s" % GM, bm, "rubber", 1100.0))
    # кнопки шторки 12 (409-03-19130 ×10) с пружинными шайбами 13 — по лицевым полосам ног и лицевому листу коробки ([Г1200])
    pts = [(s * (XO - 0.025), y) for s in (1, -1) for y in (1.50, 1.95, 2.40, 2.85)] + [(-0.70, 3.26), (0.70, 3.26)]
    for x, y in pts:
        p = Vector((x, y, ZF))
        bm = bmesh.new(); FST.ring_washer(bm, p, EZ, 0.0036, 0.0063, 0.0018, conv=_bl)
        out.append(_o(coll, M, "washer@01602-20720@%s" % GM, bm, "zinc", STEEL))
        bm = bmesh.new()
        _rev(bm, p + EZ * 0.0018, EZ, [(0.0001, 0.0), (0.0035, 0.0), (0.0035, 0.008), (0.010, 0.008), (0.011, 0.011), (0.011, 0.016), (0.0001, 0.018)], 24)
        bx(bm, x - 0.011, x + 0.011, y - 0.002, y + 0.002, ZF + 0.0018 + 0.016, ZF + 0.0018 + 0.024)
        FST.stud(bm, p - EZ * 0.010, EZ, 0.007, 0.0118, conv=_bl)
        out.append(_o(coll, M, "snap@409-03-19130@%s" % GM, bm, "zinc", STEEL))
        R.hole(G, p + EZ * 0.002, -EZ, 0.0029, 0.012)
    return out


HR = None


def build_grille(coll, M, radiator_objs):
    global HR
    R.HOLES.clear()
    B27 = [o for o in radiator_objs if o.name.startswith("bracket@561-03-81622")][0]
    BAF = [o for o in radiator_objs if o.name.startswith(("baffle@561-03-81813", "baffle@561-03-81741"))]
    G = guard(coll, M); GR = grille(coll, M)
    objs = [G, GR] + logo(coll, M)
    HR = handrail(coll, M); objs.append(HR)
    WELD_NUTS.clear()
    objs += fasteners(coll, M, G, GR, B27, BAF)
    bm = bmesh.new(); bm.from_mesh(G.data)                                  # приварные гайки — в деталь кожуха, до сверловки
    for p, a, d in WELD_NUTS:
        u = a.orthogonal().normalized(); w = a.cross(u); rc = 1.6 * d / math.sqrt(3.0)
        r0 = [bm.verts.new(_bl(p + (u * math.cos(k * math.pi / 3) + w * math.sin(k * math.pi / 3)) * rc)) for k in range(6)]
        r1 = [bm.verts.new(_bl(p + a * 0.8 * d + (u * math.cos(k * math.pi / 3) + w * math.sin(k * math.pi / 3)) * rc)) for k in range(6)]
        bm.faces.new(r0[::-1]); bm.faces.new(r1)
        for k in range(6):
            bm.faces.new((r0[k], r0[(k + 1) % 6], r1[(k + 1) % 6], r1[k]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(G.data); bm.free()
    for poly in G.data.polygons:
        poly.use_smooth = True
    G["mass"] = float(F._volume_of(G) * STEEL)
    R.drill_all(objs + [B27] + BAF)
    print("GRILLE %d деталей, %.0f кг" % (len(objs), sum(o.get("mass", 0.0) for o in objs)))
    return objs
