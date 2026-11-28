"""Mitsubishi L200 Double Cab (6-е поколение, рестайлинг 2019, решётка Dynamic Shield) — служебный пикап, чёрный.
Запуск:  python tools/blender/l200.py -- <папка_превью>
Выход (game/assets/models/l200/): l200_body.glb, l200_door_fl/fr/rl/rr.glb, l200_hood.glb, l200_tailgate.glb, l200_wheel.glb.
Godot: x — левый борт, y — вверх, z — вперёд, y = 0 — грунт. Руль слева (x > 0).

Размеры (parkers.co.uk, auto-data.net, cararac.com): длина 5300, ширина 1815, высота 1795, база 3000,
свесы 880/1420, колея 1520/1515, шины 245/70R16 (Ø 749 мм). Высотные отметки — по фото (оценка)."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from carlib import *
from types import SimpleNamespace as NS

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/l200'
K = NS(name="l200", kind="pickup",
       R=0.3745, TW=0.245, RR=0.203, WX=0.76, FZ=1.5, RZ=-1.5, ARCH=0.44,
       ZN=2.33, ZT=-2.83, W=0.9075, BULGE=0.012, RPN=0.26, RPT=0.05, RB=0.07,
       ZWS0=1.12, ZWS1=0.24, ZDF1=1.0, ZDF0=0.05, ZDR1=-0.02, ZDR0=-0.93, ZCB=-1.22,
       ZH0=1.25, ZH1=2.33, HW=0.78,
       YS=[(-2.865, 0.64), (-1.25, 0.64), (-1.22, 0.47), (2.38, 0.47)],
       YSC=[(1.0, 0.63), (2.06, 0.63), (2.18, 0.45), (2.38, 0.45)],
       YB=[(-2.865, 1.18), (-1.26, 1.19), (-1.22, 1.30), (-0.70, 1.30), (-0.45, 1.25), (1.0, 1.25), (1.12, 1.245), (2.0, 1.19), (2.38, 1.14)],
       YH=[(1.0, 1.245), (1.12, 1.24), (1.25, 1.235), (2.1, 1.18), (2.38, 1.145)],
       CRH=[(1.0, 0.0), (1.27, 0.025), (2.2, 0.02), (2.38, 0.01)], RTH=0.035, APIL=0.31,
       YT=[(-1.22, 1.755), (-0.9, 1.772), (0.24, 1.775), (0.32, 1.765), (1.12, 1.30)],
       RT=[(-1.22, 0.12), (0.24, 0.12), (1.12, 0.05)], CROWN=0.02,
       WT=[(-1.22, 0.73), (0.24, 0.75), (1.12, 0.82)],
       NSY=0.70, NSL=0.10, YD=0.545, YFL=0.67, FRY0=0.5, FRY1=0.62, FRX=0.42, FRZ0=-2.7, FRZ1=2.08,
       TGT=0.05, YTG0=0.66, YBF=0.84, DRV_X=0.37, AUTO=False, ZRS=-0.56)

reset()
M = car_mats((0.012, 0.012, 0.014), rim_rgb=(0.45, 0.46, 0.48))   # чёрный «Jet Black»
M["mirror_cap"] = M["chrome"]
car = Car(K)
car.build_body(M)
car.build_bed(M, "L200")
car.build_chassis(M)
car.build_hood(M)
car.build_door(M, "fl", K.ZDF0, K.ZDF1, 1, mirror=True)
car.build_door(M, "fr", K.ZDF0, K.ZDF1, -1, mirror=True)
car.build_door(M, "rl", K.ZDR0, K.ZDR1, 1)
car.build_door(M, "rr", K.ZDR0, K.ZDR1, -1)
car.build_wheel(M, spokes=6, style="alloy")
C = car.col("body"); BK, CH, P = M["black"], M["chrome"], M["paint"]
GR = mat("grille_dark", (0.03, 0.03, 0.033), 0.4, 0.4)
c0 = K.W - K.BULGE - K.RPN; Lq = math.pi / 2 * K.RPN

def face_plate(name, rows_y, off, thick, material, nx=9):
    rows = []
    for (y, hw) in rows_y:
        z = car.SH(K.ZN, y) + off - thick / 2
        rows.append([(x, y, z) for x in lin(-hw, hw, nx)])
    return loft(C, name, rows, material, thickness=thick, smooth=40)

def face_tube(name, pts_uy, r, off, material, sx):
    pts = []
    for (u, y) in pts_uy:
        x, z, f = car.plan_pt(u, off)
        pts.append((sx * x, y, car.SH(z, y)))
    return tube(C, name, pts, r, material, seg=10)

# ---------------- Dynamic Shield: чёрная решётка, хромовые «C», фары вверху по углам ----------------
gt = [(0.68, 0.33), (1.06, 0.36)]
face_plate("body_grille_mesh", gt, 0.02, 0.02, GR)
for y in (0.79, 0.90, 1.01):
    face_plate("body_grille_bar", [(y - 0.018, 0.34), (y + 0.018, 0.345)], 0.04, 0.015, CH, nx=5)
face_plate("body_grille_plaque", [(0.875, 0.09), (0.925, 0.09)], 0.05, 0.008, BK, nx=3)
text3d(C, "body_badge_front", "L200", 0.04, (0, 0.9, car.SH(K.ZN, 0.9) + 0.055), (-math.atan(K.NSL), 0, 0), CH, depth=0.003)
for sx in (-1, 1):
    # хромовая «C»: сверху над решёткой вдоль фар, вниз по бокам решётки и наружу к углам бампера
    car.face_strip(C, "body_shield_chrome_top", 0.0, 0.40, 1.075, 1.105, CH, off=0.024, thick=0.02, nu=5, ny=2, sx=sx)
    car.face_strip(C, "body_shield_chrome_side", 0.365, 0.40, 0.60, 1.074, CH, off=0.024, thick=0.02, nu=2, ny=6, sx=sx)
    car.face_strip(C, "body_shield_chrome_sweep", 0.40, c0 + Lq * 0.75, lambda u: 0.60 - 0.05 * (u - 0.40) / (c0 + Lq * 0.75 - 0.40), lambda u: 0.635 - 0.05 * (u - 0.40) / (c0 + Lq * 0.75 - 0.40), CH, off=0.024, thick=0.02, nu=10, ny=2, sx=sx)
    # фары: высоко, в углах, заходят на крыло
    u0, u1 = 0.42, c0 + Lq + 0.08
    car.face_strip(C, "lights_head_housing", u0, u1, lambda u: 0.95 + 0.06 * (u - u0) / (u1 - u0), 1.11, BK, off=0.018, thick=0.03, nu=14, ny=4, sx=sx)
    car.face_strip(C, "lights_head", u0 + 0.02, u1 - 0.05, lambda u: 0.975 + 0.05 * (u - u0) / (u1 - u0), 1.07, M["light"], off=0.024, thick=0.01, nu=12, ny=3, sx=sx)
    car.face_strip(C, "lights_drl", u0 + 0.02, u1 - 0.05, 1.08, 1.095, M["light"], off=0.028, thick=0.006, nu=10, ny=2, sx=sx)
    for k in range(2):
        p, r = car.fpos(sx * (0.49 + 0.08 * k), 1.02, 0.03)
        cyl(C, "lights_head_projector", 0.028, 0.01, p, CH, 'z', 20, 0.003, rot=r)
    # ниши противотуманных фар (чёрные, вертикальные) и указатели
    car.face_strip(C, "body_fog_pocket", 0.41, c0 + 0.08, 0.64, 0.9, BK, off=0.012, thick=0.02, nu=6, ny=3, sx=sx)
    car.face_strip(C, "lights_turn_front", 0.47, c0 + 0.05, 0.84, 0.87, M["amber"], off=0.024, thick=0.006, nu=4, ny=2, sx=sx)
    p, r = car.fpos(sx * 0.55, 0.72, 0.025)
    cyl(C, "lights_fog", 0.04, 0.012, p, M["light"], 'z', 20, 0.004, rot=r)
    # нижний бампер, защита картера
    car.face_strip(C, "body_bumper_lower", 0.0, c0 + Lq + 0.1, 0.44, 0.55, BK, off=0.028, thick=0.03, nu=14, ny=3, sx=sx)
    car.face_strip(C, "body_bumper_skid", 0.0, 0.3, 0.445, 0.51, M["trim"], off=0.045, thick=0.012, nu=4, ny=2, sx=sx)
    # повторитель на крыле
    x = car.side_x(2.0, 0.95, "hood")
    box(C, "lights_side_repeater", (0.01, 0.025, 0.06), (sx * (x + 0.004), 0.95, 2.0), M["amber"], bevel=0.004)
    # окантовка арок (чёрные расширители)
    for zc, nm in ((K.FZ, "body_arch_flare_front"), (K.RZ, "body_arch_flare_rear")):
        ylo = 0.66 if zc < 0 else 0.62
        a0 = math.degrees(math.asin((ylo - K.R) / (K.ARCH + 0.015)))
        pts = []
        for a in lin(a0, 180 - a0, 24):
            y = K.R + (K.ARCH + 0.015) * math.sin(math.radians(a)); z = zc + (K.ARCH + 0.015) * math.cos(math.radians(a))
            xx = car.side_x(z, y, "hood" if zc > 0 else "cab")
            pts.append((sx * (xx + 0.008), y, z))
        tube(C, nm, pts, 0.018, BK, seg=8)
    # подножка
    box(C, "body_side_step", (0.15, 0.035, K.ZDF1 - K.ZDR0 - 0.1), (sx * (K.W - 0.07), 0.42, (K.ZDF1 + K.ZDR0) / 2), BK, bevel=0.012)
    for z in (K.ZDR0 + 0.25, K.ZDF1 - 0.3):
        box(C, "body_step_bracket", (K.W - 0.07 - K.FRX - 0.04, 0.03, 0.05), (sx * ((K.W - 0.07 + K.FRX + 0.04) / 2), 0.42, z), BK, bevel=0.0)
        box(C, "body_step_bracket_v", (0.04, K.FRY0 - 0.42, 0.05), (sx * (K.FRX + 0.055), (K.FRY0 + 0.42) / 2, z), BK, bevel=0.0)
    # задние фонари: высокие, по торцам бортов
    xo = car.side_x(K.ZT, 1.0)
    box(C, "lights_tail_housing", (0.076, 0.40, 0.03), (sx * (xo - 0.034), 0.97, K.ZT - 0.017), BK, bevel=0.01)
    box(C, "lights_tail", (0.066, 0.17, 0.012), (sx * (xo - 0.034), 1.07, K.ZT - 0.035), M["tail"], bevel=0.004)
    box(C, "lights_tail_amber", (0.066, 0.07, 0.012), (sx * (xo - 0.034), 0.94, K.ZT - 0.035), M["amber"], bevel=0.004)
    box(C, "lights_tail_reverse", (0.066, 0.07, 0.012), (sx * (xo - 0.034), 0.86, K.ZT - 0.035), M["light"], bevel=0.004)
    box(C, "frame_bumper_bracket", (0.06, 0.06, K.FRZ0 - K.ZT), (sx * K.FRX, 0.55, (K.FRZ0 + K.ZT) / 2 - 0.005), BK, bevel=0.0)
box(C, "body_bumper_rear", (2 * (K.W - 0.05), 0.15, 0.06), (0, 0.555, K.ZT - 0.04), CH, bevel=0.02)
box(C, "body_bumper_rear_step", (0.6, 0.02, 0.09), (0, 0.64, K.ZT - 0.05), BK, bevel=0.005)
box(C, "body_plate_rear", (0.52, 0.11, 0.01), (0, 0.54, K.ZT - 0.075), M["white"], bevel=0.003)
face_plate("body_plate_front", [(0.455, 0.26), (0.545, 0.26)], 0.055, 0.008, M["white"], nx=3)
box(C, "lights_brake_third", (0.3, 0.035, 0.03), (0, lt(K.YT, K.ZCB) - 0.03, K.ZCB - 0.015), M["tail"], bevel=0.008)
cyl(C, "body_fuel_door", 0.075, 0.008, (car.side_x(-2.1, 1.0) + 0.002, 1.0, -2.1), P, 'x', 24, 0.003)
for xp in (0.5, -0.1):
    pts = []
    for t in lin(0.0, 1.0, 6):
        x = xp - 0.5 * t; z = K.ZWS0 - 0.07 - 0.05 * t
        pts.append((x, car.top_y(z, x, "cab") + 0.012, z))
    tube(C, "body_wiper", pts, 0.006, BK, seg=6)
    tube(C, "body_wiper_arm", [(xp, car.top_y(K.ZWS0 - 0.02, xp, "cab") + 0.008, K.ZWS0 - 0.02), pts[2]], 0.005, BK, seg=6)

car.finish(OUT, [
    ("l200_front_left.png", (0, 0.95, 0.3), (5.4, 1.9, 6.6), {}),
    ("l200_rear_left.png", (0, 0.95, -0.6), (4.8, 2.4, -6.6), {}),
    ("l200_ortho_side.png", (0, 0.95, -0.2), (60.0, 0.95, -0.2), dict(ortho=6.0, res=(1500, 700))),
    ("l200_ortho_front.png", (0, 0.95, 0.0), (0.0, 0.95, 60.0), dict(ortho=2.4, res=(900, 900))),
])
