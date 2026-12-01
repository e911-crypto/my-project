class_name ComponentSystem
extends Node
## П.93 — капитальный ремонт и замена крупных агрегатов, оборотный фонд, сторонний ремонт.
## Ресурсы, массы и цены — расчётные (игровые) значения, подлежат уточнению по данным изготовителя и дилера.

## [наименование, ресурс мч, масса кг, кол-во, цена нового ₸ (условно)]
const SPEC := {
	"haul": [["Двигатель SAA12V140E-3", 20000, 3400, 1, 95000000], ["Гидромеханическая передача TORQFLOW", 15000, 2200, 1, 42000000],
		["Гидротрансформатор", 15000, 650, 1, 14000000], ["Дифференциал", 20000, 1100, 1, 18000000], ["Конечная передача (бортовой редуктор)", 15000, 1500, 2, 21000000],
		["Цилиндр подвески", 12000, 420, 4, 4200000], ["Цилиндр подъёма кузова", 15000, 600, 2, 5600000], ["Турбокомпрессор", 10000, 50, 2, 2300000],
		["Стартер", 8000, 40, 1, 900000], ["Генератор", 8000, 60, 1, 1100000], ["Радиатор системы охлаждения", 12000, 700, 1, 6500000]],
	"excavator": [["Двигатель SAA6D170E-5", 20000, 2900, 1, 82000000], ["Главный гидронасос", 12000, 450, 2, 16000000], ["Редуктор поворота", 15000, 900, 2, 12000000],
		["Опорно-поворотное устройство", 30000, 3800, 1, 38000000], ["Бортовой редуктор хода", 15000, 1300, 2, 17000000], ["Гидроцилиндр стрелы", 12000, 1600, 2, 9000000]],
	"dozer": [["Двигатель", 18000, 1800, 1, 30000000], ["Коробка передач", 14000, 900, 1, 15000000], ["Бортовой редуктор", 14000, 800, 2, 9000000]],
	"loader": [["Двигатель", 16000, 900, 1, 9000000], ["Коробка передач", 12000, 600, 1, 5000000], ["Мост", 15000, 700, 2, 4000000]],
	"grader": [["Двигатель", 16000, 800, 1, 8000000], ["Коробка передач", 12000, 500, 1, 4500000]],
}
var units := {}         # номер машины → [агрегаты]
var pool: Array = []    # оборотный фонд: [{name, model, serial, life_k, status, hist}]
var outside: Array = [] # в стороннем ремонте
var _sn := 1000
var quick := 1.0        # ускорение сроков (отладка)

func setup() -> void:
	G.hour_passed.connect(_on_hour)
	for v in G.world.vehicles:
		if not is_instance_valid(v) or not SPEC.has(v.kind): continue
		var list := []
		for s in SPEC[v.kind]:
			for i in int(s[3]):
				_sn += 1
				list.append({"name": s[0] + ((" №%d" % (i + 1)) if int(s[3]) > 1 else ""), "base": s[0], "res": float(s[1]), "mass": int(s[2]), "price": float(s[4]),
					"serial": "%s-%05d" % [v.number, _sn], "inst_h": 0.0, "h": randf_range(0.0, 0.25) * float(s[1]), "stage": "Эксплуатация", "hist": []})
		units[v.number] = {"v": v, "list": list, "last_h": v.engine_hours}
	# начальный оборотный фонд
	pool.append({"name": "Двигатель SAA12V140E-3", "model": "haul", "serial": "ОФ-00001", "life_k": 1.0, "status": "Исправен (новый)", "hist": ["поступил новым"]})
	pool.append({"name": "Конечная передача (бортовой редуктор)", "model": "haul", "serial": "ОФ-00002", "life_k": 0.8, "status": "Восстановлен", "hist": ["восстановлен в сервисном центре"]})

func _on_hour(_d: Dictionary) -> void:
	var cold: bool = G.world.env_ctrl and G.world.env_ctrl.temp < -15.0
	for n in units:
		var u: Dictionary = units[n]; var v = u.v
		if not is_instance_valid(v): continue
		var dh: float = maxf(0.0, v.engine_hours - u.last_h); u.last_h = v.engine_hours
		var k := 1.0 + (0.15 if cold else 0.0) + (0.1 if v.get("load_t") != null and v.load_t > v.get("capacity") * 1.05 else 0.0)
		for c in u.list:
			c.h += dh * k
			var r: float = c.h / c.res
			if r >= 0.85 and c.stage == "Эксплуатация": _plan(v, c)
			elif r >= 1.0 and c.stage in ["Запланирована замена", "Агрегат зарезервирован"] and v.get("fault") == null: _replace(v, c)

func _plan(v, c: Dictionary) -> void:
	c.stage = "Запланирована замена"
	var free := pool.filter(func(p): return p.name == c.base and p.status.begins_with("Исправен") or (p.name == c.base and p.status == "Восстановлен"))
	var d: Dictionary = G.docs.create("overhaul_plan", {"unit": v.number, "fields": {"Агрегат": c.name, "Серийный №": c.serial, "Наработка": "%.0f из %.0f мч (%d %%)" % [c.h, c.res, int(c.h / c.res * 100.0)],
		"Диагностика": "износ по трендам и пробам масла — замена в плановом порядке", "Обеспечение": ("резерв из оборотного фонда: " + free[0].serial) if not free.is_empty() else "закупка нового агрегата (заказ дилеру)",
		"Масса / ГПМ": "%d кг / автокран (КМУ) г/п не менее %d т" % [c.mass, maxi(3, int(ceil(c.mass / 1000.0 * 1.6)))]}})
	G.docs.sign(d, G.staff.on_duty("Старший механик"), "Составил"); G.docs.sign(d, G.staff.by_position("Главный механик", "day"), "Утвердил")
	c.hist.append("%s: план замены %s" % [G.format_time(), d.no])
	if not free.is_empty(): free[0].status = "Зарезервирован под №%s" % v.number; c["reserved"] = free[0]; c.stage = "Агрегат зарезервирован"
	else:
		G.add_money("parts", -c.price, "Закупка агрегата: %s для №%s" % [c.base, v.number])
		_deliver_new(v, c)
	G.add_log("Главный механик", "№%s: запланирована замена агрегата «%s» (%s)" % [v.number, c.name, d.no], "warn")

## Ожидание до игровой минуты m. Сроки этапов хранятся в данных агрегата — после загрузки сохранения процесс продолжается
func _until(m: float) -> void:
	var left := (m - G.minutes) * 60.0
	if left > 0.0: await get_tree().create_timer(left, false).timeout

func _deliver_new(v, c: Dictionary) -> void:
	if not c.has("deliver_due"): c["deliver_due"] = G.minutes + 7.0 * 1440.0 / quick   # поставка ~7 суток
	await _until(float(c.deliver_due))
	c.erase("deliver_due")
	var a := {"name": c.base, "model": v.kind, "serial": "НОВ-%05d" % (_sn + randi() % 9000), "life_k": 1.0, "status": "Зарезервирован под №%s" % v.number, "hist": ["поставлен новым"]}
	pool.append(a); c["reserved"] = a; c.stage = "Агрегат зарезервирован"

## Плановая остановка и замена агрегата
func _replace(v, c: Dictionary) -> void:
	if not c.has("reserved"): return
	c.stage = "Замена агрегата"
	var hours := clampf(c.mass / 120.0, 4.0, 36.0)   # трудоёмкость по массе, ч (расчётно)
	v.fault = {"name": "Капремонт: замена — %s" % c.name, "engine_off": true}
	if c.has("replace_due"): await _resume_replace(v, c, hours); return    # замена была начата до сохранения
	var dv: Dictionary = G.docs.create("defect_list", {"unit": v.number, "fields": {"Агрегат": c.name, "Серийный №": c.serial, "Наработка": "%.0f мч" % c.h, "Заключение": "выработка ресурса, замена агрегата в сборе"}})
	G.docs.sign(dv, G.staff.on_duty("Механик 2-й категории"), "Механик")
	c["dv"] = dv.no; c["replace_due"] = G.minutes + hours * 60.0 / quick
	await _resume_replace(v, c, hours)

func _resume_replace(v, c: Dictionary, hours: float) -> void:
	await _until(float(c.replace_due))
	c.erase("replace_due")
	var dv := {"no": str(c.get("dv", ""))}
	var new_a: Dictionary = c.reserved
	var old := {"name": c.base, "model": v.kind, "serial": c.serial, "life_k": 0.0, "status": "Ожидает отправки в ремонт", "hist": c.hist.duplicate() + ["снят с №%s при %.0f мч" % [v.number, c.h]], "mass": c.mass, "price": c.price}
	pool.erase(new_a); pool.append(old)
	var act: Dictionary = G.docs.create("component_swap_act", {"unit": v.number, "links": [dv.no], "fields": {"Снят": "%s, сер. № %s, наработка %.0f мч" % [c.name, c.serial, c.h],
		"Установлен": "%s, сер. № %s (%s)" % [c.base, new_a.serial, "новый" if new_a.life_k >= 1.0 else "восстановленный, ресурс %d %%" % int(new_a.life_k * 100.0)],
		"Трудоёмкость": "%.0f ч, автокран г/п %d т" % [hours, maxi(3, int(ceil(c.mass / 1000.0 * 1.6)))], "Испытание": "обкатка 2 ч, параметры в норме, течей нет"}})
	G.docs.sign(act, G.staff.on_duty("Механик 2-й категории"), "Исполнитель"); G.docs.sign(act, G.staff.on_duty("Старший механик"), "Принял")
	G.add_money("parts", -c.price * 0.04, "Работы по замене агрегата №%s" % v.number)
	c.serial = new_a.serial; c.h = c.res * (1.0 - new_a.life_k); c.inst_h = v.engine_hours; c.stage = "Эксплуатация"; c.erase("reserved")
	c.hist.append("%s: замена агрегата, %s" % [G.format_time(), act.no])
	v.fault = null
	G.add_log("РМУ", "№%s: агрегат «%s» заменён (%s)" % [v.number, c.name, act.no], "good")
	_send_out(old, v.number)

## Отправка снятого агрегата в сторонний ремонт: транспорт, акт передачи, этапы ремонта, возврат
const OUT_STAGES := [["Принят исполнителем", 2.0], ["Дефектовка", 3.0], ["Ремонт", 10.0], ["Испытания", 2.0], ["Отгружен", 2.0]]
func _send_out(a: Dictionary, from_unit: String) -> void:
	if not a.has("out_stage"): a["out_stage"] = -1; a["out_from"] = from_unit; a["out_due"] = G.minutes + 12.0 * 60.0 / quick
	if int(a.out_stage) < 0:
		await _until(float(a.out_due))
		_out_act(a, from_unit)
		a.out_stage = 0; a.out_due = G.minutes + 1440.0 * float(OUT_STAGES[0][1]) / quick
	while int(a.out_stage) < OUT_STAGES.size():
		await _until(float(a.out_due))
		a.status = "Сторонний ремонт: " + str(OUT_STAGES[int(a.out_stage)][0])
		a.out_stage = int(a.out_stage) + 1
		if int(a.out_stage) < OUT_STAGES.size(): a.out_due = G.minutes + 1440.0 * float(OUT_STAGES[int(a.out_stage)][1]) / quick
	_out_accept(a)

func _out_act(a: Dictionary, from_unit: String) -> void:
	var tr := "бортовой автомобиль" if a.mass < 800 else ("автомобиль с КМУ" if a.mass < 2500 else "трал")
	var work := {"Двигатель": "разборка, дефектовка, расточка/шлифовка по результатам, замена поршневой группы и вкладышей по дефектовке, сборка, обкатка на стенде",
		"Гидромеханическая": "разборка, дефектовка фрикционов и шестерён, замена изношенных деталей по дефектовке, стендовые испытания",
		"Конечная": "разборка, дефектовка зубчатых колёс и подшипников, замена по дефектовке, сборка, обкатка", "Цилиндр": "разборка, дефектовка штока и гильзы, замена уплотнений, испытание давлением"}
	var w := "разборка, дефектовка, ремонт по результатам дефектовки, испытания"
	for key in work: if str(a.name).begins_with(key): w = work[key]
	var act: Dictionary = G.docs.create("component_out_act", {"unit": from_unit, "fields": {"Агрегат": a.name, "Серийный №": a.serial, "Модель техники": "Komatsu HD785-7" if a.model == "haul" else a.model,
		"Причина демонтажа": "выработка ресурса", "Организация-исполнитель": "сервисный центр (подрядчик, условно)", "Транспорт": tr, "Комплектность": "агрегат в сборе, без навесного оборудования",
		"Перечень работ (ТЗ)": w, "Фото": "прилагаются при отправке"}})
	G.docs.sign(act, G.staff.on_duty("Старший механик"), "Сдал"); G.docs.sign(act, G.staff.by_position("Начальник отдела снабжения", "day"), "Оформил отправку")
	a.status = "Отправлен в ремонт"; a["out_act"] = act.no
	if not (a in outside): outside.append(a)
	G.add_money("parts", -float(a.get("price", 5000000.0)) * 0.01, "Транспорт агрегата в ремонт (%s)" % tr)

func _out_accept(a: Dictionary) -> void:
	var act := {"no": str(a.get("out_act", ""))}
	var cost := float(a.get("price", 5000000.0)) * 0.42
	G.add_money("parts", -cost, "Ремонт агрегата %s (%s)" % [a.name, a.serial])
	var acc: Dictionary = G.docs.create("component_accept_act", {"links": [act.no], "fields": {"Агрегат": a.name, "Серийный №": a.serial, "Стоимость ремонта": "%s (условно, 42 %% цены нового)" % G.fmt_money(cost),
		"Входной контроль": "комплектность, отсутствие течей, протокол стендовых испытаний — в норме", "Остаточный ресурс": "75 % от нового (расчётно)"}})
	G.docs.sign(acc, G.staff.on_duty("Старший механик"), "Принял"); G.docs.sign(acc, G.staff.by_position("Главный механик", "day"), "Утвердил")
	outside.erase(a); a.status = "Восстановлен"; a.life_k = 0.75; a.hist.append("%s: возвращён из ремонта (%s)" % [G.format_time(), acc.no])
	for k in ["out_stage", "out_due", "out_from", "out_act"]: a.erase(k)
	G.add_log("Снабжение", "Агрегат «%s» (%s) вернулся из ремонта — в оборотном фонде" % [a.name, a.serial], "good")

func render() -> String:
	var t := "[b][color=#f4b400]Крупные агрегаты · оборотный фонд · сторонний ремонт[/color][/b]  (ресурсы расчётные)\n\n"
	for n in units:
		var u: Dictionary = units[n]
		var worst: Array = u.list.duplicate(); worst.sort_custom(func(a, b): return a.h / a.res > b.h / b.res)
		var top: Dictionary = worst[0]
		t += "№%s: «%s» — %d %% ресурса · %s\n" % [n, top.name, int(top.h / top.res * 100.0), top.stage]
	t += "\n[b]Оборотный фонд (%d):[/b]\n" % pool.size()
	for p in pool: t += "%s · %s · %s\n" % [p.name, p.serial, p.status]
	if not outside.is_empty():
		t += "\n[b]В стороннем ремонте:[/b]\n"
		for p in outside: t += "%s · %s · %s\n" % [p.name, p.serial, p.status]
	return t

func force(number: String) -> void:
	if not units.has(number): return
	quick = 200.0
	var c: Dictionary = units[number].list[0]
	c.h = c.res * 1.001     # ресурс выработан: после поставки агрегата замена начнётся на ближайшем часовом шаге
	_plan(units[number].v, c)

func to_dict() -> Dictionary:
	var u := {}
	for n in units:
		u[n] = units[n].list.map(func(c):
			var d: Dictionary = c.duplicate(true)
			if c.has("reserved"): d["reserved"] = str(c.reserved.serial)      # зарезервированный агрегат — по серийному номеру
			return d)
	return {"units": u, "pool": pool.duplicate(true), "outside": outside.map(func(a): return str(a.serial)), "sn": _sn}

## Восстановление из сохранения: наработка и этапы агрегатов, оборотный фонд, сторонний ремонт; начатые поставки,
## замены и ремонты продолжаются со своими сроками (недели игрового времени переживают выход из игры)
func from_dict(d: Dictionary) -> void:
	var full: bool = d.get("pool") is Array and not (d.pool as Array).is_empty() and d.pool[0] is Dictionary and (d.pool[0] as Dictionary).has("life_k")
	if full: pool = (d.pool as Array).duplicate(true)
	var by_sn := {}
	for p in pool: by_sn[str(p.serial)] = p
	if full:
		outside = []
		for sn in d.get("outside", []): if by_sn.has(str(sn)): outside.append(by_sn[str(sn)])
	_sn = int(d.get("sn", _sn))
	var su: Dictionary = d.get("units", {})
	for n in su:
		if not units.has(n): continue
		for sc in su[n]:
			if not (sc is Dictionary) or not sc.has("name"): continue
			for c in units[n].list:
				if c.name != sc.name: continue
				for k in sc: if k != "reserved": c[k] = sc[k]
				if sc.has("reserved") and by_sn.has(str(sc.reserved)): c["reserved"] = by_sn[str(sc.reserved)]
		if is_instance_valid(units[n].v): units[n].last_h = units[n].v.engine_hours
	for n in units:
		var v = units[n].v
		if not is_instance_valid(v): continue
		for c in units[n].list:
			if c.has("deliver_due"): _deliver_new(v, c)
			elif c.has("replace_due") and c.has("reserved"): _replace(v, c)
	for p in pool: if p.has("out_stage"): _send_out(p, str(p.get("out_from", "")))
