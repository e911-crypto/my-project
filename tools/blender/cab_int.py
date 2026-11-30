"""Интерьеры кабин техники (Blender bpy) — строго по фото и документации производителей.
HD785-7: брошюра Komatsu HD785-7 (EENSB14400), стр. 7 «Operator environment» — фото салона и панели.
Координаты Godot: x — влево (кабина HD785 на левом борту), y — вверх, z — вперёд."""
import math
from mlib import *

PI = math.pi
GRP = (0.30, 0.31, 0.33)      # серый пластик панелей Komatsu


def ring(C, name, c, u, v, r, rr, m, n=40):
    pts = [tuple(c[i] + u[i] * r * math.cos(2 * PI * k / n) + v[i] * r * math.sin(2 * PI * k / n) for i in range(3)) for k in range(n + 1)]
    tube(C, name, pts, rr, m, seg=14)


def hd785_interior(C, M, X0, X1, Z0, Z1, FL, BK):
    """Салон HD785-7 (фото брошюры, стр. 7): серая панель во всю ширину; слева — руль с регулируемой колонкой и эмблемой
    в ступице, за ним козырёк круглых приборов, слева блок клавиш; в центре вверху 3 решётки воздуховодов, радио, ЖК-монитор,
    под ним блок климата; справа — вещевой ящик с надписью KOMATSU и дефлекторы; консоль с селектором передач (Т-рукоятка)
    и рычагом подъёма кузова; педали: широкая серая рифлёная, красная, две чёрные рифлёные; кресло на подвеске с
    подголовником KOMATSU и подлокотниками; справа — учебное сиденье; серые обшивки дверей с ручками; чёрный коврик."""
    P = mat("cab_plastic_grey", GRP, 0.62)
    PD = mat("cab_plastic_dark", (0.11, 0.115, 0.12), 0.6)
    FAB = mat("cab_fabric_grey", (0.27, 0.28, 0.3), 0.97)
    RUB = M["rubber"]; CH = M.get("chrome", M["steel"]); BL = mat("komatsu_blue", (0.02, 0.07, 0.38), 0.4)
    LCD = mat("cab_lcd", (0.05, 0.12, 0.18), 0.2, emission=(0.15, 0.4, 0.6)); LCDG = mat("cab_lcd_green", (0.05, 0.25, 0.1), 0.2, emission=(0.2, 0.8, 0.3))
    RED = mat("cab_red", (0.65, 0.06, 0.04), 0.5)
    xm = (X0 + X1) / 2; W = X1 - X0
    SX, SZ = X1 - 0.5, Z0 + 0.95          # кресло оператора — у левой двери
    # пол и коврик
    box(C, "cab_int_floor", (W - 0.12, 0.03, Z1 - Z0 - 0.15), (xm, FL - 0.015, (Z0 + Z1) / 2 - 0.05), PD, bevel=0.005)
    box(C, "cab_int_mat", (W - 0.2, 0.012, 1.25), (xm, FL + 0.006, Z0 + 1.15), RUB, bevel=0.004)
    for i in range(10): box(C, "cab_int_mat_rib", (W - 0.3, 0.006, 0.015), (xm, FL + 0.014, Z0 + 0.65 + i * 0.1), RUB, bevel=0.002)
    # панель приборов: верхняя полка во всю ширину (профиль), нижняя часть — центр и правая сторона; у оператора — ниша для ног
    DZ0, DZ1 = Z1 - 0.40, Z1 - 0.08
    top = [(DZ0, FL + 0.40), (DZ1, FL + 0.40), (DZ1, FL + 0.50), (DZ1 - 0.10, FL + 0.56), (DZ0 + 0.07, FL + 0.56), (DZ0, FL + 0.50)]
    profile(C, "cab_int_dash", top, W - 0.14, xm, P, bevel=0.02, seg=3)
    low = [(DZ0 + 0.02, FL), (DZ1, FL), (DZ1, FL + 0.41), (DZ0 + 0.02, FL + 0.41)]
    xr0, xr1 = X0 + 0.07, SX - 0.36
    profile(C, "cab_int_dash", low, xr1 - xr0, (xr0 + xr1) / 2, P, bevel=0.02, seg=3)
    # козырёк приборов перед рулём: 2 больших и 4 малых круглых прибора на наклонной панели
    box(C, "cab_int_binnacle", (0.46, 0.16, 0.2), (SX, FL + 0.6, DZ0 + 0.1), P, rot=(-0.25, 0, 0), bevel=0.04, seg=3)
    gx = [(-0.1, 0.0, 0.058), (0.1, 0.0, 0.058), (-0.19, -0.02, 0.026), (0.19, -0.02, 0.026), (-0.03, -0.055, 0.022), (0.03, -0.055, 0.022)]
    for (dx, dy, r) in gx:
        cyl(C, "cab_int_gauge_rim", r + 0.008, 0.012, (SX + dx, FL + 0.6 + dy, DZ0 - 0.004), CH, 'z', 32, 0.002, rot=(-0.25, 0, 0))
        cyl(C, "cab_int_gauge_face", r, 0.012, (SX + dx, FL + 0.6 + dy, DZ0 - 0.008), PD, 'z', 32, 0.0, rot=(-0.25, 0, 0))
        box(C, "cab_int_gauge_needle", (0.004, r * 0.85, 0.002), (SX + dx + r * 0.2, FL + 0.6 + dy + r * 0.3, DZ0 - 0.016), M["white"], rot=(-0.25, 0, -0.7), bevel=0.0)
    # блок клавиш слева от руля, лампа неисправности
    box(C, "cab_int_switchpanel", (0.17, 0.13, 0.03), (SX + 0.34, FL + 0.48, DZ0 + 0.02), PD, rot=(-0.15, 0, 0), bevel=0.008, seg=3)
    for i in range(6):
        box(C, "cab_int_rocker", (0.032, 0.048, 0.018), (SX + 0.28 + (i % 3) * 0.055, FL + 0.455 + (i // 3) * 0.06, DZ0 - 0.0), BK, rot=(-0.15, 0, 0), bevel=0.004, seg=3)
    cyl(C, "cab_int_caution", 0.018, 0.012, (SX + 0.2, FL + 0.69, DZ0 + 0.03), RED, 'z', 20, 0.002)
    # руль: обод, 3 спицы, ступица с эмблемой; колонка с регулировкой наклона и вылета
    hub = (SX, FL + 0.72, Z1 - 0.62)
    d = (0.0, -0.62, 0.78); dl = math.sqrt(sum(c * c for c in d)); d = tuple(c / dl for c in d)
    u = (1.0, 0.0, 0.0); v = (d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0])
    ring(C, "cab_int_wheel_rim", hub, u, v, 0.215, 0.019, PD, n=48)
    for a in (200, 340, 270):
        e = tuple(hub[i] + u[i] * 0.205 * math.cos(math.radians(a)) + v[i] * 0.205 * math.sin(math.radians(a)) for i in range(3))
        tube(C, "cab_int_wheel_spoke", [hub, e], 0.016, PD, seg=12)
    hb = tuple(hub[i] + d[i] * 0.03 for i in range(3))
    tube(C, "cab_int_wheel_hub", [tuple(hub[i] - d[i] * 0.02 for i in range(3)), hb], 0.07, PD, seg=32)
    tube(C, "cab_int_wheel_badge", [tuple(hub[i] - d[i] * 0.025 for i in range(3)), tuple(hub[i] - d[i] * 0.021 for i in range(3))], 0.045, BL, seg=32)
    col_end = tuple(hub[i] + d[i] * 0.42 for i in range(3))
    tube(C, "cab_int_column", [hb, col_end], 0.045, PD, seg=20)
    box(C, "cab_int_column_shroud", (0.13, 0.12, 0.22), tuple(hub[i] + d[i] * 0.22 for i in range(3)), PD, rot=(-0.67, 0, 0), bevel=0.03, seg=3)
    tube(C, "cab_int_stalk", [tuple(hub[i] + d[i] * 0.16 for i in range(3)), (SX + 0.2, FL + 0.6, Z1 - 0.49)], 0.009, BK, seg=10)   # подрулевой переключатель
    tube(C, "cab_int_stalk", [tuple(hub[i] + d[i] * 0.16 for i in range(3)), (SX - 0.2, FL + 0.6, Z1 - 0.49)], 0.009, BK, seg=10)   # ретардер
    # центр: 3 решётки воздуховодов вверху, радио, ЖК-монитор, блок климата
    cxp = SX - 0.62
    for i in range(3):
        x = cxp - 0.24 + i * 0.24
        box(C, "cab_int_vent", (0.2, 0.012, 0.07), (x, FL + 0.562, DZ0 + 0.17), PD, bevel=0.003)
        for k in range(6): box(C, "cab_int_vent_slat", (0.19, 0.006, 0.006), (x, FL + 0.568, DZ0 + 0.145 + k * 0.01), BK, bevel=0.0)
    # кабина модели уже, чем на фото широкой кабины: монитор — сразу справа от руля, радио и блок климата — друг под другом
    # в центре, вещевой ящик с надписью KOMATSU — ниже, на уровне колен (порядок слева направо — как на фото)
    mxc = SX - 0.42; rxc = SX - 0.72
    box(C, "cab_int_monitor", (0.23, 0.16, 0.045), (mxc, FL + 0.47, DZ0 - 0.005), BK, rot=(-0.1, 0, 0), bevel=0.01, seg=3)
    box(C, "cab_int_monitor_lcd", (0.19, 0.12, 0.004), (mxc, FL + 0.47, DZ0 - 0.029), LCD, rot=(-0.1, 0, 0), bevel=0.0)
    for k in range(2): cyl(C, "cab_int_monitor_btn", 0.012, 0.012, (mxc - 0.145, FL + 0.44 + k * 0.05, DZ0 - 0.01), BK, 'z', 16, 0.002)
    box(C, "cab_int_radio", (0.26, 0.07, 0.03), (rxc, FL + 0.495, DZ0 - 0.0), PD, rot=(-0.1, 0, 0), bevel=0.006, seg=3)
    box(C, "cab_int_radio_lcd", (0.09, 0.024, 0.005), (rxc, FL + 0.505, DZ0 - 0.017), LCDG, rot=(-0.1, 0, 0), bevel=0.0)
    for i in range(6): box(C, "cab_int_radio_btn", (0.02, 0.013, 0.008), (rxc - 0.1 + i * 0.04, FL + 0.477, DZ0 - 0.017), M["white"], rot=(-0.1, 0, 0), bevel=0.002)
    box(C, "cab_int_climate", (0.26, 0.08, 0.025), (rxc, FL + 0.38, DZ0 + 0.012), PD, bevel=0.006, seg=3)
    box(C, "cab_int_climate_lcd", (0.08, 0.026, 0.004), (rxc, FL + 0.39, DZ0 - 0.0), LCDG, bevel=0.0)
    for i in range(6): cyl(C, "cab_int_climate_btn", 0.009, 0.01, (rxc - 0.1 + i * 0.04, FL + 0.36, DZ0 - 0.0), M["white"], 'z', 14, 0.001)
    gxc = X0 + 0.33
    box(C, "cab_int_glovebox", (0.36, 0.17, 0.03), (gxc, FL + 0.22, DZ0 + 0.01), P, bevel=0.012, seg=3)
    text3d(C, "cab_int_glovebox_logo", "KOMATSU", 0.045, (gxc, FL + 0.22, DZ0 - 0.008), (0, PI, 0), P, depth=0.004)
    box(C, "cab_int_glovebox_slot", (0.1, 0.012, 0.01), (gxc, FL + 0.29, DZ0 - 0.006), PD, bevel=0.002)
    for z in (DZ0 + 0.05, DZ0 + 0.2):
        box(C, "cab_int_vent_side", (0.07, 0.07, 0.02), (X0 + 0.09, FL + 0.5, z), PD, rot=(0, PI / 2, 0), bevel=0.006)
    # консоль между креслами: селектор передач с Т-рукояткой в кулисе, рычаг подъёма кузова
    CX = SX - 0.44
    box(C, "cab_int_console", (0.2, 0.36, 0.55), (CX, FL + 0.18, DZ0 - 0.25), P, bevel=0.025, seg=3)
    box(C, "cab_int_gate", (0.12, 0.012, 0.2), (CX, FL + 0.366, DZ0 - 0.3), CH, bevel=0.003)
    box(C, "cab_int_gate_slot", (0.016, 0.004, 0.16), (CX, FL + 0.372, DZ0 - 0.3), BK, bevel=0.0)
    for i in range(6): box(C, "cab_int_gate_marks", (0.012, 0.002, 0.008), (CX + 0.035, FL + 0.373, DZ0 - 0.37 + i * 0.028), M["white"], bevel=0.0)
    tube(C, "cab_int_shifter", [(CX, FL + 0.37, DZ0 - 0.32), (CX, FL + 0.48, DZ0 - 0.34)], 0.011, CH, seg=12)
    box(C, "cab_int_shifter_t", (0.1, 0.035, 0.035), (CX, FL + 0.5, DZ0 - 0.345), BK, bevel=0.012, seg=3)
    tube(C, "cab_int_hoist", [(CX - 0.06, FL + 0.37, DZ0 - 0.18), (CX - 0.06, FL + 0.45, DZ0 - 0.2)], 0.008, CH, seg=10)
    sphere(C, "cab_int_hoist_knob", 0.022, (CX - 0.06, FL + 0.47, DZ0 - 0.205), BK, seg=20)
    # педали (слева направо): широкая серая рифлёная, красная, чёрная рифлёная (тормоз), чёрная (газ)
    for (dx, w, h, m, ribs) in ((0.2, 0.11, 0.24, P, True), (0.08, 0.055, 0.2, RED, False), (-0.07, 0.085, 0.2, BK, True), (-0.2, 0.075, 0.24, BK, True)):
        pz, py = DZ0 - 0.08, FL + 0.15
        box(C, "cab_int_pedal", (w, h, 0.02), (SX + dx, py, pz), m, rot=(0.55, 0, 0), bevel=0.008, seg=3)
        if ribs:
            for k in range(5): box(C, "cab_int_pedal_rib", (w - 0.015, 0.008, 0.006), (SX + dx, py - 0.08 + k * 0.04, pz - 0.012 - (-0.08 + k * 0.04) * 0.6), BK if m is P else PD, rot=(0.55, 0, 0), bevel=0.0)
        tube(C, "cab_int_pedal_arm", [(SX + dx, py + h * 0.4, pz + 0.06), (SX + dx, FL + 0.4, DZ0 + 0.02)], 0.01, BK, seg=8)
    # кресло оператора на подвеске (5 регулировок), подголовник с KOMATSU, подлокотники, ремень 78 мм
    box(C, "cab_int_seat_base", (0.42, 0.1, 0.42), (SX, FL + 0.05, SZ), PD, bevel=0.02)
    cyl(C, "cab_int_seat_bellows", 0.17, 0.16, (SX, FL + 0.18, SZ), RUB, 'y', 32, 0.01)
    for k in range(4): cyl(C, "cab_int_seat_bellows_rib", 0.18, 0.012, (SX, FL + 0.12 + k * 0.04, SZ), RUB, 'y', 32, 0.004)
    box(C, "cab_int_seat_cushion", (0.53, 0.13, 0.52), (SX, FL + 0.33, SZ + 0.02), FAB, bevel=0.05, seg=4)
    box(C, "cab_int_seat_back", (0.51, 0.62, 0.14), (SX, FL + 0.7, SZ - 0.27), FAB, rot=(-0.13, 0, 0), bevel=0.05, seg=4)
    for sx in (-1, 1): box(C, "cab_int_seat_bolster", (0.06, 0.5, 0.12), (SX + sx * 0.25, FL + 0.68, SZ - 0.24), FAB, rot=(-0.13, 0, 0), bevel=0.03, seg=3)
    box(C, "cab_int_seat_head", (0.32, 0.19, 0.11), (SX, FL + 1.12, SZ - 0.33), FAB, rot=(-0.1, 0, 0), bevel=0.04, seg=4)
    text3d(C, "cab_int_seat_logo", "KOMATSU", 0.04, (SX, FL + 1.13, SZ - 0.276), (0, PI, 0), M["white"], depth=0.002)
    for sx in (-1, 1):
        box(C, "cab_int_seat_arm", (0.07, 0.06, 0.34), (SX + sx * 0.31, FL + 0.55, SZ - 0.02), PD, bevel=0.025, seg=3)
        box(C, "cab_int_seat_arm_post", (0.03, 0.2, 0.04), (SX + sx * 0.31, FL + 0.44, SZ - 0.17), PD, bevel=0.008)
    box(C, "cab_int_seat_belt", (0.078, 0.006, 0.12), (SX - 0.2, FL + 0.42, SZ + 0.05), mat("cab_belt", (0.08, 0.08, 0.1), 0.8), rot=(0, 0, 0.3), bevel=0.0)
    box(C, "cab_int_seat_buckle", (0.04, 0.03, 0.06), (SX - 0.25, FL + 0.38, SZ + 0.1), CH, bevel=0.008)
    # учебное сиденье (справа от консоли), откидное, с ремнём
    TX, TZ = X0 + 0.38, SZ + 0.18
    box(C, "cab_int_trainer_base", (0.3, 0.34, 0.32), (TX, FL + 0.17, TZ), P, bevel=0.03, seg=3)
    box(C, "cab_int_trainer_cushion", (0.44, 0.1, 0.42), (TX, FL + 0.39, TZ), FAB, bevel=0.045, seg=4)
    box(C, "cab_int_trainer_back", (0.42, 0.42, 0.11), (TX - 0.0, FL + 0.66, TZ - 0.23), FAB, rot=(-0.12, 0, 0), bevel=0.045, seg=4)
    # обшивка дверей (слева) и правой стенки: серые панели, ручки-скобы, карманы
    for (x, sg) in ((X1 - 0.065, 1), (X0 + 0.065, -1)):
        box(C, "cab_int_door_panel", (0.025, 0.42, 0.95), (x, FL + 0.32, Z0 + 1.05), P, bevel=0.012, seg=3)
        box(C, "cab_int_door_pocket", (0.04, 0.12, 0.4), (x - sg * 0.02, FL + 0.18, Z0 + 1.05), PD, bevel=0.01, seg=3)
        tube(C, "cab_int_door_grip", [(x - sg * 0.015, FL + 0.5, Z0 + 0.85), (x - sg * 0.06, FL + 0.52, Z0 + 0.9), (x - sg * 0.06, FL + 0.52, Z0 + 1.2), (x - sg * 0.015, FL + 0.5, Z0 + 1.25)], 0.014, PD, seg=12)
    # задняя стенка, потолок с плафоном, козырёк, огнетушитель
    box(C, "cab_int_rear_panel", (W - 0.14, 0.6, 0.03), (xm, FL + 0.32, Z0 + 0.09), P, bevel=0.01)
    box(C, "cab_int_headliner", (W - 0.14, 0.012, 1.2), (xm, FL + 1.33, Z0 + 0.9), mat("cab_headliner", (0.6, 0.6, 0.58), 0.95), bevel=0.004)
    box(C, "cab_int_dome", (0.2, 0.025, 0.08), (xm, FL + 1.315, Z0 + 0.9), mat("cab_dome", (0.95, 0.95, 0.9), 0.3, emission=(0.6, 0.6, 0.5)), bevel=0.008, seg=3)
    box(C, "cab_int_visor", (0.5, 0.012, 0.2), (SX, FL + 1.25, Z1 - 0.5), PD, rot=(0.25, 0, 0), bevel=0.004)
    cyl(C, "cab_int_extinguisher", 0.055, 0.36, (X0 + 0.13, FL + 0.28, Z0 + 0.2), RED, 'y', 28, 0.01)
    cyl(C, "cab_int_extinguisher_head", 0.025, 0.06, (X0 + 0.13, FL + 0.49, Z0 + 0.2), BK, 'y', 16, 0.005)
    return (SX, FL + 0.33 + 0.065, SZ), hub


def joystick(C, name, base, m_boot, m_grip, m_btn, tilt=0.0):
    """PPC-джойстик Komatsu: гофрированный чехол (конус с кольцами), рукоять с упором под ладонь, 3 кнопки сверху."""
    x, y, z = base
    cyl(C, name + "_boot", 0.05, 0.08, (x, y + 0.04, z), m_boot, 'y', 28, 0.005, r2=0.025)
    for k in range(4): cyl(C, name + "_boot_rib", 0.05 - k * 0.006, 0.008, (x, y + 0.012 + k * 0.018, z), m_boot, 'y', 28, 0.002)
    tube(C, name + "_stem", [(x, y + 0.08, z), (x, y + 0.11, z + tilt)], 0.012, m_boot, seg=12)
    box(C, name + "_grip", (0.05, 0.13, 0.06), (x, y + 0.17, z + tilt + 0.005), m_grip, rot=(-0.15, 0, 0), bevel=0.022, seg=4)
    for k in range(3): cyl(C, name + "_btn", 0.009, 0.008, (x - 0.015 + k * 0.015, y + 0.24, z + tilt + 0.01), m_btn, 'y', 16, 0.002)


def pc1250_interior(C, M, X0, X1, Z0, Z1, FL, YT, BK):
    """Салон PC1250-11R (фото брошюры CEN00903, стр. 7 «Comfortable features»): кресло с высокой спинкой на пневмоподвеске
    (тёмно-серое, светлые боковины, надпись KOMATSU), консоли на кресле с PPC-джойстиками в гофрочехлах и подлокотниками,
    слева — рычаг блокировки с красным наконечником; впереди — 2 рычага хода с педалями; монитор 7" в светлом корпусе на
    кронштейне у правой передней стойки; справа — блок клавиш, радио, подстаканник, ящик для журналов; кондиционер у правой
    стенки; люк в крыше со шторкой; чёрный коврик."""
    PD = mat("cab_plastic_dark", (0.11, 0.115, 0.12), 0.6); PG = mat("cab_plastic_grey", GRP, 0.62)
    PL = mat("cab_plastic_light", (0.62, 0.63, 0.62), 0.55)
    FD = mat("cab_fabric_dark", (0.13, 0.135, 0.15), 0.97); FLt = mat("cab_fabric_light", (0.38, 0.39, 0.41), 0.97)
    RUB = M["rubber"]; RED = mat("cab_red", (0.65, 0.06, 0.04), 0.5); CH = M.get("chrome", M["steel"])
    LCD = mat("cab_lcd", (0.05, 0.12, 0.18), 0.2, emission=(0.15, 0.4, 0.6))
    xm = (X0 + X1) / 2; W = X1 - X0
    SX, SZ = xm, Z0 + 0.92
    box(C, "cab_int_floor", (W - 0.1, 0.03, Z1 - Z0 - 0.1), (xm, FL - 0.015, (Z0 + Z1) / 2), PD, bevel=0.005)
    box(C, "cab_int_mat", (W - 0.18, 0.012, Z1 - Z0 - 0.25), (xm, FL + 0.006, (Z0 + Z1) / 2), RUB, bevel=0.004)
    for i in range(int((Z1 - Z0 - 0.3) / 0.06)): box(C, "cab_int_mat_rib", (W - 0.28, 0.005, 0.02), (xm, FL + 0.014, Z0 + 0.2 + i * 0.06), RUB, bevel=0.002)
    # кресло: основание на салазках, пневмоподвеска, подушка и спинка с высокими боковинами, подголовник
    box(C, "cab_int_seat_rails", (0.4, 0.04, 0.55), (SX, FL + 0.12, SZ), PD, bevel=0.01)
    cyl(C, "cab_int_seat_bellows", 0.16, 0.16, (SX, FL + 0.22, SZ), RUB, 'y', 32, 0.01)
    box(C, "cab_int_seat_cushion", (0.5, 0.13, 0.5), (SX, FL + 0.38, SZ + 0.02), FD, bevel=0.05, seg=4)
    for sx in (-1, 1): box(C, "cab_int_seat_side", (0.07, 0.15, 0.48), (SX + sx * 0.24, FL + 0.4, SZ + 0.02), FLt, bevel=0.035, seg=3)
    box(C, "cab_int_seat_back", (0.48, 0.78, 0.14), (SX, FL + 0.84, SZ - 0.27), FD, rot=(-0.14, 0, 0), bevel=0.05, seg=4)
    for sx in (-1, 1): box(C, "cab_int_seat_bolster", (0.07, 0.62, 0.15), (SX + sx * 0.23, FL + 0.8, SZ - 0.25), FLt, rot=(-0.14, 0, 0), bevel=0.035, seg=3)
    box(C, "cab_int_seat_head", (0.3, 0.2, 0.12), (SX, FL + 1.34, SZ - 0.35), FD, rot=(-0.1, 0, 0), bevel=0.045, seg=4)
    text3d(C, "cab_int_seat_logo", "KOMATSU", 0.045, (SX, FL + 1.12, SZ - 0.192), (0, PI, 0), mat("cab_logo_grey", (0.5, 0.5, 0.52), 0.6), depth=0.002)
    # консоли на кресле (двигаются вместе с ним): джойстики, подлокотники, клавиши; слева — рычаг блокировки с красным наконечником
    for sx in (-1, 1):
        cx = SX + sx * 0.36
        box(C, "cab_int_console", (0.17, 0.42, 0.62), (cx, FL + 0.32, SZ + 0.12), PG, bevel=0.03, seg=3)
        box(C, "cab_int_console_top", (0.16, 0.03, 0.3), (cx, FL + 0.545, SZ + 0.3), PD, bevel=0.012, seg=3)
        joystick(C, "cab_int_ppc_%s" % ("l" if sx > 0 else "r"), (cx, FL + 0.56, SZ + 0.33), RUB, PG, BK, tilt=0.02)
        box(C, "cab_int_armrest", (0.11, 0.07, 0.34), (cx, FL + 0.64, SZ - 0.02), FD, bevel=0.03, seg=4)
        box(C, "cab_int_armrest_post", (0.04, 0.12, 0.05), (cx, FL + 0.56, SZ - 0.1), PD, bevel=0.01)
        cyl(C, "cab_int_armrest_knob", 0.018, 0.02, (cx + sx * 0.06, FL + 0.56, SZ - 0.1), BK, 'x', 16, 0.003)
    lx = SX + 0.36 + 0.1
    tube(C, "cab_int_lock_lever", [(lx, FL + 0.45, SZ + 0.38), (lx + 0.02, FL + 0.6, SZ + 0.46)], 0.012, PL, seg=12)
    cyl(C, "cab_int_lock_tip", 0.024, 0.06, (lx + 0.022, FL + 0.62, SZ + 0.47), RED, 'y', 20, 0.01)
    rcx = SX - 0.36
    box(C, "cab_int_switch_panel", (0.13, 0.025, 0.14), (rcx, FL + 0.55, SZ + 0.08), PD, bevel=0.008)
    for i in range(8): box(C, "cab_int_switch", (0.025, 0.012, 0.025), (rcx - 0.04 + (i % 3) * 0.04, FL + 0.567, SZ + 0.03 + (i // 3) * 0.04), PL, bevel=0.004)
    box(C, "cab_int_radio", (0.14, 0.05, 0.2), (rcx - 0.04, FL + 0.5, SZ - 0.28), PD, bevel=0.01, seg=3)
    box(C, "cab_int_radio_lcd", (0.06, 0.004, 0.025), (rcx - 0.04, FL + 0.527, SZ - 0.25), LCD, bevel=0.0)
    cyl(C, "cab_int_cupholder", 0.04, 0.08, (rcx - 0.05, FL + 0.5, SZ - 0.45), PD, 'y', 28, 0.004)
    box(C, "cab_int_magbox", (0.14, 0.3, 0.18), (rcx - 0.02, FL + 0.32, SZ - 0.5), PG, bevel=0.02, seg=3)
    # рычаги хода с педалями — перед креслом
    for sx in (-1, 1):
        px = SX + sx * 0.11
        box(C, "cab_int_travel_pedal", (0.1, 0.02, 0.26), (px, FL + 0.08, Z1 - 0.42), RUB, rot=(-0.35, 0, 0), bevel=0.01, seg=3)
        tube(C, "cab_int_travel_lever", [(px, FL + 0.18, Z1 - 0.36), (px, FL + 0.62, Z1 - 0.46), (px, FL + 0.74, Z1 - 0.5)], 0.013, CH, seg=14)
        box(C, "cab_int_travel_grip", (0.045, 0.14, 0.045), (px, FL + 0.8, Z1 - 0.51), RUB, bevel=0.02, seg=4)
    box(C, "cab_int_travel_base", (0.42, 0.2, 0.22), (SX, FL + 0.1, Z1 - 0.3), PD, bevel=0.03, seg=3)
    # монитор 7" в светлом корпусе на кронштейне у правой передней стойки, клавиши под экраном
    mx, my, mz = X0 + 0.22, FL + 0.98, Z1 - 0.28
    tube(C, "cab_int_monitor_arm", [(X0 + 0.06, FL + 0.9, Z1 - 0.2), (mx, my - 0.1, mz)], 0.02, PL, seg=14)
    box(C, "cab_int_monitor", (0.25, 0.2, 0.07), (mx, my, mz), PL, rot=(0.15, 0.55, 0), bevel=0.02, seg=3)
    box(C, "cab_int_monitor_lcd", (0.17, 0.11, 0.004), (mx + 0.014, my + 0.02, mz - 0.03), LCD, rot=(0.15, 0.55, 0), bevel=0.0)
    for i in range(6): box(C, "cab_int_monitor_key", (0.022, 0.016, 0.006), (mx - 0.05 + i * 0.022, my - 0.065, mz - 0.03 + i * 0.012), PD, rot=(0.15, 0.55, 0), bevel=0.002)
    # кондиционер с решётками у правой стенки, огнетушитель
    box(C, "cab_int_ac", (0.24, 0.62, 0.38), (X0 + 0.17, FL + 0.31, Z1 - 0.52), PL, bevel=0.03, seg=3)
    for k in range(7): box(C, "cab_int_ac_grille", (0.005, 0.012, 0.25), (X0 + 0.293, FL + 0.38 + k * 0.035, Z1 - 0.52), PD, bevel=0.0)
    cyl(C, "cab_int_extinguisher", 0.055, 0.36, (X1 - 0.13, FL + 0.28, Z0 + 0.18), RED, 'y', 28, 0.01)
    # потолок с люком и шторкой, плафон, задняя стенка
    box(C, "cab_int_headliner", (W - 0.12, 0.012, Z1 - Z0 - 0.2), (xm, YT - 0.05, (Z0 + Z1) / 2), mat("cab_headliner", (0.6, 0.6, 0.58), 0.95), bevel=0.004)
    box(C, "cab_int_skylight_shade", (0.6, 0.008, 0.55), (xm, YT - 0.06, (Z0 + Z1) / 2 + 0.2), PD, bevel=0.002)
    for i in range(9): box(C, "cab_int_skylight_slat", (0.6, 0.01, 0.012), (xm, YT - 0.066, (Z0 + Z1) / 2 + 0.2 - 0.24 + i * 0.06), PL, bevel=0.0)
    box(C, "cab_int_dome", (0.2, 0.025, 0.08), (xm, YT - 0.07, Z0 + 0.3), mat("cab_dome", (0.95, 0.95, 0.9), 0.3, emission=(0.6, 0.6, 0.5)), bevel=0.008, seg=3)
    box(C, "cab_int_rear_panel", (W - 0.12, 0.5, 0.03), (xm, FL + 0.3, Z0 + 0.07), PG, bevel=0.01)
    return (SX, FL + 0.38 + 0.065, SZ)


def paz_driver(C, M, DASH, ST, BK, FLOOR):
    """Место водителя ПАЗ-32053 по руководству по эксплуатации 32053-3902010 РЭ (рис. 2-1 «Органы управления», рис. 2-5
    «Щиток приборов»). Щиток (слева направо для водителя): тахометр, спидометр, комбинация приборов (давление масла, температура,
    манометр 2 стрелки, напряжение, топливо), ряд контрольных ламп вверху, блоки клавиш справа; внизу — кнопка АКБ, аварийный
    выключатель, аварийная сигнализация, розетка, ручки тяг дроссельной и воздушной заслонок. Справа от водителя — капот двигателя
    с застёжкой и ручкой, рычаг КПП, кран стояночного тормоза; блок предохранителей и заслонка вентиляции под панелью;
    педали: сцепление, тормоз, подача топлива; слева — ручка открывания двери, сумка, поручень для посадки."""
    W = M["white"]; CH = M.get("chrome", ST); PD = mat("cab_plastic_dark", (0.11, 0.115, 0.12), 0.6)
    RED = mat("cab_red", (0.65, 0.06, 0.04), 0.5); AMB = mat("cab_amber", (0.9, 0.5, 0.05), 0.3, emission=(0.6, 0.3, 0.0))
    UPH = mat("cab_upholstery_dark", (0.09, 0.09, 0.1), 0.85)
    zf = 2.972                                   # лицевая плоскость щитка (обращена к водителю, −z)
    # щиток приборов в корпусе над панелью (за ободом руля, как на рис. 2-1): панель-основа, козырёк
    HB = 0.24                                    # корпус ниже плоскости обода руля (обод не касается щитка)
    box(C, "cab_panel_housing", (0.86, 0.36, 0.14), (0.68, 1.38, zf + 0.08), DASH, bevel=0.03, seg=3)
    box(C, "cab_panel_face", (0.8, 0.3, 0.02), (0.68, 1.14 + HB, zf + 0.012), PD, bevel=0.01, seg=3)
    box(C, "cab_panel_visor", (0.82, 0.03, 0.07), (0.68, 1.28 + HB, zf - 0.01), DASH, rot=(0.2, 0, 0), bevel=0.012, seg=3)
    # круглые приборы (по рис. 2-5): тахометр, спидометр, комбинация с 4 указателями
    for (x, y, r, inner) in ((1.0, 1.15 + HB, 0.062, False), (0.82, 1.15 + HB, 0.078, False), (0.6, 1.15 + HB, 0.078, True)):
        cyl(C, "cab_gauge_rim", r + 0.01, 0.014, (x, y, zf), CH, 'z', 40, 0.002)
        cyl(C, "cab_gauge_face", r, 0.01, (x, y, zf - 0.006), BK, 'z', 40, 0.0)
        for k in range(9):
            a = math.radians(225 - k * 33.75)
            box(C, "cab_gauge_tick", (0.004, 0.012, 0.002), (x + r * 0.82 * math.cos(a), y + r * 0.82 * math.sin(a), zf - 0.012), W, rot=(0, 0, a - PI / 2), bevel=0.0)
        box(C, "cab_gauge_needle", (0.004, r * 0.75, 0.002), (x - r * 0.2, y + r * 0.25, zf - 0.014), mat("cab_needle", (0.9, 0.35, 0.05), 0.4), rot=(0, 0, 0.7), bevel=0.0)
        if inner:
            for (dx, dy) in ((-0.045, 0.03), (0.045, 0.03), (-0.04, -0.04), (0.04, -0.04)):
                cyl(C, "cab_gauge_sub", 0.018, 0.004, (x + dx, y + dy, zf - 0.013), W, 'z', 24, 0.0)
    for i in range(14):                          # ряд контрольных ламп вверху
        box(C, "cab_warn_lamp", (0.018, 0.018, 0.006), (1.02 - i * 0.042, 1.275 + HB, zf - 0.006), AMB if i in (3, 8, 11) else PD, bevel=0.002)
    for i in range(8):                           # блоки клавиш (рис. 2-5, поз. 22–31)
        box(C, "cab_rocker", (0.032, 0.045, 0.014), (0.44 - (i % 4) * 0.04, 1.2 + HB - (i // 4) * 0.07, zf - 0.008), BK, bevel=0.005, seg=3)
    box(C, "cab_panel_low", (0.8, 0.06, 0.02), (0.68, 1.14, zf + 0.012), PD, bevel=0.006)
    cyl(C, "cab_btn_battery", 0.016, 0.012, (1.02, 1.14, zf), BK, 'z', 20, 0.002)
    box(C, "cab_switch_emergency", (0.04, 0.035, 0.012), (0.95, 1.14, zf - 0.002), RED, bevel=0.004)
    cyl(C, "cab_btn_hazard", 0.016, 0.012, (0.88, 1.14, zf), RED, 'z', 24, 0.002)
    cyl(C, "cab_socket", 0.014, 0.012, (0.66, 1.14, zf), BK, 'z', 20, 0.002)
    for x in (0.47, 0.4): box(C, "cab_choke_knob", (0.022, 0.03, 0.03), (x, 1.14, zf - 0.02), BK, bevel=0.008)
    # рулевая колонка: замок зажигания, подрулевые переключатели света и стеклоочистителя
    cyl(C, "cab_ignition", 0.02, 0.03, (0.8, 1.42, 2.86), CH, 'z', 20, 0.003, rot=(-0.6, 0, 0))
    for sx in (-1, 1): tube(C, "cab_stalk", [(0.72, 1.44, 2.84), (0.72 + sx * 0.17, 1.46, 2.82)], 0.008, BK, seg=10)
    # блок предохранителей справа от колонки, заслонка вентиляции под панелью
    box(C, "cab_fuse_block", (0.16, 0.08, 0.02), (0.3, 1.04, zf + 0.0), PD, bevel=0.006)
    for i in range(5): box(C, "cab_vent_slat", (0.18, 0.008, 0.012), (0.6, 0.98 + i * 0.02, 2.975), BK, bevel=0.0)
    # капот двигателя справа от водителя: обивка с простёжкой, застёжка и ручка
    box(C, "cab_engine_cover", (0.68, 0.44, 0.74), (0.06, FLOOR + 0.22, 2.62), UPH, bevel=0.07, seg=4)
    for i in range(4):
        for k in range(4):
            sphere(C, "cab_engine_cover_tuft", 0.012, (-0.2 + i * 0.17, FLOOR + 0.445, 2.35 + k * 0.17), BK, seg=10)
    box(C, "cab_engine_latch", (0.06, 0.03, 0.03), (0.06, FLOOR + 0.3, 2.98), CH, bevel=0.006)
    tube(C, "cab_engine_handle", [(-0.1, FLOOR + 0.42, 2.99), (-0.1, FLOOR + 0.42, 3.02), (0.2, FLOOR + 0.42, 3.02), (0.2, FLOOR + 0.42, 2.99)], 0.01, CH, seg=10)
    # рычаг КПП с чехлом и шаровой рукояткой, табличка схемы передач; кран стояночного тормоза
    cyl(C, "cab_gear_boot", 0.05, 0.08, (0.32, FLOOR + 0.46, 2.72), BK, 'y', 24, 0.005, r2=0.025)
    tube(C, "cab_gear_lever", [(0.32, FLOOR + 0.48, 2.72), (0.34, FLOOR + 0.72, 2.66), (0.36, FLOOR + 0.86, 2.6)], 0.012, CH, seg=12)
    sphere(C, "cab_gear_knob", 0.032, (0.36, FLOOR + 0.89, 2.6), BK, seg=24)
    box(C, "cab_gear_plate", (0.05, 0.04, 0.004), (0.18, 1.16, zf - 0.006), W, bevel=0.0)
    cyl(C, "cab_handbrake_base", 0.04, 0.06, (0.4, FLOOR + 0.42, 2.4), BK, 'x', 20, 0.006)
    tube(C, "cab_handbrake", [(0.4, FLOOR + 0.42, 2.4), (0.4, FLOOR + 0.6, 2.46)], 0.011, CH, seg=12)
    cyl(C, "cab_handbrake_knob", 0.02, 0.08, (0.4, FLOOR + 0.64, 2.47), RED, 'y', 20, 0.01)
    # педали: сцепление, тормоз, подача топлива — с рифлёными накладками
    for (x, w, h, hinge_floor) in ((0.92, 0.08, 0.1, False), (0.74, 0.08, 0.1, False), (0.55, 0.07, 0.2, True)):
        if hinge_floor:
            box(C, "cab_pedal", (w, 0.012, h), (x, FLOOR + 0.07, 3.17), BK, rot=(-0.55, 0, 0), bevel=0.006, seg=3)
        else:
            box(C, "cab_pedal", (w, h, 0.016), (x, FLOOR + 0.16, 3.12), BK, rot=(0.45, 0, 0), bevel=0.006, seg=3)
            tube(C, "cab_pedal_arm", [(x, FLOOR + 0.2, 3.13), (x, FLOOR + 0.42, 3.24)], 0.01, ST, seg=8)
        for k in range(4): box(C, "cab_pedal_rib", (w - 0.012, 0.005, 0.005), (x, FLOOR + 0.12 + k * 0.025, 3.11 + k * 0.012), PD, rot=(0.45, 0, 0), bevel=0.0)
    # слева у двери водителя: ручка открывания двери, сумка, поручень для посадки на стойке
    box(C, "cab_door_bag", (0.03, 0.22, 0.36), (1.18, FLOOR + 0.5, 2.5), mat("cab_bag", (0.12, 0.1, 0.09), 0.8), bevel=0.02, seg=3)
    tube(C, "cab_door_handle", [(1.19, FLOOR + 0.85, 2.72), (1.16, FLOOR + 0.85, 2.72), (1.16, FLOOR + 0.85, 2.9), (1.19, FLOOR + 0.85, 2.9)], 0.01, CH, seg=10)
    tube(C, "cab_boarding_grip", [(1.18, FLOOR + 0.9, 3.05), (1.14, FLOOR + 0.95, 3.08), (1.14, FLOOR + 1.4, 3.08), (1.18, FLOOR + 1.45, 3.05)], 0.014, CH, seg=12)
    # дефростер обдува стекла (справа вверху) и рукоять цепи управления шторкой радиатора
    box(C, "cab_defroster", (0.3, 0.05, 0.1), (0.2, 1.33, 3.12), DASH, bevel=0.02, seg=3)
    for i in range(6): box(C, "cab_defroster_slat", (0.28, 0.006, 0.006), (0.2, 1.358, 3.08 + i * 0.016), BK, bevel=0.0)
    cyl(C, "cab_shutter_ring", 0.02, 0.01, (0.4, 1.06, zf - 0.002), CH, 'z', 20, 0.002)


def uaz_farmer_interior(C, M, W0, FLR, BK):
    """Салон УАЗ «Фермер» 2016 г. (фото обзора «За рулём», 2016, №5: панель, щиток, сиденья, задний диван, плафон).
    Панель — окрашенный металл светло-серого цвета во всю ширину; по центру щиток: спидометр с ЖК-дисплеем в овальном корпусе,
    под ним блок из 5 клавиш; слева от щитка — решётка динамика, справа — круглая заглушка/прикуриватель; руль большой
    двухспицевый; между креслами — кожух двигателя в чёрной ковровой обивке с рычагами КПП и раздаточной коробки;
    кресла серые тканевые с подголовниками; задний ряд — три сиденья с ремнями; плафон на потолке."""
    PNT = mat("uaz_panel_paint", (0.72, 0.74, 0.72), 0.45)
    FAB = mat("uaz_fabric", (0.11, 0.115, 0.12), 0.97); FAB2 = mat("uaz_fabric_insert", (0.2, 0.205, 0.21), 0.97)
    CRP = mat("uaz_carpet", (0.07, 0.07, 0.075), 0.95); PD = mat("cab_plastic_dark", (0.11, 0.115, 0.12), 0.6)
    LCD = mat("cab_lcd_green", (0.05, 0.25, 0.1), 0.2, emission=(0.2, 0.8, 0.3)); CH = M.get("chrome", M["steel"]); W = M["white"]
    DZ = 2.02                                      # лицевая плоскость панели (под лобовым стеклом)
    box(C, "uaz_int_floor", (2 * (W0 - 0.06), 0.02, 2.0), (0, FLR - 0.01, 1.0), CRP, bevel=0.004)
    FD = FLR + 0.17                                # панель — узкая полоса у нижнего края лобового стекла (фото 2)
    # панель приборов: верхняя полка, лицевая часть, нижний край
    box(C, "uaz_int_dash", (2 * (W0 - 0.07), 0.42, 0.16), (0, FD + 0.6, DZ + 0.08), PNT, bevel=0.03, seg=3)
    box(C, "uaz_int_dash_top", (2 * (W0 - 0.07), 0.04, 0.26), (0, FD + 0.82, DZ + 0.12), PD, bevel=0.012, seg=3)
    # щиток приборов (овальный корпус): спидометр со шкалой, ЖК-дисплей, контрольные лампы
    cyl(C, "uaz_int_cluster_hood", 0.16, 0.08, (0.0, FD + 0.62, DZ - 0.02), PD, 'z', 40, 0.02)
    cyl(C, "uaz_int_speedo", 0.12, 0.01, (0.0, FD + 0.63, DZ - 0.062), BK, 'z', 40, 0.0)
    for k in range(13):
        a = math.radians(210 - k * 20)
        box(C, "uaz_int_tick", (0.004, 0.016, 0.002), (0.105 * math.cos(a), FD + 0.63 + 0.105 * math.sin(a), DZ - 0.068), W, rot=(0, 0, a - PI / 2), bevel=0.0)
    box(C, "uaz_int_lcd", (0.07, 0.03, 0.003), (0.0, FD + 0.585, DZ - 0.07), LCD, bevel=0.0)
    box(C, "uaz_int_needle", (0.005, 0.09, 0.002), (-0.03, FD + 0.66, DZ - 0.072), mat("cab_needle", (0.9, 0.35, 0.05), 0.4), rot=(0, 0, 0.6), bevel=0.0)
    # блок клавиш под щитком, решётка динамика слева, прикуриватель справа
    box(C, "uaz_int_switchblock", (0.34, 0.06, 0.02), (0.0, FD + 0.46, DZ - 0.01), PD, bevel=0.006, seg=3)
    for i in range(5): box(C, "uaz_int_rocker", (0.04, 0.035, 0.012), (-0.12 + i * 0.06, FD + 0.46, DZ - 0.024), BK, bevel=0.005, seg=3)
    box(C, "uaz_int_speaker", (0.1, 0.1, 0.01), (0.3, FD + 0.64, DZ - 0.002), PD, bevel=0.004)
    for i in range(5):
        for k in range(5): cyl(C, "uaz_int_speaker_hole", 0.005, 0.004, (0.26 + i * 0.02, FD + 0.6 + k * 0.02, DZ - 0.008), BK, 'z', 8, 0.0)
    cyl(C, "uaz_int_lighter", 0.025, 0.012, (-0.32, FD + 0.64, DZ - 0.002), PD, 'z', 24, 0.003)
    # под панелью — тёмная ниша ног и обшивка (на фото 2 ниже панели — чёрный низ, гофра обогревателя)
    for sgn in (1, -1):
        box(C, "uaz_int_footwell_trim", (W0 - 0.32, FD + 0.38 - (FLR + 0.02), 0.02), (sgn * (W0 + 0.25) / 2, (FD + 0.38 + FLR + 0.02) / 2, DZ + 0.1), PD, bevel=0.006)
    tube(C, "uaz_int_heater_hose", [(-0.3, FD + 0.3, DZ + 0.02), (-0.2, FD + 0.22, DZ + 0.0), (-0.1, FD + 0.2, DZ - 0.01)], 0.035, BK, seg=16)
    # руль двухспицевый большого диаметра и колонка с кожухом, замок зажигания на кожухе
    sx = W0 - 0.48
    hub = (sx, FLR + 0.78, DZ - 0.32)
    d = (0.0, -0.58, 0.81); u = (1.0, 0.0, 0.0); v = (0.0, 0.81, 0.58)
    ring(C, "uaz_int_wheel_rim", hub, u, v, 0.2, 0.017, BK, n=48)
    for a in (195, 345):
        e = tuple(hub[i] + u[i] * 0.19 * math.cos(math.radians(a)) + v[i] * 0.19 * math.sin(math.radians(a)) for i in range(3))
        tube(C, "uaz_int_wheel_spoke", [hub, e], 0.016, BK, seg=12)
    tube(C, "uaz_int_wheel_hub", [tuple(hub[i] - d[i] * 0.02 for i in range(3)), tuple(hub[i] + d[i] * 0.03 for i in range(3))], 0.06, BK, seg=28)
    tube(C, "uaz_int_column", [tuple(hub[i] + d[i] * 0.03 for i in range(3)), tuple(hub[i] + d[i] * 0.4 for i in range(3))], 0.04, BK, seg=18)
    box(C, "uaz_int_column_shroud", (0.12, 0.1, 0.2), tuple(hub[i] + d[i] * 0.18 for i in range(3)), BK, rot=(-0.62, 0, 0), bevel=0.03, seg=3)
    cyl(C, "uaz_int_ignition", 0.018, 0.02, (sx - 0.07, FLR + 0.66, DZ - 0.2), CH, 'x', 20, 0.003)
    # педали
    for (dx, w) in ((0.17, 0.07), (0.02, 0.07), (-0.14, 0.06)):
        box(C, "uaz_int_pedal", (w, 0.1, 0.016), (sx + dx, FLR + 0.14, DZ - 0.12), BK, rot=(0.45, 0, 0), bevel=0.006, seg=3)
        tube(C, "uaz_int_pedal_arm", [(sx + dx, FLR + 0.18, DZ - 0.11), (sx + dx, FLR + 0.3, DZ + 0.02)], 0.009, M["steel"], seg=8)
    # кожух двигателя между креслами: чёрная ковровая обивка, рычаги КПП и раздатки с чехлами
    box(C, "uaz_int_engine_cover", (0.5, 0.42, 1.0), (0.0, FLR + 0.21, 1.45), CRP, bevel=0.08, seg=4)
    box(C, "uaz_int_engine_cover_pad", (0.36, 0.04, 0.55), (0.0, FLR + 0.43, 1.35), CRP, bevel=0.02, seg=3)
    for (x, z, h) in ((0.05, 1.82, 0.27), (-0.08, 1.7, 0.21)):
        cyl(C, "uaz_int_lever_boot", 0.05, 0.08, (x, FLR + 0.46, z), BK, 'y', 24, 0.005, r2=0.025)
        tube(C, "uaz_int_lever", [(x, FLR + 0.48, z), (x + 0.01, FLR + 0.46 + h, z - 0.06)], 0.011, CH, seg=12)
        sphere(C, "uaz_int_lever_knob", 0.024, (x + 0.01, FLR + 0.49 + h, z - 0.065), BK, seg=24)
    # кресла водителя и пассажира: серая ткань со светлыми вставками, подголовники
    for sgn in (1, -1):
        x = sgn * (W0 - 0.48)
        box(C, "uaz_int_seat_base", (0.4, 0.22, 0.42), (x, FLR + 0.11, 1.48), PD, bevel=0.02)
        box(C, "uaz_int_seat_cushion", (0.5, 0.12, 0.5), (x, FLR + 0.28, 1.5), FAB, bevel=0.05, seg=4)
        box(C, "uaz_int_seat_insert", (0.3, 0.02, 0.4), (x, FLR + 0.345, 1.5), FAB2, bevel=0.01)
        box(C, "uaz_int_seat_back", (0.5, 0.62, 0.12), (x, FLR + 0.66, 1.24), FAB, rot=(-0.15, 0, 0), bevel=0.05, seg=4)
        box(C, "uaz_int_seat_back_insert", (0.3, 0.42, 0.02), (x, FLR + 0.66, 1.31), FAB2, rot=(-0.15, 0, 0), bevel=0.01)
        box(C, "uaz_int_headrest", (0.28, 0.18, 0.1), (x, FLR + 1.08, 1.17), FAB, rot=(-0.1, 0, 0), bevel=0.04, seg=4)
    # задний ряд: три сиденья с подголовниками и ремнями
    for i in range(3):
        x = -0.58 + i * 0.58
        box(C, "uaz_int_rear_cushion", (0.52, 0.12, 0.48), (x, FLR + 0.4, 0.55), FAB, bevel=0.05, seg=4)
        box(C, "uaz_int_rear_back", (0.52, 0.6, 0.12), (x, FLR + 0.76, 0.27), FAB, rot=(-0.12, 0, 0), bevel=0.05, seg=4)
        box(C, "uaz_int_rear_head", (0.26, 0.16, 0.09), (x, FLR + 1.16, 0.22), FAB, rot=(-0.1, 0, 0), bevel=0.035, seg=4)
        box(C, "uaz_int_belt", (0.05, 0.6, 0.005), (x + 0.18, FLR + 0.8, 0.34), PD, rot=(-0.12, 0, 0.3), bevel=0.0)
    box(C, "uaz_int_rear_frame", (1.8, 0.34, 0.5), (0.0, FLR + 0.17, 0.55), PD, bevel=0.02)
    # плафон и обивка потолка
    box(C, "uaz_int_headliner", (2 * (W0 - 0.2), 0.012, 2.0), (0.0, 1.97, 1.0), mat("cab_headliner", (0.6, 0.6, 0.58), 0.95), bevel=0.004)
    cyl(C, "uaz_int_dome", 0.08, 0.02, (0.0, 1.955, 1.0), mat("cab_dome", (0.95, 0.95, 0.9), 0.3, emission=(0.6, 0.6, 0.5)), 'y', 32, 0.008)
    return (W0 - 0.48, FLR + 0.34, 1.5)
