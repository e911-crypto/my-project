"""Правила эксплуатационной копии: какие детали полной модели считаются внутренними (не видны снаружи) и удаляются.
Общий модуль для make_operational.py и проверки tools/blender/qa/oper_visible.py (21.12.2026: сценарий удалял видимые снаружи
детали — муфту ГТР 561-13-79862, фланец демпфера 561-01-71140, стаканы ведущей шестерни моста 561-22-71312 / 71352; концы
карданных валов и болты висели в воздухе, IMG_2630 / IMG_2631). Список KEEP — детали, которые правило метки задевает, но
проверка видимости показала их снаружи."""
import re

INTERNAL = {
    # двигатель SAA12V140E-3: кривошипно-шатунный, ГРМ под крышками головок, привод в картере шестерён, маховик в картере маховика,
    # масляный насос в картере, внутренности ТНВД, турбокомпрессоров, водяного насоса, термостатов, фильтров, маслоохладителей,
    # демпфера, привода вентилятора
    "blk": r"^(piston|piston_pin|ring_(top|second|oil)|rod|rod_\w+|crankshaft|crank_gear|crank_key|main_(bolt|washer|cap)|main4?_shell_\w+|"
           r"thrust_metal|metal_thrust_pin|liner|camshaft|camshaft_bushing|cam_(gear|bolt|thrust_plate|key)|idler\w*|"
           r"valve|valve_(spring_inner|spring_outer|cotter|guide|insert)|spring_seat_\w+|stem_seal|crosshead\w*|guide_crosshead|"
           r"rocker_\w+|push_rod|follower_\w+|injector|injector_(oring|gasket)|nozzle|nozzle_\w+|o_ring|o_ring_\w+|grommet_\w+|"
           r"flywheel|flywheel_(ring|bolt|washer|dowel)|oilpump_\w+|"
           r"fuel_pump_(element|tappet|camshaft|plunger|plunger_spring|spring_seat_\w+|bearing|delivery_valve|ring|seal|oring_\w+|"
           r"shim_bearing|washer_element|nut_element|feed_rotor|feed_check_valve|feed_check_spring|feed_seal|feed_oring|feed_key|coupling)|"
           r"fuel_drive_(gear|shaft|coupling|bushing|oring)|"
           r"turbo_(impeller|rotor|bearing|bearing_thrust|flinger|insert|ring_seal_[ab]|spacer|nut_lock|ring_snap|ring_[ab]|oring|"
           r"plate_back|pin_dowel)|"
           r"wp_(impeller|shaft|bearing\d+|water_seal|oil_seal|gear|snap_ring)|thermo_(thermostat|seal\d+)|"
           r"of_cartridge20_(media|tube|valve|endcap)|of_spring\d+|of_valve\d+|ocL_element|ocR_element|"
           r"damper_(rubber|bearing|seal|shaft|spacer|body_inner|snap|dowel|oring)|"
           r"fan_bearing3\w*|fan_tp_(bearing4|needle16|race17)|snap_ring|follower_snap_ring|bar_(gear|shaft|spring|snap_pin))$",
    # ГТР и КПП: турбина, насосное колесо, статор, блокировка, шестерни отбора мощности, валы, подшипники, внутренние кольца
    "power_tx": r"^(bearing|tc_(turbine|pump|stator|race)|pto_gear|in_shaft|lk_(disc|plate|plate1|housing)|piston|snap|guide|bushing|"
                r"turbine_shaft|freewheel|shaft|coupling|ball|sleeve|oring|drive_case|dowel|retainer)$",
    # шестерённые насосы: шестерни, боковые плиты, втулки, кольца, муфты, штифты внутри корпусов
    "pto_pump_": r"^pto_pump_(sh|bc|tc)_(drive\w*|driven\d|sideplate\d_\d|oring\d_\d|oring_(c\d?|mount|t|b4)|backup\d_\d|seal_backup|"
                 r"sealring\d_\d|bush_\w+|dowel\w*|snapring|coupling\w*|sleeve|oilseal\w*|plate)$",
    # карданные валы: иглы, упорные шайбы, уплотнения чашек, шлицевой хвостовик в вилке
    "power_shafts": r"^(needle_set|thrust_washer|cup_seal|spline_stub)$",
    # мосты, бортовые редукторы, тормоза и цилиндры в шасси: шестерни, диски, пружины, поршни, подшипники, кольца в канавках
    "chassis": r"^(gear|gear,outer|pinion|disc|bearing|spring|shim|cage|ring_wear|ring_piston|piston|o-ring|oring|backup|ring_backup|"
               r"ring_snap|snapring|ring, snap|spring_plate|hydtank_filter_(spring|oring)|fueltank_level_float|fueltank_oring|hydtank_oring)$",
    "front_brakes_": r"^(шестерня|диск|пластина|пружина|поршень|подшипник|обойма|кольцо уплотнительное|уплотнение|шайба регулировочная)$",
    "deck": r"^(element)$",
    "greasepump": r"^(gear_set|bearing|shaft|follower|key|bushing|seal|snap_ring)$",
    "hyd_sh_filter": r"^hyd_sh_(element8_\d|oring6_\d|backup7_\d|oring2_\w+|oring41_\d|hose\d_(tube|reinf))$",
    "hyd_suction": r"^hyd_su_(oring_\w+|gasket13_\d|tankpad|hose5_(tube|reinf))$",
    "hyd_demand": r"^hyd_dv_(spool2|spring6|poppet10|spring11|orifice1|oring\w*|backup\w*)$",
}


def rule_for(cn):
    for k, rx in INTERNAL.items():
        if cn == k or (k.endswith("_") and cn.startswith(k)):
            return re.compile(rx)
    return None



# Видимые снаружи детали, которые задевают правила меток выше (каталожный номер в имени детали): оставляются в копии.
# Заполняется по проверке tools/blender/qa/oper_visible.py (виды с 48 сторон, цвет детали по номеру).
KEEP = (
)


def is_internal(o):
    """o — объект Blender полной модели: True, если деталь внутренняя по правилам и не в KEEP."""
    if o.type != "MESH" or not o.users_collection:
        return False
    if any(k in o.name for k in KEEP):
        return False
    rx = rule_for(o.users_collection[0].name)
    if rx is None:
        return False
    return bool(rx.match(re.sub(r"(\.\d+)$", "", o.name.split("@")[0])))
