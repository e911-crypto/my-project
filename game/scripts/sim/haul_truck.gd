class_name HaulTruck
extends WheeledVehicle
## Карьерный самосвал Komatsu HD785-7: цикл «очередь → разворот → установка задним ходом →
## погрузка → транспортировка → разгрузка с подъёмом кузова → возврат». Груз меняет массу
## и работу подвески; кузов поднимается гидроцилиндрами.

var body_pivot: Node3D
var load_mi: MeshInstance3D
## Место подъёма в кабину: перед вертикальной лестницей на переднем бампере (модель HD785: стойки x −1,17 / −1,53, z 4,91)
const LADDER := Vector3(-1.35, 0.0, 5.45)
var load_rocks: MultiMeshInstance3D   # глыбы на поверхности груза (неровный силуэт взорванной горной массы)
## Груз: взорванная горная масса — фото щебня и глыб (rocks_ground_02, в осях кузова), вскрыша буровато-серая, руда серо-зелёная
static var _load_mats := {}
static func load_mat(kind: String) -> StandardMaterial3D:
	if _load_mats.has(kind): return _load_mats[kind]
	var m := StandardMaterial3D.new()
	m.albedo_texture = PBR.tex("rocks_ground_02", "diff"); m.normal_enabled = true; m.normal_texture = PBR.tex("rocks_ground_02", "nor")
	m.normal_scale = 1.4; m.uv1_triplanar = true; m.uv1_scale = Vector3(0.45, 0.45, 0.45); m.roughness = 0.92
	m.ao_enabled = true; m.ao_texture = PBR.tex("rocks_ground_02", "arm"); m.ao_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	# средняя яркость фото 0,126 → альбедо породы ≈ 0,22–0,26
	m.albedo_color = Color(1.15, 1.25, 1.22) if kind == "ore" else Color(1.55, 1.4, 1.28)
	_load_mats[kind] = m
	return m
var cyls: Array = []
var assigned = null
var at_spot := false
var load_done := false
var at_park := false

static func create(s: Dictionary) -> HaulTruck:
	var t := HaulTruck.new()
	t.setup(s)
	t.empty_mass = 72000.0; t.mass = t.empty_mass
	t.max_power_kw = 895.0   # двигатель Komatsu SAA12V140E-3, 895 кВт
	t.wheelbase = ModelHD785.FRONT_Z - ModelHD785.REAR_Z; t.dims = Vector3(5.5, 5.05, 10.3); t.capacity = 91.0
	t.max_steer = 0.5
	t.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM; t.center_of_mass = Vector3(0, 2.0, 0.3)
	# коллизии: шасси и кузов (в опущенном положении)
	var c1 := CollisionShape3D.new(); var b1 := BoxShape3D.new(); b1.size = Vector3(2.6, 1.8, 8.0); c1.shape = b1; c1.position = Vector3(0, 2.45, 0.6); t.add_child(c1)
	var c2 := CollisionShape3D.new(); var b2 := BoxShape3D.new(); b2.size = Vector3(5.48, 1.9, 7.2); c2.shape = b2; c2.position = Vector3(0, 3.4, -1.85); t.add_child(c2)
	var c3 := CollisionShape3D.new(); var b3 := BoxShape3D.new(); b3.size = Vector3(5.9, 0.4, 2.6); c3.shape = b3; c3.position = Vector3(0.2, 3.0, 3.18); t.add_child(c3)
	var c4 := CollisionShape3D.new(); var b4 := BoxShape3D.new(); b4.size = Vector3(5.48, 0.3, 2.6); c4.shape = b4; c4.position = Vector3(0, 4.92, 3.2); t.add_child(c4)
	var vis := Node3D.new(); vis.name = "Visual"; t.add_child(vis)
	var hi := ResourceLoader.exists(GLB + "hd785_chassis.glb")
	vis.add_child(GlbModel.load_merged(GLB + "hd785_chassis.glb") if hi else ModelHD785.chassis())
	t.body_pivot = Node3D.new(); t.body_pivot.position = ModelHD785.BODY_PIVOT; vis.add_child(t.body_pivot)
	t.body_pivot.add_child(GlbModel.load_merged(GLB + "hd785_body.glb") if hi else ModelHD785.body())
	if hi:   # логотип компании — небольшой, на дверях/боковинах кабины (на кузове не нужен)
		var k := Kit.new()
		k.logo(0.42, 0.21, Vector3(ModelHD785.CAB.x1 + 0.008, 3.57, 3.5), PI / 2)
		k.logo(0.42, 0.21, Vector3(ModelHD785.CAB.x0 - 0.008, 3.57, 3.5), -PI / 2)
		var lm := k.build(vis, false); lm.set_meta("part_boxes", [])
	t.load_mi = ModelHD785.load_mesh(); t.load_mi.position = Vector3(0, ModelHD785.BODY_FLOOR + 0.2, 1.1); t.load_mi.visible = false; t.body_pivot.add_child(t.load_mi)
	t.load_rocks = MultiMeshInstance3D.new(); t.load_rocks.name = "LoadRocks"; t.load_rocks.visible = false; t.body_pivot.add_child(t.load_rocks)
	# двухступенчатые гидроцилиндры подъёма кузова: рама (±1.2, 1.05, −0.31) → проушины под дном кузова
	t.cyls = []
	for sx in [-1.0, 1.0]:
		t.cyls.append(HydCyl.new(vis, Vector3(sx * 1.2, 1.05, -0.31), t.body_pivot, Vector3(sx * 1.2, -0.209, 2.765), 0.15, 2))
	# колёса: передние управляемые, задние сдвоенные ведущие. Точка подвески = R + ход − статическая осадка
	# жёсткость подбирается так, чтобы осадка передних и задних колёс была одинаковой
	# (на передние 2 колеса приходится ~47 % массы, на задние 4 — ~53 %)
	var k_front := 60.0; var k_rear := 34.0
	var sag := 0.10
	var y := ModelHD785.R + ModelHD785.SUSP_REST - sag
	for sx in [-1.0, 1.0]:
		t.add_wheel(Vector3(sx * ModelHD785.FRONT_X, y, ModelHD785.FRONT_Z), ModelHD785.R, true, false, _wvis(sx, false), ModelHD785.SUSP_REST, ModelHD785.SUSP_TRAVEL, k_front, 900000.0)
		t.add_wheel(Vector3(sx * ModelHD785.REAR_X[0], y, ModelHD785.REAR_Z), ModelHD785.R, false, true, _wvis(sx, true), ModelHD785.SUSP_REST, ModelHD785.SUSP_TRAVEL, k_rear, 900000.0)
		t.add_wheel(Vector3(sx * ModelHD785.REAR_X[1], y, ModelHD785.REAR_Z), ModelHD785.R, false, true, _wvis(sx, false), ModelHD785.SUSP_REST, ModelHD785.SUSP_TRAVEL, k_rear, 900000.0)
	# бортовой номер: на передней кромке козырька, на решётке радиатора и на бортах кузова спереди
	_num(t.body_pivot, s.number, 0.2, Vector3(0, 4.92, 4.475) - ModelHD785.BODY_PIVOT, 0.0, Color.BLACK)
	_num(vis, s.number, 0.3, Vector3(0, 2.62, 4.965), 0.0, Color(0.95, 0.95, 0.95))
	_num(t.body_pivot, s.number, 0.3, Vector3(2.705, 3.43, 0.7) - ModelHD785.BODY_PIVOT, PI / 2, Color.BLACK)
	_num(t.body_pivot, s.number, 0.3, Vector3(-2.705, 3.43, 0.7) - ModelHD785.BODY_PIVOT, -PI / 2, Color.BLACK)
	return t

const GLB := "res://assets/models/hd785/"

static func _wvis(sx: float, inner: bool) -> Node3D:
	var path := GLB + ("hd785_wheel_inner.glb" if inner else "hd785_wheel_outer.glb")
	var w: Node3D = GlbModel.load_merged(path) if ResourceLoader.exists(path) else ModelHD785.wheel(inner)
	if sx < 0.0: w.rotation.y = PI
	return w

var trips_done := 0      # рейсов с начала игры (для PLM в отчёте VHMS)
func _process(_dt: float) -> void:
	for c in cyls: c.update()
	_cab_t -= _dt
	if _cab_t <= 0.0: _cab_t = 1.0; _cab_driver_update()

## Водитель в кабине (виден через стёкла): закреплённый за машиной водитель дежурной бригады сидит на сиденье модели,
## руки на руле, ноги на педалях (обратная кинематика, как в пикапах). Двигатель заглушён (стоянка, пересменка) — кабина пустая
var cab_driver = null
var _cab_crew := ""
var _cab_t := randf() * 1.0
static var _cab_seat := {}
func _cab_driver_update() -> void:
	if G.staff == null or G.world == null: return
	var crew: String = G.shift_info().crew if G.shift_info().crew != "" else "А"
	if crew != _cab_crew:                                   # пересменка: в кабине теперь водитель заступившей бригады
		_cab_crew = crew
		if cab_driver != null and is_instance_valid(cab_driver): cab_driver.queue_free()
		cab_driver = null
		if _cab_seat.is_empty(): _cab_seat = AuxVehicle.seat_def("hd785", "hd785_chassis")
		var p: Dictionary = G.staff.by_unit(number, crew)
		var vis := get_node_or_null("Visual")
		if p.is_empty() or _cab_seat.is_empty() or vis == null: return
		var w = Warehouse.Worker.new(p, Color(1.0, 0.45, 0.0), Color(1.0, 0.85, 0.1))
		w.seat = _cab_seat.duplicate(); vis.add_child(w); cab_driver = w
	if cab_driver != null and is_instance_valid(cab_driver):
		var sh = G.world.get("shifts")
		# на ТО и в ремонте водитель помогает слесарям; на стоянке он в кабине только после ЕО заступившей бригады
		cab_driver.visible = not bool(get("at_service")) and (not at_park or (sh != null and sh.cleared(self)) or G.world.args.has("seatshow"))

func add_load(t: float, mat: String) -> void:
	load_t += t; load_type = mat
	if G.world.get("wear"): G.world.wear.on_load(self, t, mat)   # износ футеровки кузова
	mass = empty_mass + load_t * 1000.0
	_update_load()

func _update_load() -> void:
	var k := minf(1.15, load_t / capacity)
	load_mi.visible = k > 0.01
	load_mi.scale = Vector3(2.95, maxf(0.01, 1.7 * k), 3.9 * (0.7 + 0.3 * k)); load_mi.position.y = 0.3 + 0.75 * k
	var lm := load_mat("ore" if load_type == "ore" else "rock"); load_mi.material_override = lm
	# глыбы 0,4–1,2 м по поверхности «шапки» груза (утоплены на треть), крупнее — ближе к краям (скатываются при погрузке)
	load_rocks.visible = load_mi.visible
	if not load_mi.visible: return
	if load_rocks.multimesh == null:
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = Terrain._rock_mesh(29); mm.instance_count = 18
		load_rocks.multimesh = mm
	load_rocks.material_override = lm
	var rng := RandomNumberGenerator.new(); rng.seed = hash(number)
	var sx := 2.95 * 0.92; var sz := 3.9 * (0.7 + 0.3 * k) * 0.92; var top := 1.7 * k
	for i in 18:
		var a := rng.randf() * TAU; var r := sqrt(rng.randf()) * 0.95
		var x := cos(a) * r * sx; var z := sin(a) * r * sz
		var hgt := top * sqrt(maxf(0.0, 1.0 - r * r)) * 0.92
		var sz_r := rng.randf_range(0.4, 0.8) + r * rng.randf_range(0.1, 0.45)
		var b := Basis(Vector3.UP, rng.randf() * TAU) * Basis(Vector3.RIGHT, rng.randf_range(-0.5, 0.5))
		b = b.scaled(Vector3(sz_r * rng.randf_range(0.8, 1.3), sz_r * rng.randf_range(0.6, 0.9), sz_r * rng.randf_range(0.8, 1.3)))
		load_rocks.multimesh.set_instance_transform(i, Transform3D(b, load_mi.position + Vector3(x, hgt - sz_r * 0.2, z)))

func run() -> void:
	var mining: Mining = G.world.mining
	while is_inside_tree():
		if fault:
			status = "broken"; status_text = "Неисправность: " + fault.name
			await wait_until(func(): return fault == null); continue
		if service and load_t <= 1.0:
			status = "service"; status_text = ("Следует: " + service_label.to_lower()) if service_label != "" else "Следует на ТО (пост РМУ)"
			if at_park: at_park = false; G.world.parking.release(self)
			var rmu_post: bool = service_spot == null
			if rmu_post:   # пост ТО перед боксом РМУ: заезд по прямой с западного въезда двора (с восточной стороны не хватает радиуса поворота)
				var bay: Vector3 = G.world.warehouse.bay
				await drive("RMB_W", [bay + Vector3(-15.0, 0, -7.5), bay])
			else: await drive(service_node, [service_spot - Vector3(sin(FieldService.SPOT_YAW), 0, cos(FieldService.SPOT_YAW)) * 16.0, service_spot])
			at_service = true; status_text = service_label if service_label != "" else ("Техническое обслуживание (РМУ)" if service_spot == null else ("Техническое обслуживание (РМУ, пост №2)" if (service_spot as Vector3).distance_to(G.world.warehouse.bay2) < 1.0 else "Полевое ТО в карьере (ПМУ, ПРМ)"))
			await wait_until(func(): return not service)
			at_service = false
			var post2: bool = not rmu_post and (service_spot as Vector3).distance_to(G.world.warehouse.bay2) < 1.0
			if rmu_post:   # выезд с поста: разворот по двору влево и выход на проезд носом на запад
				var bay2: Vector3 = G.world.warehouse.bay
				status_text = "Выезд с поста ТО"
				await drive_points([bay2 + Vector3(13.0, 0, 6.0), bay2 + Vector3(24.0, 0, 1.0), bay2 + Vector3(26.0, 0, -9.0), bay2 + Vector3(15.0, 0, -14.5)], false, 3.0, false)
			elif post2:   # второй пост: выезд вперёд на восток и плавно на проезд двора
				var b2: Vector3 = G.world.warehouse.bay2
				status_text = "Выезд с поста ТО №2"
				await drive_points([b2 + Vector3(12.0, 0, -1.0), b2 + Vector3(20.0, 0, -6.0), b2 + Vector3(23.0, 0, -11.0)], false, 3.0, false)
			node_id = "RMB_E" if post2 else service_node; service_node = "RMB_YARD"; service_spot = null
			continue
		if load_t > 1.0:
			await _dump_load(); continue
		if fuel < fuel_cap * 0.22:
			await _refuel(); continue
		if handover and not at_park:
			status = "idle"; status_text = "Пересменка: следует на линию готовности"
			await drive("PARK", _park_pts()); at_park = true
			if G.world.get("shifts"): G.world.shifts.driver_exit(self)     # сдающий водитель выходит из кабины
			continue
		if at_park or node_id == "PARK":
			status = "idle"; status_text = "Ожидание разрешения на выезд"
			await wait_until(func(): return G.world.dispatcher.can_depart(self) or service)
			if service: continue
			at_park = false; G.world.parking.release(self)
			var p := global_position
			await drive_points([p + fwd() * 9.0, Vector3(minf(p.x + 14.0, 84.0), 0, 84)], false, 3.0)   # выезд с линии готовности на магистраль
			node_id = "J_PK"
		if evacuate:   # БВР: выезд из карьера за пределы опасной зоны и ожидание сигнала «Отбой»
			status = "idle"; status_text = "Эвакуация: массовый взрыв (ожидание отбоя)"
			# выезд за пределы опасной зоны: сначала наверх, а если и там зона (радиус считается по горизонтали) — на линию готовности
			var bc = G.world.blasting.active.get("center") if G.world.get("blasting") else null
			var inz := func() -> bool: return bc != null and Vector2(global_position.x - bc.x, global_position.z - bc.z).length() < BlastService.R_DANGER + 30.0
			if (global_position.y < -5.0 or inz.call()) and not at_park: await drive("PIT_TOP")
			if inz.call() and not at_park:
				await drive("PARK", _park_pts()); at_park = true
			await wait_until(func(): return not evacuate)
			continue
		var face = G.world.dispatcher.assign_truck(self)
		if face == null:
			status = "idle"; status_text = "Ожидание наряда"
			if not at_park:
				await drive("PARK", _park_pts()); at_park = true
			await sleep(60.0); continue
		status = "work"; status_text = "Следует к экскаватору " + face.ex.number; assigned = face
		face.queue.append(self)
		await drive(face.queue_node)
		status_text = "В очереди у " + face.ex.number
		var ex_down := func() -> bool: return face.ex == null or face.ex.get("fault") != null or face.get("blast_block", false)   # экскаватор встал (ремонт, зубья) — не ждать часами
		await wait_until(func(): return face.queue[0] == self or fault != null or evacuate or ex_down.call())
		if evacuate or ex_down.call(): face.queue.erase(self); assigned = null; continue
		if fault: face.queue.erase(self); continue
		await drive_points(face.wait_route, false, 4.0)
		status_text = "Ожидание установки под " + face.ex.number
		await wait_until(func(): return face.loading == null or fault != null or evacuate or ex_down.call())
		if evacuate or ex_down.call(): face.queue.erase(self); assigned = null; continue
		face.queue.erase(self)
		if fault: continue
		face.loading = self; load_done = false; at_spot = false
		status_text = "Разворот и установка под погрузку"
		await drive_points(face.uturn, false, 4.0)
		await drive_points([face.spot], true, 2.0)
		at_spot = true; status_text = "Погрузка (%s)" % face.ex.number
		await wait_until(func(): return load_done or fault != null or evacuate or ex_down.call())
		at_spot = false
		status_text = "Выезд из забоя"
		await drive_points([face.exit_pt], false, 3.0, false)
		if face.loading == self: face.loading = null
		node_id = face.queue_node; assigned = null
		G.world.dispatcher.trips += 1; trips_done += 1
		ShiftDocs.loaded(self, str(face.ex.number))

func _dump_load() -> void:
	var mining: Mining = G.world.mining
	var dest := "ROM" if load_type == "ore" else "DUMP_IN"
	status = "work"; status_text = "Транспортировка руды в приёмный бункер" if load_type == "ore" else "Транспортировка вскрыши на отвал"
	var site: Dictionary = mining.rom_spot() if load_type == "ore" else mining.dump_spot()
	if load_type != "ore":   # въезд на фронт отсыпки (верхняя площадка отвала) через ближайший узел проезда вдоль фронта
		var bd := INF
		for id in ["DT_1", "DT_2", "DT_3", "DT_4"]:   # проезд вдоль фронта отсыпки на верхней площадке
			var d: float = G.world.roads.nodes[id].pos.distance_to(site.p)
			if d < bd: bd = d; dest = id
	await drive(dest)
	await drive_points(site.loop, false, 4.0)
	await drive_points([site.p], true, 2.0)
	status_text = "Разгрузка"
	# подъём кузова гидроцилиндрами
	var tw := create_tween(); tw.tween_property(body_pivot, "rotation:x", -0.8, 6.0).set_trans(Tween.TRANS_SINE)
	await tw.finished
	mining.register_dump(self, site, load_t, load_type)
	load_mi.visible = false; load_rocks.visible = false
	await sleep(2.5)
	load_t = 0.0; mass = empty_mass; _update_load()
	tw = create_tween(); tw.tween_property(body_pivot, "rotation:x", 0.0, 5.0).set_trans(Tween.TRANS_SINE)
	await tw.finished
	await drive_points([site.approach], false, 4.0)
	node_id = dest

## Заезд на место линии готовности по прямой (вдоль оси места), без задевания соседей
func _park_pts() -> Array:
	var s: Vector3 = G.world.parking.slot_for(self)
	return [s - Vector3(0, 0, 18), s - Vector3(0, 0, 8), s]

func _refuel() -> void:
	status = "work"; status_text = "Следует на заправку"
	await drive("FUEL", [G.world.fuel_station.slot_for(self)])
	status_text = "Заправка"; engine_on = false
	var need := fuel_cap - fuel
	await sleep(need / 8.0)   # ТРК карьерной АЗС ≈ 480 л/мин
	fuel = fuel_cap; G.world.fuel_station.dispense(need, self)
	engine_on = true

## Бортовой номер, нанесённый краской (крупные цифры без таблички)
static func _num(parent: Node3D, text: String, h: float, pos: Vector3, rot_y: float, col: Color) -> void:
	var l := Label3D.new(); l.text = text; l.modulate = col; l.outline_size = 0
	l.font_size = 96; l.pixel_size = h / 72.0; l.double_sided = false; l.shaded = true
	l.position = pos; l.rotation.y = rot_y
	parent.add_child(l)
