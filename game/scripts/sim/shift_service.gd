class_name ShiftService
extends Node
## Пп. 80–82 ТЗ: пересменка, ежесменный осмотр (ЕО) с листом ЕО, лист приёма-передачи смены,
## журнал выпуска техники на линию, участие экипажа в ТО и ремонте, неисправность и замена счётчика моточасов.

const CHECK := {
	"haul": ["Уровень масла ДВС", "Уровень ОЖ", "Уровень масла гидросистемы", "Уровень масла ГМП", "Утечки масла, топлива, ОЖ",
		"Шины: давление, порезы, протектор (6 шт.)", "Крепление колёс", "Тормоза и стояночный тормоз", "Рулевое управление",
		"Цилиндры подвески (высота штоков)", "Кузов, футеровка, камнеотбойники", "Фары, габариты, проблесковый маячок, сигнал заднего хода",
		"Звуковой сигнал", "Стёкла, зеркала, стеклоочистители", "Огнетушители, аптечка, противооткатные упоры", "Система пожаротушения", "Радиосвязь"],
	"excavator": ["Уровень масла ДВС", "Уровень ОЖ", "Уровень масла гидросистемы", "Утечки РВД и гидроцилиндров", "Ковш, зубья, коронки",
		"Пальцы и втулки стрелы/рукояти", "Гусеницы: натяжение, башмаки, катки", "Опорно-поворотное устройство", "Централизованная смазка",
		"Освещение, сигнализация", "Лестницы, поручни, площадки", "Огнетушители, аптечка", "Радиосвязь"],
	"dozer": ["Уровень масла ДВС", "Уровень ОЖ", "Уровень масла гидросистемы", "Нож, угловые ножи, рыхлитель", "Гусеницы и катки", "Утечки", "Освещение", "Огнетушитель, аптечка"],
	"loader": ["Уровень масла ДВС", "Уровень ОЖ", "Уровень масла гидросистемы", "Ковш, зубья", "Шины", "Тормоза", "Рулевое управление", "Освещение, сигналы", "Огнетушитель, аптечка"],
	"grader": ["Уровень масла ДВС", "Уровень ОЖ", "Уровень масла гидросистемы", "Отвал и нож", "Шины", "Тормоза", "Рулевое управление", "Освещение, сигналы", "Огнетушитель, аптечка"],
	"car": ["Уровень масла ДВС", "Уровень ОЖ", "Тормозная жидкость", "Шины и давление", "Тормоза", "Рулевое управление", "Освещение, сигналы", "Ремни безопасности", "Огнетушитель, аптечка, знак аварийной остановки"],
}
const CRITICAL := ["тормоз", "рул", "шин", "колёс"]   # замечания, при которых выпуск запрещён

var eo := {}        # номер → {status, crew, doc, remarks, t_end, driver}
var meters := {}    # номер → {ok, base, frozen, fail_m, act}
var last_kind := ""
var _first := true
var release_doc := {}

func _ready() -> void:
	G.hour_passed.connect(_on_hour)

func _units() -> Array:
	return G.world.vehicles.filter(func(v): return is_instance_valid(v) and v.kind != "drill")   # буровые станки — ЕО и ТО у подрядчика (ТОО «Ken Group»)

func _list_for(v) -> Array:
	return CHECK.get(v.kind, CHECK.car)

## Допуск машины к выезду: ЕО проведён заступившей бригадой и замечаний, запрещающих выпуск, нет
func cleared(v) -> bool:
	var si: Dictionary = G.shift_info()
	if si.kind == "handover": return false
	var e: Dictionary = eo.get(v.number, {})
	return e.get("status", "") == "ok" and e.get("crew", "") == si.crew

func status_text(v) -> String:
	var e: Dictionary = eo.get(v.number, {})
	match e.get("status", ""):
		"running": return "ЕО проводится"
		"ok": return "Допущена (ЕО %s)" % e.get("crew", "")
		"blocked": return "Не допущена"
	return "ЕО не проведён"

func _physics_process(_dt: float) -> void:
	if G.world == null or G.world.get("vehicles") == null: return
	var si: Dictionary = G.shift_info()
	if _first:
		_first = false; last_kind = si.kind
		if si.kind != "handover":
			ShiftDocs.shift_start(si, true)
			for v in _units(): _start_eo(v, si.crew, true)   # начало игры: смена уже принята, осмотр короткий
	if si.kind != last_kind:
		if si.kind == "handover":
			ShiftDocs.shift_end()      # послесменный медосмотр, закрытие путевых листов, сменный рапорт
			for v in _units():
				v.set("handover", true)
				_transfer_sheet(v)
			G.add_log("Диспетчер", "Пересменка: техника возвращается на линию готовности, оформление листов передачи смены", "info")
		else:
			release_doc = {}
			ShiftDocs.shift_start(si)  # медосмотр, инструктаж, наряд-задание, приём смены
			for v in _units():
				v.set("handover", false)
				_start_eo(v, si.crew, false)
		last_kind = si.kind
	for n in eo:
		var e: Dictionary = eo[n]
		if e.status == "running" and G.minutes >= e.t_end: _finish_eo(n, e)

# ---------- лист приёма-передачи смены (сдающий водитель) ----------
func _transfer_sheet(v) -> void:
	var prev: String = G.other_crew(G.day_crew_at(G.total_minutes())) if G.hour_f() < 12.0 else G.day_crew_at(G.total_minutes())
	var drv: Dictionary = G.staff.by_unit(v.number, prev)
	if drv.is_empty(): return
	var remarks := []
	var st: Dictionary = G.world.faults._state(v) if G.world.faults else {}
	for id in st.get("reported", {}): remarks.append(G.world.faults.db[id].name)
	var d: Dictionary = G.docs.create("shift_transfer", {"unit": v.number, "responsible": {"name": drv.name, "position": drv.position},
		"fields": {"Сдал": G.staff.short(drv), "Моточасы (по счётчику)": "%.1f" % meter_reading(v), "Топливо, л": "%.0f" % v.get("fuel"),
			"Замечания за смену": ", ".join(remarks) if remarks else "нет", "Состояние": "исправна" if v.get("fault") == null else "неисправна: " + str(v.fault.name)}})
	G.docs.sign(d, drv, "Сдал смену")

# ---------- ЕО (принимающий) ----------
func _start_eo(v, crew: String, quick: bool) -> void:
	var drv: Dictionary = G.staff.by_unit(v.number, crew)
	var dil: float = drv.get("diligence", 0.7)
	var dur_min: float = 3.0 if quick else lerpf(9.0, 20.0, dil) * (1.0 + drv.get("fatigue", 0.1) * 0.3)
	eo[v.number] = {"status": "running", "crew": crew, "t_end": G.minutes + dur_min, "driver": drv.get("id", 0), "remarks": [], "doc": ""}
	if not quick: _eo_walk(v, drv, dur_min)

## Ежесменный осмотр на глазах: водитель обходит машину, осматривает её с четырёх сторон и поднимается по лестнице в кабину
var eo_workers := {}
func _eo_walk(v, drv: Dictionary, dur_min: float) -> void:
	if drv.is_empty() or not is_instance_valid(v) or not v.is_inside_tree() or v.get("dims") == null: return
	var w = eo_workers.get(v.number)
	if w == null or not is_instance_valid(w) or w.person.get("id") != drv.get("id"):
		if w != null and is_instance_valid(w): w.queue_free()
		w = Warehouse.Worker.new(drv, Color(1.0, 0.45, 0.0), Color(1.0, 0.85, 0.1)); G.world.add_child(w); eo_workers[v.number] = w
	var T: Terrain = G.world.terrain
	var f: Vector3 = v.global_transform.basis.z; f.y = 0.0; f = f.normalized()
	var s: Vector3 = v.global_transform.basis.x; s.y = 0.0; s = s.normalized()      # влево от машины
	var c: Vector3 = v.global_position; var hw: float = v.dims.x * 0.5 + 1.1; var hl: float = v.dims.z * 0.5 + 1.2
	var gp := func(a: float, b: float) -> Vector3:
		var p: Vector3 = c + s * a + f * b
		return Vector3(p.x, T.height_at(p.x, p.z), p.z)
	w.position = gp.call(hw + 2.5, hl + 1.0); w.visible = true
	var pause := clampf(dur_min * 60.0 / 8.0, 8.0, 40.0)
	for pt in [gp.call(hw, hl), gp.call(hw, -hl), gp.call(-hw, -hl), gp.call(-hw, hl)]:
		if not is_instance_valid(v) or not is_instance_valid(w): return
		await w.walk_to(pt)
		await w.turn_to(atan2(c.x - w.position.x, c.z - w.position.z))             # лицом к машине: осмотр колёс, подвески, утечек
		G.world.ev_shot("eo_walk", w.global_position, w.rotation.y)                 # отладка: кадр осмотра
		await w.work(pause)
	if not is_instance_valid(v) or not is_instance_valid(w): return
	var ladder: Vector3 = gp.call(HaulTruck.LADDER.x, HaulTruck.LADDER.z)               # вертикальная лестница на переднем бампере (модель HD785)
	await w.walk_to(gp.call(hw, hl)); await w.walk_to(ladder)
	await w.turn_to(atan2(c.x - w.position.x, c.z - w.position.z))
	G.world.ev_shot("eo_climb", w.global_position, w.rotation.y)                   # отладка: кадр подъёма в кабину
	await w.climb(maxf(1.2, v.dims.y * 0.6), 9.0)
	if is_instance_valid(w): w.visible = false

## Сдача смены: водитель спускается из кабины по лестнице (лицом к машине, перехватывая поручни) и идёт к автобусу на стоянку
func driver_exit(v) -> void:
	if not is_instance_valid(v) or not v.is_inside_tree() or v.get("dims") == null: return
	var prev: String = G.other_crew(G.day_crew_at(G.total_minutes())) if G.hour_f() < 12.0 else G.day_crew_at(G.total_minutes())
	var drv: Dictionary = G.staff.by_unit(v.number, prev)
	if drv.is_empty(): return
	var cam := get_viewport().get_camera_3d()
	if cam != null and cam.global_position.distance_to(v.global_position) > 250.0: return     # вдали спуск не виден — не создаём фигуру
	var T: Terrain = G.world.terrain
	var f: Vector3 = v.global_transform.basis.z; f.y = 0.0; f = f.normalized()
	var s: Vector3 = v.global_transform.basis.x; s.y = 0.0; s = s.normalized()
	var lp: Vector3 = v.global_position + s * (v.dims.x * 0.5 + 0.35) + f * (v.dims.z * 0.5 - 1.3)
	var h: float = maxf(1.2, v.dims.y * 0.6)
	var w = Warehouse.Worker.new(drv, Color(1.0, 0.45, 0.0), Color(1.0, 0.85, 0.1)); G.world.add_child(w)
	w.position = Vector3(lp.x, T.height_at(lp.x, lp.z) + h, lp.z)
	w.rotation.y = atan2(v.global_position.x - lp.x, v.global_position.z - lp.z)
	G.world.ev_shot("eo_exit", w.global_position, w.rotation.y)                 # отладка: кадр спуска
	await w.climb(-h, 9.0)                                                     # спуск: тот же перехват поручней, вниз
	if not is_instance_valid(w): return
	var away: Vector3 = lp + s * 6.0 - f * 4.0
	await w.walk_to(Vector3(away.x, T.height_at(away.x, away.z), away.z))
	var stop: Vector3 = lp + s * 30.0
	await w.walk_to(Vector3(stop.x, T.height_at(stop.x, stop.z), stop.z))
	if is_instance_valid(w): w.queue_free()

func _finish_eo(n: String, e: Dictionary) -> void:
	var v = null
	for u in _units(): if u.number == n: v = u
	if v == null: eo.erase(n); return
	var drv: Dictionary = {}
	for p in G.staff.people: if p.id == e.driver: drv = p
	var dil: float = clampf(drv.get("diligence", 0.7) + float(drv.get("mood", 0.0)) * 0.12, 0.0, 1.0); var sk: float = drv.get("skill", 0.7)   # настроение влияет на внимательность
	var p_find: float = clampf(0.25 + 0.65 * dil * sk, 0.1, 0.95)
	var found := []; var block := false
	# скрытые развивающиеся дефекты: находит тот, кто осматривает добросовестно
	var fs = G.world.faults
	if fs:
		var st: Dictionary = fs._state(v)
		for id in st.w:
			var w: Dictionary = st.w[id]
			if w.stage < 0 or st.reported.has(id): continue
			if randf() < p_find:
				var f: Dictionary = fs.db[id]; var s: Dictionary = f.stages[w.stage]
				var note: Dictionary = G.docs.create("fault_note", {"unit": n, "fields": {"Узел": f.get("sys", f.get("group", "")), "Признак": s.symptom, "Степень": fs.LEVELS[s.level], "Сообщил": G.staff.short(drv) + " (ЕО)" if not drv.is_empty() else "ЕО"}})
				st.reported[id] = note.no
				found.append({"item": f.name, "text": s.symptom, "no": note.no})
				var crit := false
				for kw in CRITICAL: if String(f.name).to_lower().contains(kw): crit = true
				if crit and s.level != "minor":
					block = true; fs._breakdown(v, f, s)
	# счётчик моточасов
	var m := _meter(v)
	if not m.ok and m.act == "":
		found.append({"item": "Счётчик моточасов", "text": "показания не изменяются", "no": ""})
		_meter_fault_act(v, drv)
	var rows := []
	for item in _list_for(v):
		var r := "Норма"
		for f in found:
			if _related(item, f.item): r = "Замечание: " + f.text
		rows.append([item, r])
	for f in found:
		if not rows.any(func(x): return x[1].contains(f.text)): rows.append([f.item, "Замечание: " + f.text])
	if v.get("fault") != null: block = true
	var d: Dictionary = G.docs.create("eo_sheet", {"unit": n, "responsible": {"name": drv.get("name", "—"), "position": drv.get("position", "")} if not drv.is_empty() else {},
		"fields": {"Модель": v.get("model_name"), "Моточасы (по счётчику)": "%.1f" % meter_reading(v), "Топливо, л": "%.0f" % v.get("fuel"),
			"Вывод": "Не допущена к работе" if block else ("Допущена с замечаниями" if found else "Исправна, допущена к работе")},
		"columns": ["Пункт осмотра", "Результат"], "rows": rows, "status": "Не допущена" if block else "Допущена"})
	if not drv.is_empty(): G.docs.sign(d, drv, "Принял смену, провёл ЕО")
	e.doc = d.no; e.remarks = found.map(func(x): return x.text)
	e.status = "blocked" if block else "ok"
	# журнал выпуска на линию (один на смену)
	if release_doc.is_empty():
		release_doc = G.docs.create("release_log", {"columns": ["Время", "Ед. техники", "Принял", "ЕО", "Замечания", "Решение"]})
		G.docs.sign(release_doc, G.staff.on_duty("Механик 2-й категории"), "Механик, выпуск на линию")
	G.docs.add_row(release_doc, [G.format_time().right(5), n, G.staff.short(drv) if not drv.is_empty() else "—", d.no, ", ".join(e.remarks) if e.remarks else "нет", "не выпущена" if block else "выпущена"])
	if found: G.add_log("Механик", "№%s: ЕО — %s (%s)" % [n, ", ".join(e.remarks), d.no], "bad" if block else "info")
	if not block:                                   # самосвал выпущен на линию — выписывается путевой лист
		for wv in _units():
			if wv.number == n and str(wv.kind) == "haul": ShiftDocs.waybill(wv)

static func _related(item: String, what: String) -> bool:
	var a := item.to_lower(); var b := what.to_lower()
	for kw in ["масл", "ож", "охлажд", "шин", "тормоз", "рул", "подвеск", "гидро", "кузов", "ковш", "гусениц", "свет", "фар", "ремн", "генератор", "счётчик"]:
		if a.contains(kw) and b.contains(kw): return true
	return false

# ---------- п.82 счётчик моточасов ----------
func _meter(v) -> Dictionary:
	if not meters.has(v.number): meters[v.number] = {"ok": true, "base": 0.0, "frozen": 0.0, "fail_h": 0.0, "act": ""}
	return meters[v.number]

## Показание счётчика в кабине (общая наработка для ТО — v.engine_hours, она непрерывна)
func meter_reading(v) -> float:
	var m := _meter(v)
	return (v.engine_hours - m.base) if m.ok else m.frozen

func fail_meter(v) -> void:
	var m := _meter(v)
	if not m.ok: return
	m.ok = false; m.frozen = v.engine_hours - m.base; m.fail_h = v.engine_hours; m.act = ""

func _meter_fault_act(v, drv: Dictionary) -> void:
	var m := _meter(v)
	var a: Dictionary = G.docs.create("meter_fault_act", {"unit": v.number, "fields": {"Последние достоверные показания": "%.1f мч" % m.frozen,
		"Порядок учёта на период неисправности": "по сменным рапортам и путевым листам (часы работы двигателя)", "Обнаружил": G.staff.short(drv) if not drv.is_empty() else "механик"}})
	G.docs.sign(a, G.staff.on_duty("Механик 2-й категории"), "Механик")
	m.act = a.no
	G.add_log("Механик", "№%s: неисправен счётчик моточасов, учёт по рапортам (%s)" % [v.number, a.no], "info")
	m["replace_at"] = G.minutes + randf_range(600.0, 2400.0) / (20.0 if G.world.args.has("rare") else 1.0)   # поставка и замена: 10–40 ч

# ---------- водители техники в длительном ремонте / ожидании запчастей — на работах в РМУ ----------
var rmu_helpers := {}   # номер машины → {person, doc, since, worker}

func _long_down(v) -> bool:
	if v.get("fault") == null: return false
	var nm := str(v.fault.get("name", ""))
	if nm.begins_with("Капремонт") or nm.contains("Нет экипажа"): return not nm.contains("Нет экипажа")
	var fs = G.world.faults
	if fs:
		for c in fs.cases:
			if c.unit == v.number and c.status != "Закрыт":
				return (G.minutes - c.t0) >= 120.0 or str(c.status).contains("Запчасть") or str(c.status).contains("Ожидание")
	return false

func _update_rmu_helpers() -> void:
	var si: Dictionary = G.shift_info()
	if si.kind == "handover": return
	for v in _units():
		var n: String = v.number
		var down := _long_down(v)
		var cur: Dictionary = rmu_helpers.get(n, {})
		var drv: Dictionary = G.staff.by_unit(n, si.crew)
		if down and not drv.is_empty() and (cur.is_empty() or cur.person.id != drv.id):
			if not cur.is_empty(): _release_helper(n, "смена бригады")
			var d: Dictionary = G.docs.create("rmu_assign", {"unit": n, "responsible": {"name": drv.name, "position": drv.position},
				"fields": {"Работник": "%s, %s" % [drv.name, drv.position], "Основание": "простой закреплённой техники №%s (%s)" % [n, str(v.fault.get("name", ""))],
					"Место работ": "участок РМУ", "Виды работ": "помощь слесарям при ремонте и ТО, мойка и подготовка техники, перенос запчастей и ТМЦ, разборка узлов под руководством механика, уборка рабочих мест",
					"Срок": "до ввода техники в эксплуатацию", "Инструктаж": "целевой инструктаж по ОТ на участке РМУ проведён"},
				"columns": ["Дата и время", "Событие"], "rows": [[G.format_time(), "Направлен на участок РМУ"]]})
			G.docs.sign(d, G.staff.on_duty("Старший механик"), "Распорядился"); G.docs.sign(d, drv, "Ознакомлен")
			var w := Warehouse.Worker.new(drv, Color(1.0, 0.85, 0.1), Color(1.0, 0.6, 0.1))
			G.world.warehouse.add_child(w); w.position = G.world.warehouse.rmu_point + Vector3(randf_range(-4, 4), 0, randf_range(2, 5))
			rmu_helpers[n] = {"person": drv, "doc": d, "since": G.minutes, "worker": w}
			G.add_log("РМУ", "Водитель %s (№%s в простое) направлен на работы в РМУ (%s)" % [G.staff.short(drv), n, d.no], "info")
			_helper_loop(n, w)
		elif not down and not cur.is_empty():
			_release_helper(n, "техника введена в эксплуатацию")

func _release_helper(n: String, why: String) -> void:
	var cur: Dictionary = rmu_helpers.get(n, {})
	if cur.is_empty(): return
	G.docs.add_row(cur.doc, [G.format_time(), "Возвращён на технику №%s: %s (на РМУ %.1f ч)" % [n, why, (G.minutes - cur.since) / 60.0]])
	if is_instance_valid(cur.worker): cur.worker.queue_free()
	rmu_helpers.erase(n)

## Работа прикомандированного водителя на РМУ: переходы между постом ТО, стеллажами и мойкой, перенос ТМЦ
func _helper_loop(n: String, w) -> void:
	var wh = G.world.warehouse
	var spots := [wh.rmu_point, wh.bay + Vector3(4, 0, 0), wh.bay + Vector3(-4, 0, 2), wh.origin + Vector3(-6, 0, -9), Vector3(190, 0, 46)]
	while rmu_helpers.has(n) and is_instance_valid(w):
		var p: Vector3 = spots[randi() % spots.size()] + Vector3(randf_range(-1.5, 1.5), 0, randf_range(-1.5, 1.5))
		await w.walk_to(p)
		if not is_instance_valid(w): return
		await w.work(randf_range(240.0, 900.0))

## Коэффициент длительности ремонта/ТО: свой водитель помогает (−15 %), каждый прикомандированный ускоряет РМУ (−3 %, до −15 %)
func helper_k(unit: String) -> float:
	var k := 1.0 - minf(0.15, rmu_helpers.size() * 0.03)
	if rmu_helpers.has(unit): k *= 0.85
	return k

func _on_hour(_d: Dictionary) -> void:
	_update_rmu_helpers()
	for v in _units():
		if randf() < 1.0 / 40000.0: fail_meter(v)   # редкий отказ
		var m := _meter(v)
		if not m.ok and m.act != "" and G.minutes >= m.get("replace_at", INF): _replace_meter(v, m)

func _replace_meter(v, m: Dictionary) -> void:
	var calc: float = v.engine_hours - m.fail_h
	var a: Dictionary = G.docs.create("meter_replace_act", {"unit": v.number, "links": [m.act], "fields": {
		"Показания снятого счётчика": "%.1f мч" % m.frozen, "Расчётная наработка за период неисправности": "%.1f мч (по рапортам)" % calc,
		"Показания установленного счётчика": "0,0 мч", "Общая наработка машины": "%.1f мч = %.1f + %.1f + 0,0" % [v.engine_hours, m.fail_h, calc],
		"График ТО": "ведётся по общей наработке без сбоя"}})
	G.docs.sign(a, G.staff.on_duty("Механик 2-й категории"), "Механик"); G.docs.sign(a, G.staff.on_duty("Автоэлектрик 5 разряда"), "Электрик")
	m.ok = true; m.base = v.engine_hours; m.act = ""; m.erase("replace_at")
	G.add_log("Механик", "№%s: счётчик моточасов заменён (%s)" % [v.number, a.no], "good")

# ---------- п.80 участие экипажа в ТО и ремонте ----------
## Закреплённый водитель/машинист дежурной бригады помогает слесарям: работы идут быстрее
func crew_helper(unit: String) -> Dictionary:
	var si: Dictionary = G.shift_info()
	return G.staff.by_unit(unit, si.crew if si.crew != "" else G.day_crew_at(G.total_minutes()))

func crew_k(unit: String) -> float:
	var p := crew_helper(unit)
	return 1.0 if p.is_empty() else lerpf(0.92, 0.8, p.get("skill", 0.6))

func render() -> String:
	var si: Dictionary = G.shift_info()
	var t := "\n[b][color=#f4b400]Ежесменный осмотр и выпуск на линию[/color][/b]\n"
	for v in _units():
		var e: Dictionary = eo.get(v.number, {})
		var link: String = (" [url=doc:%s]%s[/url]" % [e.doc, e.doc]) if e.get("doc", "") != "" else ""
		var rm: String = (" — " + ", ".join(e.remarks)) if e.get("remarks", []).size() > 0 else ""
		var col := "#8ee0b0" if e.get("status", "") == "ok" and e.get("crew", "") == si.crew else ("#ff8a80" if e.get("status", "") == "blocked" else "#cccccc")
		var mt := "" if _meter(v).ok else " · [color=#ffb74d]счётчик неисправен[/color]"
		t += "%s №%s: [color=%s]%s[/color]%s%s%s\n" % [v.get("model_name"), v.number, col, status_text(v), rm, link, mt]
	if not rmu_helpers.is_empty():
		t += "\n[b]Прикомандированы к РМУ (техника в простое):[/b]\n"
		for n in rmu_helpers: t += "%s (№%s) — на РМУ %s, [url=doc:%s]%s[/url]\n" % [G.staff.short(rmu_helpers[n].person), n, "%.0f ч" % ((G.minutes - rmu_helpers[n].since) / 60.0), rmu_helpers[n].doc.no, rmu_helpers[n].doc.no]
	if not release_doc.is_empty(): t += "\nЖурнал выпуска: [url=doc:%s]%s[/url]\n" % [release_doc.no, release_doc.no]
	return t

func to_dict() -> Dictionary:
	return {"eo": eo, "meters": meters}
