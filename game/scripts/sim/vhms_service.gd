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
		if G.world.args.has("vhmslog"): print("VHMS %s начало №%s (%s), всего %d" % [G.format_time(), v.number, v.kind, units.size()])
		await _visit(v, car)
		if G.world.args.has("vhmslog"): print("VHMS %s готово №%s" % [G.format_time(), v.number])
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
		else:
			# в карьер — по дорогам, уступая горной технике; страховка: если за 20 мин не доехал (застрял в уступаниях),
			# встаёт у машины — объезд и отчёт не срываются
			car.drive_to(G.world.roads.nearest_node(stop), [stop], 9.0)
			var t0 := G.total_minutes()
			await get_tree().create_timer(2.0, false).timeout
			while car.moving and G.total_minutes() - t0 < 20.0: await get_tree().create_timer(5.0, false).timeout
			if car.moving or Vector2(car.global_position.x - stop.x, car.global_position.z - stop.z).length() > 12.0:
				if G.world.args.has("vhmslog"): print("  %s УАЗ не доехал за 20 мин — встал у №%s" % [G.format_time(), v.number])
				car.moving = false; car.v_cur = 0.0; car.place(stop, car.rotation.y); car.arrived.emit()
		car.status_text = "Съём VHMS: стоит у №%s" % v.number
		if G.world.args.has("vhmslog"): print("  %s УАЗ у №%s, до машины %.0f м" % [G.format_time(), v.number, car.global_position.distance_to(p)])
		G.world.ev_shot("vhms_car", (car.global_position + p) * 0.5, b.get_euler().y + 0.5, Vector3(12.0, 5.0, 22.0), 2.5)   # отладка: УАЗ у машины
		worker.position = car.global_position + car.global_transform.basis.x * 1.4
	else: worker.position = stop
	worker.visible = true
	if v.kind == "excavator": v.set("vhms_hold", true)
	# подход к лестнице и подъём в кабину: самосвал — по лестнице на бампере, площадке и проходу к двери, посадка с ноутбуком
	var haul_board: bool = v.kind == "haul" and v.has_method("board")
	var ladder_low: Vector3 = p + b.x * -2.2 + b.z * 4.9 if v.kind == "haul" else p + b.x * -2.6 + b.z * 1.0
	var cab_h := 4.3 if v.kind == "haul" else 4.0
	if G.world.args.has("vhmslog"): print("  %s пешком к лестнице №%s" % [G.format_time(), v.number])
	if v.kind == "haul" and v.get("dims") != null:   # та же лестница, что у водителя при пересменке: вертикальная, на переднем бампере
		ladder_low = p + b.x.normalized() * HaulTruck.LADDER.x + b.z.normalized() * HaulTruck.LADDER.z
		cab_h = maxf(1.2, v.dims.y * 0.6)
	if haul_board:
		await v.board(worker, true)
	else:
		await worker.walk_to(Vector3(ladder_low.x, G.world.terrain.height_at(ladder_low.x, ladder_low.z), ladder_low.z))
		await worker.turn_to(atan2(p.x - worker.position.x, p.z - worker.position.z))   # лицом к машине, руки на поручнях
		G.world.ev_shot("vhms", worker.global_position, worker.rotation.y, Vector3(3.0, 2.0, 6.0), 2.2)                 # отладка: кадр подъёма
		await worker.climb(cab_h, 9.0)                                                    # подъём по лестнице с перехватом поручней
		worker.visible = false
	# выгрузка данных: прогресс над машиной
	var mb := snappedf(randf_range(6.0, 18.0) + v.engine_hours * 0.002, 0.1)
	var sec := 240.0 + mb * 25.0
	label.visible = true
	if G.world.args.has("vhmslog"): print("  %s в кабине №%s, выгрузка" % [G.format_time(), v.number])
	var t := 0.0
	while t < sec:
		label.global_position = p + Vector3(0, 8.0, 0)
		label.text = "VHMS №%s: выгрузка данных %d%%\n%.1f из %.1f МБ" % [v.number, int(t / sec * 100.0), mb * t / sec, mb]
		if haul_board: v.laptop_progress(t / sec, mb * t / sec, mb)
		await get_tree().create_timer(5.0, false).timeout
		t += 5.0
		if t >= sec * 0.4 and t < sec * 0.4 + 5.0: G.world.ev_shot("vhms_dl", p, b.get_euler().y + 0.7, Vector3(13.0, 6.0, 20.0), 5.0)   # отладка: общий план выгрузки
		if haul_board and t >= sec * 0.55 and t < sec * 0.55 + 5.0:                    # отладка: инженер с ноутбуком — изнутри кабины и через окно
			var vx: Transform3D = (v.get_node("Visual") as Node3D).global_transform
			G.world.ev_shot_at("vhms_seat", vx * Vector3(2.42, 4.3, 4.05), vx * Vector3(1.52, 3.86, 3.4))
		if haul_board and t >= sec * 0.7 and t < sec * 0.7 + 5.0:
			var vx2: Transform3D = (v.get_node("Visual") as Node3D).global_transform
			G.world.ev_shot_at("vhms_window", vx2 * Vector3(0.55, 4.35, 3.3), vx2 * Vector3(1.55, 3.92, 3.45))   # с палубы справа от кабины, через правое боковое стекло
	label.visible = false
	if haul_board:
		await v.alight(worker)                                                         # выход из кабины, по проходу к лестнице, спуск лицом к ней
	else:
		worker.visible = true
		await worker.climb(-cab_h, 9.0)                                               # спуск лицом к машине
	rows.append(_row(v, mb, sec))
	var an := _analysis(v)
	if not an.is_empty(): rows[-1][7] = "%s · анализ %s" % [rows[-1][7], an.no]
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

## Анализ данных VHMS по машине — по образцу отчёта VHMS / KOMTRAX Plus: тренды (шаг 20 моточасов), история кодов,
## сводка загрузки (PLM), заключение. Значения расчётные (игровые) и связаны с развитием неисправностей в игре.
const TREND := [   # [ключ, параметр, ед., базовое значение, рост за 1000 мч, предел, «верхний» предел (true) или нижний]
	["blowby", "Давление картерных газов (Blow-by)", "кПа", 1.1, 0.06, 2.9, true],
	["exh_l", "Температура выхлопных газов, левый ряд", "°C", 555.0, 1.5, 700.0, true],
	["exh_r", "Температура выхлопных газов, правый ряд", "°C", 560.0, 1.5, 700.0, true],
	["oil_p", "Давление масла ДВС при номинальных оборотах", "кПа", 420.0, -3.0, 250.0, false],
	["cool_t", "Температура охлаждающей жидкости (макс.)", "°C", 88.0, 0.2, 102.0, true],
	["boost", "Давление наддува", "кПа", 185.0, -0.8, 150.0, false],
	["tc_t", "Температура масла гидротрансформатора (макс.)", "°C", 96.0, 0.3, 120.0, true],
	["brk_t", "Температура масла задних тормозов (макс.)", "°C", 92.0, 0.2, 120.0, true],
	["volt", "Напряжение бортовой сети", "В", 27.8, 0.0, 25.5, false],
]
const EFFECT := {   # неисправность → какие тренды сдвигает (на полную стадию развития)
	"hd_turbo": {"boost": -55.0, "exh_l": 70.0, "exh_r": 75.0, "blowby": 0.6},
	"hd_water_pump": {"cool_t": 13.0}, "hd_fan_belt": {"cool_t": 9.0},
	"hd_tc_pump": {"tc_t": 22.0}, "hd_final_drive": {"brk_t": 18.0}, "hd_alt": {"volt": -2.6},
}
const CODES := {   # коды неисправностей в стиле классификатора Komatsu (часть — условно)
	"hd_turbo": ["CA1633", "Давление наддува ниже нормы (условно)"], "hd_water_pump": ["B@BCNS", "Перегрев охлаждающей жидкости"],
	"hd_fan_belt": ["B@BCNS", "Перегрев охлаждающей жидкости"], "hd_tc_pump": ["B@CENS", "Перегрев масла гидротрансформатора"],
	"hd_alt": ["AB00KE", "Низкое напряжение зарядки"], "hd_final_drive": ["B@C7NS", "Перегрев масла тормозов (условно)"],
	"hd_steer_pump": ["DHU2KX", "Давление в системе рулевого управления вне диапазона (условно)"], "hd_starter": ["D5ZHKZ", "Цепь стартера (условно)"],
	"hd_front_susp": ["DGR4KX", "Датчик давления подвески вне диапазона (условно)"],
}
func _trend_val(v, row: Array, h: float, sev: Dictionary) -> float:
	var r := RandomNumberGenerator.new(); r.seed = hash(str(v.number) + str(row[0]) + str(int(h / 20.0)))
	var x: float = float(row[3]) + float(row[4]) * h / 1000.0
	for fid in sev:
		x += float(EFFECT.get(fid, {}).get(row[0], 0.0)) * float(sev[fid])
	return x * (1.0 + r.randf_range(-0.012, 0.012))

func _analysis(v) -> Dictionary:
	if v.kind != "haul": return {}
	var fs = G.world.get("faults")
	var st: Dictionary = fs._state(v) if fs else {"w": {}}
	var sev := {}; var sev_old := {}
	for fid in st.w:
		var w: Dictionary = st.w[fid]
		var s: float = clampf(float(w.p), 0.0, 1.0) * (1.0 if int(w.stage) >= 0 else 0.35)
		sev[fid] = s; sev_old[fid] = s * 0.55
	var h: float = v.engine_hours
	var trows: Array = []; var warn: Array = []
	for row in TREND:
		var now := _trend_val(v, row, h, sev); var old := _trend_val(v, row, maxf(0.0, h - 200.0), sev_old)
		var d := (now - old) / maxf(0.01, absf(old))
		var arrow := "↑" if d > 0.03 else ("↓" if d < -0.03 else "→")
		var lim: float = row[5]; var up: bool = row[6]
		var base: float = row[3]
		var margin := (lim - now) / maxf(0.01, lim - base) if up else (now - lim) / maxf(0.01, base - lim)   # доля запаса от нормы до предела
		var mark := "норма" if margin > 0.3 else ("ПРЕДЕЛ" if margin <= 0.0 else "внимание")
		if mark != "норма": warn.append("%s: %s %s (%s %s)" % [row[1], _f(now), row[2], "предел" if mark == "ПРЕДЕЛ" else "близко к пределу", _f(lim)])
		trows.append([row[1], row[2], _f(now), _f(old), arrow, ("≤ " if up else "≥ ") + _f(lim), mark])
	var dl := absf(_trend_val(v, TREND[1], h, sev) - _trend_val(v, TREND[2], h, sev))
	if dl > 20.0: warn.append("разница температур выхлопа по рядам %.0f °C — проверить датчики и форсунки" % dl)
	# история кодов: зафиксированные стадии неисправностей
	var hist: Array = []
	for fid in st.w:
		for hh in st.w[fid].hist:
			var c: Array = CODES.get(fid, ["—", fs.db[fid].name if fs else fid])
			hist.append("%s — %s · %s · уровень: %s" % [c[0], c[1], str(hh.get("t", "")), str(hh.get("level", ""))])
	var r := RandomNumberGenerator.new(); r.seed = hash(str(v.number) + "plm")
	# PLM хранит последние циклы: за период 200 мч — ≈ 2,2–2,6 рейса в моточас (до начала игры) + фактические рейсы в игре
	var trips: int = (int(v.get("trips_done")) if v.get("trips_done") != null else 0) + int(minf(200.0, h) * r.randf_range(2.2, 2.6))
	var avg: float = float(v.capacity) * r.randf_range(0.92, 1.0)
	var o110 := int(round(trips * r.randf_range(0.02, 0.06))); var o120 := int(round(trips * r.randf_range(0.0, 0.01)))
	var concl := "Тренды в пределах нормы, коды неисправностей не зафиксированы. Эксплуатация без ограничений, следующий съём — через вахту." if warn.is_empty() and hist.is_empty() else \
		"Рекомендации: " + "; ".join(warn + (["разобрать коды по истории неисправностей и включить работы в план ТО"] if not hist.is_empty() else [])) + "."
	var txt := "[b]История кодов неисправностей (за период)[/b]\n" + ("\n".join(hist) if not hist.is_empty() else "кодов нет") + \
		"\n\n[b]Сводка загрузки (PLM)[/b]\nрейсов: %d · средняя загрузка: %s т (%d %% номинала) · перегруз 110–120 %%: %d · свыше 120 %%: %d · вывезено: %d т" % [trips, _f(avg), int(avg / float(v.capacity) * 100.0), o110, o120, int(trips * avg)] + \
		"\n\n[b]Заключение[/b]\n" + concl + "\n\n[i]Значения расчётные (игровые); пределы — ориентировочные, подлежат уточнению по документации Komatsu для SAA12V140E-3.[/i]"
	var eng := _engineer()
	var d: Dictionary = G.docs.create("vhms_analysis", {"unit": v.number, "responsible": {"name": eng.get("name", ""), "position": eng.get("position", "")},
		"fields": {"Машина": "%s №%s" % [v.model_name, v.number], "Двигатель": "Komatsu SAA12V140E-3, 895 кВт", "Наработка (SMR)": "%.0f мч" % h,
			"Период данных": "%.0f–%.0f мч (шаг тренда 20 мч)" % [maxf(0.0, h - 200.0), h], "Пробег за период": "%.0f км" % (float(v.odometer) / 1000.0),
			"Оценка состояния": "норма" if warn.is_empty() else ("требует внимания" if not warn.any(func(s): return s.find("предел ") >= 0) else "отклонение — ограничить эксплуатацию до проверки")},
		"columns": ["Параметр", "Ед.", "Сейчас", "200 мч назад", "Тренд", "Предел", "Оценка"], "rows": trows, "text": txt})
	G.docs.sign(d, eng, "Анализ выполнил")
	return d

func _f(x: float) -> String: return (("%.1f" % x) if absf(x) < 50.0 else ("%.0f" % x)).replace(".", ",")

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
