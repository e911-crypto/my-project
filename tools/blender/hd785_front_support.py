"""Komatsu HD785-7 — передние опоры палубы и кабины J3220 (L.H. 561-85-8B310, R.H. 561-54-87560) с фарами и креплением кабины.

Каталог LinkOne (вариант машины — аудит audit_hd785.md, фото заказчика 1_front: LED-фары, наклонная лестница):
  J3220-111001 (рис. 449) — опора L.H. с LED-фарами, 37 позиций;  J3220-111010 (рис. 466) — опора R.H. с LED-фарами, 46 позиций;
  J3220-061002 (рис. 450) — противотуманка и датчик VHMS слева;  J3220-061003 (рис. 451) — опора кабины на стойке рамы и 11 болтов
  опоры L.H. к раме;  J3220-061011 (рис. 467) — 5 болтов опоры R.H. к раме.
Таблица размеров — docs/measure/front_support_J3220.md (каждая константа ниже ссылается на её строку).

Опора — сварной короб: внутренний торец (фланец) привёрнут к наружной полке головы стойки площадки рамы (hd785_frame: полка
x 1,438…1,45, за ней блок головы x 1,33…1,438 — резьба болтов в блоке); передняя грань наклонена как стойка (11,5°), внизу —
карман фар (дно — съёмная крышка на 4 болтах снизу, на ней кронштейн фар на 3 резинометаллических подушках); задняя грань
скошена, в ней люк под крышкой (доступ к болтам фланца); снаружи на торце — указатель поворота с линзами вперёд и назад; над
карманом у наружного края — короб противотуманки. На верху опоры L.H. — площадка с вязкой опорой переднего наружного угла
кабины, на верхней плите стойки рамы L.H. — вязкая опора переднего внутреннего угла (J3220-061003).

Оси машины: x — влево (+), y — вверх от грунта, z — вперёд; в Blender X = x, Y = −z, Z = y (hd785_frame._bl).
Запуск отдельно (проба):  PYTHONPATH=<scratchpad>/bpy_site python3 tools/blender/hd785_front_support.py -- <папка>
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector
import hd785_frame as F
import hd785_fastener as FST
from hd785_frame import _bl, _prism_zy, _prism_uv, _prism_xz, _circ, _rev

STEEL, RUBBER, GLASS, ALU, PLASTIC = 7850.0, 1150.0, 2500.0, 2700.0, 1200.0

# ---- короб опоры (docs/measure/front_support_J3220.md, «Таблица») ----
X_I = 1.45                     # внутренний торец = наружная грань полки стойки рамы  [строка «Внутренний торец»]
X_O = 2.674                    # наружный торец  [«Наружный торец», чертёж вид спереди]
Y_T, Y_B = 2.99, 2.36          # верх / низ короба  [«Верх короба», «Низ короба»]
T = 0.009                      # листы короба — ОЦЕНКА  [«Листы короба»]
FL = {1: 0.022, -1: 0.016}     # фланец: L.H. 22 мм (болты М22×70), R.H. 16 мм (М22×55) — ОЦЕНКА по длине болтов и заходу резьбы ≥ 1 d
CH = 0.06                      # скос наружного нижнего угла  [«Скос наружного нижнего угла»]
POCK = (2.09, 2.64, 2.43, 2.62, 0.16)     # карман фар: x0, x1, низ, верх, глубина  [«Карман фар»]
PW = 0.006                     # стенки кармана — ОЦЕНКА
FOG = (2.46, 2.73, 0.17, 0.15, 0.15)      # короб противотуманки: x, y центра, ширина, высота, вынос  [«Короб противотуманки»]
FOG_M, FOG_B = 0.03, (0.10, 0.045)        # поле фланца короба за стенками и болты М12 на боковых полосах (dx, dy) — ОЦЕНКА
PAD = (2.55, 4.365, 0.20)      # площадка опоры кабины L.H.: x, z центра, сторона квадрата (плита 30 мм)  [«Площадка опоры кабины»]
PL2_X = (2.23, 2.47)            # болты пластины 569-54-81391 на заднем листе L.H. (y 2,90) — ОЦЕНКА места
CV_X, CV_Y = 2.62, (2.65, 2.845)   # крышка жгута противотуманки R.H. 561-85-81360: ось x и болты М10×40 по y — ОЦЕНКА
TL_B = 0.055                   # болты лапы указателя поворота М10×16: ± 55 мм от центра по y (лапа на наружной стенке кармана) — ОЦЕНКА
BR_X1 = 2.55                   # наружный край кронштейна фар — ОЦЕНКА
POST_MOUNT = (1.325, 4.365)    # опора кабины на стойке рамы: x, z  [«Опора кабины на стойке рамы»]; 21.12.2026: x 1,225 → 1,325 — по середине
                               # верхней плиты стойки после переноса внутренней полки на 1,20 (hd785_frame.POST_XI), место — ОЦЕНКА
Y_MNT = F.POST_TOP             # посадка вязких опор кабины = верх стойки рамы = низ палубы 3,02 (hd785_frame.POST_TOP)
DECK_PADS = ((2.50, 4.38), (1.58, 4.38))   # R.H. (x по модулю): площадки 30 мм с резьбой М20 под болты платформ палубы
                                           # 086004A (hd785_deck.M20_O / M20_I; docs/measure/deck_R_L3100.md) — ОЦЕНКА
DECK_POST = (-1.30, 4.38)                  # резьба М20 в плите стойки R.H. под болт платформы 561-98-8A140


def zF(y):
    """Наружная поверхность передней грани (наклон как у стойки рамы)  [«Передняя грань»]."""
    return 4.465 + 0.2 * (Y_T - y)


def zR(y):
    """Наружная поверхность задней грани  [«Задняя грань»]."""
    return 4.00 + 0.36 * (Y_T - y) / (Y_T - Y_B)


EV_F = Vector((0.0, 1.0, -0.2)).normalized()        # вверх по передней грани
N_F = Vector((0.0, 0.2, 1.0)).normalized()          # наружная нормаль передней грани
EV_R = Vector((0.0, 0.63, -0.36)).normalized()      # вверх по задней грани
N_R = Vector((0.0, 0.36, 0.63)).normalized()        # нормаль задней грани внутрь короба (вперёд)
KF = 1.0 / N_F.z                                    # горизонтальная толщина наклонного листа на 1 м нормальной


def zFi(y, t=T):
    return zF(y) - t * KF


def zPB(y):
    """Лицевая поверхность задней стенки кармана (параллельна передней грани)."""
    return zF(y) - POCK[4]


def bolt_rows(sx):
    """Болты фланца к голове стойки рамы (z, y): L.H. 11 (J3220-061003 поз. 7), R.H. 5 (J3220-061011). Раскладка — ОЦЕНКА:
    два ряда вдоль передней грани (zF − 0,045 и zF − 0,15) по высоте блока головы y 2,44…2,86; центральный болт — в отверстии
    полки (4,43; 2,64), уже существующем в раме (hd785_frame, отверстия fh)."""
    if sx > 0:
        ys = (2.50, 2.585, 2.67, 2.755, 2.83)
        pts = [(zF(y) - dz, y) for y in ys for dz in (0.045, 0.15)]
        pts.append((4.43, 2.64))
    else:
        pts = [(zF(y) - dz, y) for y in (2.50, 2.83) for dz in (0.045, 0.15)] + [(4.43, 2.64)]
    return pts


# ---------------------------------------------------------------- геометрические помощники
def hexa(bm, P):
    """Выпуклое тело по 8 точкам (машинные): низ P[0..3], верх P[4..7] в том же порядке обхода."""
    v = [bm.verts.new(_bl(p)) for p in P]
    fs = [bm.faces.new((v[0], v[1], v[2], v[3])), bm.faces.new((v[7], v[6], v[5], v[4]))]
    for k in range(4):
        fs.append(bm.faces.new((v[k], v[4 + k], v[4 + (k + 1) % 4], v[(k + 1) % 4])))
    bmesh.ops.recalc_face_normals(bm, faces=fs)


def box(bm, x0, x1, y0, y1, z0, z1):
    hexa(bm, [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)])


def rev(bm, p, a, prof, n=32):
    _rev(bm, p, a, prof, n)


def rrect(cx, cy, w, h, r, n=4):
    """Прямоугольник со скруглёнными углами (контур против часовой)."""
    out = []
    for qx, qy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        ox, oy = cx + qx * (w / 2 - r), cy + qy * (h / 2 - r)
        for k in range(n + 1):
            t = math.radians(a0 + 90.0 * k / n)
            out.append((ox + r * math.cos(t), oy + r * math.sin(t)))
    return out


def mirror_bm(bm):
    """Зеркало сетки по x (опора R.H. — зеркальна L.H. по контуру листов; крепёж строится на месте, не зеркалится)."""
    bmesh.ops.scale(bm, vec=(-1.0, 1.0, 1.0), verts=bm.verts[:])
    bmesh.ops.reverse_faces(bm, faces=bm.faces[:])


def obj(coll, M, name, bm, mat, rho, sx=1, mirror=False):
    if mirror and sx < 0:
        mirror_bm(bm)
    return F._obj(coll, M, name, bm, mat, rho, True)


def fasten(coll, M, label, pn, fig, fn, n=1):
    bm = bmesh.new()
    fn(bm)
    return F._obj(coll, M, "%s@%s@%s" % (label, pn, fig), bm, "zinc", STEEL, True)


def bolt_w(coll, M, fig, bpn, wpn, d, L, p, a, wt=0.003, wd=None):
    """Болт с шайбой: p — опорная плоскость (поверхность детали под шайбой), a — наружу (от детали к головке)."""
    a = Vector(a).normalized(); p = Vector(p)
    out = []
    if wpn:
        bmw = bmesh.new(); FST.ring_washer(bmw, p, a, d / 2 + 0.001, (wd or 2 * d) / 2, wt, conv=_bl)
        out.append(F._obj(coll, M, "washer@%s@%s" % (wpn, fig), bmw, "zinc", STEEL, True))
        p = p + a * wt
    bmb = bmesh.new(); FST.bolt(bmb, p, a, d, L, conv=_bl)
    out.append(F._obj(coll, M, "bolt@%s@%s" % (bpn, fig), bmb, "zinc", STEEL, True))
    return out


# ---------------------------------------------------------------- сварной короб
def support_weldment(coll, M, sx):
    """Опора 561-85-8B310 (L.H., J3220-111001 поз. 1) / 561-54-87560 (R.H., J3220-111010 поз. 1): все листы — одна сварная деталь."""
    fl = FL[sx]
    xi = X_I + fl
    x0p, x1p, yp0, yp1, dp = POCK
    bm = bmesh.new()
    sec = [(zR(Y_T), Y_T), (zR(Y_B), Y_B), (zF(Y_B), Y_B), (zF(Y_T), Y_T)]
    # 1. фланец: отверстия болтов Ø24 (М22) и проход жгутов Ø100 за стойкой (z < 4,28 — в открытый тыл швеллера стойки)
    holes = [_circ(z, y, 0.012, 16)[::-1] for z, y in bolt_rows(sx)] + [_circ(4.20, 2.84, 0.05, 24)[::-1]]
    _prism_zy(bm, sec, X_I, xi, holes)
    # 2. наружный торец (над скосом), окно под корпус указателя поворота (линзы вперёд и назад — фонарь сквозь торец)
    yc = Y_B + CH
    tl = turn_lamp_pos()
    _prism_zy(bm, [(zR(Y_T), Y_T), (zR(yc), yc), (zF(yc), yc), (zF(Y_T), Y_T)], X_O - T, X_O)
    # 3. верхний лист; L.H. — отверстие под банку вязкой опоры кабины
    hl = ([_circ(PAD[0], PAD[1], 0.066, 32)[::-1]] + [_circ(PAD[0] + dx, PAD[1] + dz, 0.00875, 12)[::-1] for dx in (-0.055, 0.055) for dz in (-0.055, 0.055)]) if sx > 0 \
        else [_circ(px, pz, 0.00875, 12)[::-1] for px, pz in DECK_PADS]          # R.H.: резьба М20 насквозь под болты палубы
    _prism_xz(bm, [(xi, zR(Y_T)), (xi, zF(Y_T)), (X_O, zF(Y_T)), (X_O, zR(Y_T))][::-1], Y_T - T, Y_T, hl)
    # 4. нижний лист с вырезом под карманом (снизу открыт доступ к болтам крышки кармана)
    zpb = zPB(Y_B) - PW * KF
    _prism_xz(bm, [(xi, zR(Y_B)), (X_O - CH, zR(Y_B)), (X_O - CH, zF(Y_B)), (x1p + PW, zF(Y_B)), (x1p + PW, zpb),
                   (x0p - PW, zpb), (x0p - PW, zF(Y_B)), (xi, zF(Y_B))][::-1], Y_B, Y_B + T)
    # 5. скос наружного нижнего угла (лист между нижним листом и торцом)
    hexa(bm, [(X_O - CH, Y_B, zR(Y_B)), (X_O - CH, Y_B, zF(Y_B)), (X_O, yc, zF(yc)), (X_O, yc, zR(yc)),
              (X_O - CH - 0.006, Y_B + T * 1.4, zR(Y_B) - 0.0), (X_O - CH - 0.006, Y_B + T * 1.4, zFi(Y_B)),
              (X_O - T, yc + T * 0.4, zFi(yc)), (X_O - T, yc + T * 0.4, zR(yc) + T * 0.5)])
    # 6. передний лист: окно кармана, 4 отверстия болтов короба противотуманки, проход жгута фары Ø30
    y0f, y1f = Y_B + T, Y_T - T
    o = Vector((0.0, y0f, zF(y0f)))
    vv = lambda y: (y - y0f) / EV_F.y
    fx, fy, fw, fh, fd = FOG
    fh_holes = [_circ(fx + dx, vv(fy + dy), 0.007, 12)[::-1] for dx in (-FOG_B[0], FOG_B[0]) for dy in (-FOG_B[1], FOG_B[1])]
    _prism_uv(bm, o, (1, 0, 0), EV_F, -N_F, [(xi, 0.0), (X_O - T, 0.0), (X_O - T, vv(y1f)), (xi, vv(y1f))], T,
              [[(x0p, vv(yp0)), (x0p, vv(yp1)), (x1p, vv(yp1)), (x1p, vv(yp0))]] + fh_holes + [_circ(fx, vv(fy), 0.015, 16)[::-1]]
              + ([_circ(CV_X, vv(yy), 0.0055, 12)[::-1] for yy in CV_Y] + [_circ(RH_ENTRY[0], vv(RH_ENTRY[1]), 0.008, 12)[::-1]] if sx < 0 else []))
    # 7. задний лист: люк доступа к болтам фланца (под крышку 561-54-86910 / 86920) и 2 отверстия её болтов
    y0r = Y_B + T
    orr = Vector((0.0, y0r, zR(y0r)))
    vr = lambda y: (y - y0r) / EV_R.y
    hatch = (1.70, vr(2.70), 0.16, 0.12)
    _prism_uv(bm, orr, (1, 0, 0), EV_R, N_R, [(xi, 0.0), (X_O - T, 0.0), (X_O - T, vr(Y_T - T)), (xi, vr(Y_T - T))], T,
              [rrect(hatch[0], hatch[1], hatch[2], hatch[3], 0.015)] + [_circ(hatch[0] + dx, hatch[1], 0.0055, 12)[::-1] for dx in (-0.115, 0.115)]
              + ([_circ(x, vr(2.90), 0.00425, 12)[::-1] for x in PL2_X] if sx > 0 else [])     # резьба М10 под болты пластины 569-54-81391
              + [_circ(p_.x, vr(p_.y - N_R.y * T), 0.00425, 12)[::-1] for p_, n_ in clip_bosses(sx)[len(CLIP_I):len(CLIP_I) + len(CLAMP_I)]])   # болты хомутов М10×20 заходят в лист
    # 8. карман фар: верхняя, задняя и боковые стенки 6 мм (до нижнего листа)
    _prism_xz(bm, [(x0p - PW, zPB(yp1) - PW * KF), (x0p - PW, zFi(yp1)), (x1p + PW, zFi(yp1)), (x1p + PW, zPB(yp1) - PW * KF)][::-1], yp1, yp1 + PW)
    ob = Vector((0.0, Y_B, zPB(Y_B)))
    _prism_uv(bm, ob, (1, 0, 0), EV_F, -N_F, [(x0p - PW, 0.0), (x1p + PW, 0.0), (x1p + PW, (yp1 + PW - Y_B) / EV_F.y), (x0p - PW, (yp1 + PW - Y_B) / EV_F.y)], PW,
              [_circ(POCK_HOLE[0], (POCK_HOLE[1] - Y_B) / EV_F.y, 0.010, 16)[::-1]])                 # втулка жгута фар
    tl = turn_lamp_pos()
    for xa, xb in ((x0p - PW, x0p), (x1p, x1p + PW)):
        _prism_zy(bm, [(zPB(Y_B), Y_B), (zFi(Y_B), Y_B), (zFi(yp1), yp1), (zPB(yp1), yp1)], xa, xb,
                  [_circ(tl[2], tl[1] + dy, 0.0055, 12)[::-1] for dy in (-TL_B, TL_B)] if xa > x0p else [])   # наружная стенка — болты лапы указателя
    # 9. бруски под болты крышки кармана (резьба М12 насквозь, 25 мм) — вдоль боковых стенок
    for xa, xb in ((x0p, x0p + 0.025), (x1p - 0.025, x1p)):
        za, zb = zPB(yp0) + 0.004, zFi(yp0) - 0.004
        _prism_xz(bm, [(xa, za), (xa, zb), (xb, zb), (xb, za)][::-1], yp0 + 0.006, yp0 + 0.031,
                  [_circ((xa + xb) / 2, za + (zb - za) * f, 0.0051, 12)[::-1] for f in (0.25, 0.75)])
    # 10. площадка вязкой опоры кабины (только L.H.): плита 30 мм на верхнем листе, верх — посадка опоры Y_MNT = верх стойки
    #     рамы (3,02); отверстие Ø130 под банку опоры, резьба М20 (сверло Ø17,5) сквозь плиту и верхний лист
    if sx > 0:
        px, pz, ps = PAD
        h2 = ps / 2
        _prism_xz(bm, [(px - h2, pz - h2), (px - h2, pz + h2), (px + h2, pz + h2), (px + h2, pz - h2)][::-1], Y_T, Y_MNT,
                  [_circ(px, pz, 0.066, 32)[::-1]] + [_circ(px + dx, pz + dz, 0.00875, 12)[::-1] for dx in (-0.055, 0.055) for dz in (-0.055, 0.055)])
    # 10б. площадки под болты М20×45 платформ палубы (только R.H.): 0,10 × 0,10 × 30 мм, верх = низ палубы 3,02, резьба насквозь
    if sx < 0:
        for px, pz in DECK_PADS:
            _prism_xz(bm, [(px - 0.05, pz - 0.05), (px - 0.05, pz + 0.05), (px + 0.05, pz + 0.05), (px + 0.05, pz - 0.05)][::-1], Y_T, Y_MNT,
                      [_circ(px, pz, 0.00875, 12)[::-1]])
    # 11а. приварные гайки М10 за наружной стенкой кармана — под болты лапы указателя поворота (строятся до зеркала: x > 0)
    for dy in (-TL_B, TL_B):
        rev(bm, Vector((x1p + PW, tl[1] + dy, tl[2])), (1, 0, 0), [(0.0042, 0.0), (0.0092, 0.0), (0.0092, 0.008), (0.0042, 0.008)], 6)
    # 12. бобышки Ø20 × 14 с резьбой М10 под скобы и хомуты жгутов
    for p0, n in clip_bosses(sx):
        rev(bm, p0 - n * 0.0005, n, [(0.00425, 0.0), (0.010, 0.0), (0.010, BOSS_H + 0.0005), (0.00425, BOSS_H + 0.0005)], 20)
    pn = "561-85-8B310" if sx > 0 else "561-54-87560"
    fig = "J3220-111001" if sx > 0 else "J3220-111010"
    if sx < 0:
        mirror_bm(bm)                       # листы — зеркально; приварные гайки строятся уже на месте (правая резьба)
    # 11. приварные гайки М12 за передним листом — под болты короба противотуманки
    for dx in (-FOG_B[0], FOG_B[0]):
        for dy in (-FOG_B[1], FOG_B[1]):
            FST.nut(bm, Vector((sx * (fx + dx), fy + dy, zF(fy + dy))) - N_F * T, -N_F, 0.012, 0.010, conv=_bl)   # соосно болту (по нормали листа)
    if sx < 0:
        for yy in CV_Y:                     # приварные гайки М10 под болты крышки жгута 561-85-81360
            FST.nut(bm, Vector((sx * CV_X, yy, zF(yy))) - N_F * T, -N_F, 0.010, 0.008, conv=_bl)
    return obj(coll, M, "support@%s@%s" % (pn, fig), bm, "yellow", STEEL, sx, mirror=False)


def turn_lamp_pos():
    """Указатель поворота 23B-06-42460: в кармане фар у наружного края, линзой вперёд (фото 1_front и IMG_1591: красно-оранжевый
    фонарь в ряду с фарами, крайний снаружи); лапа — на наружной стенке кармана. Центр корпуса (x, y, z) — ОЦЕНКА.
    Было (19.12.2026, первая постановка): на наружном торце опоры — по фото не так."""
    y = 2.55
    return (POCK[1] - 0.004 - 0.0325, y, zF(y) - T * KF - 0.075)


# ---------------------------------------------------------------- фары и короба
def work_lamp(bm, c, w, h, d, led=False):
    """Фара с основанием-лапой (центр корпуса c, ширина w по x, высота h, глубина d по z): корпус со скруглением, утопленное
    стекло спереди; у LED — рёбра радиатора сзади; лапа — U-скоба с шпилькой М12 вниз."""
    cx, cy, cz = c
    prof = rrect(cx, cy, w, h, min(w, h) * 0.18, 4)
    _prism_uv(bm, Vector((0.0, 0.0, cz - d / 2)), (1, 0, 0), (0, 1, 0), (0, 0, 1), prof, d * (0.72 if led else 0.85))
    # ободок стекла
    _prism_uv(bm, Vector((0.0, 0.0, cz + d / 2 - 0.012)), (1, 0, 0), (0, 1, 0), (0, 0, 1), rrect(cx, cy, w * 0.98, h * 0.98, min(w, h) * 0.16, 4), 0.012,
              [rrect(cx, cy, w * 0.84, h * 0.80, min(w, h) * 0.12, 4)[::-1]])
    if led:
        for k in range(7):
            xk = cx - w * 0.4 + k * w * 0.8 / 6
            box(bm, xk - 0.002, xk + 0.002, cy - h * 0.42, cy + h * 0.42, cz - d / 2 - 0.022, cz - d / 2 + 0.001)
    # лапа: скоба под корпусом и шпилька
    box(bm, cx - 0.03, cx + 0.03, cy - h / 2 - 0.035, cy - h / 2 - 0.029, cz - 0.03, cz + 0.03)
    for sxx in (-1, 1):
        box(bm, cx + sxx * 0.03 - (0.006 if sxx > 0 else 0), cx + sxx * 0.03 + (0 if sxx > 0 else 0.006), cy - h / 2 - 0.035, cy - h / 2 + 0.001, cz - 0.03, cz + 0.03)


def lens(bm, c, w, h, z0, t=0.008):
    cx, cy, _ = c
    _prism_uv(bm, Vector((0.0, 0.0, z0)), (1, 0, 0), (0, 1, 0), (0, 0, 1), rrect(cx, cy, w * 0.84, h * 0.80, min(w, h) * 0.12, 4), t)


def lamps(coll, M, sx):
    """Карман: крышка-дно, кронштейн фар на 3 подушках, фара и LED-фара; указатель поворота на торце; противотуманка в коробе."""
    out = []
    fig = "J3220-111001" if sx > 0 else "J3220-111010"
    x0p, x1p, yp0, yp1, dp = POCK
    X = lambda x: sx * x
    # --- крышка-дно кармана 561-86-8A970 / 561-86-8A980: лист 6 мм, 4 отв. Ø13, 2 отв. Ø36 под колпачки, 3 бобышки Ø28×15 с резьбой М12
    zc0, zc1 = zPB(yp0) + 0.001, zFi(yp0) - 0.001
    xbr1 = BR_X1                                          # кронштейн фар — только под фарами (у наружного края — указатель поворота)
    cus = [(x0p + 0.045, zc0 + 0.035), (xbr1 - 0.035, zc0 + 0.035), ((x0p + xbr1) / 2, zc1 - 0.03)]
    bolts = [((xa + xb) / 2, zc0 + 0.003 + (zc1 - zc0 - 0.006) * f) for xa, xb in ((x0p, x0p + 0.025), (x1p - 0.025, x1p)) for f in (0.25, 0.75)]
    caps = [(x0p + 0.16, (zc0 + zc1) / 2), (x1p - 0.16, (zc0 + zc1) / 2)]
    bm = bmesh.new()
    poly = [(X(x0p + 0.001), zc0), (X(x0p + 0.001), zc1), (X(x1p - 0.001), zc1), (X(x1p - 0.001), zc0)]
    if sx < 0: poly = poly[::-1]
    _prism_xz(bm, poly[::-1], yp0, yp0 + 0.006, [_circ(X(x), z, 0.0065, 12)[::-1] for x, z in bolts] + [_circ(X(x), z, 0.018, 20)[::-1] for x, z in caps])
    for x, z in cus:
        rev(bm, Vector((X(x), yp0 + 0.006, z)), (0, 1, 0), [(0.0051, 0.0), (0.014, 0.0), (0.014, 0.015), (0.0051, 0.015)], 24)
    out.append(F._obj(coll, M, "cover@%s@%s" % ("561-86-8A970" if sx > 0 else "561-86-8A980", fig), bm, "yellow", STEEL, True))
    for x, z in bolts:
        out += bolt_w(coll, M, fig, "01010-81230", "01643-31232", 0.012, 0.030, (X(x), yp0, z), (0, -1, 0), 0.003, 0.024)
    for x, z in caps:
        bm = bmesh.new(); rev(bm, Vector((X(x), yp0 - 0.003, z)), (0, 1, 0), [(0.0001, 0.0), (0.021, 0.0), (0.021, 0.003), (0.017, 0.003), (0.0175, 0.008), (0.0001, 0.008)], 24)
        out.append(F._obj(coll, M, "cap@09415-03614@%s" % fig, bm, "rubber", RUBBER, True))
    # --- подушки (13 / 10 и 14 / 11), шайбы 15 / 12 (×2), втулка 16 / 13, болт 17 / 14 М12×50, шайба 18 / 15
    yb = yp0 + 0.006 + 0.015
    ybr = yb + 0.003 + 0.010                              # низ кронштейна фар
    for x, z in cus:
        p = Vector((X(x), yb, z))
        bm = bmesh.new(); FST.ring_washer(bm, p, (0, 1, 0), 0.0065, 0.019, 0.003, conv=_bl); out.append(F._obj(coll, M, "washer@419-43-17920@%s" % fig, bm, "zinc", STEEL, True))
        bm = bmesh.new(); rev(bm, Vector((X(x), yb + 0.003, z)), (0, 1, 0), [(0.0081, 0.0), (0.017, 0.0), (0.017, 0.010), (0.0081, 0.010)], 24)
        out.append(F._obj(coll, M, "cushion@419-43-17930@%s" % fig, bm, "rubber", RUBBER, True))
        bm = bmesh.new(); rev(bm, Vector((X(x), ybr, z)), (0, 1, 0), [(0.0081, 0.0), (0.0099, 0.0), (0.0099, 0.006), (0.017, 0.006), (0.017, 0.016), (0.0081, 0.016)], 24)
        out.append(F._obj(coll, M, "cushion@415-64-13130@%s" % fig, bm, "rubber", RUBBER, True))
        bm = bmesh.new(); rev(bm, Vector((X(x), yb + 0.003, z)), (0, 1, 0), [(0.0063, 0.0), (0.008, 0.0), (0.008, ybr + 0.016 - yb - 0.003), (0.0063, ybr + 0.016 - yb - 0.003)], 24)   # втулка — между шайбами 15 (упор при затяжке)
        out.append(F._obj(coll, M, "spacer@417-54-13470@%s" % fig, bm, "steel", STEEL, True))
        bm = bmesh.new(); FST.ring_washer(bm, Vector((X(x), ybr + 0.016, z)), (0, 1, 0), 0.0065, 0.019, 0.003, conv=_bl); out.append(F._obj(coll, M, "washer@419-43-17920@%s" % fig, bm, "zinc", STEEL, True))
        out += bolt_w(coll, M, fig, "01010-81250", "01643-31232", 0.012, 0.050, (X(x), ybr + 0.019, z), (0, 1, 0), 0.0023, 0.024)
    # --- кронштейн фар 561-86-8A950 / 561-86-8A960: лист 6 мм с отбортовкой сзади, отверстия под подушки Ø20 и шпильки фар Ø13
    xl1, xl2 = x0p + 0.135, x0p + 0.375                   # фара 19/16 (галоген) и LED 20/17
    zl = (zc0 + zc1) / 2 + 0.008
    bm = bmesh.new()
    poly = [(X(x0p + 0.012), zc0 + 0.004), (X(x0p + 0.012), zc1 - 0.004), (X(xbr1), zc1 - 0.004), (X(xbr1), zc0 + 0.004)]
    if sx < 0: poly = poly[::-1]
    _prism_xz(bm, poly[::-1], ybr, ybr + 0.006, [_circ(X(x), z, 0.0100, 16)[::-1] for x, z in cus] + [_circ(X(x), zl, 0.0065, 12)[::-1] for x in (xl1, xl2)])
    box(bm, min(X(x0p + 0.012), X(xbr1)), max(X(x0p + 0.012), X(xbr1)), ybr, ybr + 0.05, zc0 + 0.004, zc0 + 0.010)
    out.append(F._obj(coll, M, "bracket@%s@%s" % ("561-86-8A950" if sx > 0 else "561-86-8A960", fig), bm, "black", STEEL, True))
    # --- фары
    yl = ybr + 0.006
    for x, pn, w, h, d, led in ((xl1, "561-06-83380", 0.17, 0.10, 0.10, False), (xl2, "561-06-83370", 0.115, 0.10, 0.085, True)):
        c = (X(x), yl + 0.035 + h / 2, zl + 0.005)
        bm = bmesh.new(); work_lamp(bm, c, w, h, d, led)
        FST.stud(bm, Vector((X(x), yl + 0.001, zl)), (0, -1, 0), 0.012, 0.024, conv=_bl)
        tw = 0.0023 if (sx > 0 and pn == "561-06-83380") else 0.0
        FST.nut(bm, Vector((X(x), ybr - tw, zl)), (0, -1, 0), 0.012, conv=_bl)
        out.append(F._obj(coll, M, "lamp_assembly@%s@%s" % (pn, fig), bm, "black", ALU, True))
        if tw:                                  # шайба 01643-31445 (J3220-111001 поз. 31) — под гайку шпильки фары 19, ОЦЕНКА места
            bmw = bmesh.new(); FST.ring_washer(bmw, Vector((X(x), ybr - tw, zl)), (0, 1, 0), 0.0075, 0.014, tw, conv=_bl)
            out.append(F._obj(coll, M, "washer@01643-31445@%s" % fig, bmw, "zinc", STEEL, True))
        bm = bmesh.new(); lens(bm, c, w, h, c[2] + d / 2 - 0.010, 0.006)
        out.append(F._obj(coll, M, "lamp_lens@%s@%s" % (pn, fig), bm, "light", GLASS, True))
    # --- указатель поворота 23B-06-42460 на наружном торце (линзы оранжевые вперёд 41G-06-13210 и назад 41G-06-13220)
    tx, ty, tz = turn_lamp_pos()
    xs = lambda a_, b_: sorted((X(a_), X(b_)))
    xw = POCK[1]                                           # внутренняя грань наружной стенки кармана
    bm = bmesh.new()
    box(bm, *xs(xw - 0.003, xw), ty - TL_B - 0.012, ty + TL_B + 0.012, tz - 0.03, tz + 0.03)                 # лапа 3 мм на стенке
    box(bm, *xs(tx - 0.0325, xw - 0.003), ty - 0.035, ty + 0.035, tz - 0.06, tz + 0.06)                     # корпус
    out.append(F._obj(coll, M, "lamp_assembly@23B-06-42460@%s" % fig, bm, "black", PLASTIC, True))
    F._drill(out[-1], [(Vector((X(xw - 0.003), ty + dy, tz)), Vector((sx, 0, 0)), 0.0055, 0.0035) for dy in (-TL_B, TL_B)])
    for zz, pn in ((tz + 0.06, "41G-06-13210"), (tz - 0.066, "41G-06-13220")):
        bm = bmesh.new(); box(bm, *xs(tx - 0.027, tx + 0.027), ty - 0.029, ty + 0.029, zz, zz + 0.006)
        out.append(F._obj(coll, M, "lens@%s@%s" % (pn, fig), bm, "amber", PLASTIC, True))
    for dy in (-TL_B, TL_B):
        out += bolt_w(coll, M, fig, "01010-81016", "01643-31032", 0.010, 0.016, (X(xw - 0.003), ty + dy, tz), (-sx, 0, 0), 0.002, 0.020)
    # --- противотуманка: короб 561-85-81310 (4 болта М12×20), фара 22T-06-24110 70 Вт, колпачок, втулка, клипса
    fx, fy, fw, fh, fd = FOG
    pfig = "J3220-061002" if sx > 0 else fig
    zf0 = zF(fy)
    bm = bmesh.new()
    o = Vector((0.0, 0.0, 0.0))
    # фланец по передней грани и короб, выступающий вперёд (наклон стенок — по нормали грани)
    base = lambda x, y: Vector((X(x), y, zF(y)))
    for (xa, xb, ya, yb_, t_) in ((fx - fw / 2, fx + fw / 2, fy - fh / 2, fy + fh / 2, 0.005),):
        pass
    m_ = FOG_M
    y0b = fy - fh / 2 - m_
    vb_ = lambda y: (y - y0b) / EV_F.y
    _prism_uv(bm, Vector((0.0, y0b, zF(y0b))), (sx, 0, 0), EV_F, N_F,
              [(fx - fw / 2 - m_, 0.0), (fx + fw / 2 + m_, 0.0), (fx + fw / 2 + m_, vb_(fy + fh / 2 + m_)), (fx - fw / 2 - m_, vb_(fy + fh / 2 + m_))], 0.005,
              [rrect(fx, vb_(fy), fw - 0.009, (fh - 0.009) / EV_F.y, 0.01)] + [_circ(fx + dx, vb_(fy + dy), 0.0065, 12)[::-1] for dx in (-FOG_B[0], FOG_B[0]) for dy in (-FOG_B[1], FOG_B[1])])
    # стенки короба: верх, низ, бока (лист 4,5 мм) вынос fd по нормали
    for side in range(4):
        if side < 2:
            yy = fy - fh / 2 if side == 0 else fy + fh / 2 - 0.0045
            hexa(bm, [Vector((X(fx - fw / 2), yy, zF(yy))), Vector((X(fx + fw / 2), yy, zF(yy))), Vector((X(fx + fw / 2), yy, zF(yy))) + N_F * fd, Vector((X(fx - fw / 2), yy, zF(yy))) + N_F * fd,
                      Vector((X(fx - fw / 2), yy + 0.0045, zF(yy + 0.0045))), Vector((X(fx + fw / 2), yy + 0.0045, zF(yy + 0.0045))),
                      Vector((X(fx + fw / 2), yy + 0.0045, zF(yy + 0.0045))) + N_F * fd, Vector((X(fx - fw / 2), yy + 0.0045, zF(yy + 0.0045))) + N_F * fd])
        else:
            xx = fx - fw / 2 if side == 2 else fx + fw / 2 - 0.0045
            ya, yb2 = fy - fh / 2 + 0.0045, fy + fh / 2 - 0.0045
            pts = []
            for xq in (xx, xx + 0.0045):
                pts.append([Vector((X(xq), ya, zF(ya))), Vector((X(xq), yb2, zF(yb2))), Vector((X(xq), yb2, zF(yb2))) + N_F * fd, Vector((X(xq), ya, zF(ya))) + N_F * fd])
            hexa(bm, pts[0] + pts[1])
    out.append(F._obj(coll, M, "bracket@561-85-81310@%s" % pfig, bm, "yellow", STEEL, True))
    for dx in (-FOG_B[0], FOG_B[0]):
        for dy in (-FOG_B[1], FOG_B[1]):
            p = Vector((X(fx + dx), fy + dy, zF(fy + dy))) + N_F * 0.005
            out += bolt_w(coll, M, pfig, "01010-81220", "01643-31232", 0.012, 0.020, p, N_F, 0.0023, 0.024)
    c = Vector((X(fx), fy, zF(fy))) + N_F * (fd * 0.55)
    bm = bmesh.new(); work_lamp(bm, (c.x, c.y - 0.008, c.z), 0.13, 0.095, 0.09, False)
    out.append(F._obj(coll, M, "lamp@22T-06-24110@%s" % pfig, bm, "black", ALU, True))
    bm = bmesh.new(); lens(bm, (c.x, c.y - 0.008, c.z), 0.13, 0.095, c.z + 0.045 - 0.010, 0.006)
    out.append(F._obj(coll, M, "lamp_lens@22T-06-24110@%s" % pfig, bm, "light", GLASS, True))
    g = Vector((X(fx), fy, zF(fy)))
    bm = bmesh.new(); rev(bm, g + N_F * 0.003, -N_F, [(0.006, 0.0), (0.0185, 0.0), (0.0185, 0.003), (0.0148, 0.003), (0.0148, 0.003 + T),
                                                    (0.0185, 0.003 + T), (0.0185, 0.006 + T), (0.006, 0.006 + T)], 24)   # втулка в отверстии Ø30 листа 9 мм
    out.append(F._obj(coll, M, "grommet@08037-03614@%s" % pfig, bm, "rubber", RUBBER, True))
    return out


# ---------------------------------------------------------------- крышки, датчик, жгуты
def covers_and_harness(coll, M, sx):
    out = []
    fig = "J3220-111001" if sx > 0 else "J3220-111010"
    X = lambda x: sx * x
    # крышка люка в задней грани 561-54-86910 / 86920 (2 болта М10×20)
    y0r = Y_B + T
    vr = lambda y: (y - y0r) / EV_R.y
    hc = Vector((X(1.70), 2.70, zR(2.70)))
    bm = bmesh.new()
    o = Vector((0.0, 2.70, zR(2.70)))
    _prism_uv(bm, o - EV_R * 0.075, (sx, 0, 0), EV_R, -N_R, rrect(1.70, 0.075, 0.27, 0.15, 0.02), 0.0045,
              [_circ(1.70 + dx, 0.075, 0.0055, 12)[::-1] for dx in (-0.115, 0.115)])
    out.append(F._obj(coll, M, "cover@%s@%s" % ("561-54-86910" if sx > 0 else "561-54-86920", fig), bm, "yellow", STEEL, True))
    for dx in (-0.115, 0.115):
        p = Vector((X(1.70 + dx), 2.70, zR(2.70))) - N_R * 0.0045
        out += bolt_w(coll, M, fig, "01010-81020", "01643-31032", 0.010, 0.020, p, -N_R, 0.002, 0.020)
    # гайки под болты крышки — приварены изнутри к заднему листу (часть сварной опоры; здесь отдельно не учитываются)
    if sx > 0:
        # пластина 569-54-81391 на заднем листе у верхней кромки (2 болта М10×25) — ОЦЕНКА места
        bm = bmesh.new()
        _prism_uv(bm, Vector((0.0, 2.90, zR(2.90))), (1, 0, 0), EV_R, -N_R, [(2.20, -0.04), (2.50, -0.04), (2.50, 0.04), (2.20, 0.04)], 0.006,
                  [_circ(2.20 + 0.03, 0.0, 0.0055, 12)[::-1], _circ(2.50 - 0.03, 0.0, 0.0055, 12)[::-1]])
        out.append(F._obj(coll, M, "plate@569-54-81391@%s" % fig, bm, "yellow", STEEL, True))
        for x in PL2_X:
            out += bolt_w(coll, M, fig, "01010-81025", "01643-31032", 0.010, 0.025, Vector((x, 2.90, zR(2.90))) - N_R * 0.006, -N_R, 0.002, 0.020)
        # VHMS: датчик температуры воздуха 7861-93-3520 под крышкой 561-97-8A460 (2 болта М10×60) на нижнем листе — ОЦЕНКА места
        sp = Vector((1.70, Y_B, 4.47))
        bm = bmesh.new(); rev(bm, sp, (0, -1, 0), [(0.0001, 0.0), (0.011, 0.0), (0.011, 0.012), (0.0085, 0.012), (0.0085, 0.045), (0.0001, 0.045)], 24)
        out.append(F._obj(coll, M, "sensor_temperature@7861-93-3520@J3220-061002", bm, "black", STEEL, True))
        bm = bmesh.new()
        box(bm, 1.62, 1.78, Y_B - 0.065, Y_B - 0.062, 4.42, 4.52)
        box(bm, 1.62, 1.623, Y_B - 0.062, Y_B, 4.42, 4.52); box(bm, 1.777, 1.78, Y_B - 0.062, Y_B, 4.42, 4.52)
        out.append(F._obj(coll, M, "cover@561-97-8A460@J3220-061002", bm, "yellow", STEEL, True))
        for x in (1.635, 1.765):
            out += bolt_w(coll, M, "J3220-061002", "01010-81060", "01643-31032", 0.010, 0.060, Vector((x, Y_B - 0.065, 4.47)), (0, -1, 0), 0.002, 0.020)
    else:
        # крышка жгута противотуманки 561-85-81360 (2 болта М10×40): П-образный кожух вдоль передней грани у наружного края, от
        # кармана вверх до короба противотуманки; лапки сверху и снизу с отверстиями — ОЦЕНКА по рис. 466 вид B
        bm = bmesh.new()
        y0c, y1c = CV_Y[0] - 0.015, CV_Y[1] + 0.015
        oc = Vector((0.0, y0c, zF(y0c)))
        Lc = (y1c - y0c) / EV_F.y
        vc = lambda y: (y - y0c) / EV_F.y
        hw = 0.035
        # лапки 3 мм на грани (с отверстиями) и кожух: стенки 3 мм, высота 0,03 над гранью
        _prism_uv(bm, oc, (-1, 0, 0), EV_F, N_F, [(CV_X - hw, 0.0), (CV_X + hw, 0.0), (CV_X + hw, vc(CV_Y[0]) + 0.012), (CV_X - hw, vc(CV_Y[0]) + 0.012)], 0.003,
                  [_circ(CV_X, vc(CV_Y[0]), 0.0055, 12)[::-1]])
        _prism_uv(bm, oc, (-1, 0, 0), EV_F, N_F, [(CV_X - hw, vc(CV_Y[1]) - 0.012), (CV_X + hw, vc(CV_Y[1]) - 0.012), (CV_X + hw, Lc), (CV_X - hw, Lc)], 0.003,
                  [_circ(CV_X, vc(CV_Y[1]), 0.0055, 12)[::-1]])
        _prism_uv(bm, oc + N_F * 0.027, (-1, 0, 0), EV_F, N_F, [(CV_X - hw, vc(CV_Y[0]) + 0.012), (CV_X + hw, vc(CV_Y[0]) + 0.012), (CV_X + hw, vc(CV_Y[1]) - 0.012), (CV_X - hw, vc(CV_Y[1]) - 0.012)], 0.003)
        for xw in (CV_X - hw, CV_X + hw - 0.003):
            _prism_uv(bm, oc, (-1, 0, 0), EV_F, N_F, [(xw, vc(CV_Y[0]) + 0.012), (xw + 0.003, vc(CV_Y[0]) + 0.012), (xw + 0.003, vc(CV_Y[1]) - 0.012), (xw, vc(CV_Y[1]) - 0.012)], 0.027)
        out.append(F._obj(coll, M, "cover@561-85-81360@%s" % fig, bm, "yellow", STEEL, True))
        for yy in CV_Y:
            p = Vector((-CV_X, yy, zF(yy))) + N_F * 0.003
            out += bolt_w(coll, M, fig, "01010-81040", "01643-31032", 0.010, 0.040, p, N_F, 0.002, 0.020)
    out += harness_system(coll, M, sx)
    return out



# ---------------------------------------------------------------- жгуты (J3220-111001 поз. 22…31, 111010 поз. 19…34, 061002 поз. 9…13)
# Трасса — по внутренней поверхности заднего листа короба (ОЦЕНКА: на рисунках жгуты внутри короба показаны штрихом без привязки):
# от прохода во фланце (4,20; 2,84) вдоль заднего листа к наружному концу, оттуда ветви: в карман через втулку в задней стенке
# кармана (фары 19/16 и 20/17), к торцу (указатель 21/18), вперёд к противотуманке. Крепление — 5 скоб 04434-51010 и 3 хомута
# 08053-01510 на приварных бобышках заднего листа (резьба М10), 4 стяжки 08034-20519 между ними.
ROUTE = [(1.53, 2.845), (1.62, 2.845), (1.71, 2.845), (1.80, 2.845), (1.89, 2.845), (1.98, 2.845), (2.07, 2.84), (2.16, 2.83),
         (2.25, 2.80), (2.33, 2.77), (2.40, 2.74), (2.48, 2.70), (2.52, 2.675), (2.57, 2.645)]
CLIP_I = [1, 3, 5, 7, 9]          # скобы 04434-51010 (индексы точек ROUTE)
CLAMP_I = [10, 11, 12]            # хомуты 08053-01510
BAND_I = [2, 4, 6, 8]             # стяжки 08034-20519
POCK_HOLE = (2.35, 2.58)          # втулка жгута в задней стенке кармана (Ø20)
FOG_CLIP = (2.30, 2.73)           # хомут 08053-01510 жгута противотуманки на переднем листе изнутри
RH_CLIPS = [(2.56, 2.83), (2.40, 2.83)]   # R.H.: скобы 04434-50810 жгута 561-84-86440 на переднем листе изнутри
RH_ENTRY = (2.62, 2.75)           # R.H.: проход жгута противотуманки из кожуха 561-85-81360 в короб (Ø16)


def S_rear(x, y, off=0.0):
    """Точка на внутренней поверхности заднего листа (+ отступ по нормали внутрь)."""
    return Vector((x, y, zR(y))) + N_R * (T + off)


def S_front(x, y, off=0.0):
    """Точка на внутренней поверхности переднего листа (+ отступ внутрь короба)."""
    return Vector((x, y, zF(y))) - N_F * (T + off)


def cable(bm, pts, r=0.005, seg=12):
    """Кабель по ломаной со скруглёнными стыками (шарики в узлах)."""
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        if d.length < 1e-4: continue
        F._tube_cut(bm, a, b, 0.0001, r, (a, d), (b, d), seg)
    for q in pts[1:-1]:
        _rev(bm, q, (0, 1, 0), [(0.0001, -r), (r * 0.7, -r * 0.7), (r, 0.0), (r * 0.7, r * 0.7), (0.0001, r)], seg)


def p_clip(bm, base, n, along, r_in, w=0.012, t=0.0012):
    """Скоба-«петля» (P-clip): лапка на поверхности (base, нормаль n) с отверстием Ø10,5 и петля вокруг кабеля радиуса r_in,
    центр петли — на 0,022 вдоль along от отверстия. Возвращает центр петли."""
    n = Vector(n).normalized(); a = Vector(along).normalized(); c = n.cross(a).normalized()
    # лапка (плоская, вокруг болта)
    _prism_uv(bm, base, c, a, n, [(-w / 2, -0.012), (w / 2, -0.012), (w / 2, 0.012), (-w / 2, 0.012)], t,
              [_circ(0.0, 0.0, 0.0053, 12)[::-1]])
    cen = base + a * 0.022 + n * (t + r_in)
    # петля: кольцо из 16 сегментов-пластин вокруг оси c
    k = 16
    for i in range(k):
        t0, t1 = 2 * math.pi * i / k, 2 * math.pi * (i + 1) / k
        if i in (12,): continue                                     # разрез петли у лапки
        P = []
        for rr in (r_in, r_in + t):
            for tt in (t0, t1):
                P.append(cen + (a * math.cos(tt) + n * math.sin(tt)) * rr)
        q = [P[0] - c * w / 2, P[1] - c * w / 2, P[3] - c * w / 2, P[2] - c * w / 2, P[0] + c * w / 2, P[1] + c * w / 2, P[3] + c * w / 2, P[2] + c * w / 2]
        hexa(bm, q)
    return cen


def band(bm, cen, axis, r, w=0.0045, t=0.0012):
    rev(bm, cen - Vector(axis).normalized() * (w / 2), axis, [(r, 0.0), (r + t, 0.0), (r + t, w), (r, w)], 20)


BOSS_H = 0.014                    # бобышки под скобы: высота 14 мм (болт М10×16: шайба 2 + лапка 1,2 + резьба 12,8 < 14)
C1 = BOSS_H + 0.0012 + 0.0058     # отступ оси 1-го кабеля от листа
C2 = C1 + 0.0118                  # 2-й кабель — поверх первого (зазор 1,8 мм)
LOOP_R = 0.0116                   # петля скобы охватывает оба кабеля


def _mir(bm, sx):
    if sx < 0:
        mirror_bm(bm)
    return bm


def _clip_frame_rear(i):
    x, y = ROUTE[i]
    j = i + 1 if i < len(ROUTE) - 1 else i - 1
    t_ = (S_rear(*ROUTE[j]) - S_rear(x, y)).normalized() * (1 if j > i else -1)
    side = N_R.cross(t_).normalized()
    return S_rear(x, y) - side * 0.022, N_R, side            # точка бобышки на листе, нормаль внутрь, направление к кабелю (петля — над трассой)


def _clip_frame_front(x, y):
    n = -N_F
    side = EV_F                                              # болт — под петлёй, кабель идёт вдоль x (ось петли)
    return S_front(x, y) - side * 0.022, n, side


def harness_system(coll, M, sx):
    out = []
    fig = "J3220-111001" if sx > 0 else "J3220-111010"
    ffig = "J3220-061002" if sx > 0 else fig
    Xv = lambda v: Vector((sx * v[0], v[1], v[2]))
    xi = X_I + FL[sx]
    main = [Vector((xi + 0.005, 2.84, 4.20))] + [S_rear(x, y, C1) for x, y in ROUTE]
    sec = [Vector((xi + 0.005, 2.827, 4.21))] + [S_rear(x, y, C2) for x, y in ROUTE[:11]]
    tl = turn_lamp_pos()
    ph = Vector((POCK_HOLE[0], POCK_HOLE[1], zPB(POCK_HOLE[1]) - PW * KF))
    x0p = POCK[0]
    backs = [Vector((x0p + 0.135, 2.535, zPB(2.535) + 0.022)), Vector((x0p + 0.375, 2.535, zPB(2.535) + 0.03))]
    br_pock = [main[-1], ph - N_F * 0.03, ph + N_F * 0.012, backs[0]]          # ветви — от конечной точки трассы (там нет скобы)
    br_pock2 = [ph + N_F * 0.012, backs[1]]
    br_turn = [ph + N_F * 0.012, Vector((2.40, 2.56, zPB(2.56) + 0.023)), Vector((tl[0] - 0.0375, 2.56, zPB(2.56) + 0.023))]   # за фарами к внутреннему боку указателя
    fogp = S_front(FOG[0], FOG[1], -T * 0.5)
    fcp = _clip_frame_front(*FOG_CLIP)
    flc = fcp[0] + fcp[1] * (BOSS_H + 0.0012 + LOOP_R) + fcp[2] * 0.022
    br_fog = [sec[-1], flc - Vector((0.05, 0, 0)), flc, fogp - N_F * 0.024]                  # до разъёма с колпачком у втулки
    hm = "561-84-86160" if sx > 0 else "561-84-86170"
    bm = bmesh.new()
    for pl in (main, br_pock, br_pock2, br_turn): cable(bm, pl)
    out.append(F._obj(coll, M, "harness@%s@%s" % (hm, fig), _mir(bm, sx), "rubber", 1500.0, True))
    cfog = Vector((FOG[0], FOG[1], zF(FOG[1]))) + N_F * (FOG[4] * 0.55)
    pig = [fogp - N_F * 0.024, fogp + N_F * 0.012, Vector((cfog.x, cfog.y - 0.008, cfog.z - 0.045 - 0.003))]   # от разъёма сквозь втулку к фаре
    bm = bmesh.new(); cable(bm, sec); cable(bm, br_fog); cable(bm, pig)
    out.append(F._obj(coll, M, "harness@561-84-86450@%s" % fig, _mir(bm, sx), "rubber", 1500.0, True))
    # скобы 04434-51010 (болт М10×16) и хомуты 08053-01510 (болт М10×20) на бобышках заднего листа
    for idx, pn, bpn, L in ((CLIP_I, "04434-51010", "01010-81016", 0.016), (CLAMP_I, "08053-01510", "01010-81020", 0.020)):
        for i in idx:
            b0, n, side = _clip_frame_rear(i)
            base = b0 + n * BOSS_H
            bm = bmesh.new(); p_clip(bm, base, n, side, LOOP_R)
            out.append(F._obj(coll, M, "clip@%s@%s" % (pn, fig), _mir(bm, sx), "zinc", STEEL, True))
            out += bolt_w(coll, M, fig, bpn, "01643-31032", 0.010, L, Xv(base + n * 0.0012), Xv(n), 0.002, 0.020)
    for i in BAND_I:
        ax = (S_rear(*ROUTE[i + 1]) - S_rear(*ROUTE[i])).normalized()
        bm = bmesh.new(); band(bm, S_rear(*ROUTE[i], (C1 + C2) / 2), ax, LOOP_R)
        out.append(F._obj(coll, M, "band@08034-20519@%s" % fig, _mir(bm, sx), "plastic", PLASTIC, True))
    # хомут жгута противотуманки на переднем листе изнутри
    b0, n, side = fcp
    base = b0 + n * BOSS_H
    bm = bmesh.new(); p_clip(bm, base, n, side, LOOP_R)
    out.append(F._obj(coll, M, "clip@08053-01510@%s" % ffig, _mir(bm, sx), "zinc", STEEL, True))
    out += bolt_w(coll, M, ffig, "01010-81016", "01643-31032", 0.010, 0.016, Xv(base + n * 0.0012), Xv(n), 0.002, 0.020)
    # колпачок разъёма противотуманки 09415-03614 — на разъёме у втулки короба изнутри
    bm = bmesh.new(); rev(bm, fogp - N_F * 0.004, -N_F, [(0.0001, 0.0), (0.012, 0.0), (0.012, 0.02), (0.0001, 0.02)], 20)
    out.append(F._obj(coll, M, "cap@09415-03614@%s" % ffig, _mir(bm, sx), "rubber", RUBBER, True))
    if sx < 0:
        # жгут 561-84-86440 противотуманки R.H.: в кожухе 561-85-81360 по передней грани, через проход RH_ENTRY в короб,
        # по переднему листу изнутри на 2 скобах 04434-50810 (+ 04434-50610 на первом болте) к трассе; колпачок 09415-02520
        # на свободном разъёме; стяжка 08034-20834
        ext = [Vector((CV_X, 2.835, zF(2.835))) + N_F * 0.013, Vector((CV_X, RH_ENTRY[1], zF(RH_ENTRY[1]))) + N_F * 0.013,
               Vector((CV_X, RH_ENTRY[1], zF(RH_ENTRY[1]))) - N_F * (T + 0.03)]
        fr_ = [_clip_frame_front(x, y) for x, y in RH_CLIPS]
        lc = [f[0] + f[1] * (BOSS_H + 0.0012 + LOOP_R) + f[2] * 0.022 for f in fr_]
        intp = [ext[-1], Vector((CV_X - 0.02, RH_CLIPS[0][1], lc[0].z))] + lc + [lc[-1] - Vector((0.06, 0, 0)), S_rear(2.20, 2.81, C2 + 0.024)]
        bm = bmesh.new(); cable(bm, ext); cable(bm, intp)
        out.append(F._obj(coll, M, "harness@561-84-86440@%s" % fig, _mir(bm, sx), "rubber", 1500.0, True))
        for k, (b0, n, side) in enumerate(fr_):
            base = b0 + n * BOSS_H
            bm = bmesh.new(); p_clip(bm, base, n, side, LOOP_R)
            out.append(F._obj(coll, M, "clip@04434-50810@%s" % fig, _mir(bm, sx), "zinc", STEEL, True))
            t0 = 0.0012
            if k == 0:
                bm = bmesh.new(); p_clip(bm, base + n * 0.0012, n, n.cross(side).normalized(), 0.004)    # вторая скоба на том же болте, повернута на 90° в плоскости листа
                out.append(F._obj(coll, M, "clip@04434-50610@%s" % fig, _mir(bm, sx), "zinc", STEEL, True)); t0 = 0.0024
            out += bolt_w(coll, M, fig, "01010-81016", "01643-31032", 0.010, 0.016, Xv(base + n * t0), Xv(n), 0.002, 0.020)
        bm = bmesh.new(); rev(bm, intp[-1], (intp[-1] - intp[-2]).normalized(), [(0.0001, 0.0), (0.009, 0.0), (0.009, 0.025), (0.0001, 0.025)], 16)   # колпачок — по оси последнего участка кабеля
        out.append(F._obj(coll, M, "cap@09415-02520@%s" % fig, _mir(bm, sx), "rubber", RUBBER, True))
        m_ = intp[1] + (intp[2] - intp[1]) * 0.5
        bm = bmesh.new(); band(bm, m_, (intp[2] - intp[1]).normalized(), 0.0062, 0.008)
        out.append(F._obj(coll, M, "band@08034-20834@%s" % fig, _mir(bm, sx), "plastic", PLASTIC, True))
    return out


def clip_bosses(sx):
    """Бобышки Ø20 × 14 с резьбой М10 (сверло Ø8,5) под болты скоб и хомутов, в координатах +x: (точка на листе, нормаль)."""
    out = [_clip_frame_rear(i)[:2] for i in CLIP_I + CLAMP_I] + [_clip_frame_front(*FOG_CLIP)[:2]]
    if sx < 0:
        out += [_clip_frame_front(x, y)[:2] for x, y in RH_CLIPS]
    return out


# ---------------------------------------------------------------- крепление к раме и опоры кабины
def frame_bolts(coll, M, sx):
    out = []
    fig, bpn, L = ("J3220-061003", "01010-82270", 0.070) if sx > 0 else ("J3220-061011", "01010-82255", 0.055)
    xi = X_I + FL[sx]
    for z, y in bolt_rows(sx):
        out += bolt_w(coll, M, fig, bpn, "01643-32260", 0.022, L, Vector((sx * xi, y, z)), (sx, 0, 0), 0.004, 0.044)
    return out


def viscous_mount(coll, M, fig, x, z, y_seat):
    """Вязкая опора кабины 569-54-82373: квадратный фланец 150 × 16 мм на 4 болтах М20×65 (01010-62065, шайбы 01643-32060),
    банка Ø120 × 100 вниз, шпилька М30 вверх с резиновым буфером; сверху кронштейн кабины 561-54-8H141, шайба 01643-33080,
    гайка с буртом 01596-03024. Размеры — ОЦЕНКА по рис. 449 / 451 (пропорции к болтам М20)."""
    out = []
    bm = bmesh.new()
    # фланец с 4 отверстиями Ø21 — сразу контуром (20.12.2026: прежнее булево по телу из трёх оболочек срезало купол, шпилька
    # с кронштейном висели в воздухе — найдено проверкой qa/floating.py)
    _prism_xz(bm, [(x - 0.075, z - 0.075), (x + 0.075, z - 0.075), (x + 0.075, z + 0.075), (x - 0.075, z + 0.075)], y_seat, y_seat + 0.016,
              [_circ(x + dx, z + dz, 0.0105, 12)[::-1] for dx in (-0.055, 0.055) for dz in (-0.055, 0.055)])
    rev(bm, Vector((x, y_seat - 0.100, z)), (0, 1, 0), [(0.0001, 0.0), (0.056, 0.0), (0.060, 0.006), (0.060, 0.100), (0.0001, 0.100)], 48)
    rev(bm, Vector((x, y_seat + 0.016, z)), (0, 1, 0), [(0.0001, 0.0), (0.040, 0.0), (0.040, 0.012), (0.030, 0.024), (0.0001, 0.024)], 48)
    out.append(F._obj(coll, M, "viscous_mount@569-54-82373@%s" % fig, bm, "black", STEEL, True))
    bm = bmesh.new(); FST.stud(bm, Vector((x, y_seat + 0.040, z)), (0, 1, 0), 0.030, 0.075, conv=_bl)
    out.append(F._obj(coll, M, "stud@569-54-82373@%s" % fig, bm, "zinc", STEEL, True))
    for dx in (-0.055, 0.055):
        for dz in (-0.055, 0.055):
            out += bolt_w(coll, M, fig, "01010-62065", "01643-32060", 0.020, 0.065, Vector((x + dx, y_seat + 0.016, z + dz)), (0, 1, 0), 0.004, 0.040)
    yb = y_seat + 0.040
    bm = bmesh.new()
    _prism_xz(bm, [(x - 0.10, z - 0.08), (x - 0.10, z + 0.08), (x + 0.10, z + 0.08), (x + 0.10, z - 0.08)][::-1], yb, yb + 0.025,
              [_circ(x, z, 0.0165, 24)[::-1]] + [_circ(x + dx, z + dz, 0.0105, 12)[::-1] for dx in (-0.08, 0.08) for dz in (-0.055, 0.055)])
    rev(bm, Vector((x, yb + 0.025, z)), (0, 1, 0), [(0.0165, 0.0), (0.035, 0.0), (0.035, 0.012), (0.0165, 0.012)], 32)
    out.append(F._obj(coll, M, "bracket@561-54-8H141@%s" % fig, bm, "black", STEEL, True))
    bm = bmesh.new(); FST.ring_washer(bm, Vector((x, yb + 0.037, z)), (0, 1, 0), 0.0155, 0.028, 0.004, conv=_bl)
    out.append(F._obj(coll, M, "washer@01643-33080@%s" % fig, bm, "zinc", STEEL, True))
    bm = bmesh.new(); FST.nut(bm, Vector((x, yb + 0.041, z)), (0, 1, 0), 0.030, 0.024, conv=_bl)
    rev(bm, Vector((x, yb + 0.041, z)), (0, 1, 0), [(0.0155, 0.0), (0.030, 0.0), (0.030, 0.004), (0.0155, 0.004)], 32)
    out.append(F._obj(coll, M, "nut@01596-03024@%s" % fig, bm, "zinc", STEEL, True))
    return out


def build_front_supports(coll, M):
    """Обе опоры со всем, что на них стоит, болты к раме и обе передние вязкие опоры кабины."""
    out = []
    for sx in (1, -1):
        out.append(support_weldment(coll, M, sx))
        out += lamps(coll, M, sx)
        out += covers_and_harness(coll, M, sx)
        out += frame_bolts(coll, M, sx)
    out += viscous_mount(coll, M, "J3220-111001", PAD[0], PAD[1], Y_MNT)
    out += viscous_mount(coll, M, "J3220-061003", POST_MOUNT[0], POST_MOUNT[1], Y_MNT)
    return out


# ---------------------------------------------------------------- доработки рамы под опоры (ставятся патчем сцены и в hd785_frame)
def frame_holes():
    """Отверстия в раме под болты опор: (точка входа, ось внутрь, r, глубина) в машинных координатах. Сквозные Ø24 в полке
    стойки (12 мм; центральное (4,43; 2,64) уже есть — отверстие fh) и резьбовые М22 (сверло Ø19,3) глубиной 40 в блоке головы."""
    flange, block = [], []
    for sx in (1, -1):
        for z, y in bolt_rows(sx):
            if abs(z - 4.43) > 1e-6 or abs(y - 2.64) > 1e-6:
                flange.append((Vector((sx * 1.4502, y, z)), Vector((-sx, 0, 0)), 0.012, 0.0124))
            block.append((Vector((sx * 1.4378, y, z)), Vector((-sx, 0, 0)), 0.00965, 0.040))
    return flange, block


def post_caps(bm):
    """Верхние плиты стоек площадки (50 мм, между полками x 1,012…1,438, за стенкой стойки): L.H. — отверстие Ø130 под банку
    вязкой опоры кабины и 4 резьбы М20 (сверло Ø17,5) под её болты; R.H. — резьба М20 под болт платформы палубы 561-98-8A140
    (L3100-086004A, hd785_deck.M20_I)."""
    zr, zw = 4.271, 4.495                 # от задней кромки полок до внутренней грани стенки стойки на высоте плиты (y ≈ 3,0)
    for sx in (1, -1):
        x0, x1 = sorted((sx * (F.POST_XI + 0.012), sx * 1.438))
        poly = [(x0, zr), (x0, zw), (x1, zw), (x1, zr)]
        holes = []
        if sx > 0:
            px, pz = POST_MOUNT
            holes = [_circ(px, pz, 0.065, 32)[::-1]] + [_circ(px + dx, pz + dz, 0.00875, 12)[::-1] for dx in (-0.055, 0.055) for dz in (-0.055, 0.055)]
        else:
            holes = [_circ(DECK_POST[0], DECK_POST[1], 0.00875, 12)[::-1]]
        _prism_xz(bm, poly[::-1], Y_MNT - 0.05, Y_MNT, holes)


def patch_frame(fr):
    """Доработка готовой сварной рамы (объект frame_weldment) под опоры: отверстия сверлятся в каждой оболочке отдельно и только
    там, где проходит ось отверстия (булево по всей раме из перекрывающихся оболочек съедает её — ошибка 19.12.2026 с баками),
    затем добавляются верхние плиты стоек. Возвращает (объём до, объём после, число просверленных оболочек)."""
    flange, block = frame_holes()
    bm = bmesh.new(); bm.from_mesh(fr.data); v0 = F._volume(bm)
    seen, objs, ndr = set(), [], 0
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; comp = []; seen.add(v.index)
        while st:
            w = st.pop(); comp.append(w)
            for e in w.link_edges:
                u = e.other_vert(w)
                if u.index not in seen: seen.add(u.index); st.append(u)
        lo = [min(q.co[i] for q in comp) for i in range(3)]; hi = [max(q.co[i] for q in comp) for i in range(3)]
        def hits(H):
            out = []
            for p, a, r, L in H:
                m = _bl(Vector(p) + Vector(a) * (L * 0.5))
                if all(lo[i] - 1e-4 <= m[i] <= hi[i] + 1e-4 for i in range(3)):
                    out.append((p, a, r, L))
            return out
        hit = hits(flange) + hits(block)
        sub = bmesh.new(); mp = {q: sub.verts.new(q.co) for q in comp}
        for f in set(f for q in comp for f in q.link_faces): sub.faces.new([mp[q] for q in f.verts])
        me = bpy.data.meshes.new("isl"); sub.to_mesh(me); sub.free()
        o = bpy.data.objects.new("isl", me); bpy.context.scene.collection.objects.link(o); objs.append(o)
        if hit:
            F._drill(o, hit); ndr += 1
    bm.free(); out = bmesh.new()
    for o in objs: out.from_mesh(o.data)
    post_caps(out)
    new = bpy.data.meshes.new(fr.data.name); out.to_mesh(new); v1 = F._volume(out); out.free()
    for m in fr.data.materials: new.materials.append(m)
    old = fr.data; fr.data = new; bpy.data.meshes.remove(old)
    for o in objs:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me)
    return v0, v1, ndr


def patch_frame_v2(fr):
    """Верх стоек площадки рамы 3,10 → 3,02 (POST_TOP) в готовой сцене: оболочки стоек (полки и стенка) обрезаются плоскостью
    y = 3,02 с заделкой среза, прежние верхние плиты стоек (y 3,05…3,10) удаляются, ставятся новые (2,97…3,02)."""
    yc = F.POST_TOP
    bm = bmesh.new(); bm.from_mesh(fr.data); v0 = F._volume(bm)
    seen, keep, ncut, ndel = set(), bmesh.new(), 0, 0
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; comp = []; seen.add(v.index)
        while st:
            w = st.pop(); comp.append(w)
            for e in w.link_edges:
                u = e.other_vert(w)
                if u.index not in seen: seen.add(u.index); st.append(u)
        xs = [abs(q.co.x) for q in comp]; ys = [q.co.z for q in comp]; zs = [-q.co.y for q in comp]
        sub = bmesh.new(); mp = {q: sub.verts.new(q.co) for q in comp}
        for f in set(f for q in comp for f in q.link_faces): sub.faces.new([mp[q] for q in f.verts])
        inpost = min(xs) > 0.99 and max(xs) < 1.46 and min(zs) > 4.2 and max(zs) < 4.9
        if inpost and min(ys) > 3.04 and max(ys) < 3.11:
            ndel += 1; sub.free(); continue                                       # старая плита стойки
        if inpost and max(ys) > yc + 1e-4 and min(ys) < yc:
            r = bmesh.ops.bisect_plane(sub, geom=sub.verts[:] + sub.edges[:] + sub.faces[:], plane_co=(0, 0, yc), plane_no=(0, 0, 1), clear_outer=True)
            bnd = [e for e in sub.edges if e.is_boundary]
            bmesh.ops.holes_fill(sub, edges=bnd, sides=0)
            bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:]); ncut += 1
        me = bpy.data.meshes.new("isl"); sub.to_mesh(me); sub.free(); keep.from_mesh(me); bpy.data.meshes.remove(me)
    bm.free()
    post_caps(keep)
    new = bpy.data.meshes.new(fr.data.name); keep.to_mesh(new); v1 = F._volume(keep)
    nb = sum(1 for e in keep.edges if e.is_boundary); keep.free()
    for m in fr.data.materials: new.materials.append(m)
    old = fr.data; fr.data = new; bpy.data.meshes.remove(old)
    return v0, v1, ncut, ndel, nb


if __name__ == "__main__":
    from mlib import reset, std_mats, collection
    OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp/hd785_front_support"
    os.makedirs(OUT, exist_ok=True)
    reset(); M = std_mats(); C = collection("front_support")
    objs = build_front_supports(C, M)
    lo = [1e9] * 3; hi = [-1e9] * 3
    for o in objs:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co; q = (w.x, w.z, -w.y)
            lo = [min(a, b) for a, b in zip(lo, q)]; hi = [max(a, b) for a, b in zip(hi, q)]
    print("OBJECTS", len(objs), "BBOX x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f" % (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
    for o in objs:
        if o.name.startswith("support@"):
            ws = [o.matrix_world @ v.co for v in o.data.vertices]
            print(o.name, "x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f mass %.0f" % (min(w.x for w in ws), max(w.x for w in ws), min(w.z for w in ws), max(w.z for w in ws), min(-w.y for w in ws), max(-w.y for w in ws), o["mass"]))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "front_support.blend"))
    print("SAVED")
