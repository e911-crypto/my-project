extends Node3D
## Проверка неба и птиц без остального мира: --states=имя:месяц:день:час:погода:x,y,z,yaw,pitch,fov:список AirShot;…  --out=папка --size=ш,в
var args := {}; var env_ctrl; var terrain; var fx = null; var hud = null; var fp = null; var rig = null; var vehicles: Array = []; var spill = null; var mining = null
var _a := {}
func _ready() -> void:
	for s in OS.get_cmdline_user_args(): var q := s.trim_prefix("--").split("=", true, 1); _a[q[0]] = q[1] if q.size() > 1 else "1"
	terrain = load("res://scripts/dev/air_ground.gd").new(); add_child(terrain); G.world = self; env_ctrl = EnvironmentCtrl.new(); add_child(env_ctrl)
	var b := Birds.new(); add_child(b); b.setup(terrain); var c := Camera3D.new(); add_child(c); c.current = true; c.far = 6000.0; c.near = 0.1
	var g := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(8000, 8000); g.mesh = pm; var m := StandardMaterial3D.new(); m.albedo_color = Color(0.36, 0.31, 0.22); g.material_override = m; add_child(g)
	var vp := get_viewport(); vp.scaling_3d_scale = float(_a.get("ss", "1.0")); vp.msaa_3d = Viewport.MSAA_4X; DirAccess.make_dir_recursive_absolute(str(_a.out)); env_ctrl.env.ssr_enabled = false; env_ctrl.env.sky.radiance_size = Sky.RADIANCE_SIZE_64; env_ctrl.env.ssao_enabled = false; env_ctrl.env.ssil_enabled = false
	for i in 3: await RenderingServer.frame_post_draw
	for s: String in str(_a.states).split(";", false):
		var k := s.split(":"); G.start_month = int(k[1]) - 1; G.start_day = int(k[2]); G.start_hour = int(k[3]); G.minutes = fmod(float(k[3]), 1.0) * 60.0; env_ctrl._veg_day = -1; WeatherFront.me.aim(k[4], true); env_ctrl.weather_timer = 1e9
		var p := k[5].split(","); c.position = Vector3(float(p[0]), float(p[1]), float(p[2])); G.paused = false; c.rotation = Vector3(deg_to_rad(float(p[4])), deg_to_rad(float(p[3])), 0); c.fov = float(p[5]); AirShot.put("clear+" + (k[6] if k.size() > 6 else ""))
		if p.size() > 6 and not Birds.me.groups.is_empty():      # седьмое число — навести камеру на стаю с этого расстояния, м
			var fl: Dictionary = Birds.me.groups[0]; var mid := Vector3.ZERO
			for q: Vector3 in fl.P: mid += q / float(fl.n)
			if int(p[6]) == 1: mid = fl.P[int(p[7])]
			var dir := Vector3(sin(deg_to_rad(float(p[3]))) * cos(deg_to_rad(float(p[4]))), -sin(deg_to_rad(float(p[4]))), cos(deg_to_rad(float(p[3]))) * cos(deg_to_rad(float(p[4]))))
			c.position = mid + dir * float(p[8]); c.look_at(mid); G.paused = true
		env_ctrl._ex = 0.0; var t0 := Time.get_ticks_msec(); for i in int(_a.get("frames", "2")): await RenderingServer.frame_post_draw
		vp.get_texture().get_image().save_png("%s/%s.png" % [_a.out, k[0]]); print("КАДР ", k[0], " ", Time.get_ticks_msec() - t0, " мс; птиц ", Birds.me.groups.map(func(g): return [g.k, g.n, g.P[0]]), " самолёты ", SkyTraffic.me.all.map(func(a): return [a.k, a.h, a.life, a.p]))
	get_tree().quit()
