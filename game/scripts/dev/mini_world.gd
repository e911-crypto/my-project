extends Node3D
## Быстрая проверка одной постройки без всего мира: рельеф с дорогами, солнце, небо и сама постройка. --what=conveyor --views=x,y,z,yaw,pitch,dist[,fov];… --out=папка --sim=секунд
var terrain: Terrain; var roads: Roads; var env_ctrl := Env.new(); var mining := Mine.new(); var fx := Fx.new(); var vehicles: Array = []; var audio = null
class Env:
	var temp := 20.0
	var ground_wet := 0.0
class Mine:
	var rom_t := 25000.0
	func set_rom(t: float) -> void: rom_t = t
class Fx:
	func dust(_p: Vector3, _n := 10, _s := 1.0) -> void: pass
func arg(k: String, d := "") -> String:
	for a in OS.get_cmdline_user_args(): if a.begins_with("--" + k + "="): return a.substr(k.length() + 3)
	return d
func _ready() -> void:
	G.world = self; roads = Roads.new(); terrain = Terrain.new(); terrain.name = "Terrain"; terrain.generate(roads); add_child(terrain); terrain.build_visual(); await get_tree().process_frame
	if arg("noroads") == "": add_child(roads)
	if arg("noroads") == "" and roads.has_method("build_visual"): roads.call("build_visual", terrain)
	var sun := DirectionalLight3D.new(); sun.rotation = Vector3(deg_to_rad(-52.0), deg_to_rad(-35.0), 0); sun.light_energy = 2.6; sun.light_color = Color(1.0, 0.965, 0.90); sun.shadow_enabled = true; sun.directional_shadow_max_distance = 500.0; add_child(sun)
	var we := WorldEnvironment.new(); var e := Environment.new(); e.background_mode = Environment.BG_SKY; e.sky = Sky.new(); var ps := ProceduralSkyMaterial.new(); ps.sky_top_color = Color(0.17, 0.33, 0.62); ps.sky_horizon_color = Color(0.62, 0.72, 0.83); ps.ground_horizon_color = Color(0.55, 0.50, 0.42); ps.ground_bottom_color = Color(0.40, 0.34, 0.26); e.sky.sky_material = ps; e.tonemap_mode = Environment.TONE_MAPPER_AGX; e.ssao_enabled = true; we.environment = e; add_child(we)
	match arg("what", "conveyor"):
		"conveyor": if arg("noplant") == "": CrusherPlant.build(self, terrain)
	if arg("what", "conveyor") == "conveyor": OverlandConveyor.start(self, terrain)
	var sec := float(arg("sim", "0")); if sec > 0.0: _sim(sec)
	if arg("views") == "": OS.kill(OS.get_process_id()); return
	var cam := Camera3D.new(); add_child(cam); cam.current = true; cam.near = 0.2; cam.far = 4000.0; var i := 0; DirAccess.make_dir_recursive_absolute(arg("out", "/tmp"))
	for s in arg("views").split(";"):
		var c := s.split(","); var t := Vector3(float(c[0]), float(c[1]), float(c[2])); if t.y < -900.0: t.y = terrain.height_at(t.x, t.z) + 1000.0 + t.y
		var yaw := deg_to_rad(float(c[3])); var pit := deg_to_rad(float(c[4])); cam.fov = float(c[6]) if c.size() > 6 else 50.0; cam.position = t + Vector3(sin(yaw) * cos(pit), sin(pit), cos(yaw) * cos(pit)) * float(c[5]); cam.look_at(t); for q in 4: await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_jpg(arg("out", "/tmp") + "/v%d.jpg" % i, 0.93); print("ВИД ", i); i += 1
	OS.kill(OS.get_process_id())
func _sim(sec: float) -> void:
	var L: OreLine = OverlandConveyor.me.line; var m0: float = mining.rom_t + L.stock + _mass(L); var t0 := Time.get_ticks_msec(); var st := {}
	for i in int(sec / 0.1):
		L._physics_process(0.1); st[L.phase] = st.get(L.phase, 0.0) + 0.1
		if arg("stop") != "" and absf(i * 0.1 - float(arg("stop"))) < 0.04: L.want = false
		if arg("go") != "" and absf(i * 0.1 - float(arg("go"))) < 0.04: L.want = true
	print("ЛИНИЯ за ", sec, " с: фазы ", st, ", сошло ", snappedf(L.shipped, 0.1), " т, склад ", snappedf(L.stock, 0.1), ", рудный ", snappedf(mining.rom_t, 0.1), ", на ленте ", snappedf(_mass(L), 0.1), ", кВт·ч ", snappedf(L.kwh, 1), ", баланс ", snappedf(mining.rom_t - L._take + L.stock + _mass(L) + sec / 3600.0 * OreLine.MILL - m0, 0.1), " т, срабатываний ", L.trips, ", ", Time.get_ticks_msec() - t0, " мс"); print(L.render())
func _mass(L: OreLine) -> float:
	var s := 0.0; for q in L.load: s += q * OreLine.FULL * OverlandConveyor.MOD / 1000.0
	return s
