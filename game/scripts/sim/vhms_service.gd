class_name VhmsService
extends Node
## VHMS (Vehicle Health Monitoring System) — бортовая система мониторинга техники Komatsu (HD785-7, PC1250SP-7).
## Раз в вахту инженер по планированию и учёту объезжает всю технику Komatsu на служебном УАЗ «Фермер»:
## машина стоит на ровной площадке, двигатель на холостом ходу; инженер поднимается в кабину, подключает ноутбук
## кабелем к разъёму выгрузки (download connector) контроллера VHMS и программой VHMS Technical Analysis Tool
## снимает накопленные данные: историю неисправностей, тренды параметров, «снимки» событий, данные
## бортового весоизмерителя (PLM). Затем данные отправляются дилеру Komatsu (e-mail/FTP, KOMTRAX Plus) и
## оформляется отчёт. Номера разъёмов/кабелей — по документации изготовителя (требует уточнения для HD785-7).

const DAYS := [3, 18]          # съём в начале каждой вахты (утро дневной смены)
var done := {}                 # "месяц|день" → номер отчёта
var running := false
var worker: Warehouse.Worker
var label: Label3D
var rows: Array = []

func _ready() -> void:
	G.hour_passed.connect(_on_hour)

func _on_hour(d: Dictionary) -> void:
	var key := "%d|%d" % [d.month, d.day]
	if running or done.has(key) or not (d.day in DAYS) or d.hour != 7: return
	done[key] = ""
	start_round()

func _komatsu() -> Array:
	return G.world.vehicles.filter(func(v): return is_instance_valid(v) and str(v.get("model_name")).to_lower().contains("komatsu"))

func _engineer() -> Dictionary:
	var crew: String = G.shift_info().crew if G.shift_info().crew != "" else G.day_crew_at(G.total_minutes())
	var p := G.staff.by_position("Инженер по планированию и учету", crew)
	if p.is_empty():   # вакансия — съём выполняет старший механик вахты
		p = G.staff.on_duty("Старший механик")
	return p

## Объезд всей техники Komatsu с выгрузкой данных VHMS
func start_round() -> void:
	running = true; rows = []
	var eng := _engineer()
	if eng.is_empty(): running = false; return
	# самосвалы — только стоящие на линии готовности (машина на ровной площадке, двигатель на ХХ); на ремонте — при следующем объезде
	var units := _komatsu().filter(func(v): return v.kind != "haul" or v.get("at_park"))
	G.add_log("Планирование", "Съём данных VHMS (раз в вахту): %s, техника Komatsu — %d ед." % [G.staff.short(eng), units.size()], "info")
	# самосвалы на линии готовности задерживаются до выгрузки данных (машина на ровной площадке, двигатель на ХХ)
	for v in units: if v.kind == "haul": v.set("vhms_hold", true)
	# служебный УАЗ «Фермер» механической службы — свободный из двух
	var fs: FieldService = G.world.get("field")
	var car_no := ""
	if fs:
		for no in ["УАЗ-1", "УАЗ-2"]:
			if not fs.busy.get(no, false) and fs._aux(no) != null: car_no = no; break
	var car: AuxVehicle = fs._aux(car_no) if car_no != "" else null
	if car: fs.busy[car_no] = true
	worker = Warehouse.Worker.new(eng, Color(0.95, 0.95, 0.95), Color(0.95, 0.95, 0.95)); add_child(worker); worker.visible = false
	G.world.workers.append(worker)
	label = Label3D.new(); label.billboard = BaseMaterial3D.BILLBOARD_ENABLED; label.font_size = 64; label.pixel_size = 0.006
	label.outline_size = 10; label.modulate = Color(0.55, 0.9, 1.0); label.visible = false; add_child(label)
	# порядок объезда: сначала самосвалы на линии готовности, затем экскаваторы в карьере
	# самосвалы — с восточного края ряда на запад: УАЗ едет по проезду за рядом, не разворачиваясь у машин
	units.sort_custom(func(a, b):
		var ka := 0 if a.kind == "haul" else 1; var kb := 0 if b.kind == "haul" else 1
		if ka != kb: return ka < kb
		return a.global_position.x > b.global_position.x)
	for v in units:
		await _visit(v, car)
	if car: worker.visible = false; await G.world.field._home(car); fs.busy[car_no] = false
	G.world.workers.erase(worker); worker.queue_free(); label.queue_free()
	var d: Dictionary = G.docs.create("vhms_report", {"responsible": {"name": eng.name, "position": eng.position},
		"fields": {"Система": "Komatsu VHMS (Vehicle Health Monitoring System)", "Способ съёма": "ноутбук + кабель к разъёму выгрузки контроллера VHMS, программа VHMS Technical Analysis Tool",
			"Периодичность": "один раз в вахту", "Передача данных": "дилеру Komatsu по e-mail/FTP (KOMTRAX Plus) — отправлено", "Охват": "%d ед. техники Komatsu" % units.size()},
		"columns": ["Ед.", "Модель", "Моточасы", "Объём, МБ", "Время съёма", "Коды/события за период", "PLM: рейсы / перегруз", "Замечания"], "rows": rows,
		"text": "Данные приложены к отчёту и переданы для анализа трендов. Отклонения по трендам включаются в план ТО и ремонтов."})
	G.docs.sign(d, eng, "Снял данные VHMS"); G.docs.sign(d, G.staff.on_duty("Старший механик"), "Ознакомлен")
	var key := "%d|%d" % [G.date().month, G.date().day]; done[key] = d.no
	G.add_log("Планирование", "Съём VHMS завершён: %d ед., отчёт %s" % [units.size(), d.no], "good")
	running = false

func _visit(v, car) -> void:
	var b: Basis = v.global_transform.basis; var p: Vector3 = v.global_position
	# подъезд на УАЗ «Фермер» к машине (стоянка сбоку на безопасном расстоянии)
	var stop: Vector3 = (Vector3(p.x + 4.0, 0, p.z - 14.0) if v.get("at_park") else _ex_stop(v))   # у линии готовности — в проезде за рядом машин (подъезд не пересекает ряд)
	if v.kind == "excavator": v.set("vhms_soon", true)   # диспетчер перестаёт направлять самосвалы в этот забой
	if car:
		car.status_text = "Съём VHMS: следует к №%s" % v.number
		worker.visible = false
		if v.get("at_park") and car.global_position.distance_to(stop) < 40.0: await car.follow([stop], false, 5.0)   # к соседней машине — по проезду
		else: await car.drive_to(G.world.roads.nearest_node(stop), [stop], 9.0)
		car.status_text = "Съём VHMS: стоит у №%s" % v.number
		worker.position = car.global_position + car.global_transform.basis.x * 1.4
	else: worker.position = stop
	worker.visible = true
	if v.kind == "excavator": v.set("vhms_hold", true)
	# подход к лестнице и подъём в кабину
	var ladder_low: Vector3 = p + b.x * -2.2 + b.z * 4.9 if v.kind == "haul" else p + b.x * -2.6 + b.z * 1.0
	var cab_h := 4.3 if v.kind == "haul" else 4.0
	await worker.walk_to(Vector3(ladder_low.x, G.world.terrain.height_at(ladder_low.x, ladder_low.z), ladder_low.z))
	var tw := create_tween(); tw.tween_property(worker, "position:y", worker.position.y + cab_h, 6.0)   # подъём по лестнице
	await tw.finished
	worker.visible = false
	# выгрузка данных: прогресс над машиной
	var mb := snappedf(randf_range(6.0, 18.0) + v.engine_hours * 0.002, 0.1)
	var sec := 240.0 + mb * 25.0
	label.visible = true
	var t := 0.0
	while t < sec:
		label.global_position = p + Vector3(0, 8.0, 0)
		label.text = "VHMS №%s: выгрузка данных %d%%\n%.1f из %.1f МБ" % [v.number, int(t / sec * 100.0), mb * t / sec, mb]
		await get_tree().create_timer(5.0, false).timeout
		t += 5.0
	label.visible = false
	worker.visible = true
	var tw2 := create_tween(); tw2.tween_property(worker, "position:y", worker.position.y - cab_h, 6.0)
	await tw2.finished
	rows.append(_row(v, mb, sec))
	v.set("vhms_hold", false)
	if v.kind == "excavator": v.set("vhms_soon", false)
	await worker.walk_to(car.global_position + car.global_transform.basis.x * 1.4 if car else stop)

func _row(v, mb: float, sec: float) -> Array:
	var codes := []
	var fs = G.world.faults
	if fs:
		var st: Dictionary = fs._state(v)
		for id in st.w:
			for h in st.w[id].hist: codes.append("%s (%s)" % [fs.db[id].name, h.level])
	var plm := "—"
	if v.kind == "haul":
		var trips: int = int(v.get("trips_done")) if v.get("trips_done") != null else 0
		plm = "%d / %d" % [trips, int(trips * 0.04)]
	var rem := "отклонений трендов нет" if codes.is_empty() else "передано в план ТО"
	return [v.number, v.model_name, "%.0f" % v.engine_hours, "%.1f" % mb, "%d мин" % int(sec / 60.0), ", ".join(codes) if codes else "нет", plm, rem]

func to_dict() -> Dictionary: return {"done": done}

## Место стоянки УАЗ у экскаватора: сбоку или сзади, в стороне от места погрузки, кармана ожидания и петли разворота самосвалов
func _ex_stop(v) -> Vector3:
	var p: Vector3 = v.global_position
	var F = v.get("face")
	if not (F is Dictionary) or not F.has("spot"): return p + v.global_transform.basis.x * -11.0 + v.global_transform.basis.z * 4.0
	var keep: Array = [F.spot, F.wait_pt, F.exit_pt] + F.uturn + F.wait_route
	var to_spot := Vector3(F.spot.x - p.x, 0, F.spot.z - p.z).normalized()
	var best := p - to_spot * 12.0; var best_d := -1.0
	for ang in [PI, PI * 0.75, -PI * 0.75, PI / 2.0, -PI / 2.0]:
		var c: Vector3 = p + to_spot.rotated(Vector3.UP, ang) * 12.0
		if absf(G.world.terrain.height_at(c.x, c.z) - p.y) > 1.5: continue   # не на навале и не под уступом
		var dmin := 1e9
		for k in keep: dmin = minf(dmin, Vector2(k.x - c.x, k.z - c.z).length())
		if dmin > best_d: best_d = dmin; best = c
	return best
