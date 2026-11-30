class_name Payroll
extends Node
## Зарплата 10-го числа: начисление (оклад, вахтовая надбавка, ночные, производственная премия, лишение премии
## по приказам ТБ), удержания (ИПН 10 %, ОПВ 10 %, ВОСМС 2 % — условно), ведомость; реакция каждого работника
## по характеру и ожиданиям: доволен / нормально / недоволен / злится / идёт разбираться к руководству;
## обращения к директору, расчётные листки с разъяснением, иногда — заявление на увольнение. Ставки условные.

const SALARY := {"Руководитель проекта": 2400000, "Начальник ГТУ": 1600000, "Главный механик": 1500000, "Старший механик": 1150000, "Механик 2-й категории": 900000, "Инженер по планированию и учету": 850000,
	"Инженер по охране труда и промбезопасности": 900000, "Горный мастер": 950000, "Горный диспетчер": 650000, "Водитель карьерного самосвала": 780000, "Машинист экскаватора": 880000,
	"Машинист бульдозера": 760000, "Машинист погрузчика": 620000, "Автоэлектрик 5 разряда": 640000, "Электрогазосварщик 6 разряда": 700000, "Электрогазосварщик 5 разряда": 640000,
	"Кладовщица ГСМ": 420000, "Шиномонтажник": 520000, "Водитель вахтового автобуса": 480000, "Фельдшер медпункта": 450000, "Повар столовой": 380000, "Повар": 380000, "Заведующая столовой": 520000, "Электромеханик": 820000, "Участковый маркшейдер": 850000}
const FACE := {"happy": "😊", "ok": "😐", "unhappy": "😒", "angry": "😠", "admin": "😤"}
const SAY := {
	"happy": ["В этот раз хорошо вышло!", "Премия полная — отлично.", "Нормально заработали, можно домой отправить.", "Рейсов много было — и деньги есть."],
	"ok": ["Нормально, жить можно.", "Как обычно.", "Сойдёт.", "Примерно как и ждал."],
	"unhappy": ["Маловато в этот раз...", "Думал, будет больше.", "Опять удержания эти.", "Ну такое, не густо."],
	"angry": ["Опять премию срезали из-за протокола ТБ!", "Машина стояла в ремонте — а я при чём?!", "За такие деньги на морозе работать?!", "Где мои ночные?!"],
	"admin": ["Пойду к директору разбираться!", "Сейчас в бухгалтерию схожу — пусть объяснят!", "Буду писать обращение!"]}
var paid_months := {}
var last := {}   # id → {mood, net, expected}

func _ready() -> void:
	G.hour_passed.connect(_on_hour)

func _on_hour(d: Dictionary) -> void:
	var key := "%d|%d" % [d.year, d.month]
	if d.day == 10 and d.hour == 10 and not paid_months.has(key):
		paid_months[key] = true; pay_day()
	# настроение со временем возвращается к спокойному
	for p in G.staff.people:
		if p.has("mood"): p.mood = move_toward(float(p.mood), 0.0, 0.02)
		# коронные фразы работников с характером — пару раз за смену, когда не в духе
		var own: Array = p.get("phrases", [])
		if not own.is_empty() and float(p.get("mood", 0.0)) < 0.1 and d.hour >= 9 and d.hour <= 18 and randf() < 0.18:
			G.add_log(G.staff.short(p), "«%s»" % own[randi() % own.size()], "info")

func _base(p: Dictionary) -> float:
	for k in SALARY: if str(p.position).begins_with(k): return float(SALARY[k])
	return 450000.0

func pay_day() -> void:
	var rows := []; var total := 0.0
	var trucks_trips := {}
	for v in G.world.vehicles: if v is HaulTruck: trucks_trips[v.number] = int(v.get("trips_done")) if v.get("trips_done") != null else randi_range(40, 120)
	var reg: Dictionary = G.docs.create("payroll_register", {"columns": ["ФИО", "Должность", "Начислено", "Премия", "Лишение премии", "Удержания", "К выплате"], "rows": rows,
		"fields": {"Период": "ноябрь 2026", "Дата выплаты": "10.%02d" % (G.date().month + 1), "Ставки": "условные (игровые); удержания: ИПН 10 %, ОПВ 10 %, ВОСМС 2 % — условно"}})
	var admins := []
	for p in G.staff.people:
		var base := _base(p)
		var vahta := base * 0.25
		var night := base * 0.08 if p.crew in ["А", "Б"] else 0.0
		var prem_k := 0.3
		var why_low := ""
		if p.get("unit", "") != "" and trucks_trips.has(p.unit):
			var tr: int = trucks_trips[p.unit]
			prem_k = clampf(0.1 + tr / 120.0 * 0.3, 0.1, 0.45)
			if tr < 60: why_low = "мало рейсов — машина простаивала в ремонте"
		var cut := 0.0
		var pen: int = G.world.safety.penalties.get(p.id, 0) if G.world.get("safety") else 0
		if pen >= 3: cut = 0.5
		elif pen == 2: cut = 0.25
		if pen >= 2: why_low = "лишение премии по приказу (нарушения ТБ)"
		var prem: float = maxf(0.0, base * prem_k - base * cut)   # лишение премии — доля оклада (25 % / 50 %)
		var gross := base + vahta + night + prem
		var hold := gross * 0.22
		var net := gross - hold
		total += gross
		rows.append([G.staff.short(p), p.position, G.fmt_money(base + vahta + night), G.fmt_money(prem), ("%d %%" % int(cut * 100.0)) if cut > 0.0 else "—", G.fmt_money(hold), G.fmt_money(net)])
		# ожидание и реакция по характеру
		var expected: float = (base + vahta + night + base * 0.3) * 0.78 * (1.0 + p.get("cunning", 0.3) * 0.15 + p.get("touchy", 0.0) * 0.12)   # обидчивые ждут больше
		var r: float = net / maxf(1.0, expected)
		var mood := "ok"
		if r >= 1.02: mood = "happy"
		elif r < 0.8: mood = "angry"
		elif r < 0.95: mood = "unhappy"
		if mood == "unhappy" and p.get("temper", 0.0) > 0.7: mood = "angry"   # вспыльчивый — сразу злится
		if mood == "angry" and (p.get("sociable", 0.5) > 0.55 or p.get("cunning", 0.3) > 0.5 or p.get("temper", 0.0) > 0.7): mood = "admin"
		p.mood = {"happy": 0.6, "ok": 0.1, "unhappy": -0.3, "angry": -0.6, "admin": -0.8}[mood]
		p.mood_icon = FACE[mood]
		last[p.id] = {"mood": mood, "net": net, "expected": expected, "why": why_low}
		var own: Array = p.get("phrases", [])
		if not own.is_empty() and mood in ["unhappy", "angry", "admin"]: G.add_log(G.staff.short(p), "«%s»" % own[randi() % own.size()], "bad")
		elif mood in ["angry", "admin", "happy"] and randf() < 0.35: G.add_log(G.staff.short(p), "«%s»" % SAY[mood][randi() % SAY[mood].size()], "bad" if mood in ["angry", "admin"] else "good")
		if mood == "admin": admins.append(p)
	G.docs.sign(reg, G.staff.by_position("Руководитель проекта", "day"), "Утвердил")
	G.add_money("salary", -total, "Заработная плата за месяц (условно)")
	_show_emotions()
	G.add_log("Бухгалтерия", "Выплачена заработная плата: %s ₸ (%s). Недовольных: %d, идут разбираться: %d" % [G.fmt_money(total), reg.no, last.values().filter(func(x): return x.mood in ["unhappy", "angry", "admin"]).size(), admins.size()], "info")
	for p in admins: _complaint(p)

## Значки эмоций над людьми на площадке и в городке (на 6 игровых часов)
func _show_emotions() -> void:
	for w in get_tree().get_nodes_in_group("workers_all"):
		var p: Dictionary = w.person
		if not p.has("mood_icon"): continue
		var l := Label3D.new(); l.text = p.mood_icon; l.font_size = 96; l.pixel_size = 0.006; l.billboard = BaseMaterial3D.BILLBOARD_ENABLED; l.position = Vector3(0, 2.6, 0)
		w.add_child(l)
		get_tree().create_timer(6 * 3600.0, false).timeout.connect(func(): if is_instance_valid(l): l.queue_free())
		if last.get(p.id, {}).get("mood", "") == "admin" and w.visible and w.has_method("walk_to"):
			w.walk_to(Vector3(170, G.world.terrain.height_at(170, 160), 160))   # к АБК — разбираться

## Обращение к руководству: разъяснение бухгалтерии; кто-то успокаивается, кто-то пишет заявление на увольнение
func _complaint(p: Dictionary) -> void:
	await get_tree().create_timer(randf_range(1800.0, 5400.0), false).timeout
	var info: Dictionary = last[p.id]
	var c: Dictionary = G.docs.create("employee_appeal", {"responsible": {"name": p.name, "position": p.position},
		"text": "Руководителю проекта «Ёшлик-1». Прошу разъяснить начисление заработной платы за ноябрь: к выплате %s ₸, что значительно ниже ожидаемого. %s" % [G.fmt_money(info.net), ("Считаю, что " + info.why + " — не моя вина.") if info.why != "" else "Прошу проверить расчёт ночных и премии."]})
	G.docs.sign(c, p, "Заявитель")
	var slip: Dictionary = G.docs.create("payslip", {"responsible": {"name": p.name, "position": p.position}, "links": [c.no],
		"fields": {"Работник": "%s, %s" % [p.name, p.position], "К выплате": G.fmt_money(info.net) + " ₸", "Разъяснение": (info.why if info.why != "" else "расчёт проверен, ошибок не выявлено") + "; удержания по законодательству РК (ИПН, ОПВ, ВОСМС)"}})
	G.docs.sign(slip, G.staff.by_position("Руководитель проекта", "day"), "Разъяснил")
	if (p.get("stamina", 0.7) < 0.6 and randf() < 0.35) or G.world.args.has("rare"):
		var q: Dictionary = G.docs.create("resignation", {"responsible": {"name": p.name, "position": p.position}, "links": [c.no, slip.no],
			"text": "Прошу уволить меня по собственному желанию по окончании вахты. Причина — несогласие с размером заработной платы."})
		G.docs.sign(q, p, "Заявитель")
		G.staff.vacancies.append({"position": p.position, "crew": p.crew, "dept": p.dept})
		G.add_log(G.staff.short(p), "«Всё, пишу заявление — увольняюсь после вахты.»", "bad")
	else:
		p.mood = -0.2
		G.add_log(G.staff.short(p), "«Ладно, разобрались. Буду внимательнее с ТБ.»", "info")

func render() -> String:
	if last.is_empty(): return "\n[b]Зарплата:[/b] 10-го числа (ближайшая — 10.%02d)\n" % (G.date().month + 1)
	var cnt := {"happy": 0, "ok": 0, "unhappy": 0, "angry": 0, "admin": 0}
	for x in last.values(): cnt[x.mood] += 1
	return "\n[b]Зарплата (настроение):[/b] 😊 %d · 😐 %d · 😒 %d · 😠 %d · 😤 к руководству %d\n" % [cnt.happy, cnt.ok, cnt.unhappy, cnt.angry, cnt.admin]
