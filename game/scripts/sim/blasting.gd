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

const BLOCK_M3 := 3460.0          # объём блока в целике, м³ — под развал 9000 т (игровое задание, ОЦЕНКА)
## Блок, который берётся следующим (PitGrowth); пусто — у забоя нет места для отступления
var cut: Dictionary = {}
func _vol(F: Dictionary) -> float: return float(cut.v) if not cut.is_empty() else F.pile.max_t / 2.6   # объём блока, м³ (плотность 2,6 т/м³)

func run(F: Dictionary, quick: bool) -> void:
	active = {"face": F, "stage": "Бурение и заряжание", "docs": {}}
	F["blast_block"] = true    # на подготовленный к взрыву блок (бурение, заряжание) самосвалы под погрузку не назначаются
	print("БВР: старт ", F.name, " ", G.format_time())
	var master := G.staff.on_duty("Горный мастер"); var boss := G.staff.by_position("Мастер взрывных работ", "day")
	cut = PitGrowth.next(F, BLOCK_M3)
	if cut.is_empty(): G.add_log("Маркшейдер", F.name + ": до дороги остался целик 9 м, забой дальше не отступает — нужен новый горизонт", "warn")
	var vol := _vol(F); var tons := vol * PitGrowth.RHO; var holes := int(vol / 7.0 / 7.0 / 13.5) + 1
	var plan: Dictionary = G.docs.create("blast_plan", {"unit": F.name, "responsible": _r(boss),
		"fields": {"Блок": F.name, "Объём горной массы": "%d м³ (%d т)" % [int(vol), int(tons)], "Скважины": "%d шт., Ø 250 мм, глубина 13,5 м (перебур 1,5 м)" % holes,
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
	var pts := PitGrowth.holes(F, cut, 4 if quick else 8) if not cut.is_empty() else _hole_points(F, 4 if quick else 8)
	for i in rigs.size():
		rigs[i].set_meta("drill_done", false)
		_rig_work(rigs[i], pts.slice(i * pts.size() / rigs.size(), (i + 1) * pts.size() / rigs.size()), F)
	while rigs.any(func(r): return not r.get_meta("drill_done", true)): await _wait_min(2.0)
	var meters := holes * 15.0
	var da: Dictionary = G.docs.create("drill_act", {"unit": F.name, "links": [plan.no], "responsible": rep, "logo_extra": "res://assets/logo_ken.jpg",
		"fields": {"Подрядчик": "ТОО «Ken Group»", "Оборудование": "буровые станки Epiroc DML HP: " + ", ".join(rigs.map(func(r): return r.number)),
			"Блок": F.name, "Пробурено скважин": "%d шт. (Ø 250 мм)" % holes, "Объём бурения": "%.0f п. м (глубина 13,5 м + перебур 1,5 м)" % meters,
			"Стоимость работ": "%s (условная цена 9 500 ₸/п. м)" % G.fmt_money(meters * 9500.0),
			"Качество": "отклонения устьев и глубин в допуске, скважины очищены"}})
	G.add_log("Валендер А. (Ken Group)", QUIRKS[randi() % QUIRKS.size()], "info")
	G.docs.sign(da, rep, "Подрядчик"); G.docs.sign(da, G.staff.by_position("Участковый маркшейдер", "day"), "Замер глубин скважин"); G.docs.sign(da, master, "Принял (горный мастер)")
	G.add_money("parts", -meters * 9500.0, "Буровые работы ТОО «Ken Group», %s" % da.no)
	active.docs.drill = da.no
	active.stage = "Заряжание скважин"
	if not instant: await _wait_min(10.0 if quick else 90.0)
	# ожидание окна взрыва (обеденный перерыв)
	if not quick:
		var noted := false
		while true:   # окно взрыва; в туман и метель взрыв запрещён — не видно оцепления и разлёта (переносится на следующий день)
			var win := G.hour_f() >= 11.9 and G.hour_f() < 12.6
			var wth: String = G.world.env_ctrl.weather if G.world.env_ctrl else "clear"
			if win and not (wth in ["fog", "blizzard"]): break
			if win and not noted:
				G.add_log("Горный мастер", "Массовый взрыв на %s перенесён: %s, видимость недостаточна для оцепления и наблюдения за разлётом. Повтор — в следующий обеденный перерыв." % [F.name, str(EnvironmentCtrl.WEATHER_NAMES[wth]).to_lower()], "warn")
				noted = true
			if not win: noted = false
			await _wait_min(5.0)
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
	active["center"] = center
	_evacuate(center, true)
	var ex = F.ex
	if ex: ex.set("blast_hold", true)
	if ex:   # отъезд за пределы разлёта кусков (по дну карьера)
		if instant: ex.global_position = ex.global_position - F.f * 150.0; ex.global_position.y = G.world.terrain.height_at(ex.global_position.x, ex.global_position.z)
		else: await _move_ex(ex, -F.f * 150.0)
		ex.rebase()      # место погрузки снова считается от исходной точки забоя: после взрыва её переставит PitGrowth
	# ожидание освобождения опасной зоны
	var waited := 0.0
	while not instant and (_in_zone(center).size() > 0 or _rigs_in_zone(center)) and waited < 40.0:
		await _wait_min(1.0); waited += 1.0
	var left := _in_zone(center)
	if left.size() > 0 and not instant:
		_say(jl, "Горный мастер", "Нарушение: в опасной зоне остаются %s — взрыв задержан до выезда" % ", ".join(left.map(func(v): return str(v.number))))
		while _in_zone(center).size() > 0:
			if G.world.args.has("watch") and int(G.minutes) % 10 == 0: print("  БВР ждёт выезда: ", _in_zone(center).map(func(v): return "№%s %s %s" % [v.number, v.get("status_text"), Vector3i(v.global_position)]))
			await _wait_min(1.0)
	var ev: Dictionary = G.docs.create("evac_confirm", {"unit": F.name, "links": [permit.no], "fields": {"Опасная зона": "%d м" % int(R_DANGER), "Техника выведена": "да, проверено горным мастером", "Посты оцепления": "выставлены, связь проверена"}})
	G.docs.sign(ev, master, "Горный мастер"); active.docs.evac = ev.no
	_say(jl, "Сигнал", "ПРЕДУПРЕДИТЕЛЬНЫЙ сигнал (1 продолжительный). Посты оцепления выставлены.")
	_show_sign(center, "⚠ ПРЕДУПРЕДИТЕЛЬНЫЙ СИГНАЛ"); G.world.audio.siren(center, "warn")
	await _wait_min(0.02 if instant else 5.0)
	_say(jl, "Сигнал", "БОЕВОЙ сигнал (2 продолжительных). Взрыв!")
	_show_sign(center, "⚠ БОЕВОЙ СИГНАЛ — ВЗРЫВ"); G.world.audio.siren(center, "fire")
	active.stage = "Взрыв"; print("БВР: взрыв ", G.format_time())
	await _explode(F, holes)
	active.stage = "Выдержка, проветривание"
	await _wait_min(30.0)
	active.stage = "Осмотр места взрыва"
	await _wait_min(15.0)
	# рельеф: блок вынут из целика, забой отступил; развал — разрыхлённая порода того же блока
	F["blasts"] = int(F.get("blasts", 0)) + 1
	if cut.is_empty(): F.pile.refill()
	else: vol = PitGrowth.apply(F, cut); tons = vol * PitGrowth.RHO; G.add_log("Маркшейдер", "%s: уступ отступил на %.0f м, вынуто из целика %d м³, с начала работ %d м³" % [F.name, float(cut.t) - float(cut.t0), int(vol), int(G.world.mining.pit_m3)], "good")
	var act: Dictionary = G.docs.create("blast_act", {"unit": F.name, "links": [plan.no, permit.no, jl.no], "fields": {"Взорвано": "%d м³ горной массы (%d т)" % [int(vol), int(tons)],
		"Скважин взорвано": "%d из %d, отказов нет" % [holes, holes], "Качество дробления": "удовлетворительное, негабарит < 3 %", "Разлёт кусков": "в пределах опасной зоны"}})
	G.docs.sign(act, boss, "Руководитель взрыва"); G.docs.sign(act, G.staff.by_position("Участковый маркшейдер", "day"), "Маркшейдерский замер объёма"); G.docs.sign(act, master, "Горный мастер")
	var ins: Dictionary = G.docs.create("blast_inspection", {"unit": F.name, "links": [act.no], "fields": {"Отказавшие заряды": "не обнаружены", "Состояние уступа и откосов": "заколов и нависей нет",
		"Загазованность": "в норме после проветривания", "Решение": "допуск людей и техники разрешён"}})
	G.docs.sign(ins, boss, "Осмотрел"); G.docs.sign(ins, master, "Принял забой")
	_say(jl, "Сигнал", "Сигнал «ОТБОЙ» (3 коротких). Работы в забое возобновить.")
	_show_sign(center, "ОТБОЙ"); G.world.audio.siren(center, "clear")
	_evacuate(center, false)
	if ex: await _move_ex(ex, F.E - ex.global_position); ex.set("blast_hold", false)
	F["blast_block"] = false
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
	await PitWork.call_rig(rig)
	rig.status_text = "Переезд на блок %s" % F.name
	var way: Array = PitGrowth.rig_route(F, pts[0]) if not cut.is_empty() else []      # скважины бурят с кровли блока: по берме верхнего уступа
	if way.is_empty(): await rig.drive_to(F.queue_node, [pts[0]], 0.9)
	else: await rig.drive_to("PIT_TOP", way + [pts[0]], 0.9)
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
	if way.is_empty(): await rig.drive_to(G.world.roads.nearest_node(away), [], 0.9)
	else:
		way.reverse(); await rig.follow(way, false, 0.9)
	await G.world.field._home(rig)
	rig.status_text = "На стоянке (ТОО «Ken Group»)"
	PitWork.free_rig(rig)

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
	var c: Vector3 = F.pile.global_position + f * 6.0 if cut.is_empty() else PitGrowth.centre(F, cut)
	var n := clampi(holes, 12, 36)
	var rows := 3
	_shockwave(c); G.world.audio.boom(c)
	if PerchBirds.me != null:
		PerchBirds.me.scare()
	if SlopeRadar.me != null and is_instance_valid(SlopeRadar.me): SlopeRadar.me.shake(c, 180.0)      # масса на одну ступень замедления, кг — ОЦЕНКА
	if G.world.args.has("blastshot"): _blast_shots(c, str(G.world.args.blastshot))
	for i in n:
		var row := i % rows; var col := i / rows
		var p := c + s * (-15.0 + col * (30.0 / maxf(1.0, float(n / rows)))) + f * (row * 4.0 - 4.0)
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
	G.world.rig.set_view(c + Vector3(0, 8, 0), atan2(-G.world.mining.faces.values()[0].f.x, -G.world.mining.faces.values()[0].f.z) + 0.9, deg_to_rad(10.0), 150.0)
	for t in [2.0, 6.0, 8.0]:
		await get_tree().create_timer(t, false, false, true).timeout
		var path := base.replace(".png", "_%d.png" % int(t * 10))
		get_viewport().get_texture().get_image().save_png(path); print("BLASTSHOT ", path)
	get_tree().quit()

func _burst(p: Vector3) -> void:
	# огненная вспышка
	var L := OmniLight3D.new(); L.light_color = Color(1.0, 0.7, 0.35); L.light_energy = 40.0; L.omni_range = 150.0; add_child(L); L.global_position = p + Vector3(0, 6, 0)
	var tw := create_tween(); tw.tween_property(L, "light_energy", 0.0, 0.6); tw.tween_callback(L.queue_free)
	var fb := MeshInstance3D.new(); var sm := SphereMesh.new(); sm.radius = 1.0; sm.height = 2.0; fb.mesh = sm
	var fm := StandardMaterial3D.new(); fm.albedo_color = Color(1.0, 0.55, 0.15, 0.9); fm.emission_enabled = true; fm.emission = Color(1.0, 0.5, 0.1); fm.emission_energy_multiplier = 6.0
	fm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; fm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; fb.material_override = fm
	add_child(fb); fb.global_position = p + Vector3(0, 3, 0)
	var t2 := create_tween(); t2.set_parallel(true); t2.tween_property(fb, "scale", Vector3(14.0, 18.0, 14.0), 0.45); t2.tween_property(fm, "albedo_color:a", 0.0, 0.6)
	t2.chain().tween_callback(fb.queue_free)
	# столб пыли и газов
	var d := GPUParticles3D.new(); d.amount = 420; d.lifetime = 26.0; d.one_shot = true; d.explosiveness = 0.92; d.local_coords = false
	d.visibility_aabb = AABB(Vector3(-200, -50, -200), Vector3(400, 300, 400))
	var pm := ParticleProcessMaterial.new(); pm.direction = Vector3(0, 1, 0); pm.spread = 28.0; pm.initial_velocity_min = 18.0; pm.initial_velocity_max = 55.0
	pm.gravity = Vector3(1.5, -1.2, 0.5); pm.damping_min = 2.0; pm.damping_max = 4.5; pm.scale_min = 0.6; pm.scale_max = 1.6
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE; pm.emission_sphere_radius = 3.0
	var cv := Curve.new(); cv.add_point(Vector2(0, 0.5)); cv.add_point(Vector2(0.3, 1.6)); cv.add_point(Vector2(1, 3.0)); var ct := CurveTexture.new(); ct.curve = cv; pm.scale_curve = ct
	var g := Gradient.new(); g.set_color(0, Color(0.35, 0.28, 0.22, 0.95)); g.set_color(1, Color(0.62, 0.58, 0.52, 0.0)); var gt := GradientTexture1D.new(); gt.gradient = g; pm.color_ramp = gt
	d.process_material = pm
	var q := QuadMesh.new(); q.size = Vector2(13, 13)
	var qm := StandardMaterial3D.new(); qm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; qm.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES; qm.vertex_color_use_as_albedo = true
	qm.albedo_texture = Effects._soft_tex(); qm.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL; qm.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED; q.material = qm
	d.draw_pass_1 = q
	add_child(d); d.global_position = p + Vector3(0, 1, 0); d.emitting = true
	get_tree().create_timer(30.0, false).timeout.connect(d.queue_free)
	for i in 18: G.world.fx.spark(p + Vector3(randf_range(-2, 2), 1.5, randf_range(-2, 2)))
	for i in 12: _rock(p)

## Ударная волна — расширяющееся кольцо у земли
func _shockwave(c: Vector3) -> void:
	var r := MeshInstance3D.new(); var tm := TorusMesh.new(); tm.inner_radius = 0.9; tm.outer_radius = 1.0; r.mesh = tm
	var m := StandardMaterial3D.new(); m.albedo_color = Color(0.85, 0.8, 0.72, 0.55); m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; r.material_override = m
	add_child(r); r.global_position = c + Vector3(0, 1.5, 0); r.scale = Vector3(5, 3, 5)
	var tw := create_tween(); tw.set_parallel(true); tw.tween_property(r, "scale", Vector3(140, 6, 140), 2.2); tw.tween_property(m, "albedo_color:a", 0.0, 2.2)
	tw.chain().tween_callback(r.queue_free)

func _rock(p: Vector3) -> void:
	var rb := RigidBody3D.new(); var r := randf_range(0.4, 1.4)
	var cs := CollisionShape3D.new(); var sh := SphereShape3D.new(); sh.radius = r; cs.shape = sh; rb.add_child(cs)
	var hold: Node3D = Node3D.new()      # тот же обломок, что лежит в развале, а не куб
	hold.rotation = Vector3(randf(), randf(), randf()) * TAU
	rb.add_child(hold)
	var kinds: Dictionary = {}
	var rn: RandomNumberGenerator = RandomNumberGenerator.new()
	rn.seed = randi()
	RoadSide.stone(hold, kinds, rn, Vector3.ZERO, r * 2.0, Color(0.86, 0.78, 0.69))
	RoadSide.flush(hold, kinds)
	rb.mass = 2700.0 * r * r * r * 4.0
	add_child(rb); rb.global_position = p + Vector3(randf_range(-2, 2), 2.0, randf_range(-2, 2))
	rb.linear_velocity = Vector3(randf_range(-14, 14), randf_range(18, 38), randf_range(-14, 14))
	rb.angular_velocity = Vector3(randf_range(-5, 5), randf_range(-5, 5), randf_range(-5, 5))
	rb.contact_monitor = true; rb.max_contacts_reported = 2
	rb.body_entered.connect(_rock_hit.bind(rb))
	rocks.append(rb)
	if force_hit:   # отладка (--rockhit): проверка оформления акта происшествия — кусок «попадает» в ближайшую технику
		force_hit = false
		var best = null; var bd := 1.0e9
		for v in G.world.vehicles:
			if is_instance_valid(v) and v.global_position.distance_to(p) < bd: bd = v.global_position.distance_to(p); best = v
		if best: _rock_hit(best, rb)

## Попадание куска породы в технику — повреждение, неисправность, акт происшествия
var _hit_units := {}
var force_hit := false
func _rock_hit(body: Node, rb: RigidBody3D) -> void:
	var v = body
	while v and not (v is WheeledVehicle or v is Excavator or v is AuxVehicle): v = v.get_parent()
	if v != null and Dents.me != null and rb.linear_velocity.length() > 1.5:
		Dents.me.strike(v, rb.global_position + rb.linear_velocity.normalized() * (rb.get_child(0).shape as SphereShape3D).radius, rb.linear_velocity, 0.5 * rb.mass * rb.linear_velocity.length_squared(), Dents.STONE, (rb.get_child(0).shape as SphereShape3D).radius)
	if v == null or _hit_units.has(v.number) or rb.linear_velocity.length() < 6.0: return
	_hit_units[v.number] = true
	var what := "разбито остекление кабины" if randf() < 0.5 else "повреждена облицовка / вмятина"
	if v.get("fault") == null: v.fault = {"name": "Повреждение от разлёта кусков при взрыве: " + what, "engine_off": false}
	var a: Dictionary = G.docs.create("incident_act", {"unit": v.number, "fields": {"Происшествие": "попадание куска горной массы при массовом взрыве", "Повреждение": what,
		"Причина": "техника находилась в зоне разлёта кусков (нарушение границ опасной зоны)", "Меры": "ремонт, внеплановый инструктаж, пересмотр мест укрытия техники"}})
	G.docs.sign(a, G.staff.by_position("Инженер по охране труда и промбезопасности", "day"), "Составил")
	G.add_log("Охрана труда", "№%s: повреждение от разлёта кусков при взрыве (%s) — акт %s" % [v.number, what, a.no], "bad")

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
