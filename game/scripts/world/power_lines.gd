extends Node3D
## Электроснабжение городка: воздушная линия 10 кВ на железобетонных опорах из степи к трансформаторной подстанции (КТП), от неё — самонесущий изолированный провод
## (СИП) по фонарным столбам и вводы в здания. Провода висят по параболе со стрелой провиса, качаются ветром (wire.gdshader), бросают тень.
## Опоры — стойки СВ с настоящей арматурой ВЛИ (pole_kit.gd): где провод идёт прямо — подвес ES 1500, на углах и концах — анкерные зажимы PA 1500 с петлями жил вокруг стойки,
## отводы — через прокалывающие зажимы OP 95, абоненту — СИП 4×16 с зажимом PA 25. Вблизи провод показан скруткой жил, вдали — гладкой трубкой.
## Числа: опора СВ-105 — 10,5 м, в грунте 2 м; габарит до земли у линии 10 кВ не меньше 6 м, у СИП — 5 м (ПУЭ, гл. 2.4 и 2.5). Трасса и пролёты — ОЦЕНКА.
var T: Terrain; var M: Dictionary; var v := PackedVector3Array(); var nr := PackedVector3Array(); var uv := PackedVector2Array(); var col := PackedColorArray(); var sh := PackedVector3Array(); var report := []; var spans := 0; var lay: Array = []      # lay — пролёты СИП [a, b, стрела провиса] для птиц
const SIP := Color(0.012, 0.012, 0.013); const AC := Color(0.42, 0.42, 0.43)

func setup(t: Terrain) -> void:
	T = t; name = "PowerLines"; M = Kit.mats(); await get_tree().physics_frame; await get_tree().physics_frame
	if not is_inside_tree(): return
	var t0 := Time.get_ticks_msec(); PoleKit.ready_(); _town(); _line10(); _solve(); _mesh(); print("провода: пролётов ", spans, ", ", Time.get_ticks_msec() - t0, " мс", "" if report.is_empty() else "; ЗАМЕЧАНИЯ " + str(report))

func _g(x: float, z: float) -> float: return T.height_at(x, z)
## Провод от a до b со стрелой провиса sag: ось, пять граней; кручёный пучок СИП толще одиночной жилы
func wire(a: Vector3, b: Vector3, sag: float, r: float, c: Color, clear := 5.0) -> void:
	var L := a.distance_to(b); var n := clampi(int(L / 1.6), 6, 40); var P := []; spans += 1; var low := 99.0
	for i in n + 1: var t := float(i) / n; var p := a.lerp(b, t) - Vector3(0, 4.0 * sag * t * (1.0 - t), 0); P.append(p); if t > 0.12 and t < 0.88: low = minf(low, p.y - _g(p.x, p.z))
	if low < clear and L > 12.0: report.append("низко %.1f м у %.0f,%.0f" % [low, a.x, a.z])
	for q: Array in TownGreen.me.trees if TownGreen.me != null else []:
		var s := Geometry2D.get_closest_point_to_segment(Vector2(q[0], q[1]), Vector2(a.x, a.z), Vector2(b.x, b.z)); var ht: float = q[3] * (7.6 if q[2] == 0 else 8.5); var wy := lerpf(a.y, b.y, Vector2(a.x, a.z).distance_to(s) / maxf(Vector2(a.x, a.z).distance_to(Vector2(b.x, b.z)), 0.1)) - sag * 0.8 - _g(q[0], q[1])
		if s.distance_to(Vector2(q[0], q[1])) < 2.2 * q[3] and ht > wy: report.append("дерево %.0f,%.0f высотой %.1f, провод %.1f м" % [q[0], q[1], ht, wy])
	if r > 0.015:
		lay.append([a, b, sag])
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

# ------------------------------------------------ узлы опор
const D_MAIN := 0.36      # глубина кронштейнов магистрали от верха стойки, м
const FAN := [-0.03, 0.03, 0.09, -0.09]      # разводка жил под зажимы OP: в стороны от несущей
const CORE := [[-135.0, 0.0126, 0.0060], [-45.0, 0.0126, 0.0060], [45.0, 0.0126, 0.0060], [135.0, 0.0108, 0.0043]]
const CORE4 := [[-135.0, 0.0054, 0.0038], [-45.0, 0.0054, 0.0038], [45.0, 0.0054, 0.0038], [135.0, 0.0054, 0.0038]]
var _nd: Dictionary = {}
var _ln: Array = []

func _row(x: float) -> Vector2:
	return _node(Vector2(x, ROW_Z))

## Опора СВ в точке q; повторный вызов возвращает ту же
func _node(q: Vector2, h: float = 8.6) -> Vector2:
	if not _nd.has(q):
		_nd[q] = {"q": q, "h": h, "steel": 0.0, "yaw": 0.0, "main": [], "br": [], "cab": false, "id": _nd.size()}
	return q

## Фонарный столб как опора: h — высота кронштейна над землёй, r — радиус трубы на этой высоте
func hook(x: float, z: float, h: float = 7.05, r: float = 0.0327) -> Vector2:
	var q: Vector2 = Vector2(x, z)
	if not _nd.has(q):
		_nd[q] = {"q": q, "h": h, "steel": r, "yaw": 0.0, "main": [], "br": [], "cab": false, "id": _nd.size(), "top": Vector3(x, _g(x, z) + TownGround.top(x, z) + h, z)}
	return q

func _link(a: Vector2, b: Vector2, k: float, branch: bool = false) -> void:
	var e: Dictionary = {"a": a, "b": b, "k": k, "cls": "m"}
	_ln.append(e)
	for q: Vector2 in [a, b]:
		(_nd[q]["br" if branch else "main"] as Array).append({"ln": e, "rev": q == b, "to": b if q == a else a})

## Ввод в здание: луч от столба к стене находит фасад; fn, fh — фасад без физического тела (склад, РМУ): наружная нормаль и высота крюка
func drop(from: Vector2, to: Vector2, fn := Vector3.ZERO, fh := 0.0) -> void:
	var sp: PhysicsDirectSpaceState3D = get_world_3d().direct_space_state
	var g: float = _g(to.x, to.y)
	var d: Vector2 = (to - from).normalized()
	for i: int in 30:
		var h: float = 6.6 - i * 0.14
		if h < 1.9:
			break
		var a: Vector3 = Vector3(to.x - d.x * 5.0, g + h, to.y - d.y * 5.0)
		var r: Dictionary = sp.intersect_ray(PhysicsRayQueryParameters3D.create(a, a + Vector3(d.x, 0, d.y) * 9.0))
		if fh > 0.0:
			r = {"position": Vector3(to.x, g + fh, to.y), "normal": fn}
		if r.is_empty() or absf(r.normal.y) > 0.3:
			continue
		var n: Vector3 = Vector3(r.normal.x, 0, r.normal.z).normalized()
		var w: Vector3 = r.position - Vector3(0, 0.45, 0)
		var e: Dictionary = {"a": from, "b": to, "k": 0.018, "cls": "d", "wall": w, "n": n, "g": g, "low": w.y - g < 3.2}
		_ln.append(e)
		(_nd[from].br as Array).append({"ln": e, "rev": false, "to": to})
		return
	report.append("ввод %.0f,%.0f — стена не найдена" % [to.x, to.y])

static func _bz(z: Vector3) -> Basis:      # оси детали: z — вдоль, y — вверх насколько возможно
	var x: Vector3 = Vector3.UP.cross(z).normalized()
	return Basis(x, z.cross(x), z)

## Расстояние от оси стойки до её поверхности в сторону угла a (свои оси x, z) на глубине d
static func _sup(n: Dictionary, a: float, d: float) -> float:
	if n.steel > 0.0:
		return n.steel
	return minf(PoleKit.WP / maxf(absf(cos(a)), 0.02), PoleKit.half(d) / maxf(absf(sin(a)), 0.02))

## Точка провода на расстоянии s от начала конца e; lat — вбок, up — вверх
static func _at(e: Dictionary, s: float, lat: float = 0.0, up: float = 0.0) -> Vector3:
	var t: float = s / (e.L as float)
	return (e.o as Vector3).lerp(e.o2, t) - Vector3(0, 4.0 * (e.sag as float) * t * (1.0 - t), 0) + (e.sd as Vector3) * lat + Vector3(0, up, 0)

## Все опоры и пролёты: сначала места зажимов, затем провода, затем арматура и жилы у опор
func _solve() -> void:
	for q: Vector2 in _nd:
		_place(_nd[q])
	for e: Dictionary in _ln:
		_span(e)
	for q: Vector2 in _nd:
		_dress(_nd[q])

func _place(n: Dictionary) -> void:
	var ds: Array = []
	for m: Dictionary in n.main:
		ds.append(((m.to as Vector2) - (n.q as Vector2)).normalized())
	n["sus"] = ds.size() == 2 and (ds[0] as Vector2).dot(ds[1]) < -0.97
	if not ds.is_empty():
		var dv: Vector2 = ds[0]
		if n.sus:
			dv = ((ds[0] as Vector2) - (ds[1] as Vector2)).normalized()
			if dv.x < 0.0:
				dv = -dv
			n["yaw"] = atan2(-dv.y, dv.x)
	if n.steel <= 0.0:
		n["top"] = _pole(n.q.x, n.q.y, n.h, n.yaw)
	var X: Transform3D = Transform3D(Basis(Vector3.UP, n.yaw), n.top)
	n["X"] = X
	var lv: int = 0
	var st: float = 0.0 if n.steel > 0.0 else D_MAIN
	n["lev"] = []
	for m: Dictionary in n.main:
		if n.sus:
			m["o"] = X * Vector3(0, -st - 0.176, _sup(n, PI / 2, st) + 0.150)
			m["typ"] = "sus"
		else:
			_eye(n, m, st)
	if n.sus:
		(n.lev as Array).append([st, "brs", [Vector3(0, 0, 1)]])
	for m: Dictionary in n.br:
		lv += 1
		_eye(n, m, st + (0.16 if n.sus else 0.0) + 0.27 * lv)

## Анкерный кронштейн на той грани, что ближе к направлению пролёта
func _eye(n: Dictionary, m: Dictionary, d: float) -> void:
	var X: Transform3D = n.X
	var dq: Vector2 = ((m.to as Vector2) - (n.q as Vector2)).normalized()
	var l: Vector3 = X.basis.inverse() * Vector3(dq.x, 0, dq.y)
	var f: Vector3 = Vector3(signf(l.x), 0, 0) if absf(l.x) > absf(l.z) else Vector3(0, 0, signf(l.z))
	if n.steel > 0.0:
		f = l
	var hit: bool = false
	for q: Array in n.lev:
		if q[1] == "bra" and absf(q[0] - d) < 0.01:
			(q[2] as Array).append(f)
			hit = true
	if not hit:
		(n.lev as Array).append([d, "bra", [f]])
	m["o"] = X * (f * (_sup(n, atan2(f.z, f.x), d) + 0.062) + Vector3(0, -d - 0.006, 0))
	m["typ"] = "anc"

func _find(e: Dictionary, q: Vector2) -> Dictionary:
	for k: String in ["main", "br"]:
		for m: Dictionary in _nd[q][k]:
			if is_same(m.ln, e):
				return m
	return {}

func _span(e: Dictionary) -> void:
	var A: Dictionary = _find(e, e.a)
	var B: Dictionary = {}
	var wall: bool = e.cls == "d"
	if wall:
		B = {"o": (e.wall as Vector3) + (e.n as Vector3) * 0.112 + Vector3(0, 0.004 + (2.1 if e.low else 0.0), 0), "typ": "wal", "ln": e}
	else:
		B = _find(e, e.b)
	var L: float = (A.o as Vector3).distance_to(B.o)
	var sag: float = L * (e.k as float)
	var na: Dictionary = _nd[e.a]
	for m: Dictionary in [A, B]:
		var o: Dictionary = B if is_same(m, A) else A
		m["o2"] = o.o
		m["L"] = L
		m["sag"] = sag
		m["sgn"] = 1.0 if is_same(m, A) else -1.0
		m["dir"] = ((o.o as Vector3) - (m.o as Vector3) - Vector3(0, 4.0 * sag, 0)).normalized()
		m["sd"] = Vector3.UP.cross(m.dir).normalized()
		m["C"] = CORE4 if wall else CORE
		m["J"] = 0.50
		if not wall:
			m["J"] = 0.95 if m.typ == "anc" else 0.34
	if not wall:
		for m: Dictionary in [A, B]:
			var n: Dictionary = na if is_same(m, A) else _nd[e.b]
			if m.typ == "sus" and _feeds(n, m):
				m["J"] = 0.95
	wire(A.o, B.o, sag, 0.009 if wall else 0.019, SIP, 3.0 if wall or L < 20.0 else 5.0)
	_twist(A, B, "tw4" if wall else "tw5", 0.28 if wall else 0.45)
	if wall:
		_wall(e, B)

## К какому концу магистрали присоединяются отводы: ближайшему по направлению к первому отводу
func _feeds(n: Dictionary, m: Dictionary) -> bool:
	if (n.main as Array).is_empty() or ((n.br as Array).is_empty() and not n.cab):
		return false
	return is_same(n.main[0 if (n.id as int) % 2 == 0 or (n.main as Array).size() < 2 else 1], m)

var _tm: Dictionary = {}
func _twist(A: Dictionary, B: Dictionary, nd: String, lay_: float) -> void:
	var L: float = A.L
	var s0: float = A.J
	var ln_: float = L - s0 - (B.J as float)
	var n: int = maxi(1, roundi(ln_ / lay_))
	if not _tm.has(nd):
		var sm: ShaderMaterial = ShaderMaterial.new()
		sm.shader = load("res://shaders/sip_twist.gdshader")
		sm.set_shader_parameter("lay", lay_)
		_tm[nd] = sm
	var i: int = 0
	while i < n:
		var c: int = mini(10, n - i)
		var mm: MultiMesh = MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = PoleKit.mesh(nd)
		mm.instance_count = c
		var o: Vector3 = _at(A, s0 + ln_ * (i + c * 0.5) / n)
		for k: int in c:
			var sa: float = s0 + ln_ * (i + k) / n
			var sb: float = s0 + ln_ * (i + k + 1) / n
			var p: Vector3 = _at(A, sa)
			var q: Vector3 = _at(A, sb)
			var b: Basis = _bz((q - p).normalized())
			b.z *= p.distance_to(q) / lay_
			mm.set_instance_transform(k, Transform3D(b, p - o))
			var wj: float = 4.0 * maxf(s0 / L * (1.0 - s0 / L), (B.J as float) / L * (1.0 - (B.J as float) / L))
			mm.set_instance_custom_data(k, Color(sa / L, sb / L, maxf(A.sag, 0.02), minf(wj, 0.9)))
		var mi: MultiMeshInstance3D = MultiMeshInstance3D.new()
		mi.name = "pl_twist"
		mi.multimesh = mm
		mi.position = o
		mi.material_override = _tm[nd]
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.visibility_range_end = 46.0
		mi.extra_cull_margin = 1.0
		mi.lod_bias = 8.0
		mi.set_meta("rt", false)
		add_child(mi, true)
		i += c

## Место жилы i на границе скрутки и разводки
static func _jc(m: Dictionary, i: int) -> Vector3:
	var c: Array = m.C[i]
	var a: float = deg_to_rad(c[0])
	return _at(m, m.J, cos(a) * (c[1] as float) * (m.sgn as float), sin(a) * (c[1] as float))

## Обход стойки от угла a0 к углу a1 на глубине y0…y1 (свои оси опоры); gap — зазор до поверхности
func _round(n: Dictionary, a0: float, a1: float, y0: float, y1: float, gap: float) -> Array:
	var o: Array = []
	var df: float = wrapf(a1 - a0, -PI, PI)
	if absf(absf(df) - PI) < 0.35:
		df = PI if a0 < 0.1 and a0 > -PI * 0.6 else -PI      # напротив — обходить со стороны широкой грани
	var k: int = maxi(1, int(ceilf(absf(df) / 0.6)))
	for i: int in range(0, k + 1):
		var t: float = float(i) / k
		var a: float = a0 + df * t
		var r: float = _sup(n, a, -(y0 + y1) * 0.5)
		if n.steel <= 0.0:
			r = minf(r, 0.125)
		o.append((n.X as Transform3D) * Vector3(cos(a) * (r + gap), lerpf(y0, y1, t) - 0.03 * sin(PI * t), sin(a) * (r + gap)))
	return o

func _ang(n: Dictionary, m: Dictionary) -> float:
	var l: Vector3 = (n.X as Transform3D).basis.inverse() * (m.dir as Vector3)
	return atan2(l.z, l.x)

func _pa(n: String, m: Dictionary) -> void:
	PoleKit.put(self, n, Transform3D(_bz(m.dir), m.o))

func _tie(p: Vector3, d: Vector3, k: float = 1.0) -> void:
	PoleKit.put(self, "tie", Transform3D(_bz(d).scaled_local(Vector3(k, k, 1.0)), p), 50.0)

## Арматура опоры: кронштейны на лентах, зажимы, петли жил, отводы
func _dress(n: Dictionary) -> void:
	var X: Transform3D = n.X
	var rig: PoleKit.Rig = PoleKit.Rig.new()
	for q: Array in n.lev:
		var d: float = q[0]
		for f: Vector3 in q[2]:
			PoleKit.put(self, q[1], X * Transform3D(_bz(f), f * _sup(n, atan2(f.z, f.x), d) + Vector3(0, -d, 0)))
		for s: float in [-1.0, 1.0]:
			_band(n, rig, d + s * (0.050 if q[1] == "brs" else 0.0408), q[2])
	var M_: Array = n.main
	for m: Dictionary in M_:
		var r: float = 0.0063
		if m.typ == "anc":
			_pa("pa", m)
			rig.tube("sip", PackedVector3Array([_at(m, 0.43), _at(m, 0.6), _at(m, 0.78), _at(m, m.J)]), r)
		else:
			rig.tube("sip", PackedVector3Array([m.o, _at(m, (m.J as float) * 0.5), _at(m, m.J)]), r)
		_tie(_at(m, (m.J as float) + 0.03), m.dir)
	var fan: Array = []
	for m: Dictionary in M_:
		fan.append(_feeds(n, m) or m.typ == "anc")
	if n.sus:
		for i: int in 4:
			var P: Array = []
			var ps: Array = _fan_pts(M_[0], i, fan[0])
			P.append_array(ps)
			P.append((M_[0].o as Vector3) + (M_[0].sd as Vector3) * ([-0.0065, 0.0065, 0.0065, -0.0065][i] * (M_[0].sgn as float)) + Vector3(0, [-0.044, -0.044, -0.057, -0.055][i], 0))
			var pt: Array = _fan_pts(M_[1], i, fan[1])
			pt.reverse()
			P.append_array(pt)
			rig.tube("sip", PoleKit.curve(P, 0.02), CORE[i][2])
	elif M_.size() == 2:
		var a0: float = _ang(n, M_[0])
		var a1: float = _ang(n, M_[1])
		var y: float = (X.affine_inverse() * (M_[0].o as Vector3)).y
		for i: int in 5:
			var P: Array = []
			if i < 4:
				P.append_array(_fan_pts(M_[0], i, true))
				P.append(_at(M_[0], 0.16, FAN[i] * 0.35 * (M_[0].sgn as float), -0.115))
			else:
				P.append_array([_at(M_[0], 0.24), _at(M_[0], 0.19, 0.0, -0.006), _at(M_[0], 0.13, 0.0, -0.07)])
			P.append_array(_round(n, a0, a1, y - 0.16 - 0.013 * i, y - 0.16 - 0.013 * i, 0.075 + 0.010 * (i % 3)))
			if i < 4:
				P.append(_at(M_[1], 0.16, FAN[i] * 0.35 * (M_[1].sgn as float), -0.115))
				var pt: Array = _fan_pts(M_[1], i, true)
				pt.reverse()
				P.append_array(pt)
			else:
				P.append_array([_at(M_[1], 0.13, 0.0, -0.07), _at(M_[1], 0.19, 0.0, -0.006), _at(M_[1], 0.24)])
			rig.tube("sip", PoleKit.curve(P, 0.02), CORE[i][2] if i < 4 else 0.0063)
	else:
		for m: Dictionary in M_:      # конец линии: жилы под колпачками
			for i: int in 5:
				var P: Array = _fan_pts(m, i, true) if i < 4 else [_at(m, 0.24), _at(m, 0.19, 0.0, -0.006)]
				P.append(_at(m, 0.20 if i < 4 else 0.12, (FAN[i] * 0.55 * (m.sgn as float)) if i < 4 else 0.0, -0.095 if i < 4 else -0.055))
				P.append(_at(m, 0.09 if i < 4 else 0.08, (FAN[i] * 0.5 * (m.sgn as float)) if i < 4 else 0.0, -0.125 - 0.012 * (i % 2)))
				var c: PackedVector3Array = PoleKit.curve(P, 0.02)
				var r: float = CORE[i][2] if i < 4 else 0.0063
				rig.tube("sip", c, r)
				var e: Vector3 = c[-1]
				var t: Vector3 = (e - c[-2]).normalized()
				rig.tube("plast", PackedVector3Array([e - t * 0.045, e + t * 0.012]), r + 0.0028, 10)
	var fm: Dictionary = {}
	for m: Dictionary in M_:
		if _feeds(n, m):
			fm = m
	var k: int = 0
	for m: Dictionary in n.br:
		_branch(n, m, fm, k, rig)
		k += 1
	if n.cab:
		_down(n, fm, k, rig)
	rig.build(self, 110.0)
	if n.steel <= 0.0:
		_marks(n)

## Жилы магистрали у опоры: от границы скрутки к опоре, веером под несущей (fan) или коротко к подвесу
func _fan_pts(m: Dictionary, i: int, fan: bool) -> Array:
	var P: Array = [_jc(m, i) + (m.dir as Vector3) * 0.05, _jc(m, i)]
	if fan:
		var l: float = FAN[i] * (m.sgn as float)
		P.append_array([_at(m, 0.80, l, -0.080), _at(m, 0.62, l, -0.087), _at(m, 0.44, l, -0.085), _at(m, 0.36, l * 0.9, -0.085)])
		if m.typ == "sus":
			P.append(_at(m, 0.18, l * 0.45, -0.062))
	else:
		P.append(_at(m, 0.17, FAN[i] * 0.3 * (m.sgn as float), -0.036))
	return P

## Лента F 20 вокруг стойки и подошв кронштейнов fs на глубине d, со скрепой на свободной грани
func _band(n: Dictionary, rig: PoleKit.Rig, d: float, fs: Array, extra: PackedVector2Array = PackedVector2Array()) -> void:
	var P: PackedVector2Array = PackedVector2Array()
	if n.steel > 0.0:
		for i: int in 28:
			P.append(Vector2.from_angle(TAU * i / 28.0) * (n.steel as float))
	else:
		P = PoleKit.section(d, 0.0004)
	for f: Vector3 in fs:
		var s: float = _sup(n, atan2(f.z, f.x), d) + 0.0082
		for e: float in [-0.030, 0.030]:
			P.append(Vector2(f.x * s - f.z * e, f.z * s + f.x * e))
	P.append_array(extra)
	rig.strap(n.X, Geometry2D.convex_hull(P), -d)
	var bf: Vector3 = Vector3(0, 0, -1)
	if n.steel > 0.0:
		var sm: Vector3 = Vector3.ZERO
		for f: Vector3 in fs:
			sm += f
		bf = (-sm).normalized() if sm.length() > 0.3 else (fs[0] as Vector3).cross(Vector3.UP).normalized()
	else:
		for c: Vector3 in [Vector3(-1, 0, 0), Vector3(1, 0, 0), Vector3(0, 0, -1), Vector3(0, 0, 1)]:
			if not fs.has(c) and extra.is_empty() or (not extra.is_empty() and c.z > 0.5):
				bf = c
				break
	PoleKit.put(self, "buck", (n.X as Transform3D) * Transform3D(_bz(bf), bf * (_sup(n, atan2(bf.z, bf.x), d) + 0.001) + Vector3(0, -d, 0)), 60.0)

## Место прокалывающего зажима: отвод k, жила i (4 — несущая)
func _op(fm: Dictionary, k: int, i: int) -> Vector3:
	return _at(fm, 0.50 + 0.115 * k + 0.012 * (i % 2), 0.0 if i > 3 else FAN[i] * (fm.sgn as float), 0.0 if i > 3 else -0.087)

## Отвод: анкерный зажим и жилы вверх к магистрали
func _branch(n: Dictionary, m: Dictionary, fm: Dictionary, k: int, rig: PoleKit.Rig) -> void:
	var sub: bool = m.ln.cls == "d"
	_pa("pa25" if sub else "pa", m)
	_tie(_at(m, (m.J as float) + 0.02), m.dir, 0.5 if sub else 1.0)
	var y: float = ((n.X as Transform3D).affine_inverse() * (m.o as Vector3)).y
	var a0: float = _ang(n, m)
	if sub:      # четыре равные жилы держит сам зажим
		for i: int in 4:
			var c: Array = CORE4[i]
			var a: float = deg_to_rad(c[0])
			rig.tube("sip", PackedVector3Array([_jc(m, i), _at(m, 0.36, cos(a) * 0.0060 * (m.sgn as float), sin(a) * 0.0060), _at(m, 0.21, cos(a) * 0.0060 * (m.sgn as float), sin(a) * 0.0060)]), c[2], 7)
	else:
		rig.tube("sip", PackedVector3Array([_at(m, 0.43), _at(m, 0.6), _at(m, 0.78), _at(m, m.J)]), 0.0063)
	var N: int = 4 if sub else 5
	for i: int in N:
		var P: Array = []
		var l: float = [-0.012, 0.012, 0.024, -0.024, 0.0][i] * (m.sgn as float)
		var r: float = 0.0038 if sub else (CORE[i][2] if i < 4 else 0.0063)
		if sub:
			P = [_at(m, 0.13, l * 0.35, -0.004 if i > 1 else 0.004), _at(m, 0.085, l * 0.6, -0.012), _at(m, 0.045, l, -0.055)]
		elif i < 4:
			P = [_jc(m, i), _at(m, 0.72, l, -0.050), _at(m, 0.40, l, -0.062), _at(m, 0.16, l, -0.090)]
		else:
			P = [_at(m, 0.24), _at(m, 0.19, 0.0, -0.006), _at(m, 0.12, 0.0, -0.070)]
		if n.has("tgt"):      # стойка подстанции: жилы уходят в её изогнутый верх
			var T_: Transform3D = n.tgt
			P.append_array([T_ * Vector3(l * 0.5, -0.20 + 0.01 * i, 0.03), T_ * Vector3(l * 0.35, -0.08, 0), T_ * Vector3(l * 0.3, 0.02, 0)])
			rig.tube("sip", PoleKit.curve(P, 0.02), r)
			continue
		var j: int = i if i < 3 else (4 if i == 3 and sub else i)
		var q: Vector3 = _op(fm, k, j)
		var ym: float = ((n.X as Transform3D).affine_inverse() * (fm.o as Vector3)).y
		var gp: float = 0.045 + 0.011 * i
		P.append_array(_round(n, a0 + 0.35 * signf(wrapf(_ang(n, fm) - a0, -PI, PI)), _ang(n, fm), y - 0.06, ym - 0.26, gp))
		P.append_array([q - (fm.dir as Vector3) * 0.17 + Vector3(0, -0.095, 0), q - (fm.dir as Vector3) * 0.05 + Vector3(0, -0.034, 0), q + (fm.dir as Vector3) * 0.022 + Vector3(0, -0.032, 0)])
		rig.tube("sip", PoleKit.curve(P, 0.02), r, 7)
		PoleKit.put(self, "op", Transform3D(_bz(fm.dir), q), 70.0)

## Кабельный спуск: концевая муфта-перчатка, кабель по узкой грани на лентах, от земли до 2,5 м — стальная труба
func _down(n: Dictionary, fm: Dictionary, k: int, rig: PoleKit.Rig) -> void:
	var X: Transform3D = n.X
	var h: float = n.h
	var cx: float = 0.046
	var f: Callable = func(d: float, off: float) -> Vector3: return X * Vector3(cx, -d, -PoleKit.half(d) - off)
	var d0: float = 1.42
	rig.tube("rub", PackedVector3Array([f.call(d0 - 0.02, 0.019), f.call(4.0, 0.019), f.call(h - 2.62, 0.019), f.call(h - 2.50, 0.032), f.call(h - 2.40, 0.034)]), 0.0165, 14)
	rig.tube("plast", PackedVector3Array([f.call(d0 - 0.10, 0.022), f.call(d0 + 0.12, 0.020)]), 0.0215, 16)
	rig.tube("zinc", PackedVector3Array([f.call(h - 2.5, 0.0305), f.call(h * 0.86, 0.0305), f.call(h + 0.35, 0.0305)]), 0.0300, 20)
	rig.tube("plast", PackedVector3Array([f.call(h - 2.58, 0.030), f.call(h - 2.44, 0.0305)]), 0.0330, 20)
	var d: float = d0 + 0.35
	while d < h - 0.2:
		var pip: bool = d > h - 2.45
		var r: float = 0.0302 if pip else 0.0167
		var ex: PackedVector2Array = PackedVector2Array()
		for i: int in 12:
			ex.append(Vector2(cx, -PoleKit.half(d) - (0.0305 if pip else 0.019)) + Vector2.from_angle(TAU * i / 12.0) * r)
		_band(n, rig, d, [], ex)
		d += 0.92
	var a0: float = -PI / 2 + 0.35
	var ym: float = (X.affine_inverse() * (fm.o as Vector3)).y
	for i: int in 4:
		var j: int = i if i < 3 else 4
		var q: Vector3 = _op(fm, k, j)
		var u: float = [-0.011, 0.011, 0.011, -0.011][i]
		var w: float = [0.0, 0.0, 0.017, 0.017][i]
		var P: Array = [f.call(d0 - 0.06, 0.013 + w) + X.basis.x * u, f.call(d0 - 0.16, 0.016 + w * 1.4) + X.basis.x * u * 1.5, f.call(d0 - 0.42, 0.030 + w * 1.2) + X.basis.x * u * 2.0]
		P.append_array(_round(n, a0, _ang(n, fm), -d0 + 0.62, ym - 0.24, 0.045 + 0.011 * i))
		P.append_array([q - (fm.dir as Vector3) * 0.17 + Vector3(0, -0.095, 0), q - (fm.dir as Vector3) * 0.05 + Vector3(0, -0.034, 0), q + (fm.dir as Vector3) * 0.022 + Vector3(0, -0.032, 0)])
		rig.tube("sip", PoleKit.curve(P, 0.02), 0.0055, 8)
		rig.tube("plast", PackedVector3Array([P[0], P[1]]), 0.0082, 10)
		PoleKit.put(self, "op", Transform3D(_bz(fm.dir), q), 70.0)

## Стена здания: крюк, зажим, жилы в гофру, скобы, вводной щиток; низкое здание — трубостойка над кровлей
func _wall(e: Dictionary, B: Dictionary) -> void:
	var w: Vector3 = e.wall
	var n: Vector3 = e.n
	var g: float = e.g
	var rig: PoleKit.Rig = PoleKit.Rig.new()
	var Bn: Basis = _bz(n)
	var up: Vector3 = Vector3.UP
	_pa("pa25", B)
	_tie(_at(B, (B.J as float) + 0.02), B.dir, 0.5)
	var bx: Vector3 = Vector3(w.x, g + 1.52, w.z)
	PoleKit.put(self, "vru", Transform3D(Bn, bx))
	for i: int in 4:
		var a: float = deg_to_rad(CORE4[i][0])
		rig.tube("sip", PackedVector3Array([_jc(B, i), _at(B, 0.36, cos(a) * 0.006 * (B.sgn as float), sin(a) * 0.006), _at(B, 0.21, cos(a) * 0.006 * (B.sgn as float), sin(a) * 0.006)]), 0.0038, 7)
	var rr: float = 0.0140
	var ytop: float = w.y - 0.42
	var ax: Vector3 = Vector3(w.x, 0, w.z) + n * 0.0345
	if e.low:
		var pt: float = (B.o as Vector3).y + 0.30
		rr = 0.0210
		ax = Vector3(w.x, 0, w.z) + n * 0.050
		var c: Array = [ax + up * (pt - 0.10), ax + up * pt, ax + up * (pt + 0.055) + n * 0.03, ax + up * (pt + 0.045) + n * 0.10, ax + up * (pt - 0.02) + n * 0.125]
		var pp: PackedVector3Array = PackedVector3Array([ax + up * (bx.y + 0.29)])
		pp.append_array(PoleKit.curve(c, 0.012))
		rig.tube("zinc", pp, rr, 18)
		PoleKit.put(self, "bra", Transform3D(Bn, Vector3(w.x, (B.o as Vector3).y + 0.006, w.z) + n * 0.050 + n * 0.0))
		for s: float in [-0.0408, 0.0408]:
			var hl: PackedVector2Array = PackedVector2Array()
			for i: int in 20:
				hl.append(Vector2.from_angle(TAU * i / 20.0) * rr)
			hl.append_array(PackedVector2Array([Vector2(-0.030, 0.0082), Vector2(0.030, 0.0082)]))
			rig.strap(Transform3D(Bn, Vector3(w.x, (B.o as Vector3).y + 0.006, w.z) + n * 0.050), Geometry2D.convex_hull(hl), s)
		for i: int in 4:
			var P: Array = [_at(B, 0.13, 0.0, 0.004 * (i - 1.5)), _at(B, 0.09, 0.012 * (i - 1.5), -0.02), (B.o as Vector3) + n * 0.12 + Bn.x * 0.012 * (i - 1.5) + up * (-0.09 - 0.01 * i), ax + up * (pt - 0.22) + n * 0.135 + Bn.x * 0.004 * (i - 1.5), ax + up * (pt - 0.05) + n * 0.126 + Bn.x * 0.004 * (i - 1.5), ax + up * (pt + 0.0) + n * 0.123]
			rig.tube("sip", PoleKit.curve(P, 0.012), 0.0038, 7)
		ytop = w.y + 0.3
	else:
		PoleKit.put(self, "wbr", Transform3D(Bn, w))
		rig.tube("rub", PackedVector3Array([ax + up * (bx.y + 0.285), ax + up * ytop]), rr, 14)
		rig.tube("plast", PackedVector3Array([ax + up * (ytop - 0.045), ax + up * (ytop + 0.012), ax + up * (ytop + 0.035)]), 0.0172, 14)
		for i: int in 4:
			var u: Vector3 = Bn.x * [-0.0045, 0.0045, 0.0045, -0.0045][i] + n * [-0.0045, -0.0045, 0.0045, 0.0045][i]
			var P: Array = [_at(B, 0.13, 0.0, 0.004 * (i - 1.5)), _at(B, 0.085, 0.010 * (i - 1.5), -0.015), w + n * 0.150 + up * -0.105 + u * 2.2, w + n * 0.075 + up * -0.235 + u * 1.3, ax + up * (ytop + 0.075) + u, ax + up * (ytop - 0.01) + u]
			rig.tube("sip", PoleKit.curve(P, 0.012), 0.0038, 7)
		_tie(w + n * 0.075 + up * -0.235, (n * 0.45 + up).normalized(), 0.45)
	var y: float = ytop - 0.25
	while y > bx.y + 0.42:
		PoleKit.put(self, "clip", Transform3D(Bn.scaled_local(Vector3(rr / 0.014, 1.0, (ax - Vector3(w.x, 0, w.z)).length() / 0.0345)), Vector3(w.x, y, w.z)), 60.0)
		y -= 0.85
	rig.tube("rub", PackedVector3Array([bx + n * 0.10 + up * -0.285, bx + n * 0.10 + up * -0.36, bx + n * 0.02 + up * -0.46, bx + up * -0.47 - n * 0.05]), 0.0125, 12)
	rig.build(self, 90.0)

func _quad(X: Transform3D, w: float, h: float, uvr: Rect2, m: String, far: float) -> void:
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2(w, h)
	var A: Array = q.get_mesh_arrays()
	var U: PackedVector2Array = A[Mesh.ARRAY_TEX_UV]
	for i: int in U.size():
		U[i] = uvr.position + U[i] * uvr.size
	A[Mesh.ARRAY_TEX_UV] = U
	var ms: ArrayMesh = ArrayMesh.new()
	ms.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A)
	ms.surface_set_material(0, PoleKit.mat(m))
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.name = "pl_mark"
	mi.mesh = ms
	mi.transform = X
	mi.visibility_range_end = far
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi, true)

## Номер опоры, знак «Осторожно! Электрическое напряжение», марка стойки, выпуск заземления
var _no: Array = [0, 0]
func _marks(n: Dictionary, ten: bool = false) -> void:
	var X: Transform3D = n.X
	var h: float = n.h
	var i: int = _no[1 if ten else 0] % 24
	_no[1 if ten else 0] += 1
	var c: int = i + (24 if ten else 0)
	var rig: PoleKit.Rig = PoleKit.Rig.new()
	var d: float = h - 2.55
	var z: float = PoleKit.half(d) + 0.0022
	_quad(X * Transform3D(Basis.IDENTITY, Vector3(0, -d, z)), 0.172, 0.127, Rect2((c % 8 * 256 + 2) / 2048.0, (560 + c / 8 * 190 + 2) / 2048.0, 252.0 / 2048.0, 186.0 / 2048.0), "marks", 90.0)
	for s: float in [-0.050, 0.050]:
		rig.strap(X, PoleKit.section(d + s, 0.0004), -d - s, 0.010)
	d = h - 2.92
	_quad(X * Transform3D(Basis.IDENTITY, Vector3(0, -d, PoleKit.half(d) + 0.0016)), 0.165, 0.165, Rect2(1040.0 / 2048.0, 0.0, 500.0 / 2048.0, 500.0 / 2048.0), "marks", 90.0)
	d = h - 1.45
	_quad(X * Transform3D(Basis(Vector3.UP, PI / 2) * Basis(Vector3(0, 0, 1), PI / 2), Vector3(PoleKit.WP - 0.0028, -d, 0.0)), 0.62, 0.16, Rect2(0.0, 270.0 / 2048.0, 1000.0 / 2048.0, 260.0 / 2048.0), "stencil", 60.0)
	rig.build(self, 70.0)
	PoleKit.put(self, "gnd", X * Transform3D(Basis(Vector3.UP, PI), Vector3(-0.045, -h, -PoleKit.half(h))), 60.0)

## Железобетонная стойка СВ; h — над землёй; возвращает верх
func _pole(x: float, z: float, h: float, yaw := 0.0) -> Vector3:
	var y: float = _g(x, z)
	var top: Vector3 = Vector3(x, y + h, z)
	var mi: MeshInstance3D = PoleKit.put(self, "post", Transform3D(Basis(Vector3.UP, yaw), top), 1200.0)
	mi.set_instance_shader_parameter("h_gr", h)
	var b0: StaticBody3D = StaticBody3D.new()
	var cs: CollisionShape3D = CollisionShape3D.new()
	var bx: BoxShape3D = BoxShape3D.new()
	bx.size = Vector3(0.185, h, 0.24)
	cs.shape = bx
	cs.position.y = -h * 0.5
	b0.add_child(cs)
	b0.transform = mi.transform
	add_child(b0)
	return top

var _cm: StandardMaterial3D = null
func _conc() -> StandardMaterial3D:
	if _cm == null:
		_cm = StandardMaterial3D.new()
		_cm.albedo_texture = load(PoleKit.DIR + "conc_d.jpg")
		_cm.albedo_color = Color(1.25, 1.22, 1.16)
		_cm.normal_enabled = true
		_cm.normal_texture = load(PoleKit.DIR + "conc_n.jpg")
		_cm.roughness = 0.9
		_cm.metallic_specular = 0.35
		_cm.uv1_triplanar = true
		_cm.uv1_world_triplanar = true
		_cm.uv1_scale = Vector3.ONE * 0.7
	return _cm

const KTP := Vector2(243.0, 121.0)
const ROW_Z := 129.6
const ROW_N := [211.0, 232.0, 250.0, 274.0, 297.0, 322.0, 346.0, 372.0, 398.0, 424.0]      # свои опоры за оградой: ряд деревьев у дороги выше фонарей
func _town() -> void:
	# вдоль дороги, по столбам за обочиной
	for i: int in ROW_N.size() - 1:
		_link(_row(ROW_N[i]), _row(ROW_N[i + 1]), 0.016)
	var L4: Array = [262.0, 284.5, 307.0, 329.5]
	for i: int in 3:
		_link(hook(L4[i], 152.0), hook(L4[i + 1], 152.0), 0.016)
	# через дорогу — только в просветах между деревьями; фонари стоянки и АБК питаются кабелем в земле
	_link(_row(250.0), hook(262.0, 152.0), 0.0165, true)
	_link(_row(297.0), hook(307.0, 152.0), 0.0170, true)
	_west()
	_nd[_row(346.0)].cab = true
	drop(_row(211.0), Vector2(202.0, 164.5))
	drop(_row(211.0), Vector2(219.5, 162.0))
	drop(hook(262.0, 152.0), Vector2(256.0, 157.0))
	drop(hook(284.5, 152.0), Vector2(283.0, 157.0))
	drop(hook(307.0, 152.0), Vector2(310.0, 157.0))

## Ремонтная зона: ряд опор за складом и РМУ, вводы на их фасады; с последней опоры кабель уходит в землю к мойке
func _west() -> void:
	var P: Array = [_row(211.0)]
	for q: Vector2 in [Vector2(204.6, 116.5), Vector2(170.0, 116.5), Vector2(144.0, 116.5)]:
		if T.zone_at(q.x, q.y) == 3:
			report.append("опора %.0f,%.0f на дороге" % [q.x, q.y])
		P.append(_node(q))
		_link(P[-2], q, 0.016)
	drop(P[1], Vector2(188.0, 108.06), Vector3.BACK, 6.4)
	drop(P[3], Vector2(139.0, 107.06), Vector3.BACK, 6.6)
	_nd[P[1]].cab = true      # опора стоит рядом с навесом площадки отходов (x 178,6…201,4), а не под ним (заказчик, IMG_2824)

## Линия 10 кВ: опоры каждые 48–52 м, три провода АС-70 треугольником на штыревых изоляторах, концевая опора с подкосом у подстанции
func _line10() -> void:
	var c: Vector2 = KTP
	var g: float = _g(c.x, c.y)
	_ktp(c, g)
	var js: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(PoleKit.DIR + "poles.json"))
	var P: Array = []
	var xs: Array = [c.x + 9.0]
	while xs[-1] < 960.0:
		xs.append(xs[-1] + 50.0)
	var zf: Callable = func(x: float) -> float: return 121.0 - 9.0 * smoothstep(300.0, 420.0, x)
	for i: int in xs.size():
		var x: float = xs[i]
		var z: float = zf.call(x)
		var h: float = 10.2 if i < 3 else 8.5
		var top: Vector3 = _pole(x, z, h, 0.0)
		var X: Transform3D = Transform3D(Basis.IDENTITY, top)
		var tops: Array = []
		if i == 0:
			_end10(X, js, tops, Vector3(c.x + 1.0, g + 3.03, c.y))
		else:
			PoleKit.put(self, "trav", X, 220.0)
			for q: Array in js.tops:
				tops.append(X * Vector3(q[0], q[1], q[2]))
		_marks({"X": X, "h": h}, true)
		P.append(tops)
	for i: int in P.size() - 1:
		for j: int in 3:
			wire(P[i][j], P[i + 1][j], 0.72, 0.0057, AC, 6.0)

## Концевая анкерная опора: две траверсы, гирлянды в обе стороны, шлейфы под ними, подкос со стороны линии; к подстанции — ослабленный пролёт
func _end10(X: Transform3D, js: Dictionary, tops: Array, kt: Vector3) -> void:
	var rig: PoleKit.Rig = PoleKit.Rig.new()
	var bk: Transform3D = X * Transform3D(Basis(Vector3.UP, PI), Vector3.ZERO)
	PoleKit.put(self, "travs", X, 220.0)
	PoleKit.put(self, "travs", bk, 220.0)
	for j: int in 3:
		var q: Array = js.eye_travs[j]
		var e: Vector3 = X * Vector3(q[0], q[1], q[2])
		var e2: Vector3 = X * Vector3(-(q[0] as float), q[1], q[2])
		var d: Vector3 = Vector3(1, -0.058, 0).normalized()
		var k: Vector3 = kt + Vector3(0, 0, [-0.45, 0.45, 0.0][j])
		var d2: Vector3 = (k - e2).normalized()
		d2 = (d2 + Vector3(0, -0.06, 0)).normalized()
		PoleKit.put(self, "str2", Transform3D(_bz(d), e), 220.0)
		PoleKit.put(self, "str2", Transform3D(_bz(d2), e2), 220.0)
		var a: Vector3 = e + d * 0.47 + Vector3(0, 0.019, 0)
		var b: Vector3 = e2 + d2 * 0.47 + Vector3(0, 0.019, 0)
		tops.append(a)
		wire(b, k, 0.05, 0.0057, AC, 0.0)
		var s: float = signf(q[2]) * 0.0 + (0.24 if q[2] == 0 else 0.0)      # средний шлейф обходит стойку сбоку
		var M_: Vector3 = X * Vector3(0, (q[1] as float) - 0.42, (q[2] as float) + s)
		rig.tube("alu", PoleKit.curve([a + d * 0.10 + Vector3(0, -0.004, 0), a, a - d * 0.16 + Vector3(0, -0.10, 0), M_ + Vector3(0.22, 0.03, 0), M_, M_ + Vector3(-0.22, 0.03, 0), b - d2 * 0.16 + Vector3(0, -0.10, 0), b, b + d2 * 0.10 + Vector3(0, -0.004, 0)], 0.03), 0.0057)
	# подкос
	var ft: Vector3 = X.origin + Vector3(3.5, 0, 0)
	ft.y = _g(ft.x, ft.z)
	var tp: Vector3 = X * Vector3(0.24, -1.75, 0)
	var u: Vector3 = (tp - ft).normalized()
	var zz: Vector3 = Vector3(0, 0, 1)
	var mi: MeshInstance3D = PoleKit.put(self, "post", Transform3D(Basis(zz.cross(-u).normalized() * -1.0, u, zz), tp), 1200.0)
	mi.set_instance_shader_parameter("h_gr", tp.distance_to(ft))
	for dy: float in [-1.72, -1.98]:
		var w: float = 0.052 - (dy + 1.72) * 0.30
		rig.strap(X, Geometry2D.convex_hull(PoleKit.section(-dy, 0.004) + PackedVector2Array([Vector2(0.27 + w, 0.085), Vector2(0.27 + w, -0.085)])), dy, 0.060, 0.008)
	rig.build(self, 220.0)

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
	for j in 3: k.lathe(PoleKit.mat("porc"), PackedVector2Array([Vector2(0.0, 0.0), Vector2(0.07, 0.0), Vector2(0.045, 0.05), Vector2(0.085, 0.09), Vector2(0.045, 0.14), Vector2(0.080, 0.19), Vector2(0.04, 0.24), Vector2(0.070, 0.29), Vector2(0.03, 0.36), Vector2(0.0, 0.40)]), o + Vector3(1.0, 2.62, (j - 1) * 0.45), 14)
	k.build(self); _mast(o + Vector3(-0.9, 0, -0.6))
	for s in [-1.0, 1.0]: var p := Kit.plate("КТП-1  10/0,4 кВ\n250 кВА", 0.52, 0.20, Color(0.94, 0.94, 0.92), Color(0.05, 0.05, 0.06)); p.position = o + Vector3(-0.62, 1.95, s * 1.062); p.rotation.y = 0.0 if s > 0.0 else PI; add_child(p); var w := Kit.plate("НЕ ВЛЕЗАЙ\nУБЬЁТ", 0.34, 0.24, Color(0.96, 0.78, 0.05), Color(0.05, 0.05, 0.05)); w.position = o + Vector3(0.62, 1.75, s * 1.062); w.rotation.y = p.rotation.y; add_child(w)
	var b := StaticBody3D.new(); var cs := CollisionShape3D.new(); var bx := BoxShape3D.new(); bx.size = Vector3(2.7, 2.6, 2.2); cs.shape = bx; cs.position = o + Vector3(0, 1.3, 0); b.add_child(cs); add_child(b)
	if T.zone_at(c.x, c.y) != 0: report.append("КТП не на свободной земле: зона %d" % T.zone_at(c.x, c.y))

## Трубостойка на крыше подстанции: выход магистралей СИП к опорам 232 и 250
func _mast(p: Vector3) -> void:
	var rig: PoleKit.Rig = PoleKit.Rig.new()
	var q: Vector2 = Vector2(p.x, p.z)
	var c: Array = [Vector3(0, 4.90, 0), Vector3(0, 5.05, 0), Vector3(0.05, 5.13, 0.02), Vector3(0.14, 5.12, 0.05), Vector3(0.185, 5.03, 0.07)]
	var pp: PackedVector3Array = PackedVector3Array([p + Vector3(0, 2.55, 0)])
	pp.append_array(PoleKit.curve(c.map(func(v3: Vector3) -> Vector3: return p + v3), 0.012))
	rig.tube("zinc", pp, 0.036, 20)
	rig.tube("rub", PackedVector3Array([p + Vector3(0, 2.60, 0), p + Vector3(0, 2.66, 0), p + Vector3(0, 2.70, 0)]), 0.052, 20)
	rig.build(self, 120.0)
	_nd[q] = {"q": q, "h": 4.72, "steel": 0.036, "yaw": 0.0, "main": [], "br": [], "cab": false, "id": _nd.size(), "top": p + Vector3(0, 4.90, 0), "tgt": Transform3D(Basis.IDENTITY, p + Vector3(0.187, 5.02, 0.071))}
	for x: float in [232.0, 250.0]:
		_link(q, _row(x), 0.014, true)
