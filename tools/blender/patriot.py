"""УАЗ Пикап (на базе «Патриота», рестайлинг 2016+) — служебный пикап с двойной кабиной, белый (Blender bpy).
Запуск:  python tools/blender/patriot.py -- <папка_превью>
Выход (game/assets/models/patriot/): patriot_body.glb, patriot_door_fl/fr/rl/rr.glb, patriot_hood.glb,
patriot_tailgate.glb (откидной задний борт грузового кузова), patriot_wheel.glb.
Godot: x — левый борт, y — вверх, z — вперёд, y = 0 — грунт. Руль слева (x > 0).

Размеры (УАЗ-23632, справочные): длина 5125, ширина 1915, высота 1915, база 3000, колея 1600, клиренс 210,
грузовая платформа ≈ 1,4 × 1,5 м, шины 245/70R16 (Ø 749 мм). Передок, капот и двери кабины — как у «Патриота».
Свесы и высотные отметки — по фото (оценка)."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from carlib import *
from types import SimpleNamespace as NS

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/patriot'
K = NS(name="patriot", kind="pickup",
       R=0.3745, TW=0.245, RR=0.203, WX=0.80, FZ=1.38, RZ=-1.62, ARCH=0.455,
       ZN=2.17, ZT=-2.955, W=0.90, BULGE=0.008, RPN=0.16, RPT=0.08, RB=0.06,
       ZWS0=0.90, ZWS1=0.36, ZDF1=0.79, ZDF0=-0.19, ZDR1=-0.26, ZDR0=-0.92, ZCB=-1.30,
       ZH0=1.03, ZH1=2.17, HW=0.80,
       YS=[(-2.975, 0.66), (-1.33, 0.66), (-1.30, 0.50), (2.20, 0.50)],
       YSC=[(0.7, 0.62), (1.95, 0.62), (2.02, 0.45), (2.20, 0.45)],
       YB=[(-2.975, 1.255), (-1.34, 1.265), (-1.30, 1.35), (-0.92, 1.345), (0.79, 1.33), (0.90, 1.325), (2.20, 1.20)],
       YH=[(0.79, 1.325), (0.90, 1.30), (1.03, 1.28), (2.0, 1.21), (2.20, 1.185)],
       CRH=[(0.8, 0.0), (1.05, 0.02), (2.20, 0.012)], RTH=0.03, APIL=0.31,
       YT=[(-1.30, 1.90), (-0.9, 1.925), (0.36, 1.925), (0.42, 1.915), (0.90, 1.375)],
       RT=[(-1.30, 0.10), (0.36, 0.10), (0.90, 0.05)], CROWN=0.015,
       WT=[(-1.30, 0.84), (0.36, 0.85), (0.90, 0.87)],
       NSY=0.75, NSL=0.12, YD=0.56, YFL=0.68, FRY0=0.48, FRY1=0.62, FRX=0.45, FRZ0=-2.80, FRZ1=1.93,
       TGT=0.05, YTG0=0.665, YBF=0.84, DRV_X=0.38, AUTO=False, ZRS=-0.52, ZFS=0.10)

reset()
M = car_mats((0.012, 0.012, 0.014), rim_rgb=(0.5, 0.51, 0.53))     # чёрный металлик
car = Car(K)
car.build_body(M)
car.build_bed(M, "UAZ")
car.build_chassis(M, front_solid=True)
car.build_hood(M)
car.build_door(M, "fl", K.ZDF0, K.ZDF1, 1, mirror=True)
car.build_door(M, "fr", K.ZDF0, K.ZDF1, -1, mirror=True)
car.build_door(M, "rl", K.ZDR0, K.ZDR1, 1)
car.build_door(M, "rr", K.ZDR0, K.ZDR1, -1)
car.build_wheel(M, spokes=5, style="split")
C = car.col("body"); BK, CH, P = M["black"], M["chrome"], M["paint"]
GR = mat("grille_dark", (0.03, 0.03, 0.033), 0.4, 0.4)
c0 = K.W - K.BULGE - K.RPN; Lq = math.pi / 2 * K.RPN

def face_plate(name, rows_y, off, thick, material, nx=9):
    rows = []
    for (y, hw) in rows_y:
        z = car.SH(K.ZN, y) + off - thick / 2
        rows.append([(x, y, z) for x in lin(-hw, hw, nx)])
    return loft(C, name, rows, material, thickness=thick, smooth=40)

# ---------------- передок: широкая решётка с хромовыми планками, крупные фары, массивный бампер ----------------
gt = [(0.80, 0.40), (1.13, 0.42)]
face_plate("body_grille_frame", [(0.785, 0.42), (1.145, 0.44)], 0.015, 0.015, CH)
face_plate("body_grille_mesh", gt, 0.025, 0.012, GR)
for y in (0.87, 0.965, 1.06):
    face_plate("body_grille_bar", [(y - 0.025, 0.40), (y + 0.025, 0.41)], 0.045, 0.02, CH, nx=5)
face_plate("body_grille_plaque", [(0.935, 0.12), (0.995, 0.12)], 0.06, 0.012, CH, nx=3)
text3d(C, "body_badge_front", "PATRIOT", 0.04, (0, 0.965, car.SH(K.ZN, 0.965) + 0.068), (-math.atan(K.NSL), 0, 0), BK, depth=0.003)
for sx in (-1, 1):
    u0, u1 = 0.455, c0 + Lq * 0.85
    car.face_strip(C, "lights_head_housing", u0, u1, 0.85, 1.14, BK, off=0.016, thick=0.026, nu=10, ny=4, sx=sx)
    car.face_strip(C, "lights_head", u0 + 0.02, u1 - 0.03, 0.88, 1.12, M["light"], off=0.022, thick=0.008, nu=10, ny=4, sx=sx)
    car.face_strip(C, "lights_drl", u0 + 0.03, u1 - 0.05, 0.87, 0.885, M["light"], off=0.026, thick=0.006, nu=8, ny=2, sx=sx)
    for k in range(2):
        p, r = car.fpos(sx * (0.53 + 0.12 * k), 1.0, 0.026)
        cyl(C, "lights_head_reflector", 0.055, 0.01, p, CH, 'z', 24, 0.003, rot=r)
        p, r = car.fpos(sx * (0.53 + 0.12 * k), 1.0, 0.032)
        cyl(C, "lights_head_lens", 0.03, 0.01, p, M["light"], 'z', 20, 0.003, rot=r)
    # бампер: чёрный пластик, противотуманки, нижняя решётка
    car.face_strip(C, "body_bumper_front", 0.0, c0 + Lq + 0.16, 0.42, 0.78, BK, off=0.07, thick=0.07, nu=14, ny=5, sx=sx)
    p, r = car.fpos(sx * 0.63, 0.58, 0.07)
    cyl(C, "lights_fog_bezel", 0.06, 0.012, p, CH, 'z', 24, 0.004, rot=r)
    p, r = car.fpos(sx * 0.63, 0.58, 0.08)
    cyl(C, "lights_fog", 0.045, 0.01, p, M["light"], 'z', 20, 0.003, rot=r)
    p, r = car.fpos(sx * 0.66, 0.72, 0.072)
    box(C, "lights_turn_front", (0.12, 0.03, 0.01), p, M["amber"], rot=r, bevel=0.004)
    # широкие чёрные расширители арок
    for zc, nm in ((K.FZ, "body_arch_flare_front"), (K.RZ, "body_arch_flare_rear")):
        ylo = 0.64
        a0 = math.degrees(math.asin((ylo - K.R) / (K.ARCH + 0.03)))
        pts = []
        for a in lin(a0, 180 - a0, 26):
            y = K.R + (K.ARCH + 0.03) * math.sin(math.radians(a)); z = zc + (K.ARCH + 0.03) * math.cos(math.radians(a))
            xx = car.side_x(z, y, "hood" if zc > 0 else "cab")
            pts.append((sx * (xx + 0.006), y, z))
        tube(C, nm, pts, 0.03, BK, seg=8)
    # подножка, молдинги на порогах
    box(C, "body_side_step", (0.17, 0.04, K.ZDF1 - K.ZDR0 - 0.1), (sx * (K.W - 0.07), 0.42, (K.ZDF1 + K.ZDR0) / 2), BK, bevel=0.012)
    for z in (K.ZDR0 + 0.25, K.ZDF1 - 0.3):
        box(C, "body_step_bracket", (K.W - 0.07 - K.FRX - 0.04, 0.03, 0.05), (sx * ((K.W - 0.07 + K.FRX + 0.04) / 2), 0.42, z), BK, bevel=0.0)
        box(C, "body_step_bracket_v", (0.04, K.FRY0 - 0.42, 0.05), (sx * (K.FRX + 0.055), (K.FRY0 + 0.42) / 2, z), BK, bevel=0.0)
    for key, z0, z1 in (("fl", K.ZDF0, K.ZDF1), ("rl", K.ZDR0, K.ZDR1)):
        D = car.col("door_" + key if sx > 0 else "door_" + key.replace("l", "r"))
        car.side_patch(D, "door_molding", z0 + 0.012, z1 - 0.012, K.YD + 0.03, K.YD + 0.13, BK, sx=sx, off=0.012, thick=0.014, nz=6, ny=2)
    # рейлинги над кабиной
    xr = lt(K.WT, -1.0) - 0.13
    ry = lambda z: car.top_y(z, xr, "cab")
    tube(C, "body_roof_rail", [(sx * xr, ry(z) + 0.07, z) for z in lin(K.ZCB + 0.18, K.ZWS1 - 0.08, 6)], 0.017, BK, seg=8)
    for z in (K.ZCB + 0.18, (K.ZCB + K.ZWS1) / 2, K.ZWS1 - 0.08):
        box(C, "body_roof_rail_post", (0.04, 0.075, 0.07), (sx * xr, ry(z) + 0.035, z), BK, bevel=0.01)
    # задние фонари на торцах бортов грузового кузова
    xo = car.side_x(K.ZT, 1.0)
    box(C, "lights_tail_housing", (0.08, 0.38, 0.03), (sx * (xo - 0.036), 1.0, K.ZT - 0.017), BK, bevel=0.01)
    box(C, "lights_tail", (0.07, 0.2, 0.012), (sx * (xo - 0.036), 1.075, K.ZT - 0.035), M["tail"], bevel=0.004)
    box(C, "lights_tail_amber", (0.07, 0.07, 0.012), (sx * (xo - 0.036), 0.93, K.ZT - 0.035), M["amber"], bevel=0.004)
    box(C, "lights_tail_reverse", (0.07, 0.06, 0.012), (sx * (xo - 0.036), 0.86, K.ZT - 0.035), M["light"], bevel=0.004)
    box(C, "frame_bumper_bracket", (0.06, 0.06, K.FRZ0 - K.ZT + 0.03), (sx * K.FRX, 0.55, (K.FRZ0 + K.ZT - 0.03) / 2), BK, bevel=0.0)
# задний бампер, номер, стоп-сигнал
box(C, "body_bumper_rear", (2 * (K.W - 0.04), 0.16, 0.08), (0, 0.555, K.ZT - 0.045), BK, bevel=0.025)
box(C, "body_bumper_rear_step", (0.6, 0.02, 0.09), (0, 0.645, K.ZT - 0.05), M["trim"], bevel=0.005)
box(C, "body_plate_rear", (0.52, 0.11, 0.01), (0, 0.54, K.ZT - 0.09), M["white"], bevel=0.003)
box(C, "lights_brake_third", (0.3, 0.035, 0.03), (0, lt(K.YT, K.ZCB) - 0.03, K.ZCB - 0.015), M["tail"], bevel=0.008)
face_plate("body_plate_front", [(0.47, 0.26), (0.57, 0.26)], 0.078, 0.008, M["white"], nx=3)
cyl(C, "body_fuel_door", 0.075, 0.008, (-(car.side_x(-2.3, 1.0) + 0.002), 1.0, -2.3), P, 'x', 24, 0.003)
for xp in (0.55, -0.08):
    pts = []
    for t in lin(0.0, 1.0, 6):
        x = xp - 0.55 * t; z = K.ZWS0 - 0.05 - 0.04 * t
        pts.append((x, car.top_y(z, x, "cab") + 0.012, z))
    tube(C, "body_wiper", pts, 0.006, BK, seg=6)
    tube(C, "body_wiper_arm", [(xp, car.top_y(K.ZWS0 - 0.015, xp, "cab") + 0.008, K.ZWS0 - 0.015), pts[2]], 0.005, BK, seg=6)

car.finish(OUT, [
    ("patriot_front_left.png", (0, 1.0, 0.2), (5.2, 2.0, 6.2), {}),
    ("patriot_rear_left.png", (0, 1.0, -0.6), (4.8, 2.5, -6.8), {}),
    ("patriot_ortho_side.png", (0, 1.0, -0.4), (60.0, 1.0, -0.4), dict(ortho=6.0, res=(1500, 750))),
    ("patriot_ortho_front.png", (0, 1.0, 0.0), (0.0, 1.0, 60.0), dict(ortho=2.4, res=(900, 900))),
])
