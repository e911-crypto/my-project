extends Node3D
## СТЕНД ВИДА HD785-7: самосвал на ровной площадке, снимки с тех же точек, что фото заказчика от 14.12.2026
## (docs/reference/hd785_site), и крупные планы узлов. Запуск:
##   godot --path game res://tests/hd785_view.tscn -- --out=<папка> [--only=<часть имени>] [--nodirt] [--dirt=0.3] [--wear=0.7]

var out_dir := "/tmp/claude-0/hd785_view"
var only := ""
var dirt := -1.0            # −1: как в игре (Effects.DIRT_K), 0: без слоя пыли
var wear := -1.0            # ≥ 0: износ протектора всех шин (0 — новая, 1 — стёрта до основания)
var chunk := 0.0            # выкрашивание грунтозацепов 0..1
var sep := 0.0              # расслоение: ширина сорванного участка, рад
var cam: Camera3D
var terrain := Flat.new()
var roads = null
var env_ctrl := {"weather": "clear", "temp": 15.0}
var vehicles: Array = []
var workers: Array = []
var fx = null

class Flat:
	func height_at(_x: float, _z: float) -> float: return 0.0

# имя, цель (от центра машины), камера (от центра машины), угол зрения
const VIEWS := [
	["1_front", Vector3(0, 2.7, 5.0), Vector3(-0.8, 1.7, 17.5), 38.0],
	["2_left", Vector3(0, 2.6, -0.3), Vector3(21.0, 1.6, 0.2), 38.0],
	["3_rear", Vector3(0, 2.4, -5.2), Vector3(0.4, 0.9, -15.5), 38.0],
	["4_right", Vector3(0, 2.6, -0.3), Vector3(-21.0, 1.6, 0.2), 38.0],
	["5_wheel_front_left", Vector3(2.2, 1.35, 2.85), Vector3(8.5, 1.5, 3.2), 28.0],
	["6_wheel_rear_left", Vector3(2.3, 1.35, -2.1), Vector3(8.5, 1.5, -2.4), 28.0],
	["7_wheel_rear_right", Vector3(-2.3, 1.35, -2.1), Vector3(-8.5, 1.5, -2.4), 28.0],
	["t1_tire_side", Vector3(2.6, 1.3, 2.85), Vector3(8.5, 1.2, 2.85), 20.0],
	["t2_tire_tread", Vector3(2.2, 1.5, 4.3), Vector3(4.6, 2.0, 8.6), 22.0],
	["t3_serial", Vector3(2.58, 1.345, 3.845), Vector3(4.4, 1.345, 3.845), 14.0],
	["t4_brand", Vector3(2.58, 2.34, 2.85), Vector3(4.6, 2.5, 2.85), 16.0],
	["8_front_left34", Vector3(0, 2.6, 1.0), Vector3(11.0, 3.2, 15.0), 40.0],
	["9_rear_right34", Vector3(0, 2.6, -1.0), Vector3(-11.0, 3.2, -15.0), 40.0],
]

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="): out_dir = a.trim_prefix("--out=")
		if a.begins_with("--only="): only = a.trim_prefix("--only=")
		if a == "--nodirt": dirt = 0.0
		if a.begins_with("--dirt="): dirt = float(a.trim_prefix("--dirt="))
		if a.begins_with("--wear="): wear = float(a.trim_prefix("--wear="))
		if a.begins_with("--chunk="): chunk = float(a.trim_prefix("--chunk="))
		if a.begins_with("--sep="): sep = float(a.trim_prefix("--sep="))
	DirAccess.make_dir_recursive_absolute(out_dir)
	G.world = self
	_stage()
	var t := HaulTruck.create(Fleet.spec(Fleet.LIST[0])); add_child(t); vehicles.append(t)
	t.place(Vector3.ZERO, 0.0)
	if wear >= 0.0:
		for wh in t.wheels: wh.wheel_radius = ModelHD785.R - 0.0667 * wear      # изношенная шина меньше по радиусу — машина садится ниже
	await get_tree().create_timer(3.0, false, true).timeout      # осадка на подвеске
	t.freeze = true
	t.set_process(false)                                          # на стенде — без водителя (фигура до посадки стоит под машиной)
	if t.cab_driver != null and is_instance_valid(t.cab_driver): t.cab_driver.queue_free()
	if dirt != 0.0:
		Effects.apply_dirt(t, "haul")
		if dirt > 0.0:
			for mi: MeshInstance3D in t.find_children("*", "MeshInstance3D", true, false): mi.set_instance_shader_parameter("dirt_k", dirt)
	for i in t.wheels.size():                                     # на стенде учёта шин нет: образцы серийных номеров и заданный износ
		var vis: Node = t.wheels[i].get_child(0)
		if wear >= 0.0 and vis is GeometryInstance3D:
			vis.set_instance_shader_parameter("wear", wear); vis.set_instance_shader_parameter("seed", float(i) * 1.37)
			vis.set_instance_shader_parameter("chunk", chunk)
			vis.set_instance_shader_parameter("sep_width", sep); vis.set_instance_shader_parameter("sep_angle", -1.0)
			t.wheels[i].wheel_radius = ModelHD785.R - 0.0667 * wear
		for nm in ["SerialOut", "SerialIn"]:
			var lb := vis.get_node_or_null(nm) as Label3D
			if lb != null: lb.text = "YK2650-%05d" % (i + 1)
	if OS.get_cmdline_user_args().has("--dbg"):
		var m0: MeshInstance3D = t.wheels[0].get_child(0)
		for si in m0.mesh.get_surface_count():
			var mm := m0.mesh.surface_get_material(si)
			print("поверхность ", si, " материал «", mm.resource_name if mm else "нет", "» замена: ", m0.get_surface_override_material(si), " вершин ", m0.mesh.surface_get_array_len(si))
		print("wear = ", m0.get_instance_shader_parameter("wear"), " масштаб узла ", m0.scale, " det колеса ", t.wheels[0].global_transform.basis.determinant())
	var o := t.global_position
	for v in VIEWS:
		if only != "" and str(v[0]).find(only) < 0: continue
		cam.fov = v[3]; cam.global_position = o + v[2]; cam.look_at(o + v[1], Vector3.UP)
		for i in 4: await get_tree().process_frame
		get_viewport().get_texture().get_image().save_png("%s/%s.png" % [out_dir, v[0]])
		print("снимок ", v[0])
	get_tree().quit()

func _stage() -> void:
	var env := Environment.new()
	var sky := Sky.new(); var sm := ProceduralSkyMaterial.new(); sm.sky_top_color = Color(0.32, 0.5, 0.78); sm.sky_horizon_color = Color(0.72, 0.78, 0.86)
	sm.ground_horizon_color = Color(0.55, 0.5, 0.45); sm.ground_bottom_color = Color(0.4, 0.36, 0.32)
	sky.sky_material = sm; env.background_mode = Environment.BG_SKY; env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; env.ambient_light_energy = 0.9
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC; env.tonemap_exposure = 0.95
	env.ssao_enabled = true; env.ssao_radius = 1.5; env.ssao_intensity = 2.0
	var we := WorldEnvironment.new(); we.environment = env; add_child(we)
	var sun := DirectionalLight3D.new(); sun.shadow_enabled = true; sun.light_energy = 1.6; sun.rotation_degrees = Vector3(-38, 140, 0)
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS; sun.directional_shadow_max_distance = 80; sun.shadow_blur = 1.2; add_child(sun)
	var fill := DirectionalLight3D.new(); fill.light_energy = 0.55; fill.rotation_degrees = Vector3(-25, -40, 0); add_child(fill)   # подсветка теневой стороны (отражение от грунта и неба)
	var body := StaticBody3D.new(); add_child(body)
	var cs := CollisionShape3D.new(); var bs := BoxShape3D.new(); bs.size = Vector3(200, 2, 200); cs.shape = bs; cs.position = Vector3(0, -1, 0); body.add_child(cs)
	var mi := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(200, 200); mi.mesh = pm
	var gm := StandardMaterial3D.new(); gm.albedo_color = Color(0.5, 0.45, 0.39); gm.roughness = 0.95
	mi.material_override = gm; body.add_child(mi)
	cam = Camera3D.new(); cam.fov = 40; add_child(cam); cam.current = true
