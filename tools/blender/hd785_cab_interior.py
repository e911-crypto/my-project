"""Komatsu HD785-7 — салон кабины K0200-367 (последний тип): сборка всех частей, 22.12.2026.

Точка входа — build_interior(coll, M). Части: hd785_cabin_trim (обшивки, потолок, задняя стенка), hd785_cabin_dash (панель), hd785_cabin_monitor (щиток),
hd785_cabin_column (руль, колонка, педали с клапанами), hd785_cabin_console (консоль, рычаг подъёма, пульт A/C), hd785_cabin_seats (сиденья, аптечка),
hd785_cabin_doors (замки, стеклоподъёмник, газовые упоры, стеклоочиститель), hd785_cabin_hvac (кондиционер, вентилятор под полом, фильтры, отопитель),
hd785_cabin_floor (штуцеры и рукава тормозов, реле, предохранители, контроллеры); общая — hd785_cabin_base.
Старые модули hd785_cab_dash / _controls / _fit (вариант 296) не используются и не изменялись.

Таблица размеров — docs/measure/cab_interior.md; источники — docs/measure/cab_interior_sources.md и docs/reference/hd785_cab_interior/.
Кинематика — X.joint (узлы «int_…»; двери, стёкла, рычаг щётки — узлы оболочки cab_door_L / cab_door_R / cab_window_… / cab_wiper). Ведомые звенья — свойства
o["drive"] / o["drives"]: таблица «положение ведущего → положение ведомого». Сигналы щитка, ламп, дисплеев и органов — o["signal"], o["lamp"] и файл
data/hd785_cab_signals.json: `python3 hd785_cab_interior.py signals`.

Ставится вместе с hd785_cab_shell: пол (y 3,136), полые двери, отверстия под клапаны педалей, воздуховоды, рукава и вал щётки вырезаны в оболочке.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_cabin_base as B  # noqa: E402
import hd785_cabin_column as COL  # noqa: E402
import hd785_cabin_console as CON  # noqa: E402
import hd785_cabin_dash as DSH  # noqa: E402
import hd785_cabin_doors as DOR  # noqa: E402
import hd785_cabin_floor as FLR  # noqa: E402
import hd785_cabin_hvac as HVC  # noqa: E402
import hd785_cabin_monitor as MON  # noqa: E402
import hd785_cabin_seats as SEA  # noqa: E402
import hd785_cabin_small as SML  # noqa: E402
import hd785_cabin_trim as TRM  # noqa: E402

PARTS = [("trim", TRM.build), ("dash", DSH.build), ("monitor", MON.build), ("column", COL.build), ("console", CON.build), ("seats", SEA.build), ("doors", DOR.build), ("hvac", HVC.build), ("floor", FLR.build), ("small", SML.build)]
SIGNALS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "hd785_cab_signals.json")


# органы, у которых сигнал не задан в самих модулях: узел → (название, сигнал, источник); положение — из detents узла
_B7, _D = "[М] стр. 272, 275", "[J26] стр. 8; рис. 553, 600"
INPUTS = {
    "int_sw_side_lamp": ("Боковые фонари", "switch.side_lamp", _D), "int_sw_defroster": ("Обогрев лобового стекла", "switch.defroster", "рис. 600"),
    "int_sw_mirror_heat": ("Обогрев зеркал", "switch.mirror_heat", "рис. 600"), "int_sw_beacon": ("Проблесковый маяк", "switch.beacon", _D),
    "int_sw_fog": ("Противотуманные фары", "switch.fog", _D), "int_sw_hazard": ("Аварийная сигнализация", "switch.hazard", _D),
    "int_sw_asr": ("ASR", "switch.asr", _D), "int_sw_arsc": ("ARSC", "switch.arsc", _D), "int_sw_aiss": ("AISS LOW", "switch.aiss", _D),
    "int_sw_exh_brake": ("Моторный тормоз (назначение — ОЦЕНКА)", "switch.exhaust_brake", _D), "int_sw_lamp_test": ("Проверка монитора", "monitor.lamp_test", "[М] стр. 282"),
    "int_sw_mon1": ("Переключатель режимов 1: ◇ / ■", "monitor.mode1", "[М] стр. 282"), "int_sw_mon2": ("Переключатель режимов 2: > / <", "monitor.mode2", "[М] стр. 282"),
    "int_sw_rheostat": ("Яркость подсветки щитка", "lights.panel_dimmer", _D), "int_sw_power": ("Режим мощности", "engine.power_mode_button", _D),
    "int_sw_emerg_steer": ("Аварийное рулевое", "steering.emergency_button", _D), "int_sw_autogrease": ("Автосмазка: внеочередной цикл", "chassis.autogrease_button", "рис. 584 поз. 5"),
    "int_belt_buckle": ("Кнопка замка ремня", "cab.seatbelt_release", "рис. 604 поз. 15"), "int_column_lock": ("Рычаг фиксации колонки", "cab.column_unlocked", "рис. 558"),
    "int_ac_main": ("Кондиционер: общий выключатель", "hvac.main_button", _B7), "int_ac_ac": ("Кондиционер: A/C", "hvac.ac_button", _B7), "int_ac_recirc": ("Кондиционер: рециркуляция", "hvac.recirc_button", _B7),
    "int_ac_mode": ("Кондиционер: режим выдува", "hvac.vent_mode_button", _B7), "int_ac_defrost": ("Кондиционер: обдув стекла", "hvac.defrost_button", _B7),
    "int_ac_fan_up": ("Вентилятор ▲", "hvac.fan_up", _B7), "int_ac_fan_dn": ("Вентилятор ▼", "hvac.fan_down", _B7),
    "int_ac_temp_up": ("Температура ►", "hvac.temp_up", _B7), "int_ac_temp_dn": ("Температура ◄", "hvac.temp_down", _B7)}
INPUTS.update({"int_radio_" + n: ("Радио: " + t, "radio." + g, "[J26] стр. 7") for n, t, g in (
    ("power", "питание", "power_button"), ("vol_up", "громче", "volume_up"), ("vol_dn", "тише", "volume_down"), ("tune_up", "настройка +", "tune_up"), ("tune_dn", "настройка −", "tune_down"),
    ("band", "диапазон", "band_button"), ("disp", "индикация", "display_button"), ("sound", "тембр", "sound_button"), ("p1", "программа 1", "preset_1"), ("p2", "программа 2", "preset_2"),
    ("p3", "программа 3", "preset_3"), ("p4", "программа 4", "preset_4"), ("p5", "программа 5", "preset_5"), ("p6", "программа 6", "preset_6"))})


def inputs(objs):
    """Сигналы клавиш и кнопок из INPUTS: шкала — положения узла (detents), градусы или метры."""
    own = {}
    for o in objs:
        if o.get("joint"):
            own.setdefault(json.loads(o["joint"])["node"], o)
    for node, (name, signal, src) in INPUTS.items():
        o = own[node]; j = json.loads(o["joint"]); old = o.get("signal"); B.sig(o, name, signal, "", j["min"], j["max"], j["detents"], src=src, node=node, kind="input")
        if old:
            o["signal"] = old


def build_interior(coll, M):
    B.mats(M); B.SIG.clear(); B._SCR.clear(); out = []
    for tag, fn in PARTS:
        for o in fn(coll, M):
            o["cab_part"] = tag; out.append(o)
    by = {o.name: o for o in out}
    for o in out:                                           # шайба движется вместе со своим винтом
        if o.get("with"):
            q = by[o["with"]]
            for a in ("node", "node_parent"):
                if q.get(a):
                    o[a] = q[a]
    inputs(out)
    return out


# раскладка экранов по мануалу ([М] стр. 282…292, 346) и выдержке инструкции: что показывать в каждом состоянии. {…} — значение из сигнала
SCREENS = {
    "символьный дисплей 7": {
        "узлы": ["mon_text_1", "mon_text_2"], "вид": "ЖК, 2 строки, чёрные знаки на зелёном фоне; подсветка — вместе с малыми лампами",
        "состояния": [
            {"имя": "самопроверка", "условие": "ключ ВКЛ., первые 3 с", "строка 1": "KOMATSU", "строка 2": "HD785", "лампы": "все горят 2 с, затем погашены 1 с; потом рабочее состояние", "источник": "[М] стр. 288, 292; фото [J26] стр. 8"},
            {"имя": "обычное", "условие": "неисправностей нет", "строка 1": "{engine.smr_hours} h", "строка 2": "{machine.odometer_km} km", "диапазон": "моточасы 0…65535,0; пробег 0…999999,9", "источник": "[М] стр. 288; единицы на экране — ОЦЕНКА"},
            {"имя": "код действия", "условие": "есть неисправность или срок ТО", "строка 1": "{fault.action_code}", "строка 2": "{fault.place}", "лампы": "центральная 8 — при E02 и E03; лампа 13 — при E01", "источник": "[М] стр. 288; коды — выдержка инструкции"},
            {"имя": "код неисправности", "условие": "в состоянии «код действия» нажата «>» (клавиша режимов 2)", "строка 1": "{fault.code6} {fault.controller}", "строка 2": "{fault.system}", "источник": "[М] стр. 288"},
            {"имя": "меню", "условие": "нажата «◇» (клавиша режимов 1); перебор «>» и «<»", "страницы": ["пробег задним ходом", "сброс сроков фильтров и масла", "номер телефона", "язык"], "источник": "[М] стр. 288"},
            {"имя": "проверка ламп", "условие": "нажата клавиша проверки монитора", "строка 2": "{monitor.program_number}", "приборы": "стрелки проходят всю шкалу и возвращаются", "источник": "[М] стр. 282; надпись в строке 1 — НЕТ ДАННЫХ"}],
        "порядок": "самопроверка → код действия, если есть неисправность, иначе обычное; меню и код неисправности — по клавишам"},
    "новые сигналы": {"engine.smr_hours": "моточасы, ч", "machine.odometer_km": "пробег, км", "monitor.program_number": "номер программы щитка", "fault.action_code": "E01…E03", "fault.place": "место неисправности", "fault.code6": "код из 6 знаков", "fault.controller": "контроллер, нашедший неисправность", "fault.system": "система и описание", "примечание": "имена предложены здесь; в игре их ещё нет"},
    "коды действия": {"E01": "обслуживание", "E02": "снизить нагрузку", "E03": "остановиться сразу", "источник": "выдержка инструкции по эксплуатации (вторичный источник)", "коды неисправностей": "data/hd785_electrical.json → fault_codes"},
    "ЖК передачи 31": {"сигнал": "tm.gear_display", "значения": ["N", "R", "F1", "F2", "F3", "F4", "F5", "F6", "F7"], "аварийный выезд": "чередуется с «E-»", "источник": "[М] стр. 291"},
    "ЖК скорости ARSC 42": {"сигнал": "brake.arsc_set_speed", "отмена": "0", "единица": "лампы 43 (км/ч) и 44 (миль/ч)", "источник": "[М] стр. 291, 292"},
    "монитор заднего вида": {
        "узел": "int_rvm_image", "развёртка": "0…1, экран 152,4 × 91,4 мм", "картинка": "data/hd785_cab_rvm.jpg — снимок камерой модели; игра подставляет живой вид", "зеркально": "да — ОЦЕНКА",
        "режим": {"только R": "включается на заднем ходу", "всегда": "изображение постоянно", "сигнал": "camera.rear.mode"}, "яркость": "camera.rear.brightness", "выключен": "деталь int_rvm_image скрыта, экран чёрный", "источник": "[J26] стр. 7; [М] стр. 275"}}


def signals(objs):
    """Список для игры: приборы, лампы, сегменты, дисплеи, органы управления; отдельно — все подвижные узлы с ходом и функцией."""
    names = {id(r): r for r in B.SIG}; J = []
    for o in objs:
        if o.get("joint"):
            j = json.loads(o["joint"]); j["object"] = o.name; J.append(j)
    DR = []
    for o in objs:                                          # ведомые звенья: свои (drive) и чужие (drives — рычаг щётки оболочки от кривошипа)
        if o.get("drive"):
            DR.append(json.loads(o["drive"]))
        if o.get("drives"):
            DR.append(dict(json.loads(o["drives"]), **{"from": json.loads(o["joint"])["node"]}))
    kinds = {}
    for r in B.SIG:
        kinds.setdefault(r["kind"], []).append({k: v for k, v in r.items() if k != "kind"})
    order = ["gauge", "lamp", "backlight", "segment", "text", "display", "input", "output"]
    return {"машина": "Komatsu HD785-7, кабина K0200-367, монитор 7831-46-7056 (Km/h)", "источники": "[М] SRU05900-01, [J26] CJA00230-07 — см. docs/measure/cab_interior_sources.md",
            "проверка при ВКЛ.": "3 с: все лампы 2 с горят, 1 с погашены; верхняя строка KOMATSU, вторая HD785 ([М] стр. 288, 292)",
            "зуммер": "569-06-61850; [М] — непрерывный, выдержка OMM — прерывистый: расхождение не решено", "центральная лампа": "mon_lamp_08 — вместе с лампами, у которых в note «с центральной»",
            "углы": "градусы от положения нуля шкалы вокруг оси узла (joints.axis)", "signals": {k: kinds[k] for k in order if k in kinds}, "screens": SCREENS, "joints": J, "drives": DR}


if __name__ == "__main__":
    os.environ.setdefault("NORENDER", "1")
    import bpy
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    C = bpy.data.collections.new("cab_interior"); bpy.context.scene.collection.children.link(C); O = build_interior(C, {}); d = signals(O)
    if "signals" in sys.argv:
        with open(SIGNALS, "w", encoding="utf-8") as fh:
            json.dump(d, fh, ensure_ascii=False, indent=1)
    print("деталей %d, узлов %d, ведомых %d, сигналов %d (%s)" % (len(O), len(d["joints"]), len(d["drives"]), len(B.SIG), ", ".join("%s %d" % (k, len(v)) for k, v in d["signals"].items())))
