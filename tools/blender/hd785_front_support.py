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
import hd785_frame_dims as D
import hd785_fastener as FST
import hd785_ext_lib as XL
from hd785_frame import _bl, _prism_zy, _prism_uv, _prism_xz, _circ, _rev

STEEL, RUBBER, GLASS, ALU, PLASTIC = 7850.0, 1150.0, 2500.0, 2700.0, 1200.0

# ---- короб опоры (docs/measure/front_support_J3220.md, «Таблица») ----
X_I = D.POST_XO                # 1,57 — внутренний торец = наружная грань стойки рамы v3 [208] (было 1,45)  [строка «Внутренний торец»]
X_O = 2.674                    # наружный торец  [«Наружный торец», чертёж вид спереди]
Y_T, Y_B = 2.99, 2.36          # верх / низ короба  [«Верх короба», «Низ короба»]
T = 0.009                      # листы короба — ОЦЕНКА  [«Листы короба»]
FL = {1: 0.022, -1: 0.016}     # фланец: L.H. 22 мм (болты М22×70), R.H. 16 мм (М22×55) — ОЦЕНКА по длине болтов и заходу резьбы ≥ 1 d
CH = 0.06                      # скос наружного нижнего угла  [«Скос наружного нижнего угла»]
POCK = (2.09, 2.655, 2.432, 2.640, 0.16)  # карман фар: x0, x1, низ, верх, глубина  [«Карман фар»]; 22.12.2026 по IMG_1612: фары y 2,482…2,582
# ---- лицевой лист по фото IMG_1612 (22.12.2026; было: прямоугольник до y 2,36 с окном кармана в одной плоскости) [«Лицевой лист»]
AP = dict(xo=2.685, yb0=2.255, kb=0.085, ro=0.045, t=0.006)              # наружная кромка; низ y = 2,255 + 0,085·(x − 1,5): 2,26 у стойки, 2,36…2,385 снаружи
NI = dict(x0=2.125, xs=2.085, y0=2.472, y1=2.625, d=0.028)               # ниша фар: левый край, начало скоса, низ, верх, глубина
WL = (2.277, 2.527, 2.480, 2.622)                                         # окно под LED-фары
WR = (2.566, 2.662, 2.492, 2.596)                                         # окно под красный фонарь
LED_X = (2.335, 2.459)                                                    # центры LED-фар; размер 97 × 100 мм
PW = 0.006                     # стенки кармана — ОЦЕНКА
LFOOT = 0.011                  # лапа фары (низ корпуса над кронштейном): дно кармана поднято на 25 мм — вровень с низом консоли (IMG_1584), фары на месте
FOG = (2.440, 2.728, 0.205, 0.226, 0.150)  # короб фары: x, y центра, ширина, высота, вынос  [«Короб противотуманки»]; 22.12.2026 по IMG_1612 (было 0,17 × 0,15)
FOG_M, FOG_B = 0.0, (0.070, 0.075)         # болты М12 в дне короба (dx, dy) — рис. 466, деталь B: болты 39 внутри короба; места — ОЦЕНКА
PAD = (2.55, 4.365, 0.20)      # площадка опоры кабины L.H.: x, z центра, сторона квадрата (плита 30 мм)  [«Площадка опоры кабины»]
NOT = (2.365, 2.555, 2.935)     # вырез верхней кромки лицевого листа L.H. (рис. 449): x0, x1, дно y — ОЦЕНКА по пропорциям рисунка (масштаб 336 пкс/м)
PL2_X, PL2_Y = (2.340, 2.580), 2.962   # болты пластины 569-54-81391: закрывает вырез спереди (рис. 449 поз. 2, 3)
PLT = (2.410, 2.680, 4.235, 4.4555)    # платформа вязкой опоры L.H.: x0, x1, z0, z1 (рис. 449: ≈ 0,27 × 0,27 м; перед — у лицевого листа)
CV6_Y = (2.840, 2.940)                 # болты крышки 561-54-86920 на стойке площадки R.H. (y) — ОЦЕНКА
HB = (2.285, 4.455)                    # проход жгутов сквозь верх консоли (x, z) — ОЦЕНКА
CV_X, CV_Y, CV_L = 2.585, (2.505, 2.762), (2.475, 2.930)   # кожух жгута R.H. 561-85-81360 (рис. 466 поз. 35: швеллер ≈ 0,42 м, болты сквозь стенку) — на задней стенке консоли; место — ОЦЕНКА
TL_B = 0.055                   # болты лапы указателя поворота М10×16: ± 55 мм от центра по y (лапа на наружной стенке кармана) — ОЦЕНКА
BR_X1 = 2.55                   # наружный край кронштейна фар — ОЦЕНКА
POST_MOUNT = (1.424, 4.400)    # опора кабины на стойке рамы: x, z — отверстие Ø130 верхней плиты стойки L.H. на [208] (рама v3; было 1,325; 4,365 — ОЦЕНКА)
VMB = (0.066, 0.064)           # болты М20 вязкой опоры от центра (x, z) — 4 отверстия на том же листе [208]; было ±55 мм — ОЦЕНКА
Y_MNT = F.POST_TOP             # посадка вязких опор кабины = верх стойки рамы = низ палубы 3,02 (hd785_frame.POST_TOP)
DECK_PADS = ((2.50, 4.38),)                # R.H. (x по модулю): площадки 30 мм с резьбой М20 под болты платформ палубы
                                           # 086004A (hd785_deck.M20_O / M20_I; docs/measure/deck_R_L3100.md) — ОЦЕНКА
DECK_POST = (-1.30, 4.38)                  # резьба М20 в плите стойки R.H. под болт платформы 561-98-8A140


def zF(y):
    """Наружная поверхность передней грани (наклон как у стойки рамы)  [«Передняя грань»]."""
    return 4.465 + 0.2 * (Y_T - y)


# ---- консоль (22.12.2026, заказчик IMG_2655; рис. 449, 440, 663; замер IMG_1584 / IMG_1619 камерами c84, c19) — открытая сзади конструкция:
# лицевой лист, наружная скошенная щека и короб-консоль уже фланца: болты фланца — СНАРУЖИ короба (было: закрытый короб на всю глубину с люком)
Y_ARM = 2.790                                       # верх консоли — ниже верхнего ряда болтов (y 2,825), выше гаек короба фары
def zR(x):
    """Наружная поверхность задней стенки консоли (вертикальная, расширяется к наружному краю)."""
    return 4.350 - 0.083 * (x - 1.475)


def yB(x):
    """Низ консоли."""
    return 2.470 - 0.052 * (x - 1.475)


EV_F = Vector((0.0, 1.0, -0.2)).normalized()        # вверх по передней грани
N_F = Vector((0.0, 0.2, 1.0)).normalized()          # наружная нормаль передней грани
EU_W = Vector((1.0, 0.0, -0.083)).normalized()      # вдоль задней стенки консоли
N_W = Vector((0.083, 0.0, 1.0)).normalized()        # нормаль задней стенки внутрь (вперёд)
N_R = Vector((0.0, 1.0, 0.0))                       # жгуты лежат на верхнем листе консоли (рис. 449, 466 деталь A): нормаль вверх
Z_HR = 4.460                                        # ось жгутов на верхнем листе — ОЦЕНКА
CHEEK = [(3.925, 2.986), (4.302, 2.366)]            # задняя кромка наружной щеки (z, y): верх, низ
KF = 1.0 / N_F.z                                    # горизонтальная толщина наклонного листа на 1 м нормальной


def zFi(y, t=T):
    return zF(y) - t * KF


def zPB(y):
    """Лицевая поверхность задней стенки кармана (параллельна передней грани)."""
    return zF(y) - POCK[4]


def bolt_rows(sx):
    """Болты фланца к голове стойки рамы (z, y): L.H. 11 (J3220-061003 поз. 7), R.H. 5 (J3220-061011). Раскладка — рис. 449 (верхний ряд 4,
    задний столбец 2, нижний ряд 5) и IMG_1584 (R.H.); все — снаружи консоли (шайбы Ø44 мимо её стенок)."""
    if sx > 0:
        return [(4.300 + 0.051 * k, 2.825) for k in range(4)] + [(4.300, 2.735), (4.300, 2.645)] + [(4.352 + 0.0485 * k, 2.425) for k in range(5)]
    return [(4.300, 2.825), (4.453, 2.825), (4.300, 2.605), (4.352, 2.425), (4.546, 2.425)]


FL_POLY = [(4.250, 2.860), (4.250, 2.600), (4.330, 2.385)]     # задний контур фланца (z, y); перед — по тылу лицевого листа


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
def arm_ring(x, zfb=None):
    """Сечение консоли на x: наружный и внутренний контуры (z, y) от переднего верха через заднюю стенку к переднему низу; zfb — передний край низа."""
    zr, yb, zt = zR(x), yB(x), zF(Y_ARM) - AP["t"] * KF
    zb = zF(yb) - AP["t"] * KF if zfb is None else zfb
    def cont(d):
        r1, r2 = 0.014 - d, 0.050 - d
        P = [(zt, Y_ARM - d)]
        for cx, cy, a0, rr in ((zr + d + r1, Y_ARM - d - r1, 90, r1), (zr + d + r2, yb + d + r2, 180, r2)):
            for k in range(7):
                t = math.radians(a0 + 90.0 * k / 6); P.append((cx + rr * math.cos(t), cy + rr * math.sin(t)))
        return P + [(zb, yb + d)]
    return cont(0.0), cont(T)


def arm_seg(bm, x0, x1, zfb=None):
    """Участок консоли: лист толщиной T по сечению arm_ring от x0 до x1 (замкнутое тело)."""
    L = []
    for x in (x0, x1):
        a, b = arm_ring(x, zfb); L.append([[bm.verts.new(_bl((x, y, z))) for z, y in q] for q in (a, b)])
    n = len(L[0][0]); fs = []
    for k in range(n - 1):
        fs.append((L[0][0][k], L[0][0][k + 1], L[1][0][k + 1], L[1][0][k])); fs.append((L[0][1][k + 1], L[0][1][k], L[1][1][k], L[1][1][k + 1]))
        for e in (0, 1):
            q = (L[e][0][k + 1], L[e][0][k], L[e][1][k], L[e][1][k + 1]); fs.append(q if e == 0 else q[::-1])
    for k in (0, n - 1):
        fs.append((L[0][0][k], L[1][0][k], L[1][1][k], L[0][1][k]))
    fs = [bm.faces.new(f) for f in fs]; bmesh.ops.recalc_face_normals(bm, faces=fs)


def fillet(bm, pts, nrm, ax, k):
    """Угловой шов по ломаной pts (точки угла): катет k вдоль наружных нормалей nrm и вдоль ax."""
    rg = []
    for p, n in zip(pts, nrm):
        p, n = Vector(p), Vector(n).normalized()
        rg.append([bm.verts.new(_bl(q)) for q in (p - n * 0.0004 - ax * 0.0004, p + n * k - ax * 0.0004, p + (n + ax) * k * 0.62, p - n * 0.0004 + ax * k)])
    fs = [bm.faces.new(rg[0]), bm.faces.new(rg[-1][::-1])]
    for a, b in zip(rg[:-1], rg[1:]):
        for i in range(4):
            fs.append(bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i])))
    bmesh.ops.recalc_face_normals(bm, faces=fs)


def support_weldment(coll, M, sx):
    """Опора 561-85-8B310 (L.H., J3220-111001 поз. 1) / 561-54-87560 (R.H., J3220-111010 поз. 1): все листы — одна сварная деталь."""
    fl = FL[sx]
    xi = X_I + fl
    x0p, x1p, yp0, yp1, dp = POCK
    xc = AP["xo"] - 0.004                                     # внутренняя грань наружной щеки
    tf = AP["t"] * KF
    # 1. консоль: гнутый лист (верх, задняя стенка, низ), над карманом низ открыт под крышку 8 / 2; отверстия — сверлением
    zpb = zPB(yp0) - PW * KF
    hl = [(Vector((HB[0], Y_ARM + 0.001, HB[1])), Vector((0, -1, 0)), 0.021, 0.012)]                   # проход жгутов в консоль (втулка — по месту)
    if sx < 0:
        hl += [(W_out(CV_X, y, 0.001), N_W, 0.00425, 0.0125) for y in CV_Y] + [(W_out(CV_X, RH_ENTRY[1], 0.001), N_W, 0.0105, 0.0125)]
    bm = bmesh.new()
    for xa, xb, zfb, hh in ((xi - 0.0005, x0p - PW, None, []), (x0p - PW, x1p + PW, zpb + 0.001, hl), (x1p + PW, xc + 0.001, None, [])):   # каждый участок сверлится отдельно (одно замкнутое тело)
        ab = bmesh.new(); arm_seg(ab, xa, xb, zfb); ao = F._obj(coll, M, "arm_tmp", ab, "yellow", STEEL, True); m0 = ao["mass"]
        if hh:
            F._drill(ao, hh); vb = bmesh.new(); vb.from_mesh(ao.data); m1 = F._volume(vb) * STEEL; vb.free(); assert 0.97 * m0 < m1 < m0, (m0, m1)
        bm.from_mesh(ao.data); me_ = ao.data; bpy.data.objects.remove(ao, do_unlink=True); bpy.data.meshes.remove(me_)
    # 2. фланец по контуру: отверстия болтов Ø24, отверстие Ø90 (рис. 449)
    zf_ = lambda y: zF(y) - tf - 0.0003
    XL.plate(bm, (X_I, 0, 0), XL.EZ, XL.EY, XL.EX, XL.rpoly(FL_POLY + [(zf_(2.385), 2.385), (zf_(2.860), 2.860)], [0.012, 0.0, 0.012, 0.0, 0.0, 0.0], 4), fl,
             [_circ(z, y, 0.012, 20) for z, y in bolt_rows(sx)] + [_circ(4.43, 2.66, 0.045, 32)], r=0.0015)
    a, _ = arm_ring(xi); nn = []
    for k in range(1, len(a) - 1):
        d = Vector((a[k + 1][0] - a[k - 1][0], a[k + 1][1] - a[k - 1][1])); nn.append(Vector((0.0, d.x, -d.y)) * (1 if True else 0))
    nn = [Vector((0, -v.y, -v.z)) if (Vector((0, -v.y, -v.z)).dot(Vector((0, a[k + 1][1] - 2.63, a[k + 1][0] - 4.42))) > 0) else Vector((0, v.y, v.z)) for k, v in enumerate(nn)]
    fillet(bm, [(xi, y, z) for z, y in a[1:-1]], nn, Vector((1, 0, 0)), 0.007)                       # шов консоль — фланец
    a2, _ = arm_ring(xc); fillet(bm, [(xc, y, z) for z, y in a2[1:-1]], nn, Vector((-1, 0, 0)), 0.005)   # шов консоль — щека
    # 3. лицевой лист по фото: низ со скосом, ниша фар, открытая к наружной кромке, отверстия болтов короба фары, проходы жгутов
    y0f, y1f = 2.30, Y_T - 0.004
    o = Vector((0.0, y0f, zF(y0f)))
    vv = lambda y: (y - y0f) / EV_F.y
    fx, fy, fw, fh, fd = FOG
    ybt = lambda x: AP["yb0"] + AP["kb"] * (x - 1.5)
    top = [(AP["xo"], vv(y1f)), (NOT[1], vv(y1f)), (NOT[1], vv(NOT[2])), (NOT[0], vv(NOT[2])), (NOT[0], vv(y1f)), (xi - fl, vv(y1f))] if sx > 0 else [(AP["xo"], vv(y1f)), (xi - fl, vv(y1f))]
    rt = [0.004, 0.0, 0.015, 0.015, 0.0, 0.0] if sx > 0 else [0.004, 0.0]
    out_ = XL.rpoly([(xi - fl, vv(ybt(xi))), (AP["xo"], vv(ybt(AP["xo"]))), (AP["xo"], vv(NI["y0"])), (NI["xs"], vv(NI["y0"])), (NI["xs"], vv(NI["y1"])), (AP["xo"], vv(NI["y1"]))] + top,
                    [0.0, AP["ro"], 0.0, 0.006, 0.006, 0.0] + rt, 5)
    hl6 = [_circ(fx + dx, vv(fy + dy), 0.007, 12) for dx in (-FOG_B[0], FOG_B[0]) for dy in (-FOG_B[1], FOG_B[1])] + [_circ(fx, vv(fy), 0.015, 16)]
    if sx > 0:
        hl6 += [_circ(x, vv(PL2_Y), 0.0055, 12) for x in PL2_X]                                       # болты пластины 569-54-81391 над вырезом верхней кромки
    XL.plate(bm, o - N_F * AP["t"], (1, 0, 0), EV_F, N_F, out_, AP["t"], hl6, r=0.0015)
    # ниша: дно с окнами, верхняя и нижняя полки, скос слева
    dn = NI["d"]; ot = o - N_F * (dn + 0.004)
    rw = lambda q: XL.rpoly([(q[0], vv(q[2])), (q[1], vv(q[2])), (q[1], vv(q[3])), (q[0], vv(q[3]))], 0.006, 3)
    XL.plate(bm, ot, (1, 0, 0), EV_F, N_F, [(NI["x0"], vv(NI["y0"])), (AP["xo"] - 0.002, vv(NI["y0"])), (AP["xo"] - 0.002, vv(NI["y1"])), (NI["x0"], vv(NI["y1"]))], 0.004, [rw(WL), rw(WR)], r=0.001)
    sh = [(NI["xs"], -0.0005), (NI["x0"], -dn - 0.004), (AP["xo"] - 0.002, -dn - 0.004), (AP["xo"] - 0.002, -0.0005)]
    XL.plate(bm, o + EV_F * vv(NI["y1"]), (1, 0, 0), N_F, EV_F, sh, 0.004, r=0.0)                     # полки толщиной 4 мм снаружи окна ниши
    XL.plate(bm, o + EV_F * (vv(NI["y0"]) - 0.004), (1, 0, 0), N_F, EV_F, sh, 0.004, r=0.0)
    XL.polyhedron(bm, [o + EV_F * vv(q[1]) + Vector((q[0], 0, 0)) - N_F * q[2] for q in ((NI["xs"] - 0.004, NI["y0"], 0.0005), (NI["xs"], NI["y0"], 0.0005), (NI["x0"], NI["y0"], dn), (NI["x0"], NI["y0"], dn + 0.004),
                                                                                   (NI["xs"] - 0.004, NI["y1"], 0.0005), (NI["xs"], NI["y1"], 0.0005), (NI["x0"], NI["y1"], dn), (NI["x0"], NI["y1"], dn + 0.004))],
                  [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
    # 4. наружная щека (рис. 449 / 466: верх до палубы, задняя кромка скошена и подогнута внутрь; IMG_1584, IMG_1619)
    ck = [(zF(NI["y0"]) - 0.034, NI["y0"]), (zF(NI["y0"]) - 0.012, NI["y0"]), (zF(ybt(xc) + 0.03) - 0.02, ybt(xc) + 0.012), (CHEEK[1][0], CHEEK[1][1]), (CHEEK[0][0], CHEEK[0][1]), (zF(y1f) - 0.004, y1f), (zF(NI["y1"]) - 0.006, NI["y1"]), (zF(NI["y1"]) - 0.034, NI["y1"])]
    XL.plate(bm, (xc, 0, 0), XL.EZ, XL.EY, XL.EX, XL.rpoly(ck, [0, 0, 0.03, 0.03, 0.006, 0, 0, 0], 4), 0.004, r=0.001)
    e0, e1 = Vector((xc - 0.010, CHEEK[1][1] + 0.034, CHEEK[1][0] - 0.0207)), Vector((xc - 0.010, CHEEK[0][1] - 0.010, CHEEK[0][0] + 0.0061)); de = (e1 - e0).normalized()
    XL.bar(bm, e0 + Vector((0, 0.0012, 0.0020)), e1 + Vector((0, 0.0012, 0.0020)), (1, 0, 0), 0.0215, 0.004, 0.0012)    # отгиб кромки 20 мм
    # 5. карман фар внутри консоли: верхняя, задняя и боковые стенки 6 мм до крышки
    yw = yp0 - 0.0005
    XL.plate(bm, o + EV_F * vv(yp1) - N_F * (0.0008 + AP["t"]), (1, 0, 0), -N_F, EV_F, [(x0p - PW, 0.0), (x1p + PW, 0.0), (x1p + PW, POCK[4] / KF - AP["t"] + PW), (x0p - PW, POCK[4] / KF - AP["t"] + PW)], PW, r=0.001)
    ob = Vector((0.0, yw, zPB(yw)))
    XL.plate(bm, ob - N_F * PW, (1, 0, 0), EV_F, N_F, [(x0p - PW, 0.0), (x1p + PW, 0.0), (x1p + PW, (yp1 + PW - yw) / EV_F.y), (x0p - PW, (yp1 + PW - yw) / EV_F.y)], PW,
             [_circ(POCK_HOLE[0], (POCK_HOLE[1] - yw) / EV_F.y, 0.012, 16)], r=0.001)                 # проход жгута фар
    tl = turn_lamp_pos()
    for xa in (x0p - PW, x1p):
        XL.plate(bm, (xa, 0, 0), XL.EZ, XL.EY, XL.EX, [(zPB(yw) - 0.002, yw), (zF(yw) - tf - 0.0003, yw), (zF(yp1) - tf - 0.0003, yp1 + 0.002), (zPB(yp1) - 0.002, yp1 + 0.002)], PW,
                 [_circ(tl[2], tl[1] + dy, 0.0055, 12) for dy in (-TL_B, TL_B)] if xa > x0p else [], r=0.0008)   # наружная стенка — болты лапы указателя
    # 6. бруски под болты крышки кармана (резьба М12 насквозь, 25 мм) — вдоль боковых стенок
    for xa, xb in ((x0p - 0.001, x0p + 0.025), (x1p - 0.025, x1p + 0.001)):
        za, zb = zPB(yp0) + 0.004, zFi(yp0) - 0.004; xm = (x0p + 0.0125) if xa < 2.3 else (x1p - 0.0125)
        XL.plate(bm, (0, yp0 + 0.006, 0), XL.EX, XL.EZ, XL.EY, [(xa, za), (xb, za), (xb, zb), (xa, zb)], 0.025, [_circ(xm, za + (zb - za) * f, 0.0051, 12) for f in (0.25, 0.75)], r=0.001)
    # 7. платформа под вязкую опору кабины (L.H., рис. 449: гнутая плита с отверстием Ø132 и 4 отверстиями М20, внутренняя полка с 4 отверстиями,
    #    косынка к консоли) / площадки под болты М20 палубы (R.H., рис. 466 — плита на стойке у щеки)
    if sx > 0:
        px, pz = PAD[0], PAD[1]; tp = 0.020; x0, x1, z0, z1 = PLT
        XL.plate(bm, (0, Y_MNT - tp, 0), XL.EX, XL.EZ, XL.EY, XL.rpoly([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], [0.03, 0.006, 0.0, 0.006], 5), tp,
                 [_circ(px, pz, 0.066, 40)] + [_circ(px + dx, pz + dz, 0.0108, 16) for dx in (-VMB[0], VMB[0]) for dz in (-VMB[1], VMB[1])], r=0.004, nr=3)
        for dx in (-VMB[0], VMB[0]):
            for dz in (-VMB[1], VMB[1]):
                FST.nut(bm, Vector((px + dx, Y_MNT - tp + 0.0002, pz + dz)), (0, -1, 0), 0.020, 0.016, conv=_bl)        # приварные гайки М20 снизу
        zb1 = zF(Y_ARM) - tf - 0.0005
        XL.plate(bm, (x0, 0, 0), XL.EZ, XL.EY, XL.EX, XL.rpoly([(z0 + 0.012, Y_ARM - 0.0005), (zb1, Y_ARM - 0.0005), (z1, Y_MNT - tp + 0.003), (z0 + 0.004, Y_MNT - tp + 0.003)], [0.0, 0.0, 0, 0], 3), 0.012,
                 [_circ(zz, yy, 0.0055, 12) for zz in (4.268, 4.318) for yy in (2.840, 2.920)], r=0.0015)
        XL.plate(bm, (x1 - 0.008, 0, 0), XL.EZ, XL.EY, XL.EX, [(z0 + 0.03, Y_ARM - 0.0005), (zb1, Y_ARM - 0.0005), (z1, Y_MNT - tp + 0.003), (z0 + 0.03, Y_MNT - tp + 0.003)], 0.008, r=0.0015)
        XL.plate(bm, (0, Y_MNT - 0.050, z0), XL.EX, XL.EY, XL.EZ, [(x0 + 0.030, 0.0), (x1 - 0.008, 0.0), (x1 - 0.008, 0.034), (x0 + 0.030, 0.034)], 0.012, r=0.003)     # отгиб заднего края
        XL.plate(bm, (0, 0, 4.385), XL.EX, XL.EY, XL.EZ, XL.rpoly([(x0 - 0.115, Y_ARM - 0.0005), (x0 + 0.001, Y_ARM - 0.0005), (x0 + 0.001, Y_MNT - tp - 0.02), (x0 - 0.022, Y_MNT - tp - 0.02)], [0.0, 0.0, 0.0, 0.0], 3), 0.010, r=0.0015)  # косынка
        for zz, yy in ((4.268, 2.840), (4.268, 2.920)):
            pass
        for q in ([(x0 - 0.0002, Y_ARM, zb1 - 0.004), (x0 - 0.0002, Y_ARM, z0 + 0.03)],):
            fillet(bm, q, [Vector((-1, 0, 0))] * 2, Vector((0, 1, 0)), 0.006)
    else:
        for (px, pz), kind in zip(DECK_PADS, ("two", "flange")):
            XL.plate(bm, (0, Y_MNT - 0.030, 0), XL.EX, XL.EZ, XL.EY, rrect(px, pz, 0.100, 0.100, 0.010, 4), 0.030, [_circ(px, pz, 0.00875, 16)], r=0.002)
            legs = (px - 0.049, px + 0.041) if kind == "two" else (px - 0.0335,)
            for xa in legs:
                XL.plate(bm, (xa, 0, 0), XL.EZ, XL.EY, XL.EX, [(pz - 0.045, Y_ARM - 0.0005), (pz + 0.045, Y_ARM - 0.0005), (pz + 0.045, Y_MNT - 0.0295), (pz - 0.045, Y_MNT - 0.0295)], 0.008,
                         [_circ(pz - 0.030, yy, 0.0055, 12) for yy in CV6_Y] if (kind == "two" and xa < px) else [], r=0.001)
                fillet(bm, [(xa + (0.0002 if xa > px else -0.0002) + (0.008 if xa > px else 0), Y_ARM, pz + 0.043), (xa + (0.0082 if xa > px else -0.0002), Y_ARM, pz - 0.035)], [Vector((1 if xa > px else -1, 0, 0))] * 2, Vector((0, 1, 0)), 0.005)
            if kind == "flange":
                for zz in (pz - 0.040, pz + 0.032):
                    XL.plate(bm, (0, 0, zz), XL.EX, XL.EY, XL.EZ, [(px - 0.026, Y_MNT - 0.150), (px + 0.040, Y_MNT - 0.0295), (px - 0.026, Y_MNT - 0.0295)], 0.008, r=0.001)
    # 8. приварные гайки М10 за наружной стенкой кармана — под болты лапы указателя поворота (строятся до зеркала: x > 0)
    for dy in (-TL_B, TL_B):
        rev(bm, Vector((x1p + PW, tl[1] + dy, tl[2])), (1, 0, 0), [(0.0042, 0.0), (0.0092, 0.0), (0.0092, 0.008), (0.0042, 0.008)], 6)
    # 9. бобышки Ø20 × 14 с резьбой М10 под скобы и хомуты жгутов
    for p0, n in clip_bosses(sx):
        rev(bm, p0 - n * 0.0005, n, [(0.00425, 0.0), (0.010, 0.0), (0.010, BOSS_H + 0.0005), (0.00425, BOSS_H + 0.0005)], 20)
    pn = "561-85-8B310" if sx > 0 else "561-54-87560"
    fig = "J3220-111001" if sx > 0 else "J3220-111010"
    if sx < 0:
        mirror_bm(bm)                       # листы — зеркально; приварные гайки строятся уже на месте (правая резьба)
    # 10. приварные гайки М12 за передним листом — под болты короба рабочей фары; М10 — под пластину выреза, крышки 5 / 6 и кожух 35
    for dx in (-FOG_B[0], FOG_B[0]):
        for dy in (-FOG_B[1], FOG_B[1]):
            FST.nut(bm, Vector((sx * (fx + dx), fy + dy, zF(fy + dy))) - N_F * (AP["t"] - 0.0002), -N_F, 0.012, 0.010, conv=_bl)   # соосно болту (по нормали листа)
    if sx > 0:
        for x in PL2_X:
            FST.nut(bm, Vector((x, PL2_Y, zF(PL2_Y))) - N_F * (AP["t"] - 0.0002), -N_F, 0.010, 0.008, conv=_bl)
    else:
        for yy in CV_Y:                     # гайки М10 внутри консоли под болты кожуха жгута 561-85-81360
            q = W_out(CV_X, yy, -(T - 0.0002)); FST.nut(bm, Vector((-q.x, q.y, q.z)), Vector((-N_W.x, 0, N_W.z)), 0.010, 0.008, conv=_bl)
    o_ = obj(coll, M, "support@%s@%s" % (pn, fig), bm, "yellow", STEEL, sx, mirror=False)
    lim = math.radians(28)                                   # плоские листы без «перелива» нормалей через сгибы
    bq = bmesh.new(); bq.from_mesh(o_.data)
    for e in bq.edges:
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0.0) < lim
    bq.to_mesh(o_.data); bq.free(); XL.weighted_normals(o_)
    return o_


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
    box(bm, cx - 0.03, cx + 0.03, cy - h / 2 - LFOOT, cy - h / 2 - LFOOT + 0.006, cz - 0.03, cz + 0.03)
    for sxx in (-1, 1):
        box(bm, cx + sxx * 0.03 - (0.006 if sxx > 0 else 0), cx + sxx * 0.03 + (0 if sxx > 0 else 0.006), cy - h / 2 - LFOOT, cy - h / 2 + 0.001, cz - 0.03, cz + 0.03)


def led_face(coll, M, pn, fig, c, w, h, z0):
    """Лицо LED-фары (IMG_1612): рамка, два горизонтальных окна по 4 × 2 светодиодных линзы."""
    cx, cy, _ = c; out = []; bm = bmesh.new()
    XL.plate(bm, (cx, cy, z0 - 0.004), XL.EX, XL.EY, XL.EZ, rrect(0, 0, w, h, 0.010, 4), 0.010, [rrect(0, q, w - 0.018, h * 0.36, 0.005, 3) for q in (-h * 0.225, h * 0.225)], r=0.002)
    out.append(XL.obj(coll, M, "lamp_frame", pn, fig, bm, "ext_black", ALU)); bm = bmesh.new()
    for q in (-h * 0.225, h * 0.225):
        XL.plate(bm, (cx, cy + q, z0 - 0.003), XL.EX, XL.EY, XL.EZ, rrect(0, 0, w - 0.0185, h * 0.355, 0.005, 3), 0.003, r=0.0005)
        for i in range(4):
            for j in range(2):
                XL.rev(bm, Vector((cx - 0.0285 + 0.019 * i, cy + q - 0.0085 + 0.017 * j, z0 - 0.0002)), XL.EZ, [(0.0, 0.0), (0.0078, 0.0), (0.0070, 0.0020), (0.0045, 0.0040), (0.0, 0.0050)], 14)
    out.append(XL.obj(coll, M, "lamp_leds", pn, fig, bm, "ext_led", GLASS))
    return out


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
    xl1, xl2 = LED_X                                      # две LED-фары (IMG_1612); у каталога 19/16 — галоген: на машине заказчика стоят одинаковые LED
    zl = (zc0 + zc1) / 2 + 0.008
    bm = bmesh.new()
    poly = [(X(x0p + 0.012), zc0 + 0.004), (X(x0p + 0.012), zc1 - 0.004), (X(xbr1), zc1 - 0.004), (X(xbr1), zc0 + 0.004)]
    if sx < 0: poly = poly[::-1]
    _prism_xz(bm, poly[::-1], ybr, ybr + 0.006, [_circ(X(x), z, 0.0100, 16)[::-1] for x, z in cus] + [_circ(X(x), zl, 0.0065, 12)[::-1] for x in (xl1, xl2)])
    box(bm, min(X(x0p + 0.012), X(xbr1)), max(X(x0p + 0.012), X(xbr1)), ybr, ybr + 0.05, zc0 + 0.004, zc0 + 0.010)
    out.append(F._obj(coll, M, "bracket@%s@%s" % ("561-86-8A950" if sx > 0 else "561-86-8A960", fig), bm, "black", STEEL, True))
    # --- фары
    yl = ybr + 0.006
    for x, pn, w, h, d, led in ((xl1, "561-06-83380", 0.097, 0.10, 0.085, True), (xl2, "561-06-83370", 0.097, 0.10, 0.085, True)):
        c = (X(x), yl + LFOOT + h / 2, zl + 0.005)
        bm = bmesh.new(); work_lamp(bm, c, w, h, d, led)
        FST.stud(bm, Vector((X(x), yl + 0.001, zl)), (0, -1, 0), 0.012, 0.024, conv=_bl)
        tw = 0.0023 if (sx > 0 and pn == "561-06-83380") else 0.0
        FST.nut(bm, Vector((X(x), ybr - tw, zl)), (0, -1, 0), 0.012, conv=_bl)
        out.append(F._obj(coll, M, "lamp_assembly@%s@%s" % (pn, fig), bm, "black", ALU, True))
        if tw:                                  # шайба 01643-31445 (J3220-111001 поз. 31) — под гайку шпильки фары 19, ОЦЕНКА места
            bmw = bmesh.new(); FST.ring_washer(bmw, Vector((X(x), ybr - tw, zl)), (0, 1, 0), 0.0075, 0.014, tw, conv=_bl)
            out.append(F._obj(coll, M, "washer@01643-31445@%s" % fig, bmw, "zinc", STEEL, True))
        out += led_face(coll, M, pn, fig, c, w, h, c[2] + d / 2)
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
        if zz > tz:                                          # передний фонарь: красный рассеиватель 86 × 94 мм в окне ниши (IMG_1612)
            rx, ry = X((WR[0] + WR[1]) / 2), (WR[2] + WR[3]) / 2; zq = zF(ry) - NI["d"]
            bm = bmesh.new(); XL.plate(bm, (rx, ry, zq - 0.012), XL.EX, XL.EY, XL.EZ, rrect(0, 0, 0.088, 0.097, 0.010, 4), 0.006, r=0.001)
            box(bm, rx - 0.030, rx + 0.030, ry - 0.033, ry + 0.033, tz + 0.055, zq - 0.011)
            out.append(XL.obj(coll, M, "lamp_marker", "23B-06-42460", fig, bm, "ext_black", PLASTIC))
            bm = bmesh.new(); XL.plate(bm, (rx, ry, zq - 0.006), XL.EX, XL.EY, XL.EZ, rrect(0, 0, 0.084, 0.093, 0.009, 4), 0.017, r=0.005, nr=4)
            for q in (-0.012, 0.012):
                XL.plate(bm, (rx, ry + q * 1.9, zq + 0.0105), XL.EX, XL.EY, XL.EZ, rrect(0, 0, 0.070, 0.040, 0.006, 3), 0.0016, r=0.0008)
            out.append(XL.obj(coll, M, "lens_red", pn, fig, bm, "ext_red", PLASTIC))
            continue
        bm = bmesh.new(); box(bm, *xs(tx - 0.027, tx + 0.027), ty - 0.029, ty + 0.029, zz, zz + 0.006)
        out.append(F._obj(coll, M, "lens@%s@%s" % (pn, fig), bm, "amber", PLASTIC, True))
    for dy in (-TL_B, TL_B):
        out += bolt_w(coll, M, fig, "01010-81016", "01643-31032", 0.010, 0.016, (X(xw - 0.003), ty + dy, tz), (-sx, 0, 0), 0.002, 0.020)
    # --- рабочая фара: короб 561-85-81310 (4 болта М12×20 в дне), фара 22T-06-24110 70 Вт — квадратная, чёрная рамка, жёлтое стекло (IMG_1612)
    fx, fy, fw, fh, fd = FOG
    pfig = "J3220-061002" if sx > 0 else fig
    bm = bmesh.new(); at = lambda x, y, n: Vector((X(x), y, zF(y))) + N_F * n
    wb = 0.040                                             # внутренняя щека расходится к листу (IMG_1612: x 2,297 у листа, 2,338 у рамки)
    R0 = rrect(fx - wb / 2, fy, fw + wb, fh, 0.014, 4); R1 = rrect(fx, fy, fw, fh, 0.014, 4); t_ = 0.003
    rg = []
    for R_, n_, d_ in ((R0, 0.0006, 0.0), (R1, fd, 0.0), (R1, fd, t_), (R0, 0.0006 + 0.004, t_)):
        rg.append([bm.verts.new(_bl(at(a_, b_, n_))) for a_, b_ in (XL.offset(R_, d_) if d_ else R_)])
    nq = len(rg[0])
    for i in range(3):
        for k in range(nq):
            l = (k + 1) % nq; bm.faces.new((rg[i][k], rg[i][l], rg[i + 1][l], rg[i + 1][k]))
    from mathutils.geometry import tessellate_polygon
    hb = [_circ(fx + dx, fy + dy, 0.0065, 12) for dx in (-FOG_B[0], FOG_B[0]) for dy in (-FOG_B[1], FOG_B[1])] + [_circ(fx, fy, 0.016, 20)]
    hv = [[[bm.verts.new(_bl(at(a_, b_, n_))) for a_, b_ in h] for h in hb] for n_ in (0.0006, 0.0046)]
    for ring, hh, P_ in ((rg[0], hv[0], R0), (rg[3], hv[1], XL.offset(R0, t_))):
        vs = ring + [v for h in hh for v in h]
        for a_, b_, c_ in tessellate_polygon([[Vector((u, w, 0)) for u, w in q] for q in [P_] + hb]):
            bm.faces.new((vs[a_], vs[b_], vs[c_]))
    for A_, B_ in zip(*hv):
        for k in range(len(A_)):
            l = (k + 1) % len(A_); bm.faces.new((A_[k], A_[l], B_[l], B_[k]))
    out.append(XL.obj(coll, M, "lamp_box", "561-85-81310", pfig, bm, "ext_yellow"))
    for dx in (-FOG_B[0], FOG_B[0]):
        for dy in (-FOG_B[1], FOG_B[1]):
            out += bolt_w(coll, M, pfig, "01010-81220", "01643-31232", 0.012, 0.020, at(fx + dx, fy + dy, 0.0046), N_F, 0.0023, 0.024)
    # фара: корпус 188 × 170, рамка с двойным уступом, рифлёное стекло 156 × 110
    yc_ = fy + 0.014; c = at(fx, yc_, fd - 0.010); w_, h_ = 0.188, 0.170; UX = Vector((1, 0, 0))
    bm = bmesh.new()
    XL.plate(bm, c - N_F * 0.082, UX, EV_F, N_F, rrect(0, 0, w_ - 0.030, h_ - 0.030, 0.03, 5), 0.030, r=0.012, nr=4)
    XL.plate(bm, c - N_F * 0.053, UX, EV_F, N_F, rrect(0, 0, w_ - 0.008, h_ - 0.008, 0.016, 5), 0.040, r=0.004, nr=3)
    XL.plate(bm, c - N_F * 0.014, UX, EV_F, N_F, rrect(0, 0, w_, h_, 0.012, 5), 0.016, [rrect(0, 0.004, 0.160, 0.114, 0.014, 5)], r=0.003, nr=3)
    XL.plate(bm, c + N_F * 0.0018, UX, EV_F, N_F, rrect(0, 0.004, 0.172, 0.126, 0.016, 5), 0.004, [rrect(0, 0.004, 0.158, 0.112, 0.013, 5)], r=0.0015)
    XL.plate(bm, c - N_F * 0.060 - EV_F * (h_ / 2 + 0.012), UX, EV_F, N_F, rrect(0, 0, 0.040, 0.028, 0.004, 3), 0.030, r=0.002)              # лапа с болтом вниз в прорезь короба
    out.append(XL.obj(coll, M, "lamp_work", "22T-06-24110", pfig, bm, "ext_black", ALU))
    bm = bmesh.new(); XL.plate(bm, c - N_F * 0.010, UX, EV_F, N_F, rrect(0, 0.004, 0.157, 0.111, 0.012, 5), 0.0055, r=0.001)
    for k in range(17):                                              # вертикальное рифление рассеивателя
        XL.plate(bm, c - N_F * 0.0046 + UX * (-0.072 + 0.009 * k) + EV_F * 0.004, UX, EV_F, N_F, rrect(0, 0, 0.0062, 0.102, 0.002, 2), 0.0012, r=0.0006)
    out.append(XL.obj(coll, M, "lamp_glass", "22T-06-24110", pfig, bm, "ext_lamp_yellow", GLASS))
    g = Vector((X(fx), fy, zF(fy)))
    bm = bmesh.new(); rev(bm, g + N_F * 0.003, -N_F, [(0.006, 0.0), (0.0185, 0.0), (0.0185, 0.003), (0.0148, 0.003), (0.0148, 0.003 + AP["t"]),
                                                    (0.0185, 0.003 + AP["t"]), (0.0185, 0.006 + AP["t"]), (0.006, 0.006 + AP["t"])], 24)   # втулка в отверстии Ø30 лицевого листа
    out.append(F._obj(coll, M, "grommet@08037-03614@%s" % pfig, bm, "rubber", RUBBER, True))
    return out


# ---------------------------------------------------------------- крышки, датчик, жгуты
def covers_and_harness(coll, M, sx):
    out = []
    fig = "J3220-111001" if sx > 0 else "J3220-111010"
    X = lambda x: sx * x
    # крышка 561-54-86910 / 86920 (2 болта М10×20): гнутый лист 2 мм под платформой опоры кабины / площадкой палубы, закрывает её сзади;
    # болты — сквозь полку платформы с внутренней стороны (рис. 449 поз. 5–7, рис. 466 поз. 6–8); размеры — ОЦЕНКА
    bm = bmesh.new()
    if sx > 0:
        xa, xb, zb, y0, y1, xh, zh, ys = PLT[0] + 0.0122, PLT[1] - 0.010, 4.2490, Y_ARM + 0.012, Y_MNT - 0.056, PLT[0], 4.268, (2.840, 2.920)
    else:
        px, pz = DECK_PADS[0]; xa, xb, zb, y0, y1, xh, zh, ys = px - 0.0408, px + 0.0405, pz - 0.0445, Y_ARM + 0.010, Y_MNT - 0.034, px - 0.049, pz - 0.030, CV6_Y
    XL.plate(bm, (0, 0, zb), XL.EX, XL.EY, XL.EZ, [(xa, y0), (xb, y0), (xb, y1), (xa, y1)], 0.002, r=0.0005)
    XL.plate(bm, (xa, 0, 0), XL.EZ, XL.EY, XL.EX, XL.rpoly([(zb, y0), (zb + 0.044, y0), (zb + 0.044, y1), (zb, y1)], [0.0, 0.006, 0.006, 0.0], 3), 0.002, [_circ(zh, y, 0.0055, 12) for y in ys], r=0.0005)
    if sx < 0:
        mirror_bm(bm)
    for y in ys:                                     # приварные гайки М10 на крышке
        FST.nut(bm, Vector((X(xa + 0.0018), y, zh)), (sx, 0, 0), 0.010, 0.008, conv=_bl)
    out.append(F._obj(coll, M, "cover@%s@%s" % ("561-54-86910" if sx > 0 else "561-54-86920", fig), bm, "yellow", STEEL, True))
    for y in ys:
        out += bolt_w(coll, M, fig, "01010-81020", "01643-31032", 0.010, 0.020, Vector((X(xh), y, zh)), (-sx, 0, 0), 0.002, 0.020)
    if sx > 0:
        # пластина 569-54-81391 спереди на вырезе верхней кромки лицевого листа (рис. 449 поз. 2, болты 3 М10×25 спереди, гайки приварены сзади)
        bm = bmesh.new(); yp = 2.905; oo = Vector((0.0, yp, zF(yp))) + N_F * 0.0003
        XL.plate(bm, oo, (1, 0, 0), EV_F, N_F, XL.rpoly([(NOT[0] - 0.045, 0.0), (NOT[1] + 0.045, 0.0), (NOT[1] + 0.045, 0.081), (NOT[0] - 0.045, 0.081)], 0.006, 3), 0.0045,
                 [_circ(x, (PL2_Y - yp) / EV_F.y, 0.0055, 12) for x in PL2_X], r=0.0015)
        out.append(F._obj(coll, M, "plate@569-54-81391@%s" % fig, bm, "yellow", STEEL, True))
        for x in PL2_X:
            out += bolt_w(coll, M, fig, "01010-81025", "01643-31032", 0.010, 0.025, Vector((x, PL2_Y, zF(PL2_Y))) + N_F * 0.0048, N_F, 0.002, 0.020)
        # VHMS: датчик температуры воздуха 7861-93-3520 под крышкой 561-97-8A460 (2 болта М10×60) под консолью — ОЦЕНКА места
        yq = yB(1.78) - 0.0002; sp = Vector((1.70, yB(1.70) + 0.001, 4.47))
        bm = bmesh.new(); rev(bm, sp, (0, -1, 0), [(0.0001, 0.0), (0.011, 0.0), (0.011, 0.012), (0.0085, 0.012), (0.0085, 0.045), (0.0001, 0.045)], 24)
        out.append(F._obj(coll, M, "sensor_temperature@7861-93-3520@J3220-061002", bm, "black", STEEL, True))
        bm = bmesh.new(); bx = [(1.62, 4.42), (1.78, 4.42), (1.78, 4.52), (1.62, 4.52)]
        XL.plate(bm, (0, yq - 0.062, 0), XL.EX, XL.EZ, XL.EY, bx, 0.003, [_circ(x, 4.47, 0.0055, 12) for x in (1.635, 1.765)], r=0.001)
        for xa_ in (1.62, 1.777):
            XL.plate(bm, (xa_, 0, 0), XL.EZ, XL.EY, XL.EX, [(4.42, yq - 0.0605), (4.52, yq - 0.0605), (4.52, yB(xa_) + 0.0004), (4.42, yB(xa_) + 0.0004)], 0.003, r=0.0008)
        out.append(F._obj(coll, M, "cover@561-97-8A460@J3220-061002", bm, "yellow", STEEL, True))
        for x in (1.635, 1.765):
            out += bolt_w(coll, M, "J3220-061002", "01010-81060", "01643-31032", 0.010, 0.060, Vector((x, yq - 0.062, 4.47)), (0, -1, 0), 0.002, 0.020)
    else:
        # кожух жгута 561-85-81360 (2 болта М10×40): швеллер 70 × 30 × 3 мм на задней стенке консоли; болты — сквозь стенку швеллера и консоль
        bm = bmesh.new(); hw, dc = 0.035, 0.030; ob = W_out(CV_X, 0.0, 0.0003); uw = EU_W
        XL.plate(bm, ob - N_W * dc, uw, XL.EY, N_W, XL.rpoly([(-hw, CV_L[0]), (hw, CV_L[0]), (hw, CV_L[1]), (-hw, CV_L[1])], 0.004, 3), 0.003, [_circ(0.0, y, 0.0055, 12) for y in CV_Y], r=0.001)
        for u in (-hw, hw - 0.003):
            XL.plate(bm, ob + uw * u, N_W, XL.EY, uw, [(-dc + 0.001, CV_L[0]), (0.0, CV_L[0]), (0.0, CV_L[1]), (-dc + 0.001, CV_L[1])], 0.003, r=0.0008)
        for y in CV_Y:                                # дистанционные втулки под болты
            rev(bm, ob + Vector((0, y, 0)) - N_W * (dc - 0.0028), N_W, [(0.0056, 0.0), (0.009, 0.0), (0.009, dc - 0.0028), (0.0056, dc - 0.0028)], 16)
        out.append(F._obj(coll, M, "cover@561-85-81360@%s" % fig, _mir(bm, sx), "yellow", STEEL, True))
        for y in CV_Y:
            q = ob + Vector((0, y, 0)) - N_W * dc
            out += bolt_w(coll, M, fig, "01010-81040", "01643-31032", 0.010, 0.040, Vector((-q.x, q.y, q.z)), Vector((N_W.x, 0, -N_W.z)), 0.002, 0.020)
    out += harness_system(coll, M, sx)
    return out



# ---------------------------------------------------------------- жгуты (J3220-111001 поз. 22…31, 111010 поз. 19…34, 061002 поз. 9…13)
# Трасса (22.12.2026, рис. 449 и 466 деталь A: болты скоб вертикальны, жгуты лежат НА верхнем листе консоли): из-за стойки рамы над задней
# кромкой фланца, вдоль верха консоли, сквозь проход HB внутрь — к фарам, указателю и рабочей фаре. Крепление — 5 скоб 04434-51010 и 3 хомута
# 08053-01510 на приварных бобышках (резьба М10), 4 стяжки 08034-20519 между ними. Было: внутри короба по задней стенке.
ROUTE = [(X_I + 0.075 + 0.0460 * k, Z_HR) for k in range(14)]               # (x, z): от фланца (1,57 + 22 мм) до прохода HB; шаг был 55 мм при X_I 1,45
CLIP_I = [1, 3, 5, 7, 9]          # скобы 04434-51010 (индексы точек ROUTE)
CLAMP_I = [10, 11, 12]            # хомуты 08053-01510
BAND_I = [2, 4, 6, 8]             # стяжки 08034-20519
POCK_HOLE = (2.35, 2.58)          # втулка жгута в задней стенке кармана (Ø20)
FOG_CLIP = (2.30, 2.73)           # хомут 08053-01510 жгута противотуманки на переднем листе изнутри
RH_CLIPS = [2.700, 2.632]         # R.H.: скобы 04434-50810 жгута 561-84-86440 на задней стенке консоли под кожухом (y кабеля)
RH_ENTRY = (CV_X, 2.560)          # R.H.: проход жгута в консоль сквозь заднюю стенку (Ø21)


def S_rear(x, z, off=0.0):
    """Точка над верхним листом консоли (отступ вверх)."""
    return Vector((x, Y_ARM + off, z))


def W_out(x, y, off=0.0):
    """Точка у наружной поверхности задней стенки консоли (off > 0 — назад от неё)."""
    return Vector((x, y, zR(x))) - N_W * off


def S_front(x, y, off=0.0):
    """Точка на внутренней поверхности лицевого листа (+ отступ назад)."""
    return Vector((x, y, zF(y))) - N_F * (AP["t"] + off)


def cable(bm, pts, r=0.005, seg=12):
    """Кабель по ломаной с плавными гибами (R 25 мм, где позволяет длина участков)."""
    import hd785_deck as DK
    q = [Vector(pts[0])]
    for p in pts[1:]:
        if (Vector(p) - q[-1]).length > 0.003: q.append(Vector(p))
    k = 1
    while k < len(q) - 1:                                     # лишние точки на прямой
        if (q[k] - q[k - 1]).angle(q[k + 1] - q[k]) < 1e-3: q.pop(k)
        else: k += 1
    DK.pipe(bm, q, r, 0.025, seg)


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
    side = t_.cross(N_R).normalized()
    return S_rear(x, y) - side * 0.022, N_R, side            # точка бобышки на листе, нормаль вверх, направление к кабелю (болт — позади трассы)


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
    head = lambda d: [Vector((1.40, 2.842 - d, 4.222 - d * 0.5)), Vector((xi + 0.036, 2.842 - d, 4.222 - d * 0.5)), Vector((xi + 0.040, 2.842 - d, 4.330))]    # из-за стойки над задней кромкой фланца
    dn_ = lambda dz: [Vector((HB[0], Y_ARM + 0.020, HB[1] + dz)), Vector((HB[0], Y_ARM - 0.030, HB[1] + dz))]                                         # вниз сквозь проход HB
    main = head(0.012) + [S_rear(x, z, C1) for x, z in ROUTE] + dn_(-0.007)
    sec = head(0.0) + [S_rear(x, z, C2) for x, z in ROUTE] + dn_(0.007)
    tl = turn_lamp_pos()
    ph = Vector((POCK_HOLE[0], POCK_HOLE[1], zPB(POCK_HOLE[1]) - PW * KF))
    x0p = POCK[0]
    backs = [Vector((LED_X[k] + dx, 2.535, zPB(2.535) + 0.022)) for k, dx in ((0, -0.02), (1, 0.02))]
    br_pock = main + [Vector((2.30, 2.690, 4.340)), ph - N_F * 0.045, ph + N_F * 0.014, backs[0]]          # за карманом вниз к проходу в его задней стенке
    br_pock2 = [ph - N_F * 0.02, ph + N_F * 0.012, backs[1]]
    br_turn = [ph - N_F * 0.02, ph + N_F * 0.012, Vector((2.42, 2.56, zPB(2.56) + 0.020)), Vector((tl[0] - 0.0330, 2.56, zPB(2.56) + 0.030))]   # за фарами к внутреннему боку указателя
    fogp = S_front(FOG[0], FOG[1], -AP["t"] * 0.5)
    fcp = _clip_frame_front(*FOG_CLIP)
    flc = fcp[0] + fcp[1] * (BOSS_H + 0.0012 + LOOP_R) + fcp[2] * 0.022
    br_fog = sec + [flc - Vector((0.012, -0.012, 0)), flc + Vector((0.02, 0, 0)), fogp - N_F * 0.045, fogp - N_F * 0.024]                  # до разъёма с колпачком у втулки
    hm = "561-84-86160" if sx > 0 else "561-84-86170"
    bm = bmesh.new()
    for pl in (br_pock, br_pock2, br_turn): cable(bm, pl, 0.005 if pl is br_pock else 0.0042)
    out.append(F._obj(coll, M, "harness@%s@%s" % (hm, fig), _mir(bm, sx), "rubber", 1500.0, True))
    cfog = Vector((FOG[0], FOG[1], zF(FOG[1]))) + N_F * (FOG[4] * 0.55)
    pig = [fogp - N_F * 0.024, fogp + N_F * 0.012, Vector((cfog.x, cfog.y - 0.008, cfog.z - 0.045 - 0.003))]   # от разъёма сквозь втулку к фаре
    bm = bmesh.new(); cable(bm, br_fog); cable(bm, pig)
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
        # жгут 561-84-86440 рабочей фары R.H.: с палубы вниз под кожухом 561-85-81360 по задней стенке консоли на 2 скобах 04434-50810
        # (+ 04434-50610 на первом болте), сквозь проход RH_ENTRY внутрь консоли, над карманом к фаре; колпачок 09415-02520; стяжка 08034-20834
        fr_ = rh_clip_frames()
        lc = [f[0] + f[1] * (BOSS_H + 0.0012 + LOOP_R) + f[2] * 0.022 for f in fr_]
        up = lc[0] + Vector((0, 0.27, 0)); ent = W_out(CV_X, RH_ENTRY[1], 0.0)
        ext = [up, Vector((lc[0].x, 2.80, lc[0].z))] + lc + [Vector((lc[1].x, RH_ENTRY[1] + 0.004, lc[1].z + 0.004)), ent + N_W * 0.030]
        intp = [ext[-1], ent + N_W * 0.045, Vector((2.545, 2.690, 4.330)), Vector((2.470, 2.712, 4.440)), Vector((2.452, 2.716, 4.452))]
        bm = bmesh.new(); cable(bm, ext[:-1] + intp)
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


def rh_clip_frames():
    """Скобы жгута R.H. на задней стенке консоли под кожухом: (точка бобышки, нормаль наружу, направление к кабелю)."""
    return [(W_out(CV_X + 0.011, y, 0.0), -N_W, -EU_W) for y in RH_CLIPS]


def clip_bosses(sx):
    """Бобышки Ø20 × 14 с резьбой М10 (сверло Ø8,5) под болты скоб и хомутов, в координатах +x: (точка на листе, нормаль)."""
    out = [_clip_frame_rear(i)[:2] for i in CLIP_I + CLAMP_I] + [_clip_frame_front(*FOG_CLIP)[:2]]
    if sx < 0:
        out += [f[:2] for f in rh_clip_frames()]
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
    """Вязкая опора кабины 569-54-82373: фланец 172 × 168 × 16 мм на 4 болтах М20×65 (01010-62065, шайбы 01643-32060),
    банка Ø120 × 100 вниз, шпилька М30 вверх с резиновым буфером; сверху кронштейн кабины 561-54-8H141, шайба 01643-33080,
    гайка с буртом 01596-03024. Размеры — ОЦЕНКА по рис. 449 / 451 (пропорции к болтам М20)."""
    out = []
    bm = bmesh.new()
    # фланец с 4 отверстиями Ø21 — сразу контуром (20.12.2026: прежнее булево по телу из трёх оболочек срезало купол, шпилька
    # с кронштейном висели в воздухе — найдено проверкой qa/floating.py)
    _prism_xz(bm, [(x - 0.086, z - 0.084), (x + 0.086, z - 0.084), (x + 0.086, z + 0.084), (x - 0.086, z + 0.084)], y_seat, y_seat + 0.016,
              [_circ(x + dx, z + dz, 0.0105, 12)[::-1] for dx in (-VMB[0], VMB[0]) for dz in (-VMB[1], VMB[1])])
    rev(bm, Vector((x, y_seat - 0.100, z)), (0, 1, 0), [(0.0001, 0.0), (0.056, 0.0), (0.060, 0.006), (0.060, 0.100), (0.0001, 0.100)], 48)
    rev(bm, Vector((x, y_seat + 0.016, z)), (0, 1, 0), [(0.0001, 0.0), (0.040, 0.0), (0.040, 0.012), (0.030, 0.024), (0.0001, 0.024)], 48)
    out.append(F._obj(coll, M, "viscous_mount@569-54-82373@%s" % fig, bm, "black", STEEL, True))
    bm = bmesh.new(); FST.stud(bm, Vector((x, y_seat + 0.040, z)), (0, 1, 0), 0.030, 0.075, conv=_bl)
    out.append(F._obj(coll, M, "stud@569-54-82373@%s" % fig, bm, "zinc", STEEL, True))
    for dx in (-VMB[0], VMB[0]):
        for dz in (-VMB[1], VMB[1]):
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
    XL.mats(M); out = []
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
        pass                                  # 22.12.2026: отверстия под болты фланца строятся вместе с полкой и головой стойки (hd785_frame.post_flange / post_head)
    return flange, block


def patch_post(fr):
    """Наружные полки и головы стоек площадки в готовой раме — заново под 11 + 5 болтов новой раскладки (рис. 440, 449; IMG_1584): полка расширена
    назад у головы, блок до y 2,385; сквозные Ø24 в полке, резьба М22 (Ø19,3 × 40) в блоке. Возвращает (удалено оболочек, объём до, после)."""
    bm = bmesh.new(); bm.from_mesh(fr.data); v0 = F._volume(bm); seen, kill, n = set(), [], 0
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; isl = []; seen.add(v.index)
        while st:
            a = st.pop(); isl.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen: seen.add(b.index); st.append(b)
        xs = [abs(q.co.x) for q in isl]; ys = [q.co.z for q in isl]; zs = [-q.co.y for q in isl]
        near = lambda a_, b_: abs(a_ - b_) < 0.003
        fl_ = near(min(xs), 1.438) and near(max(xs), 1.450) and near(min(ys), 1.345) and near(max(ys), F.POST_TOP)
        hd_ = near(max(xs), 1.438) and near(max(ys), 2.86) and (near(min(ys), 2.44) or near(min(ys), 2.385)) and min(xs) > 1.2
        if fl_ or hd_: kill += isl; n += 1
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    for sx in (1, -1):
        nb = bmesh.new(); F.post_flange(nb, sx); F.post_head(nb, sx, bolt_rows(sx)); me = bpy.data.meshes.new("post"); nb.to_mesh(me); nb.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    v1 = F._volume(bm); bm.to_mesh(fr.data); bm.free(); fr.data.update()
    return n, v0, v1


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
            holes = [_circ(px, pz, 0.065, 32)[::-1]] + [_circ(px + dx, pz + dz, 0.00875, 12)[::-1] for dx in (-VMB[0], VMB[0]) for dz in (-VMB[1], VMB[1])]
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
