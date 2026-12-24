class_name DumpFilm
extends RefCounted
## Съёмка разгрузки HD785-7 в самой игре (--shot=none --newgame --dumpfilm=папка [--clip=1|2|3|0] [--fillrocks] [--dry]).
## Одна непрерывная физическая сцена: машина едет сама (двигатель, тормоза, подвеска), кузов поднимает HoistDrive, порода — RockLoad.
## Клипы — разные камеры одной и той же сцены. Кадры пишутся в папку по номерам; --dry — без картинки, только ход физики.

const FPS := 24

static func seg(m, a: Vector3) -> Vector3: a.y = m.ground_at(a.x, a.z); return a

## Замер: сколько секунд стоит в кадре каждая часть картинки (по 2 кадра на вариант).
static func probe(m, t: HaulTruck, rocks: RockLoad, cam: Camera3D, c: Vector3, dir: String) -> void:
	var tree: SceneTree = m.get_tree(); var vp: Viewport = m.get_viewport(); var env: Environment = (m.find_children("*", "WorldEnvironment", true, false)[0] as WorldEnvironment).environment; var sun: DirectionalLight3D = null
	for l in m.find_children("*", "DirectionalLight3D", true, false): if l.shadow_enabled: sun = l
	t.freeze = true; vp.disable_3d = false; cam.fov = 15.0; cam.look_at_from_position(c, t.global_position + Vector3(0, 2.4, 0), Vector3.UP); print("msaa ", vp.msaa_3d, " taa ", vp.use_taa, " sdfgi ", env.sdfgi_enabled, " ssr ", env.ssr_enabled, " ssil ", env.ssil_enabled, " fog ", env.volumetric_fog_enabled)
	var vis: Node3D = t.get_node("Visual")
	var V := [["полный", func(_o): pass], ["без SSR", func(o): env.ssr_enabled = not o], ["без SSIL", func(o): env.ssil_enabled = not o], ["без SSAO", func(o): env.ssao_enabled = not o], ["без SDFGI", func(o): env.sdfgi_enabled = not o and env.sdfgi_enabled], ["MSAA 2", func(o): vp.msaa_3d = Viewport.MSAA_2X if o else Viewport.MSAA_4X],
		["атлас 4096, мягкие LOW", func(o): RenderingServer.directional_shadow_atlas_set_size(4096 if o else 8192, true); RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_LOW if o else RenderingServer.SHADOW_QUALITY_SOFT_ULTRA)],
		["без теней", func(o): sun.shadow_enabled = not o], ["без машины", func(o): vis.visible = not o], ["без камней", func(o): rocks.visible = not o]]
	for v in V:
		v[1].call(true); await RenderingServer.frame_post_draw; await RenderingServer.frame_post_draw; var t0 := Time.get_ticks_msec(); await RenderingServer.frame_post_draw; print("ЗАМЕР ", v[0], ": ", (Time.get_ticks_msec() - t0) / 1000.0, " с, примитивов ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), " вызовов ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))
		vp.get_texture().get_image().save_jpg("%s/probe_%d.jpg" % [dir, V.find(v)], 0.95); v[1].call(false)

static func run(m, dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir); var a: Dictionary = m.args; var dry: bool = a.has("dry"); var clip := int(a.get("clip", "0")); var tree: SceneTree = m.get_tree()
	Engine.physics_ticks_per_second = 120; Engine.max_physics_steps_per_frame = 24
	m.hud.visible = false; m.rig.set_process(false); m.rig.set_physics_process(false); var cam: Camera3D = m.rig.cam; cam.near = 0.15; var vp: Viewport = m.get_viewport(); vp.disable_3d = true; vp.msaa_3d = Viewport.MSAA_2X; vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA      # 4x на программном рендере вдвое дольше
	for v in m.vehicles: if v is Node: v.process_mode = Node.PROCESS_MODE_DISABLED               # остальная техника на съёмке стоит
	var sp: Dictionary = {}
	for v in m.vehicles: if v is HaulTruck and sp.is_empty(): sp = v.spec; v.visible = false; v.global_position.y -= 400.0
	var t := HaulTruck.create(sp); m.add_child(t); Effects.apply_dirt(t, "haul"); t.node_id = "DT_2"
	for c in t.get_children(): if c is CollisionShape3D and (c.position.y > 2.9): c.disabled = true      # кузов — подвижное тело RockLoad, а не короб
	var site: Dictionary = m.mining.dump_spot(); var crest: float = m.mining.dump_crest_z(site.p.x); var stop := seg(m, Vector3(site.p.x, 0, crest + 10.2))
	print("ОТВАЛ место ", site.p, " бровка z ", crest, " остановка ", stop, " высоты к бровке ", range(0, 16, 2).map(func(k): return snappedf(m.ground_at(stop.x, stop.z - k), 0.01)))
	var rocks := RockLoad.new(); m.add_child(rocks); rocks.setup(t)
	var h := HoistDrive.new(t, rocks); var log_t := [0.0]
	var hold := [false]                                     # стоянку держит HaulDrive.hold()
	var tick := func() -> void:
		t._park_t = 0.0; h.step(1.0 / 120.0)
		if h.th > 0.035 and rocks._lm > 0.0: rocks.grip(false); rocks.unlock()
		t.cyls.map(func(c): c.update())
	tree.physics_frame.connect(tick); DustClouds.get_me().extra = [t]; var so: Soiling = t.get_node_or_null("Soiling"); if so != null: so.age(float(a.get("hours", "6")))
	if a.has("fillrocks"):
		t.freeze = true; t.global_transform = TruckShots.stand(m, Vector2(stop.x, stop.z), 0.0); tree.physics_frame.disconnect(tick); await rocks.fill(true); tree.quit(); return
	var frame := [0]
	var shoot := func(sec: float, name: String, aim: Callable) -> void:
		var n := int(sec * FPS); vp.disable_3d = dry; var t0 := Time.get_ticks_msec(); rocks.hit_kg = 0.0; rocks.hit_n = 0
		var csv := FileAccess.open("%s/%s.csv" % [dir, name], FileAccess.WRITE); csv.store_line("t;rpm;speed;valve;p_mpa;hit_kg;hit_n;in_body_kg;angle")      # ход физики по кадрам — для звука
		for i in n:
			aim.call(float(i) / FPS)
			if dry: await tree.process_frame
			else: await RenderingServer.frame_post_draw; vp.get_texture().get_image().save_jpg("%s/%s_%04d.jpg" % [dir, name, i], 0.96)
			csv.store_line("%.4f;%.1f;%.3f;%.3f;%.3f;%.1f;%d;%.0f;%.2f" % [float(i) / FPS, t.rpm, t.speed(), h.valve, h.p / 1e6, rocks.hit_kg, rocks.hit_n, t.load_t * 1000.0, rad_to_deg(h.th)]); rocks.hit_kg = 0.0; rocks.hit_n = 0
			if i % 12 == 0: var s: Dictionary = rocks.state(); print("%s %5.2f с | скорость %.2f м/с | угол %.1f° | давление %.1f МПа | в кузове %.1f т | ход подвески %s | ударов %d | тангаж %.1f° | z %.2f | вне кузова %s | %.1f с на кадр" % [name, float(i) / FPS, t.speed(), rad_to_deg(h.th), h.p / 1e6, s.kg / 1000.0, str(t.wheels.map(func(w): return snappedf(w.position.y, 0.01))), rocks.impacts, rad_to_deg(asin(t.fwd().y)), t.global_position.z, str(rocks.lost()), (Time.get_ticks_msec() - t0) / 1000.0 / (i + 1)])
		vp.disable_3d = true
	var wait := func(sec: float) -> void: for i in int(sec * FPS): await tree.process_frame
	# --- 1. гружёная машина идёт по отвалу к месту разгрузки ---
	if clip in [0, 1]:
		var path: Array = m.roads.build_route(m.roads.find_path("DR_C0", "DT_2")); var pts: Array = path.map(func(q): return q.p); print("маршрут ", pts.size(), " точек ", pts.slice(0, 3), " … ", pts.slice(-3))
		var i0 := int(float(a.get("from", "0.35")) * pts.size()); var p0: Vector3 = pts[i0]; var p1: Vector3 = pts[mini(i0 + 3, pts.size() - 1)]; var yaw := atan2(p1.x - p0.x, p1.z - p0.z)
		t.global_transform = TruckShots.stand(m, Vector2(p0.x, p0.z), yaw); t.linear_velocity = Vector3.ZERO; rocks.dust_on = false; await tree.physics_frame; await tree.physics_frame; rocks.fill(); await wait.call(2.0)
		t.set_route(path.slice(i0 + 1), false, 8.0); await wait.call(7.0); print("ход: ", t.global_position, " ", t.speed(), " м/с")
		var f := t.fwd(); var right := Vector3(-f.z, 0, f.x); var c := t.global_position + f * 52.0 + right * 9.0; c.y = m.ground_at(c.x, c.z) + 1.9
		print("водитель: ", t.cab_driver, " ", [t.cab_driver.position, t.cab_driver.visible, t.cab_driver.is_processing(), t.cab_driver.seat, t.cab_driver.process_mode] if t.cab_driver != null else "нет")
		for w in m.find_children("*", "", true, false): if w is Node3D and w.get("seat") is Dictionary and (w as Node3D).global_position.distance_to(t.global_position) < 6.0: print("человек у машины: ", w.get_path(), " ", t.to_local(w.global_position), " ", w.is_visible_in_tree(), " ", w.is_processing())
		if a.has("probe"): await probe(m, t, rocks, cam, c, dir); tree.quit(); return
		await shoot.call(float(a.get("sec", "10")), "clip1", func(_s): var q := t.global_position + Vector3(0, 2.4, 0); cam.fov = clampf(rad_to_deg(2.0 * atan(5.2 / maxf(12.0, c.distance_to(q)))), 14.0, 50.0); cam.look_at_from_position(c, q, Vector3.UP))
	# --- 8. пустой и гружёный на ровной площадке и подъёме 10 %: разгон, тормозной путь, крен, осадка, шины ---
	if clip == 8:
		tree.physics_frame.disconnect(tick); rocks.queue_free(); t.hd.ext_mass = false; tree.physics_frame.connect(func() -> void: t._park_t = 0.0; t._rescue_chk = -1.0e9; t._wd_t = 0.0); var o := Vector3(0, 600, 0)
		for q in [[Vector3(400, 2, 6000), Vector3(0, -1, 0), 0.0], [Vector3(60, 2, 2000), Vector3(300, 99.0, 0), -atan(0.10)]]:
			var sb := StaticBody3D.new(); var cs := CollisionShape3D.new(); var bx := BoxShape3D.new(); bx.size = q[0]; cs.shape = bx; sb.add_child(cs); m.add_child(sb); sb.global_transform = Transform3D(Basis(Vector3.RIGHT, q[2]), o + q[1])
		var go := func(x: float, z: float, y: float, tilt: float) -> void: t.set_route([], false); t.freeze = false; t.linear_velocity = Vector3.ZERO; t.angular_velocity = Vector3.ZERO; t.global_transform = Transform3D(Basis(Vector3.RIGHT, tilt), o + Vector3(x, y, z)); t.hd.gear = 1; await wait.call(3.0)
		var rt := func(pts: Array) -> Array: return pts.map(func(p): return {"p": p, "node": "", "edge": null, "seg": 0})
		for load_ in [0.0, 91.7]:
			t.load_t = load_; t.hd.masses(); await go.call(0.0, -2900.0, 0.2, 0.0); var nm := "ПУСТОЙ  " if load_ == 0.0 else "ГРУЖЁНЫЙ"
			print("ФИЗИКА ", nm, " масса ", t.mass, " ц.т. ", t.center_of_mass, " | ось z ", t.wheels.map(func(w): return snappedf(w.position.y, 0.001)), " прогиб шин мм ", Array(t.hd.tyre).map(func(x): return int(x * 1000)), " перед/зад т ", snappedf(t.hd.front_load() / 9810, 0.1), "/", snappedf(t.hd.rear_load() / 9810, 0.1), " высота ", snappedf(t.global_position.y - o.y, 0.003), " тангаж ", snappedf(rad_to_deg(asin(t.fwd().y)), 0.01))
			var ds := PhysicsServer3D.body_get_direct_state(t.get_rid()); print("  состояние: g ", ds.total_gravity, " 1/m ", 1.0 / ds.inverse_mass, " пост. сила ", t.constant_force, " ", t.constant_torque, " ц.т. ", ds.center_of_mass_local, " такт ", ds.step, " wheel k ", t.wheels.map(func(w): return snappedf(w.suspension_stiffness, 0.01)), " тормоз ", t.brake, " тяга ", t.engine_force, " заморозка ", t.freeze, " столкн. ", t.get_contact_count(), " дет. тела ", t.find_children("*", "PhysicsBody3D", true, false).map(func(b): return b.name))
			for k in 3: await wait.call(0.5); print("  ось: ", t.wheels.map(func(w): return [snappedf(w.global_position.y - o.y, 0.001), snappedf(w.wheel_radius, 0.001), snappedf(w.get_contact_point().y - o.y, 0.001), snappedf(w.wheel_rest_length, 0.001)]), " v ", t.linear_velocity, " y ", t.global_position.y - o.y)
			t.max_speed = 18.0; t.set_route(rt.call([o + Vector3(0, 0, 2900)]), false); var tm := 0.0; var out := []; var marks := [10.0, 20.0, 30.0, 40.0, 50.0]; var pk := 0.0
			while tm < (0.01 if "--stat" in OS.get_cmdline_user_args() else 120.0) and not marks.is_empty():
				await tree.physics_frame; tm += 1.0 / 120.0; pk = maxf(pk, t.hd.load_k)
				if t.speed() * 3.6 >= marks[0]: out.append("%d км/ч %.1f с (F%d, %d об/мин)" % [int(marks[0]), tm, t.hd.gear, int(t.hd.rpm)]); marks.pop_front()
			print("ФИЗИКА ", nm, " разгон: ", out, " загрузка двигателя до ", snappedf(pk, 0.01))
			await go.call(0.0, -2900.0, 0.2, 0.0); t.set_route(rt.call([o + Vector3(0, 0, 2900)]), false); t.route_limit = 8.333; tm = 0.0
			while t.speed() < 8.25 and tm < 80.0: await tree.physics_frame; tm += 1.0 / 120.0
			var z0 := t.global_position.z; t.hd.panic = true; tm = 0.0; var pt := 0.0; var a_mx := 0.0; var vp0 := t.speed()
			while t.speed() > 0.7 and tm < 30.0: await tree.physics_frame; tm += 1.0 / 120.0; pt = maxf(pt, rad_to_deg(-asin(t.fwd().y))); a_mx = maxf(a_mx, (vp0 - t.speed()) * 120.0) if tm > 0.6 else 0.0; vp0 = t.speed()
			t.hd.panic = false; print("ФИЗИКА ", nm, " тормозной путь с 30 км/ч: ", snappedf(t.global_position.z - z0, 0.1), " м, ", snappedf(tm, 0.01), " с, клевок ", snappedf(pt, 0.01), "°, замедление до ", snappedf(a_mx, 0.01))
			await go.call(0.0, -2900.0, 0.2, 0.0); var c := t.global_position + Vector3(26, 0, 40); var pts := [t.global_position + Vector3(0, 0, 40)]; for k in 60: var an := PI - k * 0.12; pts.append(c + Vector3(cos(an) * 26.0, 0, sin(an) * 26.0))
			t.set_route(rt.call(pts), false, 6.0); var rl := 0.0; var vm := 0.0; tm = 0.0; var ay := 0.0
			while tm < 32.0: await tree.physics_frame; tm += 1.0 / 120.0; if tm > 12.0: rl = maxf(rl, absf(rad_to_deg(asin(t.global_transform.basis.x.normalized().y)))); vm = maxf(vm, t.speed()); ay = maxf(ay, absf(t.angular_velocity.y * t.speed()))
			print("ФИЗИКА ", nm, " поворот R 26 м: крен ", snappedf(rl, 0.01), "°, скорость ", snappedf(vm * 3.6, 0.1), " км/ч, боковое ", snappedf(ay, 0.01), " м/с²")
			await go.call(300.0, -900.0, 100.0 - 90.0 + 0.6, -atan(0.10)); t.set_route(rt.call([o + Vector3(300, 100.0 + 95.0, 950)]), false); tm = 0.0; var os := []
			while tm < 60.0: await tree.physics_frame; tm += 1.0 / 120.0; if fmod(tm, 15.0) < 1.0 / 120.0: os.append("%d с: %.1f км/ч F%d загрузка %.2f масло %.0f°" % [int(tm), t.speed() * 3.6, t.hd.gear, t.hd.load_k, t.hd.oil])
			print("ФИЗИКА ", nm, " подъём 10 %: ", os)
	# --- 9. проверка удержания груза: обычный ход, торможение, поворот ---
	if clip == 9:
		var path: Array = m.roads.build_route(m.roads.find_path("DR_C0", "DT_2")); var i0 := int(0.2 * path.size()); var p0: Vector3 = path[i0].p; var p1: Vector3 = path[i0 + 3].p
		t.global_transform = TruckShots.stand(m, Vector2(p0.x, p0.z), atan2(p1.x - p0.x, p1.z - p0.z)); t.linear_velocity = Vector3.ZERO; await tree.physics_frame; await tree.physics_frame; rocks.fill(); await wait.call(2.0); print("УДЕРЖАНИЕ укладка: ", rocks.state().kg, " вне ", rocks.lost())
		t.set_route(path.slice(i0 + 1), false, 8.0)
		for k in 8: await wait.call(5.0); print("УДЕРЖАНИЕ ход ", (k + 1) * 5, " с: скорость ", snappedf(t.speed(), 0.01), " в кузове ", snappedf(rocks.state().kg / 1000.0, 0.01), " выпало ", rocks.lost())
		var v0: float = t.speed(); hold[0] = false; t.set_route([], false); t.is_arrived = true
		for k in 6: t.linear_velocity = t.linear_velocity.limit_length(maxf(0.0, v0 * (1.0 - k / 5.0))); await wait.call(0.1)
		await wait.call(2.0); print("УДЕРЖАНИЕ резкий стоп с ", snappedf(v0, 0.1), " м/с за 0,5 с: выпало ", rocks.lost())
	# --- 2, 3. задним ходом к бровке, стоп, подъём кузова, сход породы ---
	if clip in [0, 2, 3, 5]:                                    # 5 — клипы 2 и 3 подряд одной сценой
		var back := seg(m, stop + Vector3(0, 0, 14.0)); rocks.dust_on = false; t.set_route([], false); t.linear_velocity = Vector3.ZERO; t.global_transform = TruckShots.stand(m, Vector2(back.x, back.z), 0.0)
		await tree.physics_frame; await tree.physics_frame; rocks.fill(); for k in 8: await wait.call(0.25); print("  после укладки ", (k + 1) * 0.25, " с: ", snappedf(rocks.state().kg / 1000.0, 0.1), " т, машина ", t.global_position, " тангаж ", snappedf(rad_to_deg(asin(t.fwd().y)), 0.1), " кузов ", rocks.tray.global_position - t.body_pivot.global_position)
		t.set_route([{"p": stop, "node": "", "edge": null, "seg": 0}], true, 2.0)
		for i in 24 * 25: await tree.process_frame; if t.is_arrived and absf(t.speed()) < 0.05: break
		hold[0] = true; print("стоп у бровки: ", t.global_position, " до бровки ", snappedf(t.global_position.z - 5.3 - crest, 0.01), " м от заднего края кузова; в кузове ", rocks.state().kg); await wait.call(1.0)
		rocks.dust_on = true; h.cmd = 1.0; var o := t.global_position
		var c2 := o + Vector3(19.5, 0, -11.0); c2.y = o.y + 6.4
		var a2 := func(s: float): cam.fov = 41.0; cam.look_at_from_position(c2 + Vector3(-0.12 * s, 0.05 * s, 0.1 * s), o + Vector3(0, 3.1 + 0.12 * s, -1.9), Vector3.UP)
		var away := [false]; tree.physics_frame.connect(func() -> void:      # порода пошла — водитель с поднимающимся кузовом трогается вперёд, чтобы куча не подпёрла задний свес
			if h.th > float(a.get("away", "0.70")) and not away[0]: away[0] = true; t.set_route([{"p": seg(m, o + Vector3(0, 0, float(a.get("awaym", "10")))), "node": "", "edge": null, "seg": 0}], false, float(a.get("awayv", "0.9"))))
		if clip == 3: await wait.call(10.0)
		else: await shoot.call(float(a.get("sec", "10")), "clip2", a2)
		var c3 := o + Vector3(-12.5, 0, -14.0); c3.y = o.y + 1.7
		var a3 := func(s: float): h.cmd = -1.0 if s > 6.2 else 1.0; cam.fov = 44.0; cam.look_at_from_position(c3 + Vector3(0.1 * s, 0.04 * s, 0), o + Vector3(0, 2.7, -6.2), Vector3.UP)
		if clip != 2: await shoot.call(float(a.get("sec", "10")), "clip3", a3)
	print("КОНЕЦ СЪЁМКИ"); tree.quit()
