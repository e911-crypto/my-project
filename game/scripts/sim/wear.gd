class_name WearSystem
extends Node
## П.88 — износ рабочих органов и шин по фактической работе:
## • шины карьерного самосвала 27.00R49 — каждое колесо отдельно (протектор, мм; паспорт шины);
## • футеровка кузова по зонам (днище, борта, козырёк) — от тоннажа и абразивности породы;
## • зубья и режущая кромка ковша экскаватора (накопление — в excavator.gd).
## Последствия: изношенные зубья — неполное наполнение ковша и дольше цикл; шина ниже предела — замена на
## шиномонтаже; футеровка ниже предела — сварочный ремонт (наплавка/замена листов) с ПСП и АДД.
## Нормы — расчётные (игровые), подлежат уточнению по данным изготовителей.

const TREAD_NEW := 66.7      # мм: Bridgestone VRLS 27.00R49 E-4 — глубина протектора 84/32" (брошюра изготовителя)
const TREAD_MIN := 15.0      # мм, предел замены (расчётно, игровая норма)
const TIRE_PN := "561-30-19510"          # шина по каталогу HD785-7 (S0120-001001)
const TIRE_NAME := "YOSHLIK ROCK E4 27.00R49"   # своя марка (на боковине модели)
## Колесо машины для позиции POS: порядок колёс самосвала (haul_truck.gd) — ПП, ЗПВ, ЗПН, ПЛ, ЗЛВ, ЗЛН
const WHEEL_OF_POS := [3, 0, 5, 4, 1, 2]
const LINER_NEW := 16.0      # мм, износостойкий лист днища (расчётно)
const LINER_MIN := 8.0
const POS := ["ПЛ (переднее левое)", "ПП (переднее правое)", "ЗЛН (заднее левое наружное)", "ЗЛВ (заднее левое внутреннее)", "ЗПВ (заднее правое внутреннее)", "ЗПН (заднее правое наружное)"]
var trucks := {}      # номер → {tires:[{pos, serial, tread, km, installed}], liner:{floor, sides, canopy}, last_odo, last_t}
var _sn := 0          # счётчик выданных серийных номеров (сохраняется: номер не повторяется никогда)
var issued := {}      # все когда-либо выданные серийные номера шин
var retired: Array = []   # снятые шины: {serial, unit, pos, km, tread, reason, installed, removed}
var busy := {}

## Новый индивидуальный серийный номер шины: YK + год и неделя выпуска + порядковый номер. Повтор исключён: счётчик и
## перечень выданных номеров хранятся в сохранении.
func new_serial() -> String:
	var d: Dictionary = G.date()
	while true:
		_sn += 1
		var sn := "YK%02d%02d-%05d" % [int(d.year) % 100, clampi((int(d.month) * 30 + int(d.day)) / 7 + 1, 1, 52), _sn]
		if not issued.has(sn): issued[sn] = true; return sn
	return ""

func _new_tire(i: int, tread: float) -> Dictionary:
	return {"pos": POS[i], "serial": new_serial(), "tread": tread, "km": 0.0, "installed": G.minutes}

## Самосвал — в учёт шин и футеровки (при вводе в парк)
func register(v) -> void:
	if trucks.has(v.number): return
	var ts := []
	for i in 6: ts.append(_new_tire(i, TREAD_NEW - randf_range(0.0, 8.0)))
	trucks[v.number] = {"v": v, "tires": ts, "liner": {"Днище": LINER_NEW - randf_range(0, 2), "Борта": LINER_NEW - randf_range(0, 1.5), "Козырёк": LINER_NEW - randf_range(0, 1)}, "last_odo": v.odometer, "last_t": 0.0}
	show_on_wheels(v)
	BedLiner.fit(v, trucks[v.number].liner)

## Серийный номер и износ протектора — на колёсах модели (номер на обеих боковинах, высота грунтозацепов по остатку протектора)
func show_on_wheels(v) -> void:
	var w: Dictionary = trucks.get(v.number, {})
	if w.is_empty() or not is_instance_valid(v) or v.get("wheels") == null or v.wheels.size() < 6: return
	for i in 6:
		var t: Dictionary = w.tires[i]
		var wh: Node = v.wheels[WHEEL_OF_POS[i]]
		if wh.get_child_count() == 0: continue
		var vis: Node = wh.get_child(0)
		if vis is GeometryInstance3D: vis.set_instance_shader_parameter("wear", clampf(1.0 - float(t.tread) / TREAD_NEW, 0.0, 1.0))
		for nm in ["SerialOut", "SerialIn"]:
			var lb := vis.get_node_or_null(nm) as Label3D
			if lb != null: lb.text = str(t.serial)

func setup() -> void:
	G.hour_passed.connect(_on_hour)
	for v in G.world.vehicles:
		if v is HaulTruck: register(v)

## Тоннаж разгрузки — износ футеровки (вызывается при погрузке)
func on_load(v, t: float, mat: String) -> void:
	var w: Dictionary = trucks.get(v.number, {})
	if w.is_empty(): return
	var abr := 1.5 if mat == "ore" else 1.0
	w.liner["Днище"] -= t * 1.3e-5 * abr; w.liner["Борта"] -= t * 0.6e-5 * abr; w.liner["Козырёк"] -= t * 0.3e-5 * abr
	BedLiner.fit(v, w.liner)

## Отладка (--wearout): изношенная шина у первого самосвала и зубья ковша у экскаваторов — замена на ближайшем часовом шаге
func debug_wearout() -> void:
	var k := 0
	for n in trucks:
		if k == 0: trucks[n].tires[0].tread = TREAD_MIN - 0.1
		elif k == 1: trucks[n].liner["Днище"] = LINER_MIN - 0.1     # второй самосвал — изношенная футеровка днища
		else: break
		k += 1
	for v in G.world.vehicles:
		if v is Excavator: v.health.bucket_teeth = 0.2

func _on_hour(_d: Dictionary) -> void:
	var cold: bool = G.world.env_ctrl and G.world.env_ctrl.temp < -20.0
	for v in G.world.vehicles:                      # самосвалы, введённые в парк позже, — тоже в учёт
		if v is HaulTruck and not trucks.has(v.number): register(v)
	for n in trucks:
		var w: Dictionary = trucks[n]; var v = w.v
		if not is_instance_valid(v): continue
		var km: float = maxf(0.0, (v.odometer - w.last_odo) / 1000.0); w.last_odo = v.odometer
		for i in 6:
			var t: Dictionary = w.tires[i]
			var k := 1.0 + (0.25 if i < 2 else 0.0) + (0.15 if i in [3, 4] else 0.0) + (0.1 if cold else 0.0)   # рулевые и внутренние спарки — быстрее
			t.tread -= km * 0.00063 * k * (1.0 + v.load_t / maxf(1.0, v.capacity) * 0.4)
			t.km += km
			if t.tread <= TREAD_MIN and not busy.get(n, false): _tire_change(v, i)
		show_on_wheels(v)
		for z in w.liner:
			if w.liner[z] <= LINER_MIN and not busy.get(n, false): _liner_repair(v, z)
	for v in G.world.vehicles:
		if v is Excavator and v.health.bucket_teeth < 0.25 and not busy.get(v.number, false): _teeth_change(v)

func _tire_change(v, i: int) -> void:
	busy[v.number] = true
	var w: Dictionary = trucks[v.number]; var t: Dictionary = w.tires[i]
	var req: Dictionary = G.docs.create("tire_request", {"unit": v.number, "fields": {"Позиция": t.pos, "Шина": "%s (кат. № %s), сер. № %s" % [TIRE_NAME, TIRE_PN, t.serial], "Остаточный протектор": "%.0f мм (предел %.0f мм)" % [t.tread, TREAD_MIN], "Пробег шины": "%.0f км" % t.km}})
	G.docs.sign(req, G.staff.on_duty("Механик 2-й категории"), "Механик")
	# после разгрузки самосвал своим ходом идёт на шиномонтажный участок (у РМУ) — не останавливается посреди дороги
	var moved := false
	if v is WheeledVehicle and v.fault == null:
		var sp := Vector3(160, G.world.terrain.height_at(160.0, 38.0), 38)
		v.service_label = "Замена шины %s (шиномонтажный участок)" % t.pos
		v.service_node = G.world.roads.nearest_node(sp); v.service_spot = sp; v.service = true
		while not v.get("at_service"): await get_tree().create_timer(5.0, false).timeout
		moved = true
	else:
		v.fault = {"name": "Замена шины %s (шиномонтаж)" % t.pos, "engine_off": true}
	await get_tree().create_timer(3.0 * 3600.0, false).timeout   # демонтаж/монтаж шины 27.00R49 с шиномонтажником
	var old: String = t.serial; var old_tread: float = t.tread
	retired.append({"serial": old, "unit": v.number, "pos": t.pos, "km": t.km, "tread": old_tread, "reason": "износ протектора до предела", "installed": t.get("installed", 0.0), "removed": G.minutes})
	t.serial = new_serial(); t.tread = TREAD_NEW; t.km = 0.0; t["installed"] = G.minutes
	show_on_wheels(v)
	G.add_money("parts", -18500000.0, "Шина 27.00R49 (условная цена) №%s" % v.number)
	var act: Dictionary = G.docs.create("tire_act", {"unit": v.number, "links": [req.no], "fields": {"Позиция": t.pos, "Снята": "%s, протектор %.0f мм — в утилизацию/восстановление" % [old, old_tread],
		"Установлена": "%s, протектор %.0f мм (новая)" % [t.serial, TREAD_NEW], "Давление": "6,5 бар (холодная шина, расчётно)", "Затяжка гаек": "по схеме, момент по инструкции изготовителя"}})
	G.docs.sign(act, G.staff.on_duty("Шиномонтажник"), "Исполнитель"); G.docs.sign(act, G.staff.on_duty("Механик 2-й категории"), "Принял")
	if moved: v.service = false; v.service_label = ""
	else: v.fault = null
	busy[v.number] = false
	G.add_log("Шиномонтаж", "№%s: заменена шина %s (%s)" % [v.number, t.pos, act.no], "good")

func _liner_repair(v, zone: String) -> void:
	busy[v.number] = true
	var w: Dictionary = trucks[v.number]
	var dv: Dictionary = G.docs.create("defect_list", {"unit": v.number, "fields": {"Узел": "Футеровка кузова — " + zone, "Остаточная толщина": "%.1f мм (предел %.0f мм)" % [w.liner[zone], LINER_MIN], "Заключение": "наплавка/замена изношенных листов"}})
	G.docs.sign(dv, G.staff.on_duty("Механик 2-й категории"), "Механик")
	G.add_log("Механик", "№%s: футеровка кузова (%s) изношена до %.1f мм — сварочный ремонт в карьере (%s)" % [v.number, zone.to_lower(), w.liner[zone], dv.no], "warn")
	if G.world.get("field"): await G.world.field.weld_repair(v, 6.0, "Ремонт футеровки кузова: %s (замена листов, наплавка)" % zone)
	else:
		v.fault = {"name": "Ремонт футеровки кузова (%s)" % zone, "engine_off": true}
		await get_tree().create_timer(6.0 * 3600.0, false).timeout
	w.liner[zone] = LINER_NEW
	BedLiner.fit(v, w.liner)
	v.fault = null; busy[v.number] = false
	G.add_log("Механик", "№%s: футеровка кузова (%s) восстановлена — %d мм" % [v.number, zone.to_lower(), int(LINER_NEW)], "good")

func _teeth_change(v) -> void:
	busy[v.number] = true
	var was: float = v.health.bucket_teeth
	v.fault = {"name": "Замена зубьев и адаптеров ковша", "engine_off": true}
	G.add_log("Механик", "№%s: износ зубьев ковша %d %% — замена зубьев (около 2 ч), самосвалы направлены на другие забои" % [v.number, int((1.0 - was) * 100.0)], "warn")
	await get_tree().create_timer(2.0 * 3600.0, false).timeout
	v.health.bucket_teeth = 1.0; v.health.cutting_edge = maxf(v.health.cutting_edge, 0.8)
	G.add_money("parts", -6 * 380000.0, "Зубья ковша PC1250 ×6 (условная цена)")
	var act: Dictionary = G.docs.create("teeth_act", {"unit": v.number, "fields": {"Состояние до замены": "износ зубьев %d %%" % int((1.0 - was) * 100.0), "Заменено": "зубья ковша — 6 шт., фиксаторы — 6 шт.", "Режущая кромка": "осмотрена, наплавка по необходимости"}})
	G.docs.sign(act, G.staff.on_duty("Механик 2-й категории"), "Исполнитель")
	v.fault = null; busy[v.number] = false
	G.add_log("Механик", "№%s: зубья ковша заменены (%s), экскаватор в работе" % [v.number, act.no], "good")

## Коэффициент наполнения ковша по износу зубьев (для экскаватора)
static func fill_k(teeth: float) -> float: return 0.78 + 0.22 * teeth

func summary(v) -> String:
	var w: Dictionary = trucks.get(v.number, {})
	if w.is_empty(): return ""
	var t := "Шины (протектор, мм): "
	for x in w.tires: t += "%s %.0f · " % [str(x.pos).split(" ")[0], x.tread]
	t += "\nФутеровка, мм: днище %.1f · борта %.1f · козырёк %.1f" % [w.liner["Днище"], w.liner["Борта"], w.liner["Козырёк"]]
	return t

## Шина по серийному номеру: где стоит сейчас или когда и почему снята
func find_tire(serial: String) -> Dictionary:
	for n in trucks:
		for t in trucks[n].tires:
			if str(t.serial) == serial: return {"unit": n, "tire": t, "state": "в работе"}
	for r in retired:
		if str(r.serial) == serial: return {"unit": r.unit, "tire": r, "state": "снята"}
	return {}

## Учёт шин по серийным номерам — вкладка «Шины»: установленные (машина, позиция, дата установки, пробег, остаток
## протектора) и снятые (причина, пробег до снятия).
func render_tires() -> String:
	var t := "[b][color=#f4b400]Учёт шин %s · кат. № %s[/color][/b]  (новая — %.1f мм, предел замены — %.0f мм)\n\n" % [TIRE_NAME, TIRE_PN, TREAD_NEW, TREAD_MIN]
	t += "[table=7][cell][b]Серийный № [/b][/cell][cell][b]Машина [/b][/cell][cell][b]Позиция [/b][/cell][cell][b]Установлена [/b][/cell][cell][b]Пробег, км [/b][/cell][cell][b]Протектор, мм [/b][/cell][cell][b]Остаток[/b][/cell]"
	var nums: Array = trucks.keys(); nums.sort()
	for n in nums:
		for x in trucks[n].tires:
			var left: float = clampf((float(x.tread) - TREAD_MIN) / (TREAD_NEW - TREAD_MIN), 0.0, 1.0)
			var col := "#8ee0b0" if left > 0.4 else ("#f4b400" if left > 0.15 else "#ff8a8a")
			var d: Dictionary = G.date_at(float(x.get("installed", 0.0)) + G.start_hour * 60.0)
			t += "[cell]%s [/cell][cell]№%s [/cell][cell]%s [/cell][cell]%02d.%02d.%d [/cell][cell]%.0f [/cell][cell]%.1f [/cell][cell][color=%s]%d %%[/color][/cell]" % [
				x.serial, n, str(x.pos).split(" ")[0], int(d.day), int(d.month) + 1, int(d.year), float(x.km), float(x.tread), col, int(left * 100.0)]
	t += "[/table]"
	if not retired.is_empty():
		t += "\n\n[b]Снятые шины (%d)[/b]\n[table=6][cell][b]Серийный № [/b][/cell][cell][b]Машина [/b][/cell][cell][b]Позиция [/b][/cell][cell][b]Снята [/b][/cell][cell][b]Пробег, км [/b][/cell][cell][b]Причина[/b][/cell]" % retired.size()
		for r in retired:
			var d2: Dictionary = G.date_at(float(r.get("removed", 0.0)) + G.start_hour * 60.0)
			t += "[cell]%s [/cell][cell]№%s [/cell][cell]%s [/cell][cell]%02d.%02d.%d [/cell][cell]%.0f [/cell][cell]%s, протектор %.1f мм[/cell]" % [
				r.serial, r.unit, str(r.pos).split(" ")[0], int(d2.day), int(d2.month) + 1, int(d2.year), float(r.km), r.reason, float(r.tread)]
		t += "[/table]"
	return t

func to_dict() -> Dictionary:
	var o := {"_sn": _sn, "_issued": issued.keys(), "_retired": retired}
	for n in trucks: o[n] = {"tires": trucks[n].tires, "liner": trucks[n].liner}
	return o
func from_dict(d: Dictionary) -> void:
	_sn = maxi(_sn, int(d.get("_sn", 0)))
	for sn in d.get("_issued", []): issued[str(sn)] = true
	retired = d.get("_retired", [])
	for n in d:
		if str(n).begins_with("_"): continue
		if trucks.has(n):
			trucks[n].tires = d[n].get("tires", trucks[n].tires); trucks[n].liner = d[n].get("liner", trucks[n].liner)
			for t in trucks[n].tires: issued[str(t.serial)] = true        # номера из сохранения заняты навсегда
			show_on_wheels(trucks[n].v); BedLiner.fit(trucks[n].v, trucks[n].liner)
	for r in retired: issued[str(r.serial)] = true
