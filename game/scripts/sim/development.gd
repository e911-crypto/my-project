class_name Development
extends Node
## П.79 — развитие предприятия: 5 уровней, каталог инвестиций, закупка техники процессом с документами,
## найм персонала, расширение городка и РМУ. Решения принимает игрок (вкладка «Развитие»). Цены условные.

const LEVELS := [["Начальное предприятие", 0.0], ["Расширение производства", 50000.0], ["Крупное производственное предприятие", 200000.0],
	["Модернизированное предприятие", 600000.0], ["Крупный промышленный комплекс", 1500000.0]]   # порог — добыча руды, т
const CAT := {
	"haul": {"name": "Карьерный самосвал Komatsu HD785-7", "price": 650000000.0, "days": 20, "build": 6, "kind": "haul", "model": "Komatsu HD785-7", "lvl": 1, "crew": "Водитель карьерного самосвала"},
	"loader": {"name": "Фронтальный погрузчик ZL50GN", "price": 38000000.0, "days": 10, "build": 1, "kind": "loader", "model": "ZL50GN", "lvl": 1, "crew": "Машинист погрузчика"},
	"paz": {"name": "Автобус ПАЗ (вахтовый)", "price": 24000000.0, "days": 7, "build": 0, "kind": "paz", "model": "ПАЗ (белый)", "lvl": 1, "crew": "Водитель вахтового автобуса"},
	"hilux": {"name": "Служебный Toyota Hilux", "price": 26000000.0, "days": 5, "build": 0, "kind": "hilux", "model": "Toyota Hilux (белый)", "lvl": 1, "crew": ""},
	"modules": {"name": "Жилые модули городка ×10 (+10 мест)", "price": 35000000.0, "days": 12, "build": 5, "lvl": 2},
	"rmu_post": {"name": "Дополнительный пост РМУ с кран-балкой", "price": 120000000.0, "days": 25, "build": 15, "lvl": 2},
	"hire_driver": {"name": "Найм: водители карьерного самосвала (2 чел., бригады А и Б)", "price": 0.0, "days": 3, "build": 0, "lvl": 1},
}
const SUPPLIERS := ["Komatsu CIS (официальный дилер)", "ТОО «Казтехмаш» (условно)", "ТОО «Стройтехника-Альянс» (условно)"]
var orders: Array = []
var beds_extra := 0
var rmu_posts := 1
var _next_no := 725

## Мест в городке: 3 крыла «Ш» по 44 комнаты на двоих + новые модули (по одному месту в модуле)
func beds() -> int: return 3 * 44 * 2 + beds_extra

func level() -> int:
	var ore: float = G.world.mining.ore_t if G.world.get("mining") else 0.0
	var l := 1
	for i in LEVELS.size(): if ore >= LEVELS[i][1]: l = i + 1
	return l

## Решение игрока: закупка/найм/строительство
func buy(id: String) -> void:
	var it: Dictionary = CAT.get(id, {})
	if it.is_empty(): return
	if level() < it.lvl: G.add_log("Развитие", "«%s» доступно с уровня %d" % [it.name, it.lvl], "bad"); return
	if id.begins_with("hire") and G.staff.people.size() + 2 > beds(): G.add_log("Развитие", "Нет свободных мест в городке — сначала нужны жилые модули", "bad"); return
	if G.balance < it.price * 0.3: G.add_log("Развитие", "Недостаточно средств для аванса по «%s»" % it.name, "bad"); return
	var o := {"id": id, "name": it.name, "stage": "Заявка", "docs": [], "t0": G.format_time()}
	orders.append(o)
	_run_order(o, it)

func _run_order(o: Dictionary, it: Dictionary) -> void:
	var dir := G.staff.by_position("Руководитель проекта", "day"); var sup := G.staff.by_position("Начальник отдела снабжения", "day")
	var req: Dictionary = G.docs.create("invest_request", {"fields": {"Предмет": it.name, "Обоснование": "развитие производства (уровень %d «%s»)" % [level(), LEVELS[level() - 1][0]], "Ориентировочная стоимость": "%s (условно)" % G.fmt_money(it.price)}})
	G.docs.sign(req, sup, "Инициатор"); G.docs.sign(req, dir, "Согласовал"); o.docs.append(req.no)
	if it.price > 0.0:
		o.stage = "Коммерческие предложения"
		await _days(1.0)
		var rows := []; var best := 0; var bp := INF
		for i in SUPPLIERS.size():
			var p: float = it.price * randf_range(0.95, 1.08); var d: int = int(it.days * randf_range(0.8, 1.3))
			rows.append([SUPPLIERS[i], "%s" % G.fmt_money(p), "%d сут." % d])
			if p < bp: bp = p; best = i
		var kp: Dictionary = G.docs.create("invest_offers", {"columns": ["Поставщик", "Цена", "Срок поставки"], "rows": rows, "fields": {"Предмет": it.name, "Выбран": SUPPLIERS[best] + " — минимальная цена"}})
		G.docs.sign(kp, sup, "Сравнил"); G.docs.sign(kp, dir, "Утвердил выбор"); o.docs.append(kp.no)
		o.stage = "Договор, аванс 30 %"
		var ct: Dictionary = G.docs.create("invest_contract", {"fields": {"Поставщик": SUPPLIERS[best], "Предмет": it.name, "Цена": "%s" % G.fmt_money(bp), "Оплата": "аванс 30 %, остаток после приёмки"}})
		G.docs.sign(ct, dir, "Подписал"); o.docs.append(ct.no)
		G.add_money("invest", -bp * 0.3, "Аванс: " + it.name)
		o.bp = bp
		o.stage = "Доставка"; o.due_m = G.minutes + (float(it.days) + float(it.build)) * 1440.0
		await _days(float(it.days))
		if int(it.build) > 0:
			o.stage = "Разгрузка и сборка"
			await _days(float(it.build))
		G.add_money("invest", -bp * 0.7, "Окончательный расчёт: " + it.name)
	else:
		o.stage = "Подбор персонала, медосмотр, вводный инструктаж"; o.due_m = G.minutes + float(it.days) * 1440.0
		await _days(float(it.days))
	_commission(o, it)

func _commission(o: Dictionary, it: Dictionary) -> void:
	var dir := G.staff.by_position("Руководитель проекта", "day")
	match o.id:
		"modules":
			beds_extra += 10
			var inf = G.world.get_node_or_null("Infrastructure")
			if inf: inf.add_living_block()                                # новый жилой блок появляется рядом с городком
		"rmu_post":
			rmu_posts += 1
			G.world.warehouse.build_post2()                               # пост с кран-балкой появляется во дворе РМУ
		"hire_driver":
			var unit := _unit_without_crew()
			o.hired = []
			for crew in ["А", "Б"]:
				var nm: String = G.staff._name(); o.hired.append([nm, unit, crew])
				G.staff._add(nm, "Водитель карьерного самосвала", crew, {"unit": unit}, "pit")
			G.staff.assign_heads()      # новым работникам — свои лица
			for v in G.world.vehicles:
				if v.number == unit and v.get("fault") != null and str(v.fault.get("name", "")) == "Нет экипажа": v.fault = null
		_:
			var no := ""
			if it.kind == "haul":   # сначала занимаются гаражные номера 719–724: для них в штате уже есть водители обеих бригад
				for cand in range(719, 725):
					if not G.world.vehicles.any(func(v): return is_instance_valid(v) and str(v.number) == str(cand)): no = str(cand); break
			if no == "":
				no = str(_next_no) if it.kind == "haul" else "%s-%d" % [it.kind.to_upper(), _next_no]
				_next_no += 1
			o.unit = no
			var s := Fleet.spec({"number": no, "kind": it.kind, "model": it.model, "capacity": 91.0, "base": "PARK"})
			G.world._spawn_one(s)
			for v in G.world.vehicles:
				if v.number == no and it.crew != "" and G.staff.by_unit(no, "А").is_empty(): v.fault = {"name": "Нет экипажа", "engine_off": true}
				elif v.number == no and G.world.get("shifts") and G.shift_info().kind != "handover":
					G.world.shifts._start_eo(v, G.shift_info().crew, false)   # новая машина: ежесменный осмотр сразу, иначе выезд запрещён до следующей смены
	var act: Dictionary = G.docs.create("invest_commission", {"fields": {"Объект": it.name, "Результат": "принят и введён в эксплуатацию", "Уровень предприятия": "%d — %s" % [level(), LEVELS[level() - 1][0]]}})
	G.docs.sign(act, G.staff.on_duty("Старший механик"), "Принял"); G.docs.sign(act, dir, "Утвердил"); o.docs.append(act.no)
	o.stage = "Введено в эксплуатацию"
	G.add_log("Развитие", "%s — введено в эксплуатацию (%s)" % [it.name, act.no], "good")

func _unit_without_crew() -> String:
	for v in G.world.vehicles:
		if v is HaulTruck and G.staff.by_unit(v.number, "А").is_empty(): return v.number
	return ""

func _days(d: float) -> void:
	await get_tree().create_timer(d * 86400.0 / maxf(1.0, float(G.world.args.get("investquick", "1"))), false).timeout

func render() -> String:
	var l := level()
	var t := "[b][color=#f4b400]Развитие предприятия[/color][/b]  (цены условные)\n\nУровень [b]%d — %s[/b]\n" % [l, LEVELS[l - 1][0]]
	if l < LEVELS.size(): t += "До уровня %d: добыть %d т руды (сейчас %d т)\n" % [l + 1, int(LEVELS[l][1]), int(G.world.mining.ore_t)]
	t += "Баланс: %s · мест в городке: %d (в т. ч. %d в новых модулях), занято %d · постов РМУ: %d\n\n[b]Каталог[/b]\n" % [G.fmt_money(G.balance), beds(), beds_extra, G.staff.people.size(), rmu_posts]
	for id in CAT:
		var it: Dictionary = CAT[id]
		var act := "[url=inv:%s]%s[/url]" % [id, "Нанять" if id.begins_with("hire") else "Купить"] if l >= it.lvl else "[color=#888888]с уровня %d[/color]" % it.lvl
		t += "• %s — %s · %s\n" % [it.name, G.fmt_money(it.price) if it.price > 0.0 else "без затрат на покупку (оклад по штатному расписанию)", act]
	if not orders.is_empty():
		t += "\n[b]Заказы и стройки[/b]\n"
		for o in orders.slice(maxi(0, orders.size() - 8)):
			t += "%s — %s %s\n" % [o.name, o.stage, " ".join(o.docs.map(func(n): return "[url=doc:%s]%s[/url]" % [n, n]))]
	return t

func to_dict() -> Dictionary: return {"orders": orders.duplicate(true), "beds_extra": beds_extra, "rmu_posts": rmu_posts, "next": _next_no}

## Восстановление из сохранения: введённая техника и нанятые люди возвращаются, незавершённые заказы продолжаются с того же этапа
func from_dict(d: Dictionary) -> void:
	beds_extra = int(d.get("beds_extra", 0)); rmu_posts = int(d.get("rmu_posts", 1)); _next_no = int(d.get("next", 725))
	orders = []
	for o in d.get("orders", []):
		if not (o is Dictionary) or not o.has("id"): continue
		orders.append(o)
		var it: Dictionary = CAT.get(o.id, {})
		if it.is_empty(): continue
		if o.stage == "Введено в эксплуатацию":
			if o.has("unit") and not G.world.vehicles.any(func(v): return is_instance_valid(v) and str(v.number) == str(o.unit)):
				G.world._spawn_one(Fleet.spec({"number": o.unit, "kind": it.kind, "model": it.model, "capacity": 91.0, "base": "PARK"}))
			for h in o.get("hired", []): G.staff._add(str(h[0]), "Водитель карьерного самосвала", str(h[2]), {"unit": str(h[1])}, "pit")
		elif o.has("due_m"):
			_resume(o, it)
		else:
			_run_order(o, it)      # заказ был на этапе заявки — оформляется заново
	if orders.any(func(o): return o.has("hired")): G.staff.assign_heads()
	if rmu_posts >= 2: G.world.warehouse.build_post2()                # пост РМУ, построенный до сохранения
	var inf2 = G.world.get_node_or_null("Infrastructure")
	if inf2:
		for i in beds_extra / 10: inf2.add_living_block()             # жилые блоки, построенные до сохранения
	var units: Array = orders.filter(func(o): return o.has("unit") and o.stage == "Введено в эксплуатацию").map(func(o): return str(o.unit))
	var going: int = orders.filter(func(o): return o.stage != "Введено в эксплуатацию").size()
	if not orders.is_empty(): G.add_log("Развитие", "Из сохранения: введённая техника %s, заказов в работе — %d" % [", ".join(units) if not units.is_empty() else "нет", going], "info")

func _resume(o: Dictionary, it: Dictionary) -> void:
	var left := maxf(0.0, (float(o.due_m) - G.minutes) / 1440.0)
	await _days(left)
	if o.has("bp"): G.add_money("invest", -float(o.bp) * 0.7, "Окончательный расчёт: " + it.name)
	_commission(o, it)
