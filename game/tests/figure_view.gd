class_name FigureView
extends Node3D
## СТЕНД ПРОСМОТРА МОДЕЛИ ПЕРСОНАЖА: площадка под открытым небом с тем же светом и тональной кривой, что в игре.
## Запуск: godot --path game res://tests/figure_view.tscn -- --glb=res://assets/heads/figure_sit.glb --out=/tmp/shot.png
##   --cam=x,y,z,tx,ty,tz  --fov=30  --sun=азимут,высота (градусы; азимут 0 — свет спереди, со стороны +Z)  --glow=1.0

var args := {}

static func make_stage(host: Node3D, sun_az: float, sun_el: float) -> DirectionalLight3D:
	var env := Environment.new()
	var sm := ProceduralSkyMaterial.new(); sm.sky_top_color = Color(0.22, 0.4, 0.72); sm.sky_horizon_color = Color(0.66, 0.72, 0.8)
	sm.ground_bottom_color = Color(0.2, 0.19, 0.17); sm.ground_horizon_color = Color(0.6, 0.62, 0.64)
	var sky := Sky.new(); sky.sky_material = sm; env.background_mode = Environment.BG_SKY; env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; env.ambient_light_energy = 0.75
	env.tonemap_mode = Environment.TONE_MAPPER_AGX; env.tonemap_exposure = 0.72; env.tonemap_white = 16.0     # как в игре (environment_ctrl.gd)
	env.ssao_enabled = true; env.ssao_radius = 2.0; env.ssao_intensity = 1.8; env.ssao_power = 1.3
	env.glow_enabled = true; env.glow_intensity = 0.4; env.glow_bloom = 0.02; env.glow_hdr_threshold = 1.2
	var we := WorldEnvironment.new(); we.environment = env; host.add_child(we)
	RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_ULTRA)
	RenderingServer.directional_shadow_atlas_set_size(8192, true)
	var sun := DirectionalLight3D.new(); sun.shadow_enabled = true; sun.light_energy = 1.25; sun.light_color = Color(1.0, 0.96, 0.9)
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS; sun.directional_shadow_max_distance = 30.0
	sun.shadow_blur = 1.5; sun.light_angular_distance = 0.53; host.add_child(sun)
	var d := Vector3(sin(deg_to_rad(sun_az)) * cos(deg_to_rad(sun_el)), sin(deg_to_rad(sun_el)), cos(deg_to_rad(sun_az)) * cos(deg_to_rad(sun_el)))
	sun.look_at_from_position(d * 20.0, Vector3.ZERO, Vector3.UP)
	var gm := StandardMaterial3D.new(); var tp := "res://assets/textures/gravel_floor_02/"
	if ResourceLoader.exists(tp + "diff.jpg"): gm.albedo_texture = load(tp + "diff.jpg")
	if ResourceLoader.exists(tp + "nor.jpg"): gm.normal_enabled = true; gm.normal_texture = load(tp + "nor.jpg")
	gm.albedo_color = Color(0.8, 0.8, 0.8); gm.roughness = 0.95; gm.uv1_scale = Vector3(40, 40, 1)
	var g := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(120, 120); g.mesh = pm; g.material_override = gm; host.add_child(g)
	return sun

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("="); args[kv[0]] = kv[1] if kv.size() > 1 else "1"
	var s := String(args.get("sun", "25,42")).split_floats(",")
	make_stage(self, s[0], s[1])
	var n: Node3D = (load(String(args.get("glb", "res://assets/heads/figure_sit.glb"))) as PackedScene).instantiate(); add_child(n)
	FigureModel.setup_materials(n, float(args.get("glow", 1.0)), 0.0)
	var c := String(args.get("cam", "0,1.22,1.1,0,1.2,0.1")).split_floats(",")
	var cam := Camera3D.new(); cam.fov = float(args.get("fov", 30.0)); add_child(cam); cam.look_at_from_position(Vector3(c[0], c[1], c[2]), Vector3(c[3], c[4], c[5]), Vector3.UP); cam.current = true
	for i in 8: await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(String(args.get("out", "/tmp/figure_view.png"))); print("Скриншот")
	get_tree().quit()
