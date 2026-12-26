extends "res://scripts/dev/zz_car.gd"
## Стенд оболочек РМУ и склада: кадры из строки видов
func _ready() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	var we: WorldEnvironment = WorldEnvironment.new()
	var e: Environment = Environment.new()
	var sk: Sky = Sky.new()
	var pm: ProceduralSkyMaterial = ProceduralSkyMaterial.new()
	pm.sky_top_color = Color(0.10, 0.22, 0.50)
	pm.sky_horizon_color = Color(0.55, 0.68, 0.82)
	sk.sky_material = pm
	e.background_mode = Environment.BG_SKY
	e.sky = sk
	e.tonemap_mode = Environment.TONE_MAPPER_AGX
	e.tonemap_exposure = 1.0
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	we.environment = e
	add_child(we)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.light_energy = 1.6
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 90.0
	add_child(sun)
	sun.rotation_degrees = Vector3(-38, float(a[2]) if a.size() > 2 else 35.0, 0)
	_box(Vector3(600, 0.1, 600), Vector3(0, -0.05, 0), Color(0.38, 0.37, 0.35))
	for q: Array in [["rmu_shop", Vector3(140, 0, 98)], ["rmu_off", Vector3(140, 0, 98)], ["store_in", Vector3(178, 0, 100)]]:
		var mi: MeshInstance3D = GlbModel.load_merged("res://assets/models/buildings/%s.glb" % q[0])
		mi.position = q[1]
		add_child(mi)
		TexLib.apply(mi)
	ShedShell.rmu(self, Vector3(140, 0, 98))
	ShedShell.store(self, Vector3(178, 0, 100))
	var cam: Camera3D = Camera3D.new()
	add_child(cam)
	get_viewport().msaa_3d = Viewport.MSAA_4X
	var i: int = 0
	for s: String in a[1].split(";"):
		var n: PackedFloat64Array = s.split_floats(",")
		cam.fov = n[6] if n.size() > 6 else 45.0
		cam.look_at_from_position(Vector3(n[0], n[1], n[2]), Vector3(n[3], n[4], n[5]))
		for j: int in 4:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s_%d.png" % [a[0], i])
		i += 1
	print("СТЕНД — всё")
	get_tree().quit()
