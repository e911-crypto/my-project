class_name TransportService
extends Node
## Пп. 83–85: развоз смены автобусами и служебный транспорт.
## • В-1 КАМАЗ-вахта: городок → линия готовности карьерных самосвалов (водители, машинисты) → городок.
## • В-2 ПАЗ (белый): городок → АБК/диспетчерская → РМУ (ИТР, ремонтники) → городок.
## Рейсы перед каждой сменой (07:15 и 19:15). Путевой лист с печатью ГРТ на каждый рейс.
## • УАЗ «Патриот» (С-3, закреплён за горным мастером): объезд карьера 2 раза в смену (забои, отвал) с остановками.

const STOP_CAMP := Vector3(248, 0, 147)
var trips: Array = []

func _ready() -> void:
	G.hour_passed.connect(_on_hour)

func _on_hour(d: Dictionary) -> void:
	if d.hour == 7 or d.hour == 19:
		_bus_round.call_deferred("В-1", [["PARK", Vector3(46, 0, 70), "Линия готовности (водители самосвалов)"]], 30)
		_bus_round.call_deferred("В-2", [["DISP", Vector3(200, 0, 150), "АБК, диспетчерская"], ["RMB_YARD", Vector3(150, 0, 64), "РМУ, склад"]], 18)
	if d.hour in [10, 15, 23, 3]: _inspection.call_deferred()
	if d.hour in [12, 0]:                          # обед: водители и машинисты — в столовую и обратно
		_bus_round.call_deferred("В-1", [["PARK", Vector3(46, 0, 70), "Линия готовности"], ["DISP", Vector3(206, 0, 150), "Столовая"], ["PARK", Vector3(46, 0, 70), "Линия готовности"]], 14)
		_bus_round.call_deferred("В-2", [["RMB_YARD", Vector3(150, 0, 64), "РМУ, склад"], ["DISP", Vector3(198, 0, 150), "Столовая"], ["RMB_YARD", Vector3(150, 0, 64), "РМУ, склад"]], 10)

func _fs() -> FieldService: return G.world.field

func _bus_round(no: String, stops: Array, pax0: int) -> void:
	var fs := _fs(); var bus: AuxVehicle = fs._aux(no)
	if bus == null or fs.busy.get(no, false) or bus.fault != null: return
	fs.busy[no] = true
	var drv := G.staff.on_duty("Водитель вахтового автобуса")
	var rows := []
	var t0 := G.format_time()
	bus.status_text = "Рейс: подача к остановке городка"
	await bus.drive_to("CAMP", [STOP_CAMP], 9.0)
	bus.status_text = "Посадка заступающей смены (городок)"
	await get_tree().create_timer(300.0, false).timeout
	var pax := pax0 + randi() % 6
	rows.append([G.format_time(), "Остановка «Вахтовый городок»", "посадка %d" % pax, ""])
	for st in stops:
		bus.status_text = "Рейс: следует — %s (%d пасс.)" % [st[2], pax]
		await bus.drive_to(st[0], [st[1]], 9.0)
		bus.status_text = "Высадка/посадка — %s" % st[2]
		await get_tree().create_timer(240.0, false).timeout
		var back := pax0 + randi() % 6
		rows.append([G.format_time(), st[2], "высадка %d" % pax, "посадка %d (сдавшая смена)" % back])
		pax = back
	bus.status_text = "Рейс: возврат в городок (%d пасс.)" % pax
	await bus.drive_to("CAMP", [STOP_CAMP], 9.0)
	await get_tree().create_timer(180.0, false).timeout
	rows.append([G.format_time(), "Остановка «Вахтовый городок»", "высадка %d" % pax, ""])
	await fs._home(bus)
	var d: Dictionary = G.docs.create("bus_waybill", {"unit": no, "responsible": {"name": drv.get("name", "—"), "position": "Водитель вахтового автобуса"},
		"fields": {"Автобус": bus.model_name, "Маршрут": "городок → " + " → ".join(stops.map(func(s): return s[2])) + " → городок", "Выезд": t0, "Возврат": G.format_time(),
			"Предрейсовый медосмотр": "пройден, допущен", "Техническое состояние": "исправен, выпуск разрешён"},
		"columns": ["Время", "Остановка", "Высадка", "Посадка"], "rows": rows})
	if not drv.is_empty(): G.docs.sign(d, drv, "Водитель")
	G.docs.sign(d, G.staff.on_duty("Механик 2-й категории"), "Выпуск на линию")
	trips.append({"bus": no, "doc": d.no, "t": t0})
	fs.busy[no] = false

## Объезд карьера горным мастером на УАЗ «Патриот» (С-3): забой №2 → забой №1 → отвал → площадка
func _inspection() -> void:
	var fs := _fs(); var car: AuxVehicle = fs._aux("С-3")
	while fs.busy.get("С-3", false): await get_tree().create_timer(30.0, false).timeout
	if car == null: return
	fs.busy["С-3"] = true
	var who := G.staff.on_duty("Горный мастер")
	var route := [["B36_E", "Забой №2 (гор. −36)"], ["EX1_Q", "Забой №1 (гор. −96)"], ["DUMP_IN", "Отвал вскрыши"]]
	var notes := []
	for r in route:
		car.status_text = "Объезд горного мастера: %s" % r[1]
		var np: Vector3 = G.world.roads.nodes[r[0]].pos
		await car.drive_to(r[0], [np + Vector3(14, 0, 8)], 8.0)
		car.status_text = "Горный мастер на участке: %s" % r[1]
		await get_tree().create_timer(420.0, false).timeout
		notes.append("%s — %s: осмотр, замечаний нет" % [G.format_time(), r[1]])
	await fs._home(car)
	G.add_log("Горный мастер", "%s: объезд карьера завершён (%s)" % [G.staff.short(who) if not who.is_empty() else "—", "; ".join(notes)], "info")
	fs.busy["С-3"] = false

func render() -> String:
	var t := "\n[b][color=#f4b400]Вахтовый транспорт[/color][/b]\n"
	for no in ["В-1", "В-2", "С-2", "С-3"]:
		var v: AuxVehicle = _fs()._aux(no)
		if v: t += "%s %s: %s\n" % [no, v.model_name, v.status_text]
	for tr in trips.slice(maxi(0, trips.size() - 6)): t += "Рейс %s (%s): [url=doc:%s]%s[/url]\n" % [tr.bus, tr.t, tr.doc, tr.doc]
	return t
