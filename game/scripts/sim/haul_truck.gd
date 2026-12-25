class_name HaulTruck
extends WheeledVehicle
## Карьерный самосвал Komatsu HD785-7: цикл «очередь → разворот → установка задним ходом →
## погрузка → транспортировка → разгрузка с подъёмом кузова → возврат». Груз меняет массу
## и работу подвески; кузов поднимается гидроцилиндрами.

var body_pivot: Node3D
var door_pivot: Node3D = null   # дверь кабины на оси петель (x 2,74, z 3,16): поворот вокруг вертикали, наружу — передний край к +x
var door_angle := 0.0
var load_mi: MeshInstance3D
## Место подъёма в кабину: перед вертикальной лестницей на переднем бампере у кабины (модель HD785: стойки x 1,17 / 1,53, z 4,91)
const LADDER := Vector3(1.35, 0.0, 5.45)
const DECK_Y := 3.2
## Путь от лестницы к двери кабины (оси модели): площадка лестницы → новая площадка перед кабиной → боковой проход → дверь
const DOOR_PATH := [Vector3(1.35, 3.2, 4.68), Vector3(3.02, 3.2, 4.68), Vector3(3.02, 3.2, 3.52)]
## Сиденье стажёра (рядом с водительским): посадка инженера с ноутбуком; оси модели
const TRAINER_SEAT := {"bus": true, "hip": Vector3(1.47, 3.71, 3.24), "floor": 3.28, "pedal_z": 3.7, "wheel": Vector3(2.21, 3.99, 3.68),
	"wheel_up": Vector3(0, 0.79, 0.62), "wheel_r": 0.21, "laptop": Vector3(1.47, 3.864, 3.5), "feet_x": [1.55, 1.37]}   # ступни (Л, П): колени сведены, левое не у пульта (x 1,67)
var load_rocks: MultiMeshInstance3D   # глыбы на поверхности груза (неровный силуэт взорванной горной массы)
## Груз: взорванная горная масса — та же порода, что в навале и обломках отвала (RockMat); вскрыша серо-бурая, руда серо-зелёная
static func load_mat(kind: String) -> StandardMaterial3D: return RockMat.heap(kind)
var cyls: Array = []
var v2 := false          # модель из полного двойника (TruckV2)
var hubs: Array = []     # кулаки с тормозами передних колёс: правый, левый — ход подвески и руль
var spin: Array = []     # то, что вращается с колесом (тарелка, водило, шпильки, гайки): [узел, номер колеса]
var axle: Node3D = null  # задний мост: идёт за задними колёсами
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
	t.v2 = TruckV2.exists()                               # новая модель — из полного двойника (24.12.2026)
	var chassis: Node3D = TruckV2.part("chassis") if t.v2 else (GlbModel.load_merged(GLB + "hd785_chassis.glb") if hi else ModelHD785.chassis())
	vis.add_child(chassis)
	if t.v2:                                              # агрегаты и салон: дальше 90 м не рисуются — их закрывают рама и облицовка
		for pn in ["units", "cabin", "labels"]:
			var un := TruckV2.part(pn)
			if un != null: vis.add_child(un); TruckV2.cut_far(un, 90.0)
		# знак владельца «Горно-рудные технологии»: только боковина кабины за дверью; на кузове и на баке не нужен (заказчик 25.12.2026)
		MachineKit.grt(vis, Vector3(2.728, 3.43, 2.80), Vector3(0, 0, -1), 0.38)
	var dm := chassis.get_node_or_null("Door") as MeshInstance3D
	if dm != null:
		t.door_pivot = Node3D.new(); t.door_pivot.name = "DoorPivot"; t.door_pivot.position = DOOR_HINGE; vis.add_child(t.door_pivot)
		chassis.remove_child(dm); t.door_pivot.add_child(dm); dm.position = -DOOR_HINGE
	var piv: Vector3 = TruckV2.v3(TruckV2.meta().piv) if t.v2 else ModelHD785.BODY_PIVOT
	t.body_pivot = Node3D.new(); t.body_pivot.position = piv; vis.add_child(t.body_pivot)
	t.body_pivot.add_child(TruckV2.part("body") if t.v2 else (GlbModel.load_merged(GLB + "hd785_body.glb") if hi else ModelHD785.body()))
	if t.v2:
		var dr := TruckV2.part("door")
		if dr != null:
			t.door_pivot = Node3D.new(); t.door_pivot.name = "DoorPivot"; t.door_pivot.position = TruckV2.v3(TruckV2.meta().door); vis.add_child(t.door_pivot); t.door_pivot.add_child(dr)
			var ld := TruckV2.part("labels_door")
			if ld != null: t.door_pivot.add_child(ld)
		var lb := TruckV2.part("labels_body")                # надписи на бортах кузова поднимаются вместе с ним
		if lb != null: t.body_pivot.add_child(lb)
		for sd in ["R", "L"]:                               # ступицы с тормозами: поворот и ход подвески — по физическому колесу
			var hb := TruckV2.part("hub_" + sd)
			if hb != null: vis.add_child(hb); t.hubs.append(hb)
			for q: Array in [["fhub_", 0], ["rhub_", 2]]:
				var sp := TruckV2.part(q[0] + sd)
				if sp != null: vis.add_child(sp); t.spin.append([sp, q[1] + (0 if sd == "R" else 3)])
		t.axle = TruckV2.part("axle")
		if t.axle != null: vis.add_child(t.axle)
	elif hi:   # логотип компании — небольшой, на дверях/боковинах кабины (на кузове не нужен)
		var k := Kit.new()
		k.logo(0.42, 0.21, Vector3(ModelHD785.CAB.x0 - 0.008, 3.57, 3.5), -PI / 2)
		var lm := k.build(vis, false); lm.set_meta("part_boxes", [])
		var kd := Kit.new()                                   # на двери — поворачивается вместе с ней
		kd.logo(0.42, 0.21, Vector3(ModelHD785.CAB.x1 + 0.008, 3.48, 3.5) - (DOOR_HINGE if t.door_pivot != null else Vector3.ZERO), PI / 2)
		var lm2 := kd.build(t.door_pivot if t.door_pivot != null else vis, false); lm2.set_meta("part_boxes", [])
		_walkway(vis)
	t.load_mi = ModelHD785.load_mesh(); t.load_mi.position = Vector3(0, ModelHD785.BODY_FLOOR + 0.2, 1.1) + ModelHD785.BODY_PIVOT - piv; t.load_mi.visible = false; t.body_pivot.add_child(t.load_mi)
	t.load_rocks = MultiMeshInstance3D.new(); t.load_rocks.name = "LoadRocks"; t.load_rocks.visible = false; t.body_pivot.add_child(t.load_rocks)
	# двухступенчатые гидроцилиндры подъёма кузова: рама (±1.2, 0.985, −0.32) → пальцы вилок под дном кузова (±1.035, 2.465, −0.673).
	# 18.12.2026: длина сложенного цилиндра 1.530 м по разрезу мануала A4H11308, полный ход 1.045 + 1.040 м даёт ровно 48°;
	# было (±1.035, 2.58, −0.66) — L0 1.639 по рисункам каталога 696/697, они не в масштабе.
	# Каталог T3130 рисунок 697: гильза ВВЕРХУ (к кузову), шток вниз к раме. Радиусы по разрезу: гильза Ø245, ступень Ø200, шток Ø130,
	# пояс головки Ø311 (tools/blender/hd785_hoist.py, docs/measure/hoist_cylinder.md).
	# Точка кузова — от оси опрокидывания (0, 2.709, −3.235): (±1.035, 2.465 − 2.709, −0.673 + 3.235).
	t.cyls = []
	for sx in [-1.0, 1.0]:
		if t.v2: t.cyls.append(TruckV2.Hoist.new(vis, t.body_pivot, "L" if sx > 0.0 else "R")); continue
		t.cyls.append(HydCyl.new(vis, Vector3(sx * 1.2, 0.985, -0.32), t.body_pivot, Vector3(sx * 1.035, -0.244, 2.562), 0.15, 2, true, [0.1225, 0.100, 0.065, 0.1555]))
	# двигатель: ось X модели (коленвал) → назад машины (−Z), Z модели → вправо (+X), Y → вверх; начало — ось коленвала
	# спереди, вентилятором к радиатору (кинематическая схема SRU05908-00 стр. 2; радиатор z 4,2…4,8): y = 1,7 м, z = 3,11 м
	# (было 0,95 — место гидротрансформатора и КПП; = tools/blender/hd785_mounts.ENG_O)
	var eng := Node3D.new(); eng.name = "Engine"
	eng.transform = Transform3D(Basis(Vector3(0, 0, -1), Vector3(0, 1, 0), Vector3(1, 0, 0)), Vector3(0, 1.7, 3.11))
	vis.add_child(eng)
	for nm in ENGINE_PARTS:
		var ep: String = GLB + String(nm) + ".glb"
		if not t.v2 and ResourceLoader.exists(ep): eng.add_child(GlbModel.load_merged(ep))
	# колёса: передние управляемые, задние сдвоенные ведущие. Точка подвески = R + ход − статическая осадка
	# жёсткость подбирается так, чтобы осадка передних и задних колёс была одинаковой
	# (на передние 2 колеса приходится ~47 % массы, на задние 4 — ~53 %)
	var k_front := 60.0; var k_rear := 34.0
	var sag := 0.10
	var y := ModelHD785.R + ModelHD785.SUSP_REST - sag
	for sx in [-1.0, 1.0]:
		t.add_wheel(Vector3(sx * ModelHD785.FRONT_X, y, ModelHD785.FRONT_Z), ModelHD785.R, true, false, _wvis(sx, false, true), ModelHD785.SUSP_REST, ModelHD785.SUSP_TRAVEL, k_front, 900000.0)
		t.add_wheel(Vector3(sx * ModelHD785.REAR_X[0], y, ModelHD785.REAR_Z), ModelHD785.R, false, true, _wvis(sx, true), ModelHD785.SUSP_REST, ModelHD785.SUSP_TRAVEL, k_rear, 900000.0)
		t.add_wheel(Vector3(sx * ModelHD785.REAR_X[1], y, ModelHD785.REAR_Z), ModelHD785.R, false, true, _wvis(sx, false), ModelHD785.SUSP_REST, ModelHD785.SUSP_TRAVEL, k_rear, 900000.0)
	# бортовой номер: на передней кромке козырька, на решётке радиатора и на бортах кузова спереди
	_num(t.body_pivot, s.number, 0.2, Vector3(0, 4.92, 4.475) - piv, 0.0, Color.BLACK)
	_num(vis, s.number, 0.3, Vector3(0, 2.62, 4.965), 0.0, Color(0.95, 0.95, 0.95))
	# номер — по середине площадки борта (замер по сетке: x 2,683, y 3,301…3,610, z −0,44…1,0; было: выше площадки и на ребре)
	_num(t.body_pivot, s.number, 0.22, Vector3(2.687, 3.456, 0.28) - piv, PI / 2, Color.BLACK)
	_num(t.body_pivot, s.number, 0.22, Vector3(-2.687, 3.456, 0.28) - piv, -PI / 2, Color.BLACK)
	t.hd = HaulDrive.new(t)
	t.add_child(VehicleLights.new(t))
	if t.v2: var so := Soiling.new(t); t.add_child(so); so.age(1.0 + float(hash(str(s.number)) % 60) / 10.0)      # у каждой машины — своё время после мойки, 1…7 ч
	return t

## Ход, тормоза, руль, подвеска, шины — по фактической массе (HaulDrive)
var hd: HaulDrive = null
func steer_rate(v: float) -> float: return hd.steer_rate(v) if hd != null else super(v)
func brake_plan() -> float: return hd.brake_plan() if hd != null else super()
func load_speed_k() -> float: return 1.0 if hd != null else super()
func grade_limit(up: float) -> float: return (99.0 if up > 0.0 else minf(9.0, hd.descent_v(-up))) if hd != null else super(up)
func _apply_drive(target: float, v: float, dt: float) -> void:
	if hd == null: super(target, v, dt); return
	hd.masses(); hd.tyres(dt)
	if absf(target) < 0.05 and absf(v) < 0.6:
		hd.pull = 0.0; hd.thr = move_toward(hd.thr, 0.0, dt * 3.0); hd.rpm = lerpf(hd.rpm, hd.idle, minf(1.0, dt * 2.0)); hd.load_k = 0.06 + 0.25 * clampf((hd.idle - 750.0) / 1250.0, 0.0, 1.0); super(target, v, dt); linear_damp = 0.0; angular_damp = 0.05; brake = 0.0; if not freeze: hd.hold()
		return      # стоянка: держат тормоза, без искусственного гашения — иначе пружины нагружены на 5–8 % больше веса
	if not engine_on or (fault and fault.get("engine_off", false)): super(target, v, dt); return
	if freeze: freeze = false
	_park_t = 0.0; linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE; linear_damp = 0.0; angular_damp_mode = RigidBody3D.DAMP_MODE_REPLACE; angular_damp = 0.05
	hd.step(target, v, dt)
func _update_engine(dt: float, v: float) -> void:
	super(dt, v)
	if hd != null and engine_on: rpm = hd.rpm

const GLB := "res://assets/models/hd785/"
## Модели двигателя SAA12V140E-3 (tools/blender/hd785_*.py, каталог A-группа); ось коленвала — вдоль машины.
const ENGINE_PARTS := ["engine_block", "engine_head", "engine_front", "engine_covers", "engine_filler", "engine_pan",
	"engine_oilgauge", "engine_suction", "engine_idler", "engine_crank", "engine_piston", "engine_camshaft",
	"engine_flywheel", "engine_damper", "engine_pulley", "engine_front_support", "engine_housing", "engine_thermostat"]

## Колёса трёх видов: переднее (ступица с группами гаек), заднее наружное (крышка бортового редуктора), заднее внутреннее
static func _wvis(sx: float, inner: bool, front := false) -> Node3D:
	if TruckV2.exists():
		var w2: Node3D = TruckV2.part("wheel_front" if front else ("wheel_inner" if inner else "wheel_outer"))
		if sx < 0.0: w2.rotation.y = PI
		w2.scale = Vector3(1, 1, -1)                     # узел колеса Godot отражён — см. ниже
		_tire_dress(w2)
		return w2
	var path := GLB + ("hd785_wheel_inner.glb" if inner else "hd785_wheel_outer.glb")
	if front and ResourceLoader.exists(GLB + "hd785_wheel_front.glb"): path = GLB + "hd785_wheel_front.glb"
	var w: Node3D = GlbModel.load_merged(path) if ResourceLoader.exists(path) else ModelHD785.wheel(inner)
	if sx < 0.0: w.rotation.y = PI
	# Узел VehicleWheel3D в Godot отражён (базис с определителем −1: «вперёд» = вверх × вправо), поэтому сетка колеса
	# отражается обратно по Z — иначе надписи на шине, номер и положение вентиля в игре зеркальны.
	w.scale = Vector3(1, 1, -1)
	_tire_dress(w)
	return w

## Шина на колесе: резина — шейдером с видимым состоянием протектора (своим у каждого колеса), на обеих боковинах —
## индивидуальный серийный номер шины: мелкий, выдавленный в резине, читается вблизи (как на настоящей шине);
## текст задаёт учёт шин WearSystem.show_on_wheels.
const TIRE_SH := preload("res://shaders/tire.gdshader")
static var _tire_mat: ShaderMaterial
static func _tire_dress(w: Node3D) -> void:
	var mi := w as MeshInstance3D
	if mi == null or mi.mesh == null: return
	if _tire_mat == null: _tire_mat = ShaderMaterial.new(); _tire_mat.shader = TIRE_SH
	for i in mi.mesh.get_surface_count():
		var m := mi.mesh.surface_get_material(i)
		if m != null and str(m.resource_name).begins_with("rubber"): mi.set_surface_override_material(i, _tire_mat)
	for sd in [1.0, -1.0]:
		var lb := Label3D.new(); lb.name = "SerialOut" if sd > 0.0 else "SerialIn"
		lb.text = ""; lb.font_size = 64; lb.pixel_size = 0.00036; lb.outline_size = 0      # высота знака ≈ 17 мм
		lb.modulate = Color(0.085, 0.085, 0.09); lb.shaded = true; lb.double_sided = false   # тон резины, чуть светлее — рельеф клейма
		lb.alpha_cut = Label3D.ALPHA_CUT_DISCARD; lb.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		# на «3 часах» боковины, верхом к протектору (как остальные надписи шины), читается снаружи
		var turn := Basis(Vector3.RIGHT, PI / 2.0)
		lb.transform = Transform3D(turn * Basis(Vector3.UP, sd * PI / 2.0), turn * Vector3(sd * (ModelHD785.TW / 2.0 + 0.004), 0.995, 0.0))
		mi.add_child(lb)

## До первого шага физики узлы колёс стоят в точке крепления подвески — на 0,4 м выше оси, а базис ещё не отражён:
## колёса, ступицы и мост сразу ставятся в положение модели, иначе у только что поставленной машины они разъезжаются (IMG_2760).
func _ready() -> void: _rest_pose()
func _rest_pose() -> void:
	if not v2: return
	for w: VehicleWheel3D in wheels: w.transform = Transform3D(Basis(Vector3.RIGHT, Vector3.UP, Vector3.FORWARD), Vector3(w.position.x, ModelHD785.R, w.position.z))
	_follow_wheels()

## Ступицы и мост — по физическим колёсам. Узел VehicleWheel3D отражён по Z (см. _wvis), детали ступиц записаны в осях машины.
func _follow_wheels() -> void:
	if hubs.is_empty() or wheels.size() < 6: return
	for i in hubs.size():                                    # wheels[0] — правое переднее, wheels[3] — левое
		var wt: Transform3D = wheels[i * 3].transform; var ax := wt.basis.x * signf(wt.basis.x.x)
		hubs[i].transform = Transform3D(Basis(Vector3.UP, atan2(-ax.z, ax.x)), wt.origin)
	for q: Array in spin:
		var w: Transform3D = wheels[q[1]].transform; var c := w.origin
		if q[1] % 3 != 0: c.x = 0.0                             # задние ступицы: начало — середина моста
		q[0].transform = Transform3D(w.basis * Basis.from_scale(Vector3(1, 1, -1)), c)
	if axle != null:
		var r: float = (wheels[1].position.y + wheels[2].position.y) * 0.5; var l: float = (wheels[4].position.y + wheels[5].position.y) * 0.5
		axle.transform = Transform3D(Basis(Vector3.BACK, atan2(l - r, 2.0 * 1.735)), Vector3(0, (l + r) * 0.5, wheels[1].position.z))

var trips_done := 0      # рейсов с начала игры (для PLM в отчёте VHMS)
func _process(_dt: float) -> void:
	for c in cyls: c.update()
	_follow_wheels()
	_cab_t -= _dt
	if _cab_t <= 0.0: _cab_t = 1.0; _cab_driver_update()

## Водитель в кабине (виден через стёкла): закреплённый за машиной водитель дежурной бригады сидит на сиденье модели,
## руки на руле, ноги на педалях (обратная кинематика, как в пикапах). Двигатель заглушён (стоянка, пересменка) — кабина пустая
var cab_driver = null
var _cab_crew := ""
var _cab_t := randf() * 1.0
static var _cab_seat := {}
func _cab_driver_update() -> void:
	if v2: return                                            # заказчик 24.12.2026: «Пока водителя убери» — в новой модели он вставал под машиной; вернуть после посадки в новое кресло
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
		cab_driver.visible = not vhms_in_cab and not bool(get("at_service")) and (not at_park or (sh != null and sh.cleared(self)) or G.world.args.has("seatshow"))
		cab_driver.seat["rest"] = at_park or bool(get("vhms_hold"))                # стоит на линии готовности — руки на бёдрах, не на руле

func add_load(t: float, mat: String) -> void:
	load_t += t; load_type = mat
	if G.world.get("wear"): G.world.wear.on_load(self, t, mat)   # износ футеровки кузова
	mass = empty_mass + load_t * 1000.0
	_update_load()

## Площадка перед кабиной и настил расширенного бокового прохода с ограждением (в исходной модели к двери кабины не пройти;
## перила перед кабиной укорочены, боковые отодвинуты, зеркало поднято — tools/models/hd785_walkway.py)
static func _walkway(vis: Node3D) -> void:
	var M := Kit.mats(); var Y: Material = M.yellow; var S: Material = M.steel
	var k := Kit.new()
	k.box(S, Vector3(1.83, 0.06, 0.49), Vector3(2.505, 3.17, 4.705))           # настил площадки перед кабиной
	k.box(S, Vector3(0.27, 0.06, 2.56), Vector3(3.285, 3.17, 3.18))            # расширение бокового прохода
	k.box(Y, Vector3(1.83, 0.14, 0.04), Vector3(2.505, 3.08, 4.95))            # обвязка настила
	k.box(Y, Vector3(0.04, 0.14, 3.05), Vector3(3.42, 3.08, 3.425))
	for x in [1.62, 2.5, 3.40]: k.box(Y, Vector3(0.05, 1.0, 0.05), Vector3(x, 3.7, 4.93))   # стойки ограждения
	k.box(Y, Vector3(0.05, 1.0, 0.05), Vector3(3.40, 3.7, 4.28))
	for y in [4.195, 3.70]:                                                    # поручень и средняя перекладина
		k.box(Y, Vector3(1.8, 0.05, 0.05), Vector3(2.51, y, 4.93))
		k.box(Y, Vector3(0.05, 0.05, 1.35), Vector3(3.40, y, 4.275))
	k.box(Y, Vector3(1.8, 0.12, 0.03), Vector3(2.51, 3.26, 4.935))             # бортик
	k.box(Y, Vector3(0.03, 0.12, 1.35), Vector3(3.405, 3.26, 4.275))
	# кронштейн левого зеркала: стойка на угловой стойке ограждения до поднятого кронштейна зеркала (над головой идущего)
	k.box(Y, Vector3(0.06, 0.98, 0.06), Vector3(3.40, 4.69, 4.28))
	k.box(Y, Vector3(0.32, 0.06, 0.06), Vector3(3.26, 5.17, 4.30))
	var mi := k.build(vis); mi.set_meta("part_boxes", [])

# ---------- посадка в кабину по лестнице и выход (инженер VHMS, водитель на пересменке) ----------
var _board_par: Node = null
var cab_light: OmniLight3D = null
var _laptop: Node3D = null
var _laptop_bar: MeshInstance3D = null
var _laptop_txt: Label3D = null
func _vis() -> Node3D: return get_node("Visual") as Node3D
func _ladder_ground_y() -> float:
	var vis := _vis(); var gw: Vector3 = vis.global_transform * Vector3(LADDER.x, 0.0, LADDER.z)
	return vis.to_local(Vector3(gw.x, G.world.ground_at(gw.x, gw.z), gw.z)).y
## Дверь: ось петель, ручка (вертикальный поручень у переднего края, на двери в осях петель), наибольший угол открывания —
## передний край не доходит до ограждения бокового прохода (x 3,40)
const DOOR_HINGE := Vector3(2.74, 0.0, 3.16)
const DOOR_HANDLE := Vector3(0.035, 4.06, 0.64)       # в осях двери (от оси петель): середина поручня
const DOOR_OPEN := 1.0                                 # 57°
func door_point(local: Vector3, ang := -1.0) -> Vector3:
	var a := door_angle if ang < 0.0 else ang
	return DOOR_HINGE + Basis(Vector3.UP, a) * local
func door_set(a: float) -> void:
	door_angle = a
	if door_pivot != null: door_pivot.rotation.y = a
## Геометрия лестницы на бампере (оси модели, по сетке hd785_chassis.glb): откидная нижняя ступень и пять ступеней между
## боковинами (x 1,14–1,56), верх ступеней; хват — за передние кромки боковин, выше площадки — за стойки поручней
const LADDER_RUNGS := [[0.72, 4.85], [1.57, 4.89], [1.89, 4.89], [2.21, 4.89], [2.53, 4.89], [2.85, 4.89]]
func ladder_spec(gy: float) -> Dictionary:
	return {"yaw": PI, "rungs": LADDER_RUNGS, "ladder_x": 1.35, "foot_dx": 0.085, "ground": gy, "pel_z": 5.24,
		"rail": [1.17, 1.53], "rail_z": 5.01, "rail_y": [1.42, 4.1], "rail_split": 3.3, "rail_hi": [1.09, 1.61], "rail_hi_z": 4.99,
		"top": Vector3(1.35, DECK_Y, 4.72), "top_rail": [Vector3(1.09, 3.95, 4.99), Vector3(1.61, 3.95, 4.99)]}
## Подъём: подход к лестнице на бампере, лицом к ней — подъём по ступеням с перехватом поручней, шаг на площадку,
## по площадке и боковому проходу к двери; laptop — инженер VHMS садится на сиденье стажёра с ноутбуком
func board(w, laptop := false) -> void:
	var vis := _vis()
	_board_par = w.get_parent()
	var gt: Transform3D = w.global_transform
	_board_par.remove_child(w); vis.add_child(w); w.global_transform = gt
	if w.name_label != null: w.name_label.visible = false                       # на технике табличка с именем не нужна (уходит в козырёк)
	if laptop: w.bag_make()                                                      # сумка с ноутбуком и кабелем — на спине, ремень через плечо и грудь
	var gy := _ladder_ground_y()
	if str(G.world.args.get("ladfrom", "")) in ["deck", "cab"]:                           # отладка: съёмка от площадки (подъём уже проверен)
		w.position = Vector3(1.35, DECK_Y, 4.72); w.rotation = Vector3(0, PI, 0)
	else:
		await w.walk_to(Vector3(LADDER.x, gy, LADDER.z + 0.3)); await w.walk_to(Vector3(LADDER.x, gy, 5.24))
		await w.turn_to(PI)                                                      # лицом к лестнице
		G.world.ev_shot("vhms", w.global_position, w.global_rotation.y, Vector3(2.6, 1.6, 5.5), 1.6)
		await w.ladder_up(ladder_spec(gy))
	for pt in DOOR_PATH.slice(0, 2): await w.walk_to(pt)
	if str(G.world.args.get("ladfrom", "")) == "cab" and laptop:                 # отладка: съёмка с посадки (дверь и вход уже проверены)
		door_set(DOOR_OPEN); vhms_in_cab = true
		var sd := _driver_seat(); var seat := sd.duplicate(); seat["rest"] = true
		w.rotation = Vector3.ZERO; w.seat = seat; w.set("_seat_placed", false)
		await _wait(0.5)
		_bag_free(w, Transform3D(Basis.IDENTITY, (sd.hip as Vector3) + Vector3(-0.02, 0.43, 0.345)))
		await _wait(0.5)
	else:
		await _open_door(w)
		G.world.ev_shot("vhms_door", w.global_position, w.global_rotation.y + 0.9, Vector3(2.5, 1.2, 4.5), 1.3)
		await _enter_cab(w, laptop)
	_cab_light(true)
	if laptop: await _vhms_connect(w)
	else: w.visible = false
# ---------- кабина: дверь на петлях, вход, посадка в водительское кресло, ноутбук и кабель VHMS ----------
## Порядок как у живого человека: открыть дверь за ручку (кисть идёт вместе с ручкой, стопы не скользят), шагнуть через
## порог по одной ноге, держась за проём; снять сумку; сесть, перенося таз через подлокотник; только после посадки — руки
## к сумке и ноутбуку; кабель — сначала в ноутбук, затем разъём к гнезду, выравнивание по оси, ввод. Выход — обратно.
const SOCKET := Vector3(1.872, 3.56, 3.52)                  # разъём выгрузки VHMS на боковине пульта (гнездо смотрит к водителю, +x)
const CAB_FLOOR := 3.27
var vhms_in_cab := false
var _cable: CableRope = null
var _lap: Node3D = null
var _lap_lid: Node3D = null
func _tw(sec: float, f: Callable) -> void:                  # плавный ход 0..1 за sec
	var tw := create_tween()
	tw.tween_method(func(u: float) -> void: f.call(u * u * (3.0 - 2.0 * u)), 0.0, 1.0, sec)
	await tw.finished
func _wait(sec: float) -> void:
	await get_tree().create_timer(sec, false).timeout
## Боковое направление тела (вправо) для курса yaw
static func _right(yaw: float) -> Vector3: return Basis(Vector3.UP, yaw) * Vector3(-1, 0, 0)
func _hand_side(w, i: int) -> Vector3:                      # кисть опущена вдоль тела
	return (w.lad.pelvis as Vector3) + Basis(Vector3.UP, float(w.lad.yaw)) * Vector3(0.24 if i == 0 else -0.24, -0.16, 0.03)
func _open_door(w) -> void:
	await w.walk_to(Vector3(3.0, DECK_Y, 4.04))
	var hp := door_point(DOOR_HANDLE)
	await w.turn_to(atan2(hp.x - w.position.x, hp.z - w.position.z))
	w._lad_from_pose(w.rotation.y)
	var wrist := func(a: float) -> Vector3: return door_point(DOOR_HANDLE + Vector3(0.055, -0.02, -0.02), a)
	await w._lad_move("hand", 0, wrist.call(0.0), 0.6, Vector3(0.04, 0.05, 0.04))       # левая — за поручень двери
	await _wait(0.2)
	var p0: Vector3 = w.lad.pelvis
	await _tw(1.2, func(u: float) -> void:                                                 # тянет на себя: дверь поворачивается на петлях
		var a := 0.55 * u; door_set(a); w.lad.hand[0] = wrist.call(a); w.lad.pelvis = p0 + Vector3(0.03, -0.02, 0.06) * u)
	var edge := func(a: float) -> Vector3: return door_point(Vector3(0.06, 4.28, 0.68), a)
	await w._lad_move("hand", 1, edge.call(0.55), 0.5, Vector3(0.04, 0.04, 0.0))         # правая ладонь — на кромку двери
	w._lad_move("hand", 0, _hand_side(w, 0), 0.5, Vector3.ZERO)                          # левая отпускает
	var rt := _right(float(w.lad.yaw))
	w._lad_pel_to((w.lad.pelvis as Vector3) + rt * 0.12, 0.9)
	await w._lad_move("foot", 1, (w.lad.foot[1] as Vector3) + rt * 0.16, 0.6, Vector3.ZERO, 0.08)   # шаг вправо: дверь идёт мимо
	var p1: Vector3 = w.lad.pelvis
	await _tw(1.0, func(u: float) -> void:                                                 # доводит дверь до упора
		var a := lerpf(0.55, DOOR_OPEN, u); door_set(a); w.lad.hand[1] = edge.call(a); w.lad.pelvis = p1 + rt * 0.03 * u)
	await w._lad_move("foot", 0, (w.lad.foot[0] as Vector3) + rt * 0.14, 0.6, Vector3.ZERO, 0.08)
	await w._lad_release()
	w.lad = {}
func _enter_cab(w, laptop: bool) -> void:
	await w.walk_to(Vector3(2.98, DECK_Y, 3.62)); await w.turn_to(-PI / 2)                # лицом в кабину; левая сторона — к переду машины
	w._lad_from_pose(-PI / 2)
	await w._lad_move("hand", 0, Vector3(2.77, 4.5, 3.9), 0.5, Vector3(0.05, 0.04, 0.0))  # левая — за передний край проёма
	await w._lad_move("hand", 1, Vector3(2.76, 4.42, 3.12), 0.5, Vector3(0.05, 0.04, 0.0)) # правая — за стойку у петель
	w._lad_pel_to(Vector3(2.82, DECK_Y + 0.9, 3.42), 0.9)
	await w._lad_move("foot", 1, Vector3(2.56, CAB_FLOOR + 0.085, 3.36), 0.9, Vector3(0.04, 0, 0), 0.17)   # правая нога — через порог
	w._lad_pel_to(Vector3(2.64, CAB_FLOOR + 0.92, 3.47), 0.9)
	await w._lad_move("foot", 0, Vector3(2.57, CAB_FLOOR + 0.085, 3.6), 0.9, Vector3(0.04, 0, 0), 0.15)    # левая следом
	await w._lad_move("hand", 1, _hand_side(w, 1), 0.5, Vector3.ZERO)
	if laptop and w.bag != null:                                                           # сумку — со спины в правую руку
		await w._lad_move("hand", 1, w._skel_to_par(w._bone_pt("upperarm.R", Vector3(0.05, 0.04, 0.1))), 0.5, Vector3.ZERO)
		w.bag_auto = false; w._bag_from = w.bag.transform; w._bag_blend = 0.6; w.bag_mode = "hand"; w.bag_hand = 1
		await w._lad_move("hand", 1, _hand_side(w, 1) + Vector3(0.0, 0.02, 0.0), 0.8, Vector3.ZERO)
	# посадка: левая — на подлокотник у двери, таз — над подлокотником к подушке, корпус разворачивается к рулю
	await w._lad_move("hand", 0, Vector3(2.53, 3.9, 3.12), 0.5, Vector3.ZERO)
	var sd := _driver_seat()
	var hip: Vector3 = sd.hip; var fl: float = sd.floor; var pz: float = sd.pedal_z
	var pA: Vector3 = w.lad.pelvis; var pB := Vector3(2.4, 4.02, 3.24)
	w._lad_move("foot", 1, Vector3(hip.x - 0.12, fl + 0.085, 3.55), 1.4, Vector3(0, 0, 0), 0.06)
	var yaw0: float = w.lad.yaw
	var hold := func(u: float) -> Vector3:                                                 # сумка в правой руке — у правого бедра, над подлокотником
		return (w.lad.pelvis as Vector3) + Basis(Vector3.UP, float(w.lad.yaw)) * Vector3(-0.2, 0.02 + 0.1 * u, 0.12 * u)
	await _tw(1.4, func(u: float) -> void:
		w.lad.pelvis = pA.lerp(pB, u) + Vector3(0, 0.05 * sin(u * PI), 0); w.lad.yaw = lerp_angle(yaw0, 0.0, u * 0.6)
		if laptop: w.lad.hand[1] = hold.call(u))
	w._lad_move("foot", 0, Vector3(hip.x + 0.14, fl + 0.085, pz), 1.2, Vector3(0, 0, 0), 0.08)
	await _tw(1.2, func(u: float) -> void:
		w.lad.pelvis = pB.lerp(hip, u); w.lad.yaw = lerp_angle(yaw0, 0.0, 0.6 + 0.4 * u)
		if laptop: w.lad.hand[1] = hold.call(1.0))
	await w._lad_move("foot", 1, Vector3(hip.x - 0.14, fl + 0.085, pz), 0.7, Vector3.ZERO, 0.05)
	vhms_in_cab = laptop
	# сидит: дальше поза сидя (ноги у педалей); руки — на бёдрах, сумка на коленях
	var seat := sd.duplicate(); seat["rest"] = true
	if laptop:
		var hr: Vector3 = w._skel_to_par(w.skel.get_bone_global_pose(w.bi["hand.R"]).origin)
		seat["hand_tg"] = [null, hr]; seat["hand_curl"] = [0.3, 0.95]
	w.lad = {}; w.rotation = Vector3.ZERO
	w.seat = seat; w.set("_seat_placed", false)
	if laptop:
		await _seat_hand(w, 1, hip + Vector3(-0.02, 0.47, 0.30), 0.7)                     # сумку — на колени
		_bag_free(w, Transform3D(Basis.IDENTITY, hip + Vector3(-0.02, 0.43, 0.345)))
		await _seat_hand(w, 1, null, 0.5)
func _driver_seat() -> Dictionary:
	if _cab_seat.is_empty(): _cab_seat = AuxVehicle.seat_def("hd785", "hd785_chassis")
	return _cab_seat.duplicate()
## Кисть сидящего — к точке (оси машины) за sec; null — рука возвращается на бедро
func _seat_hand(w, i: int, to, sec: float, curl := 0.9) -> void:
	var s: Dictionary = w.seat
	if not s.has("hand_tg"): s["hand_tg"] = [null, null]; s["hand_curl"] = [0.4, 0.4]
	var cur = (s.hand_tg as Array)[i]
	var from: Vector3 = cur if cur != null else w._skel_to_par(w.skel.get_bone_global_pose(w.bi["hand." + ("L" if i == 0 else "R")]).origin)
	var dst: Vector3 = to if to != null else (s.hip as Vector3) + Vector3((0.13 if i == 0 else -0.13), 0.13, 0.3)
	(s.hand_curl as Array)[i] = 0.3
	await _tw(sec, func(u: float) -> void: (s.hand_tg as Array)[i] = from.lerp(dst, u) + Vector3(0, 0.04 * sin(u * PI), 0))
	(s.hand_curl as Array)[i] = curl if to != null else 0.3
	if to == null: (s.hand_tg as Array)[i] = null
## Сумка остаётся лежать (родитель — машина): xf — в осях машины
func _bag_free(w, xf: Transform3D) -> void:
	w.bag_set("free", 1, _vis(), xf)
func _bag_take(w, hand: int) -> void:                     # сумку — в руку (плавно от текущего положения)
	var gt: Transform3D = w.bag.global_transform
	w.bag_set("hand", hand)
	w.bag.global_transform = gt; w._bag_from = w.bag.transform; w._bag_blend = 0.4
## Ноутбук: корпус, клавиатура, крышка на петлях (закрыта/открыта), экран программы VHMS, полоса хода выгрузки
func _laptop_make() -> Node3D:
	var M := Kit.mats()
	var root := Node3D.new(); root.name = "VhmsLaptop"; _vis().add_child(root)
	var k := Kit.new()
	k.box(M.black_paint, Vector3(0.33, 0.022, 0.23), Vector3(0, 0.011, 0))
	k.box(M.steel, Vector3(0.29, 0.003, 0.12), Vector3(0, 0.0235, 0.03))
	k.box(M.steel, Vector3(0.09, 0.002, 0.06), Vector3(0, 0.0235, -0.07))
	k.box(M.steel, Vector3(0.004, 0.008, 0.014), Vector3(-0.165, 0.011, 0.0))            # гнездо кабеля (справа)
	k.build(root)
	var lid := Node3D.new(); lid.position = Vector3(0, 0.022, 0.115); lid.rotation.x = -PI / 2; root.add_child(lid)   # закрыта
	var k2 := Kit.new(); k2.box(M.black_paint, Vector3(0.33, 0.215, 0.012), Vector3(0, 0.1075, 0.006)); k2.build(lid)
	var scr := MeshInstance3D.new(); var q := QuadMesh.new(); q.size = Vector2(0.30, 0.185); scr.mesh = q
	var sm := StandardMaterial3D.new(); sm.albedo_color = Color(0.05, 0.12, 0.22); sm.emission_enabled = true
	sm.emission = Color(0.22, 0.42, 0.7); sm.emission_energy_multiplier = 1.4; sm.roughness = 0.2
	scr.material_override = sm; scr.position = Vector3(0, 0.1075, -0.0005); scr.rotation.y = PI; lid.add_child(scr)
	var bar := MeshInstance3D.new(); var bq := QuadMesh.new(); bq.size = Vector2(0.24, 0.012); bar.mesh = bq
	var bm := StandardMaterial3D.new(); bm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; bm.albedo_color = Color(0.35, 0.95, 0.45); bar.material_override = bm
	bar.position = Vector3(0, 0.06, -0.0012); bar.rotation.y = PI; lid.add_child(bar); _laptop_bar = bar
	var tx := Label3D.new(); tx.text = "VHMS Technical Analysis Tool\nПодключение…"; tx.font_size = 22; tx.pixel_size = 0.0006
	tx.modulate = Color(0.9, 0.95, 1.0); tx.outline_size = 0; tx.position = Vector3(0, 0.13, -0.0012); tx.rotation.y = PI; tx.shaded = false
	lid.add_child(tx); _laptop_txt = tx
	_lap = root; _lap_lid = lid; _laptop = root
	return root
## Разъём в кисти: точка перед кулаком по направлению ввода; ось +z разъёма — направление ввода
func _plug_xf(tip: Vector3, dir: Vector3, roll := 0.0) -> Transform3D:
	var z := dir.normalized(); var x := z.cross(Vector3.UP); if x.length() < 0.1: x = Vector3.RIGHT
	x = x.normalized(); var y := z.cross(x)
	return Transform3D(Basis(x, y, z).rotated(z, roll), tip)
func _vhms_connect(w) -> void:
	var s: Dictionary = w.seat; var hip: Vector3 = s.hip
	s["lean"] = Vector3(0.12, 0.0, 0.0); s["look"] = Vector2(0.5, -0.5)
	var bag_top := Vector3(1.52, 3.71 + 0.30, 3.2)                                          # сумка — на сиденье стажёра (рядом справа)
	var bxf: Transform3D = w.bag.transform                                                    # сумка лежит на коленях (оси машины)
	await _seat_hand(w, 1, bxf * Vector3(0.0, 0.05, -0.045) + Vector3(0, 0.075, 0), 0.6, 0.95)   # кисть — к ручке
	_bag_take(w, 1)
	s["lean"] = Vector3(0.12, 0.0, -0.22)
	await _seat_hand(w, 1, bag_top + Vector3(0, 0.1, 0.0), 1.0)
	await _seat_hand(w, 1, bag_top + Vector3(0, 0.06, 0.0), 0.5)
	_bag_free(w, Transform3D(Basis.IDENTITY, bag_top - Vector3(0, 0.0, -0.045)))
	await _wait(0.2)
	# ноутбук — из сумки на колени, крышку открыть двумя руками
	var lap := _laptop_make(); lap.visible = false
	await _seat_hand(w, 1, bag_top + Vector3(0.0, 0.02, -0.03), 0.5, 0.6)
	lap.visible = true
	var lap_on := hip + Vector3(0.0, 0.17, 0.36)
	var src := bag_top + Vector3(0.0, -0.05, -0.04)
	s["lean"] = Vector3(0.12, 0.0, -0.1)
	await _tw(1.1, func(u: float) -> void:
		var p := src.lerp(lap_on, u) + Vector3(0, 0.12 * sin(u * PI), 0)
		lap.position = p; lap.rotation = Vector3(0, 0, PI * 0.5 * (1.0 - u))
		(s.hand_tg as Array)[1] = p + Vector3(-0.17, 0.02, 0.0))
	s["lean"] = Vector3(0.18, 0.0, 0.0); s["look"] = Vector2(0.45, 0.0)
	await _seat_hand(w, 0, lap_on + Vector3(0.1, 0.03, 0.11), 0.5, 0.5)
	await _seat_hand(w, 1, lap_on + Vector3(-0.1, 0.03, 0.11), 0.3, 0.5)
	await _tw(0.8, func(u: float) -> void:
		_lap_lid.rotation.x = lerpf(-PI / 2, 0.28, u)
		(s.hand_tg as Array)[0] = lap_on + Basis(Vector3.RIGHT, _lap_lid.rotation.x) * Vector3(0.1, 0.02, 0.0) + Vector3(0.1 * 0.0, 0.03, 0.115) + Vector3(0, 0.15 * sin(u * PI * 0.5), 0)
		(s.hand_tg as Array)[1] = (s.hand_tg as Array)[0] + Vector3(-0.2, 0, 0))
	# кабель: из кармана сумки; штекер — в гнездо ноутбука (справа), затем разъём — к гнезду на пульте
	var pocket := bag_top + Vector3(0.0, -0.12, -0.1)
	await _seat_hand(w, 1, pocket + Vector3(0, 0.06, 0), 0.8, 0.8)
	_cable = CableRope.new(1.25); _vis().add_child(_cable); _cable.setup(pocket, pocket + Vector3(0, -0.05, 0.02))
	_cable.floor_y = CAB_FLOOR
	_cable.boxes = [AABB(Vector3(1.94, 3.54, 2.88), Vector3(0.54, 0.12, 0.52)), AABB(Vector3(1.30, 3.61, 3.08), Vector3(0.44, 0.10, 0.42)),
		AABB(Vector3(1.67, 3.27, 3.38), Vector3(0.2, 0.36, 0.54)), AABB(Vector3(1.37, 3.27, 3.14), Vector3(0.3, 0.34, 0.32))]
	_cable.spheres = func() -> Array: return _body_spheres(w)
	var hand_plug := func(dir: Vector3, roll := 0.0) -> Transform3D:
		return _plug_xf(((s.hand_tg as Array)[1] as Vector3) + dir.normalized() * 0.085, dir, roll)
	var port := lap_on + Vector3(-0.165, 0.011, 0.0)
	_cable.end_a = func() -> Transform3D: return hand_plug.call(Vector3(1, 0, 0))
	_cable.end_b = func() -> Transform3D: return Transform3D(Basis(Vector3.UP, PI * 0.5), pocket)
	s["look"] = Vector2(0.5, -0.4)
	await _seat_hand(w, 1, port + Vector3(-0.07 - 0.085, 0.0, 0.0), 0.9, 0.85)          # штекер — напротив гнезда ноутбука
	await _seat_hand(w, 1, port + Vector3(-0.004 - 0.085, 0.0, 0.0), 0.35, 0.85)         # ввод по оси
	_cable.end_a = func() -> Transform3D: return _plug_xf(port + Vector3(-0.004, 0, 0), Vector3(1, 0, 0))
	# второй конец: из кармана, к гнезду на боковине пульта; подвод на 7 см, совмещение ключа (поворот), ввод
	await _seat_hand(w, 1, pocket + Vector3(0, 0.06, 0), 0.8, 0.85)
	_cable.end_b = func() -> Transform3D: return hand_plug.call(Vector3(-1, 0, 0), _plug_roll)
	_plug_roll = 0.9
	s["lean"] = Vector3(0.3, 0.0, -0.2); s["look"] = Vector2(0.7, -0.6)
	await _seat_hand(w, 1, SOCKET + Vector3(0.07 + 0.085, 0.0, 0.0), 1.2, 0.85)
	await _tw(0.5, func(u: float) -> void: _plug_roll = lerpf(0.9, 0.0, u))                # ключ разъёма — по пазу гнезда
	await _seat_hand(w, 1, SOCKET + Vector3(0.008 + 0.085, 0.0, 0.0), 0.4, 0.85)         # ввод только при совпадении
	_cable.end_b = func() -> Transform3D: return _plug_xf(SOCKET + Vector3(0.008, 0, 0), Vector3(-1, 0, 0))
	await _wait(0.3)
	if _laptop_txt != null: _laptop_txt.text = "VHMS Technical Analysis Tool\nКонтроллер подключён"
	# проверка и руки — к клавиатуре: дальше поза «ноутбук на коленях» (печатает)
	s.erase("lean"); s.erase("look")
	await _seat_hand(w, 1, null, 0.6)
	s.erase("hand_tg"); s.erase("hand_curl"); s["rest"] = false; s["laptop"] = lap_on + Vector3(0, 0.024, -0.02)
var _plug_roll := 0.0
## Бёдра и колени сидящего — сферы для кабеля (кабель ложится на ноги, а не проходит сквозь них)
func _body_spheres(w) -> Array:
	var out := []
	if w == null or not is_instance_valid(w) or w.skel == null: return out
	var inv := _vis().global_transform.affine_inverse()
	for sd in ["L", "R"]:
		var a: Vector3 = inv * (w.skel.global_transform * w.skel.get_bone_global_pose(w.bi["thigh." + sd]).origin)
		var b: Vector3 = inv * (w.skel.global_transform * w.skel.get_bone_global_pose(w.bi["shin." + sd]).origin)
		for t in [0.15, 0.45, 0.75, 1.0]: out.append([a.lerp(b, t), 0.075 - 0.012 * t])
	return out
func _vhms_disconnect(w) -> void:
	var s: Dictionary = w.seat; var hip: Vector3 = s.hip
	s.erase("laptop"); s["rest"] = true
	var lap_on := hip + Vector3(0.0, 0.17, 0.36)
	var bag_top := Vector3(1.52, 3.71 + 0.30, 3.2)
	var pocket := bag_top + Vector3(0.0, -0.12, -0.1)
	s["lean"] = Vector3(0.3, 0.0, -0.2); s["look"] = Vector2(0.7, -0.6)
	await _seat_hand(w, 1, SOCKET + Vector3(0.008 + 0.085, 0.0, 0.0), 1.0, 0.85)
	if _cable != null: _cable.end_b = func() -> Transform3D: return _plug_xf((((w.seat.hand_tg as Array)[1]) as Vector3) + Vector3(-0.085, 0, 0), Vector3(-1, 0, 0))
	await _seat_hand(w, 1, SOCKET + Vector3(0.08 + 0.085, 0.0, 0.0), 0.4, 0.85)          # вывод по оси
	await _seat_hand(w, 1, pocket + Vector3(0, 0.06, 0), 1.0, 0.85)
	if _cable != null: _cable.end_b = func() -> Transform3D: return Transform3D(Basis(Vector3.UP, PI * 0.5), pocket)
	s["look"] = Vector2(0.5, -0.4); s["lean"] = Vector3(0.15, 0.0, 0.0)
	var port := lap_on + Vector3(-0.165, 0.011, 0.0)
	await _seat_hand(w, 1, port + Vector3(-0.004 - 0.085, 0, 0), 0.8, 0.85)
	if _cable != null: _cable.end_a = func() -> Transform3D: return _plug_xf((((w.seat.hand_tg as Array)[1]) as Vector3) + Vector3(0.085, 0, 0), Vector3(1, 0, 0))
	await _seat_hand(w, 1, port + Vector3(-0.07 - 0.085, 0, 0), 0.35, 0.85)
	await _seat_hand(w, 1, pocket + Vector3(0, 0.06, 0), 0.9, 0.85)
	if _cable != null: _cable.queue_free(); _cable = null                                  # кабель — в карман сумки
	# крышку закрыть, ноутбук — в сумку, сумку — в руку
	await _seat_hand(w, 0, lap_on + Vector3(0.1, 0.2, 0.08), 0.5, 0.5)
	await _tw(0.6, func(u: float) -> void: if _lap_lid != null: _lap_lid.rotation.x = lerpf(0.28, -PI / 2, u))
	await _seat_hand(w, 0, null, 0.5)
	await _seat_hand(w, 1, lap_on + Vector3(-0.17, 0.02, 0.0), 0.5, 0.8)
	var lap := _lap
	await _tw(1.0, func(u: float) -> void:
		var p := lap_on.lerp(bag_top + Vector3(0.0, -0.05, -0.04), u) + Vector3(0, 0.12 * sin(u * PI), 0)
		if lap != null: lap.position = p; lap.rotation = Vector3(0, 0, PI * 0.5 * u)
		(s.hand_tg as Array)[1] = p + Vector3(-0.17, 0.02, 0.0))
	if _lap != null: _lap.queue_free(); _lap = null; _laptop = null
	s["lean"] = Vector3(0.12, 0.0, -0.22)
	await _seat_hand(w, 1, bag_top + Vector3(0, 0.06, -0.045), 0.6, 0.95)
	_bag_take(w, 1)
	s["lean"] = Vector3(0.1, 0.0, 0.0)
	await _seat_hand(w, 1, hip + Vector3(-0.02, 0.47, 0.30), 0.9, 0.95)                 # сумка — на колени
	s.erase("lean"); s.erase("look")
	vhms_in_cab = false
func _leave_cab(w) -> void:
	var sd: Dictionary = w.seat if not w.seat.is_empty() else _driver_seat()
	var hip: Vector3 = sd.hip
	var had_bag: bool = w.bag != null and w.bag_mode == "hand"
	# встать: обратный путь посадки — к проёму, лицом наружу, правая нога через порог, левая; держится за проём
	w.seat = {}; w.set("_seat_placed", false)
	w._lad_from_pose(0.0)
	w.lad.pelvis = hip
	var pB := Vector3(2.4, 4.02, 3.24); var pA := Vector3(2.64, CAB_FLOOR + 0.92, 3.47)
	await w._lad_move("hand", 0, Vector3(2.53, 3.9, 3.12), 0.5, Vector3.ZERO)
	w._lad_move("foot", 0, Vector3(2.57, CAB_FLOOR + 0.085, 3.6), 1.0, Vector3.ZERO, 0.08)
	await _tw(1.2, func(u: float) -> void: w.lad.pelvis = hip.lerp(pB, u); w.lad.yaw = lerp_angle(0.0, PI / 2, u * 0.5))
	w._lad_move("foot", 1, Vector3(2.56, CAB_FLOOR + 0.085, 3.36), 1.0, Vector3.ZERO, 0.08)
	await _tw(1.2, func(u: float) -> void: w.lad.pelvis = pB.lerp(pA, u) + Vector3(0, 0.04 * sin(u * PI), 0); w.lad.yaw = lerp_angle(0.0, PI / 2, 0.5 + 0.5 * u))
	if had_bag:                                                                            # сумку — за спину (ремень через голову и плечо)
		w.bag_auto = true; w._bag_from = w.bag.transform; w._bag_blend = 0.7
	await w._lad_move("hand", 0, Vector3(2.77, 4.5, 3.9), 0.5, Vector3(-0.04, 0.04, 0.0))
	await w._lad_move("hand", 1, Vector3(2.76, 4.42, 3.12), 0.5, Vector3(-0.04, 0.04, 0.0))
	w._lad_pel_to(Vector3(2.82, DECK_Y + 0.9, 3.5), 0.9)
	await w._lad_move("foot", 1, Vector3(2.98, DECK_Y + 0.085, 3.52), 0.9, Vector3(-0.04, 0, 0), 0.17)    # правая — на проход
	w._lad_pel_to(Vector3(2.98, DECK_Y + 0.93, 3.62), 0.9)
	await w._lad_move("foot", 0, Vector3(2.99, DECK_Y + 0.085, 3.74), 0.9, Vector3(-0.04, 0, 0), 0.15)
	await w._lad_release()
	w.lad = {}; w.rotation = Vector3(0, PI / 2, 0)
	# закрыть дверь: правой рукой за кромку, тянет к проёму, затем за поручень — до защёлки
	await w.walk_to(Vector3(3.08, DECK_Y, 4.02))
	var hp := door_point(DOOR_HANDLE)
	await w.turn_to(atan2(hp.x - w.position.x, hp.z - w.position.z))
	w._lad_from_pose(w.rotation.y)
	var wrist := func(a: float) -> Vector3: return door_point(DOOR_HANDLE + Vector3(0.055, -0.02, -0.02), a)
	await w._lad_move("hand", 0, wrist.call(door_angle), 0.6, Vector3(0.04, 0.05, 0.04))
	var a0 := door_angle; var p0: Vector3 = w.lad.pelvis
	await _tw(1.3, func(u: float) -> void:
		var a := lerpf(a0, 0.0, u); door_set(a); w.lad.hand[0] = wrist.call(a); w.lad.pelvis = p0 + Vector3(-0.02, 0.0, -0.05) * u)
	await w._lad_release()
	w.lad = {}

func alight(w) -> void:
	var vis := _vis()
	if w.get_parent() != vis:
		_board_par = w.get_parent()
		var gt: Transform3D = w.global_transform
		_board_par.remove_child(w); vis.add_child(w); w.global_transform = gt
	w.visible = true
	if vhms_in_cab and not w.seat.is_empty(): await _vhms_disconnect(w)
	await _leave_cab(w)
	_cab_light(false)
	await w.walk_to(DOOR_PATH[1]); await w.walk_to(DOOR_PATH[0])
	await w.turn_to(PI)                                                          # лицом к лестнице, спуск спиной вперёд
	var gy := _ladder_ground_y()
	await w.ladder_down(ladder_spec(gy))
	await w.walk_to(Vector3(LADDER.x + 0.8, gy, LADDER.z + 0.8))
	if _board_par != null and is_instance_valid(_board_par):
		var gt2: Transform3D = w.global_transform
		vis.remove_child(w); _board_par.add_child(w); w.global_transform = gt2
	if w.name_label != null: w.name_label.visible = true
## Плафон кабины (в кабине человек): мягкий тёплый свет — иначе на кадре изнутри кабина чёрная
func _cab_light(on: bool) -> void:
	if on and cab_light == null:
		cab_light = OmniLight3D.new(); cab_light.position = Vector3(1.92, 4.5, 3.1); cab_light.omni_range = 2.2
		cab_light.light_energy = 0.9; cab_light.light_color = Color(1.0, 0.92, 0.8); cab_light.shadow_enabled = false
		_vis().add_child(cab_light)
	if cab_light != null: cab_light.visible = on
## Ноутбук на коленях инженера: экран программы VHMS с ходом выгрузки, кабель к разъёму выгрузки на пульте
func _laptop_on(on: bool) -> void:
	if not on:
		if _laptop != null: _laptop.queue_free(); _laptop = null
		return
	if _laptop != null: return
	var vis := _vis(); var M := Kit.mats()
	var root := Node3D.new(); root.name = "VhmsLaptop"; root.position = TRAINER_SEAT.laptop - Vector3(0, 0.024, -0.02); vis.add_child(root)
	var k := Kit.new()
	k.box(M.black_paint, Vector3(0.33, 0.022, 0.23), Vector3(0, 0.011, 0))     # корпус
	k.box(M.steel, Vector3(0.29, 0.003, 0.12), Vector3(0, 0.0235, -0.025))      # клавиатура
	k.box(M.steel, Vector3(0.09, 0.002, 0.06), Vector3(0, 0.0235, 0.075))       # тачпад
	k.build(root)
	var lid := Node3D.new(); lid.position = Vector3(0, 0.022, 0.115); lid.rotation.x = 0.28; root.add_child(lid)   # крышка, откинута назад
	var k2 := Kit.new(); k2.box(M.black_paint, Vector3(0.33, 0.215, 0.012), Vector3(0, 0.1075, 0.006)); k2.build(lid)
	var scr := MeshInstance3D.new(); var q := QuadMesh.new(); q.size = Vector2(0.30, 0.185); scr.mesh = q
	var sm := StandardMaterial3D.new(); sm.albedo_color = Color(0.05, 0.12, 0.22); sm.emission_enabled = true
	sm.emission = Color(0.22, 0.42, 0.7); sm.emission_energy_multiplier = 1.4; sm.roughness = 0.2
	scr.material_override = sm; scr.position = Vector3(0, 0.1075, -0.0005); scr.rotation.y = PI; lid.add_child(scr)
	var bar := MeshInstance3D.new(); var bq := QuadMesh.new(); bq.size = Vector2(0.24, 0.012); bar.mesh = bq
	var bm := StandardMaterial3D.new(); bm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; bm.albedo_color = Color(0.35, 0.95, 0.45); bar.material_override = bm
	bar.position = Vector3(0, 0.06, -0.0012); bar.rotation.y = PI; lid.add_child(bar); _laptop_bar = bar
	var tx := Label3D.new(); tx.text = "VHMS Technical Analysis Tool\nВыгрузка данных…"; tx.font_size = 22; tx.pixel_size = 0.0006
	tx.modulate = Color(0.9, 0.95, 1.0); tx.outline_size = 0; tx.position = Vector3(0, 0.13, -0.0012); tx.rotation.y = PI; tx.shaded = false
	lid.add_child(tx); _laptop_txt = tx
	var gl := OmniLight3D.new(); gl.position = Vector3(0, 0.12, -0.12); gl.omni_range = 0.7; gl.light_energy = 0.35; gl.light_color = Color(0.6, 0.75, 1.0); lid.add_child(gl)
	# кабель: от левого бока ноутбука, провисая, к разъёму на боковине пульта (x 1,67, y 3,45, z 3,62)
	var a := Vector3(0.165, 0.011, -0.03); var b: Vector3 = Vector3(1.668, 3.45, 3.62) - root.position
	var cm := StandardMaterial3D.new(); cm.albedo_color = Color(0.03, 0.03, 0.035); cm.roughness = 0.6
	var prev := a
	for i in range(1, 11):
		var u := float(i) / 10.0
		var p := a.lerp(b, u) + Vector3(0.03 * sin(u * PI), -0.09 * sin(u * PI), 0.0)   # провис кабеля
		var d := p - prev; var L := d.length()
		var seg := MeshInstance3D.new(); var cy := CylinderMesh.new(); cy.top_radius = 0.004; cy.bottom_radius = 0.004; cy.height = L; cy.radial_segments = 6; cy.rings = 1
		seg.mesh = cy; seg.material_override = cm
		var yax := d / L; var xax := yax.cross(Vector3.FORWARD); if xax.length() < 0.1: xax = yax.cross(Vector3.RIGHT)
		xax = xax.normalized(); var zax := xax.cross(yax)
		seg.transform = Transform3D(Basis(xax, yax, zax), (prev + p) * 0.5); root.add_child(seg)
		prev = p
	var plug := MeshInstance3D.new(); var pb := BoxMesh.new(); pb.size = Vector3(0.02, 0.025, 0.035); plug.mesh = pb; plug.material_override = cm
	plug.position = b + Vector3(0.008, 0, 0); root.add_child(plug)
	_laptop = root
## Ход выгрузки на экране ноутбука: 0..1
func laptop_progress(k: float, mb: float, total: float) -> void:
	if _laptop_bar == null or not is_instance_valid(_laptop_bar): return
	_laptop_bar.scale.x = clampf(k, 0.02, 1.0); _laptop_bar.position.x = -0.12 * (1.0 - clampf(k, 0.02, 1.0))
	if _laptop_txt != null: _laptop_txt.text = "VHMS Technical Analysis Tool\nВыгрузка данных: %d%%\n%.1f из %.1f МБ" % [int(k * 100.0), mb, total]

func _update_load() -> void:
	var k := minf(1.15, load_t / capacity)
	load_mi.visible = k > 0.01
	load_mi.scale = Vector3(2.95, maxf(0.01, 1.7 * k), 3.9 * (0.7 + 0.3 * k)); load_mi.position.y = 0.3 + 0.75 * k
	var lm: StandardMaterial3D = load_mat("ore" if load_type == "ore" else "rock").duplicate(); load_mi.material_override = lm
	lm.uv1_scale *= load_mi.scale                                                  # «шапка» растянута масштабом — камни на фото остаются своего размера
	# глыбы 0,4–1,2 м по поверхности «шапки» груза (утоплены на треть), крупнее — ближе к краям (скатываются при погрузке)
	load_rocks.visible = load_mi.visible
	if not load_mi.visible: return
	if load_rocks.multimesh == null:
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = RockShapes.hull(3); mm.instance_count = 18
		load_rocks.multimesh = mm
	load_rocks.material_override = RockMat.stone("ore" if load_type == "ore" else "rock")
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
	var tw := create_tween(); tw.tween_property(body_pivot, "rotation:x", -TruckV2.DUMP if v2 else -0.8, 6.0).set_trans(Tween.TRANS_SINE)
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
