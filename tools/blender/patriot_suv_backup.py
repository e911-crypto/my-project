"""УАЗ Патриот (рестайлинг 2016+) — служебный внедорожник-универсал, белый (Blender bpy).
Запуск:  python tools/blender/patriot.py -- <папка_превью>
Выход (game/assets/models/patriot/): patriot_body.glb, patriot_door_fl/fr/rl/rr.glb, patriot_hood.glb,
patriot_tailgate.glb (распашная дверь багажника с запаской, петли справа), patriot_wheel.glb.
Godot: x — левый борт, y — вверх, z — вперёд, y = 0 — грунт. Руль слева (x > 0).

Размеры (auto.ru, autospot.ru + справочные): длина 4785 (с запаской), ширина 1900 (по расширителям арок),
высота 1910 по крыше / ≈2000 по рейлингам, база 2760, колея 1600, клиренс 210, шины 245/70R16 (Ø 749 мм).
Свесы и высотные отметки — по фото (оценка)."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from carlib import *
from types import SimpleNamespace as NS

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/patriot'
K = NS(name="patriot", kind="suv",
       R=0.3745, TW=0.245, RR=0.203, WX=0.80, FZ=1.38, RZ=-1.38, ARCH=0.455,
       ZN=2.17, ZT=-2.16, W=0.90, BULGE=0.008, RPN=0.16, RPT=0.08, RB=0.06,
       ZWS0=0.90, ZWS1=0.36, ZDF1=0.79, ZDF0=-0.19, ZDR1=-0.26, ZDR0=-0.92,
       ZH0=1.03, ZH1=2.17, HW=0.80,
       YS=[(-2.16, 0.50), (2.20, 0.50)],
       YSC=[(0.7, 0.62), (1.95, 0.62), (2.02, 0.45), (2.20, 0.45)],
       YB=[(-2.16, 1.35), (-0.92, 1.345), (0.79, 1.33), (0.90, 1.325), (2.20, 1.20)],
       YH=[(0.79, 1.325), (0.90, 1.30), (1.03, 1.28), (2.0, 1.21), (2.20, 1.185)],
       CRH=[(0.8, 0.0), (1.05, 0.02), (2.20, 0.012)], RTH=0.03, APIL=0.31,
       YT=[(-2.16, 1.915), (-1.6, 1.925), (0.36, 1.925), (0.42, 1.915), (0.90, 1.375)],
       RT=[(-2.16, 0.10), (0.36, 0.10), (0.90, 0.05)], CROWN=0.015,
       WT=[(-2.16, 0.84), (0.36, 0.85), (0.90, 0.87)],
       NSY=0.75, NSL=0.12, YD=0.56, YFL=0.68, FRY0=0.48, FRY1=0.62, FRX=0.45, FRZ0=-1.96, FRZ1=1.93,
       TGT=0.05, YTG0=0.62, DRV_X=0.38, AUTO=False, ZRS=-0.52, ZFS=0.10)

reset()
M = car_mats((0.85, 0.86, 0.86), rim_rgb=(0.5, 0.51, 0.53))     # белый «Арктика»
car = Car(K)
car.build_body(M)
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
    # окна задних боковин (тонированные) в чёрных рамках
    zq0, zq1 = K.ZT + 0.22, K.ZDR0 - 0.09
    yb = lambda z: lt(K.YB, z) + 0.01; yt = lambda z: car.ytr(z) - 0.06
    car.side_patch(C, "body_quarter_frame", zq0 - 0.03, zq1 + 0.03, lambda z: yb(z) - 0.03, lambda z: yt(z) + 0.03, BK, sx=sx, off=0.004, thick=0.008, nz=6, ny=3, top="cab")
    car.side_patch(C, "glass_quarter", zq0, zq1, yb, yt, M["glass_dark"], sx=sx, off=0.009, thick=0.006, nz=6, ny=3, top="cab")
    # рейлинги
    xr = lt(K.WT, -1.0) - 0.13
    ry = lambda z: car.top_y(z, xr, "cab")
    tube(C, "body_roof_rail", [(sx * xr, ry(z) + 0.07, z) for z in lin(K.ZT + 0.18, K.ZWS1 - 0.08, 8)], 0.017, BK, seg=8)
    for z in (K.ZT + 0.18, (K.ZT + K.ZWS1) / 2, K.ZWS1 - 0.08):
        box(C, "body_roof_rail_post", (0.04, 0.075, 0.07), (sx * xr, ry(z) + 0.035, z), BK, bevel=0.01)
    # задние фонари по углам кормы
    hwl = car.side_x(K.ZT, 1.2, "cab")
    box(C, "lights_tail_housing", (0.09, 0.42, 0.025), (sx * (hwl - 0.065), 1.13, K.ZT - 0.0135), BK, bevel=0.008)
    box(C, "lights_tail", (0.08, 0.2, 0.01), (sx * (hwl - 0.07), 1.22, K.ZT - 0.028), M["tail"], bevel=0.003)
    box(C, "lights_tail_amber", (0.08, 0.09, 0.01), (sx * (hwl - 0.07), 1.06, K.ZT - 0.028), M["amber"], bevel=0.003)
    box(C, "lights_tail_reverse", (0.08, 0.07, 0.01), (sx * (hwl - 0.07), 0.97, K.ZT - 0.028), M["light"], bevel=0.003)
    box(C, "frame_bumper_bracket", (0.06, 0.06, K.FRZ0 - K.ZT + 0.03), (sx * K.FRX, 0.53, (K.FRZ0 + K.ZT - 0.03) / 2), BK, bevel=0.0)
# задний бампер, номер, стоп-сигнал
box(C, "body_bumper_rear", (2 * (K.W - 0.04), 0.17, 0.09), (0, 0.53, K.ZT - 0.05), BK, bevel=0.025)
box(C, "body_plate_rear", (0.52, 0.11, 0.01), (0, 0.53, K.ZT - 0.1), M["white"], bevel=0.003)
face_plate("body_plate_front", [(0.47, 0.26), (0.57, 0.26)], 0.078, 0.008, M["white"], nx=3)
cyl(C, "body_fuel_door", 0.075, 0.008, (-(car.side_x(-1.95, 1.05) + 0.002), 1.05, -1.95), P, 'x', 24, 0.003)
for xp in (0.55, -0.08):
    pts = []
    for t in lin(0.0, 1.0, 6):
        x = xp - 0.55 * t; z = K.ZWS0 - 0.05 - 0.04 * t
        pts.append((x, car.top_y(z, x, "cab") + 0.012, z))
    tube(C, "body_wiper", pts, 0.006, BK, seg=6)
    tube(C, "body_wiper_arm", [(xp, car.top_y(K.ZWS0 - 0.015, xp, "cab") + 0.008, K.ZWS0 - 0.015), pts[2]], 0.005, BK, seg=6)

# ---------------- распашная дверь багажника с запасным колесом (петли справа, x < 0) ----------------
T = car.col("tailgate")
zc = K.ZT - 0.03
ytop = lt(K.YT, K.ZT) - 0.06
hwf = lambda y: car.side_x(K.ZT, y, "cab") - 0.115
rows = [[(x, y, zc) for x in lin(-hwf(y), hwf(y), 9)] for y in lin(K.YTG0, ytop, 8)]
tg = loft(T, "tailgate_panel", rows, P, thickness=0.05, smooth=40)
hw, ya, yb = car.rear_win
cut(tg, box(T, "cut", (2 * hw, yb - ya, 0.2), (0, (ya + yb) / 2, zc), P, bevel=0.0))
box(T, "glass_tailgate", (2 * hw + 0.01, yb - ya + 0.01, 0.008), (0, (ya + yb) / 2, zc - 0.012), M["glass"], bevel=0.003)
box(T, "tailgate_glass_seal", (2 * hw + 0.04, 0.02, 0.01), (0, yb + 0.012, zc - 0.03), BK, bevel=0.003)
box(T, "tailgate_handle", (0.14, 0.035, 0.03), (hwf(1.0) - 0.12, 1.0, zc - 0.04), M["handle"], bevel=0.008)
box(T, "tailgate_stop_light", (0.36, 0.03, 0.02), (0, yb + 0.04, zc - 0.035), M["tail"], bevel=0.006)
SPZ = zc - 0.025 - 0.045 - 0.13
SPY = 0.93
box(T, "tailgate_spare_bracket", (0.16, 0.16, 0.045), (0, SPY, zc - 0.025 - 0.0225), BK, bevel=0.01)
cyl(T, "tailgate_spare_cover", K.R + 0.01, 0.26, (0, SPY, SPZ), BK, 'z', 40, 0.03)
cyl(T, "tailgate_spare_cover_ring", K.R - 0.06, 0.01, (0, SPY, SPZ - 0.13 - 0.004), M["trim"], 'z', 40, 0.004)
text3d(T, "tailgate_badge", "PATRIOT", 0.09, (0, SPY, SPZ - 0.143), (0, math.pi, 0), M["badge"], depth=0.004)
xh = -hwf(1.0)
for y in (0.85, 1.45):
    box(T, "tailgate_hinge", (0.07, 0.07, 0.03), (xh - 0.0, y, zc), BK, bevel=0.008)
car.hinges["tailgate"] = (xh - 0.035, 1.0, zc)
# дверь не выше бампера и не пересекается с фонарями: фонари на углах кормы x ≥ hwf+

car.finish(OUT, [
    ("patriot_front_left.png", (0, 1.0, 0.2), (5.2, 2.0, 6.2), {}),
    ("patriot_rear_left.png", (0, 1.0, -0.5), (4.6, 2.5, -6.2), {}),
    ("patriot_ortho_side.png", (0, 1.0, 0.0), (60.0, 1.0, 0.0), dict(ortho=5.6, res=(1500, 750))),
    ("patriot_ortho_front.png", (0, 1.0, 0.0), (0.0, 1.0, 60.0), dict(ortho=2.4, res=(900, 900))),
])
