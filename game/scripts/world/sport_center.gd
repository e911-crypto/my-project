class_name SportCenter
extends Node3D
## Центр отдыха и спорта «Самал» 60 × 30 м: фасад и двери (tools/interiors/bld_sport.py), помещения с рассчитанным светом
## (assets/rooms/sport_*.scn, начало координат общее), вода бассейна, столкновения, ночная вывеска и подсветка.
## Оси: x — вдоль фасада, z — вглубь, вход со стороны −z; y = 0 — верх мощения, чистый пол — FLOOR.

const DIR: String = "res://assets/models/buildings/"
const FLOOR: float = 0.36
const PARTS: Array[String] = ["sport_pool", "sport_hall", "sport_gym", "sport_rec", "sport_ch", "sport_corr"]
const BASIN: Rect2 = Rect2(-27.0, -11.5, 16.0, 7.0)        # чаша бассейна в плане
const WATER: float = FLOOR - 0.025                          # уровень воды: перелив через бортик
const DEEP: float = 1.85
const GLOW: Dictionary = {"bld_sp_sign": [0.0, 1.5], "bld_sp_warm": [0.0, 5.0]}      # свечение днём и ночью

var shell: MeshInstance3D
var water: MeshInstance3D
var rooms: Array[RoomSet] = []
var doors: Array[AutoDoor] = []
var _night: Node3D
var _glow: Dictionary = {}

static func build(parent: Node3D, origin: Vector3) -> Node3D:
	var s: SportCenter = SportCenter.new()
	s.name = "SportCenter"
	var y: float = 0.0
	if G.world != null and G.world.get("terrain") != null:
		y = G.world.terrain.height_at(origin.x, origin.z) + TownGround.H
		s._pit(G.world.terrain, origin, y)
	s.position = origin + Vector3(0.0, y, 0.0)
	parent.add_child(s)
	s._facade()
	s._doors()
	for p: String in PARTS:
		if RoomSet.has(p):
			s.rooms.append(RoomSet.make(p, s, Vector3.ZERO))
	if RoomSet.has("sport_pool"):
		s._water()
	s._lights()
	return s

## Выемка под чашу бассейна: рельеф под зданием опускается ниже дна, снаружи её не видно — сверху пол и отмостка
func _pit(t: Node, o: Vector3, y: float) -> void:
	var c: Vector2 = BASIN.get_center() + Vector2(o.x, o.z)
	var x0: float = floorf((c.x - 8.6) / 4.0) * 4.0
	var x1: float = ceilf((c.x + 8.6) / 4.0) * 4.0
	var z0: float = floorf((c.y - 4.1) / 4.0) * 4.0
	var z1: float = ceilf((c.y + 4.1) / 4.0) * 4.0
	t.stamp_rect((x0 + x1) * 0.5, (z0 + z1) * 0.5, x1 - x0, z1 - z0, y + FLOOR - DEEP - 0.8, 0.01, 0)
	t._mark_dirty(x0 - 4.0, z0 - 4.0, x1 + 4.0, z1 + 4.0)

func _facade() -> void:
	shell = GlbModel.load_merged(DIR + "sport.glb")
	add_child(shell)
	TexLib.apply(shell)
	for i: int in shell.mesh.get_surface_count():
		var m: Material = _skin(shell.mesh.surface_get_material(i) as BaseMaterial3D)
		if m != null:
			shell.set_surface_override_material(i, m)
	var sb: StaticBody3D = StaticBody3D.new()
	var cs: CollisionShape3D = CollisionShape3D.new()
	cs.shape = shell.mesh.create_trimesh_shape()
	sb.add_child(cs)
	add_child(sb)

## Плиты фасада — гладкая краска с пылью и снегом (shaders/facade.gdshader), вывеска и светильники — со свечением
func _skin(sm: BaseMaterial3D) -> Material:
	if sm == null:
		return null
	var key: String = str(sm.resource_name).get_slice(".", 0)
	if key.begins_with("bld_sp_light") or key.begins_with("bld_sp_dark") or key == "bld_sp_sea" or key == "bld_sp_membrane" or key == "bld_sp_door" or key == "bld_alu_dark":
		return TexLib.facade(sm.albedo_color, 2)
	if GLOW.has(key):
		if not _glow.has(key):
			var e: BaseMaterial3D = sm.duplicate()
			e.emission_enabled = true
			e.emission = Color(1.0, 0.95, 0.86) if key == "bld_sp_sign" else Color(1.0, 0.84, 0.62)
			e.emission_energy_multiplier = GLOW[key][0]
			_glow[key] = e
		return _glow[key]
	return null

func _doors() -> void:
	var path: String = DIR + "sport_doors.glb"
	if not ResourceLoader.exists(path):
		return
	var sc: Node = (load(path) as PackedScene).instantiate()
	for n: Node in sc.find_children("*", "MeshInstance3D", true, false):
		var mi: MeshInstance3D = n as MeshInstance3D
		var xf: Transform3D = mi.transform
		var p: Node = mi.get_parent()
		while p != null and p != sc:
			if p is Node3D:
				xf = (p as Node3D).transform * xf
			p = p.get_parent()
		mi.get_parent().remove_child(mi)
		mi.owner = null
		for i: int in mi.mesh.get_surface_count():
			var sm: Material = mi.mesh.surface_get_material(i)
			var key: String = str(sm.resource_name).get_slice(".", 0) if sm != null else ""
			var m: Material = null
			if key.begins_with("bld_glass"):
				m = TexLib.glass(key.substr(4))
			elif key.begins_with("int_"):
				m = TexLib.mat(key.substr(4))
			mi.set_surface_override_material(i, m if m != null else GlbModel._material(sm))
		mi.transform = Transform3D.IDENTITY
		var d: AutoDoor = AutoDoor.new()
		d.transform = xf
		add_child(d)
		d.add_child(mi)
		d.setup(mi)
		var q: Vector3 = xf.origin
		if q.z < -12.0 and absf(q.x + 1.0) < 1.2:
			d.reach = 2.6                                           # вход и тамбур: открываются заранее
		elif q.x > 10.0 and absf(q.z - 0.7) < 0.3:
			d.locked = true                                         # технические помещения: за дверью ничего нет
		doors.append(d)
	sc.queue_free()

func _water() -> void:
	var pm: PlaneMesh = PlaneMesh.new()
	pm.size = BASIN.size + Vector2(0.144, 0.144)
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = load("res://shaders/swim_water.gdshader")
	m.render_priority = 1
	water = MeshInstance3D.new()
	water.name = "water"
	water.mesh = pm
	water.material_override = m
	var c: Vector2 = BASIN.get_center()
	water.position = Vector3(c.x, WATER, c.y)
	water.layers = RoomSet.LAYER                                    # отражения — снимок помещения
	water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	water.set_meta("rt", false)
	water.visibility_range_end = 120.0
	add_child(water)

func _spot(p: Vector3, ang: float, rng: float, e: float, tilt: float = 0.0) -> void:
	var s: SpotLight3D = SpotLight3D.new()
	s.position = p
	s.rotation = Vector3(-PI / 2.0 + tilt, 0.0, 0.0)
	s.spot_angle = ang
	s.spot_range = rng
	s.light_color = Color(1.0, 0.87, 0.70)
	s.light_energy = e
	s.light_cull_mask = 0xFFFFF & ~(RoomSet.LAYER | RoomSet.SMALL)      # помещения уже освещены расчётом
	s.distance_fade_enabled = true
	s.distance_fade_begin = 80.0
	s.distance_fade_length = 20.0
	_night.add_child(s)

func _lights() -> void:
	_night = Node3D.new()
	_night.name = "night"
	_night.visible = false
	add_child(_night)
	_night.add_to_group("night_lights")
	for x: float in [-3.9, -1.0, 1.9]:                              # под козырьком
		_spot(Vector3(x, 3.50, -16.55), 62.0, 7.0, 3.2)
	for i: int in 4:                                                # настенные светильники у окон зала
		_spot(Vector3(11.15 + 4.5 * i, 2.08, -15.10), 55.0, 4.0, 1.6)
	_spot(Vector3(-30.55, 2.68, -1.1), 65.0, 4.5, 1.6)
	_spot(Vector3(30.55, 2.68, -0.6), 65.0, 4.5, 1.6)
	_spot(Vector3(-6.8, 2.68, 15.55), 65.0, 4.5, 1.6)
	_night.visibility_changed.connect(_switch)

func _switch() -> void:
	for k: String in _glow:
		(_glow[k] as BaseMaterial3D).emission_energy_multiplier = GLOW[k][1 if _night.visible else 0]
