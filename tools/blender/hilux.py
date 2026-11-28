"""Toyota Hilux Double Cab (AN120/AN130, рестайлинг 2020) — служебный пикап, белый (Blender bpy).
Запуск:  python tools/blender/hilux.py -- <папка_превью>
Выход (game/assets/models/hilux/): hilux_body.glb, hilux_door_fl/fr/rl/rr.glb, hilux_hood.glb, hilux_tailgate.glb, hilux_wheel.glb.
Godot: x — левый борт, y — вверх, z — вперёд, y = 0 — грунт. Руль слева (x > 0).

Размеры (Toyota UK tech spec, carexpert.com.au, autoevolution): длина 5325, ширина 1855, высота 1815,
база 3085, колея 1535/1550, шины 265/65R17 (Ø 776 мм). Свесы и высотные отметки — по фото (оценка)."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from carlib import *
from types import SimpleNamespace as NS

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/hilux'
K = NS(name="hilux", kind="pickup",
       R=0.388, TW=0.265, RR=0.216, WX=0.772, FZ=1.5425, RZ=-1.5425, ARCH=0.452,
       ZN=2.40, ZT=-2.80, W=0.9275, BULGE=0.012, RPN=0.32, RPT=0.05, RB=0.07,
       ZWS0=1.16, ZWS1=0.22, ZDF1=1.04, ZDF0=0.06, ZDR1=-0.01, ZDR0=-0.96, ZCB=-1.27,
       ZH0=1.29, ZH1=2.40, HW=0.80,
       YS=[(-2.82, 0.66), (-1.30, 0.66), (-1.27, 0.48), (2.445, 0.48)],
       YSC=[(1.0, 0.64), (2.12, 0.64), (2.25, 0.45), (2.445, 0.45)],
       YB=[(-2.82, 1.205), (-1.31, 1.215), (-1.27, 1.30), (-0.96, 1.31), (1.04, 1.28), (1.16, 1.27), (2.0, 1.17), (2.445, 1.10)],
       YH=[(1.04, 1.27), (1.16, 1.262), (1.29, 1.25), (2.2, 1.17), (2.445, 1.125)],
       CRH=[(1.0, 0.0), (1.30, 0.035), (2.25, 0.03), (2.445, 0.01)], RTH=0.035, APIL=0.31,
       YT=[(-1.27, 1.772), (-0.9, 1.79), (0.22, 1.795), (0.30, 1.785), (1.16, 1.32)],
       RT=[(-1.27, 0.13), (0.22, 0.13), (1.16, 0.05)], CROWN=0.02,
       WT=[(-1.27, 0.75), (0.22, 0.77), (1.16, 0.84)],
       NSY=0.75, NSL=0.18, YD=0.555, YFL=0.68, FRY0=0.51, FRY1=0.63, FRX=0.43, FRZ0=-2.65, FRZ1=2.15,
       TGT=0.05, YTG0=0.665, YBF=0.86, DRV_X=0.38, AUTO=False, ZRS=-0.58)

reset()
M = car_mats((0.86, 0.87, 0.87))           # Super White II
M["mirror_cap"] = M["paint"]
car = Car(K)
car.build_body(M)
car.build_bed(M, "HILUX")
car.build_chassis(M)
car.build_hood(M)
car.build_door(M, "fl", K.ZDF0, K.ZDF1, 1, mirror=True)
car.build_door(M, "fr", K.ZDF0, K.ZDF1, -1, mirror=True)
car.build_door(M, "rl", K.ZDR0, K.ZDR1, 1)
car.build_door(M, "rr", K.ZDR0, K.ZDR1, -1)
car.build_wheel(M, spokes=6, style="split")
C = car.col("body"); BK, CH, P = M["black"], M["chrome"], M["paint"]
GR = mat("grille_dark", (0.03, 0.03, 0.033), 0.4, 0.4)

def face_plate(name, rows_y, off, thick, material, nx=9):
    """Пластина на плоском торце носа: rows_y — [(y, полуширина)] снизу вверх."""
    rows = []
    for (y, hw) in rows_y:
        z = car.SH(K.ZN, y) + off - thick / 2
        rows.append([(x, y, z) for x in lin(-hw, hw, nx)])
    return loft(C, name, rows, material, thickness=thick, smooth=40)

# ---------------- облицовка: трапециевидная решётка, узкие фары, бампер ----------------
gt = [(0.585, 0.30), (0.70, 0.36), (0.88, 0.42), (1.04, 0.455), (1.052, 0.458)]
face_plate("body_grille_surround", [(y - (0.02 if i == 0 else 0), hw + 0.035) for i, (y, hw) in enumerate(gt)] + [(1.075, 0.47)], 0.02, 0.02, CH)
face_plate("body_grille_mesh", gt, 0.03, 0.012, GR)
for i, y in enumerate(lin(0.625, 1.01, 7)):
    hw = lt(gt, y) - 0.025
    face_plate("body_grille_bar", [(y - 0.016, hw), (y + 0.016, hw)], 0.045, 0.012, M["black"], nx=5)
face_plate("body_grille_plaque", [(0.875, 0.11), (0.935, 0.11)], 0.058, 0.01, CH, nx=3)
text3d(C, "body_badge_front", "HILUX", 0.042, (0, 0.905, car.SH(K.ZN, 0.905) + 0.064), (-math.atan(K.NSL), 0, 0), BK, depth=0.003)
c0 = K.W - K.BULGE - K.RPN; Lq = math.pi / 2 * K.RPN
for sx in (-1, 1):
    # фары: узкие, со стреловидной внешней частью, заходят на крыло
    u0, u1 = 0.47, c0 + Lq + 0.10
    car.face_strip(C, "lights_head_housing", u0, u1, lambda u: 0.955 + 0.06 * (u - u0) / (u1 - u0), lambda u: 1.085 + 0.0 * (u - u0) / (u1 - u0), BK, off=0.018, thick=0.03, nu=14, ny=4, sx=sx)
    car.face_strip(C, "lights_head", u0 + 0.02, u1 - 0.04, lambda u: 0.97 + 0.06 * (u - u0) / (u1 - u0), lambda u: 1.07 + 0.0 * (u - u0) / (u1 - u0), M["light"], off=0.024, thick=0.01, nu=12, ny=3, sx=sx)
    car.face_strip(C, "lights_drl", u0 + 0.03, u1 - 0.06, lambda u: 0.962 + 0.06 * (u - u0) / (u1 - u0), lambda u: 0.972 + 0.06 * (u - u0) / (u1 - u0), M["amber"], off=0.027, thick=0.006, nu=10, ny=2, sx=sx)
    for k in range(2):
        p, r = car.fpos(sx * (0.54 + 0.08 * k), 1.025 + 0.015 * k, 0.03)
        cyl(C, "lights_head_projector", 0.026, 0.01, p, CH, 'z', 20, 0.003, rot=r)
    # хромовая планка над решёткой между фарами
    car.face_strip(C, "body_grille_upper_bar", 0.0, u0 - 0.005, 1.078, 1.098, CH, off=0.022, thick=0.02, nu=4, ny=2, sx=sx)
    # нижняя часть бампера (тёмная), противотуманки в чёрных нишах
    car.face_strip(C, "body_bumper_lower", 0.0, c0 + Lq + 0.12, 0.45, 0.56, BK, off=0.03, thick=0.035, nu=14, ny=3, sx=sx)
    car.face_strip(C, "body_bumper_skid", 0.0, 0.36, 0.455, 0.53, M["trim"], off=0.05, thick=0.015, nu=4, ny=2, sx=sx)
    p, r = car.fpos(sx * 0.66, 0.68, 0.012)
    box(C, "body_fog_bezel", (0.24, 0.13, 0.03), p, BK, rot=r, bevel=0.02)
    p, r = car.fpos(sx * 0.62, 0.68, 0.03)
    cyl(C, "lights_fog", 0.04, 0.012, p, M["light"], 'z', 20, 0.004, rot=r)
    # указатель поворота на крыле
    x = car.side_x(2.05, 0.95, "hood")
    box(C, "lights_side_repeater", (0.01, 0.025, 0.06), (sx * (x + 0.004), 0.95, 2.05), M["amber"], bevel=0.004)
    # расширители арок (узкая чёрная окантовка)
    for zc, nm in ((K.FZ, "body_arch_trim_front"), (K.RZ, "body_arch_trim_rear")):
        ylo = 0.66 if zc < 0 else 0.62
        a0 = math.degrees(math.asin((ylo - K.R) / (K.ARCH + 0.012)))
        pts = []
        for a in lin(a0, 180 - a0, 24):
            y = K.R + (K.ARCH + 0.012) * math.sin(math.radians(a)); z = zc + (K.ARCH + 0.012) * math.cos(math.radians(a))
            xx = car.side_x(z, y, "hood" if zc > 0 else "cab")
            pts.append((sx * (xx + 0.006), y, z))
        tube(C, nm, pts, 0.013, BK, seg=8)
    # боковая подножка
    box(C, "body_side_step", (0.16, 0.035, K.ZDF1 - K.ZDR0 - 0.1), (sx * (K.W - 0.07), 0.43, (K.ZDF1 + K.ZDR0) / 2), M["trim"], bevel=0.012)
    for z in (K.ZDR0 + 0.25, K.ZDF1 - 0.3):
        box(C, "body_step_bracket", (K.W - 0.07 - K.FRX - 0.04, 0.03, 0.05), (sx * ((K.W - 0.07 + K.FRX + 0.04) / 2 - 0.0), 0.43, z), BK, bevel=0.0)
        box(C, "body_step_bracket_v", (0.04, K.FRY0 - 0.43, 0.05), (sx * (K.FRX + 0.055), (K.FRY0 + 0.43) / 2, z), BK, bevel=0.0)
    # задние фонари на торцах бортов
    xo = car.side_x(K.ZT, 1.0)
    box(C, "lights_tail_housing", (0.076, 0.36, 0.03), (sx * (xo - 0.034), 1.0, K.ZT - 0.017), BK, bevel=0.01)
    box(C, "lights_tail", (0.066, 0.2, 0.012), (sx * (xo - 0.034), 1.07, K.ZT - 0.035), M["tail"], bevel=0.004)
    box(C, "lights_tail_reverse", (0.066, 0.06, 0.012), (sx * (xo - 0.034), 0.935, K.ZT - 0.035), M["light"], bevel=0.004)
    box(C, "lights_tail_amber", (0.066, 0.05, 0.012), (sx * (xo - 0.034), 0.875, K.ZT - 0.035), M["amber"], bevel=0.004)
    # кронштейн бампера
    box(C, "frame_bumper_bracket", (0.06, 0.06, K.FRZ0 - K.ZT + 0.0), (sx * K.FRX, 0.55, (K.FRZ0 + K.ZT) / 2 - 0.005), BK, bevel=0.0)
# задний бампер-ступенька, номер
box(C, "body_bumper_rear", (2 * (K.W - 0.05), 0.15, 0.06), (0, 0.555, K.ZT - 0.04), M["trim"], bevel=0.02)
box(C, "body_bumper_rear_step", (0.6, 0.02, 0.09), (0, 0.64, K.ZT - 0.05), BK, bevel=0.005)
box(C, "body_plate_rear", (0.52, 0.11, 0.01), (0, 0.54, K.ZT - 0.075), M["white"], bevel=0.003)
face_plate("body_plate_front", [(0.455, 0.26), (0.555, 0.26)], 0.06, 0.008, M["white"], nx=3)
# стоп-сигнал на кабине, лючок бака, дворники
box(C, "lights_brake_third", (0.3, 0.035, 0.03), (0, lt(K.YT, K.ZCB) - 0.03, K.ZCB - 0.015), M["tail"], bevel=0.008)
cyl(C, "body_fuel_door", 0.075, 0.008, (car.side_x(-2.1, 1.0) + 0.002, 1.0, -2.1), P, 'x', 24, 0.003)
for xp in (0.52, -0.1):
    pts = []
    for t in lin(0.0, 1.0, 6):
        x = xp - 0.5 * t; z = K.ZWS0 - 0.07 - 0.05 * t
        pts.append((x, car.top_y(z, x, "cab") + 0.012, z))
    tube(C, "body_wiper", pts, 0.006, BK, seg=6)
    tube(C, "body_wiper_arm", [(xp, car.top_y(K.ZWS0 - 0.02, xp, "cab") + 0.008, K.ZWS0 - 0.02), pts[2]], 0.005, BK, seg=6)

car.finish(OUT, [
    ("hilux_front_left.png", (0, 0.95, 0.3), (5.4, 1.9, 6.6), {}),
    ("hilux_rear_left.png", (0, 0.95, -0.6), (4.8, 2.4, -6.6), {}),
    ("hilux_ortho_side.png", (0, 0.95, -0.2), (60.0, 0.95, -0.2), dict(ortho=6.0, res=(1500, 700))),
    ("hilux_ortho_front.png", (0, 0.95, 0.0), (0.0, 0.95, 60.0), dict(ortho=2.4, res=(900, 900))),
])
