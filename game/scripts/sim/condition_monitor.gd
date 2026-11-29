class_name ConditionMonitor
## Мониторинг технического состояния (диагностика) при крупном ТО по графику ППР (ТО-2 и выше).
## Бланк «Карта мониторинга технического состояния» (КМТС): инструментальные и визуальные проверки
## с нормой и фактом, оценка по каждому пункту, индекс технического состояния, выявленные
## неисправности с фотографиями, рекомендации, прогноз и подписи.
## Нормы — внутриигровые («расчётные значения»), подлежат уточнению по документации изготовителя.

## [система, параметр, ед., норма (текст), номинал, предупреждение, недопустимо, направление (+1: больше — хуже), ключевые слова дефектов, узел для фото]
const HD785 := [
	["Двигатель", "Давление масла на номинальных оборотах", "кПа", "≥ 340", 420.0, 340.0, 280.0, -1, ["масл", "двигат"], "engine"],
	["Двигатель", "Давление картерных газов", "мм вод. ст.", "≤ 100", 55.0, 100.0, 150.0, 1, ["картер", "поршн", "кольц"], "engine"],
	["Двигатель", "Разброс температуры выхлопа по рядам", "°C", "≤ 50", 18.0, 50.0, 80.0, 1, ["форсун", "топлив"], "engine"],
	["Двигатель", "Проба масла ДВС: железо (Fe)", "ppm", "≤ 40", 14.0, 40.0, 70.0, 1, ["двигат", "вклад"], "engine"],
	["Турбокомпрессоры", "Давление наддува", "кПа", "≥ 180", 215.0, 180.0, 150.0, -1, ["турбо"], "turbo"],
	["Система охлаждения", "Перепад температур на радиаторе", "°C", "6…12", 9.0, 13.0, 17.0, 1, ["охлажд", "помп", "радиат", "ремн"], "radiator"],
	["Гидромеханическая передача", "Давление на входе ГТР", "МПа", "0,5…0,9", 0.72, 0.5, 0.4, -1, ["гтр", "гидротрансф", "гмп", "кпп"], "transmission"],
	["Гидромеханическая передача", "Проба масла ГМП: медь (Cu)", "ppm", "≤ 50", 18.0, 50.0, 90.0, 1, ["гмп", "кпп", "гидротрансф"], "transmission"],
	["Конечные передачи", "Частицы на магнитных пробках (Л/П)", "балл 0–3", "≤ 1", 0.0, 1.5, 2.5, 1, ["конечн"], "final_drive"],
	["Тормоза", "Остаточная толщина фрикционных дисков", "мм", "≥ 4,0", 6.2, 4.0, 3.2, -1, ["тормоз"], "brakes"],
	["Подвеска", "Высота штоков цилиндров подвески (мин.)", "мм", "200…260", 232.0, 200.0, 170.0, -1, ["подвеск"], "suspension"],
	["Рулевое управление", "Время поворота от упора до упора", "с", "≤ 8", 6.1, 8.0, 10.0, 1, ["рул"], "steering"],
	["Гидросистема подъёма", "Время подъёма кузова", "с", "≤ 21", 17.5, 21.0, 26.0, 1, ["подъём", "подъем", "насос"], "hoist"],
	["Рама", "Сварные швы и зоны концентраторов (визуально, капиллярный контроль)", "—", "трещин нет", 0.0, 0.5, 1.0, 1, ["рам", "трещин"], "frame"],
	["Кузов", "Остаточная толщина футеровки днища", "мм", "≥ 8 (новая 16)", 13.0, 8.0, 5.0, -1, ["кузов", "футеров"], "body"],
	["Шины", "Глубина протектора (мин. по 6 колёсам)", "мм", "≥ 30", 62.0, 30.0, 18.0, -1, ["шин"], "tires"],
	["Электрооборудование", "Напряжение зарядки", "В", "27,5…28,5", 28.0, 27.4, 26.0, -1, ["генерат", "заряд"], "electric"],
	["Электрооборудование", "Термография соединений (перегрев ΔT)", "°C", "≤ 10", 3.0, 10.0, 25.0, 1, ["стартер", "провод", "реле"], "electric"],
	["Вибродиагностика", "СКЗ виброскорости ДВС / генератор (ISO 10816)", "мм/с", "≤ 7,1", 3.4, 7.1, 11.2, 1, ["вибр", "подшип"], "engine"],
	["Система пожаротушения", "Давление в баллоне", "бар", "≥ 15", 17.5, 15.0, 12.0, -1, ["пожар"], "fire"],
	["Централизованная смазка", "Подача смазки во все точки", "точек без подачи", "0", 0.0, 0.5, 2.0, 1, ["смазк", "цсс"], "lube"],
]
const GENERIC := [
	["Двигатель", "Давление масла на номинальных оборотах", "кПа", "≥ 300", 380.0, 300.0, 240.0, -1, ["масл", "двигат"], "engine"],
	["Двигатель", "Проба масла ДВС: железо (Fe)", "ppm", "≤ 40", 14.0, 40.0, 70.0, 1, ["двигат"], "engine"],
	["Гидросистема", "Давление главных насосов", "МПа", "≥ 30", 34.0, 30.0, 27.0, -1, ["гидро", "насос"], "hoist"],
	["Ходовая часть", "Износ (по замерам)", "%", "≤ 60", 25.0, 60.0, 80.0, 1, ["гусен", "шин", "катк"], "tires"],
	["Электрооборудование", "Напряжение зарядки", "В", "27,5…28,5", 28.0, 27.4, 26.0, -1, ["генерат"], "electric"],
	["Вибродиагностика", "СКЗ виброскорости ДВС (ISO 10816)", "мм/с", "≤ 7,1", 3.4, 7.1, 11.2, 1, ["вибр"], "engine"],
]
## Точка узла на HD785-7 (локальные координаты, +z — вперёд) и сторона съёмки
const SPOT := {
	"engine": [Vector3(0, 2.6, 3.0), 1.0], "turbo": [Vector3(0.8, 3.0, 2.6), 1.0], "radiator": [Vector3(0, 2.8, 4.6), 0.0],
	"transmission": [Vector3(0, 1.6, 0.6), 1.0], "final_drive": [Vector3(2.3, 1.35, -2.27), 1.0], "brakes": [Vector3(-2.3, 1.35, -2.27), -1.0],
	"suspension": [Vector3(2.2, 1.9, 2.16), 1.0], "steering": [Vector3(-0.6, 1.4, 2.6), -1.0], "hoist": [Vector3(1.2, 1.8, -0.4), 1.0],
	"frame": [Vector3(0.6, 1.1, 0.0), 1.0], "body": [Vector3(0, 4.2, -3.2), 1.0], "tires": [Vector3(-2.3, 1.35, 2.16), -1.0],
	"electric": [Vector3(1.6, 2.4, 3.2), 1.0], "fire": [Vector3(-1.6, 3.6, 2.4), -1.0], "lube": [Vector3(1.0, 1.6, 1.2), 1.0],
}

static func is_major(to_code: String) -> bool:
	var n := int(to_code.replace("ТО", "").replace("-", ""))
	return n >= 2

## Проведение мониторинга: машина на посту ТО; возвращает документ КМТС
static func run(c: Dictionary, v, tree: SceneTree) -> Dictionary:
	var diag: Dictionary = G.staff.by_position("Инженер-диагност", "day")
	var mech: Dictionary = G.staff.on_duty("Механик 2-й категории")
	var el: Dictionary = G.staff.by_position("Электромеханик", "day")
	if el.is_empty(): el = G.staff.on_duty("Автоэлектрик 5 разряда")
	c.stage = "Мониторинг технического состояния"
	G.add_log("РМУ", "№%s: мониторинг технического состояния (%s по графику ППР)" % [c.board, c.to_name], "info")
	# инструментальная диагностика и отбор проб: ≈ 1,5–2,5 ч игрового времени
	await tree.create_timer(randf_range(5400.0, 9000.0), false).timeout
	var fs: FaultSystem = G.world.faults
	var st: Dictionary = fs._state(v) if fs else {"w": {}, "reported": {}}
	var list: Array = HD785 if v.kind == "haul" else GENERIC
	var rows := []; var defects := []; var index := 100.0
	var rng := RandomNumberGenerator.new(); rng.randomize()
	for ch in list:
		var nominal: float = ch[4]; var warn: float = ch[5]; var bad: float = ch[6]; var dir: int = ch[7]
		# степень развития дефектов этого узла: 0 — нет, 1 — начальная, 2 — развитая
		var dev := 0; var fid := ""
		if fs:
			for id in st.w:
				var w: Dictionary = st.w[id]
				if w.stage < 0: continue
				var nm := (str(fs.db[id].get("name", "")) + " " + str(fs.db[id].get("sys", ""))).to_lower()
				for kw in ch[8]:
					if nm.contains(kw) and w.stage + 1 > dev: dev = mini(2, w.stage + 1); fid = id
		# доля износа для узлов без модели дефектов — по наработке
		var age := clampf(v.engine_hours / 20000.0, 0.0, 0.6)
		var t := clampf(age * 0.5 + rng.randf_range(-0.08, 0.12), 0.0, 0.9)
		if dev == 1: t = rng.randf_range(1.0, 1.6)
		elif dev == 2: t = rng.randf_range(2.0, 2.6)
		var val: float = nominal + (warn - nominal) * t if t <= 1.0 else warn + (bad - warn) * (t - 1.0)
		var grade := "Норма"
		if (val - warn) * dir > 0.0: grade = "Предупреждение"
		if (val - bad) * dir >= 0.0: grade = "Недопустимо"
		var shown := _fmt_val(ch, val)
		if grade != "Норма":
			index -= 3.0 if grade == "Предупреждение" else 10.0
			var d := {"sys": ch[0], "param": ch[1], "val": shown, "grade": grade, "spot": ch[9], "fid": fid,
				"rec": "Устранить до выпуска на линию" if grade == "Недопустимо" else "Наблюдение; устранить при следующем ТО"}
			defects.append(d)
		rows.append([ch[0], ch[1], ch[3] + " " + ch[2], shown, grade])
	index = clampf(index, 0.0, 100.0)
	# фотофиксация выявленных неисправностей (крупный план узла)
	var photos := []
	for i in defects.size():
		var p: String = await _photo(v, defects[i].spot, "%s_kmts_%d_%d" % [c.board, c.n, i + 1])
		if p != "": photos.append(p); defects[i]["photo"] = "Фото %d" % photos.size()
		else: defects[i]["photo"] = "—"
	var drow := []
	for d in defects: drow.append("• %s — %s: %s [b](%s)[/b]; %s; %s" % [d.sys, d.param, d.val, d.grade, d.rec, d.photo])
	var state := "Исправна" if index >= 90.0 else ("Работоспособна, требует наблюдения" if index >= 75.0 else "Требует ремонта")
	var doc: Dictionary = G.docs.create("monitoring_card", {"unit": c.board, "responsible": {"name": diag.get("name", "—"), "position": "Инженер-диагност"},
		"fields": {"Модель": c.model, "Вид ТО по графику ППР": c.to_name, "Наработка, мч": "%.0f" % v.engine_hours, "Пробег, км": "%.0f" % (v.get("odometer") / 1000.0 if v.get("odometer") != null else 0.0),
			"Условия": "температура воздуха %.0f °C; машина на посту ТО, двигатель прогрет до 80 °C" % (G.world.env_ctrl.temp if G.world.env_ctrl else 0.0),
			"Методы": "инструментальная диагностика, анализ проб масла, вибродиагностика, тепловизионный и визуальный контроль",
			"Индекс технического состояния": "%d %%" % int(index), "Заключение": state,
			"Прогноз до следующего мониторинга": "без ограничений" if defects.is_empty() else ("ограничения: " + ", ".join(defects.filter(func(x): return x.grade == "Недопустимо").map(func(x): return x.sys)) if defects.any(func(x): return x.grade == "Недопустимо") else "наблюдение за отмеченными узлами")},
		"columns": ["Система", "Параметр", "Норма", "Факт", "Оценка"], "rows": rows,
		"text": "[b]Выявленные неисправности (с фотофиксацией):[/b]\n" + ("\n".join(drow) if drow else "не выявлено") + "\n\n[i]Нормы — расчётные значения, подлежат уточнению по документации изготовителя.[/i]",
		"links": [c.docs.get("request", "")], "status": state})
	doc["photos"] = photos
	if not diag.is_empty(): G.docs.sign(doc, diag, "Провёл мониторинг")
	G.docs.sign(doc, mech, "Механик РМУ"); if not el.is_empty(): G.docs.sign(doc, el, "Электрооборудование")
	G.docs.sign(doc, G.staff.by_position("Главный механик", "day"), "Утвердил")
	# выявленные дефекты — в систему неисправностей
	for d in defects:
		if d.fid == "" or st.reported.has(d.fid): continue
		var f: Dictionary = fs.db[d.fid]; var w: Dictionary = st.w[d.fid]; var s: Dictionary = f.stages[maxi(0, w.stage)]
		var n: Dictionary = G.docs.create("fault_note", {"unit": c.board, "links": [doc.no], "fields": {"Узел": d.sys, "Признак": "%s: %s" % [d.param, d.val], "Степень": fs.LEVELS[s.level], "Сообщил": "мониторинг технического состояния (%s)" % doc.no}})
		st.reported[d.fid] = n.no
		if d.grade == "Недопустимо" and s.level != "minor": fs.call_deferred("_breakdown", v, f, s)
	c.docs["monitoring"] = doc.no
	G.add_log("РМУ", "№%s: мониторинг — индекс %d%%, %s (%s)" % [c.board, int(index), state.to_lower(), doc.no], "good" if defects.is_empty() else "warn")
	return doc

static func _fmt_val(ch: Array, val: float) -> String:
	if ch[2] == "—": return "трещин нет" if val < 0.5 else ("волосяная трещина" if val < 1.0 else "трещина сварного шва")
	if ch[2] in ["балл 0–3", "точек без подачи"]: return str(int(round(val)))
	return ("%.2f" % val) if absf(val) < 2.0 else ("%.1f" % val if absf(val) < 50.0 else "%.0f" % val)

static func _photo(v, spot: String, name: String) -> String:
	if G.world.faults == null: return ""
	var sp: Array = SPOT.get(spot, [Vector3(0, 2, 0), 1.0])
	var b: Basis = v.global_transform.basis
	var target: Vector3 = v.global_transform * (sp[0] as Vector3)
	var side: float = sp[1]
	var out: Vector3 = (b.x * side * 4.5 + b.z * 1.5) if side != 0.0 else b.z * 5.0
	var path := "user://photos/%s.png" % name
	if DisplayServer.get_name() == "headless":
		PhotoService.enqueue(path, v, target, target + out + Vector3(0, 1.2, 0)); return path
	return await G.world.faults.photo._snap(target, target + out + Vector3(0, 1.2, 0), path)
