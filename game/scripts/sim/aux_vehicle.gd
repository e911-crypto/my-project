class_name AuxVehicle
extends StaticBody3D
## Вспомогательная техника (бульдозер SD32, погрузчик ZL50GN, УРАЛ ПРМ с КМУ, УАЗ Фермер, автогрейдер СДМ-25):
## сборка модели из узлов Blender (шарниры и точки крепления цилиндров — по построению моделей),
## постановка на стоянку РМУ. Рабочие сценарии подключаются поэтапно.

var number := ""
var model_name := ""
var kind := ""
var kind_name := ""
var status := "idle"
var status_text := "На стоянке"
var fault = null
var engine_hours := 0.0
var fuel := 100.0
var fuel_cap := 100.0
var health := {"engine": 1.0}
var service := false
var at_service := false
var cyls: Array = []
var tracks: Array = []         # гусеницы: слева направо по порядку сборки (x < 0, x > 0)
var sprockets: Array = []
var _tr_p := Vector3.INF
var _tr_yaw := 0.0
var parts := {}
var dims := Vector3(3.0, 3.4, 8.0)
var priority := 2
var parked := true
var home := Vector3.ZERO     # место на стоянке
var home_yaw := 0.0
var blocker = null


static func _glb(dir: String, f: String) -> MeshInstance3D:
	var p := "res://assets/models/%s/%s" % [dir, f]
	return GlbModel.load_merged(p) if ResourceLoader.exists(p) else null

func _part(name: String, dir: String, f: String, pos: Vector3, parent: Node3D = null) -> Node3D:
	var n := Node3D.new(); n.name = name; n.position = pos
	(parent if parent else self).add_child(n)
	var m := _glb(dir, f)
	if m: n.add_child(m)
	parts[name] = n
	return n

func _wheel(dir: String, f: String, x: float, y: float, z: float, flip = null) -> void:
	var n := _part("wheel_%s_%s" % [x, z], dir, f, Vector3(x, y, z))
	if (x < 0.0 if flip == null else flip): n.rotation.y = PI   # наружная сторона колеса — наружу
	wheel_nodes.append([n, y, false, n.rotation.y, 0.0, 3.0])          # узел, радиус, управляемое, разворот, угол качения, база

## Колёса и подвеска: колёса катятся по пройденному пути и поворачиваются по Аккерману (внутреннее — круче), а каждое колесо
## и кузов качаются от настоящей дороги под ними — рельеф, колея, камни (WheelFeel).
## [частота кузова на подвеске, Гц; гашение, доля критического]
const SPRUNG_KINDS := {"uaz": [1.4, 0.30], "hilux": [1.5, 0.32], "l200": [1.5, 0.32], "patriot": [1.4, 0.30], "paz": [1.1, 0.26], "kamaz_bus": [1.0, 0.26], "ural_prm": [1.2, 0.34]}
const STEER_KINDS := ["uaz", "hilux", "l200", "patriot", "paz", "kamaz_bus", "ural_prm", "grader"]
var wheel_nodes: Array = []
var sprung: Node3D = null
var swing: Array = []      # качающиеся мосты и балансиры: [узел, "a" | "b", ось качания, номера двух колёс] — двигает WheelFeel
var _bd_prev := Vector3.INF
var _bd_yaw := 0.0
var _bd_v := 0.0
var feel: WheelFeel = null
var base_xf := Transform3D()         # место по рельефу без качания: у машин без подвески к нему добавляется наклон на шинах (feel.rel)
var _roll_t := 0.0
var _bd_log := 0.0
func _setup_chassis() -> void:
	if kind in STEER_KINDS and not wheel_nodes.is_empty():
		var zmax := -1e9; var zr := 0.0; var nr := 0
		for w in wheel_nodes: zmax = maxf(zmax, (w[0] as Node3D).position.z)
		for w in wheel_nodes:
			var z: float = (w[0] as Node3D).position.z
			if z > zmax - 0.1: w[2] = true
			else: zr += z; nr += 1
		var L := zmax - (zr / nr if nr > 0 else zmax - 3.0)
		for w in wheel_nodes: w[5] = L
	if not SPRUNG_KINDS.has(kind): feel = WheelFeel.make(self); return
	sprung = Node3D.new(); sprung.name = "sprung"; add_child(sprung)
	var wn: Array = wheel_nodes.map(func(w): return w[0])
	for c in get_children():
		if c == sprung or wn.has(c) or not (c is Node3D) or c is CollisionShape3D: continue
		remove_child(c); sprung.add_child(c)
	feel = WheelFeel.make(self)
func _body_dyn(dt: float) -> void:
	if wheel_nodes.is_empty() or dt <= 0.0: return
	var p := global_position
	if _bd_prev == Vector3.INF or p.distance_to(_bd_prev) > 5.0: _bd_prev = p; _bd_yaw = rotation.y; return   # первый кадр или перестановка
	var f := global_transform.basis.z; var fh := Vector2(f.x, f.z).normalized()
	var d := p - _bd_prev
	var sp := clampf(Vector2(d.x, d.z).dot(fh) / dt, -25.0, 25.0)        # скорость вдоль оси машины (задний ход — минус)
	var yr := clampf(angle_difference(_bd_yaw, rotation.y) / dt, -2.0, 2.0)
	_bd_prev = p; _bd_yaw = rotation.y
	var cam := get_viewport().get_camera_3d()
	if (cam == null or cam.global_position.distance_squared_to(p) > 25600.0) and not has_meta("bodylog"):      # дальше 160 м не видно
		_bd_v = sp; if feel != null and feel.ok: feel.rest_pose()
		return
	var tsd := tan(clampf(_steer, -0.6, 0.6))
	for w in wheel_nodes:
		var n: Node3D = w[0]
		w[4] = fmod(float(w[4]) + sp * dt / maxf(0.2, float(w[1])), TAU)
		var st := 0.0
		if w[2]: st = atan2(float(w[5]) * tsd, float(w[5]) - n.position.x * tsd)
		n.transform.basis = Basis(Vector3.UP, st) * Basis(Vector3.RIGHT, float(w[4])) * Basis(Vector3.UP, float(w[3]))
	if kind == "loader" and parts.has("front"): Zl50.fold(self, _steer)          # полурамы складываются в шарнире
	if feel == null: return
	if feel.rigid and base_xf.origin.distance_squared_to(p) > 0.25: base_xf = global_transform; feel.rest_pose()      # поставили в другое место
	var a_long := clampf((sp - _bd_v) / dt, -7.0, 7.0); _bd_v = sp; var a_lat := clampf(sp * yr, -7.0, 7.0); feel.step(dt, sp, a_long, a_lat)
	if has_meta("bodylog"):
		_bd_log += dt
		if _bd_log >= 0.25:
			_bd_log = 0.0; print("BODY v=%.2f a=%.2f alat=%.2f pitch=%.2f° roll=%.2f° steer=%.2f pos=%s" % [sp, a_long, a_lat, rad_to_deg(feel.p), rad_to_deg(feel.r), _steer, Vector2i(int(p.x), int(p.z))])

func _col(size: Vector3, pos: Vector3) -> void:
	var c := CollisionShape3D.new(); var b := BoxShape3D.new(); b.size = size; c.shape = b; c.position = pos; add_child(c)

static func create(s: Dictionary) -> AuxVehicle:
	var v := AuxVehicle.new()
	v.number = s.number; v.model_name = s.model; v.kind = s.kind; v.kind_name = s.get("name", s.kind)
	v.fuel_cap = s.get("fuel_cap", 100.0); v.fuel = v.fuel_cap * 0.8
	match s.kind:
		"dozer":
			Sd32.build(v)                                                    # наружная модель и кабина: scripts/models/sd32.gd
			v._col(Vector3(3.0, 3.4, 6.5), Vector3(0, 1.7, 0.3))
		"loader":
			Zl50.build(v)                                                    # наружная модель, рычажный механизм ковша, кабина: scripts/models/zl50.gd
			v._col(Vector3(3.0, 3.4, 8.0), Vector3(0, 1.7, 0.4))
		"ural_prm":
			Ural.build(v)                                                    # наружная модель, КМУ, кабина: scripts/models/ural.gd
			v._col(Vector3(2.5, 3.1, 9.3), Vector3(0, 1.95, -0.25))
		"uaz":
			Uaz.build(v)                                                     # наружная модель, платформа с тентом, салон: scripts/models/uaz.gd
			v._col(Vector3(1.96, 2.1, 4.85), Vector3(0, 1.25, 0.24))
		"kamaz_bus":
			Kamaz.build(v)                                                   # наружная модель, фургон с салоном, кабина: scripts/models/kamaz.gd
			v._col(Vector3(2.55, 3.1, 8.82), Vector3(0, 1.88, -0.15))
		"paz":
			v._part("body", "paz", "paz_body.glb", Vector3.ZERO)
			v._part("door_front", "paz", "paz_door_front.glb", Vector3(-1.25, 0.40, 1.215))
			for x in [-0.97, 0.97]: v._wheel("paz", "paz_wheel.glb", x, 0.405, 1.85)
			for x in [-0.985, 0.985]: v._wheel("paz", "paz_wheel.glb", x, 0.405, -1.75)
			v._wheel("paz", "paz_wheel.glb", 0.705, 0.405, -1.75, true); v._wheel("paz", "paz_wheel.glb", -0.705, 0.405, -1.75, false)
			v._col(Vector3(2.5, 2.9, 7.0), Vector3(0, 1.45, 0))
		"hilux", "l200", "patriot":
			var k: String = s.kind
			var W: Array = {"hilux": [0.772, 0.388, 1.5425, -1.5425], "l200": [0.76, 0.3745, 1.5, -1.5], "patriot": [0.80, 0.3745, 1.38, -1.62]}[k]
			var D: Array = {"hilux": [[0.927, 0.918, 1.035], [-0.927, 0.918, 1.035], [0.927, 0.925, -0.015], [-0.927, 0.925, -0.015], [0, 1.301, 1.29], [0, 0.665, -2.775]],
				"l200": [[0.907, 0.897, 0.995], [-0.907, 0.897, 0.995], [0.907, 0.897, -0.025], [-0.907, 0.897, -0.025], [0, 1.275, 1.25], [0, 0.66, -2.805]],
				"patriot": [[0.90, 0.945, 0.785], [-0.90, 0.945, 0.785], [0.90, 0.95, -0.265], [-0.90, 0.95, -0.265], [0, 1.315, 1.03], [0, 0.665, -2.93]]}[k]   # УАЗ Пикап: база 3,0 м, откидной задний борт
			v._part("body", k, "%s_body.glb" % k, Vector3.ZERO)
			var names := ["door_fl", "door_fr", "door_rl", "door_rr", "hood", "tailgate"]
			for i in 6: v._part(names[i], k, "%s_%s.glb" % [k, names[i]], Vector3(D[i][0], D[i][1], D[i][2]))
			for x in [-W[0], W[0]]:
				for z in [W[2], W[3]]: v._wheel(k, "%s_wheel.glb" % k, x, W[1], z)
			var gx: float = {"hilux": 0.927, "l200": 0.907, "patriot": 0.900}[k]; var gz := 0.40 if k == "patriot" else 0.51      # знак «Горно-рудные технологии» на передних дверях
			for i in 2: var sd := 1.0 if i == 0 else -1.0; MachineKit.grt(v.parts[names[i]], Vector3(sd * gx, 0.92, gz) - Vector3(D[i][0], D[i][1], D[i][2]), Vector3(0, 0, -sd), 0.42)
			v._col(Vector3(1.9, 1.8, 5.3), Vector3(0, 0.95, 0))
		"grader":
			Sdm25.build(v, s.get("color", "yellow") == "orange")
			v._col(Vector3(2.55, 3.4, 9.6), Vector3(0, 2.0, -0.9))
			# бортовой номер: на бортах капота двигателя и на наклонной корме над сеткой
			HaulTruck._num(v, s.number, 0.24, Vector3(0.592, 2.53, -4.12), PI / 2, Color.BLACK)
			HaulTruck._num(v, s.number, 0.24, Vector3(-0.592, 2.53, -4.12), -PI / 2, Color.BLACK)
			HaulTruck._num(v, s.number, 0.20, Vector3(0, 1.80, -5.60), PI, Color.BLACK)
	v._setup_chassis()
	return v

func _process(_dt: float) -> void:
	if kind == "dozer": _dozer_tick(_dt); _tracks_tick()
	for c in cyls: c.update()
	if driver_fig != null and is_instance_valid(driver_fig):
		driver_fig.visible = moving or v_cur > 0.05 or status != "idle" or G.world.args.has("seatshow")      # на стоянке кабина пустая (--seatshow — отладка)

## Водитель в кабине (пикапы, автобусы): кресло, руль и пол берутся из габаритов деталей модели (<модель>_body.glb.parts.json)
const SEAT_KINDS := ["hilux", "l200", "patriot", "uaz", "paz", "kamaz_bus"]
var driver_fig = null
var seat_data := {}                 # место водителя новых моделей: таз, руль, пол, педали (оси машины)
static func seat_def(dir: String, part_file := "") -> Dictionary:
	var f := FileAccess.open("res://assets/models/%s/%s.glb.parts.json" % [dir, part_file if part_file != "" else dir + "_body"], FileAccess.READ)
	if f == null: return {}
	var parts = JSON.parse_string(f.get_as_text())
	if not (parts is Array): return {}
	var cush := {}; var rim := {}; var mat := {}; var pedal := {}
	var box := func(e: Dictionary) -> AABB:
		var l: Array = e.local; var o: Array = e.xf
		return AABB(Vector3(float(o[9]) + float(l[0]), float(o[10]) + float(l[1]), float(o[11]) + float(l[2])), Vector3(float(l[3]), float(l[4]), float(l[5])))
	for e in parts:
		var n: String = str(e.name)
		if (n.begins_with("seat_front_cushion") or n.begins_with("cab_seat_cushion") or n.begins_with("uaz_int_seat_cushion") or n == "cab_int_seat_cushion") and box.call(e).get_center().x > 0.0: cush = e
		if n.begins_with("cab_steering_wheel") or n.begins_with("cab_steering_rim") or n.begins_with("uaz_int_wheel_rim") or n == "cab_int_wheel_rim": rim = e
		if n == "cab_int_mat": mat = e                     # кабина карьерной техники: коврик пола и педаль газа — по модели
		if n == "cab_int_pedal": pedal = e
	if cush.is_empty() or rim.is_empty(): return {}
	var cb: AABB = box.call(cush); var rb: AABB = box.call(rim); var c := cb.get_center()
	var bus := str(cush.name).begins_with("cab_seat")
	var up := Vector3(0, rb.size.y, rb.size.z).normalized()
	if not mat.is_empty(): bus = true                     # карьерная техника: посадка прямая, как в автобусе
	var sd := {"bus": bus, "hip": Vector3(c.x, cb.end.y - (0.0 if bus else 0.03), c.z - 0.12), "wheel": rb.get_center(), "wheel_up": up, "wheel_r": rb.size.x * 0.5 - 0.017,
		"floor": c.y - (0.49 if bus else 0.2), "pedal_z": c.z + (0.66 if bus else 0.52)}
	if not mat.is_empty(): sd.floor = box.call(mat).end.y
	if not pedal.is_empty(): sd.pedal_z = box.call(pedal).get_center().z
	return sd
func _setup_driver() -> void:
	if not (kind in SEAT_KINDS): return
	var sd := seat_data if not seat_data.is_empty() else seat_def(kind)
	if sd.is_empty(): return
	# мягкая подсветка салона рассеянным светом из окон (в Godot нет переотражений — без неё кабина изнутри чёрная);
	# считается, только когда камера рядом с машиной
	var il := InteriorLights.new(); il.radius = 8.0; (sprung if sprung != null else self).add_child(il)
	var ol := OmniLight3D.new(); ol.light_energy = 0.55; ol.omni_range = 2.4; ol.light_color = Color(0.92, 0.95, 1.0)
	ol.shadow_enabled = false; ol.light_specular = 0.2; ol.position = Vector3(sd.hip.x * 0.4, sd.hip.y + 0.95, sd.hip.z + 0.35); il.add_child(ol)
	if G.staff == null: return
	var p: Dictionary = G.staff.by_position("Водитель вахтового автобуса", "day") if kind in ["paz", "kamaz_bus"] else {}
	if p.is_empty() or kind == "paz":
		var keys: Array = ["Водитель вахтового", "автобус"] if kind == "paz" else ["мастер", "Механик", "механик", "Начальник", "инженер", "Инженер"]   # служебными пикапами ездят ИТР
		var pool: Array = G.staff.people.filter(func(q): return keys.any(func(k): return str(q.get("position", "")).find(k) >= 0))
		if pool.is_empty(): return
		p = pool[abs(hash(number)) % pool.size()]
	var w = Warehouse.Worker.new(p, Color(1.0, 0.45, 0.0), Color(1.0, 0.85, 0.1))
	w.seat = sd; (sprung if sprung != null else self).add_child(w); w.visible = false; driver_fig = w   # водитель качается вместе с кузовом

func place(p: Vector3, heading: float) -> void:
	var y: float = G.world.ground_at(p.x, p.z)
	global_transform = Transform3D(Basis(Vector3.UP, heading), Vector3(p.x, y, p.z))

func run() -> void:
	if kind == "dozer": _dozer_loop()
	elif kind == "grader": BladeWork.grader_loop(self)

# ---------- бульдозер SD32 на отвале ----------
## Периферийное бульдозерное отвалообразование: самосвалы разгружаются у бровки верхней площадки, бульдозер разравнивает
## навалы на уровне площадки и сталкивает лишний грунт под откос (откос нарастает, бровка продвигается), затем восстанавливает
## предохранительный вал. Три прохода на навал: заход с площадки, проход к бровке с опущенным ножом, назад с поднятым. Рыхлитель поднят.
var _blade_k := 0.0       # 0 — нож поднят (транспортное положение), 1 — заглублён
var _blade_a := 0.0
var _dz_level := 0.0
var _dz_cut := false
var _dz_t := 0.0
var _dz_started := false
var _dz_n := 0
var _dz_crest := -900.0
var _dz_carry := 0.0          # грунт перед ножом (призма волочения), условные м³
var _prism: MeshInstance3D = null
## Призма волочения: вал рыхлой породы перед ножом (видимая модель, объём — по срезанному грунту навала)
func _prism_node() -> MeshInstance3D:
	if _prism != null: return _prism
	var mi := MeshInstance3D.new(); mi.name = "BladePrism"
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for q in 3:                                                         # три комка разной формы — неровный вал
		var m: ArrayMesh = Terrain._rock_mesh(71 + q * 13)
		var xf := Transform3D(Basis().scaled(Vector3(1.7 if q == 1 else 1.5, 1.0, 1.0)), Vector3((q - 1) * 1.35, 0.0, 0.08 * (q - 1)))
		st.append_from(m, 0, xf)
	st.generate_normals()
	mi.mesh = st.commit()
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = PBR.tex("gravel_floor_02", "diff"); mat.normal_enabled = true; mat.normal_texture = PBR.tex("gravel_floor_02", "nor")
	mat.uv1_triplanar = true; mat.uv1_world_triplanar = true; mat.uv1_scale = Vector3(0.6, 0.6, 0.6)
	mat.albedo_color = Color(0.62, 0.57, 0.52); mat.roughness = 0.95
	mi.material_override = mat; mi.position = Vector3(0.0, 0.05, 5.25 if kind != "dozer" else 5.05); mi.visible = false
	add_child(mi); _prism = mi
	return mi
func _dz_wait(s: float) -> void:
	await get_tree().create_timer(s, false).timeout

func _dozer_loop() -> void:
	await _dz_wait(3.0)
	while is_inside_tree():
		if fault != null or service or at_service or _yield_pt != null:
			_blade_k = 0.0; await _dz_wait(30.0); continue
		var p := global_position
		if p.y < Layout.DUMP_TOP_Y - 5.0 or p.x < -660.0 or p.x > -260.0 or p.z > -730.0:
			status = "moving"; status_text = "Следует на отвал (верхняя площадка)"; _blade_k = 0.0
			await drive_to("DT_3", [G.world._gy(Vector3(-470.0, 0.0, -790.0))], 2.8)
			continue
		var pl: Dictionary = G.world.mining.pile_for_dozer()
		if pl.is_empty():
			status = "work"; status_text = "Планировка отвала: ожидание навалов"; _blade_k = 0.0
			await _dz_wait(60.0); continue
		if not _dz_started:
			_dz_started = true; G.add_log("Отвал", "Бульдозер %s №%s приступил к планировке отвала" % [model_name, number])
		status = "work"; status_text = "Планировка отвала: разравнивание навалов"
		var h0: float = G.world.terrain.height_at(pl.p.x, pl.p.z)
		await _doze(pl)
		G.world.mining.dump_piles.erase(pl)
		if G.world.args.has("dozerlog"): print("БУЛЬДОЗЕР %.2f ч навал %s: высота %.1f → %.1f м, осталось навалов %d" % [G.hour_f(), Vector2i(int(pl.p.x), int(pl.p.z)), h0, G.world.terrain.height_at(pl.p.x, pl.p.z), G.world.mining.dump_piles.size()])

func _doze(pl: Dictionary) -> void:
	if SpillWorld.get_me() != null: await BladeWork.of(self).doze(pl.p, G.world.mining.dump_crest_z(pl.p.x)); return      # настоящий нож: срезка, призма и осыпание с сохранением массы
	var T: Terrain = G.world.terrain
	var c: Vector3 = pl.p
	_dz_crest = G.world.mining.dump_crest_z(c.x)
	_dz_level = T.height_at(c.x, c.z + 18.0)                       # уровень верхней площадки (за навалом)
	var first := true
	for lat in [-3.6, 0.0, 3.6]:
		# проход к бровке: нож останавливается в 0,5 м от неё, грунт перед ножом уходит под откос
		var a: Vector3 = G.world._gy(c + Vector3(lat, 0.0, 14.0)); var b: Vector3 = G.world._gy(Vector3(c.x + lat, 0.0, _dz_crest + 4.9))
		_blade_k = 0.0; _dz_cut = false
		await _dz_line(a, not first, 2.0 if first else 1.6)                                   # заход сзади навала / назад с поднятым ножом
		first = false
		_blade_k = 1.0; _dz_cut = true
		await _dz_turn(atan2(b.x - a.x, b.z - a.z))
		await _dz_wait(1.5)                                                                    # нож опускается
		await _dz_line(b, false, 1.1)                                                          # проход с грунтом перед ножом
		_dz_cut = false; _dz_carry = 0.0                                                       # остаток грунта ушёл под откос
		if G.world.args.has("dozerlog"): print("  проход: срезов %d, центр навала %.2f м" % [_dz_n, T.height_at(c.x, c.z)]); _dz_n = 0
	# предохранительный вал по бровке восстанавливается ножом (высота ≥ ½ колеса самосвала)
	for lx in [-6.0, -3.0, 0.0, 3.0, 6.0]: T.add_mound(c.x + lx, _dz_crest + 3.0, 2.4, 0.9)
	await _dz_line(G.world._gy(c + Vector3(0.0, 0.0, 16.0)), true, 1.6)               # отъезд от бровки
	_blade_k = 0.0

## Гусеничная машина: разворот на месте и движение по прямой (проход ножом — строго по линии, без «велосипедного» руления)
func _dz_dt() -> float:
	return G.fixed_dt if G.fixed_dt > 0.0 else get_physics_process_delta_time()
func _dz_turn(yaw_t: float) -> void:
	var f := fwd(); var yaw := atan2(f.x, f.z)
	while absf(wrapf(yaw_t - yaw, -PI, PI)) > 0.02 and is_inside_tree():
		await get_tree().physics_frame
		var dt := _dz_dt()
		yaw += clampf(wrapf(yaw_t - yaw, -PI, PI), -0.45 * dt, 0.45 * dt)                  # ≈ 26 °/с, гусеницы в противоход
		_pose(global_position, yaw)
func _dz_line(to: Vector3, reverse: bool, v: float) -> void:
	var d := Vector2(to.x - global_position.x, to.z - global_position.z)
	if d.length() < 0.3: return
	var yaw := atan2(d.x, d.y) + (PI if reverse else 0.0)
	await _dz_turn(yaw)
	moving = false; parked = false
	while is_inside_tree():
		await get_tree().physics_frame
		var dt := _dz_dt()
		var p := global_position; var r := Vector2(to.x - p.x, to.z - p.z)
		if r.length() < 0.15: break
		v_cur = move_toward(v_cur, minf(v, sqrt(1.6 * r.length()) + 0.1), dt * 1.0)
		var dir := r.normalized()
		_pose(p + Vector3(dir.x, 0.0, dir.y) * minf(v_cur * dt, r.length()), yaw)
	v_cur = 0.0

## Гусеницы по пути машины: на развороте борта идут в противоход
func _tracks_tick() -> void:
	if tracks.is_empty() or not is_inside_tree(): return
	var p := global_position; var f := global_transform.basis.z; var y := atan2(f.x, f.z)
	if _tr_p != Vector3.INF:
		var d := (p - _tr_p).dot(f); var w := wrapf(y - _tr_yaw, -PI, PI)
		if absf(d) < 3.0 and (absf(d) > 1e-4 or absf(w) > 1e-4):
			for i in tracks.size(): var x: float = (sprockets[i] as Node3D).position.x; var q := d - w * x; (tracks[i] as MachineKit.Track).roll(q); (sprockets[i] as Node3D).rotate_x(q / 0.49)
	_tr_p = p; _tr_yaw = y
func _dozer_tick(dt: float) -> void:
	var bl: Node3D = parts.get("blade")
	if bl != null:
		_blade_a = move_toward(_blade_a, 0.03 if _blade_k > 0.5 else -0.09, dt * 0.12)    # нож опускается до грунта / поднимается на 0,4 м
		bl.rotation.x = _blade_a
	var pr := _prism_node()
	var ph := clampf(0.3 + _dz_carry * 0.28, 0.3, 1.3)                  # высота вала перед ножом, м
	pr.visible = _dz_carry > 0.05 and _blade_k > 0.5
	pr.scale = pr.scale.lerp(Vector3(1.0 + 0.1 * minf(_dz_carry, 2.0), ph * 2.0, 1.2 + ph * 0.6), minf(1.0, dt * 3.0))
	if pr.visible and v_cur > 0.2: pr.rotation.x = sin(_dz_n * 1.7 + float(Time.get_ticks_msec()) * 0.001) * 0.04   # грунт перекатывается
	if not _dz_cut or v_cur < 0.2: return
	_dz_t += dt
	if _dz_t < 0.5: return
	_dz_t = 0.0
	var T: Terrain = G.world.terrain; var f := fwd()
	var bp := global_position + f * 4.4
	var ex := T.height_at(bp.x, bp.z) - _dz_level
	if ex > 0.0: _dz_carry = minf(_dz_carry + ex * 0.9, 3.6)          # срезанный грунт набирается перед ножом
	T.flatten_to(bp.x, bp.z, 2.8, _dz_level, 0.55)
	_dz_n += 1
	if bp.z - _dz_crest < 3.5:                                          # у бровки: грунт сталкивается под откос — откос нарастает, бровка продвигается
		T.add_mound(bp.x, _dz_crest - 5.0, 5.5, 0.35 + _dz_carry * 0.15)
		_dz_carry = maxf(0.0, _dz_carry - 1.4)
		G.world.fx.dust(Vector3(bp.x, bp.y - 4.0, _dz_crest - 6.0), 5, 2.5)
	else:
		T.add_mound(bp.x + f.x * 2.2, bp.z + f.z * 2.2, 2.4, 0.1)        # грунт перед ножом (призма волочения)
	G.world.fx.dust(bp + Vector3(0.0, 0.8, 0.0), 4, 1.6)

# ---------- движение по дорогам (кинематическая модель «велосипед»: плавный разгон, поворот по радиусу, рельеф) ----------
signal arrived
var v_cur := 0.0
var moving := false
var rev := false
var wheelbase := 3.3
var trailer = null          # буксируемый прицеп (Pmu)
var _pts: Array = []
var _i := 0
var _vmax := 6.0
var _steer := 0.0
var _wp_i := -1
var _wp_t := 0.0
var _t_move := 0.0

func speed() -> float: return v_cur

func fwd() -> Vector3: return global_transform.basis.z

## Поездка по дорожной сети до узла + дополнительные точки (асинхронно)
func drive_to(node: String, extra: Array = [], vmax := 8.0) -> void:
	var roads: Roads = G.world.roads
	var path: Array = roads.find_path(roads.nearest_node(global_position), node)
	var pts := []
	if path.size() > 1:
		for r in roads.build_route(path): pts.append(r.p)
	elif path.size() == 1: pts.append(roads.nodes[node].pos)
	while pts.size() > 1:   # точки позади — пропустить
		var d: Vector3 = pts[0] - global_position
		if Vector2(d.x, d.z).dot(Vector2(fwd().x, fwd().z)) < 0.0 and Vector2(d.x, d.z).length() < 30.0: pts.pop_front()
		else: break
	await follow(pts + extra, false, vmax)

func follow(pts: Array, reverse := false, vmax := 6.0) -> void:
	if pts.is_empty(): return
	_pts = pts; _i = 0; rev = reverse; _vmax = vmax; moving = true; parked = false; _t_move = 0.0; _wp_i = -1; _wp_t = 0.0
	await arrived

## Правило «уступи дорогу»: лёгкая машина отъезжает в сторону с пути технологического транспорта и ждёт, пока он пройдёт
var _yield_pt = null
var _yield_to = null
var _yield_t := 0.0
var _yield_wait := false
var _yield_clear := 0.0
var _pre_yield_status := ""     # статус до уступания — возвращается, когда машина снова свободна
var _yield_status := ""
var _aside := false            # стоит на стоянке в стороне от путей горной техники (после повторных уступок на месте)
var _stand_yields := 0          # сколько раз подряд уступил, стоя на месте (не в пути)
static var log_yield := false      # отладка (--jamlog): печатать каждый случай, когда служебный транспорт уступил дорогу
func give_way(to) -> bool:
	if _yield_pt != null or trailer != null or (kind == "grader" and status == "work"): return false      # грейдер за очисткой дороги не отъезжает: самосвал ждёт
	var tz: Vector3 = to.global_transform.basis.z
	var h := Vector2(tz.x, tz.z).normalized() * (-1.0 if to.get("reverse") else 1.0); var n := Vector2(-h.y, h.x)
	var tp2 := Vector2(to.global_position.x, to.global_position.z)
	var rel := Vector2(global_position.x, global_position.z) - tp2
	var side := 1.0 if rel.dot(n) >= 0.0 else -1.0
	var T: Terrain = G.world.terrain
	# стоящая без дела машина, которой приходится уступать снова и снова (например, на разворотной петле у забоя),
	# отъезжает на постоянную стоянку подальше от петли и больше не мешает
	var far := not moving and _stand_yields >= 1
	var cands: Array = [[side, 32.0], [-side, 32.0], [side, 42.0], [-side, 42.0], [side, 20.0], [-side, 20.0]] if far else [[side, 14.0], [-side, 14.0], [side, 20.0], [-side, 20.0]]
	for cand in cands:
		var c: Vector2 = tp2 + h * (rel.dot(h) + 6.0) + n * float(cand[0]) * float(cand[1])
		if absf(T.height_at(c.x, c.y) - global_position.y) > 1.5: continue   # не на навал и не под уступ
		_yield_pt = Vector3(c.x, 0, c.y); _yield_to = to; _yield_t = 0.0; _yield_wait = false
		if not moving: _stand_yields += 1
		if far: _aside = true
		_pre_yield_status = status_text
		status_text = ("Отъезжает на стоянку в стороне от петли (уступает №%s)" if far else "Уступает дорогу №%s") % to.number
		_yield_status = status_text
		_free_nodes()      # уступающий отпускает перекрёсток: иначе самосвал ждёт узел, а машина — самосвал
		if log_yield: print("  УСТУПАЕТ ", G.format_time(), " ", kind, " №", number, " → №", to.number, " (", to.get("kind"), ")", " в карьере" if in_pit() else " на поверхности")
		return true
	return false

func _do_yield(dt: float) -> void:
	_yield_t += dt
	var p := global_position; var p2 := Vector2(p.x, p.z)
	if not _yield_wait:
		var t2 := Vector2(_yield_pt.x, _yield_pt.z) - p2
		if t2.length() < 3.0 or _yield_t > 25.0: _yield_wait = true; v_cur = 0.0; return
		var f := fwd(); var h := Vector2(f.x, f.z).normalized()
		var alpha := wrapf(atan2(t2.x, t2.y) - atan2(h.x, h.y), -PI, PI)
		var back := absf(alpha) > PI * 0.6          # точка сзади — сдаёт задним ходом
		if back: alpha = wrapf(alpha + PI, -PI, PI)
		var st := clampf(atan2(2.0 * wheelbase * sin(alpha), maxf(1.0, t2.length())), -0.6, 0.6) * (-1.0 if back else 1.0)
		_steer = move_toward(_steer, st, dt * 1.5)
		v_cur = move_toward(v_cur, 3.0, dt * 1.5)
		var sgn := -1.0 if back else 1.0
		var yaw := atan2(f.x, f.z) + sgn * v_cur / wheelbase * tan(_steer) * dt
		_pose(p + Vector3(sin(yaw), 0, cos(yaw)) * sgn * v_cur * dt, yaw)
	else:
		v_cur = 0.0
		# ждём в стороне, пока вся горная техника рядом не разъедется, и только потом спокойно проезжаем
		var clear := true
		for o in G.world.vehicles:
			if o == self or not is_instance_valid(o) or not _is_mining_unit(o) or not _unit_moving(o): continue
			if o.global_position.distance_to(p) < 30.0: clear = false; break
		_yield_clear = (_yield_clear + dt) if clear else 0.0
		if _yield_clear > 5.0 or _yield_t > 300.0:
			_yield_pt = null; _yield_to = null; _yield_clear = 0.0
			if status_text == _yield_status: status_text = _pre_yield_status   # «Уступает дорогу» не висит после того, как техника проехала

## В карьере главная техника — горное оборудование (экскаваторы, самосвалы, бульдозеры, погрузчики, грейдеры, буровые станки).
## Служебный и вспомогательный транспорт (УАЗ, пикапы, автобусы, ПРМ) в карьере всегда уступает ему дорогу.
const MINING_KINDS := ["haul", "excavator", "dozer", "loader", "grader", "drill"]
func is_mining() -> bool: return kind in MINING_KINDS or self is DrillRig
func in_pit() -> bool: return global_position.y < -4.0
static func _is_mining_unit(o) -> bool:
	if o is AuxVehicle: return o.is_mining()
	return str(o.get("kind")) in MINING_KINDS
static func _unit_moving(o) -> bool:
	if o is AuxVehicle: return o.moving and absf(o.v_cur) > 0.2
	return o.has_method("speed") and absf(o.speed()) > 0.3

var _scan_t := 0.0
## Горная техника идёт на нас (мы у неё на пути) — заранее съезжаем в сторону
func _scan_mining() -> void:
	var p2 := Vector2(global_position.x, global_position.z)
	for o in G.world.vehicles:
		if o == self or not is_instance_valid(o) or not _is_mining_unit(o) or not _unit_moving(o): continue
		var oz: Vector3 = o.global_transform.basis.z
		var oh := Vector2(oz.x, oz.z).normalized() * (-1.0 if o.get("reverse") or o.get("rev") else 1.0)
		var rel := p2 - Vector2(o.global_position.x, o.global_position.z)
		var along := rel.dot(oh)
		if along < 0.0 or along > 38.0: continue
		if absf(rel.x * oh.y - rel.y * oh.x) > (dims.x + o.dims.x) * 0.5 + 2.0: continue
		if give_way(o): return

func _physics_process(dt: float) -> void:
	_body_dyn(dt)
	if _yield_pt != null: _do_yield(dt); return
	if moving and _aside: _aside = false; _stand_yields = 0       # поехал по делам — стоянка в стороне больше не держит
	if moving: _stand_yields = 0
	if not is_mining() and not parked and trailer == null and in_pit() and not _aside:
		_scan_t -= dt
		if _scan_t <= 0.0: _scan_t = 0.4; _scan_mining()
		if _yield_pt != null: return
	if not moving:
		if not _nodes_held.is_empty(): _free_nodes()
		return
	var p := global_position; var p2 := Vector2(p.x, p.z)
	var f := fwd(); var h := Vector2(f.x, f.z).normalized() * (-1.0 if rev else 1.0)
	while _i < _pts.size() - 1 and (Vector2(_pts[_i].x, _pts[_i].z).distance_to(p2) < maxf(3.0, absf(v_cur))): _i += 1
	# кружение вокруг промежуточной точки (не хватает радиуса поворота): через 40 с точка считается пройденной
	if _i != _wp_i: _wp_i = _i; _wp_t = 0.0
	_wp_t += dt
	if _wp_t > 40.0 and Vector2(_pts[_i].x, _pts[_i].z).distance_to(p2) < 16.0:
		if _i < _pts.size() - 1: _i += 1; _wp_i = _i; _wp_t = 0.0
	var last: Vector3 = _pts.back()
	var rest := Vector2(_pts[_i].x, _pts[_i].z).distance_to(p2)
	for k in range(_i + 1, _pts.size()): rest += Vector2(_pts[k].x - _pts[k - 1].x, _pts[k].z - _pts[k - 1].z).length()
	# точка упреждения
	var Ld := maxf(4.0, absf(v_cur) * 1.3 + 3.0)
	var tp: Vector3 = _pts[_i]; var acc := Vector2(tp.x, tp.z).distance_to(p2)
	for k in range(_i + 1, _pts.size()):
		if acc >= Ld: break
		tp = _pts[k]; acc += Vector2(_pts[k].x - _pts[k - 1].x, _pts[k].z - _pts[k - 1].z).length()
	var t2 := Vector2(tp.x, tp.z) - p2
	# объезд стоящей техники: цель смещается вбок от помехи, пока не поравняемся с ней
	if _bypass != null and is_instance_valid(_bypass):
		var brel := Vector2(_bypass.global_position.x, _bypass.global_position.z) - p2
		var balong := brel.dot(h)
		if brel.length() > 45.0 or balong < -((dims.z + _bypass.dims.z) * 0.5 + 2.0): _bypass = null
		elif balong > 1.0:
			var nrm := Vector2(-h.y, h.x)
			var side := -1.0 if brel.dot(nrm) >= 0.0 else 1.0
			t2 = brel + nrm * side * ((dims.x + _bypass.dims.x) * 0.5 + 1.8)
	else: _bypass = null
	var alpha := wrapf(atan2(t2.x, t2.y) - atan2(h.x, h.y), -PI, PI)
	var st := clampf(atan2(2.0 * wheelbase * sin(alpha), maxf(1.0, t2.length())), -0.6, 0.6)
	if absf(alpha) > PI / 2.0: st = signf(alpha) * 0.6
	if rev: st = -st   # задний ход: управляемые колёса спереди, движение назад — руль в обратную сторону
	_steer = move_toward(_steer, st, dt * 0.9)
	# скорость: предел, торможение к концу, на поворотах, перед помехами
	var vt := _vmax * (0.5 if rev else 1.0)
	if trailer: vt = minf(vt, 4.2)                                          # с прицепом — до 15 км/ч
	vt = minf(vt, sqrt(2.0 * 1.4 * maxf(0.0, rest - 0.5)))
	if absf(alpha) > 0.8: vt = minf(vt, 1.8)
	# повороты — с боковым ускорением не больше 2,6 м/с² (автобусы, УРАЛ — 1,8): водитель видит изгиб дороги на 40 м
	# вперёд и сбрасывает скорость заранее и плавно (кривизна ≈ нужный поворот курса / расстояние до него)
	var kap := maxf(absf(tan(_steer)) / wheelbase, absf(2.0 * sin(alpha)) / maxf(4.0, t2.length()))
	var dk := Vector2(_pts[_i].x, _pts[_i].z).distance_to(p2); var hd := atan2(h.x, h.y)
	for k in range(_i, mini(_pts.size() - 1, _i + 14)):
		if dk > 40.0: break
		var sg := Vector2(_pts[k + 1].x - _pts[k].x, _pts[k + 1].z - _pts[k].z); var Ls := sg.length()
		if Ls > 0.5: kap = maxf(kap, absf(wrapf(atan2(sg.x, sg.y) - hd, -PI, PI)) / maxf(6.0, dk + Ls * 0.5))
		dk += Ls
	vt = minf(vt, sqrt((1.8 if kind in ["paz", "kamaz_bus", "ural_prm"] else 2.6) / maxf(0.004, kap)))
	var gap := _gap_ahead(h)
	if gap < 1e9:
		var vg := sqrt(2.0 * 1.5 * maxf(0.0, gap - 6.0))
		# помеха стоит, а маршрут уводит в сторону от неё — медленно выруливаем, а не ждём
		if vg < 1.5 and blocking != null and gap > 0.8 and t2.length() > 0.5:
			var rel := Vector2(blocking.global_position.x, blocking.global_position.z) - p2
			if absf(wrapf(atan2(t2.x, t2.y) - atan2(rel.x, rel.y), -PI, PI)) > 0.6: vg = 1.5
		vt = minf(vt, vg)
	_node_t -= dt
	if _node_t <= 0.0:
		_node_t = 0.25
		_node_gap = _junction_gap(h, p2)
	if _node_gap < 1e8:
		_node_wait += dt
		if _node_wait < 90.0: vt = minf(vt, sqrt(2.0 * 1.5 * maxf(0.0, _node_gap)))      # дольше полутора минут не ждёт: затор разъезжается сам
	else: _node_wait = 0.0
	# стоим за неподвижной помехой дольше 12 с — объезжаем её сбоку
	# неподвижность помехи — по фактическому перемещению (застрявший в манёвре самосвал тоже «стоит»)
	if blocking != _blk_ref or (blocking != null and blocking.global_position.distance_to(_blk_pos) > 1.5):
		_blk_ref = blocking; _blk_t = 0.0
		if blocking != null: _blk_pos = blocking.global_position
	_blk_t = (_blk_t + dt) if (blocking != null and absf(v_cur) < 0.05) else 0.0
	if blocking != null and not is_mining() and in_pit() and _is_mining_unit(blocking) and _unit_moving(blocking): give_way(blocking)
	if _blk_t > 12.0: _bypass = blocking; _blk_t = 0.0
	if _bypass != null: vt = minf(vt, 2.5)
	v_cur = move_toward(v_cur, vt, dt * (1.2 if vt > v_cur else 2.5))
	var s := v_cur * (-1.0 if rev else 1.0)
	var yaw := atan2(f.x, f.z) + s / wheelbase * tan(_steer) * dt
	var np := p + Vector3(sin(yaw), 0, cos(yaw)) * s * dt
	_pose(np, yaw)
	if trailer: trailer.follow_tow(self)
	_t_move += dt
	# точная установка задним ходом: в пределах 2,5 м или по истечении времени манёвра — встал
	var done_rev := rev and _i >= _pts.size() - 1 and (Vector2(last.x, last.z).distance_to(p2) < 2.5 or _t_move > 120.0)
	# почти у цели, но дальше мешает стоящая рядом машина — встал на месте (не ждёт бесконечно)
	var near_end := _i >= _pts.size() - 1 and Vector2(last.x, last.z).distance_to(p2) < 3.5
	_t_near = (_t_near + dt) if (near_end and absf(v_cur) < 0.05) else 0.0
	var orbit_end := _i >= _pts.size() - 1 and _wp_t > 60.0 and Vector2(last.x, last.z).distance_to(p2) < 9.0     # не может попасть в конечную точку — встаёт рядом
	if rest < 0.6 or done_rev or orbit_end or (_i >= _pts.size() - 1 and Vector2(last.x, last.z).distance_to(p2) < 1.0) or _t_near > 3.0:
		moving = false; v_cur = 0.0; arrived.emit()

## Положение по рельефу: высота под передней и задней осью, плавный тангаж
func _pose(np: Vector3, yaw: float) -> void:
	var T: Terrain = G.world.terrain
	var dir := Vector3(sin(yaw), 0, cos(yaw)); var half := wheelbase * 0.5
	var yf: float = G.world.ground_at(np.x + dir.x * half, np.z + dir.z * half); var yr: float = G.world.ground_at(np.x - dir.x * half, np.z - dir.z * half)   # колёса на покрытии дороги, а не в нём
	var pitch := atan2(yf - yr, wheelbase)
	var ht := dims.x * 0.4                                                   # поперечный крен по рельефу: высота под левым и правым бортом
	var yl: float = G.world.ground_at(np.x + cos(yaw) * ht, np.z - sin(yaw) * ht); var yrt: float = G.world.ground_at(np.x - cos(yaw) * ht, np.z + sin(yaw) * ht)
	_roll_t = lerpf(_roll_t, clampf(atan2(yl - yrt, 2.0 * ht), -0.2, 0.2), 0.25)
	var b := Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, -pitch) * Basis(Vector3.BACK, _roll_t)
	var y0 := base_xf.origin.y if feel != null and feel.rigid and base_xf.origin.distance_squared_to(global_position) < 0.25 else global_position.y
	base_xf = Transform3D(b, Vector3(np.x, lerpf(y0, (yf + yr) * 0.5, 0.3), np.z)); global_transform = base_xf * feel.rel if feel != null and feel.rigid else base_xf

## Очередь на перекрёстке, та же, что у самосвалов (Roads.try_lock): узел занят — стоять за 24 м до него; занял сам — самосвалы ждут
var _nodes_held: Dictionary = {}
var _node_t: float = 0.0
var _node_gap: float = 1e9
var _node_wait: float = 0.0
func _junction_gap(h: Vector2, p2: Vector2) -> float:
	var R: Roads = G.world.roads
	var best: float = 1e9
	for id: String in R.nodes:
		var n: Dictionary = R.nodes[id]
		if n.degree < 3: continue
		var to: Vector2 = Vector2(n.pos.x, n.pos.z) - p2
		var d: float = to.length()
		var ahead: float = to.dot(h)
		if _nodes_held.has(id):
			if (d > 20.0 and ahead < 0.0) or d > 60.0:
				R.release(id, self)
				_nodes_held.erase(id)
			continue
		if d > 38.0 or d < 16.0 or ahead < d * 0.7 or absf(n.pos.y - global_position.y) > 6.0: continue
		if _node_wait < 90.0 and _haul_near(n.pos): best = minf(best, d - 24.0)      # самосвалу дорога первому
		elif R.try_lock(id, self): _nodes_held[id] = true
		else: best = minf(best, d - 24.0)
	return maxf(best, 0.0)

## Самосвал подходит к узлу (ближе 45 м, едет к нему) — служебной машине узел не занимать
func _haul_near(at: Vector3) -> bool:
	for v: Variant in G.world.vehicles:
		if not is_instance_valid(v) or not v is HaulTruck: continue
		var t: HaulTruck = v
		var to: Vector3 = at - t.global_position
		if to.length() > 45.0 or absf(t.speed()) < 0.3: continue
		if to.length() < 8.0 or to.dot(t.global_transform.basis.z) * signf(t.speed()) > 0.0: return true
	return false

func _free_nodes() -> void:
	for id: String in _nodes_held: G.world.roads.release(id, self)
	_nodes_held.clear()

var blocking = null   # машина, перед которой стоим
var _t_near := 0.0
var _blk_t := 0.0
var _bypass = null    # стоящая машина, которую объезжаем
var _blk_ref = null
var _blk_pos := Vector3.ZERO
func _is_static(o) -> bool:
	if o is AuxVehicle: return not o.moving
	var sp = o.get("linear_velocity")
	return sp == null or (sp is Vector3 and sp.length() < 0.3)
func _gap_ahead(h: Vector2) -> float:
	var best := 1e9; var p2 := Vector2(global_position.x, global_position.z); blocking = null
	for o in G.world.vehicles:
		if o == self or o == _bypass or not is_instance_valid(o) or (trailer and o == trailer) or o.get("parked") == true: continue   # стоящие на стоянке не мешают проезду и заезду на место
		var rel := Vector2(o.global_position.x, o.global_position.z) - p2
		var along := rel.dot(h)
		if along <= 0.0 or along > 40.0: continue
		if absf(rel.x * h.y - rel.y * h.x) > (dims.x + o.dims.x) * 0.5 + 0.6: continue
		# взаимная блокировка двух движущихся машин: проезжает та, у которой меньше id, другая ждёт
		if o is AuxVehicle and o.moving and o.blocking == self and get_instance_id() < o.get_instance_id(): continue
		var g: float = along - (dims.z + o.dims.z) * 0.5
		if g < best: best = g; blocking = o
	return best
