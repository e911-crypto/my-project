class_name ShiftDocs
extends RefCounted
## Сменные документы горного участка: путевые листы самосвалов, журналы работы экскаваторов, заправок,
## отсыпки отвала и приёмки руды, пред- и послесменные медосмотры, инструктажи, наряд-задание,
## журнал приёма и сдачи смены, сменный рапорт; по неисправностям — заявка на ремонт, заказ-наряд, акт простоя.
## Функции статические: вызываются из событий симуляции (смена, погрузка, разгрузка, заправка, поломка).

static var cur := {}                       # показатели текущей смены
static var _rng := RandomNumberGenerator.new()

static func _resp(p: Dictionary) -> Dictionary:
	return {"name": p.get("name", "—"), "position": p.get("position", "")} if not p.is_empty() else {}

static func _crew_people(crew: String) -> Array:
	return G.staff.people.filter(func(p): return p.crew == crew and p.dept in ["pit", "rmb", "bus", "tire"])

static func _ensure() -> void:
	if cur.is_empty():
		var si: Dictionary = G.shift_info()
		cur = {"crew": si.crew, "label": si.label, "t0": G.format_time(), "m0": G.minutes, "trips": 0, "ore": 0.0, "over": 0.0, "fuel": 0.0, "down": 0.0, "units": {}, "wb": {}}

static func _task(kind: String) -> String:
	match kind:
		"haul": return "Транспортирование горной массы из забоя на отвал и рудный склад"
		"excavator": return "Экскавация и погрузка горной массы в самосвалы"
		"dozer": return "Планировка отвала, зачистка подъездов к забоям"
		"loader": return "Погрузочные работы на рудном складе, зачистка площадок"
		"grader": return "Профилирование технологических дорог"
		"kamaz_bus", "paz": return "Доставка смены к рабочим местам и обратно"
	return "Обслуживание участка по указанию горного мастера"

## Начало смены: медосмотр, инструктаж, наряд-задание, запись о приёме смены
static func shift_start(si: Dictionary, game_start := false) -> void:
	cur = {"crew": si.crew, "label": si.label, "t0": G.format_time(), "m0": G.minutes, "trips": 0, "ore": 0.0, "over": 0.0, "fuel": 0.0, "down": 0.0, "units": {}, "wb": {}}
	_rng.seed = int(G.minutes) + 77
	var people := _crew_people(si.crew)
	var med := G.staff.on_duty("Фельдшер медпункта"); var master := G.staff.on_duty("Горный мастер")
	var smena := "%s, бригада %s" % [si.label, si.crew]
	var hhmm := G.format_time().right(5)
	# предсменный медицинский осмотр
	var rows := []
	for p in people:
		rows.append([hhmm, G.staff.short(p), p.position, "%d/%d" % [_rng.randi_range(108, 134), _rng.randi_range(68, 86)], str(_rng.randi_range(58, 82)), ("%.1f" % _rng.randf_range(36.2, 36.8)).replace(".", ","), "0,00 ‰", "допущен"])
	var mp: Dictionary = G.docs.create("med_pre", {"responsible": _resp(med), "fields": {"Смена": smena, "Осмотрено": "%d чел." % rows.size(), "Не допущено к работе": "0 чел."},
		"columns": ["Время", "Работник", "Должность", "АД, мм рт. ст.", "Пульс", "t, °C", "Алкотест", "Заключение"], "rows": rows})
	G.docs.sign(mp, med, "Фельдшер")
	# целевой предсменный инструктаж
	var brows := []
	for p in people: brows.append([G.staff.short(p), p.position, "целевой (предсменный)", "ознакомлен, подпись"])
	var br: Dictionary = G.docs.create("briefing", {"responsible": _resp(master), "fields": {"Смена": smena,
		"Тема": "Порядок движения в карьере и приоритет горной техники, сигналы при взрывных работах, применение СИЗ, действия при неисправности техники", "Проинструктировано": "%d чел." % brows.size()},
		"columns": ["Работник", "Должность", "Вид инструктажа", "Отметка работника"], "rows": brows})
	G.docs.sign(br, master, "Инструктаж провёл")
	# наряд-задание на смену
	var trows := []
	for v in G.world.shifts._units():
		var drv: Dictionary = G.staff.by_unit(v.number, si.crew)
		trows.append(["№%s" % v.number, G.staff.short(drv) if not drv.is_empty() else "—", _task(str(v.kind)), "ознакомлен"])
	var gtu := G.staff.by_position("Начальник ГТУ", "day")
	var wp: Dictionary = G.docs.create("work_permit", {"responsible": _resp(master), "fields": {"Смена": smena,
		"Меры безопасности": "ЕО техники перед выпуском; скорость на съездах по знакам; не въезжать в забой без сигнала машиниста экскаватора; предохранительный вал не переезжать"},
		"columns": ["Техника", "Исполнитель", "Задание на смену", "Отметка"], "rows": trows})
	G.docs.sign(wp, master, "Выдал"); G.docs.sign(wp, gtu, "Утвердил")
	# журнал приёма и сдачи смены
	if not game_start:
		var prev := G.staff.by_position("Горный мастер", G.other_crew(si.crew))
		var down: Array = G.world.shifts._units().filter(func(v): return v.get("fault") != null)
		var sh: Dictionary = G.docs.create("shift_handover", {"responsible": _resp(master), "fields": {"Смену сдал": G.staff.short(prev) if not prev.is_empty() else "—",
			"Смену принял": G.staff.short(master) if not master.is_empty() else "—", "Техника в ремонте": ", ".join(down.map(func(v): return "№%s" % v.number)) if not down.is_empty() else "нет",
			"Состояние забоев и дорог": "забои в рабочем состоянии, дороги проезжие, предохранительные валы на месте", "Замечания": "нет"}})
		G.docs.sign(sh, prev, "Сдал"); G.docs.sign(sh, master, "Принял")

## Путевой лист самосвала (один на смену): выписывается при выпуске на линию
static func waybill(v) -> Dictionary:
	_ensure()
	if cur.wb.has(v.number): return cur.wb[v.number]
	var drv: Dictionary = G.staff.by_unit(v.number, cur.crew)
	var meter := "%.1f мч" % (G.world.shifts.meter_reading(v) if G.world.get("shifts") else float(v.get("engine_hours")))
	var d: Dictionary = G.docs.create("waybill", {"unit": v.number, "responsible": _resp(drv), "fields": {"Автомобиль": "%s, гаражный № %s" % [v.model_name, v.number],
		"Водитель": drv.get("name", "—"), "Смена": "%s, бригада %s" % [cur.label, cur.crew], "Выезд на линию": G.format_time(), "Счётчик моточасов при выезде": meter,
		"Предрейсовый медосмотр": "пройден, к управлению допущен", "Техническое состояние": "исправен, выпуск на линию разрешён"},
		"columns": ["№ рейса", "Разгрузка", "Экскаватор", "Пункт разгрузки", "Груз", "Масса, т"]})
	G.docs.sign(d, drv, "Водитель"); G.docs.sign(d, G.staff.on_duty("Механик 2-й категории"), "Механик, выпуск на линию"); G.docs.sign(d, G.staff.on_duty("Фельдшер медпункта"), "Фельдшер, предрейсовый осмотр")
	cur.wb[v.number] = d
	return d

## Самосвал загружен экскаватором: запись в журнал работы экскаватора
static func loaded(v, ex_no: String) -> void:
	_ensure()
	v.set_meta("wb_ex", ex_no)
	var drv: Dictionary = G.staff.by_unit(v.number, cur.crew); var op: Dictionary = G.staff.by_unit(ex_no, cur.crew)
	var j: Dictionary = G.docs.journal("exlog_" + ex_no, "excavator_log", {"unit": ex_no, "responsible": _resp(op),
		"columns": ["Время", "Самосвал", "Водитель", "Горная масса", "Масса, т"]})
	G.docs.add_row(j, [G.format_time().right(5), "№%s" % v.number, G.staff.short(drv) if not drv.is_empty() else "—", "руда" if str(v.load_type).contains("ore") else "вскрыша", "%.0f" % float(v.load_t)])

## Самосвал разгрузился: рейс в путевой лист и строка в журнал отвала или приёмки руды
static func trip(v, site: Dictionary, t: float) -> void:
	_ensure()
	var is_ore: bool = site.kind != "dump"
	var drv: Dictionary = G.staff.by_unit(v.number, cur.crew)
	var u: Dictionary = cur.units.get(v.number, {"trips": 0, "t": 0.0}); u.trips += 1; u.t += t; cur.units[v.number] = u
	cur.trips += 1
	if is_ore: cur.ore += t
	else: cur.over += t
	var hhmm := G.format_time().right(5)
	G.docs.add_row(waybill(v), [str(u.trips), hhmm, "№%s" % str(v.get_meta("wb_ex", "—")), "рудный склад" if is_ore else "отвал вскрышных пород", "руда" if is_ore else "вскрыша", "%.0f" % t])
	var j: Dictionary = G.docs.journal("ore" if is_ore else "dump", "ore_log" if is_ore else "dump_log", {"columns": ["Время", "Самосвал", "Водитель", "Масса, т", "С начала смены, т"]})
	G.docs.add_row(j, [hhmm, "№%s" % v.number, G.staff.short(drv) if not drv.is_empty() else "—", "%.0f" % t, "%.0f" % (cur.ore if is_ore else cur.over)])

## Заправка на АЗС предприятия
static func fuel(v, liters: float, stock: float) -> void:
	_ensure()
	cur.fuel += liters
	var drv: Dictionary = G.staff.by_unit(v.number, cur.crew); var keeper := G.staff.on_duty("Кладовщица ГСМ")
	var j: Dictionary = G.docs.journal("fuel", "fuel_log", {"responsible": _resp(keeper), "columns": ["Время", "Техника", "Отпущено ДТ, л", "Получил", "Остаток в резервуаре, л"]})
	G.docs.add_row(j, [G.format_time().right(5), "№%s" % v.number, "%.0f" % liters, G.staff.short(drv) if not drv.is_empty() else "—", "%.0f" % stock])

## Конец смены: послесменный медосмотр, закрытие путевых листов, сменный рапорт
static func shift_end() -> void:
	if cur.is_empty(): return
	_rng.seed = int(G.minutes) + 131
	var people := _crew_people(cur.crew)
	var med := G.staff.by_position("Фельдшер медпункта", cur.crew); var master := G.staff.by_position("Горный мастер", cur.crew); var disp := G.staff.by_position("Горный диспетчер", cur.crew)
	var smena := "%s, бригада %s" % [cur.label, cur.crew]
	var hhmm := G.format_time().right(5)
	var rows := []
	for p in people:
		rows.append([hhmm, G.staff.short(p), p.position, "%d/%d" % [_rng.randi_range(110, 138), _rng.randi_range(70, 88)], str(_rng.randi_range(60, 86)), "жалоб нет", "здоров"])
	var mp: Dictionary = G.docs.create("med_post", {"responsible": _resp(med), "fields": {"Смена": smena, "Осмотрено": "%d чел." % rows.size()},
		"columns": ["Время", "Работник", "Должность", "АД, мм рт. ст.", "Пульс", "Жалобы", "Заключение"], "rows": rows})
	G.docs.sign(mp, med, "Фельдшер")
	var urows := []
	for no in cur.wb:
		var wbd: Dictionary = cur.wb[no]; var u: Dictionary = cur.units.get(no, {"trips": 0, "t": 0.0})
		wbd.fields["Возврат с линии"] = G.format_time(); wbd.fields["Итого за смену"] = "%d рейс(ов), %.0f т" % [int(u.trips), float(u.t)]
		G.docs.sign(wbd, disp, "Диспетчер, путевой лист принят")
		urows.append(["№%s" % no, str(wbd.fields.get("Водитель", "—")), str(int(u.trips)), "%.0f" % float(u.t), wbd.no])
	var rep: Dictionary = G.docs.create("shift_report", {"responsible": _resp(master), "fields": {"Смена": smena, "Начало": cur.t0, "Окончание": G.format_time(),
		"Рейсов": str(int(cur.trips)), "Руда, т": "%.0f" % float(cur.ore), "Вскрыша, т": "%.0f" % float(cur.over), "Отпущено ДТ, л": "%.0f" % float(cur.fuel),
		"Простои техники, ч": ("%.1f" % (float(cur.down) / 60.0)).replace(".", ","), "Происшествия и травмы": "нет"},
		"columns": ["Самосвал", "Водитель", "Рейсов", "Перевезено, т", "Путевой лист"], "rows": urows})
	G.docs.sign(rep, master, "Горный мастер"); G.docs.sign(rep, disp, "Горный диспетчер")
	cur = {}

# ---------- неисправности ----------
## Заявка на ремонт от водителя (машиниста) при остановке техники
static func repair_request(c: Dictionary, symptom: String) -> Dictionary:
	_ensure()
	var drv: Dictionary = G.staff.by_unit(str(c.unit), cur.crew)
	var d: Dictionary = G.docs.create("repair_request", {"unit": c.unit, "responsible": _resp(drv), "fields": {"Техника": "%s № %s" % [c.model, c.unit], "Заявитель": drv.get("name", "водитель (машинист)"),
		"Признаки неисправности": symptom, "Место остановки": c.place, "Наработка": "%.0f мч" % float(c.hours), "Срочность": "техника остановлена, требуется выезд механика"}})
	G.docs.sign(d, drv, "Заявитель"); G.docs.sign(d, G.staff.on_duty("Горный диспетчер"), "Диспетчер, заявка принята")
	return d

## Заказ-наряд на ремонт (после дефектовки и получения запчастей)
static func work_order(c: Dictionary, mech: Dictionary, ops: Array, hours: float, basis: String) -> Dictionary:
	var d: Dictionary = G.docs.create("work_order", {"unit": c.unit, "responsible": _resp(mech), "links": [basis], "fields": {"Техника": "%s № %s" % [c.model, c.unit], "Основание": basis,
		"Неисправность": c.name, "Исполнитель": mech.get("name", "—"), "Плановая трудоёмкость": ("%.1f нормо-ч" % hours).replace(".", ",")},
		"columns": ["№", "Работа"], "rows": range(ops.size()).map(func(i): return [str(i + 1), str(ops[i])])})
	G.docs.sign(d, G.staff.on_duty("Главный механик"), "Выдал"); G.docs.sign(d, mech, "Принял к исполнению")
	return d

## Акт простоя техники (при возврате в работу)
static func downtime_act(c: Dictionary, mech: Dictionary) -> Dictionary:
	_ensure()
	var mins: float = G.minutes - float(c.t0)
	cur.down += mins
	var d: Dictionary = G.docs.create("downtime_act", {"unit": c.unit, "responsible": _resp(mech), "fields": {"Техника": "%s № %s" % [c.model, c.unit], "Начало простоя": c.t0s, "Окончание простоя": G.format_time(),
		"Продолжительность": ("%.1f ч" % (mins / 60.0)).replace(".", ","), "Причина": c.name, "Характер простоя": "аварийный ремонт" + (", ожидание запасных частей" if c.get("supply_late", false) or c.docs.has("order") else "")}})
	G.docs.sign(d, mech, "Механик"); G.docs.sign(d, G.staff.on_duty("Горный диспетчер"), "Диспетчер")
	return d
