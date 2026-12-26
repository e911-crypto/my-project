extends Node3D
## Пробный показ автоматов и банкоматов в простой комнате: -- <папка> <вид> [вид…]

func _ready() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	var env: Environment = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.55, 0.60, 0.66)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(1.0, 0.97, 0.92)
	env.ambient_light_energy = 0.42
	env.reflected_light_source = Environment.REFLECTION_SOURCE_BG
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.3
	env.tonemap_white = 16.0
	env.ssao_enabled = true
	env.ssao_radius = 0.6
	env.ssao_intensity = 2.0
	env.glow_enabled = true
	env.glow_intensity = 0.35
	env.glow_bloom = 0.02
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = env
	add_child(we)
	for x: float in [-1.6, 1.6]:
		var o: OmniLight3D = OmniLight3D.new()
		o.position = Vector3(x, 2.7, 2.0)
		o.omni_range = 7.0
		o.light_energy = 0.9
		o.light_color = Color(1.0, 0.95, 0.87)
		o.light_size = 0.3
		add_child(o)
	_wall(Vector2(9, 7), Vector3(0, 0, 3.1), 0.0, Color(0.42, 0.42, 0.41), 0.35)
	_wall(Vector2(9, 3), Vector3(0, 1.5, -0.40), PI * 0.5, Color(0.70, 0.67, 0.62), 0.85)
	var back: MeshInstance3D = _wall(Vector2(9, 3), Vector3(0, 1.5, 6.4), -PI * 0.5, Color(0.70, 0.67, 0.62), 0.85)
	back.rotation.y = 0.0
	var rp: ReflectionProbe = ReflectionProbe.new()
	rp.size = Vector3(9, 3.2, 7)
	rp.position = Vector3(0, 1.5, 3.0)
	rp.box_projection = true
	rp.ambient_mode = ReflectionProbe.AMBIENT_DISABLED
	add_child(rp)
	var cam: Camera3D = Camera3D.new()
	cam.near = 0.03
	add_child(cam)
	cam.current = true
	var kind: String = ""
	for i: int in range(1, a.size()):
		var v: PackedStringArray = a[i].split(":")
		if v[0] != kind:
			for c: Node in get_children():
				if c.has_meta("shop"):
					c.queue_free()
			kind = v[0]
			_put(kind)
		var p: PackedFloat64Array = v[2].split_floats(",")
		var t: PackedFloat64Array = v[3].split_floats(",")
		cam.look_at_from_position(Vector3(p[0], p[1], p[2]), Vector3(t[0], t[1], t[2]))
		cam.fov = float(v[4])
		for k: int in 9:
			await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/%s.png" % [a[0], v[1]])
		print("КАДР-ПРОБА ", v[1], " граней ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	get_tree().quit()

func _put(kind: String) -> void:
	var list: Array[Node3D] = []
	if kind == "vend":
		list = [VendingMachine.make("snack"), VendingMachine.make("drink")]
	else:
		var atm: Script = load("res://scripts/world/atm.gd")
		for b: String in ["halyk", "bereke", "kaspi"]:
			list.append(atm.call("make", b))
	for i: int in list.size():
		list[i].position.x = (0.5 - i) * 1.05 if kind == "vend" else (i - 1) * 0.63
		if kind == "vend" and i == 1:
			list[i].position.x = -0.52
		list[i].set_meta("shop", true)
		add_child(list[i])

func _wall(size: Vector2, at: Vector3, tilt: float, c: Color, r: float) -> MeshInstance3D:
	var mi: MeshInstance3D = MeshInstance3D.new()
	var pm: PlaneMesh = PlaneMesh.new()
	pm.size = size
	mi.mesh = pm
	mi.position = at
	mi.rotation.x = tilt
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = r
	mi.material_override = m
	add_child(mi)
	return mi
