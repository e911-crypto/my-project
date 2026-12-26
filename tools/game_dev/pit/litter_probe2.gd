extends RefCounted
## Проверка: мусор двигается от ветра и сколько стоит такт физики
static func run(m: Node, _a: PackedStringArray) -> void:
	var old := Litter.me
	var src := FileAccess.get_file_as_string("res://scripts/world/litter.gd").replace("class_name Litter\n", "").replace("static var me: Litter = null", "static var me = null")
	var gd := GDScript.new()
	gd.source_code = src
	if gd.reload() != OK:
		print("СОРФИЗ новый скрипт не собран")
		return
	var lt = gd.new()
	m.add_child(lt)
	lt.set_process(false)
	lt.T = old.T; lt.tg = old.tg; lt.items = old.items; lt.edges = old.edges
	var env = G.world.env_ctrl
	m.rig.set_view(Vector3(295.5, m.terrain.height_at(295.5, 205.5) + 1.0, 205.5), 0.0, deg_to_rad(20.0), 6.0)
	var cp: Vector3 = m.get_viewport().get_camera_3d().global_position
	var keep: Vector3 = env.wind_now
	var was: Dictionary = {}
	for i in lt.items.size():
		var it: Dictionary = lt.items[i]
		if Vector2(it.p.x - cp.x, it.p.z - cp.z).length() < 30.0:
			was[i] = [it.p, it.q, it.h]
	for wind: float in [3.0, 14.0]:
		env.wind_now = Vector3(wind, 0.0, 0.3 * wind)
		var t0 := Time.get_ticks_usec()
		var top := 0
		for n in 240:
			lt.step(1.0 / 60.0)
			top = maxi(top, lt.awake.size())
		var us := float(Time.get_ticks_usec() - t0) / 240.0
		var moved: Dictionary = {}
		var all: Dictionary = {}
		for i: int in was:
			var it: Dictionary = lt.items[i]
			all[it.k] = int(all.get(it.k, 0)) + 1
			if (it.p as Vector3).distance_to(was[i][0]) > 0.05:
				moved[it.k] = int(moved.get(it.k, 0)) + 1
		print("СОРФИЗ2 ветер ", wind, " м/с: рядом ", all, " сдвинулось ", moved, " в движении до ", top, ", такт ", snappedf(us / 1000.0, 0.01), " мс, в списке ", lt.act.size(), " из ", lt.items.size())
	for i: int in was:
		var it: Dictionary = lt.items[i]
		it.p = was[i][0]; it.q = was[i][1]; it.h = was[i][2]; it.u = Vector3.ZERO
		lt._place(it)
	lt.queue_free()
	old.awake.clear(); old.cells.clear(); old._act_t = 0.0
	env.wind_now = keep
