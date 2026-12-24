class_name ViewShots
extends RefCounted
## Отладка: несколько видов местности за один запуск — кадры «было / стало» с одной точки
## (--shot=none --viewshots=папка [--mound=x,z] [--truck=x,z,курс] --views=имя:tx,ty,tz,yaw,pitch,dist;имя:…). Точка и углы — как у --cam; ty = -999 — по рельефу + 1 м.
## Мир на время съёмки замирает; прогрев света неба идёт в уменьшенном разрешении — программный рендер быстрее.

static func run(m, dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir); var tree: SceneTree = m.get_tree(); var vp: Viewport = m.get_viewport()
	m.hud.visible = false; m.rig.set_process(false); m.rig.set_physics_process(false); Engine.time_scale = 0.0001
	if m.args.has("mound"):                                          # свежий навал для снимка: --mound=x,z (как после разгрузки)
		var q: PackedStringArray = str(m.args.mound).split(","); m.terrain.add_mound(float(q[0]), float(q[1]), 7.0, 2.4)
	if m.args.has("truck"):                                          # гружёный самосвал в кадре: --truck=x,z,курс°
		var q: PackedStringArray = str(m.args.truck).split(","); var t: HaulTruck = null
		for v in m.vehicles: if v is HaulTruck and t == null: t = v
		t.freeze = true; t.process_mode = Node.PROCESS_MODE_DISABLED; t.global_transform = TruckShots.stand(m, Vector2(float(q[0]), float(q[1])), deg_to_rad(float(q[2])))
		for w in t.wheels: w.position.y = ModelHD785.R
		t.load_type = "rock"; t.load_t = 88.0; t._update_load()
	if m.args.has("probe"):                                          # высоты и виды поверхности отвала — без картинки (можно --headless)
		var T: Terrain = m.terrain
		for z in range(-850, -774, 4):
			var ln := "%d: " % z
			for x in range(-605, -320, 15): ln += "%6.1f/%d" % [T.height_at(x, z), T.dump_k[T.idx(int(round((x - Layout.WORLD_MIN) / T.RES)), int(round((z - Layout.WORLD_MIN) / T.RES)))]]
			print(ln)
		tree.quit(); return
	var first := true; var full := vp.scaling_3d_scale
	for s in str(m.args.get("views", "")).split(";", false):
		var kv: PackedStringArray = s.split(":"); var c: PackedStringArray = kv[1].split(",")
		var x := float(c[0]); var z := float(c[2]); var y := float(c[1]) if float(c[1]) > -900.0 else float(m.terrain.height_at(x, z)) + 1.0
		m.rig.set_view(Vector3(x, y, z), deg_to_rad(float(c[3])), deg_to_rad(float(c[4])), float(c[5]))
		if first: first = false; vp.scaling_3d_scale = 0.25; for i in 4: await tree.process_frame
		vp.scaling_3d_scale = full
		var t0 := Time.get_ticks_msec()
		await RenderingServer.frame_post_draw
		vp.get_texture().get_image().save_png("%s/%s.png" % [dir, kv[0]])
		print("КАДР ", kv[0], " камера ", m.rig.cam.global_position, " цель ", Vector3(x, y, z), " грунт ", snappedf(m.terrain.height_at(x, z), 0.01), " ", Time.get_ticks_msec() - t0, " мс, граней ", _cnt(0), ", вызовов ", _cnt(1))
		if m.args.has("cost"):                                       # доля новых систем местности: те же счётчики без них
			var L: Array[Node] = []; for q: String in ["NearRelief", "SteppeGrass", "PitRocks", "RoadSide"]:
				var nd: Node = m.find_child(q, true, false); if nd: L.append(nd)
			var a0 := [_cnt(0), _cnt(1)]; var ln := ""; vp.scaling_3d_scale = 0.25
			for nd in L:
				nd.set_process(false); nd.visible = false; await RenderingServer.frame_post_draw; var b0 := [_cnt(0), _cnt(1)]
				ln += "  %s: %d граней, %d вызовов;" % [nd.name, a0[0] - b0[0], a0[1] - b0[1]]; a0 = b0
			for nd in L: nd.visible = true; nd.set_process(true)
			print("   в т. ч.", ln)
	print("КОНЕЦ СЪЁМКИ"); OS.kill(OS.get_process_id())      # обычный выход иногда зависает в движке (Godot 4.4.1 ждёт свои потоки), а кадры уже записаны

static func _cnt(k: int) -> int:                                     # граней и вызовов отрисовки в кадре (вместе с проходами теней)
	return RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME if k == 1 else RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
