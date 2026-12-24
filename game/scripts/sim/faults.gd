class_name FaultSystem
extends Node
## Неисправности основной и вспомогательной техники (п. 78, 87).
## Износ узлов накапливается от моточасов и условий (мороз, пыль, просрочка ТО, качество прошлого ремонта);
## неисправность развивается стадиями: признаки → требует ремонта → серьёзная → критическая.
## Серьёзная поломка запускает процесс: вызов механика → диагностика → дефектная ведомость → склад →
## (аварийная) закупка с выбором поставщика и согласованием → ремонт → акт → допуск. Простой > 3 ч —
## акт выхода из строя с фотографиями из игры; > 24 ч — сообщение об инциденте, комиссия, заключение по доказательствам.

## Основные узлы HD785-7 — детали с номерами из каталога заказчика (data/catalog_hd785.json)
const MAIN_FAULTS := [
	{"id": "hd_tc_pump", "name": "Отказ насоса гидротрансформатора", "sys": "Трансмиссия", "mtbf_h": 9000, "repair_h": 10.0, "spec": "Механик",
	 "parts": [{"catNo": "561-13-71121", "name": "Насос гидротрансформатора (Pump, гр. F3300-008001)", "qty": 1, "price": 4200000.0}],
	 "stages": [{"level": "repair", "symptom": "Падение давления в гидротрансформаторе, задержка включения передач"}, {"level": "serious", "symptom": "Нет давления в ГТР — машина не трогается"}],
	 "diagnosis": [["Проверка давления ГТР манометром", "Давление 0,4 МПа при норме 1,1–1,4"], ["Осмотр фильтра КПП", "Металлическая стружка на элементе"]]},
	{"id": "hd_steer_pump", "name": "Отказ насоса рулевого управления и подъёма кузова", "sys": "Гидросистема", "mtbf_h": 8000, "repair_h": 8.0, "spec": "Механик",
	 "parts": [{"catNo": "705-56-44091", "name": "Насос в сборе SAR180+180+(1)6 (гр. F3300-008033)", "qty": 1, "price": 5100000.0}],
	 "stages": [{"level": "repair", "symptom": "Тяжёлый руль на малых оборотах, медленный подъём кузова"}, {"level": "critical", "symptom": "Отказ рулевого управления — эксплуатация запрещена"}],
	 "diagnosis": [["Замер производительности насоса", "Подача ниже нормы на 45 %"], ["Осмотр шлицевого соединения", "Износ шлицев привода"]]},
	{"id": "hd_water_pump", "name": "Неисправность водяного насоса ДВС", "sys": "Двигатель", "mtbf_h": 7000, "repair_h": 6.0, "spec": "Механик",
	 "parts": [{"catNo": "6219-61-1150", "name": "Водяной насос в сборе (гр. A5010-006001)", "qty": 1, "price": 1350000.0}],
	 "stages": [{"level": "minor", "symptom": "Следы ОЖ под дренажным отверстием помпы"}, {"level": "repair", "symptom": "Течь ОЖ, температура растёт под нагрузкой"}, {"level": "serious", "symptom": "Перегрев двигателя, сработала защита"}],
	 "diagnosis": [["Визуальный осмотр", "Течь через уплотнение вала"], ["Проверка люфта вала", "Радиальный люфт подшипника"]]},
	{"id": "hd_turbo", "name": "Неисправность турбокомпрессора", "sys": "Двигатель", "mtbf_h": 8000, "repair_h": 6.0, "spec": "Механик",
	 "parts": [{"catNo": "6505-67-5030", "name": "Турбокомпрессор в сборе (гр. A1530-003001)", "qty": 1, "price": 2900000.0}],
	 "stages": [{"level": "minor", "symptom": "Свист на высоких оборотах"}, {"level": "repair", "symptom": "Снижение мощности, сизый дым"}, {"level": "serious", "symptom": "Масло во впускном тракте, резкая потеря мощности"}],
	 "diagnosis": [["Осмотр крыльчаток", "Задиры на крыльчатке компрессора"], ["Проверка люфта ротора", "Осевой люфт выше допустимого"]]},
	{"id": "hd_alt", "name": "Неисправность генератора", "sys": "Электрооборудование", "mtbf_h": 6000, "repair_h": 3.0, "spec": "Электрик",
	 "parts": [{"catNo": "600-825-9331", "name": "Генератор 90 А в сборе (гр. A6010-006001)", "qty": 1, "price": 780000.0}],
	 "stages": [{"level": "repair", "symptom": "Мигает лампа зарядки, напряжение 24,8 В"}, {"level": "serious", "symptom": "Нет зарядки, аккумуляторы разряжены"}],
	 "diagnosis": [["Замер напряжения бортовой сети", "24,6 В на 1500 об/мин при норме 27,5–28,5"], ["Проверка ротора и щёток", "Износ щёток, обрыв обмотки ротора"]]},
	{"id": "hd_starter", "name": "Неисправность стартера", "sys": "Электрооборудование", "mtbf_h": 6000, "repair_h": 3.0, "spec": "Электрик",
	 "parts": [{"catNo": "600-813-9911", "name": "Стартер 11 кВт (гр. A6210-002001)", "qty": 1, "price": 650000.0}],
	 "stages": [{"level": "repair", "symptom": "Затруднённый запуск, щелчки втягивающего реле"}, {"level": "serious", "symptom": "Двигатель не запускается"}],
	 "diagnosis": [["Проверка тока потребления", "Ток 1200 А — заклинивание якоря"], ["Осмотр бендикса", "Износ зубьев шестерни"]]},
	{"id": "hd_front_susp", "name": "Течь цилиндра передней подвески", "sys": "Подвеска", "mtbf_h": 9000, "repair_h": 8.0, "spec": "Механик",
	 "parts": [{"catNo": "561-50-8F002", "name": "Цилиндр подвески в сборе, пр. (гр. F4400-029005)", "qty": 1, "price": 3800000.0}],
	 "stages": [{"level": "minor", "symptom": "Масляный след на штоке подвески"}, {"level": "repair", "symptom": "Просадка передней части, крен"}, {"level": "serious", "symptom": "Подвеска на упоре, удары на неровностях"}],
	 "diagnosis": [["Замер высоты штока", "Выход штока 85 мм при норме 160–180"], ["Осмотр уплотнений", "Разрушение манжеты"]]},
	{"id": "hd_fan_belt", "name": "Износ ремня вентилятора", "sys": "Двигатель", "mtbf_h": 2500, "repair_h": 1.0, "spec": "Слесарь",
	 "parts": [{"catNo": "6215-61-3690", "name": "Клиновой ремень 2032 мм (гр. A5050-003001)", "qty": 1, "price": 38000.0}],
	 "stages": [{"level": "minor", "symptom": "Свист ремня при запуске"}, {"level": "repair", "symptom": "Проскальзывание ремня, температура выше обычной"}],
	 "diagnosis": [["Визуальный осмотр", "Трещины на рабочей поверхности ремня"]]},
	{"id": "hd_final_drive", "name": "Неисправность конечной передачи заднего моста", "sys": "Трансмиссия", "mtbf_h": 15000, "repair_h": 16.0, "spec": "Механик",
	 "parts": [{"catNo": "561-22-72715", "name": "Ступица конечной передачи (Hub, гр. F3500-011004)", "qty": 1, "price": 6400000.0}],
	 "stages": [{"level": "minor", "symptom": "Гул со стороны левой конечной передачи"}, {"level": "repair", "symptom": "Металлические частицы на магнитной пробке"}, {"level": "serious", "symptom": "Заклинивание конечной передачи"}],
	 "diagnosis": [["Анализ масла и магнитной пробки", "Крупные частицы металла"], ["Проверка осевого люфта ступицы", "Люфт 2,1 мм при норме до 0,3"]]},
]
const LEVELS := {"minor": "незначительная", "repair": "требует планового ремонта", "serious": "серьёзная", "critical": "критическая — эксплуатация запрещена"}
const SUPPLIERS := [
	{"name": "Официальный дилер (г. Алматы)", "k": 1.0, "days": 6},
	{"name": "Региональный дистрибьютор (г. Караганда)", "k": 1.18, "days": 3},
	{"name": "Дилер, срочная авиадоставка", "k": 1.65, "days": 1},
]
const SCALE := {"main": 0.9, "aux": 0.12}   # баланс: исправная обслуживаемая техника ломается редко
const AUX_USAGE := {"ural_prm": 4.0, "uaz": 6.0, "loader": 6.0, "grader": 7.0}   # моточасов в дневную смену до подключения рабочих сценариев

var db := {}
var comps := {}
var cases: Array = []
var history := {}          # бортовой № → [записи]
var _n := 1
var photo: PhotoService

func setup() -> void:
	var d: Dictionary = G.load_json("res://data/faults_aux.json")
	comps = d.get("components", {})
	for f in d.get("faults", []): db[f.id] = f
	for f in MAIN_FAULTS: db[f.id] = f
	for f in MAIN_FAULTS:
		for p in f.parts:
			G.inv.add_item("CAT:" + p.catNo, {"cat": p.catNo, "name": p.name, "unit": "шт.", "kind": "part", "price": p.price, "min": 0.0})
	photo = PhotoService.new(); add_child(photo)
	G.hour_passed.connect(_on_hour)

func _key(v) -> String:
	match v.kind:
		"haul": return "hd785"
		"loader": return "zl50"
		_: return v.kind

func applicable(v) -> Array:
	var k := _key(v)
	if k == "hd785": return MAIN_FAULTS
	if not comps.has(k): return []
	var tags: Array = comps[k]
	var out := []
	for f in db.values():
		if f.has("sys"): continue
		var only: Array = f.get("only", [])
		if not only.is_empty() and not (k in only): continue
		var ok := true
		for t in f.get("requires", []):
			if not (t in tags): ok = false; break
		if ok: out.append(f)
	return out

func _state(v) -> Dictionary:
	if not v.has_meta("fs"):
		var r := RandomNumberGenerator.new(); r.seed = hash(v.number)
		var w := {}
		for f in applicable(v): w[f.id] = {"p": r.randf_range(0.0, 0.35), "k": exp(r.randfn(0.0, 0.45)), "stage": -1, "hist": []}
		v.set_meta("fs", {"w": w, "last_h": v.engine_hours, "reported": {}})
	return v.get_meta("fs")

func _on_hour(d: Dictionary) -> void:
	var temp: float = G.world.env_ctrl.temp if G.world.env_ctrl else 0.0
	for v in G.world.vehicles:
		if not is_instance_valid(v) or v.kind == "excavator" or v.kind == "dozer" or v.kind == "drill": continue   # станки DML — обслуживает подрядчик ТОО «Ken Group»
		var st := _state(v)
		var dh: float = maxf(0.0, v.engine_hours - st.last_h); st.last_h = v.engine_hours
		if v is AuxVehicle and d.hour >= 8 and d.hour < 20 and v.fault == null:
			dh = AUX_USAGE.get(v.kind, 0.0) / 12.0; v.engine_hours += dh
		if dh <= 0.0: continue
		var scale: float = SCALE.main if v.kind == "haul" else SCALE.aux
		for id in st.w:
			var f: Dictionary = db[id]; var w: Dictionary = st.w[id]
			var wf: Dictionary = f.get("wear", {})
			var k: float = 1.0 + (wf.get("cold", 0.3) if temp < -10.0 else 0.0) + wf.get("dust", 0.3) * 0.5 + wf.get("poor_repair", 0.0) * w.get("poor", 0.0)
			w.p += dh / float(f.mtbf_h) * k * w.k * scale
			var stages: Array = f.stages
			var idx := clampi(int(floor((w.p - 0.55) / 0.45 * stages.size())), -1, stages.size() - 1) if w.p >= 0.55 else -1
			if idx > w.stage:
				w.stage = idx
				_on_stage(v, f, w, stages[idx])

## Новая стадия: признаки фиксируются (добросовестный водитель сообщает), серьёзная/критическая — остановка
func _on_stage(v, f: Dictionary, w: Dictionary, s: Dictionary) -> void:
	w.hist.append({"t": G.format_time(), "m": G.minutes, "level": s.level, "symptom": s.symptom})
	var drv: Dictionary = G.staff.by_unit(v.number, G.shift_info().crew if G.shift_info().crew != "" else "А")
	if s.level == "minor" or s.level == "repair":
		var reports: bool = drv.is_empty() or drv.get("diligence", 1.0) >= 0.5 or s.level == "repair" and drv.get("diligence", 1.0) >= 0.35
		if reports:
			var n: Dictionary = G.docs.create("fault_note", {"unit": v.number, "fields": {"Узел": f.get("sys", f.get("group", "")), "Признак": s.symptom, "Степень": LEVELS[s.level], "Сообщил": G.staff.short(drv) if not drv.is_empty() else "механик"}})
			_state(v).reported[f.id] = n.no
			G.add_log("Диспетчер", "№%s: замечание — %s (%s)" % [v.number, s.symptom, n.no], "info")
		return
	_breakdown(v, f, s)

var supply_quick := 1.0      # отладка (--quick=N): сроки поставки запчастей короче в N раз
var incident_now := false    # отладка (--incident): простой сразу считается длиннее суток — запускается расследование
func _breakdown(v, f: Dictionary, s: Dictionary) -> void:
	if cases.any(func(c): return c.unit == v.number and c.status != "Закрыт"): return
	var c := {"n": _n, "unit": v.number, "model": v.model_name, "kind": v.kind, "fault": f.id, "name": f.name, "level": s.level, "symptom": s.symptom,
		"t0": G.minutes, "t0s": G.format_time(), "place": "x %d, z %d, отм. %.0f м" % [v.global_position.x, v.global_position.z, v.global_position.y],
		"hours": v.engine_hours, "status": "Неисправность зафиксирована", "docs": {}, "photos": [], "act3": false, "inc24": false, "supply_late": false, "eta": 0.0}
	_n += 1; cases.append(c)
	if incident_now: c.t0 -= 1441.0
	v.fault = {"name": f.name, "engine_off": true}
	if v.has_method("set_route") and v is WheeledVehicle: v.engine_force = 0.0
	G.add_log("Диспетчер", "№%s остановлен: %s. Сообщено в РМУ" % [v.number, s.symptom], "bad")
	c.docs.request = ShiftDocs.repair_request(c, str(s.symptom)).no
	_flow(c, v, f)

func _wait_h(h: float) -> void:
	await get_tree().create_timer(h * 3600.0 / G.GAME_SEC_PER_SIM_SEC, false).timeout

func _flow(c: Dictionary, v, f: Dictionary) -> void:
	var mech := G.staff.on_duty("Механик по вспомогательной технике") if v is AuxVehicle else G.staff.on_duty("Механик 2-й категории")
	if not c.docs.has("defects"): await _diagnose(c, v, f, mech)      # после загрузки дело продолжается с того места, где остановилось
	var parts: Array = [] if c.docs.has("work_order") else f.get("parts", [])
	# запчасти: склад → иначе закупка (аварийная, если машина простаивает)
	for p in parts:
		var key: String = "CAT:" + p.catNo if p.get("catNo") else "AUX:" + p.name
		if not G.inv.items.has(key): G.inv.add_item(key, {"cat": p.get("catNo") if p.get("catNo") else "требует уточнения", "name": p.name, "unit": p.get("unit", "шт."), "kind": "part", "price": float(p.get("price", 60000.0 * float(f.get("repair", {}).get("hours", 2.0)))), "min": 0.0})
		var q := float(p.get("qty", 1))
		if G.inv.available(key) + 1e-6 < q:
			G.add_log("Склад", "Кладовщик: детали «%s» нет на складе (№%s)" % [p.name, c.unit], "warn")
			await _purchase(c, key, q - G.inv.available(key), mech)
		var vp: Dictionary = G.docs.create("internal_move", {"unit": c.unit, "fields": {"Отправитель": "Склад ТМЦ", "Получатель": "РМУ — ремонт №%s" % c.unit}, "columns": ["Наименование", "Кол-во"], "rows": [[p.name, str(q)]]})
		G.inv.move(key, G.inv.home(key), "rmu", q, vp.no, "Выдача в РМУ")
		G.inv.write_off(key, "rmu", q, vp.no)
		G.add_money("parts", -q * float(G.inv.items[key].price), "Запчасть на ремонт №%s" % c.unit)
	c.status = "Ремонт выполняется"
	var rh: float = float(f.get("repair_h", f.get("repair", {}).get("hours", 2.0)))
	if not c.docs.has("work_order"): c.docs.work_order = ShiftDocs.work_order(c, mech, f.get("repair", {}).get("ops", ["Замена неисправного узла", "Проверка работы"]), rh, str(c.docs.defects)).no
	var sk: float = mech.get("skill", 0.7)
	await _wait_h(rh * (1.25 - sk * 0.4) * (G.world.shifts.helper_k(c.unit) if G.world.get("shifts") else 1.0))   # помощь водителей, прикомандированных к РМУ
	var poor: float = 0.0 if randf() < 0.3 + sk * 0.6 else 0.6   # некачественный ремонт возможен у слабого исполнителя
	var ra: Dictionary = G.docs.create("repair_act", {"unit": c.unit, "fields": {"Неисправность": c.name, "Выполнено": ", ".join(f.get("repair", {}).get("ops", ["Замена неисправного узла", "Проверка работы"])), "Исполнитель": G.staff.short(mech), "Простой": "%.1f ч" % ((G.minutes - c.t0) / 60.0)}, "links": [c.docs.defects]})
	G.docs.sign(ra, mech, "Исполнитель"); G.docs.sign(ra, G.staff.on_duty("Главный механик"), "Принял")
	var av: Dictionary = G.docs.create("commissioning_act", {"unit": c.unit, "fields": {"Основание": ra.no, "Контрольный запуск": "выполнен, замечаний нет"}, "status": "Допущена к эксплуатации"})
	G.docs.sign(av, G.staff.on_duty("Главный механик"), "Допустил")
	c.docs.repair = ra.no; c.docs.commission = av.no
	var st := _state(v); var w: Dictionary = st.w[f.id]
	w.p = randf_range(0.0, 0.1); w.stage = -1; w.poor = poor
	v.fault = null
	c.docs.downtime = ShiftDocs.downtime_act(c, mech).no
	c.status = "Закрыт"; c.t1 = G.minutes
	if not history.has(c.unit): history[c.unit] = []
	history[c.unit].append({"t": c.t0s, "name": c.name, "hours": (G.minutes - c.t0) / 60.0, "docs": c.docs.duplicate()})
	G.add_log("РМУ", "№%s отремонтирован (%s), простой %.1f ч — возвращён в работу" % [c.unit, ra.no, (G.minutes - c.t0) / 60.0], "good")

## Выезд механика, диагностика, дефектная ведомость
func _diagnose(c: Dictionary, v, f: Dictionary, mech: Dictionary) -> void:
	c.status = "Механик в пути"
	await _wait_h(clampf(Vector2(v.global_position.x - 230, v.global_position.z - 205).length() / 8.0 / 3600.0, 0.15, 0.6))
	c.status = "Диагностика"
	await _wait_h(1.0)
	var dia := []
	for x in f.get("diagnosis", []): dia.append([x[0], x[1]] if x is Array else [x.get("method", ""), x.get("finding", "")])
	var dv: Dictionary = G.docs.create("defect_list", {"unit": c.unit, "responsible": {"name": G.staff.short(mech), "position": mech.get("position", "")}, "fields": {"Модель": c.model, "Неисправность": c.name, "Степень": LEVELS[c.level], "Признаки": c.symptom, "Моточасы": "%.0f" % c.hours, "Место": c.place}, "columns": ["Метод проверки", "Результат"], "rows": dia})
	G.docs.sign(dv, mech, "Механик")
	c.docs.defects = dv.no

## Аварийная закупка: заявка, сравнение поставщиков, согласование, заказ, оплата, поставка, приход
func _purchase(c: Dictionary, key: String, q: float, mech: Dictionary) -> void:
	if c.docs.has("order") and float(c.eta) > 0.0:                                 # деталь уже заказана до выхода из игры — ждём поставку
		while G.minutes < float(c.eta): await get_tree().create_timer(5.0, false).timeout
		G.inv.receive(key, q, str(c.docs.order)); c.eta = 0.0; return
	var it: Dictionary = G.inv.items[key]
	var emergency: bool = c.level == "serious" or c.level == "critical"
	var down_cost: float = 5_000_000.0 if c.kind == "haul" else 400_000.0   # условная потеря выручки за сутки простоя
	var best: Dictionary = {}; var best_c := INF; var rows := []
	for s in SUPPLIERS:
		var cost: float = it.price * s.k * q + (down_cost * s.days if emergency else 0.0)
		rows.append([s.name, G.fmt_money(it.price * s.k * q), "%d сут." % s.days])
		if cost < best_c: best_c = cost; best = s
	var zz: Dictionary = G.docs.create("emergency_request" if emergency else "purchase_request", {"unit": c.unit, "fields": {"Статус": "АВАРИЙНАЯ / СРОЧНАЯ" if emergency else "Плановая", "Машина": "%s №%s" % [c.model, c.unit], "Деталь": it.name, "Кат. №": it.cat, "Кол-во": str(q), "Выход из строя": c.t0s, "Обоснование": "Машина простаивает, детали на складе нет; влияние на план: %s" % ("снижение вывоза горной массы" if c.kind == "haul" else "ограничение вспомогательных работ")}, "columns": ["Поставщик", "Стоимость", "Срок"], "rows": rows, "links": [c.docs.get("defects", "")]})
	G.docs.sign(zz, mech, "Заявитель")
	c.docs.request = zz.no; c.status = "Ожидание согласования закупки"
	G.add_log("Снабжение", "%s по №%s: %s — %s" % ["Аварийная заявка" if emergency else "Заявка", c.unit, it.name, zz.no], "warn")
	await _wait_h(0.5 if emergency else 4.0)
	var sg: Dictionary = G.docs.create("purchase_approval", {"unit": c.unit, "fields": {"Заявка": zz.no, "Выбран поставщик": best.name, "Решение": "Согласовано"}})
	G.docs.sign(sg, G.staff.on_duty("Руководитель проекта"), "Утвердил"); G.docs.sign(sg, G.staff.on_duty("Начальник отдела снабжения"), "Снабжение")
	var zp: Dictionary = G.docs.create("supplier_order", {"unit": c.unit, "fields": {"Поставщик": best.name, "Деталь": it.name, "Кол-во": str(q), "Срок поставки": "%d сут." % best.days, "Приоритет": "аварийный" if emergency else "обычный"}, "links": [zz.no, sg.no]})
	G.add_money("parts", 0.0)
	c.docs.order = zp.no; c.status = "Запчасть в пути (%s)" % best.name
	G.add_log("Снабжение", "Закупка согласована, заказ %s у «%s», срок %d сут." % [zp.no, best.name, best.days], "info")
	var plan_days: float = best.days
	var real_days: float = plan_days + (randf_range(0.5, 2.0) if randf() < 0.15 else 0.0)   # иногда поставщик задерживает
	c.eta = G.minutes + real_days * 1440.0 / supply_quick
	var warned := false
	while G.minutes < c.eta:
		if not warned and G.minutes > zp.m + plan_days * 1440.0:
			warned = true; c.supply_late = true
			G.add_log("Снабжение", "Задержка поставки по заказу %s (№%s)" % [zp.no, c.unit], "warn")
		await get_tree().create_timer(5.0, false).timeout
	var pn: Dictionary = G.docs.create("receipt_note", {"unit": c.unit, "fields": {"Основание": zp.no, "Поставщик": best.name, "Входной контроль": "соответствует"}, "columns": ["Наименование", "Кол-во"], "rows": [[it.name, str(q)]]})
	G.inv.receive(key, q, pn.no); G.docs.sign(pn, G.staff.on_duty("Кладовщица ГСМ"), "Принял")
	G.add_log("Склад", "Поступила деталь «%s» для №%s (%s)" % [it.name, c.unit, pn.no], "good")

## Контроль сроков простоя: 3 ч — акт выхода из строя с фото, 24 ч — инцидент и расследование
func _process(_dt: float) -> void:
	for c in cases:
		if c.status == "Закрыт": continue
		var dt: float = G.minutes - c.t0
		if dt >= 180.0 and not c.act3: c.act3 = true; _failure_act(c)
		if dt >= 1440.0 and not c.inc24: c.inc24 = true; _incident(c)

func _veh(no: String):
	for v in G.world.vehicles: if v.number == no: return v
	return null

func _failure_act(c: Dictionary) -> void:
	var v = _veh(c.unit)
	var mech := G.staff.on_duty("Механик 2-й категории")
	var shots := []
	if v: shots = await photo.shoot_vehicle(v, "%s_%d" % [c.unit, c.n])
	var fd: Dictionary = db.get(c.fault, {})
	if v and not fd.is_empty(): shots += await photo.shoot_part(v, fd, c.symptom, "%s_%d" % [c.unit, c.n])   # крупный план дефекта и шильдик детали
	c.photos = shots
	var a: Dictionary = G.docs.create("failure_act", {"unit": c.unit, "fields": {"Предприятие": Documents.ORG, "Модель": c.model, "Обнаружено": c.t0s, "Место": c.place, "Моточасы": "%.0f" % c.hours, "Описание": c.symptom, "Предварительная причина": c.name, "Продолжительность простоя": "%.1f ч" % ((G.minutes - c.t0) / 60.0), "Диагностика": c.docs.get("defects", "выполняется"), "Мероприятия": "Замена неисправного узла", "Фото": "%d снимк.: общий вид машины (4), неисправная деталь крупным планом, шильдик детали (кат. № %s, сер. № %s)" % [shots.size(), str((fd.get("parts", [{}]) as Array)[0].get("catNo", "—")) if not (fd.get("parts", []) as Array).is_empty() else "—", PhotoService.serial_for(v, str((fd.get("parts", [{}]) as Array)[0].get("catNo", ""))) if v and not (fd.get("parts", []) as Array).is_empty() else "—"]}, "links": [c.docs.get("defects", "")]})
	a.photos = shots
	G.docs.sign(a, mech, "Механик"); G.docs.sign(a, G.staff.on_duty("Главный механик"), "Рассмотрел")
	c.docs.failure_act = a.no
	G.add_log("РМУ", "Простой №%s более 3 ч — оформлен акт выхода из строя %s (фото: %d)" % [c.unit, a.no, shots.size()], "warn")

func _incident(c: Dictionary) -> void:
	var hse := G.staff.on_duty("Инженер по охране труда и промбезопасности")
	var si: Dictionary = G.docs.create("incident_report", {"unit": c.unit, "fields": {"Номер инцидента": "И-%03d" % c.n, "Возникновение": c.t0s, "Техника": "%s №%s" % [c.model, c.unit], "Простой": "%.1f ч" % ((G.minutes - c.t0) / 60.0), "Обстоятельства": c.symptom, "Предварительная причина": c.name, "Последствия": "Снижение вывоза горной массы" if c.kind == "haul" else "Ограничение вспомогательных работ", "Ход ремонта": c.status}, "links": [c.docs.get("failure_act", "")]})
	G.docs.sign(si, hse, "Составил")
	var pk: Dictionary = G.docs.create("commission_order", {"fields": {"Председатель": G.staff.short(G.staff.on_duty("Главный механик")), "Члены": "%s, %s" % [G.staff.short(hse), G.staff.short(G.staff.on_duty("Горный мастер"))]}, "links": [si.no]})
	G.docs.sign(pk, G.staff.on_duty("Руководитель проекта"), "Директор")
	G.add_log("Охрана труда", "Простой №%s более 24 ч — сообщение об инциденте %s, назначена комиссия %s" % [c.unit, si.no, pk.no], "warn")
	# расследование по доказательствам
	var f: Dictionary = db[c.fault]; var v = _veh(c.unit)
	var st: Dictionary = _state(v) if v else {"w": {}, "reported": {}}
	var w: Dictionary = st.w.get(c.fault, {"hist": [], "poor": 0.0})
	var causes := []; var guilty := []; var evid := []
	var early: Array = w.hist.filter(func(h): return h.level == "minor" or h.level == "repair")
	if not early.is_empty():
		evid.append("Признаки неисправности впервые проявились %s" % early[0].t)
		if st.reported.has(c.fault):
			evid.append("Водитель сообщил о замечании (%s); устранение до поломки не организовано" % st.reported[c.fault])
			causes.append("Недостаточная организация ремонтных работ"); guilty.append([G.staff.on_duty("Механик 2-й категории"), "замечание", "не организовал устранение зарегистрированного замечания"])
		else:
			var drv: Dictionary = G.staff.by_unit(c.unit, "А")
			evid.append("Записей о замечании в журнале нет — признаки не были сообщены")
			causes.append("Нарушение правил эксплуатации (продолжение работы с признаками неисправности)")
			if not drv.is_empty(): guilty.append([drv, "внеплановый инструктаж и проверка знаний", "не сообщил о признаках неисправности"])
	if w.get("poor", 0.0) > 0.0:
		evid.append("Предыдущий ремонт узла выполнен с нарушением технологии (история ремонтов)")
		causes.append("Некачественно выполненный предыдущий ремонт")
	if c.supply_late:
		evid.append("Поставка запчасти выполнена с задержкой относительно согласованного срока")
		causes.append("Несвоевременное обеспечение запчастями (задержка поставщика)")
	if causes.is_empty():
		causes.append("Естественный износ оборудования"); evid.append("Нарушений эксплуатации и ТО не выявлено; узел выработал ресурс")
	var ar: Dictionary = G.docs.create("investigation_act", {"unit": c.unit, "fields": {"Осмотр": "Машина и снятые детали осмотрены", "Изучено": "Техническая история, документы ТО и ремонтов, журнал замечаний, фотоматериалы, обеспеченность запчастями"}, "columns": ["Установлено"], "rows": evid.map(func(e): return [e]), "links": [si.no, pk.no]})
	var zk: Dictionary = G.docs.create("commission_conclusion", {"unit": c.unit, "fields": {"Основная причина": causes[0], "Сопутствующие факторы": "; ".join(causes.slice(1)) if causes.size() > 1 else "нет", "Виновные лица": ", ".join(guilty.map(func(g): return G.staff.short(g[0]))) if not guilty.is_empty() else "вина работников не установлена"}, "links": [ar.no]})
	G.docs.sign(zk, G.staff.on_duty("Главный механик"), "Председатель комиссии")
	for g in guilty:
		var pd: Dictionary = G.docs.create("discipline_order", {"fields": {"Работник": "%s, %s" % [g[0].name, g[0].position], "Основание": zk.no, "Мера": g[1], "Обстоятельства": g[2]}})
		G.docs.sign(pd, G.staff.on_duty("Руководитель проекта"), "Директор")
		if not g[0].has("record"): g[0]["record"] = []
		g[0].record.append({"t": G.format_time(), "measure": g[1], "doc": pd.no})
	var pkm: Dictionary = G.docs.create("corrective_plan", {"fields": {"Мероприятия": "Контроль устранения замечаний из журнала; входной контроль запчастей; резерв критичных узлов на складе"}, "links": [zk.no]})
	c.docs.incident = si.no; c.docs.conclusion = zk.no
	G.add_log("Охрана труда", "Заключение комиссии %s: %s%s" % [zk.no, causes[0], (" — меры к %d работн." % guilty.size()) if not guilty.is_empty() else " — вина не установлена"], "info")

func to_dict() -> Dictionary:
	var vs := {}
	for v in G.world.vehicles: if v.has_meta("fs"): vs[v.number] = v.get_meta("fs")
	return {"cases": cases, "history": history, "n": _n, "veh": vs}

func from_dict(d: Dictionary) -> void:
	if d.is_empty(): return
	history = d.get("history", {}); _n = int(d.get("n", _n)); cases = d.get("cases", []); var vs: Dictionary = d.get("veh", {})
	for v in G.world.vehicles: if vs.has(v.number): v.set_meta("fs", vs[v.number])
	for c in cases:
		if c.status == "Закрыт": continue
		var v = _veh(c.unit); var f: Dictionary = db.get(c.fault, {}); if v == null or f.is_empty(): continue
		v.fault = {"name": f.name, "engine_off": true}; _flow(c, v, f)
