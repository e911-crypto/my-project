extends Node3D
## Электроснабжение городка: воздушная линия 10 кВ на железобетонных опорах из степи к трансформаторной подстанции (КТП), от неё — самонесущий изолированный провод
## (СИП) по фонарным столбам и вводы в здания. Провода висят по параболе со стрелой провиса, качаются ветром (wire.gdshader), бросают тень.
## Числа: опора СВ-105 — 10,5 м, в грунте 2 м; габарит до земли у линии 10 кВ не меньше 6 м, у СИП — 5 м (ПУЭ, гл. 2.4 и 2.5). Трасса и пролёты — ОЦЕНКА.
var T: Terrain; var M: Dictionary; var v := PackedVector3Array(); var nr := PackedVector3Array(); var uv := PackedVector2Array(); var col := PackedColorArray(); var sh := PackedVector3Array(); var report := []; var spans := 0
const SIP := Color(0.012, 0.012, 0.013); const AC := Color(0.42, 0.42, 0.43)

func setup(t: Terrain) -> void:
	T = t; name = "PowerLines"; M = Kit.mats(); await get_tree().physics_frame; await get_tree().physics_frame
	if not is_inside_tree(): return
	var t0 := Time.get_ticks_msec(); _town(); _line10(); _mesh(); print("провода: пролётов ", spans, ", ", Time.get_ticks_msec() - t0, " мс", "" if report.is_empty() else "; ЗАМЕЧАНИЯ " + str(report))

func _g(x: float, z: float) -> float: return T.height_at(x, z)
## Провод от a до b со стрелой провиса sag: ось, пять граней; кручёный пучок СИП толще одиночной жилы
func wire(a: Vector3, b: Vector3, sag: float, r: float, c: Color, clear := 5.0) -> void:
	var L := a.distance_to(b); var n := clampi(int(L / 1.6), 6, 40); var P := []; spans += 1; var low := 99.0
	for i in n + 1: var t := float(i) / n; var p := a.lerp(b, t) - Vector3(0, 4.0 * sag * t * (1.0 - t), 0); P.append(p); if t > 0.12 and t < 0.88: low = minf(low, p.y - _g(p.x, p.z))
	if low < clear and L > 12.0: report.append("низко %.1f м у %.0f,%.0f" % [low, a.x, a.z])
	for q: Array in TownGreen.me.trees if TownGreen.me != null else []:
		var s := Geometry2D.get_closest_point_to_segment(Vector2(q[0], q[1]), Vector2(a.x, a.z), Vector2(b.x, b.z)); var ht: float = q[3] * (7.6 if q[2] == 0 else 8.5); var wy := lerpf(a.y, b.y, Vector2(a.x, a.z).distance_to(s) / maxf(Vector2(a.x, a.z).distance_to(Vector2(b.x, b.z)), 0.1)) - sag * 0.8 - _g(q[0], q[1])
		if s.distance_to(Vector2(q[0], q[1])) < 2.2 * q[3] and ht > wy: report.append("дерево %.0f,%.0f высотой %.1f, провод %.1f м" % [q[0], q[1], ht, wy])
	c.a = maxf(sag, 0.02)
	for i in n:
		var p0: Vector3 = P[i]; var p1: Vector3 = P[i + 1]; var d := (p1 - p0).normalized(); var s := d.cross(Vector3.UP).normalized(); var u := s.cross(d); var w0 := 4.0 * i / float(n) * (1.0 - i / float(n)); var w1 := 4.0 * (i + 1) / float(n) * (1.0 - (i + 1) / float(n))
		for k in 5:
			var A := k * TAU / 5.0; var B := (k + 1) * TAU / 5.0; var na := s * cos(A) + u * sin(A); var nb := s * cos(B) + u * sin(B)
			for e: Array in [[p0, na, w0], [p1, na, w1], [p1, nb, w1], [p0, na, w0], [p1, nb, w1], [p0, nb, w0]]: v.append(e[0]); nr.append(e[1]); uv.append(Vector2(r, e[2])); col.append(c); sh.append(e[0] + e[1] * r)

func _mesh() -> void:
	if v.is_empty(): return
	var A := []; A.resize(Mesh.ARRAY_MAX); A[Mesh.ARRAY_VERTEX] = v; A[Mesh.ARRAY_NORMAL] = nr; A[Mesh.ARRAY_TEX_UV] = uv; A[Mesh.ARRAY_COLOR] = col; var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A, [], {}, Mesh.ARRAY_FLAG_USE_DYNAMIC_UPDATE); var mt := ShaderMaterial.new(); mt.shader = load("res://shaders/wire.gdshader"); mt.render_priority = 1
	var mi := MeshInstance3D.new(); mi.mesh = m; mi.material_override = mt; mi.extra_cull_margin = 3.0; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.set_meta("rt", false); add_child(mi)
	var B := []; B.resize(Mesh.ARRAY_MAX); B[Mesh.ARRAY_VERTEX] = sh; var ms := ArrayMesh.new(); ms.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, B); var ss := MeshInstance3D.new(); ss.mesh = ms; ss.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY; ss.set_meta("rt", false); var bk := StandardMaterial3D.new(); bk.cull_mode = BaseMaterial3D.CULL_DISABLED; ss.material_override = bk; add_child(ss)

## Точка подвеса на фонарном столбе: анкерный зажим на ленте под консолью
var _hk := {}
func hook(x: float, z: float, h := 7.15) -> Vector3:
	var y: float = _g(x, z) + TownGround.top(x, z); var p := Vector3(x, y + h, z)
	if not _hk.has(Vector2(x, z)):
		_hk[Vector2(x, z)] = true; var k := Kit.new(); k.cyl(M.steel_light, 0.075, 0.075, 0.05, p); k.cyl(M.steel_light, 0.075, 0.075, 0.05, p - Vector3(0, 0.16, 0)); k.box(M.steel, Vector3(0.05, 0.24, 0.05), p + Vector3(0.09, -0.08, 0)); k.box(M.rubber, Vector3(0.20, 0.07, 0.05), p + Vector3(0.18, 0.0, 0)); k.box(M.rubber, Vector3(0.05, 0.07, 0.20), p + Vector3(0, 0.0, 0.16)); k.build(self)
	return p
## Ввод в здание: луч от столба к стене находит фасад; трубостойка, зажим и спуск кабеля в гофре к щитку
## fn, fh — фасад без физического тела (склад, РМУ): наружная нормаль и высота крюка
func drop(from: Vector3, to: Vector2, fn := Vector3.ZERO, fh := 0.0) -> void:
	var sp := get_world_3d().direct_space_state; var g := _g(to.x, to.y); var o := Vector2(from.x, from.z); var d := (to - o).normalized()
	for i in 30:
		var h := 6.6 - i * 0.14; if h < 1.9: break
		var a := Vector3(to.x - d.x * 5.0, g + h, to.y - d.y * 5.0); var q := PhysicsRayQueryParameters3D.create(a, a + Vector3(d.x, 0, d.y) * 9.0); var r := sp.intersect_ray(q)
		if fh > 0.0: r = {"position": Vector3(to.x, g + fh, to.y), "normal": fn}
		if r.is_empty() or absf(r.normal.y) > 0.3: continue
		var n: Vector3 = Vector3(r.normal.x, 0, r.normal.z).normalized(); var w: Vector3 = r.position - Vector3(0, 0.45, 0); var e := w + n * 0.34; var k := Kit.new()
		if w.y - g < 3.2: e = w + n * 0.12 + Vector3(0, 2.1, 0); k.tube(M.steel_light, [w + n * 0.12 + Vector3(0, -0.5, 0), e], 0.028, 8)      # низкое здание — трубостойка над кровлей
		k.tube(M.steel_light, [w + Vector3(0, -0.7, 0) + n * 0.05, w + Vector3(0, 0.05, 0) + n * 0.05, e + Vector3(0, 0.12, 0)], 0.021, 8); k.box(M.steel_light, Vector3(0.10, 0.03, 0.10), w + n * 0.05 + Vector3(0, -0.3, 0)); k.sphere(M.rubber, 0.035, e)
		k.tube(M.hose, [e, w + n * 0.10 + Vector3(0, -0.25, 0), w + n * 0.045 + Vector3(0, -0.8, 0), w + n * 0.045 + Vector3(0, -(w.y - g) + 1.75, 0)], 0.016, 7); k.box(M.grey, Vector3(0.34, 0.46, 0.34) * Vector3(1.0 if absf(n.z) > 0.5 else 0.5, 1.0, 0.5 if absf(n.z) > 0.5 else 1.0), Vector3(w.x, g + 1.55, w.z) + n * 0.085); k.build(self)
		wire(from, e, from.distance_to(e) * 0.018, 0.009, SIP, 3.0); return
	report.append("ввод %.0f,%.0f — стена не найдена" % [to.x, to.y])

## Железобетонная стойка СВ: сужается кверху, фаски; h — над землёй
func _pole(x: float, z: float, h: float, yaw := 0.0) -> Vector3:
	var y := _g(x, z); var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var R := func(s: float, t: float) -> Array: return [Vector2(-1, -0.82), Vector2(-0.86, -1), Vector2(0.86, -1), Vector2(1, -0.82), Vector2(1, 0.82), Vector2(0.86, 1), Vector2(-0.86, 1), Vector2(-1, 0.82)].map(func(q: Vector2) -> Vector3: return Vector3(q.x * s * 0.5, t, q.y * s * 0.42))
	var a: Array = R.call(0.28, -0.3); var b: Array = R.call(0.17, h)
	for i in 8: var j := (i + 1) % 8; for p: Vector3 in [a[i], b[i], b[j], a[i], b[j], a[j]]: st.add_vertex(p)
	for i in 6: for p: Vector3 in [b[0], b[i + 2], b[i + 1]]: st.add_vertex(p)
	st.generate_normals(); var mi := MeshInstance3D.new(); mi.mesh = st.commit(); mi.material_override = _conc(); mi.transform = Transform3D(Basis(Vector3.UP, yaw), Vector3(x, y, z)); add_child(mi)
	var b0 := StaticBody3D.new(); var cs := CollisionShape3D.new(); var bx := BoxShape3D.new(); bx.size = Vector3(0.26, h, 0.22); cs.shape = bx; cs.position.y = h * 0.5; b0.add_child(cs); b0.transform = mi.transform; add_child(b0)
	return Vector3(x, y + h, z)
var _cm: StandardMaterial3D = null
func _conc() -> StandardMaterial3D:
	if _cm != null: return _cm
	_cm = StandardMaterial3D.new(); _cm.albedo_color = Color(0.60, 0.585, 0.555); _cm.roughness = 0.92; _cm.metallic_specular = 0.3; var nt := NoiseTexture2D.new(); nt.seamless = true; nt.width = 512; nt.height = 512; var fn := FastNoiseLite.new(); fn.frequency = 0.02; fn.fractal_octaves = 5; nt.noise = fn; var gr := Gradient.new(); gr.set_color(0, Color(0.62, 0.60, 0.56)); gr.set_color(1, Color(1.08, 1.06, 1.02)); nt.color_ramp = gr; _cm.albedo_texture = nt
	var bn := NoiseTexture2D.new(); bn.seamless = true; bn.width = 512; bn.height = 512; bn.as_normal_map = true; bn.bump_strength = 3.0; bn.noise = fn; _cm.normal_enabled = true; _cm.normal_texture = bn; _cm.normal_scale = 0.5; _cm.uv1_triplanar = true; _cm.uv1_world_triplanar = true; _cm.uv1_scale = Vector3.ONE * 0.9; return _cm

const KTP := Vector2(243.0, 121.0)
const ROW_Z := 129.6
const ROW_N := [211.0, 232.0, 250.0, 274.0, 297.0, 322.0, 346.0, 372.0, 398.0, 424.0]      # свои опоры за оградой: ряд деревьев у дороги выше фонарей
var _pt := {}
func _row(x: float) -> Vector3:
	if not _pt.has(x):
		var p := _pole(x, ROW_Z, 8.6) - Vector3(0, 0.30, 0); _pt[x] = p; var k := Kit.new(); k.box(M.steel, Vector3(0.30, 0.05, 0.05), p + Vector3(0, 0.02, 0.10)); k.box(M.rubber, Vector3(0.20, 0.07, 0.05), p + Vector3(0.15, 0.0, 0.10)); k.box(M.rubber, Vector3(0.05, 0.07, 0.20), p + Vector3(0, 0.0, 0.20)); k.build(self)
	return _pt[x]
func _town() -> void:
	# вдоль дороги, по столбам за обочиной
	var prev := Vector3.INF
	for x: float in ROW_N:
		var h := _row(x)
		if prev != Vector3.INF: wire(prev, h, prev.distance_to(h) * 0.016, 0.019, SIP)
		prev = h
	prev = Vector3.INF
	for x: float in [262.0, 284.5, 307.0, 329.5]:
		var h := hook(x, 152.0)
		if prev != Vector3.INF: wire(prev, h, prev.distance_to(h) * 0.016, 0.019, SIP)
		prev = h
	# через дорогу и к стоянке работников
	# через дорогу — только в просветах между деревьями; фонари стоянки и АБК питаются кабелем в земле
	wire(_row(250.0), hook(262.0, 152.0), 0.42, 0.019, SIP); wire(_row(297.0), hook(307.0, 152.0), 0.42, 0.019, SIP)
	_west(); _down(346.0, ROW_Z)
	drop(_row(211.0), Vector2(202.0, 164.5)); drop(_row(211.0), Vector2(219.5, 162.0)); drop(hook(262.0, 152.0), Vector2(256.0, 157.0)); drop(hook(284.5, 152.0), Vector2(283.0, 157.0)); drop(hook(307.0, 152.0), Vector2(310.0, 157.0))

## Ремонтная зона: ряд опор за складом и РМУ, вводы на их фасады; с последней опоры кабель уходит в землю к мойке
func _west() -> void:
	var P: Array = [_row(211.0)]
	for q: Vector2 in [Vector2(196.0, 116.5), Vector2(170.0, 116.5), Vector2(144.0, 116.5)]:
		if T.zone_at(q.x, q.y) == 3: report.append("опора %.0f,%.0f на дороге" % [q.x, q.y])
		var p := _pole(q.x, q.y, 8.6) - Vector3(0, 0.30, 0); var k := Kit.new(); k.box(M.steel, Vector3(0.30, 0.05, 0.05), p + Vector3(0, 0.02, 0.10)); k.box(M.rubber, Vector3(0.20, 0.07, 0.05), p + Vector3(0.15, 0.0, 0.10)); k.build(self)
		wire(P[-1], p, P[-1].distance_to(p) * 0.016, 0.019, SIP); P.append(p)
	drop(P[1], Vector2(188.0, 108.06), Vector3.BACK, 6.4); drop(P[3], Vector2(139.0, 107.06), Vector3.BACK, 6.6); _down(196.0, 116.5)
## Кабельный спуск по опоре: труба 2,5 м от земли, выше кабель на скобах, концевая муфта
func _down(x: float, z: float) -> void:
	var y := _g(x, z); var k := Kit.new(); var n := Vector3(0, 0, -1); var o := Vector3(x + 0.05, y, z - 0.25)
	k.tube(M.steel_light, [o + Vector3(0, -0.3, 0), o + Vector3(0, 2.5, 0.03)], 0.030, 12); k.tube(M.rubber, [o + Vector3(0, 2.45, 0.03), o + Vector3(0, 2.62, 0.034)], 0.034, 12)
	k.tube(M.rubber, [o + Vector3(0, 2.5, 0.03), o + Vector3(0, 8.05, 0.095), o + Vector3(-0.05, 8.28, 0.16)], 0.016, 9)
	for i in 8: var h := 0.35 + i * 1.05; k.box(M.steel, Vector3(0.10, 0.03, 0.012), o + Vector3(0, h, 0.0 + h * 0.0118 + (0.032 if h < 2.5 else 0.020))); k.box(M.steel, Vector3(0.34, 0.03, 0.006), Vector3(x, y + h, z - 0.225 + h * 0.0118))
	k.build(self)

## Линия 10 кВ: опоры каждые 48–52 м, три провода АС-70 треугольником на штыревых изоляторах, концевая опора с подкосом у подстанции
func _line10() -> void:
	var c := KTP; var g := _g(c.x, c.y); _ktp(c, g); var P: Array = []; var xs := [c.x + 9.0]; while xs[-1] < 960.0: xs.append(xs[-1] + 50.0)
	var zf := func(x: float) -> float: return 121.0 - 9.0 * smoothstep(300.0, 420.0, x)
	for i in xs.size():
		var x: float = xs[i]; var z: float = zf.call(x); var top := _pole(x, z, 10.2 if i < 3 else 8.5, 0.0); var k := Kit.new(); var q := top - Vector3(0, 0.45, 0)
		k.box(M.steel, Vector3(0.075, 0.075, 1.62), q + Vector3(0.13, 0, 0)); k.box(M.steel, Vector3(0.05, 0.5, 0.05), q + Vector3(0.10, 0.45, 0)); k.tube(M.steel, [q + Vector3(0.13, -0.02, 0.55), q + Vector3(0.12, -0.55, 0.05)], 0.014, 6); k.tube(M.steel, [q + Vector3(0.13, -0.02, -0.55), q + Vector3(0.12, -0.55, -0.05)], 0.014, 6); var tops := []
		for d: Vector3 in [Vector3(0.10, 0.72, 0), Vector3(0.13, 0.06, 0.74), Vector3(0.13, 0.06, -0.74)]: var b := q + d; k.cyl(M.steel, 0.011, 0.011, 0.14, b); k.lathe(_glass(), PackedVector2Array([Vector2(0.0, 0.05), Vector2(0.072, 0.05), Vector2(0.066, 0.085), Vector2(0.040, 0.095), Vector2(0.060, 0.115), Vector2(0.042, 0.140), Vector2(0.034, 0.165), Vector2(0.045, 0.185), Vector2(0.0, 0.200)]), b, 14); tops.append(b + Vector3(0, 0.175, 0))
		if i == 0: k.tube(_conc(), [Vector3(x - 0.05, q.y - 0.5, z), Vector3(x - 3.3, _g(x - 3.3, z) - 0.2, z)], 0.10, 8)
		if i % 3 == 0: k.box(M.yellow, Vector3(0.012, 0.21, 0.24), Vector3(x - 0.13, _g(x, z) + 2.6, z))
		k.build(self); P.append(tops)
	for i in P.size() - 1: for j in 3: wire(P[i][j], P[i + 1][j], 0.72, 0.0057, AC, 6.0)
	for j in 3: wire(P[0][j], Vector3(c.x + 1.0, g + 3.05, c.y + (j - 1) * 0.45), 0.05, 0.0057, AC, 0.0)
	var o := Vector3(c.x - 0.9, g + 4.7, c.y - 0.6); var s := _row(250.0); var n := _row(232.0); wire(o, n, 0.18, 0.019, SIP, 2.8); wire(o, s, 0.14, 0.019, SIP, 2.8)
var _gl: StandardMaterial3D = null
func _glass() -> StandardMaterial3D:
	if _gl == null: _gl = StandardMaterial3D.new(); _gl.albedo_color = Color(0.20, 0.085, 0.045); _gl.roughness = 0.12; _gl.metallic_specular = 0.6; _gl.clearcoat_enabled = true
	return _gl
## Киосковая подстанция: шкаф на бетонных лежнях, двухстворчатые двери, жалюзи, проходные изоляторы на крыше, знаки, сетчатая ограда не нужна — корпус закрытый
func _ktp(c: Vector2, g: float) -> void:
	var k := Kit.new(); var o := Vector3(c.x, g, c.y); var pn := StandardMaterial3D.new(); pn.albedo_color = Color(0.47, 0.52, 0.50); pn.roughness = 0.55; pn.metallic = 0.1
	for z in [-0.8, 0.8]: k.box(_conc(), Vector3(2.9, 0.40, 0.34), o + Vector3(0, 0.12, z))
	k.box(pn, Vector3(2.6, 2.2, 2.1), o + Vector3(0, 1.44, 0)); k.box(pn, Vector3(2.86, 0.07, 2.36), o + Vector3(0, 2.58, 0)); k.box(M.dark_grey, Vector3(2.62, 0.05, 2.12), o + Vector3(0, 0.36, 0))
	for s in [-1.0, 1.0]:
		k.box(M.dark_grey, Vector3(0.012, 1.9, 0.006), o + Vector3(0, 1.42, s * 1.056)); k.box(M.dark_grey, Vector3(2.30, 0.012, 0.006), o + Vector3(0, 2.38, s * 1.056)); k.box(M.dark_grey, Vector3(2.30, 0.012, 0.006), o + Vector3(0, 0.46, s * 1.056))
		for e in [-1.0, 1.0]:
			for l in 9: k.box(M.dark_grey, Vector3(0.62, 0.016, 0.02), o + Vector3(e * 0.62, 0.72 + l * 0.045, s * 1.058))
			k.cyl(M.steel_light, 0.012, 0.012, 0.13, o + Vector3(e * 0.10, 1.35, s * 1.085)); for h in [0.7, 1.4, 2.1]: k.cyl(M.steel, 0.014, 0.014, 0.10, o + Vector3(e * 1.16, h, s * 1.062))
	for j in 3: k.lathe(_glass(), PackedVector2Array([Vector2(0.0, 0.0), Vector2(0.07, 0.0), Vector2(0.045, 0.05), Vector2(0.085, 0.09), Vector2(0.045, 0.14), Vector2(0.080, 0.19), Vector2(0.04, 0.24), Vector2(0.070, 0.29), Vector2(0.03, 0.36), Vector2(0.0, 0.40)]), o + Vector3(1.0, 2.62, (j - 1) * 0.45), 14)
	k.tube(M.steel_light, [o + Vector3(-0.9, 2.55, -0.6), o + Vector3(-0.9, 4.75, -0.6)], 0.036, 8); k.build(self)
	for s in [-1.0, 1.0]: var p := Kit.plate("КТП-1  10/0,4 кВ\n250 кВА", 0.52, 0.20, Color(0.94, 0.94, 0.92), Color(0.05, 0.05, 0.06)); p.position = o + Vector3(-0.62, 1.95, s * 1.062); p.rotation.y = 0.0 if s > 0.0 else PI; add_child(p); var w := Kit.plate("НЕ ВЛЕЗАЙ\nУБЬЁТ", 0.34, 0.24, Color(0.96, 0.78, 0.05), Color(0.05, 0.05, 0.05)); w.position = o + Vector3(0.62, 1.75, s * 1.062); w.rotation.y = p.rotation.y; add_child(w)
	var b := StaticBody3D.new(); var cs := CollisionShape3D.new(); var bx := BoxShape3D.new(); bx.size = Vector3(2.7, 2.6, 2.2); cs.shape = bx; cs.position = o + Vector3(0, 1.3, 0); b.add_child(cs); add_child(b)
	if T.zone_at(c.x, c.y) != 0: report.append("КТП не на свободной земле: зона %d" % T.zone_at(c.x, c.y))
