class_name OverlandConveyor
extends CrusherPlant
## Конвейерная линия руды: корпус дробления → разгрузочный конвейер → перегрузочный узел → магистральный конвейер → открытый склад крупнодроблёной руды → фабрика.
## Прообраз — циклично-поточная технология карьера «Ёшлик-1» (АГМК): два магистральных конвейера по 4,2 км до склада МОФ-3, лента 4 м/с, 6500 т/ч, разгрузочные
## конвейеры 64–78 м, склад 320 тыс. т, орошение водой под давлением (agmk.uz, yuz.uz — ссылки в docs/IDEAS_REAL_MINES.md).
## В игре линия укорочена до размера карты (≈ 430 м) и рассчитана на свой грузопоток; ширина, скорость и производительность — ОЦЕНКА.
const AX := -253.5
const A0 := Vector3(207.2, 1.9, AX)
const A1 := Vector3(267.4, 10.6, AX)
const TT := Vector3(270.2, 0.0, AX)             # перегрузочный узел
const HEAD := Vector3(690.0, 27.6, -330.0)      # головной барабан над складом
const MOD := 6.0                                # секция става, м
const W_ := 1.4                                 # ширина ленты, м
const SLOPE := 0.2309                           # tg 13°: предел для дроблёной руды на гладкой ленте 15–16°
const VR := 250.0                               # радиус вогнутого участка в вертикальной плоскости, м
const FAB := Vector3(842.0, 0.0, -334.0)        # главный корпус фабрики
static var me: OverlandConveyor
var line: OreLine; var ore: MultiMeshInstance3D; var ore1: MultiMeshInstance3D; var path: Array[Transform3D] = []; var LEN := 0.0; var n0 := 0; var heap: RockHeap; var _drawn := -1.0; var fall: MultiMeshInstance3D; var drum: Array[Node3D] = []; var weight: Node3D; var _w0 := 0.0; var _u0 := 0.0; var _yb := 0.0; var _yk := 0.0; var beacons: Array[OmniLight3D] = []; var _bm_mat: StandardMaterial3D

static func start(p: Node3D, t: Terrain) -> OverlandConveyor:
	var c := OverlandConveyor.new(); c.name = "OverlandConveyor"; me = c; p.add_child(c); c.T = t; var t0 := Time.get_ticks_msec(); c._mats(); c.g0 = 0.0; c.M["roll"] = c._paint(Color(0.36, 0.09, 0.05), 2); c.M["red"] = c._paint(Color(0.55, 0.05, 0.04), 2); c.M["fine"] = RockMat.heap("ore"); c.M["hood"] = c.M.grey; var sl := StandardMaterial3D.new(); sl.albedo_color = Color(0.20, 0.215, 0.21); sl.roughness = 0.07; sl.metallic_specular = 0.5; c.M["slurry"] = sl
	c._geom(); c._unload(); c._tower(); c._main(); c._takeup(); c._bents(); c._head(); c._power(); c._plant(); c._lights()
	var mi := c.k.build(c); mi.name = "line"; mi.visibility_range_end = 1400.0; var n := c._tris(mi.mesh); for m in c._mods: n += c._tris(m.multimesh.mesh) * m.multimesh.instance_count
	c.line = OreLine.new(); c.line.name = "OreLine"; c.add_child(c.line); c.line.setup(c); c._stock(true)
	print("конвейерная линия: длина ", roundi(c.LEN), " м, секций ", c.path.size(), ", граней ", n, ", ", Time.get_ticks_msec() - t0, " мс"); return c
var _mods: Array[MultiMeshInstance3D] = []

# ---------- трасса ----------
func gy(x: float, z: float) -> float: return T.height_at(x, z)
static func plan(u: float) -> Vector3: var a := Vector3(TT.x + 1.2, 0, TT.z); var d := (Vector3(HEAD.x, 0, HEAD.z) - a).normalized(); return a + d * u
## Высота ленты над уровнем моря игры: ровный участок по земле, вогнутая дуга, подъём 13°
func prof(u: float) -> float:
	var c := VR * SLOPE; var y := lerpf(_yb, _yk, minf(u, _u0) / _u0)
	if u <= _u0: return y
	if u < _u0 + c: return _yk + (u - _u0) * (u - _u0) / (2.0 * VR)
	return _yk + c * c / (2.0 * VR) + (u - _u0 - c) * SLOPE
func _geom() -> void:
	var U := plan(0.0).distance_to(Vector3(HEAD.x, 0, HEAD.z)); var c := VR * SLOPE; _yb = gy(TT.x, TT.z) + 2.5; _yk = gy(plan(300.0).x, plan(300.0).z) + 1.62; _u0 = U - c - (HEAD.y - _yk - c * c / (2.0 * VR)) / SLOPE
	for i in int(_u0 / 6.0): var u := i * 6.0; var p := plan(u); _yk = maxf(_yk, lerpf(0.0, gy(p.x, p.z) + 1.5, 1.0 if u > 40.0 else 0.0))      # нигде не ниже 1,5 м над грунтом
	var P0 := A0 + Vector3(0, gy(A0.x, AX), 0); var P1 := A1 + Vector3(0, gy(TT.x, AX), 0); var F0 := _frame(P0, P1); n0 = int(P0.distance_to(P1) / MOD)
	for i in n0: path.append(Transform3D(F0.basis, F0 * Vector3(0, 0, i * MOD)))
	var u := 0.0; while u < U - 1.0:
		var a := plan(u); a.y = prof(u); var du := MOD / sqrt(1.0 + pow((prof(u + 0.5) - prof(u)) / 0.5, 2.0)); var b := plan(u + du); b.y = prof(u + du); path.append(_frame(a, b)); u += du
	LEN = path.size() * MOD
func at(i: int, z: float) -> Transform3D: var X := path[clampi(i, 0, path.size() - 1)]; return Transform3D(X.basis, X * Vector3(0, 0, z))

# ---------- детали секций ----------
## Тонкий лист по профилю P (x, y), вытянутый вдоль z; обе стороны
func sheet(m: String, P: Array, z0: float, z1: float, th := 0.012) -> void:
	var V := PackedVector3Array(); var N := PackedVector3Array(); var I := PackedInt32Array(); var U := PackedVector2Array()
	for i in P.size() - 1:
		var a: Vector2 = P[i]; var b: Vector2 = P[i + 1]; var n := Vector2(-(b - a).y, (b - a).x).normalized()
		for sd: float in [1.0, -1.0]:
			var o := n * th * 0.5 * sd; var q := V.size(); for e: Array in [[a, z0], [b, z0], [b, z1], [a, z1]]: V.append(Vector3(e[0].x + o.x, e[0].y + o.y, e[1])); N.append(Vector3(n.x, n.y, 0) * sd); U.append(Vector2(e[0].x, e[1]))
			I.append_array([q, q + 1, q + 2, q, q + 2, q + 3] if sd > 0.0 else [q, q + 2, q + 1, q, q + 3, q + 2])
	var arr := []; arr.resize(Mesh.ARRAY_MAX); arr[Mesh.ARRAY_VERTEX] = V; arr[Mesh.ARRAY_NORMAL] = N; arr[Mesh.ARRAY_TEX_UV] = U; arr[Mesh.ARRAY_INDEX] = I; k._append(M[m], arr, F)
static func trough(w: float) -> Array:      # лента на роликах 35°: плоская середина и два борта
	var c := w * 0.185; var l := w * 0.315; var a := deg_to_rad(35.0); return [Vector2(-c - l * cos(a), l * sin(a)), Vector2(-c - 0.03, 0.012), Vector2(-c, 0), Vector2(c, 0), Vector2(c + 0.03, 0.012), Vector2(c + l * cos(a), l * sin(a))]
func _strand(w: float, z0: float, z1: float) -> void:
	sheet("belt", trough(w), z0, z1, 0.018); sheet("belt", [Vector2(-w * 0.5, -0.64), Vector2(w * 0.5, -0.64)], z0, z1, 0.018); var a := deg_to_rad(35.0); var r := 0.0665; var z := z0 + 0.6
	while z < z1:
		tb("roll", [Vector3(-w * 0.18, -r - 0.012, z), Vector3(w * 0.18, -r - 0.012, z)], r, 12)
		for sd: float in [-1.0, 1.0]:
			var p := Vector3(sd * w * 0.20, -r, z); var q := p + Vector3(sd * cos(a), sin(a), 0) * w * 0.345; tb("roll", [p, q], r, 12); tb("galv", [q, q + Vector3(sd * cos(a), sin(a), 0) * 0.05], 0.018, 6)
			bar("steel", q + Vector3(sd * 0.05, 0.02, 0), Vector3(q.x + sd * 0.05, -0.27, z), 0.008, 0.07); bar("steel", Vector3(sd * w * 0.19, -r, z), Vector3(sd * w * 0.19, -0.27, z), 0.008, 0.06)
		bar("steel", Vector3(-w * 0.66, -0.25, z), Vector3(w * 0.66, -0.25, z), 0.07, 0.05); z += 1.2
	z = z0 + 1.2
	while z < z1:
		tb("roll", [Vector3(-w * 0.57, -0.72, z), Vector3(w * 0.57, -0.72, z)], r, 12); for sd: float in [-1.0, 1.0]: bar("steel", Vector3(sd * w * 0.62, -0.74, z), Vector3(sd * w * 0.62, -0.45, z), 0.05, 0.008)
		z += 3.0
	for sd: float in [-1.0, 1.0]:      # прогоны — швеллер полкой наружу
		var x := sd * w * 0.665; bx("steel", Vector3(0.008, 0.18, z1 - z0), Vector3(x, -0.37, (z0 + z1) * 0.5)); for y: float in [-0.284, -0.456]: bx("steel", Vector3(0.07, 0.010, z1 - z0), Vector3(x + sd * 0.033, y, (z0 + z1) * 0.5))
## Укрытие: гофрированный полукруглый лист, со стороны прохода приоткрыт
func _hood(z0: float, z1: float, r: float, y: float) -> void:
	var P := []; for i in 15: var t := lerpf(deg_to_rad(-4.0), deg_to_rad(128.0), i / 14.0); P.append(Vector2(cos(t), sin(t)))
	var z := z0; var up := false; while z < z1 - 0.01:
		var ra := r + (0.012 if up else 0.0); sheet("hood", P.map(func(p: Vector2) -> Vector2: return Vector2(p.x * ra, y + p.y * ra)), z, minf(z + 0.10, z1), 0.004); up = not up; z += 0.10
	for q: float in [z0 + 0.05, z1 - 0.05]: var L := []; for p: Vector2 in P: L.append(Vector3(p.x * (r + 0.02), y + p.y * (r + 0.02), q)); tb("steel", L, 0.014, 5)
	tb("steel", [Vector3(P[-1].x * r, y + P[-1].y * r, z0), Vector3(P[-1].x * r, y + P[-1].y * r, z1)], 0.016, 6)
func _cord(sd: float, x: float) -> void:      # трос аварийного останова на стойках, флажок выключателя
	tb("red", [Vector3(sd * x, 0.42, 0), Vector3(sd * x, 0.395, 1.5), Vector3(sd * x, 0.42, 3.0), Vector3(sd * x, 0.395, 4.5), Vector3(sd * x, 0.42, 6.0)], 0.006, 5); for z: float in [0.0, 3.0]: bar("galv", Vector3(sd * W_ * 0.70, -0.36, z + 0.02), Vector3(sd * x, 0.44, z + 0.02), 0.03, 0.006)
func _level(open: bool, sw: bool) -> void:
	_strand(W_, 0.0, MOD); _cord(-1.0, 1.10); _cord(1.0, 1.10); if not open: _hood(0.0, MOD, 1.02, 0.02)
	for z: float in [1.2, 4.2]:
		for sd: float in [-1.0, 1.0]: ib("steel", Vector3(sd * 1.12, -1.44, z), Vector3(sd * 0.95, -0.46, z), 0.12, 0.10); bx("steel", Vector3(0.24, 0.016, 0.22), Vector3(sd * 1.12, -1.45, z))
		bar("steel", Vector3(-1.05, -1.0, z), Vector3(1.05, -1.0, z), 0.06, 0.06); bx("conc", Vector3(2.9, 0.42, 0.42), Vector3(0, -1.66, z))
	if sw: bx("yellow", Vector3(0.12, 0.20, 0.16), Vector3(-1.13, 0.30, 0.05)); bx("red", Vector3(0.03, 0.06, 0.10), Vector3(-1.21, 0.34, 0.05)); tb("belt", [Vector3(-1.13, 0.2, 0.05), Vector3(-1.02, -0.30, 0.05)], 0.012, 6)
	tb("belt", [Vector3(1.03, -0.50, 0), Vector3(1.03, -0.50, MOD)], 0.022, 6); tb("belt", [Vector3(1.03, -0.56, 0), Vector3(1.03, -0.56, MOD)], 0.016, 6)      # кабели на лотке
func _truss() -> void:      # ферма подъёма: пояса, раскосы, проход с перилами с южной стороны
	_strand(W_, 0.0, MOD); _cord(-1.0, 1.08); _hood(0.0, MOD, 1.02, 0.02); var X := [1.25, -2.05]; var yt := -0.55; var yb := -2.05
	for x: float in X:
		ib("steel", Vector3(x, yt, 0), Vector3(x, yt, MOD), 0.18, 0.14); ib("steel", Vector3(x, yb, 0), Vector3(x, yb, MOD), 0.18, 0.14)
		for z: float in [0.0, 3.0]: bar("steel", Vector3(x, yb, z), Vector3(x, yt, z), 0.09, 0.09); bar("steel", Vector3(x, yb, z), Vector3(x, yt, z + 1.5), 0.08, 0.08); bar("steel", Vector3(x, yt, z + 1.5), Vector3(x, yb, z + 3.0), 0.08, 0.08)
	for z: float in [0.0, 1.5, 3.0, 4.5]: ib("steel", Vector3(X[0], yt - 0.02, z), Vector3(X[1], yt - 0.02, z), 0.12, 0.10)
	for z: float in [0.0, 3.0]: bar("steel", Vector3(X[0], yb, z), Vector3(X[1], yb, z), 0.08, 0.08); bar("steel", Vector3(X[0], yb, z), Vector3(X[1], yb, z + 3.0), 0.06, 0.06)
	for sd: float in [-1.0, 1.0]: bar("steel", Vector3(sd * 0.93, yt + 0.03, 0), Vector3(sd * 0.93, yt + 0.03, MOD), 0.06, 0.16)
	bx("galv", Vector3(0.82, 0.035, MOD), Vector3(-1.56, yt + 0.10, 3.0)); var z := 0.2; while z < MOD: bx("galv", Vector3(0.80, 0.03, 0.03), Vector3(-1.56, yt + 0.13, z)); z += 0.4      # настил с противоскользящими планками
	rail(Vector3(-2.02, yt + 0.12, 0), Vector3(-2.02, yt + 0.12, MOD), 1.5); tb("belt", [Vector3(1.05, yt + 0.02, 0), Vector3(1.05, yt + 0.02, MOD)], 0.025, 6)
func _module(f: Callable) -> Mesh: var kk := k; k = Kit.new(); F = Transform3D.IDENTITY; f.call(); var mi := k.build(); var m := mi.mesh; mi.free(); k = kk; return m
func _multi(m: Mesh, X: Array, far := 700.0) -> void:
	if X.is_empty(): return
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = m; mm.instance_count = X.size(); var c := Vector3.ZERO; for q: Transform3D in X: c += q.origin
	c /= X.size(); for i in X.size(): mm.set_instance_transform(i, Transform3D(X[i].basis, X[i].origin - c))
	var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.position = c; mi.visibility_range_end = far; add_child(mi); _mods.append(mi)

# ---------- разгрузочный конвейер ----------
func _unload() -> void:
	bx("dark", Vector3(0.10, 2.6, 2.8), Vector3(X1 + 0.02, gy(X1, AX) + 2.35, AX)); for sd: float in [-1.0, 1.0]: bx("trim", Vector3(0.14, 2.7, 0.10), Vector3(X1 + 0.05, gy(X1, AX) + 2.35, AX + sd * 1.42))
	bx("trim", Vector3(0.14, 0.10, 2.94), Vector3(X1 + 0.05, gy(X1, AX) + 3.68, AX)); _multi(_module(_truss), path.slice(0, n0))
	for i in [3, 6, 9]: if i < n0: _bent(path[i], 0.0)
## Опора эстакады под секцией X: наклонные стойки, распорки, крестовые связи, фундаменты
func _bent(X: Transform3D, z: float) -> void:
	F = Transform3D.IDENTITY; var P := []; for x: float in [1.25, -2.05]: var tp := X * Vector3(x, -2.15, z); var c := X * Vector3(-0.4, -2.15, z); var g := gy(tp.x, tp.z); var h := tp.y - g; var ft := tp + (tp - c).normalized() * h * 0.09; ft.y = gy(ft.x, ft.z) + 0.22; P.append([ft, tp]); if h < 1.0: return
	for q: Array in P: ib("steel", q[0], q[1], 0.30, 0.28); bx("conc", Vector3(1.3, 1.0, 1.3), q[0] - Vector3(0, 0.5, 0)); bx("steel", Vector3(0.55, 0.03, 0.55), q[0] + Vector3(0, 0.015, 0)); for sx: float in [-0.2, 0.2]: for sz: float in [-0.2, 0.2]: cy("galv", 0.018, 0.018, 0.12, q[0] + Vector3(sx, 0.07, sz), 8)
	var ht: float = P[0][1].y - P[0][0].y; var n := maxi(1, roundi(ht / 3.4)); bar("steel", P[0][1], P[1][1], 0.20, 0.24)
	for i in n:
		var a0: Vector3 = P[0][0].lerp(P[0][1], float(i) / n); var a1: Vector3 = P[0][0].lerp(P[0][1], float(i + 1) / n); var b0: Vector3 = P[1][0].lerp(P[1][1], float(i) / n); var b1: Vector3 = P[1][0].lerp(P[1][1], float(i + 1) / n)
		bar("steel", a1, b1, 0.12, 0.14); bar("steel", a0, b1, 0.08, 0.08); bar("steel", b0, a1, 0.08, 0.08)
		for e: Vector3 in [a1, b1]: bx("steel", Vector3(0.44, 0.44, 0.02), e)
	_box_col(Vector3(4.0, 3.0, 0.8), Transform3D(X.basis.orthonormalized(), (P[0][0] + P[1][0]) * 0.5 + Vector3(0, 1.5, 0)))
func _box_col(s: Vector3, X: Transform3D) -> void:
	if _body == null: _body = StaticBody3D.new(); add_child(_body)
	var c := CollisionShape3D.new(); var b := BoxShape3D.new(); b.size = s; c.shape = b; var q := X.basis.get_euler(); c.transform = Transform3D(Basis.from_euler(Vector3(0, q.y, 0)), X.origin); _body.add_child(c)
var _body: StaticBody3D

# ---------- перегрузочный узел ----------
func _tower() -> void:
	F = Transform3D.IDENTITY; var c := TT + Vector3(0, gy(TT.x, TT.z), 0); var a := 3.6; var H := 15.4; var yo := 5.2; bx("conc", Vector3(a * 2.0 + 1.4, 0.7, a * 2.0 + 1.4), c + Vector3(0, -0.20, 0))
	for sx: float in [-1.0, 1.0]: for sz: float in [-1.0, 1.0]: ib("steel", c + Vector3(sx * a, 0.1, sz * a), c + Vector3(sx * a, H, sz * a), 0.30, 0.30); bx("conc", Vector3(1.0, 0.5, 1.0), c + Vector3(sx * a, 0.25, sz * a))
	for h: float in [yo, 8.7]:
		for e: Array in [[Vector3(-a, h, -a), Vector3(a, h, -a)], [Vector3(-a, h, a), Vector3(a, h, a)], [Vector3(-a, h, -a), Vector3(-a, h, a)], [Vector3(a, h, -a), Vector3(a, h, a)]]: ib("steel", c + e[0], c + e[1], 0.36, 0.18)
		bx("galv", Vector3(a * 2.0, 0.05, a * 2.0), c + Vector3(0, h + 0.2, 0))
	for sz: float in [-1.0, 1.0]: bar("steel", c + Vector3(-a, 0.4, sz * a), c + Vector3(a, yo, sz * a), 0.10, 0.10); bar("steel", c + Vector3(a, 0.4, sz * a), c + Vector3(-a, yo, sz * a), 0.10, 0.10)
	var X := Vector3.RIGHT; var Y := Vector3.UP; var Z := Vector3.BACK; var w := a * 2.0 + 0.4; var b := a + 0.2; var hh := H - yo; var o := c + Vector3(0, yo - 0.2, 0)
	clad("wall", o + Vector3(-b, 0, b), X, Y, w, hh, [Rect2(1.4, 4.2, 1.6, 1.2), Rect2(4.4, 4.2, 1.6, 1.2)]); clad("wall", o + Vector3(b, 0, b), -Z, Y, w, hh, [Rect2(1.4, 4.2, 1.6, 1.2), Rect2(4.6, 4.2, 1.6, 1.2), Rect2(5.9, 0.4, 1.0, 2.1)])
	clad("wall", o + Vector3(b, 0, -b), -X, Y, w, hh, [Rect2(2.9, 4.2, 1.8, 1.2)]); clad("wall", o + Vector3(-b, 0, -b), Z, Y, w, hh, [Rect2(2.1, 2.6, 3.6, 3.6)])      # проём под разгрузочный конвейер
	for q: Array in [[o + Vector3(-b, 0, b), X, Rect2(1.4, 4.2, 1.6, 1.2)], [o + Vector3(-b, 0, b), X, Rect2(4.4, 4.2, 1.6, 1.2)], [o + Vector3(b, 0, b), -Z, Rect2(1.4, 4.2, 1.6, 1.2)], [o + Vector3(b, 0, b), -Z, Rect2(4.6, 4.2, 1.6, 1.2)], [o + Vector3(b, 0, -b), -X, Rect2(2.9, 4.2, 1.8, 1.2)]]: win(q[0], q[1], Y, q[2], 1)
	bx("trim", Vector3(0.05, 2.05, 0.95), o + Vector3(b - 0.02, 1.45, b - 6.4)); bx("dark", Vector3(0.05, 3.4, 3.4), o + Vector3(-b + 1.6, 4.4, 0))
	for sx: float in [-1.0, 1.0]: for sz: float in [-1.0, 1.0]: bar("trim", o + Vector3(sx * (b + 0.03), 0, sz * (b + 0.03)), o + Vector3(sx * (b + 0.03), hh, sz * (b + 0.03)), 0.22, 0.22)
	for e: Array in [[Vector3(-b, 0, b + 0.05), Vector3(b, 0, b + 0.05)], [Vector3(-b, 0, -b - 0.05), Vector3(b, 0, -b - 0.05)], [Vector3(b + 0.05, 0, -b), Vector3(b + 0.05, 0, b)], [Vector3(-b - 0.05, 0, -b), Vector3(-b - 0.05, 0, b)]]: bar("trim", o + e[0], o + e[1], 0.10, 0.16); bar("trim", o + e[0] + Vector3(0, hh, 0), o + e[1] + Vector3(0, hh, 0), 0.10, 0.20)
	var t := deg_to_rad(8.0); clad("blue", o + Vector3(-b - 0.4, hh + 0.02, b + 0.4), X, Vector3(0, sin(t), -cos(t)), w + 0.8, (w + 0.8) / cos(t))      # односкатная кровля
	clad("wall", o + Vector3(b, hh, -b), -X, Y, w, w * tan(t)); for sd: float in [-1.0, 1.0]: bar("trim", o + Vector3(sd * (b + 0.4), hh + 0.02, b + 0.4), o + Vector3(sd * (b + 0.4), hh + 0.02 + (w + 0.8) * tan(t), -b - 0.4), 0.04, 0.24)
	var nw := int(w / 0.25)      # боковые стены до ската: без них под кровлей был сквозной клин
	for i in nw:
		var hr := (i + 0.5) / nw * w * tan(t) + 0.03
		clad("wall", o + Vector3(b, hh, b - i * 0.25), -Z, Y, 0.25, hr); clad("wall", o + Vector3(-b, hh, -b + (nw - 1 - i) * 0.25), Z, Y, 0.25, hr)
	# течка: из-под головного барабана на хвост магистрального конвейера, борта загрузки
	var q := path[n0]; bx("steel", Vector3(1.7, 1.7, 1.9), c + Vector3(0.2, 4.6, 0)); bar("steel", c + Vector3(0.2, 4.6, 0), q * Vector3(0, 0.75, 1.0), 1.25, 1.25); F = q
	for sd: float in [-1.0, 1.0]: bx("steel", Vector3(0.02, 0.62, 5.6), Vector3(sd * 0.52, 0.52, 3.0)); bx("belt", Vector3(0.02, 0.26, 5.6), Vector3(sd * 0.535, 0.18, 3.0)); for i in 6: bar("steel", Vector3(sd * 0.55, 0.25, 0.4 + i * 1.04), Vector3(sd * 0.55, 0.82, 0.4 + i * 1.04), 0.07, 0.02)
	bx("steel", Vector3(1.10, 0.02, 5.6), Vector3(0, 0.83, 3.0)); F = Transform3D.IDENTITY
	_drum(q * Vector3(0, -0.32, -0.15), q.basis, 0.31, 1.6); _zig(c + Vector3(-1.6, 0.15, a + 1.0), yo + 0.2)
	_box_col(Vector3(8.0, 16.0, 8.0), Transform3D(Basis.IDENTITY, c + Vector3(0, 8.0 + yo - 1.6, 0))); for sx: float in [-1.0, 1.0]: for sz: float in [-1.0, 1.0]: _box_col(Vector3(1.0, 6.0, 1.0), Transform3D(Basis.IDENTITY, c + Vector3(sx * a, 3.0, sz * a)))
## Марш лестницы: косоуры, ступени из рифлёного листа, перила
func flight(a: Vector3, b: Vector3, w := 0.9) -> void:
	var d := b - a; var n := maxi(2, roundi(absf(d.y) / 0.19)); var h := Vector3(d.x, 0, d.z).normalized(); var s := Vector3(-h.z, 0, h.x)
	for sd: float in [-1.0, 1.0]: var o := s * sd * w * 0.5; bar("steel", a + o, b + o, 0.05, 0.24); rail(a + o, b + o)
	for i in n: var p := a.lerp(b, (i + 0.5) / n); p.y = lerpf(a.y, b.y, float(i + 1) / n); bar("galv", p - s * w * 0.46, p + s * w * 0.46, 0.27, 0.03); bar("yellow", p - s * w * 0.46 - h * 0.125 * signf(d.y) + Vector3(0, 0.002, 0), p + s * w * 0.46 - h * 0.125 * signf(d.y) + Vector3(0, 0.002, 0), 0.03, 0.031)
func _zig(p: Vector3, h: float) -> void:      # наружная лестница в два марша
	var m := h * 0.5; var L := m / 0.84; var b := p + Vector3(L, m, 0); flight(p, b); bx("galv", Vector3(1.0, 0.04, 2.0), b + Vector3(0.5, 0, 0.5)); flight(b + Vector3(0, 0, 0.98), Vector3(p.x, p.y + h, p.z + 0.98))
	rail(b + Vector3(1.0, 0.02, -0.5), b + Vector3(1.0, 0.02, 1.5)); bx("galv", Vector3(1.1, 0.04, 2.4), p + Vector3(-0.55, h, 0.3)); rail(p + Vector3(-1.1, h, -0.9), p + Vector3(-1.1, h, 1.5)); rail(p + Vector3(-1.1, h, 1.5), p + Vector3(0, h, 1.5))
	for e: Vector3 in [b + Vector3(0.95, 0, -0.45), b + Vector3(0.95, 0, 1.45), p + Vector3(-1.05, h, 1.45)]: ib("steel", Vector3(e.x, gy(e.x, e.z), e.z), e, 0.12, 0.12)
func _drum(p: Vector3, b: Basis, r: float, w: float) -> void:      # барабан с футеровкой: рифления видно, когда он вращается
	var n := Node3D.new(); add_child(n); n.transform = Transform3D(b.orthonormalized(), p); var kk := k; k = Kit.new(); var f := F; F = Transform3D.IDENTITY; tb("steel", [Vector3(-w * 0.5, 0, 0), Vector3(w * 0.5, 0, 0)], r, 36); tb("galv", [Vector3(-w * 0.62, 0, 0), Vector3(w * 0.62, 0, 0)], r * 0.26, 16)
	for i in 16: var t := i * TAU / 16.0; bx("belt", Vector3(w * 0.98, 0.012, 0.075), Vector3(0, cos(t) * (r + 0.005), sin(t) * (r + 0.005)), Vector3(t, 0, 0))
	for sd: float in [-1.0, 1.0]: for i in 6: var t := i * TAU / 6.0; bx("steel", Vector3(0.02, r * 0.62, 0.06), Vector3(sd * w * 0.505, cos(t) * r * 0.5, sin(t) * r * 0.5), Vector3(t, 0, 0))
	k.build(n); k = kk; F = f; n.set_meta("r", r); drum.append(n)
	for sd: float in [-1.0, 1.0]: var q := n.transform * Vector3(sd * w * 0.62, 0, 0); F = Transform3D(n.transform.basis, q); bx("trim", Vector3(0.16, 0.26, 0.34), Vector3.ZERO); F = f

# ---------- магистральный став ----------
func _main() -> void:
	var A := []; var B := []; var C := []; var S_ := []; var m := path.size()
	for i in range(n0, m):
		var X := path[i]; var h := X.origin.y - gy(X.origin.x, X.origin.z)
		if h > 3.0 or i >= m - 12: C.append(X)
		elif i == n0: S_.append(X)
		elif (i - n0) % 6 == 3: B.append(X)
		elif (i - n0) % 5 == 0: S_.append(X)
		else: A.append(X)
	var ma := _module(_level.bind(false, false)); for q in range(0, A.size(), 14): _multi(ma, A.slice(q, q + 14))
	_multi(_module(_level.bind(true, true)), B); _multi(_module(_level.bind(false, true)), S_); var mc := _module(_truss); for q in range(0, C.size(), 12): _multi(mc, C.slice(q, q + 12), 1100.0)
	# сплошные длинные сваи там, где земля ниже: подушки секций достают до 1,87 м под лентой
	for i in range(n0, m):
		var X := path[i]; for z: float in [1.2, 4.2]: var p := X * Vector3(0, -1.8, z); var g := gy(p.x, p.z); if p.y > g and p.y - g < 1.6: F = Transform3D(X.basis, p); bx("conc", Vector3(2.7, p.y - g + 0.5, 0.40), Vector3(0, -(p.y - g + 0.5) * 0.5, 0))
	F = Transform3D.IDENTITY; for q in range(n0 + 1, m - 24, 4): var X := path[q]; _box_col(Vector3(2.2, 2.4, 23.5), Transform3D(X.basis, X * Vector3(0, -0.4, 12.0)))
	_ore_mesh(); _bridge(path[n0 + 26]); _scale(path[n0 + 9]); _metal(path[n0 + 5])
	# зачищенная полоса под ставом и вдоль дороги: следы машин и метёлок
	for w: float in [5.0, 3.0]: T.track_line(plan(6.0), plan(_u0 + 70.0), w, 0.16)
## Переходной мостик через став
func _bridge(X: Transform3D) -> void:
	F = Transform3D.IDENTITY; var c := X * Vector3(0, 0, 3.0); var n := (X.basis.x * Vector3(1, 0, 1)).normalized(); var t := (X.basis.z * Vector3(1, 0, 1)).normalized(); var h := c.y + 1.75; var L := []
	for sd: float in [-1.0, 1.0]: var a := c + n * sd * 1.75; a.y = h; var b := c + n * sd * 6.2; b.y = gy(b.x, b.z) + 0.05; flight(b, a); L.append(a); bx("conc", Vector3(1.3, 0.3, 1.3), b - Vector3(0, 0.12, 0)); for q: float in [-0.42, 0.42]: var e := a + t * q; ib("steel", Vector3(e.x, gy(e.x, e.z), e.z), e, 0.14, 0.12)
	bar("galv", L[0], L[1], 0.95, 0.04); for q: float in [-0.45, 0.45]: rail(L[0] + t * q, L[1] + t * q); ib("steel", L[0] + t * q - Vector3(0, 0.12, 0), L[1] + t * q - Vector3(0, 0.12, 0), 0.18, 0.09)
## Конвейерные весы: рама с двумя тензодатчиками, шкаф прибора; масса и расход — из учёта OreLine
func _scale(X: Transform3D) -> void:
	F = X; for z: float in [2.3, 3.7]: bx("yellow", Vector3(2.1, 0.12, 0.12), Vector3(0, -0.52, z)); for sd: float in [-1.0, 1.0]: bx("yellow", Vector3(0.12, 0.12, 1.7), Vector3(sd * 1.02, -0.52, 3.0)); cy("galv", 0.05, 0.05, 0.12, Vector3(sd * 1.02, -0.62, 3.0), 14)
	var p := Vector3(-2.4, -0.55, 3.0); bar("steel", p + Vector3(0, -1.1, 0), p, 0.08, 0.08); bx("grey", Vector3(0.30, 0.75, 0.60), p + Vector3(0, 0.30, 0)); bx("glass", Vector3(0.01, 0.16, 0.34), p + Vector3(-0.155, 0.46, 0)); F = Transform3D.IDENTITY
	lcd = Label3D.new(); lcd.font_size = 40; lcd.pixel_size = 0.0019; lcd.outline_size = 0; lcd.modulate = Color(0.55, 1.0, 0.62); lcd.double_sided = false; lcd.render_priority = 2; add_child(lcd); lcd.global_transform = Transform3D(Basis(X.basis.z.normalized(), Vector3.UP, -X.basis.x.normalized()).orthonormalized(), X * (p + Vector3(-0.17, 0.46, 0))); _sign("КОНВЕЙЕРНЫЕ ВЕСЫ", X * (p + Vector3(-0.158, 0.13, 0)), -X.basis.x, 0.5)
var lcd: Label3D
func _sign(s: String, p: Vector3, n: Vector3, w: float, col := Color(0.05, 0.05, 0.05), fs := 64) -> Label3D:
	var L := Label3D.new(); L.text = s; L.font_size = fs; L.outline_size = 0; L.modulate = col; L.shaded = true; L.double_sided = false; add_child(L); var z := n.normalized(); var x := Vector3.UP.cross(z).normalized(); L.global_transform = Transform3D(Basis(x, z.cross(x), z), p + z * 0.004); L.pixel_size = w / text_px(L); return L
## Ширина надписи в пикселях шрифта. Label3D.get_aabb() сразу после создания — ноль: строка раскладывается отложенно, в конце кадра
static func text_px(L: Label3D) -> float: var f: Font = L.font if L.font != null else ThemeDB.fallback_font; return maxf(f.get_multiline_string_size(L.text, HORIZONTAL_ALIGNMENT_CENTER, -1, L.font_size).x, 8.0)
## Металлодетектор: рамка вокруг ленты и шкаф
func _metal(X: Transform3D) -> void:
	F = X; for z: float in [2.7, 3.3]: for sd: float in [-1.0, 1.0]: bar("yellow", Vector3(sd * 1.30, -1.4, z), Vector3(sd * 1.30, 1.28, z), 0.09, 0.09)
	bx("yellow", Vector3(2.8, 0.22, 0.72), Vector3(0, 1.30, 3.0)); bx("yellow", Vector3(2.0, 0.10, 0.72), Vector3(0, -0.14, 3.0)); bx("grey", Vector3(0.24, 0.6, 0.45), Vector3(-1.5, 0.5, 3.0)); F = Transform3D.IDENTITY; _sign("МЕТАЛЛОДЕТЕКТОР", X * Vector3(-1.625, 0.62, 3.0), -X.basis.x, 0.42)

# ---------- натяжная станция: груз держит ленту натянутой, стоит перед подъёмом ----------
func _takeup() -> void:
	var i := n0; while i < path.size() - 1 and path[i].origin.y - gy(path[i].origin.x, path[i].origin.z) < 2.25: i += 1
	var X := path[i - 2]; F = Transform3D(Basis(X.basis.x.normalized(), Vector3.UP, (X.basis.z * Vector3(1, 0, 1)).normalized()).orthonormalized(), X * Vector3(0, 0, 3.0)); F.origin.y = gy(F.origin.x, F.origin.z); var yb: float = X.origin.y - F.origin.y; var H := yb + 5.6
	for sx: float in [-1.0, 1.0]: for sz: float in [-1.0, 1.0]: ib("steel", Vector3(sx * 1.75, 0, sz * 1.5), Vector3(sx * 1.75, H, sz * 1.5), 0.20, 0.18); bx("conc", Vector3(0.8, 0.6, 0.8), Vector3(sx * 1.75, 0.0, sz * 1.5))
	for h: float in [yb + 2.4, H]: for sx: float in [-1.0, 1.0]: ib("steel", Vector3(sx * 1.75, h, -1.6), Vector3(sx * 1.75, h, 1.6), 0.18, 0.12); ib("steel", Vector3(-1.75, h, sx * 1.5), Vector3(1.75, h, sx * 1.5), 0.18, 0.12)
	for sx: float in [-1.0, 1.0]: bar("steel", Vector3(sx * 1.75, yb + 2.4, -1.5), Vector3(sx * 1.75, H, 1.5), 0.07, 0.07); bar("steel", Vector3(sx * 1.75, yb + 2.4, 1.5), Vector3(sx * 1.75, H, -1.5), 0.07, 0.07); bar("steel", Vector3(sx * 1.75, 0.3, -1.5), Vector3(sx * 1.75, yb + 2.4, 1.5), 0.07, 0.07)
	bx("galv", Vector3(3.6, 0.04, 3.2), Vector3(0, H + 0.1, 0)); rail(Vector3(-1.75, H + 0.12, 1.55), Vector3(1.75, H + 0.12, 1.55)); rail(Vector3(-1.75, H + 0.12, -1.55), Vector3(1.75, H + 0.12, -1.55)); rail(Vector3(1.75, H + 0.12, -1.55), Vector3(1.75, H + 0.12, 1.55)); rail(Vector3(-1.75, H + 0.12, -1.55), Vector3(-1.75, H + 0.12, 1.55))
	for z: float in [-0.55, 0.55]: tb("roll", [Vector3(-0.8, H - 0.45, z), Vector3(0.8, H - 0.45, z)], 0.24, 22)
	for z: float in [-0.80, 0.80]: bar("belt", Vector3(0, yb - 0.5, z), Vector3(0, H - 0.45, z), 1.4, 0.02)      # ветви ленты к отклоняющим барабанам
	weight = Node3D.new(); add_child(weight); weight.transform = F * Transform3D(Basis.IDENTITY, Vector3(-3.1, 0, 0)); var kk := k; k = Kit.new(); var f := F; F = Transform3D.IDENTITY
	for j in 5: bx("conc", Vector3(1.5, 0.38, 1.9), Vector3(0, 0.2 + j * 0.40, 0)); for sz: float in [-1.0, 1.0]: bar("yellow", Vector3(0, 0, sz * 1.0), Vector3(0, 2.4, sz * 1.0), 0.12, 0.06)
	bar("yellow", Vector3(0, 2.4, -1.05), Vector3(0, 2.4, 1.05), 0.14, 0.14); k.build(weight); k = kk; F = f; _w0 = weight.position.y; weight.position.y = _w0 + 1.4
	for sz: float in [-1.0, 1.0]: ib("steel", Vector3(-3.1, 0, sz * 1.2), Vector3(-3.1, H, sz * 1.2), 0.16, 0.14); bar("steel", Vector3(-3.1, H, sz * 1.2), Vector3(-1.75, H, sz * 1.5), 0.12, 0.12)
	bar("steel", Vector3(-3.1, H, -1.2), Vector3(-3.1, H, 1.2), 0.16, 0.16); tb("galv", [Vector3(-3.1, 2.4 + 1.4, 0), Vector3(-3.1, H, 0), Vector3(-0.8, H - 0.2, 0)], 0.016, 6)
	for e: Array in [[Vector3(-4.4, 0, -1.7), Vector3(-4.4, 0, 1.7)], [Vector3(-4.4, 0, -1.7), Vector3(-2.2, 0, -1.7)], [Vector3(-4.4, 0, 1.7), Vector3(-2.2, 0, 1.7)]]: rail(e[0], e[1])      # ограждение груза
	_sign("ОСТОРОЖНО!\nГРУЗ НАТЯЖКИ", F * Vector3(-4.43, 0.80, 0), -F.basis.x, 1.0, Color(0.6, 0.04, 0.03)); _box_col(Vector3(3.6, 8.0, 3.4), Transform3D(F.basis, F * Vector3(-1.4, 4.0, 0))); F = Transform3D.IDENTITY

# ---------- опоры и голова ----------
func _bents() -> void:
	var i := path.size() - 2
	while i > n0:
		if path[i].origin.y - gy(path[i].origin.x, path[i].origin.z) > 4.0: _bent(path[i], 0.0)
		i -= 3
func _head() -> void:
	F = path[-1]; var z := MOD; ib("steel", Vector3(1.25, -0.55, z), Vector3(1.25, -0.55, z + 2.6), 0.18, 0.14); ib("steel", Vector3(-2.05, -0.55, z), Vector3(-2.05, -0.55, z + 2.6), 0.18, 0.14); bx("galv", Vector3(3.4, 0.04, 2.6), Vector3(-0.4, -0.42, z + 1.3)); rail(Vector3(-2.05, -0.4, z), Vector3(-2.05, -0.4, z + 2.6)); rail(Vector3(1.25, -0.4, z), Vector3(1.25, -0.4, z + 2.6))
	for x: float in [1.25, -2.05]: bar("steel", Vector3(x, -2.05, z), Vector3(x, -0.6, z + 2.4), 0.12, 0.12)
	sheet("belt", [Vector2(-0.7, 0), Vector2(0.7, 0)], z, z + 1.1, 0.018); var h := F * Vector3(0, -0.36, z + 1.1); _drum(h, F.basis, 0.36, 1.6)
	bx("trim", Vector3(0.75, 0.85, 0.95), Vector3(1.75, -0.35, z + 1.1)); tb("trim", [Vector3(2.15, -0.30, z + 1.0), Vector3(3.55, -0.30, z + 1.0)], 0.40, 26); for i in 12: bx("trim", Vector3(1.2, 0.05, 0.02), Vector3(2.85, -0.30 + cos(i * TAU / 12.0) * 0.42, z + 1.0 + sin(i * TAU / 12.0) * 0.42), Vector3(i * TAU / 12.0, 0, 0))      # редуктор и ребристый двигатель
	bx("galv", Vector3(2.8, 0.05, 2.4), Vector3(2.6, -0.85, z + 1.0)); for q: float in [0.0, 2.2]: bar("steel", Vector3(1.25, -2.0, z + q - 0.1), Vector3(3.9, -0.9, z + q - 0.1), 0.10, 0.10)
	for sd: float in [-1.0, 1.0]: bx("steel", Vector3(0.03, 1.3, 1.5), Vector3(sd * 0.92, 0.25, z + 1.25))
	sheet("steel", [Vector2(-0.92, 0.9), Vector2(-0.6, 1.0), Vector2(0.6, 1.0), Vector2(0.92, 0.9)], z + 0.4, z + 2.0, 0.02); tb("galv", [Vector3(-0.8, 1.12, z + 1.9), Vector3(0.8, 1.12, z + 1.9)], 0.03, 8); for i in 7: tb("galv", [Vector3(-0.72 + i * 0.24, 1.10, z + 1.9), Vector3(-0.72 + i * 0.24, 1.0, z + 2.04)], 0.012, 6)      # гребёнка форсунок орошения
	tb("galv", [Vector3(-0.8, 1.12, z + 1.9), Vector3(-1.9, 1.12, z + 1.6), Vector3(-1.9, -0.45, z), Vector3(-1.9, -0.45, -30.0)], 0.03, 8); spray = F * Vector3(0, 0.9, z + 2.05); F = Transform3D.IDENTITY; tip = h + path[-1].basis.z * 0.36
	heap = RockHeap.new(); add_child(heap); _falls()
var spray := Vector3.ZERO; var tip := Vector3.ZERO
func land() -> Vector3: var d := (path[-1].basis.z * Vector3(1, 0, 1)).normalized(); var t := sqrt(maxf(0.5, 2.0 * (tip.y - gy(tip.x, tip.z) - _hm) / 9.81)); return Vector3(tip.x, 0, tip.z) + d * OreLine.SPEED * 0.97 * t      # точка падения струи: бросок тела со скоростью ленты
var _hm := 18.0; var _c := Vector3.ZERO
## Конус склада: объём по массе из учёта, высота по углу откоса 37°
func _stock(force := false) -> void:
	var t: float = line.stock if line != null else 22000.0; if not force and absf(t - _drawn) < maxf(3000.0, _drawn) * 0.02: return
	_drawn = t; var V := maxf(t, 200.0) / 1.85; _hm = clampf(pow(3.0 * V * RockHeap.TAN * RockHeap.TAN / PI, 0.3333), 2.0, HEAD.y - 5.0); if _c == Vector3.ZERO: _c = land()
	var q := _hm / RockHeap.TAN + 6.0; heap.shape(RockHeap.cone(_c.x, _c.z, _hm), Rect2(_c.x - q, _c.z - q, q * 2.0, q * 2.0), 0.6, true, 5200, 0.34, 9, Vector3(_c.x, _hm, _c.z))

# ---------- руда на ленте и падающая струя ----------
func _ore_mesh() -> void:
	var r := RandomNumberGenerator.new(); r.seed = 77
	var f := func() -> void:      # повторяется через 6 м: гребень и обломки замкнуты
		var N := 30; var Q := 8; var V := PackedVector3Array(); var NN := PackedVector3Array(); var U := PackedVector2Array(); var I := PackedInt32Array()
		for i in N + 1:
			for j in Q + 1:
				var x := (j / float(Q) * 2.0 - 1.0); var z := i * MOD / N; var a := z / MOD * TAU; var hx := 0.27 * (1.0 - x * x) * (1.0 + 0.20 * sin(a * 3.0 + x * 2.0) + 0.12 * sin(a * 7.0 - x * 5.0)); var e := absf(x) * 0.62; V.append(Vector3(x * 0.62, maxf(0.0, e - 0.26) * 0.70 + hx + 0.01, z)); U.append(Vector2(x * 0.62, z))
		for i in N + 1: for j in Q + 1: var a := V[i * (Q + 1) + mini(j + 1, Q)] - V[i * (Q + 1) + maxi(j - 1, 0)]; var ia := (i + 1) % N; var ib_ := (i - 1 + N) % N; var b := Vector3(0, V[ia * (Q + 1) + j].y - V[ib_ * (Q + 1) + j].y, 2.0 * MOD / N); NN.append(b.cross(a).normalized())
		for i in N: for j in Q: var a := i * (Q + 1) + j; I.append_array([a, a + 1, a + Q + 2, a, a + Q + 2, a + Q + 1])
		var arr := []; arr.resize(Mesh.ARRAY_MAX); arr[Mesh.ARRAY_VERTEX] = V; arr[Mesh.ARRAY_NORMAL] = NN; arr[Mesh.ARRAY_TEX_UV] = U; arr[Mesh.ARRAY_INDEX] = I; k._append(M.fine, arr, F)
		for i in 210:
			var sz := 0.05 + 0.24 * pow(r.randf(), 2.4); var x := r.randf_range(-0.52, 0.52); var y := 0.27 * (1.0 - pow(x / 0.62, 2.0)) + maxf(0.0, absf(x) - 0.26) * 0.70; var m := RockShapes.hull(r.randi() % 8); if m != null: k._append(M.ore, m.surface_get_arrays(0), F * Transform3D(Basis.from_euler(Vector3(r.randf() * TAU, r.randf() * TAU, 0)).scaled(Vector3.ONE * sz), Vector3(x, y - sz * 0.10, r.randf() * MOD)))
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = _module(f); mm.instance_count = path.size(); ore = MultiMeshInstance3D.new(); ore.multimesh = mm; ore.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; ore.custom_aabb = AABB(Vector3(200, -5, -345), Vector3(500, 45, 100)); add_child(ore)
## Струя с головного барабана: камни и мелочь движет вершинный шейдер, процессор задаёт только пройденный путь и загрузку
func _falls() -> void:
	var r := RandomNumberGenerator.new(); r.seed = 3; var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true; mm.mesh = RockShapes.hull(3); mm.instance_count = 1100
	for i in mm.instance_count: mm.set_instance_transform(i, Transform3D.IDENTITY); mm.set_instance_custom_data(i, Color(clampf(r.randfn(0.0, 0.24), -0.50, 0.50), r.randf(), 0.04 + 0.24 * pow(r.randf(), 2.6), r.randf()))
	fall = MultiMeshInstance3D.new(); fall.multimesh = mm; _stream = [_stream_mat("ore_stream", "rock030"), _stream_mat("ore_sheet", "gray_rocks")]; fall.material_override = _stream[0]
	var d := (path[-1].basis.z * Vector3(1, 0, 1)).normalized(); fall.transform = Transform3D(Basis(Vector3.UP.cross(d), Vector3.UP, d), tip); fall.custom_aabb = AABB(Vector3(-14, -34, -12), Vector3(28, 36, 32)); fall.set_meta("rt", false); add_child(fall)
	var N := 28; var Q := 10; var V := PackedVector3Array(); var U := PackedVector2Array(); var W := PackedVector2Array(); var NN := PackedVector3Array(); var I := PackedInt32Array()
	for sd in 2:
		for a in N + 1: for b in Q + 1: V.append(Vector3(b * 0.1, -a * 0.4, sd)); NN.append(Vector3.BACK); U.append(Vector2(b * 2.0 / Q - 1.0, a / float(N))); W.append(Vector2(sd, 0))
		for a in N: for b in Q: var c := sd * (N + 1) * (Q + 1) + a * (Q + 1) + b; I.append_array([c, c + 1, c + Q + 2, c, c + Q + 2, c + Q + 1])
	var arr := []; arr.resize(Mesh.ARRAY_MAX); arr[Mesh.ARRAY_VERTEX] = V; arr[Mesh.ARRAY_NORMAL] = NN; arr[Mesh.ARRAY_TEX_UV] = U; arr[Mesh.ARRAY_TEX_UV2] = W; arr[Mesh.ARRAY_INDEX] = I
	var am := ArrayMesh.new(); am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr); var mi := MeshInstance3D.new(); mi.mesh = am; mi.material_override = _stream[1]; mi.transform = fall.transform; mi.custom_aabb = fall.custom_aabb; mi.set_meta("rt", false); add_child(mi)
var _stream: Array[ShaderMaterial] = []
func _stream_mat(sh: String, tex: String) -> ShaderMaterial:
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/%s.gdshader" % sh); m.set_shader_parameter("rk_d", PBR.tex(tex, "diff")); m.set_shader_parameter("v0", OreLine.SPEED * 0.97); m.set_shader_parameter("slope", RockHeap.TAN); T.maps.mats.append(m); T.maps.bind(m); return m
func show_ore(run: float, load: PackedFloat32Array) -> void:
	var off := fposmod(run, MOD); var n := path.size()
	for i in n:
		var q: float = load[i]; var z := off; var j := i
		if (j == n - 1 or j == n0 - 1) and off > 0.6: q = 0.0      # последняя секция не выезжает за барабан
		ore.multimesh.set_instance_transform(i, Transform3D(path[i].basis.scaled_local(Vector3(sqrt(clampf(q, 0.0, 1.3)), clampf(q, 0.0, 1.3), 1.0)) if q > 0.02 else Basis.from_scale(Vector3.ONE * 0.0001), path[i] * Vector3(0, 0.004, z)))
	var h := maxf(0.5, tip.y - gy(tip.x, tip.z) - _hm)
	for m in _stream: m.set_shader_parameter("run_t", fposmod(run / OreLine.SPEED, 3600.0)); m.set_shader_parameter("fall_t", sqrt(2.0 * h / 9.81)); m.set_shader_parameter("load", clampf(load[n - 1], 0.0, 1.0))
func spin(dv: float) -> void:
	for n in drum: n.rotate_object_local(Vector3.RIGHT, dv / float(n.get_meta("r")))

# ---------- питание линии: КТП и щитовая у перегрузочного узла ----------
func _power() -> void:
	F = Transform3D(Basis.IDENTITY, Vector3(262.0, gy(262.0, -263.5), -263.5)); bx("conc", Vector3(9.4, 0.5, 4.2), Vector3(0, 0.0, 0)); var X := Vector3.RIGHT; var Y := Vector3.UP; var Z := Vector3.BACK      # блочная щитовая 6×2,4 м
	for q: Array in [[Vector3(-1.4, 0.4, 1.3), X, 5.6], [Vector3(4.2, 0.4, 1.3), -Z, 2.6], [Vector3(4.2, 0.4, -1.3), -X, 5.6], [Vector3(-1.4, 0.4, -1.3), Z, 2.6]]: clad("wall", q[0], q[1], Y, q[2], 2.6, [], 0.0, 0.20, 0.03)
	bx("blue", Vector3(6.1, 0.10, 3.1), Vector3(1.4, 3.05, 0)); bx("trim", Vector3(1.0, 2.05, 0.05), Vector3(3.2, 1.45, 1.36)); bx("dark", Vector3(0.9, 0.6, 0.05), Vector3(0.2, 2.2, 1.36)); bx("galv", Vector3(1.3, 0.05, 0.9), Vector3(3.2, 0.36, 1.85))
	bx("grey", Vector3(1.5, 1.5, 1.0), Vector3(-3.1, 1.15, 0)); for i in 14: for sd: float in [-1.0, 1.0]: bx("grey", Vector3(0.012, 1.15, 0.22), Vector3(-3.75 + i * 0.10, 1.10, sd * 0.61))      # масляный трансформатор: бак, рёбра, вводы
	for i in 3: cy("roll", 0.05, 0.065, 0.42, Vector3(-3.5 + i * 0.4, 2.12, 0), 12); cy("galv", 0.012, 0.012, 0.12, Vector3(-3.5 + i * 0.4, 2.38, 0), 6)
	for e: Array in [[Vector3(-4.6, 0.2, -1.9), Vector3(-1.6, 0.2, -1.9)], [Vector3(-4.6, 0.2, 1.9), Vector3(-1.6, 0.2, 1.9)], [Vector3(-4.6, 0.2, -1.9), Vector3(-4.6, 0.2, 1.9)]]:
		var L: float = (e[0] as Vector3).distance_to(e[1]); var n := maxi(1, roundi(L / 1.5)); for i in n + 1: var p: Vector3 = (e[0] as Vector3).lerp(e[1], i / float(n)); bar("grey", p, p + Vector3(0, 1.75, 0), 0.05, 0.05)
		for j in 9: bar("grey", e[0] + Vector3(0, 0.12 + j * 0.2, 0), e[1] + Vector3(0, 0.12 + j * 0.2, 0), 0.006, 0.006)
		for i in int(L / 0.1): var p: Vector3 = (e[0] as Vector3).lerp(e[1], i * 0.1 / L); bar("grey", p + Vector3(0, 0.1, 0), p + Vector3(0, 1.72, 0), 0.005, 0.005)
	_sign("КТП-630\n6/0,4 кВ", F * Vector3(-3.1, 1.3, 1.92), F.basis.z, 0.55, Color(0.6, 0.04, 0.03)); _box_col(Vector3(9.4, 3.2, 3.6), Transform3D(Basis.IDENTITY, F * Vector3(0, 1.6, 0))); F = Transform3D.IDENTITY

# ---------- фабрика: подштабельная галерея, главный корпус, сгустители, эстакада труб ----------
func _plant() -> void:
	F = Transform3D.IDENTITY; var X := Vector3.RIGHT; var Y := Vector3.UP; var Z := Vector3.BACK; var c := land(); var g := gy(FAB.x - 42.0, FAB.z); var x0 := FAB.x - 42.0; var x1 := FAB.x + 42.0; var z0 := FAB.z - 25.0; var z1 := FAB.z + 25.0; var H := 25.0
	# портал подштабельной галереи и наклонная галерея в корпус
	var px := c.x + 31.0; var pg := gy(px, c.z); bx("conc", Vector3(1.2, 4.6, 6.4), Vector3(px - 0.4, pg + 1.9, c.z)); bx("dark", Vector3(0.1, 3.0, 4.0), Vector3(px + 0.21, pg + 1.6, c.z)); for sd: float in [-1.0, 1.0]: bar("conc", Vector3(px, pg + 1.6, c.z + sd * 3.2), Vector3(px + 5.5, pg + 0.2, c.z + sd * 4.6), 0.5, 3.2)
	var a := Vector3(px + 0.4, pg + 0.6, c.z); var b := Vector3(x0 - 0.2, g + 17.5, FAB.z); _shell(a, b, 3.4, 2.8); for t: float in [0.3, 0.52, 0.74, 0.94]: _leg(a.lerp(b, t), (b - a), 3.4)
	# главный корпус: цоколь, профлист, ленточные окна, фронтоны, фонарь, ворота
	bx("conc", Vector3(x1 - x0 + 0.5, 3.2, z1 - z0 + 0.5), Vector3(FAB.x, g - 0.4, FAB.z)); var W := x1 - x0; var D := z1 - z0; var hb := H - 1.2; var rise := D * 0.5 * 0.13
	var S_ := []; for i in 7: S_.append(Rect2(3.0 + i * 11.6, 12.0, 8.4, 2.2)); S_.append(Rect2(3.0 + i * 11.6, 19.0, 8.4, 1.4))
	var gate := Rect2(38.0, 0.0, 6.0, 6.0); var E_ := []; for i in 4: E_.append(Rect2(3.0 + i * 11.6, 12.0, 8.4, 2.2))
	for q: Array in [[Vector3(x0, g + 1.2, z1), X, W, S_ + [gate], 0.0], [Vector3(x1, g + 1.2, z1), -Z, D, E_, rise], [Vector3(x1, g + 1.2, z0), -X, W, S_, 0.0], [Vector3(x0, g + 1.2, z0), Z, D, E_, rise]]:
		var o: Vector3 = q[0]; var u: Vector3 = q[1]; var n := u.cross(Y); var w: float = q[2]; clad("wall", o, u, Y, w, 16.6, q[3], 0.0, 0.5, 0.06); clad("blue", o + Y * 16.6, u, Y, w, hb - 16.6, q[3].map(func(r: Rect2) -> Rect2: return Rect2(r.position - Vector2(0, 16.6), r.size)).filter(func(r: Rect2) -> bool: return r.position.y >= 0.0), q[4], 0.5, 0.06)
		for y: float in [0.0, 16.6, hb]: bar("trim", o + Y * y + n * 0.08, o + u * w + Y * y + n * 0.08, 0.08, 0.26)
		bar("trim", o + n * 0.02, o + n * 0.02 + Y * hb, 0.4, 0.4); for r: Rect2 in q[3]: if r.size.y < 3.0: win(o, u, Y, r, roundi(r.size.x / 1.4))
		for i in int(w / 11.6): if i > 0: tb("trim", [o + u * (i * 11.6) + n * 0.18 + Y * (hb - 0.5), o + u * (i * 11.6) + n * 0.18 - Y * 1.0], 0.075, 10)      # водостоки
	var al := atan(0.13); var sl := (D * 0.5 + 0.8) / cos(al); var ye := g + H + 0.05 - 0.8 * 0.13; clad("blue", Vector3(x0 - 0.6, ye, z1 + 0.8), X, Vector3(0, sin(al), -cos(al)), W + 1.2, sl, [], 0.0, 0.5, 0.05); clad("blue", Vector3(x1 + 0.6, ye, z0 - 0.8), -X, Vector3(0, sin(al), cos(al)), W + 1.2, sl, [], 0.0, 0.5, 0.05)
	var yr := ye + sl * sin(al); bx("grey", Vector3(60.0, 2.4, 5.0), Vector3(FAB.x, yr + 0.7, FAB.z)); bx("trim", Vector3(61.0, 0.12, 6.2), Vector3(FAB.x, yr + 1.95, FAB.z)); for i in 20: for sd: float in [-1.0, 1.0]: bx("dark", Vector3(2.4, 1.3, 0.06), Vector3(FAB.x - 28.5 + i * 3.0, yr + 0.9, FAB.z + sd * 2.52))
	for i in 5: var v := Vector3(x0 + 10.0 + i * 16.0, yr - 1.2, FAB.z + 13.0); cy("grey", 0.7, 0.7, 2.8, v + Vector3(0, 0.6, 0), 24); cy("grey", 1.05, 0.75, 0.5, v + Vector3(0, 2.3, 0), 24); cy("grey", 0.5, 1.1, 0.45, v + Vector3(0, 2.8, 0), 24)      # крышные вентиляторы
	var gx := x0 + 41.0; for i in 12: bx("grey", Vector3(5.9, 0.5, 0.06), Vector3(gx, g + 1.45 + i * 0.5, z1 - 0.10)); bx("dark", Vector3(5.9, 0.012, 0.07), Vector3(gx, g + 1.2 + i * 0.5, z1 - 0.09))
	bx("trim", Vector3(6.6, 0.3, 0.3), Vector3(gx, g + 7.3, z1 + 0.05)); for sd: float in [-1.0, 1.0]: bx("trim", Vector3(0.3, 6.0, 0.3), Vector3(gx + sd * 3.12, g + 4.2, z1 + 0.03)); cy("yellow", 0.11, 0.11, 1.2, Vector3(gx + sd * 3.6, gy(gx, z1 + 2.0) + 0.55, z1 + 2.0), 18)
	bar("conc", Vector3(gx, g + 1.0, z1 + 0.2), Vector3(gx, gy(gx, z1 + 9.0) - 0.1, z1 + 9.0), 7.0, 0.5)
	_sign("ОБОГАТИТЕЛЬНАЯ ФАБРИКА № 3", Vector3(FAB.x, g + 22.2, z1 + 0.14), Z, 46.0, Color(0.86, 0.86, 0.85), 160)
	# пристройка АБК фабрики
	for q: Array in [[Vector3(x1, g + 0.4, z1), X, 16.0], [Vector3(x1 + 16.0, g + 0.4, z1), -Z, 24.0], [Vector3(x1 + 16.0, g + 0.4, z1 - 24.0), -X, 16.0]]:
		var u: Vector3 = q[1]; var Hh := []; for f in 3: for i in int(float(q[2]) / 4.0): Hh.append(Rect2(1.1 + i * 4.0, 1.0 + f * 3.4, 1.8, 1.6))
		clad("white", q[0], u, Y, q[2], 10.6, Hh, 0.0, 0.5, 0.012); for r: Rect2 in Hh: win(q[0], u, Y, r, 2)
		bar("trim", q[0] + Y * 10.6, q[0] + u * float(q[2]) + Y * 10.6, 0.35, 0.5); bar("conc", q[0] - Y * 0.7, q[0] + u * float(q[2]) - Y * 0.7, 0.3, 2.2)
	bx("grey", Vector3(16.0, 0.12, 24.0), Vector3(x1 + 8.0, g + 10.9, z1 - 12.0))
	# сгустители: чаша, ферма с приводом, перелив, гребковый вал
	for q: Vector3 in [Vector3(778.0, 0, -274.0), Vector3(816.0, 0, -274.0)]:
		var R := 14.0; var t := gy(q.x, q.z); var o := q + Vector3(0, t, 0); var cm := CylinderMesh.new(); cm.cap_top = false; cm.cap_bottom = false; cm.top_radius = R; cm.bottom_radius = R; cm.height = 5.6; cm.radial_segments = 96; k._append(M.conc, cm.get_mesh_arrays(), Transform3D(Basis.IDENTITY, o + Vector3(0, 1.6, 0)))
		var inner := cm.get_mesh_arrays(); cm.top_radius = R - 0.35; cm.bottom_radius = R - 0.35; cm.flip_faces = true; k._append(M.conc, cm.get_mesh_arrays(), Transform3D(Basis.IDENTITY, o + Vector3(0, 1.6, 0))); cy("slurry", R - 0.3, R - 0.3, 0.1, o + Vector3(0, 3.75, 0), 96)
		var P := []; for i in 65: var w := i * TAU / 64.0; P.append(o + Vector3(cos(w) * (R + 0.75), 4.25, sin(w) * (R + 0.75)))
		tb("yellow", P.map(func(p: Vector3) -> Vector3: return p + Vector3(0, 1.1, 0)), 0.024, 6); tb("yellow", P.map(func(p: Vector3) -> Vector3: return p + Vector3(0, 0.55, 0)), 0.018, 6)
		for i in 64: tb("yellow", [P[i], P[i] + Vector3(0, 1.1, 0)], 0.022, 6); bar("galv", P[i].lerp(o + Vector3(0, 4.25, 0), 0.028), P[i + 1].lerp(o + Vector3(0, 4.25, 0), 0.028), 0.85, 0.04); if i % 4 == 0: ib("steel", P[i] - Vector3(0, 4.6, 0), P[i], 0.16, 0.14)
		for sd: float in [-1.0, 1.0]:
			ib("steel", o + Vector3(-R - 0.6, 4.6, sd * 1.1), o + Vector3(R + 0.6, 4.6, sd * 1.1), 0.35, 0.2); ib("steel", o + Vector3(-R - 0.6, 6.0, sd * 1.1), o + Vector3(R + 0.6, 6.0, sd * 1.1), 0.16, 0.14)
			for i in 19: bar("steel", o + Vector3(-R - 0.6 + i * 1.6, 4.6, sd * 1.1), o + Vector3(-R - 0.6 + (i + 0.5) * 1.6, 6.0, sd * 1.1), 0.07, 0.07); bar("steel", o + Vector3(-R - 0.6 + (i + 0.5) * 1.6, 6.0, sd * 1.1), o + Vector3(-R - 0.6 + minf((i + 1) * 1.6, 2.0 * R + 1.2), 4.6, sd * 1.1), 0.07, 0.07)
		bx("galv", Vector3(R * 2.0 + 1.0, 0.05, 2.0), o + Vector3(0, 4.8, 0)); cy("grey", 1.1, 1.1, 1.5, o + Vector3(0, 5.6, 0), 30); bx("trim", Vector3(1.0, 0.9, 0.7), o + Vector3(1.4, 5.4, 0)); cy("steel", 0.22, 0.22, 6.0, o + Vector3(0, 2.0, 0), 18); cy("grey", 2.2, 2.2, 1.0, o + Vector3(0, 4.0, 0), 40); _zig(o + Vector3(R + 1.4, 0.1, -1.0), 4.2)
		_box_col(Vector3(R * 1.9, 5.0, R * 1.9), Transform3D(Basis.IDENTITY, o + Vector3(0, 2.4, 0)))
	# эстакада пульпопроводов от сгустителей к корпусу
	var y1 := g + 5.4; for i in 9: var x := 770.0 + i * 7.0; for sd: float in [-1.0, 1.0]: var t := gy(x, -297.0 + sd * 1.2); ib("steel", Vector3(x, t, -297.0 + sd * 1.2), Vector3(x, y1, -297.0 + sd * 1.2), 0.18, 0.16); bx("conc", Vector3(0.7, 0.6, 0.7), Vector3(x, t, -297.0 + sd * 1.2))
	for i in 9: var x := 770.0 + i * 7.0; ib("steel", Vector3(x, y1, -298.6), Vector3(x, y1, -295.4), 0.18, 0.14)
	for e: Array in [[-298.0, 0.21, "grey"], [-297.35, 0.21, "grey"], [-296.6, 0.30, "galv"], [-295.9, 0.13, "trim"]]: tb(e[2], bend([Vector3(766.0, y1 + 0.1 + float(e[1]), e[0]), Vector3(829.0 + float(e[1]) * 4.0, y1 + 0.1 + float(e[1]), e[0]), Vector3(829.0 + float(e[1]) * 4.0, y1 + 0.1 + float(e[1]), z1 + 0.2)], 1.2), e[1], 18)
	for q: Array in [[778.0, -288.0], [816.0, -288.0]]: tb("grey", bend([Vector3(q[0], gy(q[0], q[1]) + 1.0, float(q[1]) - 0.2), Vector3(q[0], gy(q[0], q[1]) + 1.0, -293.0), Vector3(q[0], y1 + 0.31, -293.0), Vector3(q[0], y1 + 0.31, -297.35)], 0.8), 0.19, 16)
	_box_col(Vector3(W, 28.0, D), Transform3D(Basis.IDENTITY, Vector3(FAB.x, g + 14.0, FAB.z))); _box_col(Vector3(16, 12, 24), Transform3D(Basis.IDENTITY, Vector3(x1 + 8.0, g + 6.0, z1 - 12.0)))
## Закрытая наклонная галерея из профлиста: оболочка, окна, ферма снизу
func _shell(a: Vector3, b: Vector3, w: float, h: float) -> void:
	F = _frame(a, b); var L := a.distance_to(b); var Z := Vector3.BACK; var Y := Vector3.UP; var HL := []; var q := 3.0; while q < L - 3.0: HL.append(Rect2(q, 1.2, 1.6, 0.8)); q += 6.0
	var HR := HL.map(func(r: Rect2) -> Rect2: return Rect2(L - r.end.x, r.position.y, r.size.x, r.size.y)); clad("wall", Vector3(w * 0.5, 0, L), -Z, Y, L, h, HR, 0.0, 0.33, 0.045); clad("wall", Vector3(-w * 0.5, 0, 0), Z, Y, L, h, HL, 0.0, 0.33, 0.045)
	for r: Rect2 in HR: win(Vector3(w * 0.5, 0, L), -Z, Y, r, 1)
	for r: Rect2 in HL: win(Vector3(-w * 0.5, 0, 0), Z, Y, r, 1)
	var t := deg_to_rad(12.0); var sl := (w * 0.5 + 0.25) / cos(t); clad("blue", Vector3(w * 0.5 + 0.25, h, L), -Z, Vector3(-cos(t), sin(t), 0), L, sl, [], 0.0, 0.33, 0.04); clad("blue", Vector3(-w * 0.5 - 0.25, h, 0), Z, Vector3(cos(t), sin(t), 0), L, sl, [], 0.0, 0.33, 0.04)
	bx("steel", Vector3(w, 0.10, L), Vector3(0, -0.02, L * 0.5)); for sd: float in [-1.0, 1.0]: ib("steel", Vector3(sd * w * 0.46, -0.25, 0), Vector3(sd * w * 0.46, -0.25, L), 0.35, 0.2); ib("steel", Vector3(sd * w * 0.46, -1.7, 4.0), Vector3(sd * w * 0.46, -1.7, L), 0.2, 0.16); q = 4.0; while q < L - 2.0: bar("steel", Vector3(sd * w * 0.46, -1.7, q), Vector3(sd * w * 0.46, -0.3, q + 1.5), 0.09, 0.09); bar("steel", Vector3(sd * w * 0.46, -0.3, q + 1.5), Vector3(sd * w * 0.46, -1.7, minf(q + 3.0, L)), 0.09, 0.09); q += 3.0
	F = Transform3D.IDENTITY
func _leg(p: Vector3, d: Vector3, w: float) -> void:
	var s := Vector3.UP.cross((d * Vector3(1, 0, 1)).normalized()).normalized(); var P := []
	for sd: float in [-1.0, 1.0]:
		var tp := p + s * sd * w * 0.46 - Vector3(0, 1.9, 0); var g := gy(tp.x, tp.z); if tp.y - g < 1.0: return
		var ft := tp + s * sd * (tp.y - g) * 0.10; ft.y = g + 0.2; ib("steel", ft, tp, 0.32, 0.30); bx("conc", Vector3(1.4, 1.0, 1.4), ft - Vector3(0, 0.5, 0)); P.append([ft, tp])
	var n := maxi(1, roundi((P[0][1].y - P[0][0].y) / 3.6)); for i in n: var a0: Vector3 = P[0][0].lerp(P[0][1], float(i) / n); var a1: Vector3 = P[0][0].lerp(P[0][1], float(i + 1) / n); var b0: Vector3 = P[1][0].lerp(P[1][1], float(i) / n); var b1: Vector3 = P[1][0].lerp(P[1][1], float(i + 1) / n); bar("steel", a1, b1, 0.12, 0.14); bar("steel", a0, b1, 0.08, 0.08); bar("steel", b0, a1, 0.08, 0.08)

# ---------- свет ----------
func _lights() -> void:
	_lens = StandardMaterial3D.new(); _lens.albedo_color = Color(0.75, 0.76, 0.78); _lens.roughness = 0.2; _lens.emission_enabled = true; _lens.emission = Color(1.0, 0.95, 0.86); _lens.emission_energy_multiplier = 0.0; M["lens"] = _lens; var g := gy(FAB.x, FAB.z + 26.0); var tg := gy(TT.x, TT.z)
	for q: Array in [[Vector3(TT.x + 1.0, tg + 6.6, TT.z + 4.1), Vector3(0.2, -1.0, 0.7)], [Vector3(TT.x + 4.1, tg + 6.6, TT.z + 1.0), Vector3(0.9, -1.0, 0.2)], [tip + Vector3(-1.0, 1.6, 1.9), Vector3(0.5, -1.0, 0.25)], [Vector3(FAB.x - 1.0, g + 8.6, FAB.z + 25.5), Vector3(0, -1.0, 0.8)], [Vector3(FAB.x + 26.0, g + 8.6, FAB.z + 25.5), Vector3(0, -1.0, 0.8)], [Vector3(FAB.x - 28.0, g + 8.6, FAB.z + 25.5), Vector3(0, -1.0, 0.8)]]:
		var d: Vector3 = (q[1] as Vector3).normalized(); var x := Vector3.UP.cross(d).normalized(); F = Transform3D(Basis(x, d.cross(x), d), q[0]); bx("dark", Vector3(0.42, 0.32, 0.08), Vector3.ZERO); bx("lens", Vector3(0.36, 0.26, 0.01), Vector3(0, 0, 0.042)); F = Transform3D.IDENTITY
		var s := SpotLight3D.new(); s.light_energy = 16.0; s.spot_angle = 62.0; s.spot_range = 40.0; s.spot_angle_attenuation = 0.6; s.light_color = Color(1.0, 0.95, 0.86); s.visible = false; s.distance_fade_enabled = true; s.distance_fade_begin = 260.0; s.distance_fade_length = 60.0; add_child(s); s.look_at_from_position(q[0] + d * 0.06, q[0] + d * 2.0, Vector3.UP); lamps.append(s)
	# предпусковая сигнализация: маячки у хвоста, на мостике и у головы
	_bm_mat = StandardMaterial3D.new(); _bm_mat.albedo_color = Color(0.85, 0.35, 0.02); _bm_mat.roughness = 0.25; _bm_mat.emission_enabled = true; _bm_mat.emission = Color(1.0, 0.42, 0.04); _bm_mat.emission_energy_multiplier = 0.0; M["beacon"] = _bm_mat
	for X: Transform3D in [path[n0 + 1], path[n0 + 27], path[-1]]: var p := X * Vector3(-1.3, 1.5, 3.0); bar("steel", X * Vector3(-1.02, -0.3, 3.0), p, 0.05, 0.05); cy("dark", 0.075, 0.075, 0.05, p + Vector3(0, 0.02, 0), 16); cy("beacon", 0.05, 0.065, 0.13, p + Vector3(0, 0.11, 0), 16); var o := OmniLight3D.new(); o.light_color = Color(1.0, 0.45, 0.06); o.omni_range = 9.0; o.light_energy = 0.0; o.distance_fade_enabled = true; o.distance_fade_begin = 120.0; add_child(o); o.position = p + Vector3(0, 0.2, 0); beacons.append(o)
func signal_on(on: bool, t: float) -> void:
	var e := (1.0 if fposmod(t * 1.6, 1.0) < 0.5 else 0.0) if on else 0.0; if _bm_mat.emission_energy_multiplier != e * 14.0: _bm_mat.emission_energy_multiplier = e * 14.0; for o in beacons: o.light_energy = e * 5.0
