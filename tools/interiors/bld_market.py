"""Супермаркет «Шаңырақ маркет»: оболочка 20 × 14 м (витраж, раздвижной вход, козырёк, вывеска, рампа разгрузки) → market.glb и market_doors.glb.
BLD_OUT=<папка моделей> python3 bld_market.py -- <папка превью>.  Створки: dleaf_0, dleaf_1 — раздвижные (scripts/world/slide_door.gd), остальные — распашные."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import buildings, blib, mlib, bpy
from blib import *
from mathutils import Matrix
F = 0.36; PI = math.pi; INTER = "/usr/share/fonts/opentype/inter/Inter-%s.otf"
VF = (-9.5, 3.7, F + 0.12, 3.10); DF = (4.4, 6.4, F, F + 2.30); TF = (4.4, 6.4, F + 2.42, 3.10); DB = (5.2, 6.8, F, F + 2.15); DI = (8.45, 9.35, F, F + 2.06); PZ = 3.66
def TI(C, name, txt, size, pos, ry, m, depth=.02, maxw=None, face="ExtraBold", left=False):
    """Объёмная надпись шрифтом Inter (есть казахские буквы)."""
    p = INTER % face; f = next((q for q in bpy.data.fonts if q.filepath == p), None) or bpy.data.fonts.load(p); cu = bpy.data.curves.new(name, 'FONT'); cu.body = txt; cu.font = f; cu.size = size; cu.extrude = depth / 2; cu.resolution_u = 3; cu.align_x = 'LEFT' if left else 'CENTER'
    ob = bpy.data.objects.new(name, cu); C.objects.link(ob); bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.convert(target='MESH'); ob = bpy.context.view_layer.objects.active; xs = [v.co.x for v in ob.data.vertices]; ys = [v.co.y for v in ob.data.vertices]; k = min(1.0, maxw / (max(xs) - min(xs))) if maxw else 1.0
    ob.data.transform(Matrix.Diagonal((k, k, 1, 1)) @ Matrix.Translation((-(min(xs) if left else (max(xs) + min(xs)) / 2), -(max(ys) + min(ys)) / 2, 0))); ob.data.transform(Matrix.Translation(B(*pos)) @ mlib._rot_matrix((0, ry, 0)) @ Matrix.Rotation(PI / 2, 4, 'X')); ob.matrix_world = Matrix.Identity(4); ob.data.materials.append(m); ob.select_set(False); return ob
def leafcoll(h):
    lc = collection("doorleaf_%d" % len(blib.DOORS)); g = Geo(lc); blib.DOORS.append({"geo": g, "coll": lc, "hinge": h}); return g, lc
def from_room(C, R, name, MP):
    """Деталь из rlib (тележки) → сетка здания."""
    import numpy as np
    for it in R.done().items:
        for mi in np.unique(it["M"]):
            f = it["F"][it["M"] == mi].astype(int); ix, inv = np.unique(f, return_inverse=True); P = it["P"][ix]; me = bpy.data.meshes.new(name); me.from_pydata([tuple(B(*p)) for p in P], [], inv.reshape(-1, 3).tolist()); me.materials.append(MP[R.mats[int(mi)]]); ob = bpy.data.objects.new(name + "_%d" % mi, me); C.objects.link(ob); me.shade_smooth()
def market(G, C):
    P = MT; AL = P["alu_dark"]; letw = mat("mk_letter", (0.93, 0.93, 0.90), 0.35, emission=(1.0, 0.97, 0.9)); leta = mat("mk_letter_amber", (0.95, 0.60, 0.10), 0.35, emission=(1.0, 0.62, 0.12)); vin = mat("mk_vinyl", (0.90, 0.91, 0.90), 0.6); grn = mat("mk_green", (0.022, 0.085, 0.038), 0.42); warm = mat("mk_batten", (0.36, 0.19, 0.085), 0.55); dl = mat("mk_downlight", (0.95, 0.95, 0.9), 0.3, emission=(1.0, 0.93, 0.8)); cass = mat("mk_cassette", (0.060, 0.064, 0.070), 0.42, 0.25)
    G.e("ground_slab", P["concrete"], -9.96, 9.96, 0, 0.325, -6.96, 6.96); G.e("wall_plinth", P["concrete"], -10.03, 4.4, 0, F, -7.03, -6.8, .006); G.e("wall_plinth", P["concrete"], 6.4, 10.03, 0, F, -7.03, -6.8, .006); G.e("wall_plinth", P["concrete"], 4.4, 6.4, 0, F - .012, -7.0, -6.8)
    G.e("wall_plinth", P["concrete"], -10.03, -9.8, 0, F, -6.8, 7.03, .006); G.e("wall_plinth", P["concrete"], 9.8, 10.03, 0, F, -6.8, 7.03, .006); G.e("wall_plinth", P["concrete"], -9.8, 5.2, 0, F, 6.8, 7.03, .006); G.e("wall_plinth", P["concrete"], 6.8, 9.8, 0, F, 6.8, 7.03, .006)
    ops = [VF, (DF[0], DF[1], DF[2], TF[3])]
    G.wall("wall_front", P["panel_grey"], 'x', -7, -1, 0.15, -10, 10, F, 4.1, ops); G.wall("wall_back", P["panel"], 'x', 7, 1, 0.15, -10, 10, F, 4.1, [DB])
    for sx in (-1, 1): G.wall("wall_end", P["panel"], 'z', sx * 10, sx, 0.15, -6.85, 6.85, F, 4.1)
    for sx in (-1, 1):
        for z in (-7, 7): G.e("wall_corner", AL, sx * 9.93, sx * 10.022, F, 4.1, z * .991, z * 1.0032, .004)
    # витраж: тонкие стойки, стеклопакеты
    n0, n1 = -6.95, -6.885; w = .042; u0, u1, v0, v1 = VF; G.e("vit_frame", AL, u0, u1, v0, v0 + w, n0, n1, .003); G.e("vit_frame", AL, u0, u1, v1 - w, v1, n0, n1, .003)
    for i in range(7): u = u0 + (u1 - u0) * i / 6; a, b = (u, u + w) if i == 0 else (u - w, u) if i == 6 else (u - w / 2, u + w / 2); G.e("vit_frame", AL, a, b, v0 + w, v1 - w, n0, n1, .003); G.e("vit_cap", AL, a + .004, b - .004, v0 + .01, v1 - .01, -6.965, -6.95, .002)
    G.e("vit_glass", P["glass"], u0 + w, u1 - w, v0 + w, v1 - w, -6.922, -6.912); G.e("vit_sill", AL, u0 - .02, u1 + .02, v0 - .03, v0, -7.045, -6.95, .003)
    # вход: портал, короб привода, фрамуга
    a, b = DF[0], DF[1]
    for q in ((a - .002, a + .045), (b - .045, b + .002)): G.e("ent_frame", AL, q[0], q[1], F, TF[3], -6.99, -6.87, .003)
    G.e("ent_frame", AL, a + .045, b - .045, TF[3] - .045, TF[3], -6.99, -6.87, .003); G.e("ent_frame", AL, a + .045, b - .045, DF[3], TF[2], -6.99, -6.87, .003); G.e("ent_glass", P["glass"], a + .045, b - .045, TF[2], TF[3] - .045, -6.93, -6.92); G.e("ent_drive", AL, a - 1.0, b + 1.0, DF[3] - .03, DF[3] + .16, -7.155, -7.001, .008); G.box("ent_sensor", P["black"], (.20, .05, .05), ((a + b) / 2, DF[3] + .02, -7.175), (.3, 0, 0), .008); G.e("ent_track", P["stainless"], a - .98, b + .98, F - .012, F + .001, -7.10, -7.035)
    G.e("ent_threshold", P["stainless"], a, b, F - .014, F + .002, -7.035, -6.80)
    for i, s in enumerate((-1, 1)):
        lx0, lx1 = ((a + b) / 2 - 1.045, (a + b) / 2 - .003) if s < 0 else ((a + b) / 2 + .003, (a + b) / 2 + 1.045); g, lc = leafcoll(((lx0 + lx1) / 2, F, -7.067)); y0, y1 = F + .012, DF[3] - .035; z0, z1 = -7.085, -7.05
        for q in ((lx0, lx0 + .04, y0, y1), (lx1 - .04, lx1, y0, y1), (lx0 + .04, lx1 - .04, y0, y0 + .085), (lx0 + .04, lx1 - .04, y1 - .05, y1)): g.e("sl_leaf", AL, *q, z0, z1, .003)
        g.e("sl_glass", P["glass"], lx0 + .04, lx1 - .04, y0 + .085, y1 - .05, -7.072, -7.063); cx = (lx0 + lx1) / 2
        for k in range(11): g.e("sl_marks", vin, cx - .43 + k * .083, cx - .43 + k * .083 + .045, F + 1.02, F + 1.065, -7.0735, -7.0721)
        if s < 0:                   # справа для входящего снаружи — лист с часами работы
            g.e("sl_hours", vin, cx - .24, cx + .24, F + 1.30, F + 1.306, -7.0735, -7.0721)
            for t, y, h, fc in (("Жұмыс уақыты", 1.88, .058, "Bold"), ("Часы работы", 1.80, .050, "Medium"), ("07:00 – 23:00", 1.665, .105, "ExtraBold"), ("күн сайын · ежедневно", 1.55, .038, "Medium"), ("перерыв 14:00 – 14:30", 1.49, .038, "Medium"), ("Шаңырақ маркет", 1.375, .044, "Bold")): TI(lc, "sl_text", t, h, (cx, F + y, -7.0728), PI, vin, .0012, .62, face=fc)
        else: TI(lc, "sl_text", "Қош келдіңіз!", .075, (cx, F + 1.66, -7.0728), PI, vin, .0012, .70); TI(lc, "sl_text", "Добро пожаловать", .052, (cx, F + 1.56, -7.0728), PI, vin, .0012, .70, face="Medium"); TI(lc, "sl_text", "двери открываются автоматически", .028, (cx, F + 1.44, -7.0728), PI, vin, .0012, .70, face="Medium")
    # простенок справа от входа: деревянные рейки на тёмных кассетах
    G.e("pier_back", cass, 6.47, 9.93, F, 3.22, -7.012, -7.0)
    for i in range(29): x = 7.55 + i * .082; G.e("pier_batten", warm, x - .024, x + .024, F + .03, 3.20, -7.052, -7.012, .003)
    # фриз и вывеска
    G.e("fascia", cass, -10.02, 10.02, 3.40, 4.42, -7.13, -7.0, .004); [G.e("fascia_seam", P["black"], x - .004, x + .004, 3.405, 4.415, -7.1312, -7.129) for x in [-10 + 1.25 * i for i in range(1, 16)]]
    ext = lambda ob: (min(v.co.x for v in ob.data.vertices), max(v.co.x for v in ob.data.vertices)); s1 = ext(TI(C, "sign_main", "ШАҢЫРАҚ", .92, (3.02, 3.885, -7.19), PI, letw, .07, left=True)); s2 = ext(TI(C, "sign_main2", "маркет", .74, (s1[0] - .30, 3.875, -7.19), PI, leta, .06, face="Bold", left=True)); print("ВЫВЕСКА", s1, s2)
    [G.e("sign_rail", P["black"], q[0] + .05, q[1] - .05, y - .012, y + .012, -7.152, -7.131) for q in (s1, s2) for y in (3.74, 3.98)]
    cx, cy = 3.62, 3.91             # знак: круг-шаңырақ с перекрестьем
    for k in range(40): t0, t1 = k * PI / 20, (k + 1) * PI / 20; G.beam("sign_ring", leta, (cx + .34 * math.cos(t0), cy + .34 * math.sin(t0), -7.18), (cx + .34 * math.cos(t1), cy + .34 * math.sin(t1), -7.18), .055, .055)
    for d in (-1, 1):
        for o in (-.085, 0, .085):
            L_ = math.sqrt(.325 ** 2 - o * o); q = PI / 4 * d; c, s = math.cos(q), math.sin(q); pts = [(cx + c * u - s * (o + .05 * (1 - (u / L_) ** 2) * (1 if o >= 0 else -1) * (o != 0)), cy + s * u + c * (o + .05 * (1 - (u / L_) ** 2) * (1 if o >= 0 else -1) * (o != 0)), -7.18) for u in [L_ * (-1 + j / 4) for j in range(9)]]; [G.beam("sign_ring", leta, p, r, .03, .022) for p, r in zip(pts[:-1], pts[1:])]
    # козырёк с подсветкой, стойки
    G.e("canopy", AL, -10.02, 10.02, 3.225, 3.385, -8.32, -7.0, .008); G.e("canopy_soffit", warm, -9.94, 9.94, 3.213, 3.225, -8.25, -7.02); [G.e("canopy_groove", P["black"], -9.94, 9.94, 3.2125, 3.2135, -8.25 + i * .123, -8.246 + i * .123) for i in range(1, 10)]
    for x in (-8.6, -6.2, -3.8, -1.4, 1.0, 3.3, 5.4, 8.2): G.cyl("canopy_ring", P["stainless"], (x, 3.213, -7.65), (x, 3.207, -7.65), .075, 20); G.cyl("canopy_lamp", dl, (x, 3.2085, -7.65), (x, 3.2055, -7.65), .058, 20)
    for x in (-9.75, 7.25, 9.75): G.e("canopy_post", AL, x - .045, x + .045, .20, 3.225, -8.24, -8.15, .006); G.e("canopy_post", P["stainless"], x - .09, x + .09, .245, .262, -8.285, -8.105, .003)
    # крыльцо с пологими скатами
    G.e("porch_slab", P["int_granite"], 3.35, 7.45, 0, F - .013, -8.95, -7.03, .006); G.prism("porch_ramp", P["int_granite"], [(3.35, .0, -8.95), (3.35, F - .013, -8.95), (3.35, .245, -9.75), (3.35, .0, -9.75)], [(7.45, .0, -8.95), (7.45, F - .013, -8.95), (7.45, .245, -9.75), (7.45, .0, -9.75)])
    G.prism("porch_ramp", P["int_granite"], [(3.35, 0, -8.95), (3.35, F - .013, -8.95), (2.65, .245, -8.95), (2.65, 0, -8.95)], [(3.35, 0, -7.03), (3.35, F - .013, -7.03), (2.65, .245, -7.03), (2.65, 0, -7.03)])
    G.e("porch_strip", P["yellow"], 3.45, 7.35, F - .0128, F - .0110, -8.90, -8.84)
    # кровля, парапет, оборудование
    G.e("roof_slab", P["roof_grey"], -9.98, 9.98, 4.1, 4.16, -6.98, 6.98)
    for sx in (-1, 1): G.e("parapet", P["panel"], sx * 9.86, sx * 10.0, 4.1, 4.38, -6.99, 7.0); G.e("parapet_cap", AL, sx * 9.84, sx * 10.03, 4.38, 4.42, -7.0, 7.03, .004)
    G.e("parapet", P["panel"], -9.86, 9.86, 4.1, 4.38, 6.86, 7.0); G.e("parapet_cap", AL, -9.84, 9.84, 4.38, 4.42, 6.84, 7.03, .004); G.e("parapet_cap", AL, -10.03, 10.03, 4.42, 4.45, -7.15, -6.92, .004)
    for x in (-6.5, -3.2):
        G.box("roof_unit", P["white"], (1.7, .95, .9), (x, 4.72, 3.2), (0, 0, 0), .015); [G.cyl("roof_unit_fan", P["black"], (x + q, 5.197, 3.2), (x + q, 5.205, 3.2), .34, 24) for q in (-.42, .42)]; [G.beam("roof_unit_fan", P["galv"], (x + q - .34 * math.cos(t), 5.21, 3.2 - .34 * math.sin(t)), (x + q + .34 * math.cos(t), 5.21, 3.2 + .34 * math.sin(t)), .008, .006) for q in (-.42, .42) for t in [k * PI / 6 for k in range(6)]]; [G.e("roof_unit_feet", P["steel"], x + q - .04, x + q + .04, 4.16, 4.25, 2.7, 3.7) for q in (-.7, .7)]; [G.e("roof_unit_grille", P["black"], x - .75, x + .75, 4.36 + k * .09, 4.41 + k * .09, 2.747, 2.751) for k in range(8)]
    G.cyl("roof_vent", P["galv"], (5.5, 4.16, 4.9), (5.5, 4.95, 4.9), .13, 18); G.cyl("roof_vent", P["galv"], (5.5, 5.0, 4.9), (5.5, 5.12, 4.9), .22, 18, .03)
    # задний фасад: дверь, навес, рампа, кондиционеры, водостоки
    door(G, 'x', 7, 1, *DB, P["door"], leaves=2, name="back_door", fm=AL); G.e("back_canopy", AL, 4.8, 7.2, 2.86, 2.95, 7.0, 8.05, .006); [G.beam("back_canopy", P["steel"], (x, 2.95, 7.95), (x, 3.5, 7.02), .025, .025) for x in (4.95, 7.05)]; sign(G, C, "РАЗГРУЗКА", (4.25, 2.05, 7.0), .72, .24, 0, P["white"], P["black"], .10, name="sign_back", depth=.006); G.box("back_lamp", dl, (.34, .05, .10), (6.0, 2.835, 7.25), (0, 0, 0), .008)
    G.e("dock_slab", P["concrete"], 4.6, 7.4, 0, F - .013, 7.03, 8.35, .008); G.prism("dock_ramp", P["concrete"], [(4.6, 0, 8.35), (4.6, F - .013, 8.35), (4.6, .03, 10.1), (4.6, 0, 10.1)], [(7.4, 0, 8.35), (7.4, F - .013, 8.35), (7.4, .03, 10.1), (7.4, 0, 10.1)]); railing(G, [(4.64, F - .013, 7.15), (4.64, F - .013, 8.3), (4.64, .06, 10.0)], .95, P["yellow"], name="dock_rail", post=1.0, r=.021); [G.e("dock_bumper", P["rubber"], x - .06, x + .06, F + .05, F + .55, 7.0, 7.07, .01) for x in (5.02, 6.98)]
    for x in (-7.4, -4.6, 1.2): ac_unit(G, (x, 2.55, 7.0), 0)
    for x in (-9.6, 9.6): downpipe(G, 'x', 7, 1, x, 4.05); G.box("hopper", P["galv"], (.24, .22, .2), (x, 4.08, 7.11), (0, 0, 0), .006)
    G.e("equip_meter", P["white"], -2.6, -2.1, 1.35, 2.05, 7.0, 7.16, .01); G.cyl("equip_meter", P["galv"], (-2.35, .25, 7.05), (-2.35, 1.35, 7.05), .025, 10); G.e("equip_box", P["white"], 9.999, 10.10, 1.4, 1.9, 2.0, 2.4, .008); G.cyl("equip_box", P["galv"], (10.04, .25, 2.2), (10.04, 1.4, 2.2), .02, 8)
    for x, z, r in ((-9.7, -7.13, PI), (9.7, 7.0, 0), (-10.0, 6.4, -PI / 2)): f = frame_at((x, 3.55 if z > -7.1 else 3.55, z), r); G.box("cam", P["white"], (.05, .05, .10), f(0, 0, .05), (0, r, 0), .006); G.cyl("cam", P["white"], f(0, -.03, .08), f(0, -.075, .27), .034, 14); G.cyl("cam", P["black"], f(0, -.075, .27), f(0, -.077, .275), .028, 14)
    # у входа: урна, скамья, стоянка тележек, надписи на витраже
    urn(G, (2.25, .25, -7.45), h=.62); bench(G, (-7.2, .25, -7.62), PI, 1.9); urn(G, (-5.9, .25, -7.55), h=.62)
    for x, t in ((-8.4, "сүт · молоко"), (-6.2, "нан · хлеб"), (-4.0, "ет · мясо"), (-1.8, "жеміс · фрукты"), (.4, "сусын · напитки"), (2.6, "үй · для дома")): TI(C, "vinyl", t, .13, (x, .86, -6.9225), PI, vin, .0012, 1.7, face="Bold"); G.e("vinyl_line", vin, x - .9, x + .9, .735, .742, -6.9232, -6.9221)
    import rlib, rm_market_kit as Q
    R = rlib.Room(); Q.L.FL = .25; Q.F = .25; Q.L.SG = {"basket": (0, 0, 1, 1, .16, .07)}; Q.L.SM = "signmk"; R.item("тележки"); [Q.cart(R, 8.05 + i * .235, -7.48, 0, i == 3) for i in range(4)]; Q.F = F
    from_room(C, R, "carts", dict(chrome=P["stainless"], steel=P["stainless"], galv=P["galv"], plastic_green=grn, plastic_grey=P["black"], signmk=grn))
    for z in (-7.15, -7.85): G.cyl("cart_rail", P["stainless"], (7.55, .62, z), (9.6, .62, z), .021, 14); [G.cyl("cart_rail", P["stainless"], (x, .22, z), (x, .62, z), .021, 14) for x in (7.57, 9.58)]
    G.cyl("cart_rail", P["stainless"], (9.6, .62, -7.85), (9.6, .62, -7.15), .021, 14)
    # внутренняя дверь подсобки
    g, lc = leafcoll((DI[1] - .083, F, PZ)); a, b = DI[0] + .035, DI[1] - .036; g.e("in_leaf", P["white"], a, b, F + .008, DI[3] - .034, PZ - .021, PZ + .021, .003)
    for sg in (-1, 1): g.cyl("in_ring", P["stainless"], ((a + b) / 2, F + 1.55, PZ + sg * .021), ((a + b) / 2, F + 1.55, PZ + sg * .027), .165, 28); g.cyl("in_port", P["black"], ((a + b) / 2, F + 1.55, PZ + sg * .0265), ((a + b) / 2, F + 1.55, PZ + sg * .0285), .14, 28); g.e("in_kick", P["stainless"], a + .02, b - .02, F + .03, F + .28, *sorted((PZ + sg * .021, PZ + sg * .0225))); g.e("in_push", P["stainless"], a + .03, a + .12, F + .95, F + 1.25, *sorted((PZ + sg * .021, PZ + sg * .0225))); g.cyl("in_handle", P["stainless"], (a + .075, F + 1.0, PZ + sg * .021), (a + .075, F + 1.0, PZ + sg * .062), .010, 12); g.cyl("in_handle", P["stainless"], (a + .068, F + 1.0, PZ + sg * .060), (a + .19, F + 1.0, PZ + sg * .060), .010, 12)
    return {}
buildings.REG["market"] = ("bld_market", "market", [("", (0, 2.0, -5), (12, 4.6, -22)), ("_back", (0, 2, 5), (12, 6, 22))])
if __name__ == "__main__": buildings.run("market")
