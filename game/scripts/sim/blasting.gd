class_name BlastService
extends Node
## П.89 — буровзрывные работы по регламенту: проект (паспорт) БВР → бурение и заряжание блока → наряд-допуск
## и согласования → оповещение по радио → эвакуация техники из опасной зоны → посты оцепления →
## сигналы (предупредительный, боевой) → короткозамедленный взрыв серией зарядов → выдержка, проветривание →
## осмотр места взрыва → сигнал «Отбой» → возврат техники. Массовые взрывы — в обеденный перерыв (12:00–13:00).
## Параметры БВР — расчётные (игровые), подлежат уточнению по проекту БВР предприятия.

## Чудачества старшего инженера подрядчика
const QUIRKS := ["Называет станки по именам — «Борис» и «Глеб» — и разговаривает с ними перед сменой.",
	"Перемеряет глубину каждой скважины своей рулеткой 1987 года — «заводской рулетке не доверяю».",
	"Предлагает бурить под музыку: «шарошка лучше идёт под джаз».",
	"Рисует схему взрывания мелом на капоте УАЗа и фотографирует её на плёночный фотоаппарат.",
	"Пьёт чай из термоса с наклейкой «Не взрывать» и угощает всех сушками.",
	"Проверяет направление ветра, подбрасывая горсть буровой мелочи, и записывает результат в блокнот."]
const R_DANGER := 200.0          # радиус опасной зоны для техники, м (игровой регламент)
var active: Dictionary = {}       # текущая процедура
var queue: Array = []
var rocks: Array = []
var sign_label: Label3D

func request(F: Dictionary) -> void:
	if (not active.is_empty() and active.face == F) or queue.any(func(q): return q == F): return
	queue.append(F)
	G.add_log("Горный мастер", F.name + ": развал отработан — заявка на массовый взрыв, начато бурение и заряжание блока", "info")
	if active.is_empty(): _next()

func _next() -> void:
	if queue.is_empty(): return
	var F: Dictionary = queue.pop_front()
	run(F, false)

func _vol(F: Dictionary) -> float: return F.pile.max_t / 2.6   # объём блока, м³ (плотность 2,6 т/м³)

func run(F: Dictionary, quick: bool) -> void:
	active = {"face": F, "stage": "Бурение и заряжание", "docs": {}}
	print("БВР: старт ", F.name, " ", G.format_time())
	var master := G.staff.on_duty("Горный мастер"); var boss := G.staff.by_position("Мастер взрывных работ", "day")
	var vol := _vol(F); var holes := int(vol / 7.0 / 7.0 / 13.5) + 1
	var plan: Dictionary = G.docs.create("blast_plan", {"unit": F.name, "responsible": _r(boss),
		"fields": {"Блок": F.name, "Объём горной массы": "%d м³ (%d т)" % [int(vol), int(F.pile.max_t)], "Скважины": "%d шт., Ø 250 мм, глубина 13,5 м (перебур 1,5 м)" % holes,
			"Сетка скважин": "7 × 7 м", "ВВ": "эмульсионное ВВ, %d кг (расчётно, удельный расход 0,55 кг/м³)" % int(vol * 0.55),
			"Схема взрывания": "порядная, короткозамедленная (интервал 25–42 мс), неэлектрическая система инициирования",
			"Опасная зона": "для людей — 300 м, для техники — %d м" % int(R_DANGER), "Время взрыва": "в обеденный перерыв 12:00–13:00"},
		"text": "[i]Параметры — расчётные (игровые); подлежат уточнению по проекту БВР предприятия.[/i]"})
	G.docs.sign(plan, boss, "Составил"); G.docs.sign(plan, G.staff.by_position("Участковый маркшейдер", "day"), "Маркшейдерская разбивка блока"); G.docs.sign(plan, G.staff.by_position("Начальник ГТУ", "day"), "Согласовал (начальник ГТУ)"); G.docs.sign(plan, G.staff.by_position("Руководитель проекта", "day"), "Утвердил")
	active.docs.plan = plan.no
	var instant: bool = G.world.args.has("blastnow")   # отладка: сразу к взрыву (для съёмки)
	# бурение блока — подрядчик ТОО «Ken Group», 2 станка Epiroc DML HP; затем заряжание
	if instant: holes = 18
	active.stage = "Бурение блока (ТОО «Ken Group», станки DML HP)"
	var rep := {"name": "Валендер Артем", "position": "Старший инженер ТОО «Ken Group»"}   # представитель подрядчика — человек чудаковатый
	G.add_log("Валендер А. (Ken Group)", QUIRKS[randi() % QUIRKS.size()], "info")
	var rigs: Array = [] if instant else G.world.vehicles.filter(func(v): return v is DrillRig and is_instance_valid(v))
	var pts := _hole_points(F, 4 if quick else 8)
	for i in rigs.size():
		rigs[i].set_meta("drill_done", false)
		_rig_work(rigs[i], pts.slice(i * pts.size() / rigs.size(), (i + 1) * pts.size() / rigs.size()), F)
	while rigs.any(func(r): return not r.get_meta("drill_done", true)): await _wait_min(2.0)
	var meters := holes * 15.0
	var da: Dictionary = G.docs.create("drill_act", {"unit": F.name, "links": [plan.no], "responsible": rep, "logo_extra": "res://assets/logo_ken.jpg",
		"fields": {"Подрядчик": "ТОО «Ken Group»", "Оборудование": "буровые станки Epiroc DML HP: " + ", ".join(rigs.map(func(r): return r.number)),
			"Блок": F.name, "Пробурено скважин": "%d шт. (Ø 250 мм)" % holes, "Объём бурения": "%.0f п. м (глубина 13,5 м + перебур 1,5 м)" % meters,
			"Стоимость работ": "%s ₸ (условная цена 9 500 ₸/п. м)" % G.fmt_money(meters * 9500.0),
			"Качество": "отклонения устьев и глубин в допуске, скважины очищены"}})
	G.add_log("Валендер А. (Ken Group)", QUIRKS[randi() % QUIRKS.size()], "info")
	G.docs.sign(da, rep, "Подрядчик"); G.docs.sign(da, G.staff.by_position("Участковый маркшейдер", "day"), "Замер глубин скважин"); G.docs.sign(da, master, "Принял (горный мастер)")
	G.add_money("parts", -meters * 9500.0, "Буровые работы ТОО «Ken Group», %s" % da.no)
	active.docs.drill = da.no
	active.stage = "Заряжание скважин"
	if not instant: await _wait_min(10.0 if quick else 90.0)
	# ожидание окна взрыва (обеденный перерыв)
	if not quick:
		while not (G.hour_f() >= 11.9 and G.hour_f() < 12.6): await _wait_min(5.0)
	var permit: Dictionary = G.docs.create("blast_permit", {"unit": F.name, "links": [plan.no], "responsible": _r(boss),
		"fields": {"Работы": "массовый взрыв на блоке «%s»" % F.name, "Исполнители": "мастер взрывных работ, взрывники (2 чел.)", "Посты оцепления": "3 поста на въездах в опасную зону",
			"Сигналы": "1 продолжительный — предупредительный; 2 продолжительных — боевой; 3 коротких — отбой"}})
	G.docs.sign(permit, boss, "Ответственный руководитель взрыва"); G.docs.sign(permit, G.staff.by_position("Инженер по охране труда и промбезопасности", "day"), "Согласовал"); G.docs.sign(permit, master, "Горный мастер")
	active.docs.permit = permit.no
	var jl: Dictionary = G.docs.create("blast_notify_log", {"unit": F.name, "links": [permit.no], "columns": ["Время", "Событие"]})
	active.docs.log = jl.no
	_say(jl, "Радио", "Внимание всем! Через 30 минут массовый взрыв на %s. Технике покинуть опасную зону (%d м)." % [F.name, int(R_DANGER)])
	active.stage = "Эвакуация техники"; print("БВР: эвакуация ", G.format_time())
	var center: Vector3 = F.pile.global_position
	_evacuate(center, true)
	var ex = F.ex
	if ex: ex.set("blast_hold", true)
	if ex and not instant: await _move_ex(ex, -F.f * 70.0)
	# ожидание освобождения опасной зоны
	var waited := 0.0
	while not instant and (_in_zone(center).size() > 0 or _rigs_in_zone(center)) and waited < 40.0:
		await _wait_min(1.0); waited += 1.0
	var left := _in_zone(center)
	if left.size() > 0 and not instant:
		_say(jl, "Горный мастер", "Нарушение: в опасной зоне остаются %s — взрыв задержан до выезда" % ", ".join(left.map(func(v): return str(v.number))))
		while _in_zone(center).size() > 0: await _wait_min(1.0)
	var ev: Dictionary = G.docs.create("evac_confirm", {"unit": F.name, "links": [permit.no], "fields": {"Опасная зона": "%d м" % int(R_DANGER), "Техника выведена": "да, проверено горным мастером", "Посты оцепления": "выставлены, связь проверена"}})
	G.docs.sign(ev, master, "Горный мастер"); active.docs.evac = ev.no
	_say(jl, "Сигнал", "ПРЕДУПРЕДИТЕЛЬНЫЙ сигнал (1 продолжительный). Посты оцепления выставлены.")
	_show_sign(center, "⚠ ПРЕДУПРЕДИТЕЛЬНЫЙ СИГНАЛ")
	await _wait_min(0.02 if instant else 5.0)
	_say(jl, "Сигнал", "БОЕВОЙ сигнал (2 продолжительных). Взрыв!")
	_show_sign(center, "⚠ БОЕВОЙ СИГНАЛ — ВЗРЫВ")
	active.stage = "Взрыв"; print("БВР: взрыв ", G.format_time())
	await _explode(F, holes)
	active.stage = "Выдержка, проветривание"
	await _wait_min(30.0)
	active.stage = "Осмотр места взрыва"
	await _wait_min(15.0)
	F.pile.refill()
	G.world.terrain.add_mound(center.x, center.z, 16.0, 3.5)
	var act: Dictionary = G.docs.create("blast_act", {"unit": F.name, "links": [plan.no, permit.no, jl.no], "fields": {"Взорвано": "%d м³ горной массы (%d т)" % [int(vol), int(F.pile.max_t)],
		"Скважин взорвано": "%d из %d, отказов нет" % [holes, holes], "Качество дробления": "удовлетворительное, негабарит < 3 %", "Разлёт кусков": "в пределах опасной зоны"}})
	G.docs.sign(act, boss, "Руководитель взрыва"); G.docs.sign(act, G.staff.by_position("Участковый маркшейдер", "day"), "Маркшейдерский замер объёма"); G.docs.sign(act, master, "Горный мастер")
	var ins: Dictionary = G.docs.create("blast_inspection", {"unit": F.name, "links": [act.no], "fields": {"Отказавшие заряды": "не обнаружены", "Состояние уступа и откосов": "заколов и нависей нет",
		"Загазованность": "в норме после проветривания", "Решение": "допуск людей и техники разрешён"}})
	G.docs.sign(ins, boss, "Осмотрел"); G.docs.sign(ins, master, "Принял забой")
	_say(jl, "Сигнал", "Сигнал «ОТБОЙ» (3 коротких). Работы в забое возобновить.")
	_show_sign(center, "ОТБОЙ")
	_evacuate(center, false)
	if ex: await _move_ex(ex, F.f * 70.0); ex.set("blast_hold", false)
	active.stage = "Завершено"
	G.add_log("Горный мастер", "Массовый взрыв на %s выполнен: %d м³, акт %s" % [F.name, int(vol), act.no], "good")
	await _wait_min(5.0)
	if sign_label: sign_label.visible = false
	active = {}
	_next()

## Точки скважин: сетка 7×7 м на блоке у забоя
func _hole_points(F: Dictionary, n: int) -> Array:
	var f: Vector3 = F.f; var s := Vector3(-f.z, 0, f.x); var c: Vector3 = F.pile.global_position
	var out := []
	for i in n:
		var col := i / 2; var row := i % 2
		var p := c + s * (-((n / 2) - 1) * 3.5 + col * 7.0) + f * (row * 7.0 - 3.5)
		out.append(Vector3(p.x, G.world.terrain.height_at(p.x, p.z), p.z))
	return out

func _rigs_in_zone(c: Vector3) -> bool:
	return G.world.vehicles.any(func(v): return v is DrillRig and Vector2(v.global_position.x - c.x, v.global_position.z - c.z).length() < R_DANGER)

## Работа станка: переезд в карьер своим ходом, установка, бурение скважин по сетке, складывание, выезд из опасной зоны
func _rig_work(rig: DrillRig, pts: Array, F: Dictionary) -> void:
	rig.status_text = "Переезд на блок %s" % F.name
	await rig.drive_to(F.queue_node, [pts[0]], 0.9)
	await rig.set_up()
	for i in pts.size():
		if i > 0:
			rig.status_text = "Переезд на скважину"
			await rig.follow([pts[i]], false, 0.5)
		await rig.drill_hole()
	rig.status_text = "Складывание мачты"
	await rig.stow()
	rig.set_meta("drill_done", true)
	rig.status_text = "Выезд из опасной зоны"
	var away: Vector3 = F.pile.global_position - F.f * (R_DANGER + 40.0)
	await rig.drive_to(G.world.roads.nearest_node(away), [], 0.9)
	await G.world.field._home(rig)
	rig.status_text = "На стоянке (ТОО «Ken Group»)"

func _r(p: Dictionary) -> Dictionary: return {} if p.is_empty() else {"name": p.name, "position": p.position}

func _wait_min(m: float) -> void:
	await get_tree().create_timer(m * 60.0, false).timeout

func _say(jl: Dictionary, who: String, text: String) -> void:
	G.docs.add_row(jl, [G.format_time(), "%s: %s" % [who, text]]); G.add_log(who, text, "warn")

func _in_zone(c: Vector3) -> Array:
	return G.world.vehicles.filter(func(v): return is_instance_valid(v) and v is WheeledVehicle and Vector2(v.global_position.x - c.x, v.global_position.z - c.z).length() < R_DANGER)

func _evacuate(c: Vector3, on: bool) -> void:
	for v in G.world.vehicles:
		if v is WheeledVehicle: v.set("evacuate", on)

## Экскаватор отходит от забоя своим ходом (медленно, по рельефу) и возвращается после осмотра
func _move_ex(ex: Node3D, d: Vector3) -> void:
	var a := ex.global_position; var b := a + Vector3(d.x, 0, d.z)
	var dur := d.length() / 0.6
	var t := 0.0
	while t < dur:
		var dt := get_physics_process_delta_time(); t += dt
		var p := a.lerp(b, smoothstep(0.0, 1.0, t / dur))
		ex.global_position = Vector3(p.x, G.world.terrain.height_at(p.x, p.z), p.z)
		await get_tree().physics_frame

func _show_sign(c: Vector3, text: String) -> void:
	if sign_label == null:
		sign_label = Label3D.new(); sign_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED; sign_label.font_size = 96; sign_label.pixel_size = 0.03
		sign_label.outline_size = 16; sign_label.modulate = Color(1, 0.35, 0.2); add_child(sign_label)
	sign_label.visible = true; sign_label.text = text; sign_label.global_position = c + Vector3(0, 40, 0)

## Короткозамедленный взрыв: серия зарядов по рядам скважин, вспышки, столбы пыли, разлёт камней
func _explode(F: Dictionary, holes: int) -> void:
	var f: Vector3 = F.f; var s := Vector3(-f.z, 0, f.x)
	var c: Vector3 = F.pile.global_position + f * 6.0
	var n := clampi(holes, 12, 36)
	var rows := 3
	if G.world.args.has("blastshot"): _blast_shots(c, str(G.world.args.blastshot))
	for i in n:
		var row := i % rows; var col := i / rows
		var p := c + s * (-24.0 + col * (48.0 / maxf(1.0, float(n / rows)))) + f * (row * 7.0)
		p.y = G.world.terrain.height_at(p.x, p.z)
		_burst(p)
		await get_tree().create_timer(0.09, false, false, true).timeout   # замедление между зарядами (визуально растянуто)
	# общее облако пыли, оседающее 1–2 минуты
	for k in 12:
		G.world.fx.dust(c + Vector3(randf_range(-25, 25), randf_range(4, 30), randf_range(-20, 20)), 120, 9.0)
		await get_tree().create_timer(0.25, false, false, true).timeout
	_cleanup_rocks()

## Отладка: камера на блок и 3 кадра взрыва (0,8 / 2,5 / 6 с)
func _blast_shots(c: Vector3, base: String) -> void:
	G.world.hud._set_speed(1)
	G.world.rig.set_view(c + Vector3(0, 8, 0), atan2(-G.world.mining.faces.values()[0].f.x, -G.world.mining.faces.values()[0].f.z) + 0.9, deg_to_rad(14.0), 210.0)
	for t in [0.8, 1.7, 3.5]:
		await get_tree().create_timer(t, false, false, true).timeout
		var path := base.replace(".png", "_%d.png" % int(t * 10))
		get_viewport().get_texture().get_image().save_png(path); print("BLASTSHOT ", path)
	get_tree().quit()

func _burst(p: Vector3) -> void:
	var L := OmniLight3D.new(); L.light_color = Color(1.0, 0.75, 0.4); L.light_energy = 16.0; L.omni_range = 90.0; add_child(L); L.global_position = p + Vector3(0, 4, 0)
	var tw := create_tween(); tw.tween_property(L, "light_energy", 0.0, 0.45); tw.tween_callback(L.queue_free)
	G.world.fx.dust(p + Vector3(0, 2, 0), 70, 4.0)
	for i in 18: G.world.fx.spark(p + Vector3(randf_range(-2, 2), 1.5, randf_range(-2, 2)))
	for i in 5: _rock(p)

func _rock(p: Vector3) -> void:
	var rb := RigidBody3D.new(); var r := randf_range(0.25, 0.9)
	var cs := CollisionShape3D.new(); var sh := SphereShape3D.new(); sh.radius = r; cs.shape = sh; rb.add_child(cs)
	var mi := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = Vector3.ONE * r * 1.6; mi.mesh = bm; mi.rotation = Vector3(randf(), randf(), randf()) * TAU
	mi.material_override = Kit.mats().rock; rb.add_child(mi)
	rb.mass = 2700.0 * r * r * r * 4.0
	add_child(rb); rb.global_position = p + Vector3(randf_range(-2, 2), 2.0, randf_range(-2, 2))
	rb.linear_velocity = Vector3(randf_range(-9, 9), randf_range(12, 26), randf_range(-9, 9))
	rb.angular_velocity = Vector3(randf_range(-5, 5), randf_range(-5, 5), randf_range(-5, 5))
	rocks.append(rb)

## Камни ложатся и «засыпают»; мелкие через время убираются в развал, крупные (негабарит) остаются
func _cleanup_rocks() -> void:
	await get_tree().create_timer(25.0, false).timeout
	for rb in rocks: if is_instance_valid(rb): rb.freeze = true
	await get_tree().create_timer(600.0, false).timeout
	for rb in rocks:
		if is_instance_valid(rb) and (rb.get_child(0).shape as SphereShape3D).radius < 0.6: rb.queue_free()
	rocks = rocks.filter(func(x): return is_instance_valid(x))

func render() -> String:
	if active.is_empty(): return "\n[b]БВР:[/b] плановых взрывов нет\n"
	var t := "\n[b][color=#ff8a65]БВР — %s[/color][/b]: %s\n" % [active.face.name, active.stage]
	for k in active.docs: t += "[url=doc:%s]%s[/url]  " % [active.docs[k], active.docs[k]]
	return t + "\n"
