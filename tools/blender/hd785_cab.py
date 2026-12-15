# -*- coding: utf-8 -*-
"""Кабина HD785-7, система cab_k0: вариант 086 (маяк, VHMS, Payload Meter, автосмазка).
НЕ ПОДКЛЮЧЁН (решение 14.12.2026): вариант 318 (cab_k0) в модели не используется. Модель кабины — hd785_cab_body, hd785_cab_dash,
hd785_cab_controls (серия K0200-296, подключены в hd785.py). Этот файл оставлен для сравнения вариантов и не должен импортироваться вместе с серией 296.

РИСУНКИ КАТАЛОГА (серия «Cab and Cab Floor Group», серийный диапазон DB1A0001-):
  K0200-318051  реле маяка (3/3), 1 поз.
  K0200-318053  пульт управления полом: контроллеры ATC и RHC, кронштейн, крепёж
  K0200-318057  датчик угла Payload Meter и реле (3 шт. 569-06-61960, 1 шт. 569-06-61970)
  K0200-318058  VHMS / KOMTRAX: контроллер, кронштейн, жгут, разъём, клипсы, крепёж
  K0200-318060  контроллер автосмазки: блок, переключатель, жгут, реле, крепёж
Серия «Cab and Floor Frame Group» (K0200-296051, 296053, 296057, 296058, 296059) содержит те же позиции
с альтернативами A2 (другие номера контроллеров). Одна физическая деталь — одна серия, поэтому в модель входит
серия 318 (базовая комплектация без альтернатив A2); серия 296 — не моделируется (см. skip узла cab.json).

ТОЧКА ВХОДА: build_cab(coll, M) — M = mlib.std_mats(). Координаты — как в hd785.py (Godot: x влево, y вверх,
z вперёд; перевод в Blender — mlib.B). Пол кабины FL = 3.27 (hd785.py: CAB_FL = DECK + 0.07).

КАЖДАЯ ПОЗИЦИЯ КАТАЛОГА — ОТДЕЛЬНЫЙ ОБЪЕКТ «метка@номер@рисунок» (Blender дописывает .001 у повторов), со
свойством mass (кг). Количество объектов по ключу (рисунок, номер) равно количеству на машину; сверка — скриптом
tools/hd785_catalog/check_node.py по узлу tools/hd785_catalog/nodes/cab.json.

ГЕОМЕТРИЯ ДЕТАЛЕЙ — по типу позиции и обозначению (ОЦЕНКА, размеры без источника):
  болт с шестигранной головой (01010-DDLLL): головка — шестигранная призма, AF = 1,7·d, высота головы 0,7·d;
     стержень Ø d, длина L (код: DD — диаметр, LL — длина в мм);
  болт с внутренним шестигранником (01252-DDLL): головка — цилиндр Ø 1,66·d, высота d;
  винт (01023/01245-DDLL): головка — цилиндр Ø 1,8·d, высота 0,6·d; стержень Ø d, длина L;
  гайка шестигранная (01580-DDh): призма AF = 1,7·d с отверстием под резьбу, высота h (код: LL = высота);
  шайба плоская (01643/01601/01602-DDOD): кольцо Ø OD (код: LL = наружный Ø), внутр. Ø d+0,5, толщина 0,25·d;
  кронштейн, контроллер, реле, датчик, усилитель, переключатель, разъём, пластина: параллелепипед по габаритам
     из рисунка (см. таблицы BRACKET_MM / UNIT_MM); клипсы, ленты, втулка, жгут — упрощённые формы;
  жгут: трубка Ø 16 мм (проводники + оплётка) по условной трассе.
Для ОЦЕНОК: габариты блоков и шайб с «оценка». Вес: сталь × 7850; пластик, резина и блоки электроники × 1150
(корпус блока — пластик с алюминиевыми вставками, вставки не моделируются, вес занижен — см. notes узла).

РАСПОЛОЖЕНИЕ: НЕТ ДАННЫХ по точным местам монтажа (рисунок каталога разнесённый, координаты кабины по нему не
снимаются; мануал по расположению этих блоков в разделе «Cab» не просматривался). Позиции расставлены полочно
в зонах салона (ZONES), детали лежат на полу кабины, без взаимных пересечений в зоне. Это временная раскладка
для учебного двойника; до утверждения координат заказчиком состав и веса — проверены, положения — нет.

ВАРИАНТЫ: в модель не ставятся альтернативы A2 (их на машине нет), ссылки «(561-06-86183)», «(561-06-86192)»
— кронштейны реле и предохранителей рисунка K0200-318048A (узел электрики) и «(561-07-87350)» — кронштейн
сиденья пассажира (рисунок 296047/318047) — ведёт другой узел (см. skip в cab.json).
"""
import re
import bmesh
import mlib

FL = 3.27                      # пол кабины, Godot y (hd785.py: CAB_FL)
FL_BASE = FL + 0.02            # низ деталей: над ковриком (до FL+0.012) и рифлёнкой (до FL+0.017) из cab_int.py
GAP = 0.012                    # зазор между деталями на полу, м
MM = 0.001

RHO = {"steel": 7850.0, "plastic": 1150.0}   # кг/м³: металл; пластик, резина и блоки электроники

# зоны салона (Godot x, x, z, z), оценка по cab_int.py: кресло оператора x≈2.21, z≈3.12; пол FL
ZONE_OF = {
    "K0200-318051": "front",
    "K0200-318057": "front",
    "K0200-318053": "front",
    "K0200-318058": "vhms",
    "K0200-318060": "grease",
}
# свободные места пола по карте зазоров от соседних узлов (cabk0/free_map.py): ОЦЕНКА расположения
ZONES = {
    "front":  (1.24, 1.60, 3.48, 3.84),   # передний правый угол пола: пульт ATC/RHC, реле, датчик угла
    "vhms":   (2.50, 2.60, 2.52, 2.84),   # задний левый, у борта: правее стойки двери (x 2,44–2,48), ОЦЕНКА
    "grease": (1.40, 1.58, 2.44, 2.88),   # задний правый: контроллер автосмазки
}

# габариты блоков и кронштейнов, м (ОЦЕНКА по рисункам каталога)
BRACKET_MM = {"561-06-86131": (0.20, 0.004, 0.12), "561-97-82112": (0.14, 0.003, 0.11),
              "561-97-85180": (0.08, 0.003, 0.06), "561-95-84390": (0.10, 0.003, 0.06)}
UNIT_MM = {
    "7818-64-5011": (0.20, 0.06, 0.14),     # контроллер ATC
    "7818-65-8004": (0.12, 0.05, 0.08),     # контроллер RHC
    "7826-13-8514": (0.16, 0.04, 0.12),     # контроллер KOMTRAX (VHMS)
    "561-95-84350": (0.14, 0.06, 0.10),     # контроллер автосмазки
    "561-95-84370": (0.05, 0.04, 0.03),     # переключатель
    "569-06-61960": (0.04, 0.05, 0.035),    # реле (маяк / общее)
    "569-06-61970": (0.035, 0.04, 0.03),    # реле
    "7861-93-5350": (0.06, 0.04, 0.05),     # датчик угла Payload Meter
    "6215-81-8152": (0.10, 0.025, 0.08),    # усилитель
    "569-97-82310": (0.05, 0.03, 0.03),     # разъём
    "569-97-82120": (0.09, 0.002, 0.07),    # пластина (сталь)
}
CLIP = (0.020, 0.012, 0.008)
BAND = (0.14, 0.004, 0.002)


def _code(pn):
    """Номер вида 01010-81016 → (диаметр мм, длина/высота мм) по пятизначному коду: DD=code[1:3], LL=code[3:5]."""
    m = re.match(r"^\d{5}-(\d{5})$", pn)
    if not m:
        return None
    c = m.group(1)
    return int(c[1:3]), int(c[3:5])


def _kind(name):
    n = name.lower()
    if n.startswith("bolt, hexagon socket"): return "bolt_socket"
    if n.startswith("bolt"): return "bolt"
    if n.startswith("screw"): return "screw"
    if n.startswith("washer"): return "washer"
    if n.startswith("nut"): return "nut"
    if n.startswith("clip"): return "clip"
    if n.startswith("band"): return "band"
    if n.startswith("grommet"): return "grommet"
    if n.startswith("shim"): return "shim"
    if n.startswith("wiring harness"): return "harness"
    if n.startswith("connector"): return "connector"
    if n.startswith("plate"): return "plate"
    if n.startswith("bracket"): return "bracket"
    if n.startswith("relay,beacon"): return "relay"
    if n.startswith("relay"): return "relay"
    if n.startswith("sensor"): return "sensor"
    if n.startswith("amplifier"): return "amplifier"
    if n.startswith("switch"): return "switch"
    if "controller, atc" in n: return "unit"
    if "controller, rhc" in n: return "unit"
    if "komtrax" in n: return "unit"
    if n.startswith("controller"): return "unit"
    raise ValueError("нет правила для позиции: " + name)


def _label(kind, name):
    return {"relay": "relay_beacon" if name.lower().startswith("relay,beacon") else "relay",
            "sensor": "sensor_angle", "unit": "controller"}.get(kind, kind)


def _spec(kind, name, pn):
    """→ (метка, материал, ключ плотности, [примитивы]). Примитивы — в м, относительно начала координат Godot."""
    code = _code(pn)
    if kind in ("bolt", "bolt_socket", "screw"):
        d, L = code if code else (8, 20)
        if kind == "bolt":
            hd = 0.7 * d * MM
            pr = [("cyl", 0.9815 * d * MM, hd, (0, hd / 2, 0), "y", 6),
                  ("cyl", d / 2 * MM, L * MM, (0, -L * MM / 2, 0), "y", 16)]
        elif kind == "bolt_socket":
            hd = d * MM
            pr = [("cyl", 0.83 * d * MM, hd, (0, hd / 2, 0), "y", 24),
                  ("cyl", d / 2 * MM, L * MM, (0, -L * MM / 2, 0), "y", 16)]
        else:
            hd = 0.6 * d * MM
            pr = [("cyl", 0.9 * d * MM, hd, (0, hd / 2, 0), "y", 20),
                  ("cyl", d / 2 * MM, L * MM, (0, -L * MM / 2, 0), "y", 16)]
        return _label(kind, name), "zinc", "steel", pr
    if kind == "nut":
        d, h = code if code else (8, 6.5)                 # гайка 20T-54-78140: код не разобран — M8, h 6,5 (НЕТ ДАННЫХ)
        return "nut", "zinc", "steel", [("hexnut", 0.9815 * d * MM, d / 2 * MM + 0.0002, h * MM, (0, h * MM / 2, 0))]
    if kind == "washer":
        d, od = code if code else (6, 12)
        t = max(0.5, 0.25 * d) * MM
        return "washer", "zinc", "steel", [("ring", od / 2 * MM, (d + 0.5) / 2 * MM, t, (0, t / 2, 0), "y")]
    if kind == "grommet":
        return "grommet", "rubber", "plastic", [("ring", 0.0125, 0.006, 0.008, (0, 0.004, 0), "y")]
    if kind == "shim":
        return "shim", "steel_light", "steel", [("ring", 0.007, 0.0035, 0.001, (0, 0.0005, 0), "y")]
    if kind == "clip":
        return "clip", "black", "plastic", [("box", CLIP, (0, 0, 0))]
    if kind == "band":
        return "band", "black", "plastic", [("box", BAND, (0, 0, 0))]
    if kind == "harness":
        # трасса жгута: условная, вдоль зоны установки — ОЦЕНКА (длина 0,2…0,36 м, по месту в салоне)
        if pn == "561-97-82213":
            pts = [(0, 0, 0), (0, 0, 0.14), (0.03, 0, 0.14), (0.03, 0, 0.22)]
        else:
            pts = [(0, 0, 0), (0, 0, 0.22), (0.03, 0, 0.22), (0.03, 0, 0.36)]
        return "harness", "hose", "plastic", [("tube", pts, 0.008)]
    if kind == "connector":
        return "connector", "black", "plastic", [("box", UNIT_MM[pn], (0, 0, 0))]
    if kind == "plate":
        return "plate", "steel", "steel", [("box", UNIT_MM[pn], (0, 0, 0))]
    if kind == "bracket":
        return "bracket", "steel", "steel", [("box", BRACKET_MM.get(pn, (0.10, 0.003, 0.08)), (0, 0, 0))]
    if kind == "relay":
        return _label(kind, name), "black", "plastic", [("box", UNIT_MM[pn], (0, 0, 0))]
    if kind == "sensor":
        return "sensor_angle", "black", "plastic", [("box", UNIT_MM[pn], (0, 0, 0))]
    if kind == "amplifier":
        return "amplifier", "black", "plastic", [("box", UNIT_MM[pn], (0, 0, 0))]
    if kind == "switch":
        return "switch", "black", "plastic", [("box", UNIT_MM[pn], (0, 0, 0))]
    if kind == "unit":
        return _unit_label(pn), "black", "plastic", [("box", UNIT_MM[pn], (0, 0, 0))]
    raise ValueError(kind)


def _unit_label(pn):
    return {"7818-64-5011": "controller_atc", "7818-65-8004": "controller_rhc",
            "7826-13-8514": "controller_komtrax", "561-95-84350": "controller_autogrease"}[pn]


# ---------------------------------------------------------------- построение и вес

def _make(coll, M, label, pn, fig, mat_key, rho_key, prims):
    """Одна позиция → один объект: примитивы склеиваются, перенос в начало координат, вес = объём × плотность."""
    parts = []
    for i, p in enumerate(prims):
        nm = "%s_%d" % (label, i)
        mat = M[mat_key]
        if p[0] == "box":
            parts.append(mlib.box(coll, nm, p[1], p[2], mat, bevel=0))
        elif p[0] == "cyl":
            parts.append(mlib.cyl(coll, nm, p[1], p[2], p[3], mat, axis=p[4], seg=p[5], bevel=0))
        elif p[0] == "hexnut":
            _, rc, ri, h, off = p
            hexo = mlib.cyl(coll, nm, rc, h, off, mat, axis="y", seg=6, bevel=0)
            hole = mlib.cyl(coll, nm + "_h", ri, h + 0.004, off, mat, axis="y", seg=16, bevel=0)
            mlib.cut(hexo, hole)
            parts.append(hexo)
        elif p[0] == "ring":
            _, ro, ri, t, off, ax = p
            ring = mlib.cyl(coll, nm, ro, t, off, mat, axis=ax, seg=24, bevel=0)
            hole = mlib.cyl(coll, nm + "_h", ri, t + 0.004, off, mat, axis=ax, seg=24, bevel=0)
            mlib.cut(ring, hole)
            parts.append(ring)
        elif p[0] == "tube":
            parts.append(mlib.tube(coll, nm, p[1], p[2], mat, seg=8))
        else:
            raise ValueError(p[0])
    obj = parts[0] if len(parts) == 1 else mlib.join(coll, label, parts)
    # запечь перенос в данные меша (матрица — единичная), чтобы координаты вершин были в системе сцены
    bpy_ops_apply(obj)
    obj.name = "%s@%s@%s" % (label, pn, fig)
    vol = _volume(obj)
    obj["mass"] = float(vol * RHO[rho_key])
    return obj


def bpy_ops_apply(obj):
    import bpy
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    obj.select_set(False)


def _volume(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    v = abs(bm.calc_volume())
    bm.free()
    return v


def _extent_g(obj):
    """Габарит меша в системе Godot: (xmin, ymin, zmin, xmax, ymax, zmax); g = (X, Z, −Y) Blender."""
    xs, ys, zs = [], [], []
    for v in obj.data.vertices:
        xs.append(v.co.x); ys.append(v.co.z); zs.append(-v.co.y)
    return min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)


def _move_to(obj, tx, ty, tz):
    """Сдвиг детали так, чтобы её минимальный угол стал (tx, ty, tz) в Godot."""
    x0, y0, z0, _, _, _ = _extent_g(obj)
    dgx, dgy, dgz = tx - x0, ty - y0, tz - z0
    d = (dgx, -dgz, dgy)                      # перевод вектора Godot → Blender
    for v in obj.data.vertices:
        v.co.x += d[0]; v.co.y += d[1]; v.co.z += d[2]
    obj.data.update()


class _Shelf:
    """Полочная раскладка в зоне салона: ряды по полу зоны, полный пол — следующий слой поверх всех деталей слоя.
    Слои не пересекаются по высоте, в слое детали не перекрывают друг друга по контуру (зазор GAP)."""

    def __init__(self):
        self.st = {}

    def place(self, zone, obj):
        x0, x1, z0, z1 = ZONES[zone]
        ex = _extent_g(obj)
        dx, dy, dz = ex[3] - ex[0], ex[4] - ex[1], ex[5] - ex[2]
        s = self.st.setdefault(zone, {"base": FL_BASE, "top": FL_BASE, "cx": x0, "cz": z0, "rd": 0.0, "layers": 1})
        if s["cx"] + dx > x1 and s["cx"] > x0 + 1e-9:          # следующий ряд
            s["cx"] = x0
            s["cz"] += s["rd"] + GAP
            s["rd"] = 0.0
        if s["cz"] + dz > z1 and s["cz"] > z0 + 1e-9:          # пол зоны полон — новый слой поверх
            s["base"] = s["top"] + GAP
            s["layers"] += 1
            s["cx"], s["cz"], s["rd"] = x0, z0, 0.0
        px, pz = s["cx"], s["cz"]
        s["cx"] += dx + GAP
        s["rd"] = max(s["rd"], dz)
        s["top"] = max(s["top"], s["base"] + dy)
        _move_to(obj, px, s["base"], pz)

    def report(self):
        return {z: {"слоёв": s["layers"], "высота_м": round(s["top"] - FL, 3)} for z, s in self.st.items()}


def build_cab(coll, M, rows=None):
    """Строит все позиции узла cab_k0. Возвращает список объектов; свойство mass — кг."""
    shelf = _Shelf()
    objs = []
    for fig, item, pn, name, qty in (rows if rows is not None else ROWS):
        kind = _kind(name)
        label_pn = pn
        for _ in range(int(qty)):
            label, mat_key, rho_key, prims = _spec(kind, name, pn)
            o = _make(coll, M, label, label_pn, fig, mat_key, rho_key, prims)
            shelf.place(ZONE_OF[fig], o)
            objs.append(o)
    print("РАСКЛАДКА ЗОН:", shelf.report())
    return objs


# ---------------------------------------------------------------- ведомость каталога (zdata.json, рисунки узла)
# (рисунок, номер item, номер детали, название, количество); альтернативы A2 и ссылки «(…)» не входят
ROWS = [
    ('K0200-318051', '1', '569-06-61960', 'Relay,Beacon Lamp', 1),
    ('K0200-318053', '1', '561-06-86131', 'Bracket', 1),
    ('K0200-318053', '2', '7818-64-5011', 'Controller, ATC', 1),
    ('K0200-318053', '3', '01010-81020', 'Bolt', 4),
    ('K0200-318053', '4', '01643-31032', 'Washer', 4),
    ('K0200-318053', '5', '01010-80885', 'Bolt', 4),
    ('K0200-318053', '6', '01643-30823', 'Washer', 4),
    ('K0200-318053', '7', '7818-65-8004', 'Controller, RHC Controller, RHC', 1),
    ('K0200-318053', '8', '01010-80885', 'Bolt', 4),
    ('K0200-318053', '9', '01643-30823', 'Washer', 4),
    ('K0200-318057', '1', '7861-93-5350', 'Sensor, Angle', 1),
    ('K0200-318057', '2', '01010-50635', 'Bolt', 2),
    ('K0200-318057', '3', '01580-10605', 'Nut', 2),
    ('K0200-318057', '4', '01602-20619', 'Washer', 2),
    ('K0200-318057', '5', '569-06-61960', 'Relay', 3),
    ('K0200-318057', '6', '569-06-61970', 'Relay', 1),
    ('K0200-318058', '1', '561-97-82112', 'Bracket', 1),
    ('K0200-318058', '2', '01010-81016', 'Bolt', 4),
    ('K0200-318058', '3', '01643-31032', 'Washer', 4),
    ('K0200-318058', '4', '7826-13-8514', 'Controller, KOMTRAX', 1),
    ('K0200-318058', '5', '01010-80885', 'Bolt', 4),
    ('K0200-318058', '6', '01643-30823', 'Washer', 4),
    ('K0200-318058', '7', '561-97-82213', 'Wiring Harness', 1),
    ('K0200-318058', '8', '569-97-82310', 'Connector', 1),
    ('K0200-318058', '9', '569-97-82120', 'Plate', 1),
    ('K0200-318058', '10', '01023-70410', 'Screw', 4),
    ('K0200-318058', '11', '01023-20312', 'Screw', 8),
    ('K0200-318058', '12', '01601-20307', 'Washer', 8),
    ('K0200-318058', '13', '01580-60302', 'Nut', 8),
    ('K0200-318058', '14', '04434-50810', 'Clip', 2),
    ('K0200-318058', '15', '01010-81016', 'Bolt', 2),
    ('K0200-318058', '16', '01643-31032', 'Washer', 2),
    ('K0200-318058', '17', '04434-52110', 'Clip', 2),
    ('K0200-318058', '18', '04434-53211', 'Clip', 2),
    ('K0200-318058', '19', '08193-30010', 'Clip', 1),
    ('K0200-318058', '20', '01010-81016', 'Bolt', 4),
    ('K0200-318058', '21', '01643-31032', 'Washer', 4),
    ('K0200-318058', '22', '04434-51410', 'Clip', 2),
    ('K0200-318058', '23', '01010-81016', 'Bolt', 2),
    ('K0200-318058', '24', '01643-31032', 'Washer', 2),
    ('K0200-318058', '25', '04434-51010', 'Clip', 1),
    ('K0200-318058', '26', '561-97-85180', 'Bracket', 1),
    ('K0200-318058', '27', '01010-81016', 'Bolt', 4),
    ('K0200-318058', '28', '01643-31032', 'Washer', 4),
    ('K0200-318058', '29', '6215-81-8152', 'Amplifier', 4),
    ('K0200-318058', '30', '01252-70616', 'Bolt, Hexagon Socket Head', 16),
    ('K0200-318058', '31', '08037-11425', 'Grommet', 1),
    ('K0200-318058', '32', '08034-20519', 'Band', 1),
    ('K0200-318060', '1', '561-95-84350', 'Controller', 1),
    ('K0200-318060', '2', '01245-00616', 'Screw', 4),
    ('K0200-318060', '3', '01643-70623', 'Washer', 8),
    ('K0200-318060', '4', '01580-10605', 'Nut', 4),
    ('K0200-318060', '5', '561-95-84370', 'Switch Assembly', 1),
    ('K0200-318060', '6', '419-15-17151', 'Shim,T=1.0mm', 2),
    ('K0200-318060', '7', '561-95-84390', 'Bracket', 1),
    ('K0200-318060', '8', '01010-80620', 'Bolt', 2),
    ('K0200-318060', '9', '01643-30623', 'Washer', 2),
    ('K0200-318060', '10', '561-95-84382', 'Wiring Harness', 1),
    ('K0200-318060', '11', '01010-81016', 'Bolt', 1),
    ('K0200-318060', '12', '01643-31032', 'Washer', 1),
    ('K0200-318060', '13', '08053-01510', 'Clip', 1),
    ('K0200-318060', '14', '569-06-61960', 'Relay', 1),
    ('K0200-318060', '15', '08053-00910', 'Clip', 1),
    ('K0200-318060', '16', '01245-01020', 'Screw', 1),
    ('K0200-318060', '17', '01643-71032', 'Washer', 2),
    ('K0200-318060', '18', '20T-54-78140', 'Nut', 1),
    ('K0200-318060', '19', '08034-20823', 'Band', 25),
    ('K0200-318060', '20', '08037-11425', 'Grommet', 1),
    ('K0200-318060', '21', '08034-20519', 'Band', 1),
    ('K0200-318060', '22', '08193-20010', 'Clip', 1),
    ('K0200-318060', '23', '01010-81016', 'Bolt', 1),
    ('K0200-318060', '24', '01643-31032', 'Washer', 1),
]
