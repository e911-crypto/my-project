extends Node3D
## Пробный показ спецобуви: одна сцена, один PNG (аргумент: путь, затем вид 0/1).

var _n: int = 0

func _ready() -> void:
	var view: int = int(OS.get_cmdline_user_args()[1]) if OS.get_cmdline_user_args().size() > 1 else 0
	var env: Environment = Environment.new()
	var sm: ProceduralSkyMaterial = ProceduralSkyMaterial.new()
	sm.sky_top_color = Color(0.86, 0.88, 0.92)
	sm.sky_horizon_color = Color(0.60, 0.61, 0.62)
	sm.ground_horizon_color = Color(0.42, 0.40, 0.38)
	sm.ground_bottom_color = Color(0.20, 0.18, 0.16)
	sm.sun_angle_max = 0.0
	var sky: Sky = Sky.new()
	sky.sky_material = sm
	env.sky = sky
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 1.0
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.ssao_enabled = true
	env.ssao_radius = 0.09
	env.ssao_intensity = 3.6
	env.ssao_light_affect = 0.35
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-52.0, -46.0, 0.0)
	sun.light_energy = 1.25
	sun.light_color = Color(1.0, 0.95, 0.88)
	sun.shadow_enabled = true
	sun.light_angular_distance = 2.5
	sun.directional_shadow_max_distance = 3.0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.shadow_bias = 0.004
	sun.shadow_normal_bias = 0.25
	sun.shadow_blur = 1.6
	add_child(sun)
	var fill: OmniLight3D = OmniLight3D.new()
	fill.position = Vector3(0.7, 0.45, 0.35)
	fill.omni_range = 2.5
	fill.light_energy = 0.28
	fill.light_color = Color(0.85, 0.9, 1.0)
	add_child(fill)
	add_child(_floor())
	if view == 0:
		_put("tan", Vector3(-0.235, 0.0, 0.05), 34.0)
		_put("tan", Vector3(-0.085, 0.0, -0.05), 26.0)
		_put("brown", Vector3(0.19, 0.0, 0.05), 74.0)
		_put("dark", Vector3(0.20, 0.0, -0.23), 214.0)
		_cam(Vector3(0.05, 0.42, 0.76), Vector3(0.010, 0.074, -0.03), 35.0)
	elif view == 1:
		_put("tan", Vector3(0.0, 0.0, 0.0), 40.0)
		_cam(Vector3(0.0, 0.42, 0.66), Vector3(0.0, 0.075, 0.0), 30.0)
	elif view == 2:
		_put("brown", Vector3(0.0, 0.0, 0.0), 90.0)
		_cam(Vector3(0.0, 0.275, 1.30), Vector3(0.0, 0.092, 0.0), 14.0)
	else:
		_put("dark", Vector3(0.0, 0.0, 0.0), 212.0)
		_cam(Vector3(0.0, 0.38, 0.62), Vector3(0.0, 0.085, 0.0), 32.0)

func _put(kind: String, p: Vector3, yaw: float) -> void:
	var b: MeshInstance3D = WorkBoot.make(kind)
	b.position = p
	b.rotation_degrees.y = yaw
	add_child(b)

func _cam(from: Vector3, at: Vector3, fov: float) -> void:
	var c: Camera3D = Camera3D.new()
	add_child(c)
	c.look_at_from_position(from, at)
	c.fov = fov
	c.near = 0.02
	c.current = true
	var ca: CameraAttributesPractical = CameraAttributesPractical.new()
	ca.dof_blur_far_enabled = true
	ca.dof_blur_far_distance = from.distance_to(at) + 0.25
	ca.dof_blur_far_transition = 1.2
	ca.dof_blur_amount = 0.06
	c.attributes = ca

func _floor() -> MeshInstance3D:
	var d: String = "res://assets/textures/concrete_cast/"
	var m: StandardMaterial3D = StandardMaterial3D.new()
	for f: String in DirAccess.get_files_at(d):
		if not f.ends_with(".import"):
			continue
		var n: String = f.trim_suffix(".import")
		var low: String = n.to_lower()
		if low.contains("diff") or low.contains("albedo") or low.contains("col") or low.get_basename().ends_with("_d"):
			m.albedo_texture = load(d + n)
		elif low.contains("nor") or low.get_basename().ends_with("_n"):
			m.normal_enabled = true
			m.normal_texture = load(d + n)
		elif low.contains("rough"):
			m.roughness_texture = load(d + n)
	m.uv1_scale = Vector3(12.8, 12.8, 1.0)
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	var pm: PlaneMesh = PlaneMesh.new()
	pm.size = Vector2(16.0, 16.0)
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = pm
	mi.material_override = m
	return mi

func _process(_d: float) -> void:
	_n += 1
	if _n == 6:
		var path: String = OS.get_cmdline_user_args()[0]
		get_viewport().get_texture().get_image().save_png(path)
		print("КАДР-ПРОБА ", path)
		get_tree().quit()
