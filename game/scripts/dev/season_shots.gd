class_name SeasonShots
extends RefCounted
## Отладка: одна точка в разные сезоны и погоду за один запуск. --seasons=папка --truck=x,z,курс --view=tx,ty,tz,yaw,pitch,dist
## --states=имя:месяц:день:час:погода:снег м:намело 0…1:лёд 0…1:сырость 0…1[:вид[:ветер м/с[:список AirShot]]];…   вид — свой ракурс вместо общего (через запятую, как --view)
## Подбор без перезапуска (--watch=1): отснял — ждёт файл <папка>/cmd.txt и выполняет его строки: shader путь | env свойство число | ctl свойство число | scale число | quit; строка «имя:месяц:…» — новый кадр
static var scale := 0.0      # команда scale: масштаб следующих кадров
## Память по стадиям съёмки: всего у процесса, выделено движком, текстуры и буферы видеокарты, МБ
static func mem(tag: String) -> void:
	var tot := 0
	for l in FileAccess.open("/proc/self/status", FileAccess.READ).get_buffer(4096).get_string_from_ascii().split("\n"):
		if l.begins_with("VmRSS") or l.begins_with("VmSwap"): tot += int(l.get_slice(":", 1).strip_edges().get_slice(" ", 0)) / 1024
	print("ПАМЯТЬ ", tag, ": всего ", tot, ", движок ", OS.get_static_memory_usage() / 1048576, ", текстуры ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576, ", буферы ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED) / 1048576, ", видео ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576, ", конвейеров ", range(6, 11).map(func(i: int) -> int: return RenderingServer.get_rendering_info(i)))
static func _watch(m, dir: String) -> Array:
	var f := dir + "/cmd.txt"; print("ЖДУ КОМАНД"); RenderingServer.render_loop_enabled = false; m.get_viewport().disable_3d = true
	while not FileAccess.file_exists(f): await m.get_tree().create_timer(0.3, true, false, true).timeout
	RenderingServer.render_loop_enabled = true; m.get_viewport().disable_3d = false
	var L := FileAccess.get_file_as_string(f).split("\n", false); DirAccess.remove_absolute(f); var out: Array = []
	for s: String in L:
		var w := s.strip_edges().split(" ", false); if w.is_empty(): continue
		match w[0]:
			"shader": var r: Resource = load(w[1]); r.set("code", FileAccess.get_file_as_string(ProjectSettings.globalize_path(w[1]))); print("ШЕЙДЕР ", w[1])
			"env": m.env_ctrl.env.set(w[1], float(w[2]))
			"ctl": m.env_ctrl.set(w[1], float(w[2]))
			"hide": for n in m.get_children(): if str(n.name) in w: n.visible = false
			"show": for n in m.get_children(): if str(n.name) in w: n.visible = true
			"scale": scale = float(w[1])
			"run": await _run(m, " ".join(w.slice(1)))
			"quit": return []
			_:
				if s.split(":").size() > 9: out.append(s.strip_edges())
				else: print("НЕ ВИД И НЕ КОМАНДА: ", s)
	return out if not out.is_empty() else ["go"]      # одни команды без кадров: очередь идёт дальше, а не ждёт кадр
## Команда run <файл.gd> [слова]: сценарий с диска, без перезапуска мира — static func run(m, args: PackedStringArray)
static func _run(m, q: String) -> void:
	var w := q.split(" ", false); var g := GDScript.new(); g.source_code = FileAccess.get_file_as_string(w[0]); var er := g.reload(); if er != OK: print("RUN не собран ", w[0], " ", er); return
	print("RUN ", q); await g.call("run", m, w.slice(1))
static var _sky_key := ""      # погода и час прошлого кадра: небо уже прогрето
static var _tm := 0; static var _tl: Array = []
static func lap(tag: String) -> void: var t := Time.get_ticks_msec(); _tl.append("%s %.1f" % [tag, (t - _tm) / 1000.0]); _tm = t
static func run(m, dir: String) -> void:
	RayScene.open_q = float(m.args.get("openq", "1")); DirAccess.make_dir_recursive_absolute(dir); var tree: SceneTree = m.get_tree(); var vp: Viewport = m.get_viewport(); var a: Dictionary = m.args; var e = m.env_ctrl; var W := WeatherFront.me; var SF := SnowField.get_me()
	# техника оседает на подвеске и встаёт на грунт до того, как время остановится (IMG_2760: снималась до первого шага физики)
	if m.args.has("aux"): DemoFleet.put(m, str(m.args.aux))      # машины для съёмки: --aux=вид,x,z,курс°;…
	# render_loop_enabled одного мало: пока у RenderingDevice есть незагруженные ресурсы, Main::iteration всё равно рисует полный кадр (4K × 48 проходов)
	RenderingServer.render_loop_enabled = false; vp.disable_3d = true; var tq := Time.get_ticks_msec(); var f0 := Engine.get_frames_drawn()
	for i in 120: await m.get_tree().physics_frame
	RenderingServer.render_loop_enabled = true; vp.disable_3d = false; print("ТЕХНИКА встала за ", Time.get_ticks_msec() - tq, " мс, нарисовано кадров ", Engine.get_frames_drawn() - f0)
	m.hud.visible = false; m.rig.set_process(false); m.rig.set_physics_process(false); var t: HaulTruck = null
	for v in m.vehicles:
		if v is Node: v.process_mode = Node.PROCESS_MODE_DISABLED
		if v is HaulTruck and t == null: t = v
	if a.has("truck"):
		var q: PackedStringArray = str(a.truck).split(","); t.freeze = true; t.global_transform = TruckShots.stand(m, Vector2(float(q[0]), float(q[1])), deg_to_rad(float(q[2])))
		t._rest_pose()
		t.load_type = "rock"; t.load_t = 88.0; t._update_load()
	vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED; vp.msaa_3d = Viewport.MSAA_DISABLED if int(a.get("msaa", "0")) == 0 else Viewport.MSAA_4X; vp.use_taa = false; vp.texture_mipmap_bias = -0.5 if vp.msaa_3d != Viewport.MSAA_DISABLED else 0.0;      # без сглаживания (разрешил заказчик 24.12.2026: быстрее); --msaa=1 включает
	vp.scaling_3d_scale = float(a.get("ss", "1.5"))      # снимок: полуторный запас точек вместо сглаживания, которое мылит
	var full := vp.scaling_3d_scale; var small := float(a.get("draft", "0"))
	if small > 0.0: full = small
	mem("мир собран")
	var Q: Array = Array(str(a.states).split(";", false))
	if Q.is_empty() and a.has("watch"):      # сервер кадров: ждёт первую команду с кадром
		Q = await _watch(m, dir)
		while Q == ["go"]: Q = await _watch(m, dir)
	while not Q.is_empty():
		var st: String = Q.pop_front()
		if scale > 0.0: full = scale
		var k: PackedStringArray = st.split(":"); var t0 := Time.get_ticks_msec(); G.start_month = int(k[1]) - 1; G.start_day = int(k[2]); G.start_hour = int(k[3]); G.minutes = 0.0; e._veg_day = -1; _tm = t0; _tl = []
		W.wind_fix = float(k[10]) if k.size() > 10 and k[10] != "" else (0.6 if k[4] == "snow" else -1.0); W.aim(k[4], true); W.hold = -1.0; W._ft = 99.0; e.wet_fixed = float(k[8]); e.weather_timer = 1.0e9; VegWater.jump((int(k[1]) - 1) * 30.4 + int(k[2]), float(k[8]) if int(k[1]) in [4, 5, 6, 7, 8, 9] else 0.0); SF.base.fill(0.0); SF.hs = float(k[5]); SF.fresh = minf(SF.hs, 0.06); SF.glaze = float(k[7]); SF.storm = float(k[6])
		for ar: PackedFloat32Array in [SF.gone, SF.pile, SF.pack]:
			ar.fill(0.0)
		if SF.hs > 0.0:
			var R := SnowField.blow(m.terrain.h, m.terrain.n, W.ang); SF.pat = R[0]; SF.expo = R[1]; SF._ang = W.ang
			SF.sweep(0.0, 0.0, 3000.0, {"snow": 0.06, "blizzard": 0.14}.get(k[4], 0.025))      # дороги и дворы уже чистили: валы по обочинам, под снегопадом поверх лёг свежий
		if DustStorm.me != null:
			DustStorm.me.sigma = 0.0
			if k[4] == "dust":
				e.ground_wet = float(k[8])
				DustStorm.me.settle(e)
				SF.storm = 0.0
		SF.upload(); var c: PackedStringArray = str(k[9] if k.size() > 9 else a.view).split(","); var dv: Array = DemoFleet.view(m, c) if c[0] in ["eye", "@"] else []
		if not dv.is_empty(): var vo: Vector3 = (dv[0] as Transform3D).origin; c = PackedStringArray([str(vo.x), str(vo.y), str(vo.z), "0", "0", "0.5", str(dv[1])])
		var x := float(c[0]); var z := float(c[2]); var y: float = float(c[1]) if float(c[1]) > -900.0 else m.terrain.height_at(x, z) + 1000.0 + float(c[1])
		m.rig.set_view(Vector3(x, y, z), deg_to_rad(float(c[3])), deg_to_rad(float(c[4])), float(c[5])); var cam: Camera3D = m.rig.cam; if not m.has_meta("fov"): m.set_meta("fov", [cam.fov, cam.near])
		cam.fov = float(c[6]) if c.size() > 6 else m.get_meta("fov")[0]; cam.near = minf(m.get_meta("fov")[1], float(c[5]) * 0.12) if dv.is_empty() else float(dv[2]); if not dv.is_empty(): cam.global_transform = dv[0]
		var cm := cam.cull_mask
		cam.cull_mask = 0; e.sun.shadow_enabled = false; vp.scaling_3d_scale = 0.25; NightLight.pre = 0.0; NightLight.me._ps = 0.0; NightLight.me._lamp = VehicleLights.lux_at(cam.global_position - cam.global_basis.z * 14.0); var wk := ":".join(k.slice(1, 9)) + ":" + (k[10] if k.size() > 10 else "")
		if wk == _sky_key: await _think(m, 1)      # небо то же — кадр без геометрии не нужен
		else:                                      # замерший мир: небо и привыкание — шагом в секунду; карта отражений неба обновляется по слою за кадр, нужен полный круг
			G.fixed_dt = 1.0
			for i in 20: await RenderingServer.frame_post_draw      # прогрев света неба без геометрии: программный рендер считает вершины одним потоком
		for g: GPUParticles3D in [Precip.me.rain, Precip.me.snow]: if g.emitting: g.preprocess = g.lifetime; g.restart()
		for g: GPUParticles3D in [Precip.me.rain, Precip.me.snow]:
			g.visible = g.emitting      # мир замер: капли прошлого дождливого кадра сами не долетят и видны в ясном небе
		G.fixed_dt = 0.0
		await SnapSettle.run(m, k[4], cam.global_position)
		_sky_key = wk; lap("небо"); mem("небо прогрето"); if TownProps.me != null: TownProps.me._t = 0.0      # фонари включаются раз в секунду — перед снимком сразу
		if Icicles.me != null:      # до отсева: узлы сосулек и капель появляются у ближних зданий
			if not Icicles.me.has_meta("ice"):      # лёд задан отдельной командой — не трогать
				Icicles.me.jump()
			Icicles.me.drip = Icicles.melt()
			Icicles.me.sync()
		if RoadNear.me != null:
			RoadNear.me.settle(cam.global_position)
		if MachineSnow.me != null:
			MachineSnow.me.settle()
		if RoofSnow.me != null:
			RoofSnow.me.sync()
		if StormDrains.me != null:
			StormDrains.me.shot()
		if WaterDrips.me != null:
			WaterDrips.me.shot()
		if not a.has("nozond"): await RoomSet.warm(cam); lap("зонды")      # внутри помещения — сначала снимок для отражений
		RayScene.ensure(); if not RayScene.me.on: RayScene.me.build(true)      # деревья лучей — до кадра
		lap("лучи"); mem("деревья лучей")
		CabinLight.settle()      # до отсева: погашенные лампы в кадр не отбираются
		if int(a.get("cull", "1")) > 0: ShotCull.mask = cm; RenderingServer.render_loop_enabled = false; await ShotCull.aim(m, cam, float(vp.size.x)); RenderingServer.render_loop_enabled = true; lap("отсев"); TexUnpack.visible(ShotCull.L, ShotCull.CAM | ShotCull.CAST); lap("текстуры")
		if a.has("only"):      # отладка: в кадре только названные ветви мира
			for n in m.get_children(): if n is Node3D and not str(n.name).contains("Environment") and not str(a.only).split(",").has(str(n.name)) and n != m.rig: n.visible = false
			print("ВЕТВИ ", m.get_children().map(func(n): return str(n.name)))
		for l: Label3D in m.find_children("*", "Label3D", true, false): if l.billboard != BaseMaterial3D.BILLBOARD_DISABLED: l.visible = false      # подписи над людьми — для игры, в снимке их нет
		if k.size() > 11: AirShot.put(k[11])      # самолёты и птицы в кадре
		if WaterDrips.me != null: WaterDrips.me.shot()
		for d: Node in m.find_children("LiveDash", "Node", true, false):      # стрелки приборов — в установившемся положении
			(d as LiveDash).settle()
		Wipers.settle(); for l: VehicleLights in VehicleLights.all: l._process(0.0)      # техника замерла: яркость фар — под привыкание глаза этого кадра
		e._ex = 0.0; e._roof_t = 0.0; await _think(m, 2)      # выдержка считается сценарием, рисовать для неё нечего
		var t1 := Time.get_ticks_msec(); cam.cull_mask = cm; e.sun.shadow_enabled = true; vp.scaling_3d_scale = full; if int(a.get("cull", "1")) > 0: ShotCull.on(m, cam)
		if OS.get_environment("KADR") == "1" and _new_pipes(m):      # своя сборка движка: сначала мелкий кадр — все нужные конвейеры собираются разом в четыре потока
			OS.set_environment("KADR_SKIP", "1"); await RenderingServer.frame_post_draw; OS.set_environment("KADR_SKIP", "0"); lap("заказ")
		for i in int(a.get("frames", "1")): await RenderingServer.frame_post_draw
		lap("кадр"); mem("кадр снят"); vp.get_texture().get_image().save_png("%s/%s.png" % [dir, k[0]])
		ShotCull.off(m, cam); lap("запись"); print("СТАДИИ, с: ", ", ".join(_tl))
		if a.has("hdr"):      # тот же кадр до тонирования, линейный свет ×0,02 — по нему подбирается тон без пересъёмки
			var ev: Environment = e.env; var keep := [ev.tonemap_mode, ev.tonemap_exposure, ev.adjustment_enabled, vp.use_hdr_2d]; e.tone_hold = true; ev.tonemap_mode = Environment.TONE_MAPPER_LINEAR; ev.tonemap_exposure = 0.02; ev.adjustment_enabled = false; vp.use_hdr_2d = true
			for i in 2: await RenderingServer.frame_post_draw
			var hi := vp.get_texture().get_image(); if hi.get_width() > 1920: hi.convert(Image.FORMAT_RGBAF); hi.resize(1920, 1080, Image.INTERPOLATE_BILINEAR)
			hi.save_exr("%s/%s.exr" % [dir, k[0]]); print("СВЕТ ", k[0], " экспозиция ", keep[1], " формат ", hi.get_format())
			ev.tonemap_mode = keep[0]; ev.tonemap_exposure = keep[1]; ev.adjustment_enabled = keep[2]; vp.use_hdr_2d = keep[3]; e.tone_hold = false
		if a.has("raydbg"):      # отладка лучей: что видит стекло
			var G0: ShaderMaterial = null; for k2 in CarLook._gl: if str(k2).begins_with("cg|(0.62"): G0 = CarLook._gl[k2]; break
			if G0 == null: print("СТЁКЛА ", CarLook._gl.keys()); G0 = TexLib.car_glass(Color(0.62, 0.71, 0.69), 0.30)
			var src: String = G0.shader.code; var at := src.find("vec4 rf = d2 < 180.0")
			for q: Array in [["rf", "vec3(rf.rgb * 0.3)"], ["a", "vec3(rf.a, 0.0, 0.0)"], ["t", "vec3(dt < 0.0 ? 0.0 : dt * 0.2, dt < 0.0 ? 1.0 : 0.0, float(mm) * 0.002)"], ["em", "rtf(rt_mat, mm * 3 + 1).rgb"], ["col", "rtf(rt_mat, mm * 3).rgb"], ["luch", "rd * 0.5 + 0.5"]]:
				G0.shader.code = src.substr(0, at) + "vec4 rf = rt_reflect((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, rn_, rd); int tt, mm; vec2 hh; vec3 a_, b_, c_; float dt = rt_cast((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz + rn_ * 0.012, rd, 600.0, false, tt, hh, mm, a_, b_, c_); ALBEDO = vec3(0.0); SPECULAR = 0.0; EMISSION = %s; ALPHA = 1.0; }" % q[1]
				for i in 2: await RenderingServer.frame_post_draw
				vp.get_texture().get_image().save_png("%s/%s_%s.png" % [dir, k[0], q[0]]); print("ЛУЧ ", q[0], " ", Time.get_ticks_msec() - t1)
			G0.shader.code = src
		if a.has("probe"): await ShadowProbe.run(m, dir, k[0])
		if a.has("weight"): load("res://scripts/dev/tri_count.gd").report(m, k[0])      # из чего складывается вес кадра
		print("КАДР ", k[0], " t ", snappedf(e.temp, 0.1), "°, снег ", SF.hs, " сугроб до ", Array(SF.map).max(), " ветер ", snappedf(W.now.length(), 0.1), " экспозиция ", snappedf(e._ex, 0.01), " ", Time.get_ticks_msec() - t0, " мс, сам кадр ", Time.get_ticks_msec() - t1, ", граней ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
		while a.has("watch") and (Q.is_empty() or FileAccess.file_exists(dir + "/cmd.txt")):      # команды принимаются и между кадрами; «go» — продолжить очередь
			var N0 := await _watch(m, dir)
			if N0.is_empty(): print("КОНЕЦ СЪЁМКИ"); OS.kill(OS.get_process_id()); return
			Q = N0.filter(func(q): return q != "go") + Q
	print("КОНЕЦ СЪЁМКИ"); OS.kill(OS.get_process_id())
## дать сценариям игры n тактов, ничего не рисуя
static func _think(m, n: int) -> void:
	var was: bool = RenderingServer.render_loop_enabled; RenderingServer.render_loop_enabled = false
	for i in n: await m.get_tree().process_frame
	RenderingServer.render_loop_enabled = was
## есть ли в кадре шейдеры или виды сеток, которых ещё не рисовали: только тогда нужен проход-заказ конвейеров
static var _pipes := {}
static func _new_pipes(m) -> bool:
	var n0 := _pipes.size(); var B: int = ShotCull.CAM | ShotCull.CAST | ShotCull.LC
	for e: Array in ShotCull.L:
		if not is_instance_valid(e[0]) or (e[0].layers & B) == 0: continue
		var g: GeometryInstance3D = e[0]; var me: Mesh = null; var mu := 0
		if g is MeshInstance3D: me = g.mesh
		elif g is MultiMeshInstance3D and g.multimesh != null: me = g.multimesh.mesh; mu = 1 + int(g.multimesh.use_colors) + 2 * int(g.multimesh.use_custom_data)
		if me == null: continue
		for i in me.get_surface_count():
			var mt: Material = g.material_override
			if mt == null and mu == 0: mt = (g as MeshInstance3D).get_active_material(i)
			if mt == null: mt = me.surface_get_material(i)
			var sh: Variant = 0
			if mt is ShaderMaterial: sh = mt.shader.get_rid() if mt.shader != null else RID()
			elif mt is BaseMaterial3D: sh = [mt.transparency, mt.cull_mode, mt.shading_mode, mt.normal_enabled, mt.emission_enabled, mt.clearcoat_enabled, mt.billboard_mode, mt.vertex_color_use_as_albedo, mt.texture_filter, mt.albedo_texture != null, mt.no_depth_test, mt.blend_mode]
			_pipes[[sh, (me as ArrayMesh).surface_get_format(i) if me is ArrayMesh else me.get_class(), mu, me.surface_get_primitive_type(i) if me is ArrayMesh else 0, g.material_overlay != null, signf(g.global_transform.basis.determinant()), (int(e[0].layers) & B)]] = true
	return _pipes.size() > n0
