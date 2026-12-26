class_name MachineKit
extends RefCounted
## Детали машин поверх Kit: панели с окнами любой формы, стёкла с уплотнителем, гнутые поручни, гладкие шланги, приборы, кресло, рычаги, гусеница из башмаков.
## Оси машины: x — влево, y — вверх, z — вперёд. M — материалы по имени, F — местные оси детали.
var k := Kit.new(); var F := Transform3D.IDENTITY; var M := {}; var _bm := BoxMesh.new()

static func paint(c: Color, worn := false) -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.albedo_color = c; GlbModel._pbr(m, "paint_x_worn" if worn else "paint_x"); m.detail_enabled = false; return m      # краска чистая: пыль и грязь накладывает vehicle_dirt, вторая пятнистая текстура под ней давала «разводы»
static func plain(c: Color, r: float, met := 0.0, sp := 0.5) -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.albedo_color = c; m.roughness = r; m.metallic = met; m.metallic_specular = sp; return m
static func glow(c: Color) -> StandardMaterial3D:
	var m := plain(c, 0.12); m.emission_enabled = true; m.emission = c; m.emission_energy_multiplier = 0.0; return m
## Общие материалы: корпусную краску и тёмную краску задаёт машина
func mats(body: Color, dark: Color) -> void:
	M = {"body": paint(body), "dark": paint(dark, true), "steel": plain(Color(0.30, 0.305, 0.31), 0.48, 0.85), "bright": plain(Color(0.62, 0.63, 0.65), 0.22, 1.0), "track": plain(Color(0.20, 0.185, 0.17), 0.62, 0.65), "rubber": plain(Color(0.028, 0.028, 0.030), 0.88, 0.0, 0.3),
		"hose": plain(Color(0.022, 0.022, 0.024), 0.55, 0.0, 0.4), "black": plain(Color(0.030, 0.031, 0.034), 0.62), "liner": plain(Color(0.115, 0.118, 0.125), 0.72), "liner2": plain(Color(0.33, 0.33, 0.325), 0.70), "cloth": plain(Color(0.052, 0.055, 0.064), 0.95, 0.0, 0.2), "chrome": plain(Color(0.80, 0.81, 0.83), 0.10, 1.0),
		"white": plain(Color(0.78, 0.78, 0.76), 0.5), "red": plain(Color(0.50, 0.03, 0.02), 0.4), "green": plain(Color(0.03, 0.26, 0.07), 0.4), "amber": glow(Color(0.85, 0.36, 0.03)), "lens": glow(Color(0.86, 0.87, 0.84)), "screen": glow(Color(0.10, 0.17, 0.20)), "core": plain(Color(0.045, 0.046, 0.048), 0.55, 0.6),
		"galv": plain(Color(0.50, 0.51, 0.52), 0.42, 0.9), "glass": TexLib.car_glass(Color(0.93, 0.952, 0.945), 0.38),
		"mirror": CarLook.metal(Color(0.93, 0.94, 0.95), 0.02, 0.05)}      # зеркало заднего вида: отражение своим лучом — видно то, что сзади
	# фара как настоящая: зеркальный отражатель под прозрачным стеклом (заказчик 25.12.2026: «Почему фары белые?» — был плоский белый материал)
	var lr := M.lens as StandardMaterial3D; lr.albedo_color = Color(0.60, 0.62, 0.65); lr.metallic = 0.95; lr.roughness = 0.13
	var lg := StandardMaterial3D.new(); lg.resource_name = "lensglass"; lg.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; lg.albedo_color = Color(0.72, 0.78, 0.80, 0.17); lg.roughness = 0.02; lg.metallic_specular = 0.95; M["lensglass"] = lg
	(M.screen as StandardMaterial3D).emission_energy_multiplier = 0.9

func add(m: String, arr: Array, x: Transform3D) -> void:
	if (M[m] as Material).resource_name == "" and M[m] is BaseMaterial3D: (M[m] as Material).resource_name = m      # по имени Weathering узнаёт краску, металл и резину
	k._append(M[m], arr, F * x)
func bx(m: String, s: Vector3, p: Vector3, r := Vector3.ZERO) -> void:
	_bm.size = s; add(m, _bm.get_mesh_arrays(), Kit.xform(p, r))
## Брус со снятыми кромками: e — фаска
func rbx(m: String, s: Vector3, p: Vector3, e := 0.02, r := Vector3.ZERO) -> void:
	var a := s.z * 0.5 - e; var b := s.y * 0.5 - e; var P := PackedVector2Array()
	for q: Vector2 in [Vector2(1, 1), Vector2(-1, 1), Vector2(-1, -1), Vector2(1, -1)]:
		var a0 := q.angle() - PI / 4.0
		for t in 4: var an := a0 + t * PI / 6.0; P.append(Vector2(q.x * a, q.y * b) + Vector2(cos(an), sin(an)) * e)
	add(m, Kit.prism(P, s.x - e * 1.2, e * 0.6), Kit.xform(p, r))
static func along(a: Vector3, b: Vector3) -> Transform3D:
	var z := (b - a).normalized(); var up := Vector3.UP if absf(z.y) < 0.95 else Vector3.RIGHT; var x := up.cross(z).normalized(); return Transform3D(Basis(x, z.cross(x), z), (a + b) * 0.5)
func bar(m: String, a: Vector3, b: Vector3, w: float, h: float) -> void:
	if a.distance_to(b) < 0.004: return
	_bm.size = Vector3(w, h, a.distance_to(b)); add(m, _bm.get_mesh_arrays(), along(a, b))
## Цилиндр от точки к точке
func cyl(m: String, a: Vector3, b: Vector3, r: float, seg := 20, r2 := -1.0) -> void:
	var c := CylinderMesh.new(); c.bottom_radius = r; c.top_radius = r if r2 < 0.0 else r2; c.height = a.distance_to(b); c.radial_segments = seg; c.rings = 1
	var x := along(a, b); add(m, c.get_mesh_arrays(), Transform3D(Basis(x.basis.x, x.basis.z, -x.basis.y), x.origin))
## Тело вращения вокруг оси a→b: P — (радиус, расстояние от a)
func turn(m: String, a: Vector3, b: Vector3, P: Array, seg := 28) -> void:
	var d := (b - a).normalized(); var y := Vector3.UP if absf(d.y) < 0.95 else Vector3.RIGHT; var z := d.cross(y).normalized(); var B := Basis(d, z.cross(d), z)
	var g := Kit.new(); g.lathe(M[m], PackedVector2Array(P), Vector3.ZERO, seg); for q in g._surf: add(m, _raw(g._surf[q]), Transform3D(B, a))
static func _raw(S: Dictionary) -> Array:
	var arr := []; arr.resize(Mesh.ARRAY_MAX); arr[Mesh.ARRAY_VERTEX] = S.v; arr[Mesh.ARRAY_NORMAL] = S.n; arr[Mesh.ARRAY_TEX_UV] = S.uv; arr[Mesh.ARRAY_INDEX] = S.i; return arr
## Гладкая труба или шланг по точкам
func tb(m: String, pts: Array, r: float, seg := 8, caps := true) -> void: add(m, tube(pts, r, seg, caps), Transform3D.IDENTITY)
static func tube(pts: Array, r: float, seg := 8, caps := true) -> Array:
	var V := PackedVector3Array(); var N := PackedVector3Array(); var U := PackedVector2Array(); var I := PackedInt32Array(); var n := pts.size(); var t0: Vector3 = (pts[1] - pts[0]).normalized(); var u := t0.cross(Vector3.UP if absf(t0.y) < 0.9 else Vector3.RIGHT).normalized(); var L := 0.0
	for i in n:
		var t: Vector3 = ((pts[mini(i + 1, n - 1)] - pts[maxi(i - 1, 0)]) as Vector3).normalized(); if t == Vector3.ZERO: t = t0
		u = (u - t * u.dot(t)).normalized(); var w := t.cross(u); if i > 0: L += (pts[i] as Vector3).distance_to(pts[i - 1])
		for s in seg + 1: var a := TAU * s / seg; var d := u * cos(a) + w * sin(a); V.append(pts[i] + d * r); N.append(d); U.append(Vector2(float(s) / seg, L))
	for i in n - 1:
		for s in seg: var a := i * (seg + 1) + s; var b := a + seg + 1; I.append_array([a, b, a + 1, a + 1, b, b + 1])
	if caps:
		for e in 2:
			var c: Vector3 = pts[0] if e == 0 else pts[-1]; var d: Vector3 = ((pts[0] - pts[1]) if e == 0 else (pts[-1] - pts[-2])).normalized(); var o := V.size(); V.append(c); N.append(d); U.append(Vector2.ZERO)
			for s in seg + 1: V.append(V[(0 if e == 0 else (n - 1) * (seg + 1)) + s]); N.append(d); U.append(Vector2.ZERO)
			for s in seg: I.append_array([o, o + 1 + s, o + 2 + s] if e == 0 else [o, o + 2 + s, o + 1 + s])
	var arr := []; arr.resize(Mesh.ARRAY_MAX); arr[Mesh.ARRAY_VERTEX] = V; arr[Mesh.ARRAY_NORMAL] = N; arr[Mesh.ARRAY_TEX_UV] = U; arr[Mesh.ARRAY_INDEX] = I; return arr
## Скруглённый прямоугольник 2a × 2b в плоскости z — сечение для loft; hoop_z — окружность для сварного шва
static func rrect_z(a: float, b: float, r: float, z: float) -> PackedVector3Array:
	var o := PackedVector3Array(); for q: Vector2 in rrect(-a, -b, a, b, r): o.append(Vector3(q.x, q.y, z))
	return o
static func hoop_z(r: float, z: float, n := 32) -> Array:
	var o := []; for i in n + 1: var t := TAU * i / n; o.append(Vector3(cos(t) * r, sin(t) * r, z))
	return o
static func bend(P: Array, R: float, q := 6) -> Array:
	var o := [P[0]]
	for i in range(1, P.size() - 1):
		var a: Vector3 = (P[i - 1] - P[i]).normalized() * minf(R, P[i].distance_to(P[i - 1]) * 0.49); var b: Vector3 = (P[i + 1] - P[i]).normalized() * minf(R, P[i].distance_to(P[i + 1]) * 0.49)
		for t in q + 1: var u := float(t) / q; o.append((P[i] + a) * (1.0 - u) * (1.0 - u) + P[i] * 2.0 * u * (1.0 - u) + (P[i] + b) * u * u)
	o.append(P[-1]); return o
## Поручень-скоба с закруглёнными углами: стойки в a и b, высота h, средняя перекладина
func hoop(a: Vector3, b: Vector3, h := 1.0, r := 0.021, mid := true, m := "body") -> void:
	var U := Vector3(0, h, 0); tb(m, bend([a, a + U, b + U, b], 0.13), r, 10); if mid: tb(m, [a + U * 0.5, b + U * 0.5], r * 0.8, 8)
	for p: Vector3 in [a, b]: bx("dark", Vector3(0.09, 0.14, 0.09), p + Vector3(0, 0.05, 0))

# ---------- панели и окна ----------
static func rrect(x0: float, y0: float, x1: float, y1: float, r: float) -> PackedVector2Array: return rpoly([Vector2(x0, y0), Vector2(x1, y0), Vector2(x1, y1), Vector2(x0, y1)], r)
## Многоугольник со скруглёнными углами
static func rpoly(P: Array, r: float, q := 5) -> PackedVector2Array:
	var o := PackedVector2Array(); var n := P.size()
	for i in n:
		var c: Vector2 = P[i]; var a: Vector2 = (P[(i + n - 1) % n] - c); var b: Vector2 = (P[(i + 1) % n] - c); var ra := minf(r, minf(a.length(), b.length()) * 0.45); a = c + a.normalized() * ra; b = c + b.normalized() * ra
		for t in q + 1: var u := float(t) / q; o.append(a * (1.0 - u) * (1.0 - u) + c * 2.0 * u * (1.0 - u) + b * u * u)
	return o
static func ccw(P: PackedVector2Array) -> PackedVector2Array:
	var s := 0.0; for i in P.size(): s += P[i].cross(P[(i + 1) % P.size()])
	if s < 0.0: P.reverse()
	return P
## Лист толщиной th с проёмами. X — оси листа: x, y — в плоскости, z — наружу; лицо в z = 0
func pan(m: String, X: Transform3D, outer: PackedVector2Array, holes: Array = [], th := 0.04, back := "") -> void:
	outer = ccw(outer); var pc: Array = [outer]
	for h: PackedVector2Array in holes:
		var c := Vector2.ZERO; for p in h: c += p / h.size()
		var nx: Array = []
		for q: PackedVector2Array in pc:
			for sd in 2:
				var box := PackedVector2Array([Vector2(c.x - 50.0 * (1 - sd), -50), Vector2(c.x + 50.0 * sd, -50), Vector2(c.x + 50.0 * sd, 50), Vector2(c.x - 50.0 * (1 - sd), 50)])
				for w in Geometry2D.intersect_polygons(q, box): for v in Geometry2D.clip_polygons(w, h): nx.append(v)
		pc = nx
	for sd in 2:
		var V := PackedVector3Array(); var N := PackedVector3Array(); var U := PackedVector2Array(); var I := PackedInt32Array(); var z := -th * sd
		for q: PackedVector2Array in pc:
			var tr := Geometry2D.triangulate_polygon(ccw(q)); var o := V.size(); var g := ccw(q)
			for p in g: V.append(Vector3(p.x, p.y, z)); N.append(Vector3(0, 0, 1 - 2 * sd)); U.append(p)
			for i in range(0, tr.size(), 3):
				var a := tr[i]; var b := tr[i + 1]; var c := tr[i + 2]; var up := (g[b] - g[a]).cross(g[c] - g[a]) > 0.0
				I.append_array([o + a, o + c, o + b] if up == (sd == 0) else [o + a, o + b, o + c])
		_put(back if back != "" and sd == 1 else m, V, N, U, I, X)
	var V := PackedVector3Array(); var N := PackedVector3Array(); var U := PackedVector2Array(); var I := PackedInt32Array(); var R: Array = [outer]
	for h: PackedVector2Array in holes: var c := ccw(h.duplicate()); c.reverse(); R.append(c)
	for q: PackedVector2Array in R:
		for i in q.size():
			var a := q[i]; var b := q[(i + 1) % q.size()]; var d := b - a; if d.length() < 1e-5: continue
			var nn := Vector3(d.y, -d.x, 0).normalized(); var o := V.size(); V.append_array([Vector3(a.x, a.y, 0), Vector3(b.x, b.y, 0), Vector3(b.x, b.y, -th), Vector3(a.x, a.y, -th)]); for e in 4: N.append(nn); U.append(Vector2.ZERO)
			I.append_array([o, o + 1, o + 2, o, o + 2, o + 3])
	_put(m, V, N, U, I, X)
func _put(m: String, V: PackedVector3Array, N: PackedVector3Array, U: PackedVector2Array, I: PackedInt32Array, X: Transform3D) -> void:
	if I.is_empty(): return
	var arr := []; arr.resize(Mesh.ARRAY_MAX); arr[Mesh.ARRAY_VERTEX] = V; arr[Mesh.ARRAY_NORMAL] = N; arr[Mesh.ARRAY_TEX_UV] = U; arr[Mesh.ARRAY_INDEX] = I; add(m, arr, X)
## Стекло с чёрным уплотнителем в проёме h листа X
func pane(X: Transform3D, h: PackedVector2Array, z := -0.018, m := "glass", g := 0.013) -> void:
	pan(m, X.translated_local(Vector3(0, 0, z)), h, [], 0.005); var P := []; for p in h: P.append(X * Vector3(p.x, p.y, 0.002))
	P.append(P[0]); P.append(P[1]); tb("rubber", P, g, 6, false)
## Зеркало заднего вида: голова в точке c развёрнута так, чтобы из глаза eye был виден вид назад to (угол падения = углу отражения)
static func aim(c: Vector3, eye: Vector3, to := Vector3(0, -0.03, -1)) -> Transform3D: return Transform3D(Basis.looking_at(((eye - c).normalized() + to.normalized()).normalized(), Vector3.UP), c)
func mir(c: Vector3, eye: Vector3, w: float, h: float, d := 0.05, to := Vector3(0, -0.03, -1), m := "black") -> void:
	var F0 := F; F = F0 * aim(c, eye, to); rbx(m, Vector3(w, h, d), Vector3.ZERO, d * 0.38); pan("mirror", sheet(Vector3(0, 0, -d * 0.5 - 0.0015), Vector3.LEFT, Vector3.UP), rrect(0.013 - w * 0.5, 0.013 - h * 0.5, w * 0.5 - 0.013, h * 0.5 - 0.013, minf(w, h) * 0.12), [], 0.002); F = F0
## Оси листа: o — начало, u — вправо по листу, v — вверх
static func sheet(o: Vector3, u: Vector3, v: Vector3) -> Transform3D: var x := u.normalized(); var z := x.cross(v).normalized(); return Transform3D(Basis(x, z.cross(x), z), o)

## Оболочка по сечениям: R — кольца точек с одинаковым числом вершин; гладко вдоль кольца при изломе меньше 40°, торцы закрыты
func loft(m: String, R: Array, caps := true) -> void:
	var V := PackedVector3Array(); var N := PackedVector3Array(); var U := PackedVector2Array(); var I := PackedInt32Array(); var n: int = (R[0] as PackedVector3Array).size(); var ce: Array = []
	for r: PackedVector3Array in R:
		var c := Vector3.ZERO
		for p in r: c += p / n
		ce.append(c)      # отдельной строкой: внутри однострочного цикла центр добавлялся после каждой точки
	for j in R.size() - 1:
		var a: PackedVector3Array = R[j]; var b: PackedVector3Array = R[j + 1]; var fn: Array = []; var mid: Vector3 = (ce[j] + ce[j + 1]) * 0.5
		for i in n:
			var q := (i + 1) % n; var w := (b[q] - a[i]).cross(b[i] - a[q]); if w.length() < 1e-9: w = (a[q] - a[i]).cross(b[i] - a[i])
			w = w.normalized(); if w.dot((a[i] + a[q] + b[i] + b[q]) * 0.25 - mid) < 0.0: w = -w
			fn.append(w)
		for i in n:
			var q := (i + 1) % n; var f: Vector3 = fn[i]; var pr: Vector3 = fn[(i + n - 1) % n]; var nx: Vector3 = fn[q]; var na := (f + pr).normalized() if f.dot(pr) > 0.77 else f; var nb := (f + nx).normalized() if f.dot(nx) > 0.77 else f
			var o := V.size(); V.append_array([a[i], a[q], b[q], b[i]]); N.append_array([na, nb, nb, na]); for e: Vector3 in [a[i], a[q], b[q], b[i]]: U.append(Vector2(e.x + e.z, e.y))
			var fl := (a[q] - a[i]).cross(b[q] - a[i]) + (b[q] - a[i]).cross(b[i] - a[i]); I.append_array([o, o + 2, o + 1, o, o + 3, o + 2] if fl.dot(f) > 0.0 else [o, o + 1, o + 2, o, o + 2, o + 3])
	if caps:
		for e in 2:
			var r: PackedVector3Array = R[0] if e == 0 else R[-1]; var c: Vector3 = ce[0] if e == 0 else ce[-1]; var ou: Vector3 = c - (ce[1] if e == 0 else ce[-2]); var o := V.size(); var nn := Vector3.ZERO
			for i in n: nn += (r[i] - c).cross(r[(i + 1) % n] - c)
			nn = nn.normalized(); var sw := nn.dot(ou) < 0.0; if sw: nn = -nn
			V.append(c); N.append(nn); U.append(Vector2(c.x, c.z))
			for i in n: V.append(r[i]); N.append(nn); U.append(Vector2(r[i].x, r[i].z))
			for i in n: I.append_array([o, o + 1 + i, o + 1 + (i + 1) % n] if sw else [o, o + 1 + (i + 1) % n, o + 1 + i])
	_put(m, V, N, U, I, Transform3D.IDENTITY)
## Гнутый лист: профиль P (z, y) вдоль x0…x1, толщина th — вправо по ходу профиля
func strip(m: String, P: Array, x0: float, x1: float, th: float) -> void:
	var R: Array = []; var n := P.size()
	for i in n:
		var t: Vector2 = (P[mini(i + 1, n - 1)] - P[maxi(i - 1, 0)]); t = t.normalized(); var p: Vector2 = P[i]; var q := p + Vector2(t.y, -t.x) * th
		R.append(PackedVector3Array([Vector3(x0, p.y, p.x), Vector3(x1, p.y, p.x), Vector3(x1, q.y, q.x), Vector3(x0, q.y, q.x)]))
	loft(m, R)
## Кольцо в плане: скруглённый прямоугольник x0…x1, z0…z1 на высоте y
static func ring(x0: float, z0: float, x1: float, z1: float, r: float, y: float) -> PackedVector3Array:
	var P := PackedVector3Array(); for p in rrect(x0, z0, x1, z1, r): P.append(Vector3(p.x, y, p.y))
	return P
## Лист по четырём точкам (снаружи — против часовой), можно слегка кривой; edge — уплотнитель по краю
func quad(m: String, P: Array, edge := 0.0) -> void:
	var V := PackedVector3Array(); var N := PackedVector3Array(); var U := PackedVector2Array(); var I := PackedInt32Array(); var n := ((P[2] - P[0]) as Vector3).cross(P[3] - P[1]).normalized()
	for s in 2:
		var o := V.size(); for p: Vector3 in P: V.append(p - n * 0.003 * s); N.append(n if s == 0 else -n); U.append(Vector2.ZERO)
		I.append_array([o, o + 2, o + 1, o, o + 3, o + 2] if s == 0 else [o, o + 1, o + 2, o, o + 2, o + 3])
	_put(m, V, N, U, I, Transform3D.IDENTITY); if edge > 0.0: tb("rubber", P + [P[0]], edge, 6, false)

# ---------- гнутый лист ----------
## Гладкая кривая по точкам без выбросов (монотонный кубический сплайн)
static func pchip(X: Array, Y: Array, x: float) -> float:
	var n := X.size()
	if x <= X[0]: return Y[0]
	if x >= X[n - 1]: return Y[n - 1]
	var i := 0
	while x > X[i + 1]: i += 1
	var h: float = X[i + 1] - X[i]; var d: float = (Y[i + 1] - Y[i]) / h; var a := d; var b := d
	if i > 0: a = _hm((Y[i] - Y[i - 1]) / (X[i] - X[i - 1]), d)
	if i < n - 2: b = _hm(d, (Y[i + 2] - Y[i + 1]) / (X[i + 2] - X[i + 1]))
	var t: float = (x - X[i]) / h; var t2 := t * t; var t3 := t2 * t
	return Y[i] * (2.0 * t3 - 3.0 * t2 + 1.0) + a * h * (t3 - 2.0 * t2 + t) + Y[i + 1] * (3.0 * t2 - 2.0 * t3) + b * h * (t3 - t2)
static func _hm(a: float, b: float) -> float: return 0.0 if a * b <= 0.0 else 2.0 * a * b / (a + b)
## Равномерные линии сетки a…b с шагом не больше d
static func lin(a: float, b: float, d: float) -> Array:
	var n := maxi(1, int(ceil(absf(b - a) / d - 1e-4))); var R := []
	for i in n + 1: R.append(lerpf(a, b, float(i) / n))
	return R
## Лист по поверхности f(u, v) → точка (наружу ∂u × ∂v) с проёмами любой формы: outer и holes — контуры в осях (u, v), us и vs — линии сетки.
## off — смещение наружу, th — толщина внутрь, back — материал изнанки. На линиях vs допускается излом поверхности (нормали считаются внутри клетки)
func skin(m: String, f: Callable, outer: PackedVector2Array, holes: Array, us: Array, vs: Array, th := 0.0, back := "", off := 0.0) -> void:
	outer = ccw(outer); var pc: Array = [outer]
	for h: PackedVector2Array in holes:
		var c := Vector2.ZERO; for p in h: c += p / h.size()
		var nx: Array = []
		for q: PackedVector2Array in pc:
			for sd in 2:
				var box := PackedVector2Array([Vector2(c.x - 500.0 * (1 - sd), -500), Vector2(c.x + 500.0 * sd, -500), Vector2(c.x + 500.0 * sd, 500), Vector2(c.x - 500.0 * (1 - sd), 500)])
				for w in Geometry2D.intersect_polygons(q, box): for v in Geometry2D.clip_polygons(w, h): nx.append(v)
		pc = nx
	var bb: Array = []
	for q: PackedVector2Array in pc:
		var r := Rect2(q[0], Vector2.ZERO)
		for p in q: r = r.expand(p)
		bb.append(r)
	var eu := 1.0e9; for i in us.size() - 1: eu = minf(eu, (us[i + 1] - us[i]) * 0.4)
	var ev := 1.0e9; for j in vs.size() - 1: ev = minf(ev, (vs[j + 1] - vs[j]) * 0.4)
	var V := PackedVector3Array(); var N := PackedVector3Array(); var U := PackedVector2Array(); var I := PackedInt32Array(); var W := PackedVector3Array(); var J := PackedInt32Array()
	for j in vs.size() - 1:
		for i in us.size() - 1:
			var c := Rect2(us[i], vs[j], us[i + 1] - us[i], vs[j + 1] - vs[j]); var cp := PackedVector2Array([c.position, Vector2(c.end.x, c.position.y), c.end, Vector2(c.position.x, c.end.y)])
			for t in pc.size():
				if not (bb[t] as Rect2).intersects(c): continue
				for w: PackedVector2Array in Geometry2D.intersect_polygons(pc[t], cp):
					var tr := Geometry2D.triangulate_polygon(w); if tr.is_empty(): continue
					var o := V.size()
					for p in w: var n := _fn(f, p, c, eu, ev); var q: Vector3 = f.call(p) + n * off; V.append(q); N.append(n); W.append(q - n * th); U.append(Vector2(q.x + q.z, q.y))
					for e in range(0, tr.size(), 3):
						var a := o + tr[e]; var b := o + tr[e + 1]; var d := o + tr[e + 2]; if (V[b] - V[a]).cross(V[d] - V[a]).dot(N[a] + N[b] + N[d]) > 0.0: var g := b; b = d; d = g
						I.append_array([a, b, d]); J.append_array([a, d, b])
	_put(m, V, N, U, I, Transform3D.IDENTITY); if th <= 0.0: return
	var M2 := PackedVector3Array(); for n in N: M2.append(-n)
	_put(back if back != "" else m, W, M2, U, J, Transform3D.IDENTITY)
	V = PackedVector3Array(); N = PackedVector3Array(); U = PackedVector2Array(); I = PackedInt32Array(); var R: Array = [outer]
	for h: PackedVector2Array in holes: var c := ccw(h.duplicate()); c.reverse(); R.append(c)
	for q: PackedVector2Array in R:
		var L := cut(q, us, vs); var pp: Array = []; var nn: Array = []
		for p in L: var n := _fn(f, p, Rect2(p.x - eu, p.y - ev, eu * 2.0, ev * 2.0), eu, ev); pp.append(f.call(p) + n * off); nn.append(n)
		for i in L.size():
			var e := (i + 1) % L.size(); var t: Vector3 = pp[e] - pp[i]; if t.length() < 1e-5: continue
			var wn := t.cross(nn[i] + nn[e]).normalized(); var o := V.size(); V.append_array([pp[i], pp[e], pp[e] - nn[e] * th, pp[i] - nn[i] * th]); for z in 4: N.append(wn); U.append(Vector2.ZERO)
			I.append_array([o, o + 1, o + 2, o, o + 2, o + 3] if t.cross(pp[e] - nn[e] * th - pp[i]).dot(wn) < 0.0 else [o, o + 2, o + 1, o, o + 3, o + 2])
	_put(m, V, N, U, I, Transform3D.IDENTITY)
static func _nd(f: Callable, x0: float, x1: float, y0: float, y1: float, p: Vector2) -> Vector3:
	var a: Vector3 = f.call(Vector2(x1, p.y)) - f.call(Vector2(x0, p.y)); var b: Vector3 = f.call(Vector2(p.x, y1)) - f.call(Vector2(p.x, y0)); return a.cross(b).normalized()
## Нормаль листа в точке p. Одинакова для соседних клеток (иначе изнанка расходится щелями); на изломе — своя у каждой стороны
static func _fn(f: Callable, p: Vector2, c: Rect2, eu := 0.01, ev := 0.005) -> Vector3:
	var n0 := _nd(f, p.x - eu, p.x + eu, p.y - ev, p.y + ev, p); var g := c.size.y * 0.25; var n1 := _nd(f, p.x - eu, p.x + eu, maxf(p.y - g, c.position.y), minf(p.y + g, c.end.y), p)
	return n0 if n0.dot(n1) > 0.95 else n1
## Контур с добавленными точками на линиях сетки — край листа и уплотнитель идут по одним точкам
static func cut(q: PackedVector2Array, us: Array, vs: Array) -> PackedVector2Array:
	var R := PackedVector2Array()
	for i in q.size():
		var a := q[i]; var b := q[(i + 1) % q.size()]; var T: Array = [0.0]
		for u: float in us: if (a.x - u) * (b.x - u) < 0.0: T.append((u - a.x) / (b.x - a.x))
		for v: float in vs: if (a.y - v) * (b.y - v) < 0.0: T.append((v - a.y) / (b.y - a.y))
		T.sort(); for t: float in T: R.append(a.lerp(b, t))
	return R
## Точки контура P на поверхности f со смещением off наружу; shut — замкнуть (для трубки уплотнителя)
static func on(f: Callable, P: PackedVector2Array, off := 0.0, shut := true) -> Array:
	var R := []
	for p in P: R.append(f.call(p) + _fn(f, p, Rect2(p.x - 0.02, p.y - 0.01, 0.04, 0.02)) * off)
	if shut: R.append(R[0]); R.append((R[0] as Vector3).lerp(R[1], 0.02))
	return R
## Контур с точками не реже d — перед переносом на кривую поверхность
static func fine(P: PackedVector2Array, d := 0.05, shut := true) -> PackedVector2Array:
	var R := PackedVector2Array(); var n := P.size()
	for i in (n if shut else n - 1):
		var a := P[i]; var b := P[(i + 1) % n]; var c := maxi(1, int(ceil(a.distance_to(b) / d)))
		for j in c: R.append(a.lerp(b, float(j) / c))
	if not shut: R.append(P[n - 1])
	return R

# ---------- мелочи ----------
## Болты по кругу
func bolts(c: Vector3, n: Vector3, R: float, cnt: int, r := 0.014, h := 0.016, m := "steel") -> void:
	var y := Vector3.UP if absf(n.y) < 0.9 else Vector3.RIGHT; var u := n.cross(y).normalized(); var w := n.cross(u)
	for i in cnt: var p := c + (u * cos(TAU * i / cnt) + w * sin(TAU * i / cnt)) * R; cyl(m, p, p + n * h, r, 6)
## Сетка-ограждение из прутка: лист X, размеры W×H, шаг s
func mesh_guard(m: String, X: Transform3D, W: float, H: float, s := 0.055, r := 0.0028) -> void:
	for i in int(W / s) + 1: var x := minf(i * s, W); bar(m, X * Vector3(x, 0, 0), X * Vector3(x, H, 0), r * 2.0, r * 2.0)
	for i in int(H / s) + 1: var y := minf(i * s, H); bar(m, X * Vector3(0, y, r * 2.0), X * Vector3(W, y, r * 2.0), r * 2.0, r * 2.0)
## Рабочая фара: корпус, ободок, рассеиватель; n — куда светит
func lamp(p: Vector3, n: Vector3, r := 0.075) -> void:
	n = n.normalized(); turn("black", p - n * r * 1.1, p, [Vector2(0.0, 0.0), Vector2(r * 0.55, 0.0), Vector2(r * 0.98, r * 0.6), Vector2(r * 1.04, r * 1.15), Vector2(r * 0.90, r * 1.15)], 20); reflector(p, n, r * 0.90); tb("black", [p - n * r * 0.7 - Vector3(0, r, 0), p - n * r * 0.7 - Vector3(0, r * 2.0, 0)], 0.010, 6)
## Нутро фары: вогнутый отражатель, лампа и выпуклое стекло; p — середина кромки, n — куда светит, r — радиус стекла
func reflector(p: Vector3, n: Vector3, r: float) -> void:
	n = n.normalized()
	turn("lens", p - n * r * 0.55, p, [Vector2(r, r * 0.55), Vector2(r * 0.86, r * 0.34), Vector2(r * 0.62, r * 0.16), Vector2(r * 0.34, r * 0.05), Vector2(0.001, 0.0)], 28)
	turn("bright", p - n * r * 0.52, p, [Vector2(r * 0.16, 0.0), Vector2(r * 0.13, r * 0.16), Vector2(r * 0.07, r * 0.25), Vector2(0.001, r * 0.28)], 12)
	turn("lensglass", p, p + n * r * 0.3, [Vector2(r, 0.0), Vector2(r * 0.88, r * 0.11), Vector2(r * 0.58, r * 0.21), Vector2(0.001, r * 0.27)], 28)
## Стрелочный прибор на листе X в точке c
## Экран w × h м: X — место и оси (x вправо, y вверх, z к водителю); page — что показывает (LiveScreen)
func display(X: Transform3D, w: float, h: float, page: String) -> void:
	k.screens.append([F * X, w, h, page])
func gauge(X: Transform3D, c: Vector2, r: float, v := 0.6, live := "") -> void:
	var o := X * Vector3(c.x, c.y, 0); var n := X.basis.z; turn("chrome", o, o + n, [Vector2(r * 1.12, 0.0), Vector2(r * 1.12, 0.010), Vector2(r * 0.98, 0.013), Vector2(r * 0.96, 0.004)], 24); cyl("white", o + n * 0.001, o + n * 0.0035, r * 0.96, 24)
	for i in 11: var a := deg_to_rad(225.0 - i * 27.0); var d := Vector3(cos(a), sin(a), 0); bar("black", X * (Vector3(c.x, c.y, 0.0042) + d * r * (0.72 if i % 5 == 0 else 0.80)), X * (Vector3(c.x, c.y, 0.0042) + d * r * 0.92), r * 0.035, 0.0006)
	if live != "":      # стрелка отдельной деталью: показывает состояние машины
		k.dials.append([F * X * Transform3D(Basis.IDENTITY, Vector3(c.x, c.y, 0.006)), r, live, M["red"]]); cyl("black", X * Vector3(c.x, c.y, 0.004), X * Vector3(c.x, c.y, 0.009), r * 0.12, 12)
		return
	var an := deg_to_rad(225.0 - 270.0 * v); bar("red", X * Vector3(c.x, c.y, 0.006), X * (Vector3(c.x, c.y, 0.006) + Vector3(cos(an), sin(an), 0) * r * 0.78), r * 0.05, 0.001); cyl("black", X * Vector3(c.x, c.y, 0.004), X * Vector3(c.x, c.y, 0.009), r * 0.12, 12)
## Тумблер с пыльником и подписью
func switch_(X: Transform3D, c: Vector2, on := false) -> void:
	cyl("bright", X * Vector3(c.x, c.y, 0), X * Vector3(c.x, c.y, 0.007), 0.008, 10); cyl("bright", X * Vector3(c.x, c.y, 0.006), X * Vector3(c.x, c.y + (0.009 if on else -0.009), 0.026), 0.0026, 8, 0.0040); bx("white", Vector3(0.026, 0.006, 0.0006), X * Vector3(c.x, c.y + 0.019, 0.0008), X.basis.get_euler())
func button(X: Transform3D, c: Vector2, m := "red", r := 0.010) -> void: cyl("chrome", X * Vector3(c.x, c.y, 0), X * Vector3(c.x, c.y, 0.004), r * 1.35, 16); cyl(m, X * Vector3(c.x, c.y, 0.003), X * Vector3(c.x, c.y, 0.011), r, 16)
## Рычаг-джойстик: гофр, стержень, рукоятка под ладонь с кнопками
func stick(p: Vector3, tilt := Vector3.ZERO, h := 0.17, grip := true) -> void:
	var B := Basis.from_euler(tilt); var u := B.y; turn("rubber", p, p + u, [Vector2(0.046, 0.0), Vector2(0.047, 0.008), Vector2(0.034, 0.014), Vector2(0.038, 0.022), Vector2(0.026, 0.028), Vector2(0.030, 0.036), Vector2(0.019, 0.042), Vector2(0.021, 0.050), Vector2(0.010, 0.055)], 20)
	cyl("bright", p + u * 0.045, p + u * (h - (0.06 if grip else 0.012)), 0.0065, 10)
	if grip:
		turn("black", p + u * (h - 0.075), p + u * h, [Vector2(0.0, 0.0), Vector2(0.016, 0.0), Vector2(0.019, 0.014), Vector2(0.0165, 0.035), Vector2(0.0185, 0.062), Vector2(0.021, 0.085), Vector2(0.024, 0.104), Vector2(0.021, 0.118), Vector2(0.0, 0.121)], 18)
		cyl("red", p + u * (h + 0.040) + B.z * 0.008, p + u * (h + 0.049) + B.z * 0.008, 0.006, 12); cyl("amber", p + u * (h + 0.040) - B.z * 0.009, p + u * (h + 0.049) - B.z * 0.009, 0.005, 12)
	else: turn("black", p + u * (h - 0.07), p + u * h, [Vector2(0.0, 0.0), Vector2(0.008, 0.0), Vector2(0.014, 0.018), Vector2(0.017, 0.034), Vector2(0.013, 0.050), Vector2(0.0, 0.056)], 16)
## Кресло оператора на пневмоподвеске: p — точка на полу, yaw — куда смотрит
func seat(p: Vector3, yaw: float, arms := true) -> void:
	var F0 := F; F = F0 * Transform3D(Basis(Vector3.UP, yaw), p)
	bx("black", Vector3(0.40, 0.03, 0.42), Vector3(0, 0.015, 0)); for i in 6: bx("rubber", Vector3(0.34 - (i % 2) * 0.03, 0.030, 0.36 - (i % 2) * 0.03), Vector3(0, 0.05 + i * 0.029, 0))      # гофр подвески
	bx("black", Vector3(0.44, 0.04, 0.44), Vector3(0, 0.235, 0)); tb("steel", [Vector3(-0.15, 0.22, 0.25), Vector3(0.15, 0.22, 0.25)], 0.008)
	_cushion(Vector3(0, 0.33, 0.02), Vector3(0.50, 0.12, 0.50), Vector3(deg_to_rad(-5.0), 0, 0)); _cushion(Vector3(0, 0.70, -0.245), Vector3(0.48, 0.62, 0.11), Vector3(deg_to_rad(-9.0), 0, 0)); _cushion(Vector3(0, 1.085, -0.315), Vector3(0.27, 0.17, 0.09), Vector3(deg_to_rad(-6.0), 0, 0))
	for x: float in [-0.055, 0.055]: tb("steel", [Vector3(x, 0.98, -0.30), Vector3(x, 1.05, -0.312)], 0.006)
	for sd: float in [-1.0, 1.0]:
		bx("cloth", Vector3(0.075, 0.09, 0.44), Vector3(sd * 0.235, 0.375, 0.02), Vector3(deg_to_rad(-5.0), 0, 0)); bx("cloth", Vector3(0.07, 0.50, 0.12), Vector3(sd * 0.225, 0.68, -0.215), Vector3(deg_to_rad(-9.0), 0, 0))
		if arms: rbx("black", Vector3(0.075, 0.045, 0.34), Vector3(sd * 0.315, 0.575, -0.02), 0.018); bx("black", Vector3(0.03, 0.16, 0.05), Vector3(sd * 0.315, 0.50, -0.16))
	tb("black", [Vector3(-0.27, 0.32, -0.16), Vector3(-0.19, 0.42, 0.02), Vector3(-0.08, 0.40, 0.06)], 0.012, 6); bx("red", Vector3(0.045, 0.03, 0.022), Vector3(0.24, 0.40, -0.12)); F = F0
## Подушка простого сиденья: плоская, с мягкими краями и двумя швами поперёк; tp — сужение к верхнему краю
func pad(m: String, p: Vector3, s: Vector3, r: Vector3, seams := 2, tp := 1.0) -> void:
	var B := Transform3D(Basis.from_euler(r), p); var sp := SphereMesh.new(); sp.radius = 0.5; sp.height = 1.0; sp.radial_segments = 48; sp.rings = 24; var arr := sp.get_mesh_arrays(); var V: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]; var N: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]; var U: PackedVector2Array = arr[Mesh.ARRAY_TEX_UV]
	for j in V.size():
		var q := V[j] * 2.0; var l := pow(pow(absf(q.x), 5.0) + pow(absf(q.y), 5.0) + pow(absf(q.z), 5.0), -0.2); var w := q * l; var g := Vector3(signf(w.x) * pow(absf(w.x), 4.0) / s.x, signf(w.y) * pow(absf(w.y), 4.0) / s.y, signf(w.z) * pow(absf(w.z), 4.0) / s.z); V[j] = w * 0.5 * s * Vector3(lerpf(1.0, tp, w.y * 0.5 + 0.5), 1.0, 1.0); N[j] = g.normalized(); U[j] = Vector2(w.x * s.x, (w.z * s.z if s.y < s.z else w.y * s.y))
	arr[Mesh.ARRAY_VERTEX] = V; arr[Mesh.ARRAY_NORMAL] = N; arr[Mesh.ARRAY_TEX_UV] = U; add(m, arr, B); var flat := s.y < s.z
	for i in seams:
		var t := (float(i + 1) / (seams + 1) - 0.5) * (s.z if flat else s.y); var h := (s.y if flat else s.z) * 0.5 - 0.0015; var x := s.x * 0.44; tb("black", [B * (Vector3(-x, h, t) if flat else Vector3(-x, t, h)), B * (Vector3(x, h, t) if flat else Vector3(x, t, h))], 0.003, 6)
func _cushion(p: Vector3, s: Vector3, r: Vector3) -> void:      # подушка со стёжкой: валики по ширине
	var flat := s.y < s.z; var n := 5; var L := s.z if flat else s.y; var B := Transform3D(Basis.from_euler(r), p)
	for i in n:
		var q := -L * 0.5 + (i + 0.5) * L / n; var sp := SphereMesh.new(); sp.radius = 0.5; sp.height = 1.0; sp.radial_segments = 20; sp.rings = 10; var arr := sp.get_mesh_arrays(); var V: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]; var N: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]; var sc := Vector3(s.x, s.y, L / n * 1.12) if flat else Vector3(s.x, L / n * 1.12, s.z)
		for j in V.size():      # сверхэллипсоид: плоская середина, круглые края
			var v := V[j] * 2.0; var w := Vector3(signf(v.x) * pow(absf(v.x), 0.35), signf(v.y) * pow(absf(v.y), 0.45), signf(v.z) * pow(absf(v.z), 0.55)) * 0.5; V[j] = w * sc; N[j] = (N[j] * Vector3(0.4, 1.0, 1.0) / sc).normalized()
		arr[Mesh.ARRAY_VERTEX] = V; arr[Mesh.ARRAY_NORMAL] = N; add("cloth", arr, B * Transform3D(Basis.IDENTITY, Vector3(0, 0, q) if flat else Vector3(0, q, 0)))

## Надпись или знак: картинка с прозрачностью на листе (центр p, вправо u, вверх v), ширина w
## Знак владельца техники «Горно-рудные технологии» (заказчик 25.12.2026: KEN GROUP — только на буровых станках, на остальной технике — ГРТ)
const GRT := "res://assets/logos/grt_s.png"      # наклейка: знак на белой подложке
static func grt(n: Node3D, p: Vector3, u: Vector3, w: float, v := Vector3.UP) -> void: n.add_child(decal(GRT, p, u, v, w))
## Тот же знак на выгнутой панели: d — девять отступов поверхности от плоскости знака (ряды снизу вверх, слева направо), м
static func grt_fit(n: Node3D, p: Vector3, u: Vector3, w: float, d: Array) -> void:
	var mi := decal(GRT, p, u, Vector3.UP, w); if mi.mesh == null: return
	var q := (mi.mesh as QuadMesh).size; var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var at := func(a: float, b: float) -> float:      # гладкая поверхность через девять точек
		var L := func(t: float) -> Array: return [(t - 1.0) * (t - 0.5) * 2.0, t * (1.0 - t) * 4.0, t * (t - 0.5) * 2.0]
		var A: Array = L.call(a); var C: Array = L.call(b); var r := 0.0
		for j in 3: for i in 3: r += float(d[j * 3 + i]) * float(A[i]) * float(C[j])
		return r
	for j in 9: for i in 9: st.set_uv(Vector2(i / 8.0, 1.0 - j / 8.0)); st.add_vertex(Vector3((i / 8.0 - 0.5) * q.x, (j / 8.0 - 0.5) * q.y, at.call(i / 8.0, j / 8.0)))
	for j in 8: for i in 8: for k: int in [0, 9, 1, 1, 9, 10]: st.add_index(j * 9 + i + k)
	st.generate_normals(); mi.mesh = st.commit(); n.add_child(mi)
static func decal(path: String, p: Vector3, u: Vector3, v: Vector3, w: float, c := Color.WHITE) -> MeshInstance3D:
	var mi := MeshInstance3D.new(); var tx: Texture2D = load(path) if ResourceLoader.exists(path) else null; if tx == null: return mi
	var q := QuadMesh.new(); q.size = Vector2(w, w * tx.get_height() / tx.get_width()); mi.mesh = q; var m := StandardMaterial3D.new(); m.albedo_texture = tx; m.albedo_color = c; m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS; m.roughness = 0.45; m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	mi.material_override = m; mi.transform = sheet(p, u, v).translated_local(Vector3(0, 0, 0.004)); mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; if not path.get_file().begins_with("gos"): mi.set_meta("decal", true)
	return mi

# ---------- гусеница ----------
## Замкнутая лента башмаков: путь в плоскости (z, y) по шагу цепи; лента едет, башмаки по одному экземпляру (MultiMesh)
class Track extends MultiMeshInstance3D:
	var P := PackedVector2Array(); var S := PackedFloat32Array(); var len_ := 0.0; var cnt := 0; var x0 := 0.0; var ph := 0.0; var pitch := 0.216
	## pts — ось цепи обходом: низ назад→вперёд, перед вверх, верх вперёд→назад, зад вниз
	func setup(pts: PackedVector2Array, x: float, p: float, shoe: Mesh) -> void:
		P = pts; P.append(pts[0]); x0 = x; S.append(0.0)
		for i in range(1, P.size()): len_ += P[i].distance_to(P[i - 1]); S.append(len_)
		cnt = roundi(len_ / p); pitch = len_ / cnt; var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = shoe; mm.instance_count = cnt; multimesh = mm; roll(0.0)
	func at(s: float) -> Vector2:
		s = fposmod(s, len_); var i := clampi(S.bsearch(s), 1, S.size() - 1); return P[i - 1].lerp(P[i], (s - S[i - 1]) / maxf(S[i] - S[i - 1], 1e-6))
	## Сдвиг ленты на d метров хода машины
	func roll(d: float) -> void:
		ph = fposmod(ph - d, pitch)
		for i in cnt:
			var a := at(ph + i * pitch - pitch * 0.5); var b := at(ph + i * pitch + pitch * 0.5); var c := (a + b) * 0.5; var t := (b - a).normalized(); var z := Vector3(0, t.y, t.x); var y := Vector3.RIGHT.cross(z) * -1.0
			multimesh.set_instance_transform(i, Transform3D(Basis(y.cross(z), y, z), Vector3(x0, c.y, c.x)))
## Башмак с тремя грунтозацепами и парой звеньев; ось y — внутрь ленты
static func shoe(w: float, p: float, mat: Material, bars := 3) -> ArrayMesh:
	var g := Kit.new(); g.box(mat, Vector3(w, 0.014, p * 0.95), Vector3(0, -0.040, 0))
	for i in bars: var z := (float(i) / maxf(bars - 1, 1) - 0.5) * p * 0.82 if bars > 1 else 0.0; g.box(mat, Vector3(w, 0.030, 0.016), Vector3(0, -0.060, z))
	for sd: float in [-1.0, 1.0]: g.box(mat, Vector3(0.042, 0.085, p * 0.98), Vector3(sd * 0.095, 0.006, 0)); g.cyl(mat, 0.030, 0.030, 0.05, Vector3(sd * 0.095, 0.0, p * 0.5), Vector3(0, 0, PI / 2), 10); for z: float in [-0.045, 0.045]: g.cyl(mat, 0.013, 0.013, 0.012, Vector3(sd * 0.155, -0.050, z), Vector3.ZERO, 6)
	g.cyl(mat, 0.021, 0.021, 0.21, Vector3(0, 0, p * 0.5), Vector3(0, 0, PI / 2), 10); var mi := g.build(); var m: ArrayMesh = mi.mesh; mi.free(); return m

## Пучок рукавов между двумя узлами шарнира: длина каждого постоянна, концы заделаны по оси штуцера, форма — для n положений шарнира
## (фигуры смешивания сетки), между ними — линейно. H: [{a, da, b, db, l, r}], a — в осях par, b — в осях узла j; ход шарнира вокруг X lo…hi, рад.
class Flex:
	var mi: MeshInstance3D; var j: Node3D; var lo := 0.0; var hi := 1.0; var n := 7; var last := 1e9
	static func curve(a: Vector3, da: Vector3, b: Vector3, db: Vector3, l: float) -> Array:
		var x0 := 0.02; var x1 := l * 1.6; var P: Array = []
		for it in 22:
			var h := (x0 + x1) * 0.5; P = []; var s := 0.0; var p1 := a + da * h; var p2 := b + db * h
			for i in 17:
				var t := i / 16.0; var u := 1.0 - t; var q := a * u * u * u + p1 * 3.0 * u * u * t + p2 * 3.0 * u * t * t + b * t * t * t
				if i > 0: s += q.distance_to(P[-1])
				P.append(q)
			if s < l: x0 = h
			else: x1 = h
		return P
	func _init(par: Node3D, joint: Node3D, m: Material, H: Array, a0: float, a1: float, cnt := 7) -> void:
		j = joint; lo = a0; hi = a1; n = cnt; var S: Array = []; var bb := AABB()
		for q in n:
			var X := Transform3D(Basis(Vector3.RIGHT, lerpf(lo, hi, float(q) / (n - 1))), j.position); var V := PackedVector3Array(); var N := PackedVector3Array(); var U := PackedVector2Array(); var I := PackedInt32Array()
			for h: Dictionary in H:
				var T := MachineKit.tube(curve(h.a, h.da, X * (h.b as Vector3), X.basis * (h.db as Vector3), h.l), h.r, 9, false); var o := V.size()
				V.append_array(T[Mesh.ARRAY_VERTEX]); N.append_array(T[Mesh.ARRAY_NORMAL]); U.append_array(T[Mesh.ARRAY_TEX_UV])
				for i: int in T[Mesh.ARRAY_INDEX]: I.append(o + i)
			S.append([V, N, U, I])
			for v in V: bb = AABB(v, Vector3.ZERO) if bb.size == Vector3.ZERO and bb.position == Vector3.ZERO else bb.expand(v)
		var am := ArrayMesh.new(); am.blend_shape_mode = Mesh.BLEND_SHAPE_MODE_NORMALIZED; var F: Array = []
		for q in n:
			am.add_blend_shape("p%d" % q); var f := []; f.resize(Mesh.ARRAY_MAX); f[Mesh.ARRAY_VERTEX] = S[q][0]; f[Mesh.ARRAY_NORMAL] = S[q][1]; F.append(f)
		var A := []; A.resize(Mesh.ARRAY_MAX); A[Mesh.ARRAY_VERTEX] = S[0][0]; A[Mesh.ARRAY_NORMAL] = S[0][1]; A[Mesh.ARRAY_TEX_UV] = S[0][2]; A[Mesh.ARRAY_INDEX] = S[0][3]
		am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A, F); am.surface_set_material(0, m); am.custom_aabb = bb
		mi = MeshInstance3D.new(); mi.name = "flex"; mi.mesh = am; mi.set_meta("kit", true); par.add_child(mi); update()
	func update() -> void:
		var a := j.rotation.x
		if absf(a - last) < 0.0008: return
		last = a; var t := clampf((a - lo) / (hi - lo), 0.0, 1.0) * (n - 1); var i := mini(int(t), n - 2)
		for q in n: mi.set_blend_shape_value(q, 1.0 - (t - i) if q == i else (t - i if q == i + 1 else 0.0))
