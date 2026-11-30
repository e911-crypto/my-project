class_name SafetyAudit
extends Node
## Еженедельный (четверговый) обход по охране труда и промбезопасности:
## распоряжение о комиссии и закреплении участков → обход с фотофиксацией → фотоотчёты членов комиссии →
## планёрка 18:00 → протокол выявленных нарушений (сроки, ответственные, подписи об ознакомлении) →
## устранение в срок с протоколом устранения диспетчеру (фото «после») → при просрочке: объяснительная
## записка и проект приказа о наказании, новый срок.

## участок → [точка, ответственный за устранение (должность)]
const AREAS := {
	"Забой №1 (гор. −96)": [Vector3(-500, 0, -165), "Горный мастер"], "Забой №2 (гор. −36)": [Vector3(-675, 0, -305), "Горный мастер"],
	"Отвал вскрыши": [Vector3(-450, 0, -520), "Горный мастер"], "Линия готовности самосвалов": [Vector3(40, 0, 70), "Горный мастер"],
	"Стоянка спецтехники": [Vector3(118, 0, 50), "Старший механик"], "РМУ (посты ТО и ремонта)": [Vector3(150, 0, 76), "Старший механик"],
	"Склад ТМЦ и ГСМ": [Vector3(178, 0, 92), "Кладовщица ГСМ"], "АЗС карьерной техники": [Vector3(55, 0, 14), "Начальник отдела снабжения"],
	"Площадка временного хранения отходов": [Vector3(190, 0, 112), "Кладовщица ГСМ"], "Вахтовый городок": [Vector3(287, 0, 230), "Комендант вахтового городка"],
	"АБК и столовая": [Vector3(205, 0, 152), "Комендант вахтового городка"], "КПП и парковка": [Vector3(360, 0, 148), "Комендант вахтового городка"],
}
## [нарушение, тяжесть: 1 — высокая (срок 1 сут.), 2 — средняя (3 сут.), 3 — низкая (5 сут.)]
const CATALOG := {
	"common": [["Отсутствует огнетушитель / просрочена перезарядка", 1], ["Работник без СИЗ (каска, очки, светоотражающий жилет)", 1], ["Захламлён проход / эвакуационный выход", 2],
		["Отсутствует или повреждён предупреждающий знак", 2], ["Неисправное освещение рабочей зоны", 2], ["Курение в неустановленном месте (окурки)", 3], ["Отсутствует аптечка / просрочены медикаменты", 2]],
	"pit": [["Высота предохранительного вала на бровке менее 1/2 диаметра колеса", 1], ["Не обозначена зона работы экскаватора", 1], ["Неровности и ямы на технологической дороге", 2], ["Не выставлен знак ограничения скорости", 3]],
	"rmu": [["Розлив масла под техникой, нет поддона", 2], ["Не заземлён сварочный аппарат", 1], ["Неправильное хранение газовых баллонов (без цепей, рядом с ГСМ)", 1], ["Повреждена изоляция переносного кабеля", 1], ["Не установлены противооткатные упоры", 1]],
	"store": [["Нарушено раздельное хранение ГСМ и ТМЦ", 2], ["Нет журнала учёта / маркировки тары", 3], ["Переполнены контейнеры отходов", 2]],
	"camp": [["Не очищены от снега и наледи крыльца и дорожки", 2], ["Неисправен поддон для мойки обуви у выхода", 3], ["Перегружен удлинитель / самодельный обогреватель в комнате", 1], ["Не убраны урны и курилки", 3]],
}
const KIND := {"Забой №1 (гор. −96)": "pit", "Забой №2 (гор. −36)": "pit", "Отвал вскрыши": "pit", "Линия готовности самосвалов": "pit", "Стоянка спецтехники": "rmu",
	"РМУ (посты ТО и ремонта)": "rmu", "Склад ТМЦ и ГСМ": "store", "АЗС карьерной техники": "store", "Площадка временного хранения отходов": "store",
	"Вахтовый городок": "camp", "АБК и столовая": "camp", "КПП и парковка": "camp"}
const MEMBERS := ["Электромеханик", "Старший механик", "Горный мастер", "Механик 2-й категории", "Инженер по планированию и учету", "Автоэлектрик 5 разряда", "Мастер взрывных работ", "Начальник отдела снабжения"]

var items: Array = []        # замечания: {n, area, text, sev, resp(person), deadline_m, status, photo, protocol, fix_doc, expl, draft}
var protocols: Array = []
var penalties := {}          # id сотрудника → число наказаний
var done_days := {}
var _n := 0

func _ready() -> void:
	G.hour_passed.connect(_on_hour)

func _weekday() -> int:
	var d: Dictionary = G.date()
	return Time.get_datetime_dict_from_unix_time(Time.get_unix_time_from_datetime_dict({"year": d.year, "month": d.month + 1, "day": d.day, "hour": 12})).weekday   # 0 — вс, 4 — чт

func _on_hour(d: Dictionary) -> void:
	var key := "%d|%d" % [d.month, d.day]
	if _weekday() == 4 and d.hour == 8 and not done_days.has(key):
		done_days[key] = true; run(false)
	_check_deadlines()

func _p(pos: String) -> Dictionary:
	var p := G.staff.on_duty(pos)
	return p if not p.is_empty() else G.staff.by_position(pos, "day")

func _r(p: Dictionary) -> Dictionary: return {} if p.is_empty() else {"name": p.name, "position": p.position}

## Полный цикл обхода (quick — ускоренно для проверки)
func run(quick: bool) -> void:
	var chair := _p("Инженер по охране труда и промбезопасности"); var secr := _p("Горный диспетчер")
	var members := []
	for pos in MEMBERS:
		var m := _p(pos)
		if not m.is_empty() and not members.any(func(x): return x.id == m.id): members.append(m)
	var areas: Array = AREAS.keys()
	var assign := {}   # участок → член комиссии
	for i in areas.size(): assign[areas[i]] = members[i % members.size()] if not members.is_empty() else chair
	var rows := []
	for a in areas: rows.append([a, G.staff.short(assign[a]), assign[a].position, AREAS[a][1]])
	var order: Dictionary = G.docs.create("tb_commission", {"responsible": _r(chair), "columns": ["Участок проверки", "Член комиссии", "Должность", "Ответственный за участок"], "rows": rows,
		"fields": {"Основание": "еженедельный (четверговый) обход по ОТ и ПБ", "Председатель комиссии": "%s, %s" % [chair.get("name", "—"), chair.get("position", "")], "Секретарь": "%s, горный диспетчер" % secr.get("name", "—"),
			"Время обхода": "10:00–17:00", "Планёрка": "18:00, АБК (доклад каждого члена комиссии с фотоотчётом)"}})
	G.docs.sign(order, G.staff.by_position("Руководитель проекта", "day"), "Утвердил"); G.docs.sign(order, chair, "Председатель")
	for m in members: G.docs.sign(order, m, "Ознакомлен")
	G.add_log("Охрана труда", "Четверговый обход ТБ: комиссия %d чел., %d участков (%s)" % [members.size() + 1, areas.size(), order.no], "info")
	if not quick:
		while G.hour_f() < 10.0: await get_tree().create_timer(300.0, false).timeout
	# обход: каждый член комиссии на своих участках, фотофиксация нарушений
	var found := []   # [area, text, sev, photo, member]
	var by_member := {}
	for a in areas:
		var m: Dictionary = assign[a]
		var dil: float = m.get("diligence", 0.7)
		var cand: Array = CATALOG.common + CATALOG[KIND[a]]
		var n := 0
		for v in cand:
			if n >= 2: break
			if randf() < 0.07 + 0.12 * dil:
				n += 1
				found.append([a, v[0], v[1], _photo(a, found.size() + 1), m])
		await get_tree().create_timer(60.0 if quick else 1500.0, false).timeout
	for f in found:
		if not by_member.has(f[4].id): by_member[f[4].id] = {"m": f[4], "rows": [], "photos": []}
		by_member[f[4].id].rows.append([f[0], f[1], ["", "высокая", "средняя", "низкая"][f[2]]]); by_member[f[4].id].photos.append(f[3])
	var reports := []
	for id in by_member:
		var bm: Dictionary = by_member[id]
		var rep: Dictionary = G.docs.create("tb_member_report", {"responsible": _r(bm.m), "links": [order.no], "columns": ["Участок", "Выявленное нарушение", "Тяжесть"], "rows": bm.rows,
			"fields": {"Член комиссии": "%s, %s" % [bm.m.name, bm.m.position], "Фотофиксация": "%d снимк." % bm.photos.size()}})
		rep["photos"] = bm.photos; G.docs.sign(rep, bm.m, "Член комиссии"); reports.append(rep.no)
	# планёрка 18:00
	if not quick:
		while G.hour_f() < 18.0: await get_tree().create_timer(300.0, false).timeout
	G.add_log("Охрана труда", "Планёрка 18:00 (АБК): доклады членов комиссии, выявлено нарушений: %d" % found.size(), "warn" if found.size() > 0 else "good")
	await get_tree().create_timer(60.0 if quick else 1800.0, false).timeout
	var prow := []; var resp_people := {}; var photos := []
	var proto: Dictionary = G.docs.create("tb_protocol", {"responsible": _r(secr), "links": [order.no] + reports, "columns": ["№", "Участок", "Нарушение", "Фото", "Ответственный", "Срок устранения"], "rows": [],
		"fields": {"Обход": "четверговый, %02d.%02d" % [G.date().day, G.date().month + 1], "Комиссия": "председатель %s; членов — %d" % [G.staff.short(chair), members.size()], "Выявлено нарушений": str(found.size()),
			"Порядок": "ответственные устраняют нарушения в указанный срок и направляют диспетчеру протокол устранения с фотофиксацией; при неустранении — объяснительная записка и проект приказа о наказании"}})
	for f in found:
		_n += 1
		var resp := _p(AREAS[f[0]][1])
		var days: int = [0, 1, 3, 5][f[2]]
		var it := {"n": _n, "area": f[0], "text": f[1], "sev": f[2], "resp": resp, "deadline_m": G.minutes + days * 1440.0 * (0.05 if quick else 1.0), "deadline_s": "", "status": "Выдано", "photo": f[3], "protocol": proto.no, "fix_doc": "", "expl": "", "draft": "", "ext": 0}
		var dd: Dictionary = G.date_at(it.deadline_m); it.deadline_s = "%02d.%02d %02d:00" % [dd.day, dd.month + 1, int(dd.hour_f)]
		items.append(it); photos.append(f[3])
		proto.rows.append([str(_n), f[0], f[1], "Фото %d" % photos.size(), "%s, %s" % [G.staff.short(resp), resp.get("position", "")], it.deadline_s])
		resp_people[resp.get("id", 0)] = resp
		_fix_later(it, quick)
	proto["photos"] = photos
	G.docs.sign(proto, secr, "Составил (диспетчер)"); G.docs.sign(proto, chair, "Председатель комиссии")
	for id in resp_people: G.docs.sign(proto, resp_people[id], "Ознакомлен, срок принят")
	protocols.append(proto.no)
	G.add_log("Диспетчер", "Протокол четвергового обхода %s: %d нарушений, ответственные ознакомлены под подпись" % [proto.no, found.size()], "info")

func _photo(area: String, i: int) -> String:
	var p: Vector3 = AREAS[area][0]; p.y = G.world.terrain.height_at(p.x, p.z) + 1.5
	var from := p + Vector3(9, 4, 7)
	var path := "user://photos/tb_%d_%d_%d.png" % [G.date().day, _n + i, randi() % 1000]
	if DisplayServer.get_name() == "headless" or G.world.faults == null:
		G.photo_queue.append({"path": path, "unit": "", "xform": "", "target": var_to_str(p), "from": var_to_str(from)}); return path
	G.world.faults.photo._snap(p, from, path)
	return path

## Ответственный устраняет нарушение (успеет ли в срок — по характеру)
func _fix_later(it: Dictionary, quick: bool) -> void:
	var p: Dictionary = it.resp
	var ok_p: float = clampf(0.55 + 0.4 * p.get("diligence", 0.7) - 0.25 * p.get("cunning", 0.3) + float(p.get("mood", 0.0)) * 0.1, 0.1, 0.97)
	var window: float = it.deadline_m - G.minutes
	if randf() < ok_p:
		await get_tree().create_timer(randf_range(0.2, 0.9) * window * 60.0, false).timeout
		_fixed(it)

func _fixed(it: Dictionary) -> void:
	if it.status == "Устранено": return
	var after := _photo(it.area, 0)
	var d: Dictionary = G.docs.create("tb_fix_report", {"responsible": _r(it.resp), "links": [it.protocol] + ([it.expl] if it.expl != "" else []),
		"fields": {"Протокол обхода": it.protocol, "Пункт": "№%d" % it.n, "Участок": it.area, "Нарушение": it.text, "Срок": it.deadline_s, "Устранено": G.format_time() + (" (с нарушением срока)" if G.minutes > it.deadline_m else " (в срок)"),
			"Выполненные мероприятия": "нарушение устранено, проведён инструктаж персонала участка", "Фото после устранения": "прилагается"}})
	d["photos"] = [after]
	G.docs.sign(d, it.resp, "Ответственный"); G.docs.sign(d, _p("Горный диспетчер"), "Принял (диспетчер)")
	it.status = "Устранено"; it.fix_doc = d.no
	G.add_log("Охрана труда", "Пункт №%d (%s) устранён — %s" % [it.n, it.area, d.no], "good")

## Контроль сроков: просрочка → объяснительная, проект приказа о наказании, новый срок 2 сут.
func _check_deadlines() -> void:
	for it in items:
		if it.status == "Устранено" or G.minutes < it.deadline_m: continue
		var p: Dictionary = it.resp
		var reasons := ["не поступили необходимые материалы со склада", "был задействован на аварийном ремонте техники", "недосмотр с моей стороны, нарушение будет устранено", "не хватило персонала в смену"]
		var why: String = reasons[0 if p.get("cunning", 0.3) > 0.5 else (1 if p.get("diligence", 0.7) > 0.7 else 2)]
		if p.get("temper", 0.0) > 0.7: why = "замечание считаю необоснованным: материалы не выданы, людей не дали, а спрашивают с меня"   # вспыльчивый — перекладывает вину
		var ex: Dictionary = G.docs.create("tb_explanation", {"responsible": _r(p), "links": [it.protocol],
			"text": "Я, %s, %s, не устранил(а) в установленный срок (%s) нарушение п.№%d протокола %s («%s», участок «%s»), так как %s. Обязуюсь устранить в течение 2 суток." % [p.get("name", "—"), str(p.get("position", "")).to_lower(), it.deadline_s, it.n, it.protocol, it.text, it.area, why]})
		G.docs.sign(ex, p, "Объяснительную составил")
		if not (p.get("phrases", []) as Array).is_empty(): G.add_log(G.staff.short(p), "«%s»" % p.phrases[randi() % p.phrases.size()], "bad")
		var cnt: int = penalties.get(p.get("id", 0), 0) + 1; penalties[p.get("id", 0)] = cnt
		var measure: String = ["замечание", "выговор, лишение премии на 25 %", "выговор, лишение премии на 50 %"][mini(cnt - 1, 2)]
		var dr: Dictionary = G.docs.create("tb_penalty_draft", {"responsible": _r(_p("Инженер по охране труда и промбезопасности")), "links": [it.protocol, ex.no],
			"fields": {"Работник": "%s, %s" % [p.get("name", "—"), p.get("position", "")], "Нарушение": "неустранение в срок замечания п.№%d протокола %s («%s»)" % [it.n, it.protocol, it.text],
				"Мера дисциплинарного взыскания": measure + (" (повторно, %d-й случай)" % cnt if cnt > 1 else ""), "Новый срок устранения": "2 суток", "Основание": "протокол обхода, объяснительная %s" % ex.no}, "status": "Проект — на утверждение директору"})
		G.docs.sign(dr, _p("Инженер по охране труда и промбезопасности"), "Подготовил"); G.docs.sign(dr, p, "С проектом ознакомлен")
		it.expl = ex.no; it.draft = dr.no; it.ext += 1; it.status = "Просрочено (приказ)"
		it.deadline_m = G.minutes + 2.0 * 1440.0
		var dd: Dictionary = G.date_at(it.deadline_m); it.deadline_s = "%02d.%02d %02d:00" % [dd.day, dd.month + 1, int(dd.hour_f)]
		G.add_log("Охрана труда", "Пункт №%d не устранён в срок: объяснительная %s, проект приказа %s (%s)" % [it.n, ex.no, dr.no, G.staff.short(p)], "bad")
		_fix_later(it, false)

func render() -> String:
	var t := "[b][color=#f4b400]Охрана труда · четверговый обход[/color][/b]\n\n"
	if protocols.is_empty(): t += "Обходов ещё не было (каждый четверг: комиссия 10:00–17:00, планёрка 18:00).\n"
	for pn in protocols.slice(maxi(0, protocols.size() - 3)): t += "Протокол [url=doc:%s]%s[/url]\n" % [pn, pn]
	t += "\n[b]Замечания[/b]\n"
	for it in items.slice(maxi(0, items.size() - 30)):
		var col := "#8ee0b0" if it.status == "Устранено" else ("#ff8a80" if it.status.begins_with("Просрочено") else "#ffe082")
		t += "№%d %s — %s · отв. %s · срок %s · [color=%s]%s[/color]" % [it.n, it.area, it.text, G.staff.short(it.resp), it.deadline_s, col, it.status]
		for k in ["fix_doc", "expl", "draft"]:
			if it[k] != "": t += " [url=doc:%s]%s[/url]" % [it[k], it[k]]
		t += "\n"
	return t

func to_dict() -> Dictionary: return {"items": items.duplicate(true), "protocols": protocols, "penalties": penalties, "n": _n}
func from_dict(d: Dictionary) -> void:
	items = d.get("items", []).filter(func(i): return i is Dictionary and i.has("deadline_m"))
	protocols = d.get("protocols", protocols); penalties = d.get("penalties", penalties); _n = int(d.get("n", _n))
