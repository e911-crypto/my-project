class_name Infrastructure
extends Node3D
## Здания и сооружения промплощадки (п. 86): компактный генплан по образцу горных предприятий —
## тяжёлая промзона у выезда из карьера (АЗС карьерной техники, линия готовности, РМУ, склады, мойка, шиномонтаж),
## внутренняя дорога лёгкого транспорта, административная зона (АБК, диспетчерская, столовая, стоянка служебного
## транспорта), жилая зона — городок из одноэтажных контейнеров в форме «Ш» (вид сверху), КПП на въезде.

const MOD_L := 6.06   # 20-футовый жилой модуль
const MOD_W := 2.44
const MOD_H := 2.6
var M: Dictionary
var gy0 := 0.0

func _gy(x: float, z: float) -> float:
	return G.world.terrain.height_at(x, z)

func _mat(c: Color, r := 0.7, m := 0.0) -> StandardMaterial3D:
	var s := StandardMaterial3D.new(); s.albedo_color = c; s.roughness = r; s.metallic = m; return s

func _sign(text: String, pos: Vector3, size := 0.6, col := Color(1, 0.85, 0.25), bill := true, rot_y := 0.0) -> void:
	var l := Label3D.new(); l.text = text; l.font_size = 64; l.pixel_size = size / 64.0; l.modulate = col
	l.outline_size = 8; l.outline_modulate = Color(0, 0, 0, 0.85); l.position = pos
	if bill: l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	else: l.rotation.y = rot_y
	add_child(l)

## Ночное освещение: фонари и свет в окнах (группа night_lights) — в тёмное время суток (декабрь: ~17:30–08:30)
var _nl_t := 0.0
func _process(dt: float) -> void:
	_nl_t -= dt
	if _nl_t > 0.0: return
	_nl_t = 2.0
	var h: float = G.hour_f()
	var dark := h >= 17.5 or h < 8.4
	for n in get_tree().get_nodes_in_group("night_lights"): if n.visible != dark: n.visible = dark

func build() -> void:
	M = Kit.mats()
	var wp := WorkerParking.new(); wp.name = "WorkerParking"; add_child(wp); wp.decorate()
	var sd := SiteDetail.new(); sd.name = "SiteDetail"; add_child(sd); sd.build()   # КПП, АЗС, оснащение РМУ, мойка, шиномонтаж
	_admin(Vector3(170, 0, 168))
	_dispatch(Vector3(200, 0, 168))
	_canteen(Vector3(228, 0, 168))
	_camp_sh(Vector3(287, 0, 160))
	_bus_stop(Vector3(248, 0, 150))

## Жилой модуль: корпус, рёбра, дверь, окно, кондиционер, ступени, номер
const BLD := "res://assets/models/buildings/"
var _mm := {}   # модель → [Transform3D] (модули городка — MultiMesh, одна отрисовка на тип)

## Детальная модель здания (Blender) вместо коробок; фасад со входом — в −z. false — модели нет.
var places := {}      # здание → точка (для звуков и подсказок)
func _glb(name: String, o: Vector3, rot_y := 0.0) -> bool:
	var path := BLD + name + ".glb"
	if not ResourceLoader.exists(path): return false
	var mi := GlbModel.load_merged(path)
	var y := _gy(o.x, o.z)
	places[name] = Vector3(o.x, y, o.z)
	mi.position = Vector3(o.x, y, o.z); mi.rotation.y = rot_y
	add_child(mi)
	if name == "kpp": for i in mi.mesh.get_surface_count(): var km := _kpp_mat(mi.mesh.surface_get_material(i)); if km != null: mi.set_surface_override_material(i, km)
	TexLib.apply(mi)                                   # отделка интерьеров: фототекстуры вместо простых цветов
	# столкновения по точной сетке (стены, перегородки, мебель, дверные проёмы) — внутрь можно войти от первого лица
	var sb := StaticBody3D.new(); var cs := CollisionShape3D.new()
	cs.shape = mi.mesh.create_trimesh_shape(); sb.add_child(cs)
	sb.position = mi.position; sb.rotation.y = rot_y; add_child(sb)
	_doors(name, mi.position, rot_y)
	if RoomSet.has(name): RoomSet.make(name, self, mi.position, rot_y)      # отделка и обстановка с рассчитанным светом
	else: _lights(name, mi.position, rot_y)
	return true

## Будка КПП по эталону заказчика (25.12.2026): белая дверь, светлые алюминиевые рамы, стекло с отражением улицы
func _kpp_mat(sm: Material) -> Material:
	var k := str(sm.resource_name).get_slice(".", 0) if sm != null else ""
	if k == "bld_glass": return TexLib.car_glass(Color(0.86, 0.91, 0.92), 0.12)
	if k != "bld_door_grey" and k != "bld_alu_dark": return null
	var m := StandardMaterial3D.new(); m.albedo_color = Color(0.76, 0.77, 0.76) if k == "bld_door_grey" else Color(0.68, 0.70, 0.72); m.roughness = 0.36; m.metallic = 0.0 if k == "bld_door_grey" else 0.5; return m

## Освещение помещений: точечный свет у каждого потолочного светильника (<имя>.lights.json); включается, когда камера ближе 60 м
func _lights(name: String, pos: Vector3, rot_y: float, radius := 60.0) -> void:
	var path := BLD + name + ".lights.json"
	if not FileAccess.file_exists(path): return
	var pts = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not (pts is Array) or pts.is_empty(): return
	var il := InteriorLights.new(); il.radius = radius; il.position = pos; il.rotation.y = rot_y; add_child(il)
	for p in pts:
		var o := OmniLight3D.new(); o.position = Vector3(p[0], p[1], p[2])
		# светодиодная панель ≈4000 К: освещённость обеденного зала/кабинета ~300 лк — светильники перекрываются, спад мягкий
		o.light_color = Color(1.0, 0.95, 0.86); o.light_energy = 1.5; o.omni_range = 5.6; o.omni_attenuation = 0.9
		o.shadow_enabled = false; o.light_specular = 0.35; o.light_indirect_energy = 1.5
		il.add_child(o)

## Створки дверей здания (<имя>_doors.glb): каждая — на своей петле, открывается от подошедшего
func _doors(name: String, pos: Vector3, rot_y: float) -> void:
	var path := BLD + name + "_doors.glb"
	if not ResourceLoader.exists(path): return
	var root := Node3D.new(); root.name = name + "_doors"; root.position = pos; root.rotation.y = rot_y; add_child(root)
	var lj: Variant = JSON.parse_string(FileAccess.get_file_as_string(BLD + name + "_doors.json")) if FileAccess.file_exists(BLD + name + "_doors.json") else null; var lims: Dictionary = lj if lj is Dictionary else {}
	var sc: Node = (load(path) as PackedScene).instantiate()
	for ch in sc.find_children("*", "MeshInstance3D", true, false):
		var mi: MeshInstance3D = ch
		var xf: Transform3D = mi.transform
		var p := mi.get_parent()
		while p != null and p != sc:
			if p is Node3D: xf = (p as Node3D).transform * xf
			p = p.get_parent()
		mi.get_parent().remove_child(mi); mi.owner = null
		for i in mi.mesh.get_surface_count():
			var sm := mi.mesh.surface_get_material(i); var gk := str(sm.resource_name).get_slice(".", 0) if sm != null else ""
			var km := _kpp_mat(sm) if name == "kpp" else null
			mi.set_surface_override_material(i, km if km != null else TexLib.glass(gk.substr(4)) if gk.begins_with("bld_glass") else GlbModel._material(sm))   # затенение из Blender — в цвет
		mi.transform = Transform3D.IDENTITY
		var d := AutoDoor.new(); d.transform = xf; root.add_child(d); d.add_child(mi); d.setup(mi)
		var lm: Variant = lims.get(str(mi.name)); if lm is Array: d.lim = Vector2(minf(deg_to_rad(lm[0]), AutoDoor.OPEN), minf(deg_to_rad(lm[1]), AutoDoor.OPEN))
		if lm is Array and lm.size() > 2: d.reach = lm[2]
	sc.queue_free()

func _flush_mm() -> void:
	for name in _mm:
		var xf: Array = _mm[name]
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = GlbModel.load_merged(BLD + name + ".glb").mesh; mm.instance_count = xf.size()
		TexLib.apply_mesh(mm.mesh, true)
		for i in xf.size(): mm.set_instance_transform(i, xf[i])
		var mmi := MultiMeshInstance3D.new(); mmi.multimesh = mm; add_child(mmi)
	_mm.clear()

func _module(k: Kit, c: Vector3, rot_y: float, body: Material, label := "", door_side := 1.0, model := "") -> void:
	var b := Basis(Vector3.UP, rot_y)
	var y := _gy(c.x, c.z) + 0.35
	if model != "" and ResourceLoader.exists(BLD + model + ".glb"):
		# у модели вход в −z; door_side > 0 — вход в +z (разворот на 180°)
		if not _mm.has(model): _mm[model] = []
		_mm[model].append(Transform3D(Basis(Vector3.UP, rot_y + (PI if door_side > 0.0 else 0.0)), Vector3(c.x, y - 0.35, c.z)))
		return
	var at := func(lx: float, ly: float, lz: float) -> Vector3: return Vector3(c.x, y, c.z) + b * Vector3(lx, ly, lz)
	k.box(M.dark_grey, Vector3(MOD_L, 0.35, MOD_W), at.call(0, -0.175, 0), Vector3(0, rot_y, 0))            # опоры-лаги
	k.box(body, Vector3(MOD_L, MOD_H, MOD_W), at.call(0, MOD_H / 2.0, 0), Vector3(0, rot_y, 0))
	k.box(M.steel_light, Vector3(MOD_L + 0.06, 0.12, MOD_W + 0.06), at.call(0, MOD_H + 0.06, 0), Vector3(0, rot_y, 0))
	for i in 5: k.box(M.steel_light, Vector3(0.05, MOD_H, MOD_W + 0.04), at.call(-2.8 + i * 1.4, MOD_H / 2.0, 0), Vector3(0, rot_y, 0))
	k.box(M.dark_grey, Vector3(0.9, 2.0, 0.06), at.call(-1.8, 1.0, door_side * (MOD_W / 2.0 + 0.02)), Vector3(0, rot_y, 0))      # дверь
	k.box(M.glass, Vector3(1.1, 0.9, 0.05), at.call(1.2, 1.55, door_side * (MOD_W / 2.0 + 0.02)), Vector3(0, rot_y, 0))           # окно
	k.box(M.white, Vector3(0.7, 0.45, 0.25), at.call(1.2, 2.25, door_side * (MOD_W / 2.0 + 0.14)), Vector3(0, rot_y, 0))          # кондиционер
	k.box(M.steel, Vector3(1.1, 0.12, 0.8), at.call(-1.8, -0.15, door_side * (MOD_W / 2.0 + 0.45)), Vector3(0, rot_y, 0))        # ступень

## Санитарный блок (перекладина «Ш»): чередование модулей — туалеты и душевые раздельно для мужчин и женщин, прачечная
var laundry_rooms := []    # прачечные санитарного блока (Transform3D)
var shower_rooms := []     # душевые санитарного блока: {xf, male} — для службы душевых (sim/shower_service.gd)
var bar_corr := {}         # ось коридора санитарного блока: z, x0, x1, y (пол)
const BAR_ROOMS := ["room_wc_m", "room_shower_m", "room_shower_m", "room_wc_m", "room_wc_f", "room_shower_f", "room_laundry"]
var _rooms := []          # [модель, Transform3D] — для коллизий, обстановки, дверей и света
static var _shape_cache := {}
static var _int_cache := {}

## Комната-модуль городка: оболочка — в общий MultiMesh; обстановка, двери, свет и коллизия — отдельно (см. _flush_rooms)
func _room(model: String, gpos: Vector3, rot_y: float) -> void:
	if not ResourceLoader.exists(BLD + model + ".glb"): return
	if not _mm.has(model): _mm[model] = []
	var xf := Transform3D(Basis(Vector3.UP, rot_y), gpos)
	_mm[model].append(xf); _rooms.append([model, xf])

func _flush_rooms() -> void:
	var sb := StaticBody3D.new(); sb.name = "CampRoomsBody"; add_child(sb)
	for r in _rooms:
		var model: String = r[0]; var xf: Transform3D = r[1]; var fit: String = model + (r[2] if r.size() > 2 else ""); var baked: bool = RoomSet.has(fit) and (r.size() < 3 or ["_a", "_b", "_c", "_d"].all(func(q: String) -> bool: return RoomSet.has(model + q)))      # обстановка с рассчитанным светом (CampRooms)
		if not _shape_cache.has(model):
			_shape_cache[model] = GlbModel.load_merged(BLD + model + ".glb").mesh.create_trimesh_shape()
			var ip := BLD + model + "_int.glb"
			_int_cache[model] = GlbModel.load_merged(ip).mesh if not baked and ResourceLoader.exists(ip) else null
			if _int_cache[model] != null:
				TexLib.apply_mesh(_int_cache[model]); _shape_cache[model + "_int"] = _int_cache[model].create_trimesh_shape()
		var cs := CollisionShape3D.new(); cs.shape = _shape_cache[model]; cs.transform = xf; sb.add_child(cs)
		if _int_cache[model] != null:
			var mi := MeshInstance3D.new(); mi.mesh = _int_cache[model]; mi.transform = xf
			mi.visibility_range_end = 30.0; mi.visibility_range_end_margin = 3.0      # обстановку видно только вблизи
			add_child(mi)
			var ci := CollisionShape3D.new(); ci.shape = _shape_cache[model + "_int"]; ci.transform = xf; sb.add_child(ci)
		_doors(model, xf.origin, xf.basis.get_euler().y)
		if baked: CampRooms.of(self).add(fit, xf)
		else: _lights(model, xf.origin, xf.basis.get_euler().y, 22.0)
	_rooms.clear()

## Табличка у двери жилой комнаты: номер и фамилии проживающих
func _room_plate(xf: Transform3D, number: int, residents: Dictionary) -> void:
	var names: Array = residents.get(number, [])
	var lines := []
	for p in names: lines.append(G.staff.short(p))
	_rooms.back().append("_d" if names.is_empty() else "_c" if bool(names[0].get("female", false)) else ["_a", "_b"][(number * 7 + number / 5) % 2])      # вариант обстановки: свободная, женская, две мужские
	if lines.is_empty(): lines.append("свободна")
	_door_sign(xf, "Комната %d" % number, lines, "living")

## Дверная табличка (как в общежитии): алюминиевая рамка, белое поле, цветная полоса по назначению, пиктограмма М/Ж,
## чёткий текст. Крепится на торцевую стену модуля справа от двери, на высоте 1,6 м. kind: living | m | f | laundry
func _door_sign(xf: Transform3D, title: String, lines: Array, kind: String) -> void:
	var band: Color = {"living": Color(0.1, 0.45, 0.25), "m": Color(0.1, 0.3, 0.7), "f": Color(0.75, 0.15, 0.2), "laundry": Color(0.4, 0.42, 0.45)}[kind]
	var root := Node3D.new(); root.transform = xf * Transform3D(Basis(Vector3.UP, -PI / 2.0), Vector3(-MOD_L * 0.5 - 0.004, 1.6, 0.8))
	add_child(root)          # локально: +z — к человеку в коридоре, x — вдоль стены, y — вверх
	var h := 0.2 + 0.035 * maxi(0, lines.size() - 1)
	var mk := func(size: Vector3, pos: Vector3, col: Color, metal := 0.0, rough := 0.5) -> void:
		var mi := MeshInstance3D.new(); var b := BoxMesh.new(); b.size = size; mi.mesh = b; mi.position = pos
		var m := StandardMaterial3D.new(); m.albedo_color = col; m.metallic = metal; m.roughness = rough; mi.material_override = m
		mi.visibility_range_end = 25.0; root.add_child(mi)
	mk.call(Vector3(0.32, h + 0.02, 0.008), Vector3(0, 0, 0.004), Color(0.75, 0.76, 0.78), 0.85, 0.3)       # рамка (анодированный алюминий)
	mk.call(Vector3(0.3, h, 0.004), Vector3(0, 0, 0.01), Color(0.97, 0.97, 0.96), 0.0, 0.25)                 # белое поле
	mk.call(Vector3(0.3, 0.045, 0.002), Vector3(0, h * 0.5 - 0.0225, 0.0125), band, 0.0, 0.4)                 # цветная полоса
	var lbl := func(txt: String, pos: Vector3, fs: int, col: Color, al := HORIZONTAL_ALIGNMENT_LEFT) -> void:
		var l := Label3D.new(); l.text = txt; l.font_size = fs; l.pixel_size = 0.0005; l.modulate = col; l.outline_size = 0
		l.horizontal_alignment = al; l.double_sided = false; l.position = pos; l.visibility_range_end = 12.0; l.no_depth_test = false
		root.add_child(l)
	lbl.call(title, Vector3(0, h * 0.5 - 0.0225, 0.0145), 56, Color(1, 1, 1), HORIZONTAL_ALIGNMENT_CENTER)
	var y := h * 0.5 - 0.07
	var x_text := -0.135
	if kind == "m" or kind == "f":                 # пиктограмма в кружке
		var c := MeshInstance3D.new(); var cm := CylinderMesh.new(); cm.top_radius = 0.045; cm.bottom_radius = 0.045; cm.height = 0.003; cm.radial_segments = 40
		c.mesh = cm; c.rotation.x = PI / 2.0; c.position = Vector3(-0.1, y - 0.03, 0.0135)
		var m2 := StandardMaterial3D.new(); m2.albedo_color = band; c.material_override = m2; root.add_child(c)
		lbl.call("М" if kind == "m" else "Ж", Vector3(-0.1, y - 0.03, 0.0155), 120, Color(1, 1, 1), HORIZONTAL_ALIGNMENT_CENTER)
		x_text = -0.04
	for t in lines:
		lbl.call(str(t), Vector3(x_text + (0.0 if kind == "living" else 0.0), y, 0.0145), 44, Color(0.08, 0.1, 0.16))
		y -= 0.035

## Украшения городка: модель (deco_*.glb) в точке, видна вблизи; столкновение (слой 2 — только человек) по габаритам
static var _deco_cache := {}
func _deco(name: String, xf: Transform3D, scl := 1.0) -> MeshInstance3D:
	var path := BLD + name + ".glb"
	if not ResourceLoader.exists(path): return null
	if not _deco_cache.has(name):
		var m: Mesh = GlbModel.load_merged(path).mesh; TexLib.apply_mesh(m); _deco_cache[name] = m
	var mi := MeshInstance3D.new(); mi.mesh = _deco_cache[name]; mi.transform = xf.scaled_local(Vector3.ONE * scl)
	mi.visibility_range_end = 40.0; add_child(mi)
	if name != "deco_frame":
		var sb := StaticBody3D.new(); sb.collision_layer = 2; sb.collision_mask = 0
		var cs := CollisionShape3D.new(); var b := BoxShape3D.new(); var bb: AABB = mi.mesh.get_aabb()
		if name == "deco_shoerack": bb = AABB(Vector3(-0.61, 0, -0.17), Vector3(1.22, 0.52, 0.34))      # без коврика: по нему ходят
		b.size = bb.size * scl; cs.shape = b; cs.position = bb.get_center() * scl; sb.add_child(cs); mi.add_child(sb)
	return mi

## Картина в багетной раме: холст — изображение из assets/art (классика пейзажа, общественное достояние); каждая своя
static var _art := []
static var _art_i := 0
func _painting(xf: Transform3D, scl := 1.0) -> void:
	var mi := _deco("deco_frame", xf, scl)
	if mi == null: return
	if _art.is_empty():
		for i in 40:
			var ap := "res://assets/art/painting_%02d.jpg" % i
			if ResourceLoader.exists(ap): _art.append(load(ap))
	if _art.is_empty(): return
	var tex: Texture2D = _art[_art_i % _art.size()]; _art_i += 1
	for i in mi.mesh.get_surface_count():
		var sm := mi.mesh.surface_get_material(i)
		if sm != null and str(sm.resource_name).begins_with("canvas"):
			var cm := StandardMaterial3D.new(); cm.albedo_texture = tex; cm.roughness = 0.75
			# холст 0,8 × 0,6: изображение вписывается по ширине (UV куба — по граням; переводим в мировые координаты рамы)
			cm.uv1_triplanar = true; cm.uv1_world_triplanar = false; cm.uv1_scale = Vector3(1.25, 1.6667, 1.0); cm.uv1_offset = Vector3(0.5, -0.5, 0.0)      # движок сам переворачивает y в трёхосевой развёртке
			mi.set_surface_override_material(i, cm)

## Украшение коридоров городка: картины, скамьи, растения, доски объявлений, кулер, обувницы у выходов
func _camp_decor_inside(o: Vector3, y0: float, half_bar: float, cz0: float, cz1: float, wing_x: Array, wl: float) -> void:
	var nz := cz1 - 0.07                                      # внутренняя грань северной стены перекладины
	var face_s := Basis(Vector3.UP, PI)                       # «лицом» к −z (в коридор от северной стены)
	var x0 := o.x - half_bar; var x1 := o.x + half_bar; var baked := RoomSet.has("room_camp_bar")      # скамьи, цветы, обувницы, доски, кулер — в рассчитанной сцене коридора
	var cuts := [x0]
	for wx in wing_x: cuts.append(wx - CAMP_W * 0.5); cuts.append(wx + CAMP_W * 0.5)
	cuts.append(x1)
	for k in range(0, cuts.size(), 2):
		var a: float = cuts[k]; var b: float = cuts[k + 1]; var L: float = b - a
		var nwin := int(L / 6.0)
		for i in nwin - 1:                                    # простенки между окнами: картина и скамья
			var xp := a + L * (i + 1.0) / nwin
			_painting(Transform3D(face_s, Vector3(xp, y0 + 1.6, nz - 0.02)))
			if not baked: _deco("deco_bench", Transform3D(Basis.IDENTITY, Vector3(xp, y0, nz - 0.3)))
		if k > 0 and not baked: _deco("deco_ficus", Transform3D(Basis.IDENTITY, Vector3(a + 0.35, y0, nz - 0.32)))
		if k < cuts.size() - 2 and not baked: _deco("deco_ficus", Transform3D(Basis.IDENTITY, Vector3(b - 0.35, y0, nz - 0.32)))
	for sx in [] if baked else [-1.0, 1.0]:                   # у выходов перекладины: обувница, доска объявлений
		var xe: float = o.x + sx * (half_bar - 0.9)
		_deco("deco_shoerack", Transform3D(Basis.IDENTITY, Vector3(xe, y0, nz - 0.2)))
		_deco("deco_board", Transform3D(face_s, Vector3(o.x + sx * (half_bar - 2.6), y0 - 0.1, nz - 0.01)))
	if not baked: _deco("deco_cooler", Transform3D(Basis.IDENTITY, Vector3(o.x + 4.0, y0, nz - 0.22)))
	for wx in [] if RoomSet.has("room_camp_wing") else wing_x:                                         # крылья: цветы у выхода, обувница
		var ze: float = cz1 + wl - 0.36      # подставка с цветами — в простенке между выходом и дверью последней комнаты
		for sx in [-1.0, 1.0]: _deco("deco_plant_stand", Transform3D(Basis.IDENTITY, Vector3(wx + sx * 0.91, y0, ze)), 0.72)
		_deco("deco_shoerack", Transform3D(Basis(Vector3.UP, -PI / 2.0), Vector3(wx - 1.07, y0, cz1 + wl - CAMP_W)), 0.85)      # спинкой к стене, между дверями двух последних комнат

## Полый коридор городка: пол (линолеум), потолок, светильники; продольные стены — торцы комнат с дверями.
## along_z — коридор вдоль z (крыло) или вдоль x (перекладина: северная стена с окнами и проёмами в крылья opens=[[x0,x1],…])
func _corridor(c: Vector3, length: float, width: float, along_z: bool, opens: Array) -> void:
	var k := Kit.new()
	var fl: Material = TexLib.mat("lino_old"); var wl: Material = TexLib.mat("plaster_paint"); var ce: Material = TexLib.mat("plaster_paint")
	var sz := Vector3(width, 0.04, length) if along_z else Vector3(length, 0.04, width)
	var y0 := c.y
	var bk := "room_camp_wing" if along_z and length > 40.0 else "room_camp_block" if along_z else "room_camp_bar"; var baked := RoomSet.has(bk)      # отделка, обстановка и рассчитанный свет (CampRooms); дальний вид — коробки ниже
	if baked: CampRooms.of(self).add(bk, Transform3D(Basis.IDENTITY, Vector3(c.x, y0 - 0.35, c.z)), Vector3(sz.x * 0.5, 2.0, sz.z * 0.5))
	k.box(fl, sz, Vector3(c.x, y0 - (0.018 if baked else 0.01), c.z)); k.box(ce, sz, Vector3(c.x, y0 + 2.22, c.z))
	var cb := StaticBody3D.new(); add_child(cb)
	var col := func(size: Vector3, pos: Vector3) -> void:
		var s2 := CollisionShape3D.new(); var b := BoxShape3D.new(); b.size = size; s2.shape = b; s2.position = pos; cb.add_child(s2)
	col.call(Vector3(sz.x, 0.1, sz.z), Vector3(c.x, y0 - 0.06, c.z))
	if not along_z:
		# северная стена перекладины: окна между крыльями, проёмы в коридоры крыльев
		var zn := c.z + width * 0.5
		var x0 := c.x - length * 0.5; var segs := []; var a := x0
		var srt := opens.duplicate(); srt.sort_custom(func(p, q): return p[0] < q[0])
		for op in srt: segs.append([a, op[0]]); a = op[1]
		segs.append([a, c.x + length * 0.5])
		var zw := zn - 0.02          # стена чуть внутрь — наружная обвязка фасада не проступает в коридор
		for sgm in segs:
			var L2: float = sgm[1] - sgm[0]; var xm: float = (sgm[0] + sgm[1]) * 0.5
			col.call(Vector3(L2, 2.3, 0.12), Vector3(xm, y0 + 1.15, zw))
			# стена с настоящими оконными проёмами: низ (до подоконника), верх (над окном), простенки; в проёме — стеклопакет, рама, подоконник
			var nwin := int(L2 / 6.0)
			var wins := []
			for i in nwin: wins.append(sgm[0] + L2 * (i + 0.5) / nwin)
			k.box(wl, Vector3(L2, 1.05, 0.1), Vector3(xm, y0 + 0.525, zw)); k.box(wl, Vector3(L2, 0.37, 0.1), Vector3(xm, y0 + 2.035, zw))
			var a2: float = sgm[0]
			for wx2 in wins:
				var pl: float = (wx2 - 0.5) - a2
				if pl > 0.01: k.box(wl, Vector3(pl, 0.8, 0.1), Vector3(a2 + pl * 0.5, y0 + 1.45, zw))
				a2 = wx2 + 0.5
				k.box(M.glass, Vector3(1.0, 0.8, 0.02), Vector3(wx2, y0 + 1.45, zw))
				k.box(M.white, Vector3(1.0, 0.05, 0.06), Vector3(wx2, y0 + 1.07, zw)); k.box(M.white, Vector3(1.0, 0.05, 0.06), Vector3(wx2, y0 + 1.83, zw))
				k.box(M.white, Vector3(0.04, 0.8, 0.06), Vector3(wx2, y0 + 1.45, zw))
				if not baked: k.box(M.white, Vector3(1.1, 0.03, 0.22), Vector3(wx2, y0 + 1.04, zw - 0.08))       # подоконник внутри
				k.box(M.steel_light, Vector3(1.1, 0.02, 0.16), Vector3(wx2, y0 + 1.03, zw + 0.12))  # отлив снаружи
			var pr: float = sgm[1] - a2
			if pr > 0.01: k.box(wl, Vector3(pr, 0.8, 0.1), Vector3(a2 + pr * 0.5, y0 + 1.45, zw))
		for sx in [-1.0, 1.0]:      # торцы перекладины — с проёмом выхода
			var xe: float = c.x + sx * length * 0.5
			for zz in [[c.z - width * 0.5, c.z - 0.65], [c.z + 0.65, c.z + width * 0.5]]:
				var w2: float = zz[1] - zz[0]
				k.box(wl, Vector3(0.1, 2.22, w2), Vector3(xe, y0 + 1.1, (zz[0] + zz[1]) * 0.5)); col.call(Vector3(0.12, 2.3, w2), Vector3(xe, y0 + 1.15, (zz[0] + zz[1]) * 0.5))
			k.box(wl, Vector3(0.1, 0.12, 1.3), Vector3(xe, y0 + 2.16, c.z))
	else:
		var ze := c.z + length * 0.5     # дальний торец крыла — проём выхода
		for xx in [[c.x - width * 0.5, c.x - 0.65], [c.x + 0.65, c.x + width * 0.5]]:
			var w3: float = xx[1] - xx[0]
			k.box(wl, Vector3(w3, 2.22, 0.1), Vector3((xx[0] + xx[1]) * 0.5, y0 + 1.1, ze)); col.call(Vector3(w3, 2.3, 0.12), Vector3((xx[0] + xx[1]) * 0.5, y0 + 1.15, ze))
		k.box(wl, Vector3(1.3, 0.12, 0.1), Vector3(c.x, y0 + 2.16, ze))
	# светильники (панели) и точечный свет — группами по 12 м, включаются вблизи
	var n := int(length / 4.0)
	var groups := {}
	for i in n:
		var t := -length * 0.5 + length * (i + 0.5) / n
		var lp := Vector3(c.x, y0 + 2.19, c.z + t) if along_z else Vector3(c.x + t, y0 + 2.19, c.z)
		k.box(M.light, Vector3(0.6, 0.03, 0.6), lp)
		if baked: continue                             # лампы — в сцене коридора
		var gk := int((t + length * 0.5) / 12.0)
		if not groups.has(gk):
			var il := InteriorLights.new(); il.radius = 25.0; il.position = lp; add_child(il); groups[gk] = il
		var o := OmniLight3D.new(); o.position = lp - (groups[gk] as Node3D).position - Vector3(0, 0.08, 0)
		o.light_color = Color(1.0, 0.96, 0.88); o.light_energy = 0.8; o.omni_range = 4.5; o.shadow_enabled = false
		groups[gk].add_child(o)
	k.build(self)

## Дверь выхода из коридора городка (полотно с остеклением на петлях, открывается от подошедшего)
func _exit_door(p: Vector3, dir: Vector3) -> void:
	var side := Vector3(-dir.z, 0, dir.x)
	if ResourceLoader.exists(BLD + "camp_exit_doors.glb"):      # модель: стеклопакет, штанга «антипаника» внутри, скоба снаружи, доводчик
		_doors("camp_exit", p - side * 0.56, atan2(side.x, side.z) - PI / 2.0); return
	var leaf := MeshInstance3D.new(); var am := ArrayMesh.new()
	var kk := Kit.new()
	kk.box(M.dark_grey, Vector3(1.18, 2.08, 0.05), Vector3(0.56, 1.06, 0)); kk.box(M.glass, Vector3(0.5, 0.7, 0.06), Vector3(0.56, 1.5, 0))      # ось петли — в 3 см от края полотна, низ на 2 см выше пола
	kk.box(M.steel_light, Vector3(0.03, 0.3, 0.1), Vector3(1.01, 1.0, 0))
	var holder := Node3D.new(); kk.build(holder)
	var d := AutoDoor.new(); d.lim = Vector2(AutoDoor.OPEN, 0.0)      # эвакуационный выход открывается только наружу
	d.transform = Transform3D(Basis(Vector3.UP, atan2(side.x, side.z) - PI / 2.0), p - side * 0.56)
	add_child(d)
	for ch in holder.get_children():
		if ch is MeshInstance3D:
			holder.remove_child(ch); d.add_child(ch); d.setup(ch); break
	holder.queue_free()

## Городок «Ш» — единое модульное здание из контейнеров: перекладина (санитарно-бытовые модули встык + общий коридор)
## и три жилых крыла (два ряда модулей встык, между ними закрытый коридор). Сплошной цоколь, общий карниз и парапет,
## окна и кондиционеры на внешних торцах модулей. Выходы (тамбур, крыльцо, пандус, козырёк) — на всех пяти концах «Ш».
const CAMP_W := 2.44     # шаг модулей встык (ширина контейнера)
const CAMP_N_BAR := 28
const CAMP_N_WING := 22
const CAMP_WING_DX := 26.8
func _camp_sh(o: Vector3) -> void:
	var k := Kit.new()
	var blue := _mat(Color(0.2, 0.42, 0.7), 0.6); var white := _mat(Color(0.88, 0.89, 0.9), 0.6); var yel := _mat(Color(0.95, 0.72, 0.12), 0.6)
	var corr := _mat(Color(0.8, 0.82, 0.84), 0.6); var plinth := TexLib.facade(Color(0.3, 0.31, 0.33), 2, false, _gy(o.x, o.z)); var trim := TexLib.facade(Color(0.16, 0.33, 0.55), 2, false, _gy(o.x, o.z))
	var y0 := _gy(o.x, o.z) + 0.35; var top := y0 + MOD_H
	var kl := Kit.new(); var lit := StandardMaterial3D.new(); lit.albedo_color = Color(1.0, 0.85, 0.55); lit.emission_enabled = true
	lit.emission = Color(1.0, 0.8, 0.5); lit.emission_energy_multiplier = 1.6
	var half_bar := CAMP_N_BAR * CAMP_W * 0.5
	var bz := o.z                                  # ось перекладины (модули длинной стороной вдоль z)
	var cz0 := bz + MOD_L * 0.5; var cz1 := cz0 + CAMP_W   # общий коридор вдоль северной стороны перекладины
	# перекладина: санитарно-бытовые модули встык
	for i in CAMP_N_BAR:
		var x: float = o.x - half_bar + CAMP_W * 0.5 + i * CAMP_W
		var rm: String = BAR_ROOMS[i % BAR_ROOMS.size()]
		_room(rm, Vector3(x, _gy(x, bz), bz), PI / 2.0)       # вход из коридора с севера
		var bxf := Transform3D(Basis(Vector3.UP, PI / 2.0), Vector3(x, _gy(x, bz), bz))
		if rm.begins_with("room_shower"): shower_rooms.append({"xf": bxf, "male": rm.ends_with("_m")})
		match rm:
			"room_wc_m": _door_sign(bxf, "Туалет", ["мужской"], "m")
			"room_wc_f": _door_sign(bxf, "Туалет", ["женский"], "f")
			"room_shower_m": _door_sign(bxf, "Душевая", ["мужская", "06:00–23:00"], "m")
			"room_shower_f": _door_sign(bxf, "Душевая", ["женская", "06:00–23:00"], "f")
			"room_laundry":
				laundry_rooms.append(bxf)
				var kp: Dictionary = {}
				for q in G.staff.people: if str(q.position).begins_with("Кастелянша"): kp = q
				_door_sign(bxf, "Прачечная", ["08:00–20:00", "отв. " + (G.staff.short(kp) if not kp.is_empty() else "комендант")], "laundry")
	var wing_x := [o.x - CAMP_WING_DX, o.x, o.x + CAMP_WING_DX]
	var bar_open := []
	for wx in wing_x: bar_open.append([wx - CAMP_W * 0.5, wx + CAMP_W * 0.5])
	_corridor(Vector3(o.x, y0, (cz0 + cz1) * 0.5), CAMP_N_BAR * CAMP_W, CAMP_W, false, bar_open)
	bar_corr = {"z": (cz0 + cz1) * 0.5, "x0": o.x - half_bar, "x1": o.x + half_bar, "y": y0 + 0.01}
	var bar_r := Rect2(o.x - half_bar, bz - MOD_L * 0.5, CAMP_N_BAR * CAMP_W, cz1 - (bz - MOD_L * 0.5))
	_block_shell(k, bar_r, y0, top, plinth, trim)
	_gable_roof(k, bar_r, top, false)
	for i in CAMP_N_BAR + 1: k.box(trim, Vector3(0.1, MOD_H, 0.06), Vector3(o.x - half_bar + i * CAMP_W, y0 + MOD_H * 0.5, bz - MOD_L * 0.5 - 0.03))   # синие стыки модулей
	# выходы на торцах перекладины (запад и восток)
	# по оси коридора: раньше двери стояли против боковой стены крайнего модуля
	_exit(k, Vector3(o.x - half_bar, y0, (cz0 + cz1) * 0.5), Vector3(-1, 0, 0), "ВЫХОД · Санитарно-бытовой блок")
	_exit(k, Vector3(o.x + half_bar, y0, (cz0 + cz1) * 0.5), Vector3(1, 0, 0), "ВЫХОД · Санитарно-бытовой блок")
	# три жилых крыла: два ряда модулей встык и закрытый коридор между ними
	var off := CAMP_W * 0.5 + MOD_L * 0.5
	var residents: Dictionary = G.staff.room_residents() if G.staff else {}          # центр модуля от оси коридора
	var wl := CAMP_N_WING * CAMP_W
	for wi in 3:
		var wx: float = wing_x[wi]
		for i in CAMP_N_WING:
			var z: float = cz1 + CAMP_W * 0.5 + i * CAMP_W
			for sx in [-1.0, 1.0]:
				var rx: float = wx + sx * off
				var rxf := Transform3D(Basis(Vector3.UP, PI if sx < 0.0 else 0.0), Vector3(rx, _gy(rx, z), z))
				_room("room_living", rxf.origin, PI if sx < 0.0 else 0.0)        # дверь — в коридор крыла, окно — наружу
				_room_plate(rxf, (wi + 1) * 100 + i * 2 + (1 if sx < 0.0 else 2), residents)
				if i % 2 == 0:   # в коридоре — небольшая картина по другую сторону двери от таблички
					_painting(rxf * Transform3D(Basis(Vector3.UP, -PI / 2.0), Vector3(-MOD_L * 0.5 - 0.012, 1.55, -0.8)), 0.55)
				_painting(rxf * Transform3D(Basis(Vector3.UP, PI), Vector3(1.5, 0.36 + 1.55, 1.1375 if RoomSet.has("room_living_a") else 1.126)), 0.6)   # в комнате — на длинной стене
				var ex: float = wx + sx * (off + MOD_L * 0.5 + 0.03)
				_ac(Vector3(ex, y0 + 2.2, z + 0.55), sx)      # наружный блок кондиционера
		_corridor(Vector3(wx, y0, cz1 + wl * 0.5), wl, CAMP_W, true, [])
		var wr := Rect2(wx - off - MOD_L * 0.5, cz1, (off + MOD_L * 0.5) * 2.0, wl)
		_block_shell(k, wr, y0, top, plinth, trim)
		_gable_roof(k, Rect2(wr.position.x, bar_r.position.y, wr.size.x, wr.end.y - bar_r.position.y), top, true)   # кровля крыла продолжается до фасада перекладины (пересечение скатов)
		for i in CAMP_N_WING + 1:
			for sx in [-1.0, 1.0]: k.box(trim, Vector3(0.06, MOD_H, 0.1), Vector3(wx + sx * (off + MOD_L * 0.5 + 0.03), y0 + MOD_H * 0.5, cz1 + i * CAMP_W))
		_exit(k, Vector3(wx, y0, cz1 + wl), Vector3(0, 0, 1), "ВЫХОД · Жилое крыло %d" % (wi + 1))
	k.build(self); _flush_mm(); _flush_rooms()
	_camp_decor_inside(o, y0, half_bar, cz0, cz1, wing_x, CAMP_N_WING * CAMP_W)
	var lw := kl.build(self, false); lw.add_to_group("night_lights")   # свет в окнах включается в тёмное время
	_fascia("ВАХТОВЫЙ ГОРОДОК «ЁШЛИК-1»", Vector3(o.x, top + 0.62, bz - MOD_L * 0.5 - 0.62), PI, 9.6, 0.86, 0.50)
	for wi in 3: _fascia("ЖИЛОЕ КРЫЛО %d" % (wi + 1), Vector3(wing_x[wi], top + 0.52, cz1 + wl + 0.03), 0.0, 3.4, 0.52, 0.30)
	var cd := CampDecor.new(); cd.name = "CampDecor"; add_child(cd); cd.decorate(o, wing_x, cz1, wl, half_bar, bz - MOD_L * 0.5)

## Развитие предприятия («Жилые модули ×10»): отдельный жилой блок восточнее крыла 3 — два ряда по 5 модулей,
## закрытый коридор между ними, оболочка и синяя двускатная кровля как у крыльев «Ш», вход и выход с крыльцами
var living_blocks := 0
func add_living_block() -> void:
	living_blocks += 1
	var bn := 3 + living_blocks                                     # номер блока (крылья «Ш» — 1…3)
	var n := 5
	var wx: float = 287.0 + CAMP_WING_DX * 2.0 + 8.0 + float(living_blocks - 1) * 24.0
	var z0: float = 160.0 + MOD_L * 0.5 + CAMP_W + 6.0
	var off := CAMP_W * 0.5 + MOD_L * 0.5; var wl := n * CAMP_W
	var y0 := _gy(wx, z0 + wl * 0.5) + 0.35; var top := y0 + MOD_H
	var k := Kit.new()
	var plinth := _mat(Color(0.3, 0.31, 0.33), 0.8); var trim := _mat(Color(0.16, 0.33, 0.62), 0.5)
	var residents: Dictionary = G.staff.room_residents() if G.staff else {}
	for i in n:
		var z: float = z0 + CAMP_W * 0.5 + i * CAMP_W
		for sx in [-1.0, 1.0]:
			var rx: float = wx + sx * off
			var rxf := Transform3D(Basis(Vector3.UP, PI if sx < 0.0 else 0.0), Vector3(rx, _gy(rx, z), z))
			_room("room_living", rxf.origin, PI if sx < 0.0 else 0.0)
			_room_plate(rxf, bn * 100 + i * 2 + (1 if sx < 0.0 else 2), residents)
			_ac(Vector3(wx + sx * (off + MOD_L * 0.5 + 0.03), y0 + 2.2, z + 0.55), sx)
	_corridor(Vector3(wx, y0, z0 + wl * 0.5), wl, CAMP_W, true, [])
	var wr := Rect2(wx - off - MOD_L * 0.5, z0, (off + MOD_L * 0.5) * 2.0, wl)
	_block_shell(k, wr, y0, top, plinth, trim)
	_gable_roof(k, wr, top, true)
	for i in n + 1:
		for sx in [-1.0, 1.0]: k.box(trim, Vector3(0.06, MOD_H, 0.1), Vector3(wx + sx * (off + MOD_L * 0.5 + 0.03), y0 + MOD_H * 0.5, z0 + i * CAMP_W))   # синие стыки модулей
	_exit(k, Vector3(wx, y0, z0 + wl), Vector3(0, 0, 1), "ВЫХОД · Жилой блок %d" % bn)
	_exit(k, Vector3(wx, y0, z0), Vector3(0, 0, -1), "ВХОД · Жилой блок %d" % bn)
	k.build(self); _flush_mm(); _flush_rooms()
	_fascia("ЖИЛОЙ БЛОК %d" % bn, Vector3(wx, top + 0.52, z0 - 0.03), PI, 3.4, 0.52, 0.30)

## Оболочка блока: тёмный фундамент-цоколь, синие полосы обвязки внизу и под карнизом (единое здание)
func _block_shell(k: Kit, r: Rect2, y0: float, top: float, plinth: Material, trim: Material) -> void:
	var cx := r.position.x + r.size.x * 0.5; var cz := r.position.y + r.size.y * 0.5
	for e in [[Vector3(r.size.x + 0.1, 0, 0.08), Vector3(cx, 0, r.position.y - 0.04)], [Vector3(r.size.x + 0.1, 0, 0.08), Vector3(cx, 0, r.end.y + 0.04)],
			[Vector3(0.08, 0, r.size.y + 0.1), Vector3(r.position.x - 0.04, 0, cz)], [Vector3(0.08, 0, r.size.y + 0.1), Vector3(r.end.x + 0.04, 0, cz)]]:
		var sz: Vector3 = e[0]; var p: Vector3 = e[1]
		k.box(plinth, Vector3(sz.x, 0.5, sz.z), Vector3(p.x, y0 - 0.12, p.z))                              # фундамент-цоколь
		k.box(trim, Vector3(sz.x + 0.02, 0.16, sz.z + 0.02), Vector3(p.x, y0 + 0.1, p.z))                    # нижняя синяя обвязка
		k.box(trim, Vector3(sz.x + 0.02, 0.18, sz.z + 0.02), Vector3(p.x, top - 0.09, p.z))                  # верхняя синяя обвязка

## Двускатная кровля из синего профлиста (уклон ~20°): белые фронтоны с жалюзийным окном, свесы, конёк, ветровые планки.
## r — прямоугольник в плане, ridge_z — конёк вдоль оси z (иначе вдоль x)
func _gable_roof(k: Kit, r: Rect2, y: float, ridge_z: bool) -> void:
	var span: float = r.size.x if ridge_z else r.size.y
	var length: float = r.size.y if ridge_z else r.size.x
	var pitch := deg_to_rad(20.0); var h := span * 0.5 * tan(pitch); var ov := 0.45
	var c := Vector3(r.position.x + r.size.x * 0.5, y, r.position.y + r.size.y * 0.5)
	var basis := Basis(Vector3.UP, PI / 2.0) if ridge_z else Basis.IDENTITY     # профиль вытягивается вдоль x → вдоль конька
	var along: Vector3 = Vector3(0, 0, 1) if ridge_z else Vector3(1, 0, 0)
	var across: Vector3 = Vector3(1, 0, 0) if ridge_z else Vector3(0, 0, 1)
	var gy := _gy(c.x, c.z); var roof := TexLib.facade(Color(0.1, 0.25, 0.62), 1, false, gy).duplicate(); roof.set_shader_parameter("geo", 1.0); if G.world.terrain != null: G.world.terrain.maps.bind(roof)
	var gable := TexLib.facade(Color(0.80, 0.81, 0.82), 0, false, gy); var blue := TexLib.facade(Color(0.12, 0.3, 0.55), 2, false, gy)
	# объём чердака с треугольными фронтонами
	k.profile(gable, PackedVector2Array([Vector2(-span * 0.5, 0), Vector2(span * 0.5, 0), Vector2(0, h)]), length - 0.02, 0.0, 0.0, Transform3D(basis, c))
	# скаты кровли со свесами
	var w := (span * 0.5 + ov) / cos(pitch)
	for sd in [-1.0, 1.0]:
		var mid: Vector3 = c + across * sd * (span * 0.25 + ov * 0.5) + Vector3(0, h * 0.5 - ov * 0.5 * tan(pitch) + 0.06, 0)
		var tilt := Basis(along, -sd * pitch) if ridge_z else Basis(along, sd * pitch)
		var sz := Vector3(length + ov * 2.0, 0.07, w) if not ridge_z else Vector3(w, 0.07, length + ov * 2.0)
		var vd: Vector3 = (across * sd * cos(pitch) - Vector3(0, sin(pitch), 0)).normalized(); var nn: Vector3 = (across * sd * sin(pitch) + Vector3(0, cos(pitch), 0)).normalized()
		Cladding.sheet(self, roof, mid + nn * 0.012, along, vd, length + ov * 2.0, w); k.box(M.steel_light, sz * (Vector3(1.0, 0.45, 0.985) if not ridge_z else Vector3(0.985, 0.45, 1.0)), mid - nn * 0.012, tilt.get_euler())      # профлист по обрешётке, снизу подшив свеса
		var ge: Vector3 = mid + vd * (w * 0.5 - 0.75) + nn * 0.05; Cladding.snow_guard(k, blue, ge - along * (length * 0.5 + 0.2), ge + along * (length * 0.5 + 0.2), nn, vd)
		# ветровые планки по скатам на фронтонах
		for e in [-1.0, 1.0]:
			var ep: Vector3 = mid + along * e * (length * 0.5 + ov) + Vector3(0, -0.06, 0)
			var bsz := Vector3(0.12, 0.22, w) if not ridge_z else Vector3(w, 0.22, 0.12)
			k.box(blue, bsz, ep, tilt.get_euler())
	var tp3 := tan(pitch); var rc := PackedVector2Array([Vector2(-0.23, -0.23 * tp3 - 0.014), Vector2(-0.215, -0.215 * tp3), Vector2(-0.03, -0.03 * tp3), Vector2(-0.014, 0.012), Vector2(0.014, 0.012), Vector2(0.03, -0.03 * tp3), Vector2(0.215, -0.215 * tp3), Vector2(0.23, -0.23 * tp3 - 0.014), Vector2(0.21, -0.21 * tp3 - 0.012), Vector2(0.0, -0.016), Vector2(-0.21, -0.21 * tp3 - 0.012)])
	k.profile(blue, rc, length + ov * 2.0, 0.0, 0.0, Transform3D(basis, c + Vector3(0, h + 0.135, 0)))      # коньковая планка
	# водосток: желоб под каждым свесом, трубы по концам до отмостки
	for sd: float in [-1.0, 1.0]:
		var gz: Vector3 = c + across * sd * (span * 0.5 + ov + 0.05) + Vector3(0, -ov * tan(pitch) - 0.02, 0); var gb := Basis(Vector3.UP, 0.0 if not ridge_z else PI / 2.0)
		k.box(blue, Vector3(length + ov * 2.0, 0.012, 0.13), gz + Vector3(0, -0.05, 0), gb.get_euler())
		for w2: float in [-1.0, 1.0]: k.box(blue, Vector3(length + ov * 2.0, 0.11, 0.012), gz + across * w2 * 0.062, gb.get_euler())
		for e: float in [-1.0, 1.0]:
			var dp: Vector3 = c + along * e * (length * 0.5 - 0.25) + across * sd * (span * 0.5 + 0.09); var tp2: Vector3 = gz + along * e * (length * 0.5 - 0.25)
			k.chain(blue, [tp2 + Vector3(0, -0.05, 0), tp2 + Vector3(0, -0.16, 0), Vector3(dp.x, tp2.y - 0.42, dp.z), Vector3(dp.x, gy + 0.42, dp.z), Vector3(dp.x, gy + 0.34, dp.z) + across * sd * 0.14], [0.045, 0.045, 0.045, 0.045, 0.045], 10)
			RainFx.outlet(Vector3(dp.x, gy + 0.33, dp.z) + across * sd * 0.16, across * sd * 0.7 + Vector3.DOWN, (length * 0.5 + ov) * (span * 0.5 + ov))      # вода с половины ската
	# жалюзийное окно на каждом фронтоне
	for e in [-1.0, 1.0]:
		var gp: Vector3 = c + along * e * (length * 0.5 + 0.01) + Vector3(0, h * 0.42, 0)
		var gs := Vector3(0.05, 0.9, 0.7) if not ridge_z else Vector3(0.7, 0.9, 0.05)
		k.box(M.dark_grey, gs, gp)
		for i in 5: k.box(M.steel_light, (Vector3(0.07, 0.04, 0.72) if not ridge_z else Vector3(0.72, 0.04, 0.07)), gp + Vector3(0, -0.36 + i * 0.18, 0))

## Выход: тамбур с дверью, крыльцо со ступенями и пандусом, козырёк, фонарь, табличка
func _exit(k: Kit, p: Vector3, dir: Vector3, label: String) -> void:
	var side := Vector3(-dir.z, 0, dir.x)
	var rot := Vector3(0, atan2(dir.x, dir.z), 0)
	var c := p - dir * 1.2
	_exit_door(p + Vector3(0, 0.01, 0), dir)                                                                                    # дверь выхода (открывается)
	k.box(M.steel, Vector3(3.6, 0.12, 1.8), c + dir * 2.0 + Vector3(0, -0.06, 0), rot)                                        # площадка крыльца
	for i in 3: k.box(M.steel, Vector3(1.6, 0.06, 0.3), c + dir * (2.95 + i * 0.3) + side * 0.6 + Vector3(0, -0.15 - i * 0.12, 0), rot)   # ступени
	k.box(M.steel, Vector3(1.0, 0.06, 2.6), c + dir * 2.4 - side * 2.4 + Vector3(0, -0.25, 0), rot + Vector3(0.12, 0, 0))     # пандус
	for sx in [-1.8, 1.8]: k.box(M.steel_light, Vector3(0.05, 1.0, 1.8), c + dir * 2.0 + side * sx + Vector3(0, 0.45, 0), rot)  # перила
	k.box(_mat(Color(0.16, 0.33, 0.62), 0.5), Vector3(3.8, 0.12, 2.2), c + dir * 1.9 + Vector3(0, MOD_H + 0.1, 0), rot)        # козырёк
	TownProps.ensure().put("s_walllamp", Transform3D(Basis(Vector3.UP, rot.y), c + dir * 1.22 + Vector3(0, 2.45, 0) - side * 0.95))      # светильник
	k.box(_mat(Color(0.1, 0.6, 0.25), 0.4), Vector3(0.8, 0.28, 0.04), c + dir * 1.24 + Vector3(0, 2.25, 0) + side * 1.0, rot) # табличка «Выход»
	_fascia(label.to_upper(), c + dir * 3.02 + Vector3(0, MOD_H + 0.30, 0), rot.y, 3.7, 0.30, 0.17)

## АБК: двухэтажное модульное здание (администрация, нарядная, медпункт), вывеска предприятия
func _admin(o: Vector3) -> void:
	if _glb("abk", o): return
	var k := Kit.new(); var y := _gy(o.x, o.z)
	var wall := _mat(Color(0.9, 0.9, 0.88), 0.6); var trim := _mat(Color(0.16, 0.33, 0.62), 0.5)
	k.box(M.grey, Vector3(32, 0.4, 14), Vector3(o.x, y + 0.2, o.z))
	k.box(wall, Vector3(30, 6.2, 12), Vector3(o.x, y + 3.5, o.z))
	k.box(trim, Vector3(30.2, 0.4, 12.2), Vector3(o.x, y + 3.4, o.z)); k.box(trim, Vector3(30.3, 0.35, 12.3), Vector3(o.x, y + 6.7, o.z))
	for fl in 2:
		for i in 10:
			k.box(M.glass, Vector3(1.6, 1.2, 0.06), Vector3(o.x - 13.0 + i * 2.9, y + 2.0 + fl * 3.1, o.z - 6.03))
	k.box(M.glass, Vector3(2.4, 2.4, 0.08), Vector3(o.x, y + 1.6, o.z - 6.05))                       # входная группа
	k.box(trim, Vector3(4.0, 0.25, 2.2), Vector3(o.x, y + 3.0, o.z - 7.1))                            # козырёк
	k.box(M.grey, Vector3(4.0, 0.3, 2.4), Vector3(o.x, y + 0.55, o.z - 7.3))                          # крыльцо
	k.box(_mat(Color(0.75, 0.1, 0.1)), Vector3(1.6, 1.6, 0.08), Vector3(o.x + 11.5, y + 4.8, o.z - 6.08))   # медпункт (крест на табло)
	k.build(self)
	_sign("АБК · Администрация · Нарядная · Медпункт", Vector3(o.x, y + 8.2, o.z - 6.5), 0.55)
	_sign("ТОО «Горно-рудные технологии» — Проект «Ёшлик-1»", Vector3(o.x, y + 5.4, o.z - 6.1), 0.42, Color.WHITE, false, PI)

## Диспетчерская: вышка с панорамным остеклением в сторону карьера
func _dispatch(o: Vector3) -> void:
	if _glb("dispatch", o): return
	var k := Kit.new(); var y := _gy(o.x, o.z)
	k.box(M.grey, Vector3(10, 0.4, 9), Vector3(o.x, y + 0.2, o.z))
	k.box(_mat(Color(0.9, 0.9, 0.88)), Vector3(8, 6, 7), Vector3(o.x, y + 3.2, o.z))
	k.box(M.glass, Vector3(8.6, 2.4, 7.6), Vector3(o.x, y + 7.4, o.z))
	k.box(M.dark_grey, Vector3(9.4, 0.4, 8.4), Vector3(o.x, y + 8.8, o.z))
	k.cyl(M.steel, 0.06, 0.06, 6.0, Vector3(o.x + 3.5, y + 12.0, o.z + 3.0))                         # антенна радиосвязи
	k.build(self)
	_sign("ДИСПЕТЧЕРСКАЯ", Vector3(o.x, y + 10.5, o.z - 4.5), 0.6)

func _canteen(o: Vector3) -> void:
	if _glb("canteen", o): return
	var k := Kit.new(); var y := _gy(o.x, o.z)
	k.box(M.grey, Vector3(22, 0.4, 14), Vector3(o.x, y + 0.2, o.z))
	k.box(_mat(Color(0.93, 0.92, 0.86)), Vector3(20, 3.6, 12), Vector3(o.x, y + 2.2, o.z))
	k.box(_mat(Color(0.72, 0.18, 0.12)), Vector3(20.4, 0.4, 12.4), Vector3(o.x, y + 4.1, o.z))
	for i in 6: k.box(M.glass, Vector3(2.0, 1.4, 0.06), Vector3(o.x - 7.5 + i * 3.0, y + 2.3, o.z - 6.03))
	k.box(M.glass, Vector3(2.2, 2.3, 0.08), Vector3(o.x + 8.0, y + 1.55, o.z - 6.05))
	k.cyl(M.steel, 0.25, 0.25, 2.0, Vector3(o.x - 7.0, y + 5.0, o.z + 3.0))                           # вытяжка кухни
	k.build(self)
	_sign("СТОЛОВАЯ", Vector3(o.x, y + 5.6, o.z - 6.5), 0.6)

func _bus_stop(_o: Vector3) -> void: pass      # павильон — SiteProps (модель shelter)

## Вывеска на фасаде: композитный щит с отбортовкой на кронштейнах, буквы с двух метров до сотни
func _fascia(text: String, p: Vector3, rot_y: float, w: float, h: float, th: float, col := Color(0.018, 0.085, 0.27)) -> void:
	var b := Basis(Vector3.UP, rot_y); var kk := Kit.new(); var m := TownProps.mat("sign_blue"); kk.box(m, Vector3(w, h, 0.05), p + b * Vector3(0, 0, 0.05), Vector3(0, rot_y, 0))
	for sy: float in [-1.0, 1.0]: kk.box(M.steel_light, Vector3(w + 0.04, 0.025, 0.07), p + b * Vector3(0, sy * h * 0.5, 0.05), Vector3(0, rot_y, 0))
	for sx: float in [-0.35, 0.35]: kk.box(M.steel_light, Vector3(0.05, h * 0.9, 0.05), p + b * Vector3(sx * w, 0, 0.0), Vector3(0, rot_y, 0))
	kk.build(self); var l := Label3D.new(); l.text = text; l.font_size = 96; l.pixel_size = th / 96.0; l.outline_size = 0; l.modulate = Color(0.94, 0.94, 0.93); l.double_sided = false; l.visibility_range_end = 140.0; l.position = p + b * Vector3(0, 0, 0.078); l.rotation.y = rot_y; add_child(l)

## Наружный блок кондиционера на кронштейнах с трассой в стену; sx — сторона фасада по x
static var AC: Array = []      # места блоков — для кабелей (SiteCablesPlan)
func _ac(p: Vector3, sx: float) -> void:
	AC.append(Transform3D(Basis(Vector3.UP, sx * PI / 2), p))
	var b := Basis(Vector3.UP, sx * PI / 2); for id: String in ["s_ac_l0", "ac_bracket"]: TownProps.ensure().put(id, Transform3D(b, p + Vector3(sx * 0.24, 0, 0)))

func _gate(o: Vector3) -> void:
	var k := Kit.new(); var y := _gy(o.x, o.z)
	k.box(_mat(Color(0.9, 0.9, 0.88)), Vector3(4, 3, 3), Vector3(o.x, y + 1.5, o.z + 9.0))
	k.box(M.glass, Vector3(4.05, 1.0, 3.05), Vector3(o.x, y + 2.0, o.z + 9.0))
	k.box(M.red, Vector3(0.15, 0.15, 9.0), Vector3(o.x - 1.5, y + 1.1, o.z + 3.0))                    # шлагбаум
	k.box(M.white, Vector3(0.16, 0.16, 1.0), Vector3(o.x - 1.5, y + 1.1, o.z + 5.0))
	k.build(self)
	_sign("КПП", Vector3(o.x, y + 4.2, o.z + 9.0), 0.6)

## АЗС карьерной техники: навес, две колонки, горизонтальные резервуары в обваловании
func _fuel_bay(o: Vector3) -> void:
	var k := Kit.new(); var y := _gy(o.x, o.z)
	k.box(M.grey, Vector3(44, 0.3, 30), Vector3(o.x, y + 0.15, o.z))
	for x in [o.x - 16.0, o.x + 16.0]:
		for z in [o.z - 10.5, o.z + 10.5]: k.box(M.steel_light, Vector3(0.45, 9.5, 0.45), Vector3(x, y + 4.75, z))
	k.box(M.red, Vector3(34, 0.6, 22), Vector3(o.x, y + 9.8, o.z))
	k.box(M.grey, Vector3(10, 0.35, 1.8), Vector3(o.x, y + 0.3, o.z))                               # островок колонок между полосами
	for dz in [-0.5, 0.5]:
		k.box(M.white, Vector3(1.0, 2.2, 0.8), Vector3(o.x, y + 1.4, o.z + dz)); k.box(M.red, Vector3(1.05, 0.5, 0.85), Vector3(o.x, y + 2.2, o.z + dz))
	for i in 2: k.cyl(M.white, 1.6, 1.6, 12.0, Vector3(o.x - 7.0 + i * 14.0, y + 2.0, o.z + 19.0), Vector3(0, 0, PI / 2))
	k.box(M.grey, Vector3(34, 1.0, 0.6), Vector3(o.x, y + 0.5, o.z + 15.5)); k.box(M.grey, Vector3(34, 1.0, 0.6), Vector3(o.x, y + 0.5, o.z + 22.5))
	k.build(self)
	_sign("АЗС карьерной техники · Курение запрещено", Vector3(o.x, y + 11.5, o.z), 0.55, Color(1, 0.4, 0.3))

func _wash_bay(o: Vector3) -> void:
	var k := Kit.new(); var y := _gy(o.x, o.z)
	k.box(M.grey, Vector3(16, 0.3, 14), Vector3(o.x, y + 0.15, o.z))
	for sx in [-1.0, 1.0]: k.box(M.grey, Vector3(0.5, 3.0, 14), Vector3(o.x + sx * 7.8, y + 1.5, o.z))
	k.box(M.blue, Vector3(16.4, 0.3, 14.4), Vector3(o.x, y + 8.5, o.z))
	for sx in [-1.0, 1.0]:
		for sz in [-1.0, 1.0]: k.box(M.steel, Vector3(0.35, 8.4, 0.35), Vector3(o.x + sx * 7.8, y + 4.2, o.z + sz * 6.8))
	k.build(self)
	_sign("Мойка техники", Vector3(o.x, y + 9.6, o.z - 7.5), 0.5)

func _tyre_bay(o: Vector3) -> void:
	var k := Kit.new(); var y := _gy(o.x, o.z)
	k.box(M.grey, Vector3(14, 0.3, 12), Vector3(o.x, y + 0.15, o.z))
	for i in 4:
		k.cyl(M.rubber, 1.3, 1.3, 0.9, Vector3(o.x - 4.5 + i * 3.0, y + 1.6, o.z + 5.0), Vector3(PI / 2, 0, 0), 20)
	k.build(self)
	_sign("Шиномонтаж", Vector3(o.x, y + 4.0, o.z - 6.5), 0.5)
