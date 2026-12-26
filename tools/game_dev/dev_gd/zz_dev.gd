extends Node3D
## Стенд мелочей: башмаки, перекати-поле, ветроуказатель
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
	add_child(we)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.light_energy = 1.6
	sun.shadow_enabled = true
	add_child(sun)
	sun.rotation_degrees = Vector3(-40, 50, 0)
	_box(Vector3(600, 0.1, 600), Vector3(0, -0.05, 0), Color(0.42, 0.36, 0.28))
	var cam: Camera3D = Camera3D.new()
	cam.fov = 40.0
	add_child(cam)
	var tb: Node3D = Node3D.new()
	add_child(tb)
	tb.position = Vector3(-118.0, 0, -88.0)
	TyreBeds.place(tb)
	var tw: Tumbleweed = Tumbleweed.new()
	tw.rng.seed = 5150
	var tm: ShaderMaterial = ShaderMaterial.new()
	tm.shader = load("res://shaders/vcol.gdshader")
	tm.set_shader_parameter("rough", 0.92)
	tm.set_shader_parameter("spec", 0.15)
	tm.set_shader_parameter("through", Vector3(0.06, 0.045, 0.025))
	for i: int in 3:
		var mi: MeshInstance3D = MeshInstance3D.new()
		mi.mesh = tw._ball()
		print("ШАР граней ", mi.mesh.surface_get_array_len(0) / 3)
		mi.material_override = tm
		mi.transform = Transform3D(Basis.from_euler(Vector3(i * 1.3, i, 0.6 * i)).scaled(Vector3.ONE * (0.28 + 0.06 * i)), Vector3(4.6 + i * 0.85, 0.27 + 0.06 * i, 1.2 + 0.3 * i))
		add_child(mi)
	get_viewport().msaa_3d = Viewport.MSAA_4X
	var L: Array = [[Vector3(3.4, 1.7, 3.4), Vector3(1.5, 0.35, 0.6)], [Vector3(1.7, 1.25, 2.4), Vector3(2.2, 0.25, 0.9)], [Vector3(5.6, 1.0, 3.3), Vector3(5.4, 0.3, 1.4)]]
	for i: int in L.size():
		cam.look_at_from_position(L[i][0], L[i][1])
		for k: int in 4:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s_%d.png" % [a[0], i])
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
