class_name MaintenanceService
extends Node
## Цикл ТО со сквозным учётом материалов (п. 77): график ТО → заявка сервиса → требование → выдача кладовщиком
## (физически: стеллаж → зона комплектации → склад РМУ) → внутреннее перемещение → проведение ТО у машины
## (слив, заливка, замена фильтров) → акт ТО → списание только фактически использованного → возврат остатков →
## отходы в маркированные контейнеры и ёмкость отработанного масла → архив в паспорте машины.
## Нормативный перечень — только из графика ТО пользователя (game/data/to_norms.json).

var norms := {}          # model → {filters, oils}
var norm_history: Array = []
var cycles: Array = []   # активные и завершённые циклы ТО
var waste := {}          # категория → {title, unit, cap, cur, history}
var passports := {}      # бортовой № → {model, to_history: [...]}
var wh: Warehouse
var storekeeper: Warehouse.Worker
var mechanics: Array = []
var busy_store := false
var _next_id := 1
var _pickup := {}        # категория → время вывоза (минуты)

const SUPPLY_DAY := 5    # плановая ежемесячная поставка ТМЦ (п. 14 ТЗ: снабжение раз в месяц)
const WASTE_CATS := [
	["oil_filters", "Конт. №1 — отработанные масляные и гидравлические фильтры", "шт", 120.0, Color(0.55, 0.3, 0.1)],
	["fuel_filters", "Конт. №2 — отработанные топливные фильтры", "шт", 80.0, Color(0.6, 0.15, 0.1)],
	["air_filters", "Конт. №3 — отработанные воздушные фильтры", "шт", 60.0, Color(0.25, 0.4, 0.6)],
	["rti", "Конт. №4 — РТИ: уплотнительные и опорные кольца, сетки", "шт", 300.0, Color(0.3, 0.3, 0.3)],
	["used_oil", "Ёмкость отработанного масла 5 м³", "л", 5000.0, Color(0.2, 0.2, 0.2)],
]

func setup(warehouse: Warehouse) -> void:
	wh = warehouse
	var data: Dictionary = G.load_json("res://data/to_norms.json")
	norms = data.get("models", {})
	for n in data.get("notes", []): G.add_log("РМУ", "Норматив требует уточнения: " + str(n), "warn")
	_register_items(data.get("oils", {}))
	for i in WASTE_CATS.size():
		var c: Array = WASTE_CATS[i]
		waste[c[0]] = {"title": c[1], "unit": c[2], "cap": c[3], "cur": 0.0, "history": []}
	wh.setup(G.inv)
	for i in WASTE_CATS.size():
		var c: Array = WASTE_CATS[i]
		wh.add_container(c[0], c[1], i, c[4], c[0] == "used_oil")
	_update_waste_vis()
	# персонал: кладовщик и слесари дежурной бригады
	storekeeper = Warehouse.Worker.new(G.staff.on_duty("Кладовщица ГСМ"), Color(0.1, 0.45, 0.85), Color(0.95, 0.95, 0.95))
	wh.add_child(storekeeper); storekeeper.position = wh.pick_point
	var sl := G.staff.people.filter(func(p): return p.position.begins_with("Слесарь") and p.crew == G.shift_info().crew) if G.shift_info().crew != "" else []
	if sl.is_empty(): sl = G.staff.people.filter(func(p): return p.position.begins_with("Слесарь")).slice(0, 2)
	for i in 2:
		var w := Warehouse.Worker.new(sl[i % sl.size()], Color(1.0, 0.45, 0.0), Color(1.0, 0.85, 0.1))
		wh.add_child(w); w.position = wh.rmu_point + Vector3(i * 1.2, 0, -1.5); mechanics.append(w)
	if G.inv.items.size() > 0 and G.inv.moves.is_empty(): _initial_stock()
	G.hour_passed.connect(_on_hour)
	call_deferred("_on_hour", G.date())

## Номенклатура склада — из графика (каталожные номера, наименования, единицы, цены)
func _register_items(oils: Dictionary) -> void:
	for m in norms:
		for f in norms[m].filters:
			G.inv.add_item(f.catNo, {"cat": f.catNo, "name": f.name, "unit": f.unit, "kind": "filter", "price": float(f.price), "min": 0.0})
		for o in norms[m].oils:
			var key: String = "OIL:" + o.short
			var od: Dictionary = oils.get(o.short, {})
			G.inv.add_item(key, {"cat": "—", "name": od.get("name", o.oil), "unit": od.get("unit", "л"), "kind": "grease" if od.get("unit", "") == "кг" else "oil", "price": float(od.get("price", 0.0)), "short": o.short, "min": 0.0})

## Перечень материалов на конкретный вид ТО конкретной модели (без переноса между видами ТО)
func need_for(model: String, to_code: String) -> Array:
	var res := []
	var n: Dictionary = norms.get(model, {})
	if n.is_empty(): return res
	var agg := {}
	for f in n.filters:
		var q = f.perTO.get(to_code)
		if q == null: continue
		if not agg.has(f.catNo): agg[f.catNo] = {"key": f.catNo, "catNo": f.catNo, "name": f.name, "unit": f.unit, "qty": 0.0, "kind": "filter", "lines": []}
		agg[f.catNo].qty += float(q); agg[f.catNo].lines.append(f.name)
	for o in n.oils:
		var v := float(o.perTO.get(to_code, 0))
		if v <= 0.0: continue
		var key: String = "OIL:" + o.short
		if not agg.has(key): agg[key] = {"key": key, "catNo": "—", "name": G.inv.items[key].name, "unit": G.inv.items[key].unit, "qty": 0.0, "kind": "oil", "lines": [], "replace": 0.0}
		agg[key].qty += v; agg[key].lines.append("%s (%s, %s)" % [o.node, o.kind, _fmt(v)])
		if o.kind == "замена": agg[key].replace += v
	for k in agg: res.append(agg[k])
	return res

## Стартовые остатки: инвентаризация на начало месяца = потребность декабря по графику ТО (без запаса)
func _initial_stock() -> void:
	var need := {}
	for u in G.schedule.get("units", []):
		for e in u.events:
			if not str(e.code).begins_with("ТО"): continue
			for it in need_for(u.model, e.code): need[it.key] = need.get(it.key, 0.0) + it.qty
	var doc: Dictionary = G.docs.create("receipt_note", {"fields": {"Основание": "Инвентаризация на начало периода (потребность декабря по графику ТО)"}, "columns": ["Кат. №", "Наименование", "Ед.", "Кол-во", "Место хранения"]})
	for key in need:
		var it: Dictionary = G.inv.items[key]
		var q: float = need[key] if it.kind == "filter" else ceil(need[key] / 208.0) * 208.0 if it.unit == "л" else ceil(need[key])
		G.inv.set_initial(key, q, doc.no)
		it.min = 0.0
		G.docs.add_row(doc, [it.cat, it.name, it.unit, _fmt(q), Inventory.LOCS[G.inv.home(key)]])
	_rmu_stock(doc)
	G.docs.sign(doc, G.staff.on_duty("Кладовщица ГСМ"), "Кладовщица ГСМ")
	G.inv.changed.emit()

## Оперативный запас РМУ на внеплановый ремонт: по каждой позиции — от половины до полутора комплектов самого малого ТО,
## не больше, чем помещается в ячейку стеллажа (12 фильтров) и на поддон канистр
func _rmu_stock(doc: Dictionary) -> void:
	var one := {}
	for m in norms:
		for f in norms[m].filters:
			for c in f.perTO:
				var q := float(f.perTO[c]) if f.perTO[c] != null else 0.0
				if q > 0.0: one[f.catNo] = minf(one.get(f.catNo, INF), q)
	var r := RandomNumberGenerator.new(); r.seed = 98140
	for key in G.inv.items:
		var it: Dictionary = G.inv.items[key]; var q := 0.0
		if it.kind == "filter": q = clampf(roundf(float(one.get(key, 1.0)) * r.randf_range(1.0, 3.2)), 1.0, 11.0) if r.randf() < 0.86 else 0.0
		else: q = Warehouse.CANISTER * r.randi_range(3, 8)
		if q <= 0.0: continue
		G.inv.set_initial_at("rmu", key, q, doc.no)
		G.docs.add_row(doc, [it.cat, it.name, it.unit, _fmt(q), Inventory.LOCS.rmu])

static func _fmt(v: float) -> String:
	return str(int(v)) if absf(v - round(v)) < 0.01 else "%.2f" % v

func _vehicle(board: String):
	for v in G.world.vehicles: if v.number == board: return v
	return null

# ---------------------------------------------------------------------------------------------
func _on_hour(d: Dictionary) -> void:
	# график ТО пользователя (дни месяца) применяется к текущему месяцу
	# плановая ежемесячная поставка по заказам
	for o in G.inv.orders:
		if o.status == "Заказано" and G.minutes >= o.eta_m:
			o.status = "Поставлено"
			var pn: Dictionary = G.docs.create("receipt_note", {"fields": {"Основание": "Заказ " + o.doc, "Поставщик": "Плановая поставка ТМЦ"}, "columns": ["Наименование", "Ед.", "Кол-во"], "rows": [[G.inv.items[o.key].name, G.inv.items[o.key].unit, _fmt(o.qty)]]})
			G.inv.receive(o.key, o.qty, pn.no); G.docs.sign(pn, G.staff.on_duty("Кладовщица ГСМ"), "Принял")
	# заявки на ТО: за сутки до даты ТО (08:00) или сразу, если срок уже наступил
	for u in G.schedule.get("units", []):
		var board: String = u.board if u.board else ""
		if board == "": continue
		for e in u.events:
			if not str(e.code).begins_with("ТО"): continue
			var id := "%s|%s|%d|%d" % [board, e.code, int(e.day), d.month]
			if cycles.any(func(c): return c.id == id): continue
			if d.day >= int(e.day) - 1 and d.hour >= 8 or d.day >= int(e.day):
				_start_cycle(u, e, id)
	for cat in _pickup.keys():
		if G.minutes >= _pickup[cat]: _waste_transfer(cat); _pickup.erase(cat)

func _start_cycle(u: Dictionary, e: Dictionary, id: String) -> void:
	var need := need_for(u.model, e.code)
	var c := {"id": id, "n": _next_id, "board": u.board, "model": u.model, "to": e.code, "to_name": e.name, "day": int(e.day), "hours": float(e.hours),
		"need": need, "stage": "Заявка", "field": e.get("field", false), "forced": e.get("field", false), "docs": {}, "issued": {}, "used": {}, "returned": {}, "short": {}, "log": []}
	_next_id += 1
	cycles.append(c)
	var mech := G.staff.on_duty("Механик 2-й категории")
	var rows := []
	for it in need: rows.append([it.catNo, it.name, it.unit, _fmt(it.qty), "; ".join(it.lines)])
	var req: Dictionary = G.docs.create("to_service_request", {"unit": u.board, "responsible": _resp(mech), "fields": {"Вид ТО": e.name, "Модель": u.model, "Дата ТО": "%02d.12.2026" % int(e.day), "Основание": "График ТО и ППР, декабрь 2026"}, "columns": ["Кат. №", "Наименование", "Ед.", "Норма", "Назначение по графику"], "rows": rows})
	G.docs.sign(req, mech, "Ответственный механик")
	c.docs.request = req.no
	# требование кладовщику + резерв
	var trows := []
	for it in need:
		if str(G.world.args.get("shortage", "")) == str(c.board) and need.find(it) == 0:      # отладка (--shortage=номер): первой позиции нет на складе
			G.inv.write_off(it.key, G.inv.home(it.key), G.inv.available(it.key), "проверка нехватки")
		var r := G.inv.reserve(it.key, it.qty)
		it.reserved = r
		if r + 1e-6 < it.qty: c.short[it.key] = it.qty - r
		trows.append([it.catNo, it.name, it.unit, _fmt(it.qty), "", ""])
	var trb: Dictionary = G.docs.create("material_requisition", {"unit": u.board, "responsible": _resp(mech), "fields": {"Предприятие": Documents.ORG, "Подразделение": "РМУ", "Вид ТО": e.name, "Машина": "%s №%s" % [u.model, u.board], "Основание выдачи": "Заявка " + req.no, "Кладовщица ГСМ": G.staff.short(G.staff.on_duty("Кладовщица ГСМ"))}, "columns": ["Кат. №", "Наименование", "Ед.", "Затребовано", "Выдано", "Партия"], "rows": trows, "links": [req.no], "status": "Передано кладовщику"})
	G.docs.sign(trb, mech, "Затребовал")
	c.docs.requisition = trb.no; c.trb = trb
	G.add_log("РМУ", "%s №%s: сформированы заявка %s и требование %s на материалы (%d поз.)" % [e.name, u.board, req.no, trb.no, need.size()], "info")
	if not c.short.is_empty(): _shortage(c)
	_issue(c)

func _resp(p: Dictionary) -> Dictionary:
	return {"name": G.staff.short(p), "position": p.get("position", "")} if not p.is_empty() else {}

## Нехватка: уведомление, заявка на закупку, срок поставки (плановая поставка следующего месяца)
func _shortage(c: Dictionary) -> void:
	var rows := []
	for key in c.short:
		var it: Dictionary = G.inv.items[key]
		rows.append([it.cat, it.name, it.unit, _fmt(c.short[key]), _fmt(G.inv.on_order(key))])
	var un: Dictionary = G.docs.create("shortage_notice", {"unit": c.board, "fields": {"ТО": "%s №%s, %02d.12" % [c.to_name, c.board, c.day], "Требование": c.docs.requisition}, "columns": ["Кат. №", "Наименование", "Ед.", "Не хватает", "Уже заказано"], "rows": rows, "status": "ТО под угрозой срыва"})
	var eta: float = (31 - G.date().day + SUPPLY_DAY) * 1440.0 + G.minutes   # поставка 5-го числа следующего месяца
	var zz: Dictionary = G.docs.create("purchase_request", {"fields": {"Причина": "Нехватка под " + c.docs.requisition, "Ожидаемая поставка": "%02d.01.2027 (плановая поставка)" % SUPPLY_DAY}, "columns": ["Кат. №", "Наименование", "Ед.", "Кол-во"], "rows": rows.map(func(r): return [r[0], r[1], r[2], r[3]]), "links": [un.no]})
	for key in c.short: G.inv.order(key, c.short[key], eta, zz.no)
	G.docs.sign(zz, G.staff.on_duty("Кладовщица ГСМ"), "Кладовщица ГСМ")
	G.add_log("Склад", "Нехватка материалов на %s №%s (%d поз.) — уведомление %s, заявка на закупку %s" % [c.to_name, c.board, c.short.size(), un.no, zz.no], "warn")

## Выдача: кладовщик физически комплектует заказ (стеллаж → стол комплектации → склад РМУ)
func _issue(c: Dictionary) -> void:
	while busy_store: await get_tree().create_timer(1.0, false).timeout
	busy_store = true
	c.stage = "Комплектация на складе"
	var sk := storekeeper
	var picked := []
	for it in c.need:
		var q: float = it.get("reserved", 0.0)
		if q <= 0.0: continue
		var s: Dictionary = wh.slots[it.key]
		var way: Array = wh.store_path(s.take)
		await sk.walk_path(way)
		await sk.work(40.0)
		sk.hold(s.mm_rmu.multimesh.mesh)                     # масла — канистрой 20 л, а не бочкой
		way.reverse(); await sk.walk_path(way.slice(1) + [wh.pick_point])
		sk.hold(null)
		picked.append(it)
	# документ выдачи и внутреннее перемещение: склад ТМЦ/ГСМ → склад РМУ
	var issue_rows := []; var move_rows := []
	var vp: Dictionary = G.docs.create("internal_move", {"unit": c.board, "fields": {"Отправитель": "Склад ТМЦ и ГСМ", "Получатель": "РМУ — %s №%s, %s" % [c.model, c.board, c.to_name], "Требование": c.docs.requisition, "Номер ТО": c.to_name}, "columns": ["Наименование", "Ед.", "Кол-во", "Откуда", "Куда"], "links": [c.docs.requisition]})
	for it in picked:
		var q: float = it.reserved
		G.inv.unreserve(it.key, q)
		if G.inv.move(it.key, G.inv.home(it.key), "rmu", q, vp.no, "Выдача в РМУ"):
			c.issued[it.key] = q
			move_rows.append([it.name, it.unit, _fmt(q), Inventory.LOCS[G.inv.home(it.key)], Inventory.LOCS.rmu])
	for row in c.trb.rows:
		for it in c.need:
			if it.catNo == row[0] and it.name == row[1]: row[4] = _fmt(c.issued.get(it.key, 0.0)); row[5] = "партия %s" % G.date().day
	vp.rows = move_rows
	var rn: Dictionary = G.docs.create("issue_note", {"unit": c.board, "fields": {"Требование": c.docs.requisition, "Получатель": "РМУ"}, "columns": ["Наименование", "Ед.", "Выдано"], "rows": move_rows.map(func(r): return [r[0], r[1], r[2]]), "links": [c.docs.requisition, vp.no]})
	G.docs.sign(rn, sk.person, "Отпустил"); G.docs.sign(vp, sk.person, "Передал")
	G.docs.sign(vp, G.staff.on_duty("Механик 2-й категории"), "Принял")
	c.trb.status = "Выдано" if c.short.is_empty() else "Выдано частично"
	c.docs.issue = rn.no; c.docs.move = vp.no
	await sk.walk_path(wh.route_store_to_rmu())    # передача комплекта в РМУ — через ворота склада и проём бокса
	await sk.work(30.0)
	await sk.walk_path(wh.route_rmu_to_store())
	busy_store = false
	c.stage = "Материалы в РМУ, ожидание ТО"
	G.add_log("Склад", "Кладовщик %s выдал материалы по %s (%s), перемещение %s → РМУ" % [G.staff.short(sk.person), c.docs.requisition, rn.no, vp.no], "info")
	_service(c)

## Проведение ТО у машины: вызов на пост ТО, слив/заливка, замена фильтров, отходы
func _service(c: Dictionary) -> void:
	# ожидание даты и начала дневной смены
	while not (G.date().day >= c.day and G.hour_f() >= 8.5 and G.hour_f() < 18.0): await get_tree().create_timer(2.0, false).timeout
	var v = _vehicle(c.board)
	if v == null or not v.is_inside_tree():
		c.stage = "Отложено: машина не на линии"; return
	# пост РМУ занят другой машиной (или машина не может прибыть на базу) — ТО в полевых условиях: ПМУ + ПРМ
	# занятые посты РМУ: машины, вызванные на пост или стоящие на ТО (полевое ТО постов не занимает)
	var used_posts: Array = cycles.filter(func(o): return o != c and int(o.get("post", 0)) > 0 and o.stage != "Завершено" and not str(o.stage).begins_with("Отложено")).map(func(o): return int(o.post))
	var posts: int = G.world.development.rmu_posts if G.world.get("development") else 1
	var field: bool = c.get("field", false) or used_posts.size() >= posts
	c["field"] = field
	c["post"] = 0 if field else (1 if not (1 in used_posts) else 2)
	if c.post == 2 and v is WheeledVehicle:   # второй пост с кран-балкой (развитие предприятия)
		v.service_node = "RMB_YARD"; v.service_spot = G.world.warehouse.bay2
	if field and v is WheeledVehicle:
		c.stage = "Полевое ТО: выезд ПРМ и ПМУ (погрузчик)"
		G.world.field.prepare_to(c)
		v.service_node = G.world.roads.nearest_node(FieldService.SPOT); v.service_spot = FieldService.SPOT
	c.stage = "Вызов машины на пост ТО" if not field else "Полевое ТО: машина следует на площадку в карьере"
	v.service = true
	while not v.get("at_service"): await get_tree().create_timer(1.0, false).timeout
	if field: await G.world.field.wash(c, v)
	c.stage = "ТО выполняется" + (" (полевые условия)" if field else "")
	var crew := mechanics
	var pick: Vector3 = G.world.field.prm_pick() if field else wh.rmu_point
	if field:   # механики прибыли на ПРМ
		for m in crew: m.position = pick + Vector3(crew.find(m) * 1.2, 0, 1.5)
	var used := {}; var removed := []; var drained := 0.0
	var explain := []
	for it in c.need:
		var q: float = c.issued.get(it.key, 0.0)
		if q <= 0.0: continue
		var s: Dictionary = wh.slots[it.key]
		var m: Warehouse.Worker = crew[c.need.find(it) % crew.size()]
		await m.walk_to(pick)
		m.hold(s.mm_rmu.multimesh.mesh)
		await m.walk_to(v.global_position + v.global_transform.basis.x * (3.6 if crew.find(m) == 0 else -3.6))
		m.hold(null)
		if field: G.world.ev_shot("fieldto", m.global_position, m.rotation.y)   # отладка: кадр работы механика на полевом ТО
		var fact := q
		if it.kind == "oil":
			var rep: float = it.get("replace", 0.0)
			drained += minf(rep, q)                                 # слив старого масла в объёме заменяемых узлов
			var top_up := q - rep
			if top_up > 0.0:
				# долив по фактическому уровню: не больше нормы, зависит от состояния узлов
				var k := clampf(0.55 + 0.45 * randf(), 0.0, 1.0)
				fact = rep + snappedf(top_up * k, 0.5)
				if fact < q - 0.01: explain.append("%s: долито %s %s при норме %s — по фактическому уровню" % [it.name, _fmt(fact - rep), it.unit, _fmt(top_up)])
			await m.work((60.0 + q * 0.5) * G.world.shifts.crew_k(c.board) * G.world.shifts.helper_k(""))
		else:
			await m.work(30.0 * q * G.world.shifts.crew_k(c.board) * G.world.shifts.helper_k(""))
			for i in int(q): removed.append(it)
		used[it.key] = fact
	if field:
		for m in crew: await m.walk_to(pick + Vector3(crew.find(m) * 1.2, 0, 1.5))
		G.world.field.finish_to(c)
		for m in crew: m.position = wh.rmu_point + Vector3(crew.find(m) * 1.2, 0, -1.5)
		var fa: Dictionary = G.docs.create("field_to_act", {"unit": c.board, "fields": {"Вид ТО": c.to_name, "Место": "площадка полевого ТО, дно карьера (гор. −96)",
			"Причина проведения в полевых условиях": "пост ТО РМУ занят" if not c.get("forced", false) else "распоряжение механика",
			"Мойка": "ПМУ-1 (буксировка погрузчиком ZL50G-1), расход воды %.1f м³" % c.get("wash_m3", 0.0), "Мастерская": "ПРМ (УРАЛ с КМУ)",
			"Меры экологической безопасности": "поддоны под сливом масла, сбор отходов в ёмкости ПРМ, вывоз на площадку отходов"}})
		G.docs.sign(fa, G.staff.on_duty("Механик 2-й категории"), "Механик")
		c.docs["field"] = fa.no
	else:
		for m in crew: await m.walk_to(wh.rmu_point + Vector3(crew.find(m) * 1.2, 0, -1.5))
	c.used = used
	if ConditionMonitor.is_major(c.to): await ConditionMonitor.run(c, v, get_tree())   # мониторинг техсостояния при крупном ТО (ППР)
	_finish(c, v, removed, drained, explain)

## Карта технического обслуживания: операции по виду ТО с исполнителями и отметками о выполнении
const TO_OPS := ["Мойка машины перед ТО", "Внешний осмотр: течи, крепления, повреждения", "Проверка натяжения и состояния приводных ремней",
	"Смазка шарнирных соединений (по карте смазки)", "Проверка уровня электролита и клемм АКБ", "Проверка давления в шинах, осмотр протектора",
	"Проверка работы тормозов и стояночного тормоза", "Проверка рулевого управления, люфтов", "Проверка приборов, освещения, сигнализации",
	"Проверка системы пожаротушения", "Пробный пуск, проверка параметров на холостом ходу и под нагрузкой"]
func _to_card(c: Dictionary, v, mech: Dictionary) -> void:
	var rows := []; var i := 1
	var names: Array = mechanics.map(func(m): return G.staff.short(m.person))
	if names.is_empty(): names = ["—"]
	var helper: Dictionary = G.world.shifts.crew_helper(c.board) if G.world.get("shifts") else {}
	for op in TO_OPS:
		var who: String = G.staff.short(helper) + " (экипаж)" if (op.begins_with("Мойка") and not helper.is_empty()) else names[i % names.size()]
		rows.append([i, op, who, "✔ выполнено", ""]); i += 1
	for it in c.need:
		if not c.used.has(it.key): continue
		var op: String = ("Замена: " if it.kind == "filter" else ("Замена масла/жидкости: " if it.get("replace", 0.0) > 0.0 else "Долив: ")) + it.name
		rows.append([i, op, names[i % names.size()], "✔ выполнено", "%s %s" % [_fmt(c.used[it.key]), it.unit]]); i += 1
	if ConditionMonitor.is_major(c.to): rows.append([i, "Мониторинг технического состояния (диагностика)", "Инженер-диагност", "✔ выполнено", c.docs.get("monitoring", "")])
	var card: Dictionary = G.docs.create("to_card", {"unit": c.board, "responsible": _resp(mech), "fields": {"Модель": c.model, "Вид ТО": c.to_name,
		"Наработка, мч": "%.0f" % v.engine_hours, "Дата по графику ППР": "%02d.%02d" % [c.day, G.date().month + 1]},
		"columns": ["№", "Операция", "Исполнитель", "Отметка", "Примечание"], "rows": rows, "links": [c.docs.get("requisition", "")]})
	G.docs.sign(card, mech, "Механик РМУ"); if not helper.is_empty(): G.docs.sign(card, helper, "Водитель (участие в ТО)")
	c.docs["card"] = card.no

func _crew_name(board: String) -> String:
	var p: Dictionary = G.world.shifts.crew_helper(board)
	return "нет (экипаж отсутствует)" if p.is_empty() else "%s, %s (мойка, шприцевание, помощь при замене фильтров)" % [G.staff.short(p), p.position.to_lower()]

func _finish(c: Dictionary, v, removed: Array, drained: float, explain: Array) -> void:
	var mech := G.staff.on_duty("Механик 2-й категории")
	_to_card(c, v, mech)
	var act: Dictionary = G.docs.create("to_act", {"unit": c.board, "responsible": _resp(mech), "fields": {"Вид ТО": c.to_name, "Модель": c.model, "Моточасы": "%.0f" % v.engine_hours, "Исполнители": ", ".join(mechanics.map(func(m): return G.staff.short(m.person))), "Участие экипажа": _crew_name(c.board)}, "columns": ["Операция", "Материал", "Кол-во"], "links": [c.docs.requisition, c.docs.move]})
	for it in c.need:
		if not c.used.has(it.key): continue
		var op := "Замена фильтрующего элемента/уплотнения" if it.kind == "filter" else ("Слив и заправка" if it.get("replace", 0.0) > 0.0 else "Долив")
		G.docs.add_row(act, [op, it.name, "%s %s" % [_fmt(c.used[it.key]), it.unit]])
	G.docs.sign(act, mech, "Ответственный механик")
	G.docs.sign(act, G.staff.on_duty("Старший механик"), "Утвердил")
	# списание только фактически использованного — со склада РМУ
	var wo: Dictionary = G.docs.create("write_off_act", {"unit": c.board, "fields": {"ТО": c.to_name, "Дата": G.format_time()}, "columns": ["Наименование", "Ед.", "Норма", "Выдано", "Фактически", "Отклонение"], "links": [act.no], "text": ("Объяснение отклонений:\n" + "\n".join(explain)) if not explain.is_empty() else ""})
	var cost := 0.0
	for it in c.need:
		var iss: float = c.issued.get(it.key, 0.0); var u: float = c.used.get(it.key, 0.0)
		if iss <= 0.0: G.docs.add_row(wo, [it.name, it.unit, _fmt(it.qty), "0", "0", "не выдано (нехватка)"]); continue
		G.inv.write_off(it.key, "rmu", u, wo.no)
		cost += u * float(G.inv.items[it.key].price)
		G.docs.add_row(wo, [it.name, it.unit, _fmt(it.qty), _fmt(iss), _fmt(u), _fmt(u - it.qty) if absf(u - it.qty) > 0.01 else "—"])
	G.docs.sign(wo, mech, "Ответственный механик")
	G.add_money("oil", -cost, "ТМЦ и ГСМ на %s №%s" % [c.to_name, c.board])
	# возврат неиспользованного на склад-хранитель
	var ret_rows := []
	var vz: Dictionary = G.docs.create("return_note", {"unit": c.board, "fields": {"Откуда": "Склад РМУ", "Основание": "Остаток после " + c.to_name}, "columns": ["Наименование", "Ед.", "Кол-во", "Куда"], "links": [wo.no]})
	for it in c.need:
		var rest: float = c.issued.get(it.key, 0.0) - c.used.get(it.key, 0.0)
		if rest > 0.001 and G.inv.move(it.key, "rmu", G.inv.home(it.key), rest, vz.no, "Возврат"):
			c.returned[it.key] = rest; ret_rows.append([it.name, it.unit, _fmt(rest), Inventory.LOCS[G.inv.home(it.key)]])
	vz.rows = ret_rows
	if ret_rows.is_empty(): vz.status = "Возврата нет"
	G.docs.sign(vz, mech, "Сдал"); G.docs.sign(vz, storekeeper.person, "Принял")
	# отходы: снятые фильтры и РТИ — по контейнерам, отработанное масло — в ёмкость
	var wrows := []
	var by_cat := {}
	for it in removed: var cat := _waste_cat(it.name); by_cat[cat] = by_cat.get(cat, 0) + 1
	for cat in by_cat: _put_waste(cat, float(by_cat[cat]), c); wrows.append([waste[cat].title, waste[cat].unit, str(by_cat[cat])])
	if drained > 0.0: _put_waste("used_oil", drained, c); wrows.append([waste.used_oil.title, "л", _fmt(drained)])
	var vo: Dictionary = G.docs.create("waste_sheet", {"unit": c.board, "fields": {"ТО": c.to_name, "Место временного хранения": "Площадка отходов РМУ"}, "columns": ["Категория / место сбора", "Ед.", "Кол-во"], "rows": wrows, "links": [act.no]})
	G.docs.sign(vo, mech, "Ответственный")
	c.docs.act = act.no; c.docs.write_off = wo.no; c.docs.ret = vz.no; c.docs.waste = vo.no
	c.stage = "Завершено"; c["post"] = 0
	if not passports.has(c.board): passports[c.board] = {"model": c.model, "to_history": []}
	passports[c.board].to_history.append({"to": c.to_name, "date": G.format_time(), "docs": c.docs.duplicate()})
	v.service = false
	v.engine_hours = v.engine_hours   # моточасы фиксируются в акте
	G.add_log("РМУ", "%s №%s выполнено: акт %s, списание %s, возврат %s, отходы %s" % [c.to_name, c.board, act.no, wo.no, vz.no, vo.no], "good")

func _waste_cat(name: String) -> String:
	var n := name.to_lower()
	if n.contains("кольцо") or n.contains("экран"): return "rti"
	if n.contains("топлив"): return "fuel_filters"
	if n.contains("воздуш"): return "air_filters"
	return "oil_filters"

func _put_waste(cat: String, q: float, c: Dictionary) -> void:
	var w: Dictionary = waste[cat]
	w.cur += q
	w.history.append({"t": G.format_time(), "qty": q, "src": "%s №%s" % [c.to_name, c.board]})
	var key := "filters" if cat != "used_oil" else "used_oil"
	var j: Dictionary = G.docs.journal("waste_" + key, "filters_journal" if key == "filters" else "used_oil_journal", {"columns": ["Время", "Источник", "Категория", "Кол-во", "Заполнение"]})
	G.docs.add_row(j, [G.format_time(), "%s №%s" % [c.to_name, c.board], w.title, "%s %s" % [_fmt(q), w.unit], "%d%%" % int(w.cur / w.cap * 100.0)])
	var jt: Dictionary = G.docs.journal("waste_transfer_tmp", "waste_journal", {"columns": ["Время", "Отход", "Кол-во", "Место хранения"]})
	G.docs.add_row(jt, [G.format_time(), w.title, "%s %s" % [_fmt(q), w.unit], "Площадка отходов РМУ"])
	var rare: bool = G.world.args.has("rare")      # отладка: вывоз отходов заказывается сразу и приезжает через час
	if w.cur >= w.cap * (0.0 if rare else 0.9) and not _pickup.has(cat):
		_pickup[cat] = G.minutes + (60.0 if rare else 1440.0)
		G.add_log("Экология", "%s заполнен на %d%% — заявка на вывоз специализированной организацией" % [w.title, int(w.cur / w.cap * 100.0)], "warn")
	_update_waste_vis()

func _waste_transfer(cat: String) -> void:
	var w: Dictionary = waste[cat]
	var act: Dictionary = G.docs.create("waste_transfer", {"fields": {"Отход": w.title, "Принимающая организация": "Специализированная организация по договору", "Количество": "%s %s" % [_fmt(w.cur), w.unit]}, "status": "Вывезено"})
	G.docs.sign(act, G.staff.on_duty("Механик 2-й категории"), "Сдал")
	if cat == "used_oil": G.add_money("used_oil", w.cur * G.PRICES.used_oil, "Сдача отработанного масла " + act.no)
	w.history.append({"t": G.format_time(), "qty": -w.cur, "src": "Вывоз " + act.no})
	w.cur = 0.0
	_update_waste_vis()

func _update_waste_vis() -> void:
	for cat in waste:
		var w: Dictionary = waste[cat]
		wh.update_waste(cat, w.cur / w.cap, "%s / %s %s" % [_fmt(w.cur), _fmt(w.cap), w.unit])

## Корректировка норматива уполномоченным сотрудником — с сохранением истории
## Отладка (--normchange): корректировка первой позиции норматива — проверка оформления документа
func debug_norm() -> void:
	for m in norms:
		for f in norms[m].filters:
			for code in f.perTO:
				adjust_norm(m, f.catNo, code, float(f.perTO[code]) + 1.0, "по результатам анализа фактического расхода (проверочная корректировка)"); return

func adjust_norm(model: String, cat_no: String, to_code: String, new_qty: float, reason: String) -> void:
	for f in norms[model].filters:
		if f.catNo == cat_no:
			var old = f.perTO.get(to_code)
			f.perTO[to_code] = new_qty
			var d: Dictionary = G.docs.create("norm_change", {"fields": {"Модель": model, "Позиция": "%s %s" % [cat_no, f.name], "Вид ТО": to_code, "Было": str(old), "Стало": str(new_qty), "Причина": reason}})
			G.docs.sign(d, G.staff.on_duty("Механик 2-й категории"), "Утвердил")
			norm_history.append({"t": G.format_time(), "model": model, "cat": cat_no, "to": to_code, "old": old, "new": new_qty, "reason": reason, "doc": d.no})

## Ближайшие ТО под угрозой: потребность в 7 днях против доступного остатка
func threatened() -> Array:
	var res := []
	var d := G.date()
	var avail := {}
	for key in G.inv.items: avail[key] = G.inv.available(key)
	for u in G.schedule.get("units", []):
		if not u.board: continue
		for e in u.events:
			if not str(e.code).begins_with("ТО") or int(e.day) < d.day or int(e.day) > d.day + 7: continue
			if cycles.any(func(c): return c.id == "%s|%s|%d" % [u.board, e.code, int(e.day)]): continue
			var miss := []
			for it in need_for(u.model, e.code):
				avail[it.key] -= it.qty
				if avail[it.key] < -0.001: miss.append(it.name)
			if not miss.is_empty(): res.append("%02d.12 %s №%s: не хватает %s" % [int(e.day), e.name, u.board, ", ".join(miss)])
	return res

func to_dict() -> Dictionary:
	var cs := []
	for c in cycles: var cc: Dictionary = c.duplicate(); cc.erase("trb"); cs.append(cc)
	return {"cycles": cs, "waste": waste, "passports": passports, "norm_history": norm_history, "next_id": _next_id, "pickup": _pickup}

## Восстановление после загрузки: незавершённые циклы продолжаются с того этапа, где остановились
func from_dict(d: Dictionary) -> void:
	waste = d.get("waste", waste); passports = d.get("passports", {}); norm_history = d.get("norm_history", [])
	_next_id = int(d.get("next_id", 1)); _pickup = d.get("pickup", {})
	cycles = d.get("cycles", [])
	for c in cycles:
		if c.stage == "Завершено" or str(c.stage).begins_with("Отложено"): continue
		var f: Array = G.docs.docs.filter(func(x): return x.no == c.docs.get("requisition", ""))
		c.trb = f[0] if not f.is_empty() else {"rows": [], "status": ""}
		if c.docs.has("move"): _service(c)
		else: _issue(c)
	_update_waste_vis()
