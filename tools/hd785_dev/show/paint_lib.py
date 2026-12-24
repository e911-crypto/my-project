"""Палитра самосвала HD785-7 по фото заказчика — одна на рендер показа (photo_view.py) и на модели для игры (make_lod.py).
Перенесено из photo_view.py 21.12.2026 без изменений правил: цвет детали выбирается по коллекции, имени детали и материалу.
spec(o) → (цвет линейный RGB, шероховатость, металличность) или None (оставить свой материал: слой печати …_label)."""
import re

from mathutils import Vector

# реалистичные цвета по фото: docs/reference/hd785_1.jpg (жёлтый Komatsu, чёрные шины, жёлтые диски),
# docs/reference/engine_photos/saa12v140e3_side_pump.jpg (двигатель тёмно-серый), komatsu.com R6219-71-1111 (ТНВД тёмно-серый)
# замеры с фото заказчика IMG_1584 / 1585 / 1591 / 1612 (sRGB → линейные): диск (0,78 0,59 0,16), рама и низ (0,10 0,10 0,09), шина (0,17 0,18 0,21)
YEL = (0.62, 0.325, 0.010); FRM = (0.016, 0.016, 0.015); EGR = (0.05, 0.053, 0.05); TGR = (0.06, 0.062, 0.06); BLK = (0.02, 0.02, 0.021)
ZN = (0.55, 0.55, 0.52); STL = (0.42, 0.43, 0.44)
CHR = (0.80, 0.81, 0.82); BRZ = (0.60, 0.42, 0.18); DGR = (0.10, 0.10, 0.11); ALU = (0.62, 0.63, 0.63); RUST = (0.30, 0.20, 0.14); SOOT = (0.17, 0.155, 0.14)
PAINT = {"chassis": FRM, "blk": EGR, "power_tx": TGR, "power_shafts": FRM, "wheels": YEL, "front_brakes_R": FRM, "front_brakes_L": FRM,
         "body": YEL, "front_support": YEL,
         "pto_pump_sh": TGR, "pto_pump_bc": TGR, "pto_pump_tc": TGR, "hyd_suction": FRM, "hyd_demand": FRM, "hyd_hoist_valve": FRM, "hyd_hoist_pipes": FRM, "exhaust": STL, "body_exhaust": ALU, "cooling": FRM}   # приёмник выпуска на кузове — термостойкая серебристая краска (GEN00119 процесс 0950)
# кузов жёлтый — фото заказчика 1_front…4_right; насосы на ГТР окрашены вместе с агрегатом (ОЦЕНКА: фото насосов на машине заказчика нет)


def S(c, rough=0.55, metal=0.0):
    return (c, rough, metal)


COLL = {}


def cname(o):
    """Коллекция детали. COLL — заранее собранный словарь «имя детали → коллекция» (users_collection перебирает все коллекции сцены: 3 мс на вызов, минута на сцену)."""
    n = COLL.get(o.name)
    return n if n is not None else (o.users_collection[0].name if o.users_collection else "")


def keep(o):
    """Деталь со своими материалами (hd785_ext_lib: кабина, палуба, лестницы, надписи — жёлтый и чёрный на одной детали, стекло, зеркала)."""
    return bool(o.get("own_paint"))


def spec(o):
    if keep(o):
        return None
    cn = cname(o)
    om = (o.data.materials[0].name.lower() if o.data.materials and o.data.materials[0] else "")
    t = o.name.split('@')[0].lower()
    m = S(PAINT.get(cn, FRM))
    if re.search(r"rubber|hose|tyre|tire|black|plastic", om) or re.search(r"tyre|tire|oring|seal|gasket|boot|hose|belt|sensor|harness|wire", t): m = S(BLK, 0.8)
    elif re.search(r"zinc", om) or re.search(r"bolt|nut|washer|stud|screw|plug|clip|clamp|pin$|cotter", t): m = S(ZN, 0.45, 0.6)
    elif re.search(r"bronze|brass|copper", om): m = S(BRZ, 0.45, 0.6)
    elif re.search(r"chrome", om) or re.search(r"piston_rod|rod_chrome|cyl_rod|plunger|shaft$", t): m = S(CHR, 0.2, 0.9)
    elif cn == "blk" and re.search(r"exhaust|turbo_turbine|turbine_housing|manifold_ex", t): m = S(RUST, 0.8)
    elif cn == "blk" and re.search(r"tube|pipe|rail|injector|fuel_supply_tube|injection", t): m = S(STL, 0.4, 0.7)
    elif cn == "exhaust" and re.search(r"connector|elbow", t): m = S(RUST, 0.8)          # выпуск: литые патрубки и колена — окалина
    elif cn == "exhaust" and re.search(r"bellows|tube|vband|band", t): m = S(STL, 0.4, 0.7)   # нерж. сильфоны и трубы (раструб — чёрный материал)
    elif cn == "body_exhaust" and re.search(r"box|tube|flange|weld", t): m = S(SOOT, 0.85)    # приёмник на кузове закопчён (фото заказчика IMG_1584)
    elif cn in ("blk", "power_tx") and re.search(r"gear|crank|camshaft|bearing|valve|spring|piston|liner|rod|rotor|tappet|roller|race|clutch|plate|disc|planet|carrier|sun|ring_gear|turbine|stator|impeller", t): m = S(STL, 0.35, 0.8)
    elif cn == "blk" and re.search(r"fuel_pump_housing|feed_housing|feed_cover|pump_cover|frontcover|gearcase|head_cover|intake", t): m = S(EGR)
    elif cn.startswith("pto_pump_") and re.search(r"_(drive|driven|coupling|sleeve|snapring|dowel|plate_sa|plate$)", t): m = S(STL, 0.35, 0.8)   # шестерни, муфты, втулки, штифты
    elif cn in ("front_brakes_R", "front_brakes_L") and re.search(r"hub|cover|cap", t): m = S(YEL)
    elif cn == "chassis" and re.search(r"bush|bearing|ball|spherical|race", t): m = S(STL, 0.35, 0.8)
    Pq = [o.matrix_world @ Vector(q) for q in o.bound_box]; xmax = max(abs(q.x) for q in Pq)
    # по фото заказчика IMG_1584 / 1585 / 2514: ступицы и их крышки жёлтые; цилиндры подъёма кузова — жёлтая гильза, хромированные ступени и шток
    if cn.startswith("front_brakes") and t in ("ступица", "крышка", "колпак"): m = S(YEL)
    if cn == "chassis" and t in ("cover", "carrier", "hub", "retainer") and xmax > 2.0: m = S(YEL)
    if cn == "chassis" and "561-22-72891" in o.name: m = S(YEL)     # крышка окна на внутреннем барабане ступицы (21.12.2026) — окрашена со ступицей
    if cn == "chassis" and t == "cylinder_no1": m = S(YEL)
    if cn == "chassis" and t in ("cylinder_no2", "piston_rod"): m = S(CHR, 0.2, 0.9)
    # баки (IMG_1584 правый борт, IMG_1621 левый борт): корпуса, кронштейны, лестница — чёрная эмаль, как рама
    if cn == "chassis" and re.match(r"(fueltank|hydtank)", t) and re.search(r"black", om): m = S(FRM)
    # передние опоры J3220 (фото 1_front): короба опор, крышки, короб противотуманки — жёлтые; корпуса фар, кронштейн фар, вязкие
    # опоры и кронштейны кабины — чёрные; стёкла фар — светлое стекло; линзы указателя поворота — оранжевые; втулки — сталь
    if cn == "front_support":
        if re.match(r"(lamp_assembly|lamp|viscous_mount)$", t) or (t == "bracket" and "561-85-81310" not in o.name): m = S(FRM)
        if t == "lamp_lens": m = S((0.80, 0.82, 0.83), 0.05)
        if t == "lens": m = S((0.85, 0.30, 0.02), 0.3)
        if t == "spacer": m = S(STL, 0.35, 0.8)
    # полки рамы под подушки лестницы и наружный крепёж лестницы, палубы и кабины — по общим правилам (цинк)
    # палуба R.H. (фото 4_right, GEN00119 стр. 85): платформы жёлтые, поручни, бортики, воздухоочистители, задние опоры — чёрные,
    # брызговик — резина; крышки под платформой — жёлтые (ОЦЕНКА)
    if cn == "deck" and (t == "platform" or (t == "cover" and "561-54-" in o.name)): m = S(YEL)   # крышки очистителей 600-184-1611 — чёрные
    # насос автосмазки (фото 4_right: бак и крышка бака белые; на машине заказчика насос другой марки — цвет по фото): бак
    # 561-95-8A520 и крышка 561-95-8A510 — белые, голова насоса, кронштейны — чёрные
    if cn == "greasepump" and ("@561-95-8A520@" in o.name or "@561-95-8A510@" in o.name): m = S((0.62, 0.63, 0.64), 0.28, 0.85)        # бак на машине заказчика — неокрашенная сталь (IMG_1612, IMG_2642; было — белый)
    # патроны фильтра масла 600-211-1341 (фото komatsu.com 600-211-1341_PB-JPG-01…08): корпус — глянцевая чёрная эмаль, крышка —
    # металл, печать (…_label) — свой материал с картинкой надписи
    if t == "of_cartridge20": m = S((0.008, 0.008, 0.009), 0.12)
    if t == "of_cartridge20_base": m = S(STL, 0.3, 0.9)
    # трубки ТНВД ↔ топливные блоки A4110 (20.12.2026): рукав шланга 29 — чёрная резина (общее правило «hose»), его ухо, ниппель, муфты
    # и гайка, шайбы-уплотнения 07005-01412, соединитель 2 и проставка 24 — оцинкованная сталь, как болты-штуцеры
    if t in ("fb_hose29_ferrule", "fb_hose29_nut", "fb_hose29_nipple", "fb_hose29_eye", "fb_seal_washer", "fb_joint2", "fb_spacer24"): m = S(ZN, 0.45, 0.6)
    # привод вентилятора A5060 / A5030 (20.12.2026): вентилятор 600-645-7450 по фото docs/reference/fan_600-645-7450/ — перо белый
    # полиамид со стекловолокном (IMG_2596, IMG_2593), спайдер и заклёпки — чёрная эмаль, рамка вставки и накладка — серая сталь;
    # ремни — чёрная резина (общее правило), шкивы и корпус — краска двигателя
    # трубы наддува (22.12.2026): рукава и колена 566-02-6E141 / 6E151 — оранжево-красный силикон (фото komatsu.com 01–04, глянец
    # слабый); трубы 019007 — чёрная эмаль рамы (общее правило коллекции cooling); трубы A1310-002002 на двигателе — краска двигателя
    # (фото saa12v140e3_side_filters), соединители 4 — сталь
    if "566-02-6E141" in o.name or "566-02-6E151" in o.name: m = S((0.79, 0.085, 0.018), 0.38)
    if t == "ca_tube": m = S(EGR)
    if t == "ca_conn4": m = S(STL, 0.4, 0.7)
    if t == "fan_blade": m = S((0.80, 0.78, 0.71), 0.5)
    if t in ("fan_spider", "fan_rivet"): m = S(BLK, 0.4, 0.5)
    if t in ("fan_insert", "fan_strap"): m = S(STL, 0.35, 0.9)
    if t.startswith(("fan_bearing3", "fan_tp_bearing4", "fan_tp_needle16", "fan_tp_race17")): m = S(STL, 0.25, 0.9)
    # фильтры ВД H3410-036007 (рис. 396; фото узла на машине нет — ОЦЕНКА): кронштейны и плита — чёрная эмаль рамы, корпуса фильтров
    # и блоки — тёмно-серая грунтовка литья, колена рукавов, муфты, проставки, полуфланцы, реле — оцинкованная сталь
    if cn == "hyd_sh_filter":
        if re.search(r"_(fit[ab]|ferrule\d)$", t) or re.search(r"(spacer37_\d|flange\d|switch25)$", t): m = S(ZN, 0.45, 0.6)
        if re.search(r"(filter5_\d_(head|bowl)|block(19|22))$", t): m = S(DGR, 0.5)
    # всасывающая линия H3410-036012 / H0100-011013 / F3300-008044 (фото узла на машине нет — ОЦЕНКА): трубы и кронштейн — чёрная
    # эмаль рамы (коллекция), корпус муфты 13 — оцинкованная сталь, рукав, хомуты, крепёж — по общим правилам выше
    if cn == "hyd_suction" and t == "hyd_su_coupling13": m = S(ZN, 0.45, 0.6)
    # клапан рулевого 702-21-02700 на баке (фото клапана на машине нет — ОЦЕНКА): корпус, крышка, блок, планки, разгрузочный
    # клапан — чёрная эмаль, как бак; головка и полуфланцы порта D — оцинкованная сталь; золотник, пружины, тарелка, дроссель — сталь
    if cn == "hyd_demand":
        if re.search(r"_(head23|sflange25_\d)$", t): m = S(ZN, 0.45, 0.6)
        if re.search(r"_(spool2|spring6|poppet10|spring11|orifice1)$", t): m = S(STL, 0.35, 0.8)
    # клапан подъёма 701-37-27000 и трубы рис. 369–371 (24.12.2026; фото узла на машине нет — ОЦЕНКА): корпуса и трубы — чёрная эмаль,
    # муфта 07332 с хомутами, угольники, штуцер, пробка — оцинкованная сталь; золотник, пружины, клапаны внутри — сталь
    if cn == "hyd_hoist_pipes" and t in ("coupling", "clamp", "elbow", "union", "plug"): m = S(ZN, 0.45, 0.6)
    if cn == "hyd_hoist_valve":
        if re.search(r"_elbow3$", t): m = S(ZN, 0.45, 0.6)
        if re.search(r"_(spool2|spring\d+|valve8|seat10|retainer\d|relief_(poppet|spring|seat|pilot|pilot_spring))$", t): m = S(STL, 0.35, 0.8)
    # система охлаждения C0110 / облицовка M3110 (22.12.2026): облицовка, решётка, опоры, кожух, баки, сердцевины — чёрная эмаль
    # (фото заказчика 1_front); охладители наддува 561-03-81660 — литой алюминий без окраски (фото детали FridayParts); буквы
    # таблички KOMATSU — белые; поручень облицовки — тёмно-серый, как поручни палубы; пробки 17A-03-42990 и угольники — металл
    if cn == "cooling":
        if t == "aftercooler": m = S(ALU, 0.45, 0.8)
        if t == "letters": m = S((0.80, 0.80, 0.78), 0.4)
        if "561-54-81763" in o.name: m = S(DGR, 0.5)
        if t == "elbow" or "17A-03-42990" in o.name: m = S(ZN, 0.45, 0.6)
    # ступицы (IMG_1619, IMG_2238, IMG_1584, 22.12.2026): крепёж крышек и бобышки окрашены вместе со ступицей; торцы шпилек и гайки передних
    # колёс — оцинковка; сзади гайки обода и весь наружный крепёж редуктора — жёлтые
    if cn.startswith("front_brakes") and re.search(r"F4400-0290(01|14)", o.name) and re.match(r"(болт|шайба|заглушка|пробка)", t) and xmax > 2.25: m = S(YEL)     # крепёж крышки ступицы — жёлтый на обоих бортах (IMG_2238); до 24.12.2026 правило было только для R.H.
    if cn.startswith("front_brakes") and "561-27-71861" in o.name: m = S(ZN, 0.4, 0.6)
    if cn == "chassis" and "F3500-0110" in o.name and xmax > 2.05 and min(-q.y for q in Pq) < -1.0: m = S(YEL)
    if cn == "wheels" and t.startswith("wheel_nut") and min(-q.y for q in Pq) < -1.0: m = S(YEL)
    # пальцы шарнира кузова и цилиндров подъёма с крепежом окрашены вместе с кузовом (IMG_1621: жёлтый палец над задним колесом; было — оцинковка)
    if cn == "body" and re.search(r"561-74-61740|561-52-61211|421-70-11280|569-40-61710|01010-81430|01010-81635@T3120-008001|01643-31645@T3120-008001", o.name): m = S(YEL)
    if t.endswith("_label") and o.data.materials and o.data.materials[0]:
        return None
    return m


def _math(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
    for i, v in ((0, a), (1, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def rim_material(bpy, zc, yc=1.345):
    """Диск переднего обода: посадочные «ушки» под гайки (r < 0,56) не окрашены — тёмный металл, дальше напылом жёлтая краска (IMG_2238, IMG_1584)."""
    m = bpy.data.materials.new("rim_front"); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    g = nt.nodes.new("ShaderNodeNewGeometry"); x = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(g.outputs["Position"], x.inputs[0])
    dy = _math(nt, 'SUBTRACT', x.outputs[1], -zc); dz = _math(nt, 'SUBTRACT', x.outputs[2], yc)
    r = _math(nt, 'SQRT', _math(nt, 'ADD', _math(nt, 'MULTIPLY', dy, dy), _math(nt, 'MULTIPLY', dz, dz)))
    f = _math(nt, 'DIVIDE', _math(nt, 'SUBTRACT', r, 0.560), 0.050, True)
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; nt.links.new(f, mx.inputs[0]); mx.inputs[6].default_value = (0.045, 0.044, 0.042, 1); mx.inputs[7].default_value = (*YEL, 1)
    nt.links.new(mx.outputs[2], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = 0.5; return m


def core_material(bpy, y0, y1, pitch, duty, light, dark, base):
    """Сердцевина охладителя: вертикальные трубки шагом pitch и тёмные рёбра между ними на гранях, обращённых вперёд и назад (IMG_1612: ≈ 14 мм)."""
    m = bpy.data.materials.new("core_fins"); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    g = nt.nodes.new("ShaderNodeNewGeometry"); x = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(g.outputs["Position"], x.inputs[0])
    n = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(g.outputs["True Normal"], n.inputs[0])   # 22.12.2026: по Normal (сглаженным) рисунок рёбер был только в овале посередине грани
    st = _math(nt, 'LESS_THAN', _math(nt, 'FRACT', _math(nt, 'DIVIDE', _math(nt, 'ADD', x.outputs[0], 10.0), pitch)), duty)
    inz = _math(nt, 'MULTIPLY', _math(nt, 'GREATER_THAN', x.outputs[2], y0), _math(nt, 'LESS_THAN', x.outputs[2], y1))
    fr = _math(nt, 'MULTIPLY', inz, _math(nt, 'GREATER_THAN', _math(nt, 'ABSOLUTE', n.outputs[1]), 0.85))
    a = nt.nodes.new("ShaderNodeMix"); a.data_type = 'RGBA'; nt.links.new(st, a.inputs[0]); a.inputs[6].default_value = (*dark, 1); a.inputs[7].default_value = (*light, 1)
    b = nt.nodes.new("ShaderNodeMix"); b.data_type = 'RGBA'; nt.links.new(fr, b.inputs[0]); b.inputs[6].default_value = (*base, 1); nt.links.new(a.outputs[2], b.inputs[7])
    nt.links.new(b.outputs[2], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = 0.5; p.inputs["Metallic"].default_value = 0.35; return m


def special(bpy, o):
    """Материал с рисунком (узлы): обод переднего колеса, сердцевины охладителей. None — обычная краска."""
    t = o.name.split('@')[0].lower(); q = [o.matrix_world @ Vector(b) for b in o.bound_box]
    if t in ("wheel_rim", "wheel_band") and "561-30-91113" in o.name:
        return rim_material(bpy, -0.5 * (min(v.y for v in q) + max(v.y for v in q)), 0.5 * (min(v.z for v in q) + max(v.z for v in q)))
    if t == "aftercooler":
        return core_material(bpy, 1.4005, 2.6705, 0.0137, 0.42, (0.27, 0.27, 0.24), (0.012, 0.012, 0.012), ALU)
    if t in ("core", "condenser", "cooler_hyd"):
        return core_material(bpy, 0.0, 9.0, 0.0105, 0.35, (0.10, 0.105, 0.11), (0.010, 0.010, 0.010), FRM)
    return None


def apply(bpy, objs):
    """Назначить палитру деталям (материал на всю сетку). Общие сетки красятся по первой детали — у одинаковых деталей правила совпадают.
    Возвращает {коллекция: число деталей}."""
    MC = {}
    cnt = {}
    done = set()

    def mat(c, rough, metal):
        k = (c, rough, metal)
        if k not in MC:
            m = bpy.data.materials.new("g%d" % len(MC)); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']
            p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
            MC[k] = m
        return MC[k]

    for o in objs:
        if o.type != 'MESH' or o.data is None:
            continue
        cn = cname(o)
        cnt[cn] = cnt.get(cn, 0) + 1
        if o.data.name in done:
            continue
        if keep(o):
            done.add(o.data.name); continue
        s = spec(o); m = special(bpy, o)
        if m is None:
            m = o.data.materials[0] if s is None else mat(*s)
        if len(o.data.materials) == 1: o.data.materials[0] = m                     # замена на месте: clear + append — 8 мс на деталь (24.12.2026)
        else: o.data.materials.clear(); o.data.materials.append(m)
        done.add(o.data.name)
    return cnt
