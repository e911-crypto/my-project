extends Node3D
## СТЕНД ПРОВЕРКИ МОДЕЛЕЙ (п. 76.9). Каждая машина проходит автоматические проверки до допуска в игровой мир:
## осадка и контакт колёс, отсутствие проникновения в грунт, отсутствие пересечений деталей (в покое,
## с поднятым кузовом, с вывернутыми колёсами), езда, подъём на уклон 10 %, удержание на стоянке, снимки с ракурсов.

var out_dir := "/tmp/claude-0/stand"
var shots := true
var parkonly := false
var report: PackedStringArray = []
var errors := 0
var cam: Camera3D
# минимальное окружение для логики техники
var terrain := FlatTerrain.new()
var roads = null
var env_ctrl := {"weather": "clear", "temp": -10.0}
var vehicles: Array = []
var workers: Array = []
var fx = null

class FlatTerrain:
	## профиль: площадка → вертикальная кривая (20 м) → уклон 10 % → вертикальная кривая → верхняя площадка
	func height_at(_x: float, z: float) -> float:
		var g := 0.1
		if z <= 30.0: return 0.0
		if z <= 50.0: return g * (z - 30.0) * (z - 30.0) / 40.0
		if z <= 110.0: return 1.0 + g * (z - 50.0)
		if z <= 130.0: var u := z - 110.0; return 7.0 + g * u - g * u * u / 40.0
		return 8.0

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="): out_dir = a.trim_prefix("--out=")
		if a == "--noshots": shots = false
		if a == "--parkonly": parkonly = true; shots = false
	DirAccess.make_dir_recursive_absolute(out_dir)
	G.world = self
	_build_stage()
	await _check_hd785()
	await _check_pc1250()
	_log("\nИТОГО ОШИБОК: %d" % errors)
	var f := FileAccess.open(out_dir + "/report.txt", FileAccess.WRITE); f.store_string("\n".join(report)); f.close()
	print("\n".join(report))
	get_tree().quit()

func _log(s: String) -> void: report.append(s)
func _err(s: String) -> void: errors += 1; report.append("  ❌ " + s)
func _ok(s: String) -> void: report.append("  ✅ " + s)

func _build_stage() -> void:
	var env := Environment.new()
	var sky := Sky.new(); var sm := ProceduralSkyMaterial.new(); sm.sky_top_color = Color(0.32, 0.5, 0.78); sm.sky_horizon_color = Color(0.72, 0.78, 0.86); sm.ground_horizon_color = Color(0.55, 0.5, 0.45); sm.ground_bottom_color = Color(0.3, 0.27, 0.24)
	sky.sky_material = sm; env.background_mode = Environment.BG_SKY; env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; env.ambient_light_energy = 0.9
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC; env.tonemap_exposure = 0.95
	env.ssao_enabled = true; env.ssao_radius = 1.5; env.ssao_intensity = 2.0
	env.ssil_enabled = true; env.glow_enabled = true; env.glow_intensity = 0.3
	var we := WorldEnvironment.new(); we.environment = env; add_child(we)
	var sun := DirectionalLight3D.new(); sun.shadow_enabled = true; sun.light_energy = 1.6; sun.rotation_degrees = Vector3(-42, -35, 0)
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS; sun.directional_shadow_max_distance = 120; sun.shadow_blur = 1.2; add_child(sun)
	# площадка
	var body := StaticBody3D.new(); add_child(body)
	var cs := CollisionShape3D.new(); var bs := BoxShape3D.new(); bs.size = Vector3(200, 2, 60); cs.shape = bs; cs.position = Vector3(0, -1, -10); body.add_child(cs)
	var mi := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(200, 60); mi.mesh = pm; mi.position = Vector3(0, 0, -10)
	var gm := StandardMaterial3D.new(); gm.albedo_color = Color(0.5, 0.45, 0.39); gm.roughness = 0.95
	var gt := NoiseTexture2D.new(); var gn := FastNoiseLite.new(); gn.frequency = 0.08; gn.fractal_octaves = 5; gt.noise = gn; gt.seamless = true
	gt.color_ramp = Gradient.new(); gt.color_ramp.set_color(0, Color(0.75, 0.72, 0.68)); gt.color_ramp.set_color(1, Color(1, 1, 1))
	gm.albedo_texture = gt; gm.uv1_triplanar = true; gm.uv1_world_triplanar = true; gm.uv1_scale = Vector3(0.15, 0.15, 0.15)
	mi.material_override = gm; body.add_child(mi)
	# пандус 10 % с плавными переходами — карта высот (как в игровом мире)
	var hs := HeightMapShape3D.new(); var W := 61; var D := 201
	hs.map_width = W; hs.map_depth = D
	var data := PackedFloat32Array(); data.resize(W * D)
	for j in D:
		for i in W: data[j * W + i] = terrain.height_at(0, j - 20.0)
	hs.map_data = data
	var hb := StaticBody3D.new(); add_child(hb)
	var hcs := CollisionShape3D.new(); hcs.shape = hs; hcs.position = Vector3(0, 0, 80.0); hb.add_child(hcs)
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j in D - 1:
		for i in [-15.0]:
			var z0 := j - 20.0; var z1 := z0 + 1.0
			var a0 := Vector3(-15, terrain.height_at(0, z0) + 0.01, z0); var b0 := Vector3(15, a0.y, z0)
			var a1 := Vector3(-15, terrain.height_at(0, z1) + 0.01, z1); var b1 := Vector3(15, a1.y, z1)
			st.set_normal(Vector3.UP); st.add_vertex(a0); st.add_vertex(a1); st.add_vertex(b0)
			st.add_vertex(b0); st.add_vertex(a1); st.add_vertex(b1)
	var rmi := MeshInstance3D.new(); rmi.mesh = st.commit(); rmi.material_override = gm; hb.add_child(rmi)
	# разметка 1 м для оценки масштаба
	for i in 21:
		var ln := MeshInstance3D.new(); var lb := BoxMesh.new(); lb.size = Vector3(0.05, 0.01, 6); ln.mesh = lb; ln.position = Vector3(-10 + i, 0.005, -12); add_child(ln)
	cam = Camera3D.new(); cam.fov = 45; add_child(cam); cam.current = true

func _shot(name: String, target: Vector3, from: Vector3) -> void:
	if not shots: return
	cam.global_position = from; cam.look_at(target, Vector3.UP)
	for i in 6: await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [out_dir, name])

func _wait(sec: float) -> void:
	await get_tree().create_timer(sec, false, true).timeout

## Мировые AABB деталей меша с метками
func _boxes(mi: MeshInstance3D) -> Array:
	var out := []
	if not mi.has_meta("part_boxes"): return out
	var xf := mi.global_transform
	for b in mi.get_meta("part_boxes"):
		var oxf: Transform3D = xf * (b.xf as Transform3D)
		out.append({"aabb": xf * (b.aabb as AABB), "tag": b.tag, "local": b.local, "oxf": oxf, "pts": b.get("pts", PackedVector3Array()), "mxf": xf})
	return out

## Колесо как цилиндр (ось — локальная X детали): точки поверхности детали B внутри цилиндра
## и точки обода цилиндра внутри параллелепипеда B.
static func cyl_pen(w: Dictionary, b: Dictionary, tol: float) -> float:
	var lw: AABB = w.local; var xw: Transform3D = w.oxf
	var r: float = maxf(lw.size.y, lw.size.z) / 2.0 - tol; var hw: float = lw.size.x / 2.0 - tol
	var cw := lw.get_center()
	var inv := xw.affine_inverse()
	var lb: AABB = b.local; var xb: Transform3D = b.oxf
	var best := -1.0
	for i in 3:
		for j in 3:
			for k in 3:
				var p := lb.position + Vector3(lb.size.x * i / 2.0, lb.size.y * j / 2.0, lb.size.z * k / 2.0)
				var q := inv * (xb * p) - cw
				var radial := Vector2(q.y, q.z).length()
				if absf(q.x) < hw and radial < r: best = maxf(best, minf(r - radial, hw - absf(q.x)))
	var invb := xb.affine_inverse()
	for sd in [-1.0, 1.0]:
		for a in 24:
			var ang := TAU * a / 24.0
			var p := cw + Vector3(sd * hw, cos(ang) * r, sin(ang) * r)
			var q := invb * (xw * p)
			if lb.grow(-tol).has_point(q): best = maxf(best, 0.05)
	return best

## Точная проверка пересечения повёрнутых параллелепипедов (теорема о разделяющей оси).
## Возвращает глубину проникновения (м) или -1, если пересечения нет.
static func obb_pen(a: Dictionary, b: Dictionary, tol: float) -> float:
	var la: AABB = a.local; var lb: AABB = b.local
	var xa: Transform3D = a.oxf; var xb: Transform3D = b.oxf
	var ca := xa * la.get_center(); var cb := xb * lb.get_center()
	var axA := [xa.basis.x, xa.basis.y, xa.basis.z]; var axB := [xb.basis.x, xb.basis.y, xb.basis.z]
	var ea := la.size / 2.0; var eb := lb.size / 2.0
	var axes := []
	for v in axA: axes.append(v)
	for v in axB: axes.append(v)
	for u in axA:
		for w in axB:
			var c: Vector3 = (u as Vector3).cross(w)
			if c.length_squared() > 1e-8: axes.append(c)
	var min_pen := INF
	var d := cb - ca
	for ax0 in axes:
		var ax: Vector3 = (ax0 as Vector3).normalized()
		var ra := absf(axA[0].dot(ax)) * ea.x + absf(axA[1].dot(ax)) * ea.y + absf(axA[2].dot(ax)) * ea.z
		var rb := absf(axB[0].dot(ax)) * eb.x + absf(axB[1].dot(ax)) * eb.y + absf(axB[2].dot(ax)) * eb.z
		var pen := ra + rb - absf(d.dot(ax))
		if pen <= tol: return -1.0
		min_pen = minf(min_pen, pen)
	return min_pen

func _overlaps(A: Array, B: Array, allowed: Array, tol := 0.03) -> Array:
	var res := []
	for a in A:
		for b in B:
			if [a.tag, b.tag] in allowed or [b.tag, a.tag] in allowed: continue
			if not (a.aabb as AABB).grow(0.01).intersects((b.aabb as AABB).grow(0.01)): continue
			var pen := -1.0
			if a.tag == "wheel" and b.tag != "wheel": pen = cyl_pen(a, b, tol)
			elif b.tag == "wheel" and a.tag != "wheel": pen = cyl_pen(b, a, tol)
			else: pen = obb_pen(a, b, tol)
			if pen > 0.0 and not _confirm(a, b, tol): pen = -1.0
			if pen > 0.0: res.append("%s ↔ %s (проникновение %.2f м)" % [a.tag, b.tag, pen])
	return res

## Уточнение по реальным вершинам: габаритные параллелепипеды наклонных деталей захватывают пустоту.
## Пересечение подтверждается, если вершины одной детали попадают внутрь другой (цилиндр — для колёс).
static func _inside_count(pts: PackedVector3Array, mxf: Transform3D, o: Dictionary, tol: float) -> int:
	var inv: Transform3D = (o.oxf as Transform3D).affine_inverse()
	var l: AABB = o.local
	var n := 0
	var wheel: bool = o.tag == "wheel"
	var c := l.get_center(); var r := maxf(l.size.y, l.size.z) / 2.0 - tol; var hx := l.size.x / 2.0 - tol
	var lo := l.position + Vector3.ONE * tol; var hi := l.end - Vector3.ONE * tol
	for p in pts:
		var q := inv * (mxf * p)
		if wheel:
			if absf(q.x - c.x) < hx and Vector2(q.y - c.y, q.z - c.z).length() < r: n += 1
		elif q.x > lo.x and q.x < hi.x and q.y > lo.y and q.y < hi.y and q.z > lo.z and q.z < hi.z: n += 1
	return n

static func _confirm(a: Dictionary, b: Dictionary, tol: float) -> bool:
	var pa: PackedVector3Array = a.pts; var pb: PackedVector3Array = b.pts
	if pa.is_empty() or pb.is_empty(): return true
	if a.tag == "wheel": return _inside_count(pb, b.mxf, a, tol) > 0
	if b.tag == "wheel": return _inside_count(pa, a.mxf, b, tol) > 0
	return _inside_count(pa, a.mxf, b, tol) > 0 and _inside_count(pb, b.mxf, a, tol) > 0

func _tris(n: Node) -> int:
	var c := 0
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		if mi.mesh == null: continue
		for sidx in mi.mesh.get_surface_count():
			var a = mi.mesh.surface_get_arrays(sidx)
			c += (a[Mesh.ARRAY_INDEX].size() if a[Mesh.ARRAY_INDEX] != null else a[Mesh.ARRAY_VERTEX].size()) / 3
	return c

func _uniq(arr: Array) -> Array:
	var d := {}
	for s in arr: d[s] = true
	return d.keys()

# ---------------------------------------------------------------------------------------------
func _check_hd785() -> void:
	_log("=== Komatsu HD785-7 ===")
	var t := HaulTruck.create(Fleet.spec(Fleet.LIST[0])); add_child(t); vehicles.append(t)
	t.place(Vector3(0, 0, 0), 0.0)
	await _wait(3.0)
	if parkonly:
		print("park start y=%.3f" % t.global_position.y)
		var q0 := t.global_position
		for i in 5:
			await _wait(2.0)
			print("park: pos=%s ω=%s v=%s brake=%.0f" % [t.global_position - q0, t.angular_velocity, t.linear_velocity, t.brake])
		get_tree().quit(); return
	# 1. осадка и контакт колёс
	var cont := 0
	for w in t.wheels: if w.is_in_contact(): cont += 1
	if cont == t.wheels.size(): _ok("Все %d колёс касаются грунта" % cont)
	else: _err("Касаются грунта только %d из %d колёс" % [cont, t.wheels.size()])
	var chassis: MeshInstance3D = t.get_node("Visual").get_child(0)
	var body_mi: MeshInstance3D = t.body_pivot.get_child(0)
	_log("  Модель: %s (поверхностей шасси: %d, треугольников ≈ %d)" % ["Blender glTF" if ResourceLoader.exists(HaulTruck.GLB + "hd785_chassis.glb") else "процедурная", chassis.mesh.get_surface_count(), _tris(t)])
	var lowest := INF
	for b in _boxes(chassis) + _boxes(body_mi): lowest = minf(lowest, (b.aabb as AABB).position.y)
	if lowest > 0.15: _ok("Шасси и кузов выше грунта (нижняя точка %.2f м)" % lowest)
	else: _err("Деталь проникает в грунт / слишком низко: %.2f м" % lowest)
	var wheel_low := INF
	for w in t.wheels: wheel_low = minf(wheel_low, w.global_position.y - ModelHD785.R)
	_log("  Нижняя точка шин: %.2f м (≈0 — норма); клиренс по раме: %.2f м" % [wheel_low, lowest])
	_log("  Положение кузова: y=%.2f, наклон %.1f°" % [t.global_position.y, rad_to_deg(t.rotation.x)])
	var sus := []
	for w in t.wheels: sus.append("%.2f" % (w.global_position.y))
	_log("  Высота центров колёс (норма %.2f): %s" % [ModelHD785.R, ", ".join(sus)])
	if absf(t.global_position.y) < 0.05 and absf(rad_to_deg(t.rotation.x)) < 0.6: _ok("Шасси стоит ровно на подвеске")
	else: _err("Шасси просело/наклонено: y=%.2f, наклон %.1f°" % [t.global_position.y, rad_to_deg(t.rotation.x)])
	# 2. пересечения в покое
	var wheel_boxes := []
	for w in t.wheels: wheel_boxes += _boxes(w.get_child(0))
	var allowed := [["body_under", "frame"], ["wheel", "axle"], ["body_under_hinge", "frame"]]
	var ov := _overlaps(_boxes(body_mi), _boxes(chassis), allowed) + _overlaps(_boxes(body_mi), wheel_boxes, allowed) + _overlaps(wheel_boxes, _boxes(chassis), allowed)
	if ov.is_empty(): _ok("Нет пересечений: кузов / шасси / кабина / колёса (кузов опущен)")
	else: for o in _uniq(ov): _err("Пересечение (кузов опущен): " + o)
	await _shot("hd785_1_front_left", t.global_position + Vector3(0, 2.5, 0), t.global_position + Vector3(11, 5, 14))
	await _shot("hd785_2_rear_right", t.global_position + Vector3(0, 2.5, 0), t.global_position + Vector3(-11, 5, -14))
	await _shot("hd785_3_side_left", t.global_position + Vector3(0, 2.6, 0), t.global_position + Vector3(19, 3, 0))
	await _shot("hd785_4_front", t.global_position + Vector3(0, 3, 0), t.global_position + Vector3(0, 4, 17))
	await _shot("hd785_5_top", t.global_position + Vector3(0, 3, 0), t.global_position + Vector3(0.1, 22, 0.5))
	# 3. кузов поднят
	t.body_pivot.rotation.x = -0.8
	for c in t.cyls: c.update()
	await get_tree().physics_frame
	ov = _overlaps(_boxes(body_mi), _boxes(chassis), allowed) + _overlaps(_boxes(body_mi), wheel_boxes, allowed)
	var tail_low := INF
	for b in _boxes(body_mi): tail_low = minf(tail_low, (b.aabb as AABB).position.y)
	if ov.is_empty(): _ok("Нет пересечений при поднятом кузове (46°)")
	else: for o in _uniq(ov): _err("Пересечение (кузов поднят): " + o)
	if tail_low > 0.3: _ok("Корма кузова над грунтом при подъёме: %.2f м" % tail_low)
	else: _err("Корма касается грунта при подъёме: %.2f м" % tail_low)
	await _shot("hd785_6_body_raised", t.global_position + Vector3(0, 3, -1), t.global_position + Vector3(16, 6, -10))
	t.body_pivot.rotation.x = 0.0
	# 4. колёса вывернуты
	for st in [-t.max_steer, t.max_steer]:
		t.steering = st; t._steer_cmd = st
		await _wait(0.3)
		var wb := []
		for w in t.wheels: wb += _boxes(w.get_child(0))
		ov = _overlaps(wb, _boxes(chassis), allowed, 0.06)
		if ov.is_empty(): _ok("Колёса не задевают раму/крылья при повороте руля %+.0f°" % rad_to_deg(st))
		else: for o in _uniq(ov): _err("Руль %+.0f°: %s" % [rad_to_deg(st), o])
	# 5. езда, подъём на уклон 10 %, стоянка
	t.set_route([{"p": Vector3(0, 0, 30), "node": "", "edge": null, "seg": 0}, {"p": Vector3(0, 4, 80), "node": "", "edge": null, "seg": 0}, {"p": Vector3(0, 8, 135), "node": "", "edge": null, "seg": 0}])
	var vmax := 0.0; var min_cont := 6; var t0 := Time.get_ticks_msec()
	var tt := 0.0
	while not t.is_arrived and tt < 90.0:
		await get_tree().physics_frame; tt += get_physics_process_delta_time()
		vmax = maxf(vmax, t.speed())
		var c2 := 0
		for w in t.wheels: if w.is_in_contact(): c2 += 1
		if tt > 1.0: min_cont = mini(min_cont, c2)
	if t.is_arrived: _ok("Проехал 135 м с подъёмом 10 %% за %.0f с (макс. %.1f км/ч)" % [tt, vmax * 3.6])
	else: _err("Не доехал до конца пандуса за 90 с (позиция z=%.1f, скорость %.1f)" % [t.global_position.z, t.speed()])
	if min_cont >= 4: _ok("Контакт колёс при движении: минимум %d из 6 (переломы профиля пандуса)" % min_cont)
	else: _err("Отрыв колёс при движении: минимум %d из 6" % min_cont)
	await _wait(2.0)
	var p0 := t.global_position
	for i in 5:
		await _wait(2.0)
		var cnt := 0
		for w in t.wheels: if w.is_in_contact(): cnt += 1
		_log("    стоянка: v_гор=%.3f м/с, v_верт=%.3f м/с, y=%.3f, ω=%.3f, контакт %d, тормоз %.0f, тяга %.0f, руль %.2f, двиг %s" % [Vector2(t.linear_velocity.x, t.linear_velocity.z).length(), t.linear_velocity.y, t.global_position.y, t.angular_velocity.length(), cnt, t.brake, t.engine_force, t.steering, str(t.engine_on)])
	var drift := Vector2(t.global_position.x - p0.x, t.global_position.z - p0.z).length()   # горизонтальное смещение
	if drift < 0.1: _ok("Удержание на стоянке: смещение %.2f м за 10 с" % drift)
	else: _err("Сползание на стоянке: %.2f м за 10 с" % drift)
	await _shot("hd785_7_on_ramp", t.global_position + Vector3(0, 2.5, 0), t.global_position + Vector3(14, 6, 12))
	t.queue_free(); vehicles.clear()
	await get_tree().process_frame

func _check_pc1250() -> void:
	_log("=== Komatsu PC1250SP-7 ===")
	var e := Excavator.create(Fleet.spec(Fleet.LIST[10])); add_child(e); e.global_position = Vector3(0, 0, -20)
	await get_tree().process_frame
	var under: MeshInstance3D = e.get_child(1)
	_log("  Модель: %s, треугольников ≈ %d" % ["Blender glTF" if ResourceLoader.exists("res://assets/models/pc1250/pc1250_under.glb") else "процедурная", _tris(e)])
	var lowest := INF
	for b in _boxes(under): lowest = minf(lowest, (b.aabb as AABB).position.y)
	if lowest >= -0.05: _ok("Гусеничный ход на грунте, не проваливается (нижняя точка %.2f м)" % lowest)
	else: _err("Ходовая проникает в грунт: %.2f м" % lowest)
	# проход по рабочим позам
	var poses := {"транспортная": [-0.15, 0.35, 0.5], "копание (вынос)": [0.2, -0.6, -0.75], "черпание": [0.32, 0.35, 0.95], "подъём": [-0.45, 0.15, 1.0], "разгрузка": [-0.38, -0.2, -0.95]}
	for pn in poses:
		var p: Array = poses[pn]; e.set_pose(p[0], p[1], p[2])
		for c in e.cyls: c.update()
		await get_tree().process_frame
		var fixed := _boxes(under) + _boxes(e.upper.get_child(0))
		var moving := _boxes(e.stick.get_child(0)) + _boxes(e.bucket.get_child(0))
		var ov := _overlaps(moving, fixed, [])
		var blow := INF
		for b in _boxes(e.bucket.get_child(0)): blow = minf(blow, (b.aabb as AABB).position.y)
		if ov.is_empty(): _ok("Поза «%s»: рукоять и ковш не задевают машину; низ ковша %.2f м" % [pn, blow])
		else: for o in _uniq(ov): _err("Поза «%s»: %s" % [pn, o])
		if pn == "копание (вынос)" or pn == "разгрузка":
			await _shot("pc1250_pose_" + pn.replace(" ", "_"), e.global_position + Vector3(0, 4, 4), e.global_position + Vector3(20, 9, 8))
	e.set_pose(-0.15, 0.35, 0.5)
	for c in e.cyls: c.update()
	await _shot("pc1250_1_side", e.global_position + Vector3(0, 3.5, 3), e.global_position + Vector3(22, 6, 4))
	await _shot("pc1250_2_front_left", e.global_position + Vector3(0, 3.5, 2), e.global_position + Vector3(14, 8, 18))
	await _shot("pc1250_3_rear", e.global_position + Vector3(0, 3, 0), e.global_position + Vector3(-12, 7, -16))
	e.queue_free()
