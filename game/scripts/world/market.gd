class_name Market
extends Node3D
## Супермаркет «Шаңырақ маркет» 20 × 14 м: фасад (tools/interiors/bld_market.py), зал и подсобка с рассчитанным
## светом (assets/rooms/market.scn), раздвижной вход, двери, столкновения, ночная вывеска и свет у витрины.

const DIR: String = "res://assets/models/buildings/"
const FLOOR: float = 0.36                                   # пол зала над землёй
const ENTRY: Vector3 = Vector3(5.4, FLOOR, -7.067)          # середина раздвижного входа
const ATM: Vector3 = Vector3(9.8, FLOOR, -5.4)              # место банкоматов: восточная стена, лицом в −X, розетки z −6,0 / −5,4 / −4,8
const GLOW: Dictionary = {"mk_letter": [0.35, 3.0], "mk_letter_amber": [0.45, 3.4], "mk_downlight": [0.0, 6.0]}      # свечение днём и ночью

var shell: MeshInstance3D
var room: RoomSet
var entry: SlideDoor
var doors: Array[AutoDoor] = []
var _night: Node3D
var _glow: Dictionary = {}

static func build(parent: Node3D, origin: Vector3) -> Node3D:
	var m: Market = Market.new()
	m.name = "Market"
	var y: float = 0.0
	if G.world != null and G.world.get("terrain") != null:
		y = G.world.terrain.height_at(origin.x, origin.z)
	m.position = origin + Vector3(0.0, y, 0.0)
	parent.add_child(m)
	m._facade()
	m._doors()
	if RoomSet.has("market"):
		m.room = RoomSet.make("market", m, Vector3.ZERO)
		m._goods()
	m._lights()
	return m

func _facade() -> void:
	shell = GlbModel.load_merged(DIR + "market.glb")
	add_child(shell)
	TexLib.apply(shell)
	for i: int in shell.mesh.get_surface_count():
		var sm: BaseMaterial3D = shell.mesh.surface_get_material(i) as BaseMaterial3D
		var key: String = str(sm.resource_name).get_slice(".", 0) if sm != null else ""
		if GLOW.has(key):
			var e: BaseMaterial3D = sm.duplicate()
			e.emission_enabled = true
			e.emission_energy_multiplier = GLOW[key][0]
			shell.set_surface_override_material(i, e)
			_glow[key] = e
	var sb: StaticBody3D = StaticBody3D.new()
	var cs: CollisionShape3D = CollisionShape3D.new()
	cs.shape = shell.mesh.create_trimesh_shape()
	sb.add_child(cs)
	add_child(sb)

func _doors() -> void:
	var sc: Node = (load(DIR + "market_doors.glb") as PackedScene).instantiate()
	entry = SlideDoor.new()
	entry.name = "entry"
	entry.position = ENTRY
	entry.reach = 2.6
	add_child(entry)
	doors.append(entry)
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
		mi.transform = Transform3D.IDENTITY
		for i: int in mi.mesh.get_surface_count():
			var sm: Material = mi.mesh.surface_get_material(i)
			var key: String = str(sm.resource_name).get_slice(".", 0) if sm != null else ""
			mi.set_surface_override_material(i, TexLib.glass(key.substr(4)) if key.begins_with("bld_glass") else GlbModel._material(sm))
		var id: int = int(str(mi.name).get_slice("_", 1))
		if id < 2:
			entry.add_leaf(mi, xf.origin - ENTRY, -1.0 if xf.origin.x < ENTRY.x else 1.0)
			continue
		var d: AutoDoor = AutoDoor.new()
		d.transform = xf
		add_child(d)
		d.add_child(mi)
		d.setup(mi)
		if id < 4:                          # разгрузка — только наружу, на рампу
			var out: float = 1.0 if (Vector3.UP.cross(d._free_dir)).z > 0.0 else -1.0
			d.lim = Vector2(AutoDoor.OPEN, 0.0) if out > 0.0 else Vector2(0.0, AutoDoor.OPEN)
		doors.append(d)
	sc.queue_free()

## Товар на полках виден через витраж с аллеи, поэтому дальность показа мелочи больше обычной
func _goods() -> void:
	for n: Node in room.find_children("*", "MeshInstance3D", true, false):
		var mi: MeshInstance3D = n as MeshInstance3D
		if str(mi.name).contains("мелочь"):
			mi.visibility_range_end = 46.0
		elif str(mi.name).contains("стекло"):
			mi.visibility_range_end = 60.0

func _lights() -> void:
	_night = Node3D.new()
	_night.name = "night"
	_night.visible = false
	add_child(_night)
	_night.add_to_group("night_lights")
	var mask: int = 0xFFFFF & ~(RoomSet.LAYER | RoomSet.SMALL)      # зал уже освещён расчётом
	for x: float in [-7.4, -2.6, 2.2, 7.0]:
		var s: SpotLight3D = SpotLight3D.new()
		s.position = Vector3(x, 3.18, -7.62)
		s.rotation = Vector3(-PI / 2.0 + 0.28, 0.0, 0.0)
		s.spot_angle = 66.0
		s.spot_range = 7.5
		s.light_color = Color(1.0, 0.90, 0.76)
		s.light_energy = 2.4
		s.light_cull_mask = mask
		s.distance_fade_enabled = true
		s.distance_fade_begin = 70.0
		s.distance_fade_length = 20.0
		_night.add_child(s)
	var o: OmniLight3D = OmniLight3D.new()          # дежурный светильник над разгрузкой
	o.position = Vector3(6.0, 2.70, 7.42)
	o.omni_range = 6.5
	o.light_color = Color(1.0, 0.93, 0.82)
	o.light_energy = 1.3
	o.light_cull_mask = mask
	o.distance_fade_enabled = true
	o.distance_fade_begin = 50.0
	o.distance_fade_length = 15.0
	_night.add_child(o)
	_night.visibility_changed.connect(_switch)

func _switch() -> void:
	for k: String in _glow:
		(_glow[k] as BaseMaterial3D).emission_energy_multiplier = GLOW[k][1 if _night.visible else 0]
