class_name FieldService
extends Node
## Полевые работы в карьере: доставка прицепного оборудования тягачами и возврат на базу.
## • ПМУ (передвижная моечная установка) — буксирует погрузчик ZL50; мойка техники перед полевым ТО.
## • ПСП (передвижной сварочный пост, вагон-бытовка) — буксирует погрузчик; при длительном сварочном ремонте
##   остаётся в карьере: сварщики греются, обедают и пьют чай внутри.
## • АДД-4004 «Искра» ×2 — сварочные агрегаты на шасси, буксируют УАЗ «Фермер» или ПРМ.
## • ПРМ доставляет механиков, инструмент и материалы к месту полевого ТО.

## Площадка полевого ТО и ремонта на дне карьера (гор. −96), рядом с петлёй разворота
const SPOT := Vector3(-392, -96, -222)
const SPOT_YAW := PI / 2.0     # машина стоит носом на восток
## Отдельная площадка сварочного ремонта (западная часть), чтобы не занимать площадку полевого ТО
const SPOT_W := Vector3(-450, -96, -222)

var pmu: Pmu
var psp: Psp
var adds: Array = []
var busy := {}                 # оборудование/тягач → занято
var prm_open := false
var log_rows: Array = []

func setup() -> void:
	var y := func(p: Vector3) -> Vector3: return Vector3(p.x, G.world.terrain.height_at(p.x, p.z), p.z)
	# площадка прицепного оборудования у РМУ: дышлами на север, к проезду площадки
	pmu = Pmu.new(); add_child(pmu); pmu.home = Vector3(184, 0, 84); pmu.home_yaw = PI
	psp = Psp.new(); add_child(psp); psp.home = Vector3(191, 0, 84); psp.home_yaw = PI
	for i in 2:
		var a := AddWelder.new(); a.number = "АДД-%d" % (i + 1); add_child(a); a.home = Vector3(197.0 + i * 4.0, 0, 82); a.home_yaw = PI; adds.append(a)
	for t in [pmu, psp] + adds: t.place(t.home, t.home_yaw)

func _aux(number: String) -> AuxVehicle:
	for v in G.world.vehicles: if v is AuxVehicle and v.number == number: return v
	return null

func _node_near(p: Vector3) -> String: return G.world.roads.nearest_node(p)

## Тягач подъезжает к прицепу, сдаёт назад к сцепной петле, сцепка
func _hitch(t: TowTrailer, tow: AuxVehicle) -> void:
	var ax := t.axis(); var side := Vector3(-ax.z, 0, ax.x); var eye := t.eye()
	var hz := absf(TowTrailer.hitch_of(tow).z)
	tow.status_text = "Следует за %s" % t.number
	await tow.drive_to(_node_near(eye), [eye + side * 9.0 + ax * 5.0, eye + ax * (hz + 13.0)], 7.0)
	tow.status_text = "Сцепка с %s" % t.number
	await tow.follow([eye + ax * (hz + 5.0), eye + ax * (hz + 0.15)], true, 1.2)
	await get_tree().create_timer(40.0, false).timeout          # сцепка, страховочная цепь, разъём фонарей
	t.hitch(tow)

## Буксировка к месту: прицеп встаёт в точке site осью по направлению yaw (дышлом вперёд)
func _tow_to(t: TowTrailer, tow: AuxVehicle, site: Vector3, yaw: float) -> void:
	var dir := Vector3(sin(yaw), 0, cos(yaw)); var hz := absf(TowTrailer.hitch_of(tow).z)
	var T := site + dir * (t.L + hz)
	t.status_text = "Буксируется (%s)" % tow.number; tow.status_text = "Буксирует %s" % t.number
	await tow.drive_to(_node_near(T - dir * 20.0), [T - dir * 20.0, T - dir * 6.0, T], 6.0)
	await get_tree().create_timer(30.0, false).timeout
	t.unhitch()

func _home(tow: AuxVehicle) -> void:
	tow.status_text = "Возврат на стоянку"
	var hd := Vector3(sin(tow.home_yaw), 0, cos(tow.home_yaw))
	await tow.drive_to(_node_near(tow.home), [tow.home + hd * 16.0 + Vector3(6, 0, 0), tow.home + hd * 14.0], 8.0)
	await tow.follow([tow.home + hd * 4.0, tow.home], true, 1.5)
	tow.status_text = "На стоянке"; tow.parked = true

## Доставка прицепа тягачом к месту и возврат тягача на стоянку (асинхронно)
func deliver(t: TowTrailer, tow_no: String, site: Vector3, yaw: float, stay_tow := false) -> void:
	t.set_meta("at_site", false)
	var tow := _aux(tow_no)
	if tow == null: t.place(site, yaw); t.set_meta("at_site", true); return
	while busy.get(tow_no, false): await get_tree().create_timer(5.0, false).timeout
	busy[tow_no] = true
	await _hitch(t, tow)
	await _tow_to(t, tow, site, yaw)
	t.status_text = "На месте работ"; t.set_meta("at_site", true)
	_log("%s доставлен к месту работ (%s)" % [t.number, tow_no])
	if not stay_tow: await _home(tow)
	busy[tow_no] = false

func retrieve(t: TowTrailer, tow_no: String) -> void:
	var tow := _aux(tow_no)
	if tow == null: t.place(t.home, t.home_yaw); return
	while busy.get(tow_no, false): await get_tree().create_timer(5.0, false).timeout
	busy[tow_no] = true
	await _hitch(t, tow)
	await _tow_to(t, tow, t.home, t.home_yaw)
	t.status_text = "На площадке РМУ"
	_log("%s возвращён на площадку РМУ (%s)" % [t.number, tow_no])
	await _home(tow)
	busy[tow_no] = false

func _log(s: String) -> void:
	log_rows.append([G.format_time(), s]); G.add_log("РМУ", s, "info")

func spot_local(dx: float, dz: float) -> Vector3:
	var f := Vector3(sin(SPOT_YAW), 0, cos(SPOT_YAW)); var s := Vector3(-f.z, 0, f.x)
	return SPOT + f * dx + s * dz

# ---------- полевое ТО: ПМУ + ПРМ ----------
## Подготовка: ПМУ (погрузчик) и ПРМ с механиками выезжают к площадке полевого ТО
func prepare_to(c: Dictionary) -> void:
	c.field_ready = false
	deliver(pmu, "ZL50G-1", spot_local(22.0, -3.0), SPOT_YAW)   # параллельно с выездом ПРМ
	var prm := _aux("ПРМ")
	while busy.get("ПРМ", false): await get_tree().create_timer(5.0, false).timeout
	busy["ПРМ"] = true
	if prm:
		prm.status_text = "Выезд на полевое ТО №%s" % c.board
		await prm.drive_to(_node_near(SPOT), [spot_local(-18.0, 13.0), spot_local(2.0, 13.0)], 8.0)
		prm.status_text = "Полевое ТО №%s: мастерская развёрнута" % c.board; prm_open = true
	await _wait_all([pmu])
	c.field_ready = true

func prm_pick() -> Vector3:
	var prm := _aux("ПРМ")
	return (prm.global_transform * Vector3(1.6, 0, -4.4)) if prm else SPOT + Vector3(0, 0, 10)

func wash(c: Dictionary, v) -> void:
	while not c.get("field_ready", false): await get_tree().create_timer(5.0, false).timeout
	c.stage = "Полевое ТО: мойка (ПМУ)"
	get_tree().create_timer(300.0, false).timeout.connect(func(): G.world.ev_shot("wash", v.global_position, v.rotation.y + PI * 0.75))   # отладка: кадр мойки
	var used: float = await pmu.wash(v, 2400.0)
	c["wash_m3"] = used
	_log("№%s: мойка ПМУ перед полевым ТО, расход воды %.1f м³ (подогрев, мороз %.0f °C)" % [c.board, used, G.world.env_ctrl.temp if G.world.env_ctrl else 0.0])

func finish_to(c: Dictionary) -> void:
	var prm := _aux("ПРМ")
	prm_open = false
	retrieve(pmu, "ZL50G-1")
	if prm: await _home(prm)
	busy["ПРМ"] = false

# ---------- длительный сварочный ремонт в карьере: ПСП + 2 АДД «Искра» ----------
func weld_repair(v, hours: float, what := "Сварочный ремонт рамы/кузова") -> void:
	# машина своим ходом выходит на площадку полевого ремонта в карьере (если может двигаться)
	var moved := false
	if v is WheeledVehicle and (v.fault == null or not v.fault.get("immobile", false)):
		var keep = v.fault; v.fault = null
		v.service_label = "Сварочный ремонт в карьере (ПСП, АДД)"
		v.service_node = G.world.roads.nearest_node(SPOT_W); v.service_spot = SPOT_W; v.service = true
		while not v.get("at_service"): await get_tree().create_timer(5.0, false).timeout
		if keep != null: v.fault = keep
		moved = true
	var site_v: Vector3 = v.global_position
	var f: Vector3 = v.global_transform.basis.z; var s := Vector3(-f.z, 0, f.x)
	var permit: Dictionary = G.docs.create("hot_work_permit", {"unit": v.number, "responsible": _resp(G.staff.on_duty("Механик 2-й категории")),
		"fields": {"Место": "дно карьера, гор. −96, площадка полевого ремонта", "Вид работ": what, "Срок": "%.0f ч" % hours,
			"Меры безопасности": "очистка места от горючих материалов, огнетушители ОП-10 ×2, кошма, ограждение зоны, 2 наблюдающих, связь с диспетчером",
			"Оборудование": "ПСП-1, АДД-4004 «Искра» ×2, кислородный и пропановый баллоны в клети"}})
	G.docs.sign(permit, G.staff.on_duty("Механик 2-й категории"), "Выдал"); G.docs.sign(permit, G.staff.by_position("Инженер по охране труда и промбезопасности", "day"), "Согласовал")
	var jl: Dictionary = G.docs.create("psp_log", {"unit": v.number, "links": [permit.no], "columns": ["Время", "Событие"]})
	# доставка оборудования параллельно: ПСП — погрузчик, АДД-1 — УАЗ «Фермер», АДД-2 — ПРМ
	deliver(psp, "ZL50G-1", site_v + s * 14.0 - f * 2.0, atan2(f.x, f.z))
	deliver(adds[0], "УАЗ-1", site_v - s * 8.0 + f * 3.0, atan2(f.x, f.z))
	var tow2 := "УАЗ-2" if busy.get("ПРМ", false) else "ПРМ"   # ПРМ занята на полевом ТО — АДД-2 везёт УАЗ «Фермер»
	deliver(adds[1], tow2, site_v - s * 8.0 - f * 4.0, atan2(f.x, f.z))
	await _wait_all([psp, adds[0], adds[1]])
	# сварщики (2 чел.) — выходят из ПСП
	var crew: String = G.shift_info().crew if G.shift_info().crew != "" else "А"
	var ws := []
	for p in G.staff.people:
		if p.position.begins_with("Электрогазосварщик") and p.crew == crew and ws.size() < 2:
			var w := Warehouse.Worker.new(p, Color(0.2, 0.2, 0.22), Color(0.95, 0.95, 0.95)); add_child(w); w.position = psp.door_pos(); ws.append(w); G.world.workers.append(w)
	for a in adds: a.set_running(true)
	var left := hours * 3600.0; var since_break := 0.0
	G.docs.add_row(jl, [G.format_time(), "Начало огневых работ по наряду-допуску " + permit.no])
	G.add_log("РМУ", "№%s: начаты огневые работы — %s (наряд-допуск %s)" % [v.number, what.to_lower(), permit.no], "info")
	while left > 0.0:
		var h: float = G.hour_f()
		var cold: bool = G.world.env_ctrl and G.world.env_ctrl.temp < -10.0
		var lunch: bool = (h >= 12.0 and h < 13.0) or (h >= 0.0 and h < 1.0)
		if lunch or since_break >= (2400.0 if cold else 3600.0):
			var dur := 3600.0 if lunch else 900.0
			var why := "обед" if lunch else ("обогрев, чай" if cold else "перерыв, чай")
			for a in adds: a.set_running(false)
			for w in ws: await w.walk_to(psp.door_pos())
			for w in ws: w.visible = false; w.hidden_in_vehicle = true
			psp.set_occupied(ws.size())
			G.docs.add_row(jl, [G.format_time(), "Сварщики в ПСП: " + why])
			await get_tree().create_timer(dur, false).timeout
			psp.set_occupied(0)
			for w in ws: w.visible = true; w.hidden_in_vehicle = false
			G.docs.add_row(jl, [G.format_time(), "Возобновление работ"])
			for a in adds: a.set_running(true)
			since_break = 0.0
			continue
		# рабочий отрезок: сварщики подходят к борту машины (по обе стороны), встают лицом к шву и варят — дуга, искры, дымок
		var seg := minf(left, 600.0); var job := {"on": true}
		# места у борта между передним и задним колёсами (рама, бак, низ кузова) — по обе стороны машины, в её осях
		var half: float = (v.dims.x * 0.5 if v.get("dims") != null else 2.8) - 0.2
		for i in ws.size():
			var lz: float = 0.45 if i == 0 else -0.1
			_weld_at(ws[i], v.global_transform * Vector3(half if i == 0 else -half, 0, lz), v.global_transform * Vector3(0, 0, lz), job)
		await get_tree().create_timer(seg, false).timeout
		job.on = false
		for w in ws: w.welding = false; w.working = false
		for a in adds: a.burn(seg / 3600.0)
		left -= seg; since_break += seg
	for a in adds: a.set_running(false)
	G.docs.add_row(jl, [G.format_time(), "Огневые работы завершены, место осмотрено через 30 мин — без признаков тления"])
	var act: Dictionary = G.docs.create("weld_act", {"unit": v.number, "links": [permit.no, jl.no], "fields": {"Работы": what, "Продолжительность": "%.1f ч" % hours,
		"Исполнители": ", ".join(ws.map(func(w): return G.staff.short(w.person))), "Оборудование": "ПСП-1, АДД-1, АДД-2", "Расход топлива АДД": "%.0f л (расчётно)" % (6.0 * hours * 2.0)}})
	for w in ws: G.docs.sign(act, w.person, "Электрогазосварщик")
	G.docs.sign(act, G.staff.on_duty("Механик 2-й категории"), "Принял")
	G.add_log("РМУ", "№%s: сварочный ремонт в карьере завершён — %s (%s)" % [v.number, what.to_lower(), act.no], "good")
	for w in ws: G.world.workers.erase(w); w.queue_free()
	retrieve(psp, "ZL50G-1"); retrieve(adds[0], "УАЗ-1"); retrieve(adds[1], tow2)
	if moved: v.service = false; v.service_label = ""

## Сварщик подходит к месту у борта, поворачивается к шву и начинает варить (пока смена отрезка не закончилась)
func _weld_at(w, p: Vector3, look: Vector3, job: Dictionary) -> void:
	await w.walk_to(Vector3(p.x, G.world.terrain.height_at(p.x, p.z), p.z))
	if not job.on or not is_instance_valid(w): return
	await w.turn_to(atan2(look.x - w.position.x, look.z - w.position.z))
	if not job.on or not is_instance_valid(w): return
	w.working = true; w.welding = true
	G.world.ev_shot("weld", w.global_position, w.rotation.y)                       # отладка: кадр сварки

func _wait_all(list: Array) -> void:
	while not list.all(func(t): return t.get_meta("at_site", false)): await get_tree().create_timer(5.0, false).timeout

func _resp(p: Dictionary) -> Dictionary:
	return {} if p.is_empty() else {"name": p.name, "position": p.position}
