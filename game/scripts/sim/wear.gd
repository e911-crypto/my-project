class_name WearSystem
extends Node
## П.88 — износ рабочих органов и шин по фактической работе:
## • шины карьерного самосвала 27.00R49 — каждое колесо отдельно (протектор, мм; паспорт шины);
## • футеровка кузова по зонам (днище, борта, козырёк) — от тоннажа и абразивности породы;
## • зубья и режущая кромка ковша экскаватора (накопление — в excavator.gd).
## Последствия: изношенные зубья — неполное наполнение ковша и дольше цикл; шина ниже предела — замена на
## шиномонтаже; футеровка ниже предела — сварочный ремонт (наплавка/замена листов) с ПСП и АДД.
## Нормы — расчётные (игровые), подлежат уточнению по данным изготовителей.

const TREAD_NEW := 72.0      # мм, 27.00R49 E4 (расчётно)
const TREAD_MIN := 15.0
const LINER_NEW := 16.0      # мм, износостойкий лист днища (расчётно)
const LINER_MIN := 8.0
const POS := ["ПЛ (переднее левое)", "ПП (переднее правое)", "ЗЛН (заднее левое наружное)", "ЗЛВ (заднее левое внутреннее)", "ЗПВ (заднее правое внутреннее)", "ЗПН (заднее правое наружное)"]
var trucks := {}      # номер → {tires:[{pos, serial, tread, km}], liner:{floor, sides, canopy}, last_odo, last_t}
var _sn := 50000
var busy := {}

func setup() -> void:
	G.hour_passed.connect(_on_hour)
	for v in G.world.vehicles:
		if v is HaulTruck:
			var ts := []
			for i in 6:
				_sn += 1; ts.append({"pos": POS[i], "serial": "27.00R49-%d" % _sn, "tread": TREAD_NEW - randf_range(0.0, 8.0), "km": 0.0})
			trucks[v.number] = {"v": v, "tires": ts, "liner": {"Днище": LINER_NEW - randf_range(0, 2), "Борта": LINER_NEW - randf_range(0, 1.5), "Козырёк": LINER_NEW - randf_range(0, 1)}, "last_odo": v.odometer, "last_t": 0.0}

## Тоннаж разгрузки — износ футеровки (вызывается при погрузке)
func on_load(v, t: float, mat: String) -> void:
	var w: Dictionary = trucks.get(v.number, {})
	if w.is_empty(): return
	var abr := 1.5 if mat == "ore" else 1.0
	w.liner["Днище"] -= t * 1.3e-5 * abr; w.liner["Борта"] -= t * 0.6e-5 * abr; w.liner["Козырёк"] -= t * 0.3e-5 * abr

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
		for z in w.liner:
			if w.liner[z] <= LINER_MIN and not busy.get(n, false): _liner_repair(v, z)
	for v in G.world.vehicles:
		if v is Excavator and v.health.bucket_teeth < 0.25 and not busy.get(v.number, false): _teeth_change(v)

func _tire_change(v, i: int) -> void:
	busy[v.number] = true
	var w: Dictionary = trucks[v.number]; var t: Dictionary = w.tires[i]
	var req: Dictionary = G.docs.create("tire_request", {"unit": v.number, "fields": {"Позиция": t.pos, "Шина": "27.00R49, сер. № " + t.serial, "Остаточный протектор": "%.0f мм (предел %.0f мм)" % [t.tread, TREAD_MIN], "Пробег шины": "%.0f км" % t.km}})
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
	_sn += 1
	var old: String = t.serial; t.serial = "27.00R49-%d" % _sn; var old_tread: float = t.tread; t.tread = TREAD_NEW; t.km = 0.0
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

func to_dict() -> Dictionary:
	var o := {}
	for n in trucks: o[n] = {"tires": trucks[n].tires, "liner": trucks[n].liner}
	return o
func from_dict(d: Dictionary) -> void:
	for n in d:
		if trucks.has(n):
			trucks[n].tires = d[n].get("tires", trucks[n].tires); trucks[n].liner = d[n].get("liner", trucks[n].liner)
