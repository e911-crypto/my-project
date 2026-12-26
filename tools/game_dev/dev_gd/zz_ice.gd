extends Node3D
## Стенд сосулек: стена, жёлоб, свес с небом позади. Аргументы: файл, вид 0…2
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
	_box(Vector3(6, 3, 0.2), Vector3(0, 1.3, -0.45), Color(0.62, 0.62, 0.60))
	_box(Vector3(0.05, 3, 0.02), Vector3(0.4, 1.3, -0.34), Color(0.12, 0.12, 0.12))
	_box(Vector3(6.4, 0.04, 0.9), Vector3(0, 3.02, -0.15), Color(0.08, 0.22, 0.50))
	_box(Vector3(6.4, 0.14, 0.03), Vector3(0, 2.95, 0.31), Color(0.08, 0.22, 0.50))
	_box(Vector3(80, 0.1, 80), Vector3(0, -0.05, 0), Color(0.82, 0.84, 0.88))
	for i: int in 9:
		_box(Vector3(0.3, 3.0 + i % 3, 0.3), Vector3(-26 + i * 6.5, 1.5, -18 - (i * 7) % 11), Color(0.10, 0.09, 0.07))
	var ic: Icicles = Icicles.new()
	ic._t = -1.0e9
	ic.set_process(false)
	var P: PackedFloat32Array = PackedFloat32Array()
	var r: RandomNumberGenerator = RandomNumberGenerator.new()
	r.seed = 5
	var x: float = -3.1
	while x < 3.1:
		P.append_array([x, 2.88, 0.31, 2.8, r.randf_range(0.1, 1.0)])
		x += r.randf_range(0.02, 0.09)
	add_child(ic)
	var R: Array = ic.build(self, P, 77, 60, 1.9, 1.0)
	for m: ShaderMaterial in [ic._mat, ic._ridge_mat]:
		m.set_shader_parameter("grow", 46.0)
		m.set_shader_parameter("thaw", 0.0)
		m.set_shader_parameter("wet", 0.55)
	ic._t = -1.0e9
	print("сосулек ", R[2].size(), ", граней наледи ", (R[4] as MeshInstance3D).mesh.get_faces().size() / 3)
	var cam: Camera3D = Camera3D.new()
	cam.fov = 40.0
	add_child(cam)
	get_viewport().msaa_3d = Viewport.MSAA_4X
	var L: Array = [[Vector3(-0.3, 2.45, 1.9), Vector3(-0.1, 2.68, 0.0), Vector3(-38, 40, 0)], [Vector3(-1.1, 2.3, 1.1), Vector3(0.9, 2.75, 0.31), Vector3(-30, 150, 0)], [Vector3(0.15, 2.62, 0.95), Vector3(0.1, 2.70, 0.31), Vector3(-32, -50, 0)]]
	for i: int in L.size():
		cam.look_at_from_position(L[i][0], L[i][1])
		sun.rotation_degrees = L[i][2]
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
