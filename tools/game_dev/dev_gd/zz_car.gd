extends Node3D
## Стенд машин: каждая машина с четырёх сторон. Доводы: папка/имя вид-машины…
func _ready() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	var we: WorldEnvironment = WorldEnvironment.new()
	var e: Environment = Environment.new()
	var sk: Sky = Sky.new()
	var pm: ProceduralSkyMaterial = ProceduralSkyMaterial.new()
	pm.sky_top_color = Color(0.10, 0.22, 0.50)
	pm.sky_horizon_color = Color(0.55, 0.68, 0.82)
	pm.ground_bottom_color = Color(0.75, 0.77, 0.80)
	pm.ground_horizon_color = Color(0.72, 0.76, 0.82)
	sk.sky_material = pm
	e.background_mode = Environment.BG_SKY
	e.sky = sk
	e.tonemap_mode = Environment.TONE_MAPPER_AGX
	e.tonemap_exposure = 1.1
	e.glow_enabled = true
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	we.environment = e
	get_viewport().mesh_lod_threshold = 0.0 if OS.get_environment("LOD0") == "1" else get_viewport().mesh_lod_threshold
	add_child(we)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.light_energy = 1.6
	sun.shadow_enabled = true
	add_child(sun)
	sun.rotation_degrees = Vector3(-40, 50, 0)
	_box(Vector3(600, 0.1, 600), Vector3(0, -0.05, 0), Color(0.38, 0.37, 0.35))
	var cam: Camera3D = Camera3D.new()
	cam.fov = 40.0
	add_child(cam)
	get_viewport().msaa_3d = Viewport.MSAA_4X
	var V: Dictionary = {}
	for kd: String in a[1].split(","):
		var v: Node3D = AuxVehicle.create({"number": "П-1", "model": kd, "kind": kd})
		add_child(v)
		if OS.get_environment("DIRT") == "1":
			Effects.apply_dirt(v, kd)
		v.set_process(false)
		v.visible = false
		var w: Wipers = Wipers.fit(v, kd)
		if w != null:
			w.set_process(false)
			if a.size() > 3:      # ход щёток и дождь
				w.on = true
				w.tc = 1.33
				w.tp = 1.33
				w.t = float(a[3]) * 1.33 * 0.5
				w.pose(0.5 - 0.5 * cos(PI * float(a[3])))
				RenderingServer.global_shader_parameter_set("ground_rain", 1.0)
				RenderingServer.global_shader_parameter_set("rain_mm", 6.0)
				RenderingServer.global_shader_parameter_set("ground_wet", 0.9)
			else:
				w.pose(0.0)
		V[kd] = v
	var big: float = 1.0
	for kd: String in V:
		V[kd].visible = true
		big = 1.45 if kd in ["paz", "kamaz_bus", "ural_prm"] else 1.0
		var L: Array = [[Vector3(4.6, 1.9, 6.2), Vector3(0, 0.75, 0.2)], [Vector3(-4.6, 2.3, -6.2), Vector3(0, 0.75, -0.2)], [Vector3(6.9, 1.2, 0.0), Vector3(0, 0.85, 0)], [Vector3(1.9, 1.55, 3.6), Vector3(0.35, 0.85, 1.8)]]
		if a.size() > 2:
			L = []
			for q: String in a[2].split(";"):
				var n: PackedFloat64Array = q.split_floats(",")
				L.append([Vector3(n[0], n[1], n[2]), Vector3(n[3], n[4], n[5])])
			big = 1.0
		for i: int in L.size():
			cam.look_at_from_position((L[i][0] as Vector3) * big, (L[i][1] as Vector3) * big)
			for k: int in 4:
				await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s_%s_%d.png" % [a[0], kd, i])
		V[kd].visible = false
	print("СТЕНД — всё")
	get_tree().quit()

func _box(s: Vector3, p: Vector3, c: Color) -> void:
	var m: MeshInstance3D = MeshInstance3D.new()
	var b: BoxMesh = BoxMesh.new()
	b.size = s
	m.mesh = b
	m.position = p
	var t: StandardMaterial3D = StandardMaterial3D.new()
	t.albedo_color = c
	t.roughness = 0.7
	m.material_override = t
	add_child(m)
