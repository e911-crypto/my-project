"""Фильтр охлаждающей жидкости (Corrosion Resistor) A5210-004001, рис. 120. Оси двигателя, мм: x назад, y вверх, z к левому борту.

Исполнение: рис. 120, а не 121 — на фото двигателя заказчика и на рис. 28 стоит переходник 6219-61-8730, у которого под этот фильтр сделан блок портов;
головка 6219-63-7200 рис. 121 ставится на водяной насос другого исполнения. Источники: рис. 120 (k 0,92 пкс/мм по блоку портов, изометрия +x → (+.866; −.5),
+z → (+.866; +.5)), фото komatsu.com 600-411-1610 и 600-411-5110. Что куда вкручено:
  · головка 1 — болтом 14 (М10 × 80) сквозь блок портов в картер шестерён и болтом 13 (М10 × 35) в блок портов; между ними два кольца 10;
  · трубка 19 — от левого торца корпуса термостатов 6219-11-6110 вокруг передней крышки к переднему порту блока; скобы 22 — под болтом 25 (М12 × 150) на приливе
    крышки и болтом 23 на кронштейне 426-06-11570;
  · шланг 15 — от заднего порта блока к штуцеру 16 в левой стенке блока цилиндров.
ОЦЕНКА: внутренние каналы головки, длина патрона (150 по рисунку, шов Ø93), место штуцера 16 (по рисунку x ≈ −500…−600, y ≈ 210…260), внутренности патрона."""
import math

import bmesh
import bpy
import numpy as np

import hd785_decals
import hd785_eng_lib as L
import hd785_frame as HF
import hd785_sdf as SD
from hd785_eng_breather import clip, clip_c, fit, plate
from hd785_eng_lib import K, V, nrm, mv, dv, cut, rpoly

FIG = "A5210-004001"
X_, Y_, Z_ = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
FST = L.FST
EYE = V(-651.3, 209.3, 525.3)                                             # ось болта 14 на лице блока портов (hd785_engine_plate.build_adapter)
YL, YP = -88.4, (-34.5, -60.3)                                            # болт 13; порты под кольца 10 — от EYE
DX, DZ, YR, YG = 57.0, 38.0, -80.0, -48.0                                 # патроны: ±вдоль двигателя, вынос, плоскость прокладок, ось галереи
ZV = 85.0                                                                 # торец бобышки вентиля
RC, LC = 46.0, 150.0                                                      # патрон: радиус корпуса, длина
XF, XR = -673.9, -624.3                                                   # передняя и задняя грани блока портов
P1, P2 = V(XF + 0.8, 171.6, 503.3), V(XR - 0.8, 149.0, 503.3)             # порты М14: трубка 19, шланг 15 (цековка 0,8)
TH = V(-700.0, 355.0, 161.5)                                              # торец корпуса термостатов
CL1, CL2 = V(-760.2, 389.2, 266.0), V(-731.0, 246.0, 496.3)               # опоры скоб 22: прилив крышки, кронштейн 426-06-11570
FT = V(-566.0, 194.0, 290.0)                                              # торец бобышки блока под штуцер 16: сплошная перемычка под распредвалом (стенка z 289…302, металла ≥ 125 мм); было y 262 — в тоннеле распредвала


def blue(M):
    """Синяя глянцевая краска патрона (фото 600-411-5110)."""
    if "eng_blue" not in M:
        m = bpy.data.materials.new("eng_blue"); m.use_nodes = True; q = m.node_tree.nodes["Principled BSDF"].inputs
        q["Base Color"].default_value = (0.030, 0.105, 0.300, 1.0); q["Roughness"].default_value = 0.28; M["eng_blue"] = m
    return "eng_blue"


def head(k):
    """Литая головка 600-411-1610 поз. 1: плита с ушком, галерея, бобышка вентиля, две чаши под патроны; каналы — вычитанием."""
    def fn(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        w = 14.0 + 9.0 * np.clip(-y / 45.0, 0.0, 1.0); d2 = np.where(y > 0, np.hypot(x, y) - 14.0, np.maximum(np.abs(x) - w, -76.0 - y))
        d = np.maximum(d2 + 2.0, np.abs(z - 13.0) - 11.0); d = np.minimum(np.maximum(d, 0.0) + np.minimum(d, 0.0), 1e9) - 2.0                  # плита 26 мм, кромки R 2
        d = SD.smin(d, SD.cyl(P, (0, YL, 0), 2, 12.0, 0.0, 12.0, 2.0), 4.0); d = SD.smin(d, SD.box(P, (0, -78.0, 6.0), (11.5, 10.0, 6.0), 2.0), 3.0)     # нижняя лапа
        d = SD.smin(d, SD.box(P, (0, YG, DZ - 2.0), (70.0, 15.0, 15.0), 9.0), 5.0)                                                          # галерея
        d = SD.smin(d, SD.cyl(P, (0, YG, 0), 2, 21.0, 10.0, ZV, 2.0), 6.0); d = SD.smin(d, SD.box(P, (0, -28.0, 30.0), (13.0, 14.0, 13.0), 2.5), 4.0)     # бобышка вентиля, верхний порт
        for s in (-1, 1):
            r = np.hypot(x - s * DX, z - DZ); t = np.clip((y + 66.0) / 26.0, 0.0, 1.0); R = 37.5 - 15.5 * t ** 1.6                                  # чаша: пояс Ø75 и купол к галерее
            d = SD.smin(d, np.maximum((r - R) * 0.86, np.maximum(YR - y, y + 41.0)), 6.0)
        d = np.maximum(d, YR - y - 1e3 * (np.abs(x) < 14.0)); d = np.maximum(d, -z)
        d = np.maximum(d, -SD.cyl(P, (0, 0, 0), 2, 11.0, 14.0, 60.0, 1.5))                                                                  # карман под головку болта 14: посадка 14 мм
        d = np.maximum(d, -SD.cyl(P, (0, YL, 0), 2, 10.6, 12.0, 70.0, 1.5))                                                                 # место головки болта 13 под галереей
        H = [((0, 0, -1), Z_, 5.5, 40.0), ((0, YL, -1), Z_, 5.5, 30.0), ((-75.0, YG, DZ), X_, 5.0, 150.0), ((0, YG, ZV + 1), -Z_, 8.1, ZV - 49.0), ((0, YG, ZV + 1), -Z_, 5.0, ZV - DZ + 1.0),
             ((0, YG, ZV + 1), -Z_, 11.9, 12.0), ((0, YP[0], -1), Z_, 3.4, 59.0), ((0, YP[0], 56.0), -Y_, 3.0, 12.0), ((0, -12.0, 30.0), -Y_, 4.6, 23.0), ((0, YP[1], -1), Z_, 3.4, 41.0),
             ((-46.0, -64.0, DZ), X_, 3.4, 92.0)] + [((s * DX, YR - 1.0, DZ), Y_, r, h) for s in (-1, 1) for r, h in ((4.2, 34.0), (7.95, 11.0))]
        d = L.fsub(P, d, [(V(p), a, r, h) for p, a, r, h in H])
        for s in (-1, 1):                                                                                                                   # кольцевая полость чаши вокруг штуцера
            r = np.hypot(x - s * DX, z - DZ); d = np.maximum(d, -(np.maximum(np.abs(r - 20.5) - 7.0, np.maximum(YR - 3.0 - y, y + 62.0)) - 2.5))
        for p in YP:                                                                                                                        # канавки колец 10
            r = np.hypot(x, y - p); d = np.maximum(d, -np.maximum(np.abs(r - 6.4) - 1.25, z - 1.4))
        return d
    k.ob("coolant_filter_head", "600-411-1610", L.sdf((-98, -104, -4), (98, 18, ZV + 4), 1.5, fn, EYE), "ext_yellow", L.CI)
    for p in YP:
        k.oring("600-411-1670", EYE + V(0, p, 0.72), Z_, 6.4, 0.72)
    for p, a in ((V(-70.0, YG, DZ), -X_), (V(70.0, YG, DZ), X_), (V(0, -14.0, 30.0), Y_)):                                                    # пробки R1/8
        q = EYE + p; bm = bmesh.new(); L.rev(bm, q, a, [(0, -8.5), (4.45, -8.5), (4.55, -1.0), (4.55, 0.6), (4.2, 1.0), (2.9, 1.0), (2.9, -4.0), (0, -4.0)], 30, False); k.ob("taper_plug", "07043-00108", bm, "zinc")
    for s in (-1, 1):                                                                                                                       # резьбовой штуцер патрона 11/16-16, канал Ø8
        c = EYE + V(s * DX, YR, DZ); bm = bmesh.new(); FST.stud(bm, mv(c - Y_ * 17.5), dv(Y_), 0.01746, 0.027, conv=HF._bl)                   # ввёрнут в сердцевину чаши на 9,5 мм
        cut(bm, [(c - Y_ * 25.0, Y_, 4.0, 60.0)], 20); k.ob("filter_nipple", "(штуцер 11/16-16, в сборе 600-411-1610)", bm, "steel")


def valve(k):
    """Запорный вентиль: шток 9 с кольцами 2, 3, втулка 4, маховичок 5, табличка 6, шайба 8, гайка 7."""
    c = EYE + V(0, YG, 0); f = lambda z: c + Z_ * z
    bm = bmesh.new(); prof = [(0, 40.0), (3.4, 40.0), (3.4, 46.8), (6.6, 52.4), (7.9, 52.8), (7.9, 56.5), (5.95, 56.6), (5.95, 59.3), (7.9, 59.4), (7.9, 64.0), (5.6, 64.1), (5.6, 67.1), (7.9, 67.2), (7.9, 72.0), (5.4, 73.0), (5.4, 88.0),
                              (4.0, 88.6), (4.0, 105.0), (0, 105.0)]
    L.rev(bm, c, Z_, prof, 40, False); FST.stud(bm, mv(f(104.6)), dv(Z_), 0.008, 0.015, conv=HF._bl); k.ob("valve_stem", "600-411-1231", bm, "steel")
    k.oring("07000-01006", f(57.95), Z_, 6.95, 0.98); k.oring("07000-02014", f(65.6), Z_, 6.75, 1.2)
    bm = bmesh.new(); L.rev(bm, c, Z_, [(5.55, 74.5), (10.8, 74.5), (11.8, 75.5), (11.8, 85.02), (5.55, 85.02)], 36); plate(bm, f(85.0), X_, Y_, Z_, rpoly([(-13, -15), (13, -15), (13, 15), (-13, 15)], 5.0, 6), 6.0, [(0, 0, 5.55)]); k.ob("valve_retainer", "600-411-1250", bm, "zinc")
    pts = []
    for j in range(96):                                                                                                                     # маховичок Ø48 с восемью выемками
        q = 2 * math.pi * j / 96; r = 24.0 - 2.6 * max(0.0, -math.cos(8 * q)) ** 0.7; pts.append((r * math.cos(q), r * math.sin(q)))
    bm = bmesh.new(); plate(bm, f(92.0), X_, Y_, Z_, pts, 10.0, [(0, 0, 4.1)] + [(14.5 * math.cos(2 * math.pi * j / 6), 14.5 * math.sin(2 * math.pi * j / 6), 2.6) for j in range(6)], r=1.6); k.ob("valve_knob", "600-411-1240", bm, "zinc")
    bm = bmesh.new(); L.rev(bm, f(102.02), Z_, [(4.2, 0), (11.5, 0), (11.5, 0.8), (4.2, 0.8)], 36); k.ob("valve_label", "600-411-1260", bm, "ext_label", L.AL)
    bm = bmesh.new()
    for s_, d_ in (("OPEN", 1.0), ("SHUT", -1.0)): hd785_decals.text(bm, s_, None, None, None, None, 2.6, align="CENTER", fn=hd785_decals.on_ring(f(102.82), Z_, Y_, 8.0 if d_ > 0 else 10.6, d_))
    k.ob("valve_label_text", "600-411-1260 (печать)", bm, "ext_label_black", L.PL)                         # слова — ОЦЕНКА
    a = np.linspace(0.10, 2 * math.pi - 0.10, 40); bm = bmesh.new(); plate(bm, f(102.84), X_, Y_, Z_, [(6.9 * math.cos(q), 6.9 * math.sin(q)) for q in a] + [(4.2 * math.cos(q), 4.2 * math.sin(q)) for q in a[::-1]], 2.0, r=0.2); k.ob("valve_spring_washer", "600-411-1290", bm, "zinc")
    bm = bmesh.new(); FST.nut(bm, mv(f(104.86)), dv(Z_), 0.008, 0.0065, conv=HF._bl); k.ob("valve_nut", "600-411-1280", bm, "zinc")


def text_on(bm, s, c, R, y, h, phi):
    """Печать строкой на цилиндре радиуса R (ось y через c): h — высота букв, phi — угол середины от +z к +x."""
    cu = bpy.data.curves.new("t", "FONT"); cu.body = s; cu.size = h / 0.72; cu.align_x = "CENTER"; cu.resolution_u = 3; cu.extrude = 0.04; o = bpy.data.objects.new("t", cu); bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1e-5)
    for v in b.verts:
        q = phi + v.co.x / R; r = R + 0.05 + v.co.z; v.co = HF._bl(mv(V(c[0] + r * math.sin(q), y + v.co.y * 1.0, c[2] + r * math.cos(q))))
    m2 = bpy.data.meshes.new("t2"); b.to_mesh(m2); bm.from_mesh(m2); b.free(); bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(m2); bpy.data.meshes.remove(me); bpy.data.curves.remove(cu)


def cartridge(k, s, M):
    """Патрон 600-411-5110: завальцованный корпус, крышка с резьбой и 8 окнами, прокладка, элемент, печать."""
    c = EYE + V(s * DX, YR, DZ); f = lambda y: c - Y_ * y; n = "(%s, в сборе 600-411-5110)"
    P = [(0, LC - 2.0)] + [(RC - 13.0 + 12.0 * math.cos(q), LC - 14.0 + 12.0 * math.sin(q)) for q in np.linspace(math.pi / 2, 0.0, 8)] + [(RC - 1.2, 9.0), (RC - 1.2, 3.0), (RC - 5.0, 3.0), (RC - 5.0, 2.2), (RC - 0.2, 2.2), (RC + 0.7, 3.2), (RC + 0.7, 9.5), (RC, 11.0)]
    P += [(RC - 13.0 + 13.0 * math.cos(q), LC - 14.0 + 13.0 * math.sin(q)) for q in np.linspace(0.0, math.pi / 2, 9)] + [(0, LC - 1.0)]
    bm = bmesh.new(); L.rev(bm, c, -Y_, P, 72, False); k.ob("coolant_filter", "600-411-5110", bm, blue(M))
    bm = bmesh.new(); L.rev(bm, c, -Y_, [(9.0, 0.6), (14.0, 0.6), (17.0, 4.0), (30.5, 5.2), (30.5, 3.6), (39.6, 3.6), (39.6, 3.05), (RC - 1.4, 3.05), (RC - 1.4, 5.2), (32.5, 7.0), (17.0, 6.2), (13.0, 14.0), (9.0, 14.0)], 64)
    cut(bm, [(f(-4.0) + X_ * 24.0 * math.cos(q) + Z_ * 24.0 * math.sin(q), -Y_, 3.0, 20.0) for q in np.linspace(0, 2 * math.pi, 9)[:8]], 16); k.ob("coolant_filter_plate", n % "крышка", bm, "steel")
    bm = bmesh.new(); L.rev(bm, c, -Y_, [(31.0, 0.04), (36.5, 0.04), (37.0, 0.6), (37.0, 3.55), (31.0, 3.55)], 64); k.ob("coolant_filter_gasket", n % "прокладка", bm, "rubber", L.RB)
    pl_ = []
    for j in range(96):
        q = 2 * math.pi * j / 96; r = 40.0 if j % 2 else 24.0; pl_.append((r * math.cos(q), r * math.sin(q)))
    bm = bmesh.new(); plate(bm, f(LC - 18.0), X_, -Z_, Y_, pl_, LC - 18.0 - 17.0, [(0, 0, 16.0)], r=0.3); k.ob("coolant_filter_element", n % "элемент", bm, "white", 400.0)
    bm = bmesh.new(); y = c[1]
    for t, dy, h, q in (("I", 24.0, 3.4, 0.0), ("KOMATSU", 37.0, 7.0, 0.0), ("WATER FILTER", 66.0, 3.8, 0.0), ("600-411-5110", 73.0, 3.8, 0.0)):
        text_on(bm, t, c, RC, y - dy, h, q)
    k.ob("coolant_filter_label", n % "печать", bm, "ext_black", L.PL)


def tubes(k):
    """Трубка 19 со скобами 22, шланг 15 со штуцером 16."""
    # верхнее ухо — на торце корпуса термостатов, нижнее — на передней грани блока портов
    e1, e2 = TH + Z_ * (1.5 + 6.5), P1 - X_ * (1.5 + 6.5); k.need("thermo_housing@6219-11-6110", TH - Z_ * 0.02, -Z_, 6.3, 20.0, "порт трубки 19 рис. 120: бобышка и резьба М14", boss=(11.5, 24.0)); k.need("frontcover@6219-21-3210", V(TH[0], 350.0, 172.0), Z_, 16.0, 17.0, "карман под головку болта 20 в боку крышки"); k.need("adapter@6219-61-8730", EYE + V(0, YP[0], -0.02), -Z_, 3.4, 24.0, "порт до канала М14")
    t1, t2 = Z_, X_; c1 = clip_c(CL1, t1, -X_, Y_, 10.0, 12); c2 = clip_c(CL2, t2, Z_, -Y_, 10.0, 12); xt = e2[0]
    pts = [e1, V(c1[0], e1[1] + 2.0, e1[2] + 3.0), V(c1[0], c1[1], 226.0), V(c1[0], c1[1], 292.0), V(-753.5, 296.0, 424.0), V(-753.5, c2[1], c2[2]), V(xt, c2[1], c2[2]), e2]
    k.tube("coolant_tube", "6219-61-8560", pts, 5.0, 3.9, [18.0, 20.0, 30.0, 30.0, 14.0, 20.0], ((e1, Z_, 14), (e2, -X_, 14)), "steel_light")
    k.banjo("07206-31014", "07005-01412", e1, Z_, 14); k.banjo("07206-31014", "07005-01412", e2, -X_, 14)
    a, q = clip(k, "04434-51012", c1, t1, -X_, Y_); k.bolt("01011-81250", a, -X_, "01643-31232"); k.need("adapter@6219-61-8730", V(CL2[0], CL2[1], 483.2), -Z_, 5.5, 4.0, "выход конца болта 23"); a, q = clip(k, "04434-51012", c2, t2, Z_, -Y_); k.bolt("01010-81020", a, Z_, "01643-31032")
    # шланг 15: ухо на задней грани блока портов, стальное колено внутрь к двигателю, рукав, накидная гайка на штуцере 16
    e3 = P2 + X_ * (1.5 + 6.5); k.need("adapter@6219-61-8730", P2 + X_ * 0.78, -X_, 13.5, 0.8, "цековка порта шланга 15"); k.need("adapter@6219-61-8730", P2 + X_ * 0.78, -X_, 6.3, 22.0, "порт М14 шланга 15")
    k.need("adapter@6219-61-8730", EYE + V(0, YP[1], -0.02), -Z_, 3.4, 24.0, "порт до канала М14"); k.banjo("07206-31014", "07005-01412", e3, X_, 14)
    j = e3 + V(6.0, 34.0, -58.0); k.tube("hose_elbow", "6219-61-8570", [e3, e3 - Z_ * 40.0, j], 5.0, 3.6, [16.0], ((e3, X_, 14), None), "zinc")
    k.need("cylinder_block", FT, -Z_, 6.3, 24.0, "порт М14 штуцера 16 рис. 120 (место — ОЦЕНКА)", boss=(13.0, 36.0)); d = nrm(j - (e3 - Z_ * 40.0)); h0 = FT + Z_ * 1.6
    bm = bmesh.new(); FST.ring_washer(bm, mv(FT + Z_ * 0.02), dv(Z_), 0.0072, 0.0105, 0.0015, conv=HF._bl); k.ob("seal_washer", "07005-01412", bm, "bronze", L.CU)
    bm = bmesh.new(); FST.stud(bm, mv(h0 - Z_ * 13.0), dv(Z_), 0.014, 0.01305, conv=HF._bl); FST.hex_body(bm, mv(h0), dv(Z_), 0.0127, 0.009, conv=HF._bl); FST.stud(bm, mv(h0 + Z_ * 8.95), dv(Z_), 0.01905, 0.015, conv=HF._bl)
    L.rev(bm, h0 + Z_ * 23.9, Z_, [(0, 0), (7.6, 0), (5.0, 4.0), (0, 4.0)], 28, False); cut(bm, [(h0 - Z_ * 20.0, Z_, 4.0, 70.0)], 20); k.ob("hose_fitting", "07212-50814", bm, "zinc")
    n0 = h0 + Z_ * 10.0; bm = bmesh.new(); FST.hex_body(bm, mv(n0), dv(Z_), 0.0160, 0.019, conv=HF._bl); cut(bm, [(n0 - Z_ * 2.0, Z_, 9.8, 16.5), (n0 - Z_ * 2.0, Z_, 7.75, 40.0)], 28); k.ob("hose_nut", "(накидная гайка, в сборе 6219-61-8570)", bm, "zinc")
    s0 = n0 + Z_ * 19.4
    for p, a, nm, q in ((s0 + Z_ * 2.0, Z_, "муфта передняя", [(3.6, -3.2), (6.0, -3.2), (6.0, 0.0)]), (j - d * 2.0, d, "муфта задняя", [(5.03, -5.0), (7.2, -5.0), (7.2, 0.0)])):      # обжимные муфты
        bm = bmesh.new(); L.rev(bm, p, a, q + [(9.4, 0.4), (9.4, 21.0), (8.9, 22.0), (7.62, 22.0), (7.62, 3.0), (q[0][0], 3.0)], 32); k.ob("hose_ferrule", "(%s, в сборе 6219-61-8570)" % nm, bm, "zinc")
    a0, b0 = s0 + Z_ * 5.4, j + d * 1.6; line = L.fillet([b0, b0 + d * 62.0, a0 + Z_ * 92.0, a0], [46.0, 46.0])
    bm = bmesh.new(); L.pipe(bm, line, 7.6, 4.0, 24); k.ob("coolant_hose", "(рукав, в сборе 6219-61-8570)", bm, "rubber", L.RB)


def build(coll, M):
    k = K(coll, M, FIG, "cf_"); head(k); valve(k); cartridge(k, -1, M); cartridge(k, 1, M)
    k.bolt("01010-81035", EYE + V(0, YL, 12.02), Z_); k.bolt("01010-81080", EYE + Z_ * 14.02, Z_)
    k.need("adapter@6219-61-8730", EYE + V(0, YL, -0.02), -Z_, 4.25, 27.0, "резьба М10 болта 13: сквозное отверстие в модели заменяется резьбовым", boss=(6.4, 49.5)); k.need("gearcase@6219-21-3110", V(EYE[0], EYE[1], 474.2), -Z_, 4.25, 22.0, "резьба М10 болта 14")
    tubes(k)
