extends Node3D
## Стенд машины: ровная площадка, солнце, небо — кадр за секунды, без мира. --aux=вид,x,z,курс;… (DemoFleet) --views=имя:вид;… --out=папка --extest=1 — проверка экскаватора числами
class Flat:
	func height_at(_x: float, _z: float) -> float: return 0.0
class Env:
	var daylight := 1.0
	var ground_wet := 0.0
	var wind := Vector3.ZERO
	var weather := "clear"
	var temp := 20.0
	var snow_cover := 0.0
class Fx:
	func dust(_p: Vector3, _n := 10, _s := 1.0) -> void: pass
class Pile extends Node3D:
	var prof: Callable
	var tonnes := 9000.0
	func height(x: float, z: float) -> float: return maxf(0.0, prof.call(x, z))
	func take(t: float) -> float: return t
var terrain := Flat.new(); var env_ctrl := Env.new(); var fx := Fx.new(); var vehicles: Array = []; var roads = null; var audio = null; var args := {}
func arg(k: String, d := "") -> String:
	for a in OS.get_cmdline_user_args(): if a.begins_with("--" + k + "="): return a.substr(k.length() + 3)
	return d
func ground_at(_x: float, _z: float) -> float: return 0.0
func _ready() -> void:
	G.world = self; if arg("dirt") == "": args["nodirt"] = 1
	var sun := DirectionalLight3D.new(); sun.rotation = Vector3(deg_to_rad(-float(arg("sh", "46"))), deg_to_rad(float(arg("sa", "35"))), 0); sun.light_energy = 2.4; sun.light_color = Color(1.0, 0.965, 0.90); sun.shadow_enabled = true; sun.directional_shadow_max_distance = 60.0; add_child(sun)
	var we := WorldEnvironment.new(); var e := Environment.new(); e.background_mode = Environment.BG_SKY; e.sky = Sky.new(); var ps := ProceduralSkyMaterial.new(); ps.sky_top_color = Color(0.20, 0.36, 0.62); ps.sky_horizon_color = Color(0.66, 0.74, 0.82); ps.ground_horizon_color = Color(0.52, 0.49, 0.44); ps.ground_bottom_color = Color(0.36, 0.33, 0.29); e.sky.sky_material = ps
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC; e.ssao_enabled = true; e.ssao_radius = 0.6; we.environment = e; add_child(we)
	var g := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(300, 300); g.mesh = pm; var gm := StandardMaterial3D.new(); gm.albedo_color = Color(0.46, 0.42, 0.36); gm.roughness = 0.95; g.material_override = gm; add_child(g)
	if arg("prim") != "": _prim(); OS.kill(OS.get_process_id()); return
	if arg("wheel") != "": await _wheels(); OS.kill(OS.get_process_id()); return
	DemoFleet.put(self, arg("aux", "excavator,0,0,0"))
	if arg("extest") != "": await _extest(DemoFleet.list[0]); OS.kill(OS.get_process_id()); return
	if arg("decals") != "": await _decals(); OS.kill(OS.get_process_id()); return
	if arg("probe") != "": _probe(arg("probe")); OS.kill(OS.get_process_id()); return
	var cam := Camera3D.new(); add_child(cam); cam.current = true; cam.far = 400.0; var out := arg("out", "/tmp"); DirAccess.make_dir_recursive_absolute(out); get_viewport().msaa_3d = Viewport.MSAA_4X
	for vs in arg("views").split(";", false):
		var kv := vs.split(":"); var V := DemoFleet.view(self, kv[1].split(",")); cam.global_transform = V[0]; cam.fov = V[1]; cam.near = V[2]
		for i in 3: await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/%s.png" % [out, kv[0]]); print("КАДР ", kv[0], " ", Time.get_ticks_msec())
	OS.kill(OS.get_process_id())

func _box(x: Node3D) -> AABB:
	var bb := AABB(); var I := x.global_transform.affine_inverse()
	for m: MeshInstance3D in x.find_children("*", "MeshInstance3D", true, false):
		if m.mesh == null or not m.is_visible_in_tree(): continue
		var T := I * m.global_transform
		for sf in m.mesh.get_surface_count(): for v: Vector3 in m.mesh.surface_get_arrays(sf)[Mesh.ARRAY_VERTEX]:
			var p := T * v; if bb.size == Vector3.ZERO and bb.position == Vector3.ZERO: bb = AABB(p, Vector3.ONE * 1e-5)
			else: bb = bb.expand(p)
	return bb
static func f3(v: Vector3) -> String: return "(%.3f %.3f %.3f)" % [v.x, v.y, v.z]
func _extest(x: Excavator) -> void:
	x.upper.rotation.y = 0.0; Pc1250.pose(x, Pc1250.A0, Pc1250.S0, Pc1250.K0); for c in x.cyls: c.update()
	var b := _box(x); print("ТРАНСПОРТ углы ", f3(x.ang), " габарит x %.3f…%.3f y %.3f…%.3f z %.3f…%.3f" % [b.position.x, b.end.x, b.position.y, b.end.y, b.position.z, b.end.z]); print("  зуб ", f3(x.global_transform.affine_inverse() * (x.bucket.global_transform * (Pc1250.TT - Pc1250.T0))), " чертёж ", f3(Pc1250.TT), " рычаг ", snappedf(rad_to_deg(x.rocker.rotation.x), 0.01), " тяга ", snappedf(rad_to_deg(x.tie.rotation.x), 0.01))
	for n: String in x.parts: var q := _box(x.parts[n]); print("  узел %-8s x %.3f…%.3f y %.3f…%.3f z %.3f…%.3f" % [n, q.position.x, q.end.x, q.position.y, q.end.y, q.position.z, q.end.z])
	var L := {0: Vector2(99, 0), 1: Vector2(99, 0), 4: Vector2(99, 0)}; var er := 0.0
	for bi in 12: for si in 12: for ki in 16:
		var b0 := lerpf(-40.0, 53.0, bi / 11.0); var s0 := b0 + lerpf(-135.0, -28.0, si / 11.0); Pc1250.pose(x, b0, s0, s0 + lerpf(-145.0, 3.0, ki / 15.0))
		for i: int in L: var r = x.cyls[i]; var d: float = r._at(r.pa, r.a).distance_to(r._at(r.pb, r.b)); L[i] = Vector2(minf(L[i].x, d), maxf(L[i].y, d))
		er = maxf(er, absf((x.stick.transform.basis.inverse() * Vector3.ZERO).length())); var lk: Vector3 = x.bucket.transform * (Pc1250.LK - Pc1250.T0); er = maxf(er, absf((x.tie.transform * (Pc1250.LK - Pc1250.LJ)).distance_to(lk)))
	print("ДЛИНЫ цилиндров: стрела %.3f…%.3f (паспорт 3.550…5.940), ковш %.3f…%.3f (2.907…4.857), рукоять %.3f…%.3f (3.700…6.135); тяга мимо пальца %.4f м" % [L[0].x, L[0].y, L[1].x, L[1].y, L[4].x, L[4].y, er])
	for m: MeshInstance3D in x.find_children("*", "MeshInstance3D", true, false):      # грани, вывернутые относительно своих нормалей
		if not m.mesh is ArrayMesh: continue
		for sf in m.mesh.get_surface_count():
			var A: Array = m.mesh.surface_get_arrays(sf); var V: PackedVector3Array = A[Mesh.ARRAY_VERTEX]; var N: PackedVector3Array = A[Mesh.ARRAY_NORMAL]; var I = A[Mesh.ARRAY_INDEX]; var bad := 0; var n := int((I.size() if I != null and I.size() > 0 else V.size()) / 3.0)
			for t in n: var i0: int = I[t * 3] if I != null and I.size() > 0 else t * 3; var i1: int = I[t * 3 + 1] if I != null and I.size() > 0 else t * 3 + 1; var i2: int = I[t * 3 + 2] if I != null and I.size() > 0 else t * 3 + 2; if (V[i1] - V[i0]).cross(V[i2] - V[i0]).dot(N[i0] + N[i1] + N[i2]) > 1e-9: bad += 1
			if bad > n * 0.01 and bad > 4: print("  ВЫВЕРНУТО ", m.name, " поверхность ", sf, " граней ", bad, " из ", n)
	# рабочий цикл у модели развала: зуб и нижняя точка ковша по времени
	RockHeap._noise(); var P := Pile.new(); add_child(P); P.prof = RockHeap.muck(Vector3(0, 0, 14), Vector3(0, 0, 1), Vector3(-1, 0, 0), float(arg("k", "0.9")), 7.0); x.face = {"pile": P, "material": "ore", "f": Vector3(0, 0, 1), "spot": Vector3(-9.8, 0, -1), "queue": [], "loading": null}
	var tr := {"load_mi": Node3D.new(), "load_t": 40.0}; add_child(tr.load_mi); tr.load_mi.global_position = Vector3(-9.8, 4.0, -2.4); print("ПОДОШВА ", x._toe(0.0), " ", x._toe(0.3), " высота на +4: ", x._pile_h(x._toe(0.0) + 4.0, 0.0))
	x.advance(true); print("ПОДЪЕЗД ", x.creep, " место ", f3(x.global_position), " подошва ", x._toe(0.0)); Engine.time_scale = 4.0; var done := [false]; _cycle(x, tr, done); var t0 := Time.get_ticks_msec(); var hull := _bk(x)
	while not done[0]:
		await get_tree().create_timer(0.4).timeout; var lo := 9.0; for v: Vector3 in hull: lo = minf(lo, (x.bucket.global_transform * v).y)
		var tt: Vector3 = x.global_transform.affine_inverse() * (x.bucket.global_transform * (Pc1250.TT - Pc1250.T0)); print("  %5.1f с  палец %.2f %.2f  ковш %.0f  зуб %.2f %.2f (порода %.2f)  низ ковша %.2f  углы %.0f %.0f  поворот %.0f°" % [(Time.get_ticks_msec() - t0) * 0.004, x.st.x, x.st.y, x.st.z, Vector2(tt.x, tt.z).length(), tt.y, x._pile_h(Vector2(tt.x, tt.z).length(), x.upper.rotation.y), lo, x.ang.x, x.ang.y, rad_to_deg(x.upper.rotation.y)])
class Trk extends Node3D:
	var load_mi: Node3D
	var load_t := 40.0
	var capacity := 91.0
	func add_load(t: float, _m: String) -> void: load_t += t; print("  ВЫСЫПАНО ", t)
func _cycle(x: Excavator, tr: Dictionary, done: Array) -> void:
	var T := Trk.new(); T.load_mi = tr.load_mi; add_child(T); for i in 2: await x.dig_once(); await x.dump_to(T)
	done[0] = true
func _bk(x: Excavator) -> PackedVector3Array:
	var R := PackedVector3Array(); for m: MeshInstance3D in x.bucket.get_children().filter(func(c: Node) -> bool: return c is MeshInstance3D and c.name != "load"): for sf in m.mesh.get_surface_count(): R.append_array(m.mesh.surface_get_arrays(sf)[Mesh.ARRAY_VERTEX])
	var o := PackedVector3Array(); for i in range(0, R.size(), 7): o.append(R[i])
	return o

## Примитивы MachineKit по одному: сколько граней вывернуто относительно нормалей и куда смотрит оболочка (знак объёма)
func _prim() -> void:
	var F := {
		"rbx": func(m): m.rbx("body", Vector3(1, 1, 1), Vector3.ZERO, 0.05), "cyl": func(m): m.cyl("body", Vector3.ZERO, Vector3(0, 0, 1), 0.2, 16), "turn": func(m): m.turn("body", Vector3.ZERO, Vector3(1, 0, 0), [Vector2(0, 0), Vector2(0.3, 0), Vector2(0.3, 0.2), Vector2(0, 0.2)], 24),
		"turn-": func(m): m.turn("body", Vector3.ZERO, Vector3(-1, 0, 0), [Vector2(0, 0), Vector2(0.3, 0), Vector2(0.3, 0.2), Vector2(0, 0.2)], 24), "ring": func(m): m.turn("body", Vector3.ZERO, Vector3(1, 0, 0), [Vector2(0.2, 0), Vector2(0.3, 0), Vector2(0.3, 0.2), Vector2(0.2, 0.2), Vector2(0.2, 0)], 24),
		"tb": func(m): m.tb("body", [Vector3.ZERO, Vector3(0, 1, 0)], 0.05, 8), "pan": func(m): m.pan("body", MachineKit.sheet(Vector3.ZERO, Vector3.RIGHT, Vector3.UP), MachineKit.rrect(0, 0, 1, 1, 0.1), [], 0.1), "panh": func(m): m.pan("body", MachineKit.sheet(Vector3.ZERO, Vector3.RIGHT, Vector3.UP), MachineKit.rrect(0, 0, 1, 1, 0.1), [MachineKit.rrect(0.3, 0.3, 0.6, 0.6, 0.05)], 0.1),
		"pan_s+": func(m): m.pan("body", Pc1250._x(1.0, 1.0), Pc1250._s(1.0, [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]), [], 0.1), "pan_s-": func(m): m.pan("body", Pc1250._x(-1.0, 1.0), Pc1250._s(-1.0, [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]), [], 0.1),
		"strip": func(m): m.strip("body", [Vector2(0, 0), Vector2(1, 0), Vector2(1.5, 0.5)], -0.5, 0.5, 0.05), "strip-": func(m): m.strip("body", [Vector2(0, 0), Vector2(1, 0), Vector2(1.5, 0.5)], -0.5, 0.5, -0.05), "strip_r": func(m): m.strip("body", [Vector2(1.5, 0.5), Vector2(1, 0), Vector2(0, 0)], -0.5, 0.5, 0.05),
		"tooth": func(m): m.loft("body", [Pc1250._rc(0, 0.1, 0.1, 0.4), Pc1250._rc(0, 0.09, 0.06, 0.6), Pc1250._rc(0, 0.07, 0.02, 0.8)]), "quad": func(m): m.quad("body", [Vector3(0, 0, 0), Vector3(1, 0, 0), Vector3(1, 1, 0), Vector3(0, 1, 0)]), "lamp": func(m): m.lamp(Vector3.ZERO, Vector3(0, 0, 1), 0.1), "bolts": func(m): m.bolts(Vector3.ZERO, Vector3(1, 0, 0), 0.2, 6, 0.02, 0.02), "seat": func(m): m.seat(Vector3.ZERO, 0.0, false), "stick": func(m): m.stick(Vector3.ZERO, Vector3.ZERO, 0.2), "bar": func(m): m.bar("body", Vector3.ZERO, Vector3(0, 0, 1), 0.1, 0.1), "bx": func(m): m.bx("body", Vector3.ONE, Vector3.ZERO), "glyph": func(m): m.pane(MachineKit.sheet(Vector3.ZERO, Vector3.RIGHT, Vector3.UP), MachineKit.rrect(0, 0, 1, 1, 0.1))}
	for n: String in F:
		var m := Pc1250.new(); m.mats(Color.WHITE, Color.BLACK); F[n].call(m); var mi := m.k.build(self); var ln := ""
		for sf in mi.mesh.get_surface_count():
			var A: Array = mi.mesh.surface_get_arrays(sf); var V: PackedVector3Array = A[Mesh.ARRAY_VERTEX]; var N: PackedVector3Array = A[Mesh.ARRAY_NORMAL]; var I = A[Mesh.ARRAY_INDEX]; var ix: PackedInt32Array = I if I != null and I.size() > 0 else PackedInt32Array(range(V.size())); var bad := 0; var vol := 0.0
			for t in ix.size() / 3: var a := V[ix[t * 3]]; var b := V[ix[t * 3 + 1]]; var c := V[ix[t * 3 + 2]]; vol -= a.dot(b.cross(c)) / 6.0; if (b - a).cross(c - a).dot(N[ix[t * 3]] + N[ix[t * 3 + 1]] + N[ix[t * 3 + 2]]) > 1e-9: bad += 1
			ln += " граней %d вывернуто %d объём %.5f;" % [ix.size() / 3, bad, vol]
		print("%-8s" % n, ln)
		if n == arg("prim"): var A: Array = mi.mesh.surface_get_arrays(0); print(A[Mesh.ARRAY_VERTEX], "\n", A[Mesh.ARRAY_INDEX])

## Колёса самосвала крупно: наружное заднее и переднее, боковина и три четверти
func _wheels() -> void:
	var n := 0; get_viewport().msaa_3d = Viewport.MSAA_4X; var out := arg("out", "/tmp"); DirAccess.make_dir_recursive_absolute(out)
	for nm: String in ["wheel_outer", "wheel_front"]:
		var w := TruckV2.part(nm); add_child(w); w.position = Vector3(0, 1.344, n * -3.4); w.rotation.y = 0.0; HaulTruck._tire_dress(w); w.set_instance_shader_parameter("soil", Vector4(0.25, 0.2, 0.0, 0.0)); w.set_instance_shader_parameter("soil_w", Vector4.ZERO); w.set_instance_shader_parameter("squash", 0.03); n += 1
	var cam := Camera3D.new(); add_child(cam); cam.current = true; cam.fov = 40.0; var i := 0
	for v: Array in [[Vector3(5.2, 1.5, 0.2), Vector3(0.3, 1.34, 0.0)], [Vector3(3.2, 1.9, 2.6), Vector3(0.2, 1.4, 0.0)], [Vector3(2.0, 2.5, 0.5), Vector3(0.36, 2.25, 0.0)], [Vector3(4.8, 1.6, -2.2), Vector3(0.2, 1.3, -3.4)]]:
		cam.look_at_from_position(v[0], v[1], Vector3.UP)
		for k in 3: await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/w%d.png" % [out, i]); i += 1; print("КАДР колесо ", i, " ", Time.get_ticks_msec())

## Проба борта: машина,сторона(±1),y,z,ширина;… — x поверхности по лучу поперёк машины в углах и центре знака ГРТ и узел, на который он попал
func _probe(spec: String) -> void:
	var T := {}
	for ds in spec.split(";", false):
		var q := ds.split(","); var u := DemoFleet.unit(self, q[0]); var sd := float(q[1]); var w := float(q[4]); var hh := w * 1960.0 / 2826.0; var I := u.global_transform.affine_inverse(); var s := "ПРОБА " + ds + ":"
		if not T.has(u):
			T[u] = []
			for m: MeshInstance3D in u.find_children("*", "MeshInstance3D", true, false):
				if m.mesh == null or not m.is_visible_in_tree() or m.has_meta("decal") or m.mesh is QuadMesh: continue
				var F := m.mesh.get_faces(); var X := I * m.global_transform; for i in F.size(): F[i] = X * F[i]
				T[u].append([m, F])
		for c: Vector2 in [Vector2(0, 0), Vector2(-0.5, -0.5), Vector2(0.5, -0.5), Vector2(0.5, 0.5), Vector2(-0.5, 0.5), Vector2(0, 0.5), Vector2(0, -0.5), Vector2(0.5, 0), Vector2(-0.5, 0)]:
			var o := Vector3(sd * 6.0, float(q[2]) + c.y * hh, float(q[3]) + c.x * w); var best := 0.0; var nm := "—"
			for e: Array in T[u]:
				var F: PackedVector3Array = e[1]
				for i in range(0, F.size(), 3):
					var a := F[i]; var b := F[i + 1]; var d := F[i + 2]
					if minf(a.y, minf(b.y, d.y)) > o.y or maxf(a.y, maxf(b.y, d.y)) < o.y or minf(a.z, minf(b.z, d.z)) > o.z or maxf(a.z, maxf(b.z, d.z)) < o.z: continue
					var r = Geometry3D.ray_intersects_triangle(o, Vector3(-sd, 0, 0), a, b, d)
					if r != null and sd * (r as Vector3).x > best: best = sd * (r as Vector3).x; nm = String((e[0] as Node).name) + "/" + String((e[0] as Node).get_parent().name)
			s += " %.4f" % best + ("[" + nm + "]" if c == Vector2.ZERO else "")
		print(s)

## Проверка надписей и знаков всех машин стенда: под каждой непрозрачной точкой должна быть панель (≤ 25 мм), перед ней ближе 0,25 м — ничего
func _decals() -> void:
	for u: Node3D in DemoFleet.list:
		var B: Array = []
		for m: MeshInstance3D in u.find_children("*", "MeshInstance3D", true, false):
			if m.mesh == null or m.has_meta("decal") or m.mesh is QuadMesh or String(m.name).contains("blade_ghost"): continue
			var sb := StaticBody3D.new(); var cs := CollisionShape3D.new(); var sh := m.mesh.create_trimesh_shape(); if sh == null: continue
			sh.backface_collision = true; cs.shape = sh; sb.add_child(cs); sb.collision_layer = 1 << 20; add_child(sb); sb.global_transform = m.global_transform; sb.set_meta("n", String(m.name)); B.append(sb)
		for i in 3: await get_tree().physics_frame
		var sp := get_world_3d().direct_space_state
		for m: MeshInstance3D in u.find_children("*", "MeshInstance3D", true, false):
			if not m.has_meta("decal") and not (m.mesh is QuadMesh): continue
			var mt := m.material_override as StandardMaterial3D; if mt == null or mt.albedo_texture == null: continue
			var im := mt.albedo_texture.get_image(); if im.is_compressed(): im.decompress()
			var A: Array = m.mesh.surface_get_arrays(0); var V: PackedVector3Array = A[Mesh.ARRAY_VERTEX]; var bb := AABB(V[0], Vector3.ZERO); for q in V: bb = bb.expand(q)
			var n := 0; var air := 0; var hid := 0; var who := {}; var X := m.global_transform; var z := X.basis.z.normalized(); var up := (im.get_used_rect() if im.detect_alpha() != Image.ALPHA_NONE else Rect2i(0, 0, im.get_width(), im.get_height()))
			for j in 13: for i in 41:
				var px := Vector2i(up.position.x + int((up.size.x - 1) * i / 40.0), up.position.y + int((up.size.y - 1) * j / 12.0)); if im.get_pixelv(px).a < 0.5: continue
				var o := X * Vector3(bb.position.x + bb.size.x * px.x / im.get_width(), bb.end.y - bb.size.y * px.y / im.get_height(), bb.get_center().z); n += 1
				var r := PhysicsRayQueryParameters3D.create(o + z * 0.006, o - z * 0.031, 1 << 20); var h := sp.intersect_ray(r); if h.is_empty(): air += 1
				var r2 := PhysicsRayQueryParameters3D.create(o + z * 0.006, o + z * 0.25, 1 << 20); var h2 := sp.intersect_ray(r2)
				if not h2.is_empty(): hid += 1; who[h2.collider.get_meta("n")] = 1
			if n > 0 and (air > 0 or hid > n * 0.04): print("НАДПИСЬ ", u.get("number"), " ", (mt.albedo_texture.resource_path as String).get_file(), " у ", m.get_parent().name, " место ", f3(u.global_transform.affine_inverse() * m.global_position), " точек ", n, ", без опоры ", air, ", закрыто ", hid, " ", who.keys())
			if n > 0 and air > 0:      # где на самом деле поверхность: отступ от плоскости надписи наружу (+) или внутрь (−), мм
				var t := ""
				for j in 5: for i in 5:
					var o := X * Vector3(bb.position.x + bb.size.x * i / 4.0, bb.position.y + bb.size.y * j / 4.0, bb.get_center().z); var h := sp.intersect_ray(PhysicsRayQueryParameters3D.create(o + z * 0.4, o - z * 0.6, 1 << 20))
					t += ("%d " % roundi(((h.position as Vector3) - o).dot(z) * 1000.0) if not h.is_empty() else "— ") + ("| " if i == 4 else "")
				print("      ", t)
		print("ПРОВЕРЕНО ", u.get("number")); for b in B: b.queue_free()
