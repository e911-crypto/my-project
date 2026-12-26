extends Node3D
## Пробные кадры магазина: <папка> "имя:cx,cy,cz:tx,ty,tz[:fov];…" [--sun=высота,азимут,сила] [--sky=0.6] [--ex=1.3] [--night] [--open=0..1] [--ss=1.5]

func _ready() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	var o: Dictionary = {}
	for q: String in a:
		if q.begins_with("--"):
			o[q.trim_prefix("--").get_slice("=", 0)] = q.get_slice("=", 1)
	var night: bool = o.has("night")
	var sk: float = float(o.get("sky", "0.02" if night else "0.6"))
	for g: String in ["ground_wet", "ground_snow", "ground_freeze", "ground_rain"]:
		RenderingServer.global_shader_parameter_set(g, 0.0)
	var sm: ProceduralSkyMaterial = ProceduralSkyMaterial.new()
	sm.sky_top_color = Color(0.32, 0.5, 0.82)
	sm.sky_horizon_color = Color(0.72, 0.8, 0.88)
	sm.ground_horizon_color = Color(0.6, 0.6, 0.58)
	sm.ground_bottom_color = Color(0.4, 0.38, 0.35)
	sm.energy_multiplier = sk / 0.6
	var sky: Sky = Sky.new()
	sky.sky_material = sm
	var env: Environment = Environment.new()
	env.sky = sky
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = float(o.get("ex", "1.3"))
	env.tonemap_white = 16.0
	env.ssao_enabled = true
	env.ssao_radius = 2.0
	env.ssao_intensity = 2.6
	env.ssao_light_affect = 0.12
	env.glow_enabled = true
	env.glow_intensity = 0.35
	env.glow_bloom = 0.02
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var s: PackedStringArray = str(o.get("sun", "0,0,0" if night else "38,215,2.6")).split(",")
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation = Vector3(-deg_to_rad(float(s[0])), deg_to_rad(float(s[1])), 0.0)
	sun.light_energy = float(s[2])
	sun.visible = float(s[2]) > 0.0
	sun.light_color = Color(1.0, 0.95, 0.87)
	sun.shadow_enabled = true
	sun.light_angular_distance = 0.5
	sun.directional_shadow_max_distance = 60.0
	add_child(sun)
	_ground()
	RoomSet.lazy = true
	var m: Market = Market.build(self, Vector3.ZERO) as Market
	if m.room != null:
		m.room.L0 = float(o.get("L0", str(m.room.L0)))
		m.room._light(Vector3(0.92, 1.0, 1.1) * sk)
		m.room.set_process(false)
	m._night.visible = night
	m.entry.set_physics_process(false)
	m.entry.set_open(float(o.get("open", "0")))
	var cam: Camera3D = Camera3D.new()
	add_child(cam)
	cam.near = 0.05
	cam.far = 300.0
	cam.current = true
	var vp: Viewport = get_viewport()
	DirAccess.make_dir_recursive_absolute(a[0])
	for v: String in a[1].split(";", false):
		var k: PackedStringArray = v.split(":")
		var p: PackedFloat64Array = k[1].split_floats(",")
		var t: PackedFloat64Array = k[2].split_floats(",")
		cam.fov = float(k[3]) if k.size() > 3 else 62.0
		cam.look_at_from_position(Vector3(p[0], p[1], p[2]), Vector3(t[0], t[1], t[2]))
		vp.scaling_3d_scale = 0.25
		for i: int in 2:
			await RenderingServer.frame_post_draw
		if m.room != null:
			await _warm(cam, m.room)
		vp.scaling_3d_scale = float(o.get("ss", "1.5"))
		for i: int in 3:
			await RenderingServer.frame_post_draw
		vp.get_texture().get_image().save_png("%s/%s.png" % [a[0], k[0]])
		print("КАДР ", k[0], " граней ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), " отрисовок ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))
	print("КОНЕЦ СЪЁМКИ")
	OS.kill(OS.get_process_id())

## Отражения помещения: по снимку на зону (RoomSet.warm требует полного мира)
var _done: Dictionary = {}
func _warm(cam: Camera3D, r: RoomSet) -> void:
	var xf: Transform3D = cam.global_transform
	var cm: int = cam.cull_mask
	var here: int = r._zone(xf.origin)
	cam.cull_mask = RoomSet.PROBE
	for i: int in range(0, r.probes.size(), 2):
		var own: bool = i / 2 == here
		if _done.has(i) or (not own and bool(r.zones[i / 2].get("closed", false))):
			continue
		_done[i] = true
		for k: int in (2 if own else 1):
			var rp: ReflectionProbe = r.probes[i + k]
			if rp.get_parent() == null:
				r.add_child(rp)
			cam.look_at(rp.global_position + Vector3(0.01, 0.0, 0.02))
			for q: int in 20:
				await RenderingServer.frame_post_draw
	cam.global_transform = xf
	cam.cull_mask = cm

## Земля вокруг: брусчатка перед входом, отмостка, асфальт разгрузки
func _ground() -> void:
	for q: Array in [["asphalt", Vector3(80.0, 0.1, 80.0), Vector3(0.0, -0.04, 0.0), Color(0.16, 0.16, 0.165)], ["tile", Vector3(22.4, 0.25, 16.3), Vector3(0.2, 0.125, 0.15), Color(0.46, 0.45, 0.43)], ["tile", Vector3(10.8, 0.25, 30.0), Vector3(0.0, 0.124, -22.0), Color(0.44, 0.40, 0.37)], ["tile", Vector3(60.0, 0.12, 24.0), Vector3(0.0, 0.05, -24.0), Color(0.20, 0.24, 0.12)]]:
		var mi: MeshInstance3D = MeshInstance3D.new()
		var b: BoxMesh = BoxMesh.new()
		b.size = q[1]
		var mt: StandardMaterial3D = StandardMaterial3D.new()
		mt.albedo_color = q[3]
		mt.roughness = 0.9
		if q[0] == "tile" and (q[1] as Vector3).x < 30.0:
			var tx: NoiseTexture2D = NoiseTexture2D.new()
			tx.noise = FastNoiseLite.new()
			tx.seamless = true
			mt.albedo_texture = tx
			mt.uv1_triplanar = true
			mt.uv1_scale = Vector3(0.5, 0.5, 0.5)
			mt.albedo_color = (q[3] as Color) * 1.6
		mi.mesh = b
		mi.position = q[2]
		mi.material_override = mt
		add_child(mi)
