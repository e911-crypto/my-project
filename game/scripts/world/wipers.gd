class_name Wipers
extends Node3D
## Стеклоочистители всей техники (замечание заказчика 25.12.2026: «почему во время дождя ни у кого не работают дворники»).
## Щётка ходит по лобовому стеклу, пока идёт дождь и работает двигатель: морось — с паузой, дождь — 45 ходов в минуту, ливень — 65
## (две скорости и ≥ 45 ходов на быстрой — Правила ООН и FMVSS 104; паузы — ОЦЕНКА). Капли смывает шейдер стекла (wipers.gdshaderinc).
## Плоскость стекла берётся с самой модели: треугольники остекления внутри коробки из SPEC, смотрящие по нормали.

static var all: Array[Wipers] = []
static var _fit: Dictionary = {}

## Сетка: [имя узла, угол коробки от, до, нормаль, раскладка]; раскладка — [щёток, шаг осей, x и y оси, радиусы от и до, углы покоя и дальнего края°].
## Доли: x — от полуширины, y — от высоты стекла
const SPEC: Dictionary = {
	"v2_chassis": [[Vector3(1.05, 3.55, 3.90), Vector3(2.75, 4.65, 4.45), Vector3(0, 0.29, 0.96), [1, 0.0, 0.0, -0.03, 0.16, 0.80, 14.0, 166.0]]],
	"pc_upper": [[Vector3(0.70, 2.96, 1.50), Vector3(1.90, 3.98, 1.86), Vector3(0, 0.15, 0.99), [1, 0.0, 0.90, -0.045, 0.22, 0.90, 93.0, 172.0]]],
	"sd32_body": [
		[Vector3(-0.25, 2.25, 0.10), Vector3(0.25, 3.60, 0.30), Vector3(0, 0, 1), [1, 0.0, 0.0, 1.0, 0.27, 1.04, -101.0, -79.0]],
		[Vector3(0.26, 2.00, -0.32), Vector3(0.68, 3.60, 0.20), Vector3(0.78, 0, 0.63), [1, 0.0, 0.0, 1.0, 0.27, 1.04, -101.0, -79.0]],
		[Vector3(-0.68, 2.00, -0.32), Vector3(-0.26, 3.60, 0.20), Vector3(-0.78, 0, 0.63), [1, 0.0, 0.0, 1.0, 0.27, 1.04, -101.0, -79.0]]],
	"zl50_rear": [[Vector3(-0.44, 2.22, 0.24), Vector3(0.44, 3.38, 0.60), Vector3(0, 0.25, 0.97), [1, 0.0, 0.0, -0.02, 0.20, 0.86, 62.0, 118.0]]],
	"ural_cab": [[Vector3(-0.78, 2.08, 2.20), Vector3(0.78, 2.64, 2.56), Vector3(0, 0.32, 0.95), [2, 0.74, -0.47, -0.06, 0.09, 0.43, 7.0, 140.0]]],
	"uaz_cab": [[Vector3(-0.68, 1.36, 0.42), Vector3(0.68, 1.88, 0.80), Vector3(0, 0.44, 0.89), [2, 0.60, -0.50, -0.05, 0.09, 0.42, 6.0, 135.0]]],
	"kamaz_cab": [[Vector3(-1.05, 2.10, 3.78), Vector3(1.05, 2.78, 4.10), Vector3(0, 0.32, 0.95), [3, 0.62, -0.64, -0.05, 0.10, 0.55, 6.0, 118.0]]],
	"sdm25_frame": [[Vector3(-0.84, 2.03, -1.12), Vector3(0.84, 3.62, -0.85), Vector3(0, -0.11, 0.99), [1, 0.0, 0.0, 0.02, 0.32, 1.16, 47.0, 133.0]]],
	"dml": [[Vector3(1.08, 2.20, 4.88), Vector3(2.58, 3.52, 5.25), Vector3(0, -0.21, 0.98), [1, 0.0, 0.0, 0.99, 0.26, 0.96, -139.0, -41.0]]],
	# пантограф ПАЗа: ось на кузове (x, y), плечо рычага, длина щётки, углы покоя и дальнего края от горизонтали наружу, вынос оси ведомого рычага
	"paz_front_glass": [[Vector3(-0.90, 1.55, 2.70), Vector3(0.90, 2.80, 3.00), Vector3(0, 0.118, 0.993), ["panto", 0.885, 1.505, 0.705, 0.730, 141.0, 99.0, Vector2(-0.048, -0.022)]]],
	# УАЗ Пикап: оси (0,594) и (−0,044) по снимку, щётки в покое лежат к правому борту
	"l200_glass_f": [[Vector3(-0.77, 1.28, 0.36), Vector3(0.77, 1.72, 1.34), Vector3(0, 0.907, 0.421), [2, 0.545, 0.0, 0.022, 0.13, 0.62, 174.0, 84.0, true]]],
	"patriot_glass_f": [[Vector3(-0.74, 1.34, 0.28), Vector3(0.74, 1.88, 1.00), Vector3(0, 0.66, 0.75), [2, 0.638, -0.062, 0.012, 0.13, 0.62, 176.0, 82.0, true]]],
	# Hilux: оси у левой стойки и посередине, щётки в покое лежат к правому борту вровень с капотом (снимок спереди, зеркально для левого руля)
	"hilux_glass_f": [[Vector3(-0.75, 1.26, 0.50), Vector3(0.75, 1.72, 1.42), Vector3(0, 0.857, 0.515), [2, 0.530, 0.0, 0.026, 0.13, 0.64, 174.0, 84.0, true]]],
}

var host: Node3D
var items: Array = []          # [щётки: Array[Node3D], сетки стекла, угол покоя, дальний угол, Transform3D плоскости, оси]
var t: float = 0.0
var tc: float = 1.33
var tp: float = 1.33
var on: bool = false
var _rest: bool = false
var k: float = 1.0                # моторчики не одинаковы: ход чуть быстрее или медленнее


## Поставить дворники на машину; key — имя вида, если у сетки стекла нет своего имени
static func fit(v: Node3D, key := "") -> Wipers:
	var w: Wipers = Wipers.new()
	w.name = "Wipers"
	w.host = v
	for mi: MeshInstance3D in v.find_children("*", "MeshInstance3D", true, false):
		var k: String = str(mi.name) if SPEC.has(str(mi.name)) else key
		if not SPEC.has(k) or mi.mesh == null or (k == key and str(mi.name) in ["shade", "far1", "far2"]):
			continue
		var i: int = 0
		for q: Array in SPEC[k]:
			var f: Array = _plane(mi, "%d|%d" % [mi.mesh.get_instance_id(), i], q)
			if not f.is_empty():
				w._put(mi, f, q[3], i)
			i += 1
	if w.items.is_empty():
		push_warning("дворники: лобовое стекло не найдено — %s %s" % [key, v.name])
		w.free()
		return null
	w.t = absf(fmod(float(v.get_instance_id() % 997) * 0.37, 1.3))      # щётки разных машин не ходят в ногу
	w.k = 0.93 + 0.14 * absf(fmod(float(v.get_instance_id() % 991) * 0.61, 1.0))
	v.add_child(w)
	all.append(w)
	return w


func _exit_tree() -> void:
	all.erase(self)


## Плоскость стекла: [нижняя середина, нормаль, полуширина, высота]
static func _plane(mi: MeshInstance3D, id: String, q: Array) -> Array:
	if _fit.has(id):
		return _fit[id]
	var lo: Vector3 = q[0]
	var hi: Vector3 = q[1]
	var n0: Vector3 = (q[2] as Vector3).normalized()
	var P: PackedVector3Array = PackedVector3Array()
	var N: Vector3 = Vector3.ZERO
	for s: int in mi.mesh.get_surface_count():
		if not _glass(mi.get_active_material(s)):
			continue
		var A: Array = mi.mesh.surface_get_arrays(s)
		var V: PackedVector3Array = A[Mesh.ARRAY_VERTEX]
		var I: PackedInt32Array = A[Mesh.ARRAY_INDEX] if A[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(V.size()))
		for j: int in range(0, I.size() - 2, 3):
			var a: Vector3 = V[I[j]]
			var b: Vector3 = V[I[j + 1]]
			var c: Vector3 = V[I[j + 2]]
			var m: Vector3 = (a + b + c) / 3.0
			if m.x < lo.x or m.y < lo.y or m.z < lo.z or m.x > hi.x or m.y > hi.y or m.z > hi.z:
				continue
			var g: Vector3 = (b - a).cross(c - a)
			if g.length() < 1.0e-7 or absf(g.normalized().dot(n0)) < 0.80:
				continue
			N += g * signf(g.dot(n0))
			for p: Vector3 in [a, b, c]:
				P.append(p)
	if P.size() < 6:
		_fit[id] = []
		return []
	var n: Vector3 = N.normalized()
	var up: Vector3 = (Vector3.UP - n * n.y).normalized()
	var rt: Vector3 = up.cross(n)
	var x0: float = INF
	var x1: float = -INF
	var y0: float = INF
	var y1: float = -INF
	var d: float = -INF
	for p: Vector3 in P:
		x0 = minf(x0, p.dot(rt))
		x1 = maxf(x1, p.dot(rt))
		y0 = minf(y0, p.dot(up))
		y1 = maxf(y1, p.dot(up))
		d = maxf(d, p.dot(n))
	_fit[id] = [rt * (x0 + x1) * 0.5 + up * y0 + n * d, n, (x1 - x0) * 0.5, y1 - y0]
	return _fit[id]


static func _glass(m: Material) -> bool:
	return m is ShaderMaterial and (m as ShaderMaterial).shader != null and (m as ShaderMaterial).shader.resource_path.get_file() in ["car_glass.gdshader", "soiled_glass.gdshader"]


## Два пантографа зеркально: щётка держит наклон, рычаг и тяга ходят параллельно. Плоскость каждой половины — по точкам её стекла
func _panto(mi: MeshInstance3D, f: Array, L: Array) -> void:
	var n: Vector3 = f[1]
	var o: Vector3 = f[0]
	var up: Vector3 = (Vector3.UP - n * n.y).normalized()
	var rt: Vector3 = up.cross(n)
	var al: float = L[3]
	var H: float = L[4]
	var c: Vector2 = Vector2((Vector3(L[1], L[2], o.z) - o).dot(rt), (Vector3(L[1], L[2], o.z + (o.y - float(L[2])) * n.y / n.z) - o).dot(up))
	var tz: float = WiperModel.tip_z(H)
	var S: Array = []
	for sd: float in [-1.0, 1.0]:
		var lk: Vector2 = Vector2((L[7] as Vector2).x * sd, (L[7] as Vector2).y)
		# наклон половины стекла: стекло выгнуто, у середины и у края разная глубина
		var A: Array[float] = [_depth(mi, f, Vector2(sd * 0.30, 0.55)), _depth(mi, f, Vector2(sd * 0.76, 0.70))]
		var sl: float = (A[1] - A[0]) / 0.46
		var X: Transform3D = Transform3D(Basis(rt, up, n) * Basis(Vector3.UP, atan(sl) * sd), o + rt * sd * c.x + up * c.y - n * (A[1] + (c.x - 0.76) * sl - 0.001))
		var N: Array[MeshInstance3D] = []
		for m: Mesh in [WiperModel.panto_arm(al, tz), WiperModel.panto_rod(al, tz), WiperModel.blade(-H * 0.5, H * 0.5, false, false, Vector2(lk.y, -lk.x)), WiperModel.base(0.0, 0.62)]:
			var a: MeshInstance3D = MeshInstance3D.new()
			a.mesh = m
			a.name = "wiper"
			a.visibility_range_end = 130.0
			mi.add_child(a, true)      # true — «wiper2», «wiper3»: без него одинаковые имена становятся @MeshInstance3D@…, и чистка щёток от пыли узнаёт только первую
			N.append(a)
		N[3].transform = X
		S.append([N[0], N[1], N[2], X, sd, lk])
	mi.set_instance_shader_parameter("wz_o", Vector4(o.x, o.y, o.z, f[2]))
	mi.set_instance_shader_parameter("wz_n", Vector4(n.x, n.y, n.z, f[3]))
	mi.set_instance_shader_parameter("wz_a", Vector4(c.x, c.y, al, H * 0.5))
	mi.set_instance_shader_parameter("wz_b", Vector4(0.0, -1.0, deg_to_rad(L[5]), deg_to_rad(L[6])))
	items.append([S, [mi] as Array[MeshInstance3D], deg_to_rad(L[5]), deg_to_rad(L[6]), [], al])


## Насколько стекло глубже общей плоскости в точке q (вправо, вверх от нижней середины)
static func _depth(mi: MeshInstance3D, f: Array, q: Vector2) -> float:
	var n: Vector3 = f[1]
	var up: Vector3 = (Vector3.UP - n * n.y).normalized()
	var best: float = INF
	var d: float = 0.0
	for s: int in mi.mesh.get_surface_count():
		for p: Vector3 in (mi.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX] as PackedVector3Array):
			var e: Vector3 = p - (f[0] as Vector3)
			var r: float = Vector2(e.dot(up.cross(n)), e.dot(up)).distance_squared_to(q)
			if r < best and absf(e.dot(n)) < 0.10:
				best = r
				d = -e.dot(n)
	return d


func _put(mi: MeshInstance3D, f: Array, L: Array, idx: int) -> void:
	if L[0] is String:
		_panto(mi, f, L)
		return
	var n: Vector3 = f[1]
	var up: Vector3 = (Vector3.UP - n * n.y).normalized()
	var hw: float = f[2]
	var h: float = f[3]
	var r1: float = minf(L[5], h * 1.02)
	var p: Vector2 = Vector2(float(L[2]) * hw, float(L[3]) * h if absf(L[3]) > 0.5 else float(L[3]))
	var X: Transform3D = Transform3D(Basis(up.cross(n), up, n), f[0])
	var B: Array[Node3D] = []
	var bow: PackedFloat64Array = _bow(mi, f) if L.size() > 8 and L[8] else PackedFloat64Array()
	for i: int in int(L[0]):
		var a: Node3D = _arm(float(L[4]), r1)
		mi.add_child(a, true)
		a.transform = X.translated_local(Vector3(p.x + float(L[1]) * i, p.y, 0.0))
		var bs: MeshInstance3D = MeshInstance3D.new()
		bs.mesh = WiperModel.base(float(L[4]), r1, not bow.is_empty())
		bs.name = "wiper_base"
		bs.visibility_range_end = 60.0
		mi.add_child(bs, true)
		bs.transform = a.transform if p.y < 0.3 else a.transform.rotated_local(Vector3.BACK, PI)
		if not bow.is_empty():
			var q: Vector2 = Vector2(p.x + float(L[1]) * i, p.y)
			a.set_meta("bow", _ride(bow, q, float(L[4]), r1, deg_to_rad(L[6]), deg_to_rad(L[7])))
			bs.transform = X.translated_local(Vector3(q.x, q.y, -_bowd(bow, q)))
		B.append(a)
	var G: Array[MeshInstance3D] = [mi]
	for c: Node in mi.get_children():
		if c is MeshInstance3D and str(c.name).begins_with("far"):
			G.append(c)
	for g: MeshInstance3D in G:
		var o: Vector3 = f[0]
		var sf: String = "" if idx == 0 else str(idx + 1)      # до трёх граней фонаря кабины; раскладка щёток у них общая
		g.set_instance_shader_parameter("wz_o" + sf, Vector4(o.x, o.y, o.z, hw))
		g.set_instance_shader_parameter("wz_n" + sf, Vector4(n.x, n.y, n.z, h))
		if idx == 0:
			g.set_instance_shader_parameter("wz_a", Vector4(p.x, p.y, L[4], r1))
			g.set_instance_shader_parameter("wz_b", Vector4(L[1], L[0], deg_to_rad(L[6]), deg_to_rad(L[7])))
	if idx > 0:
		G = []
	items.append([B, G, deg_to_rad(L[6]), deg_to_rad(L[7]), B.map(func(e: Node3D) -> Transform3D: return e.transform)])


## Выпуклость лобового стекла: глубина под общей плоскостью d = c0 + c1·x + c2·y + c3·x² + c4·x·y + c5·y², по всем вершинам стекла
static func _bow(mi: MeshInstance3D, f: Array) -> PackedFloat64Array:
	var n: Vector3 = f[1]
	var up: Vector3 = (Vector3.UP - n * n.y).normalized()
	var rt: Vector3 = up.cross(n)
	var A: Array[PackedFloat64Array] = []
	for i: int in 6:
		var z: PackedFloat64Array = PackedFloat64Array()
		z.resize(7)
		A.append(z)
	for s: int in mi.mesh.get_surface_count():
		if not _glass(mi.get_active_material(s)):
			continue
		for p: Vector3 in (mi.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX] as PackedVector3Array):
			var e: Vector3 = p - (f[0] as Vector3)
			var x: float = e.dot(rt)
			var y: float = e.dot(up)
			var g: Array[float] = [1.0, x, y, x * x, x * y, y * y, -e.dot(n)]
			for i: int in 6:
				for j: int in 7:
					A[i][j] += g[i] * g[j]
	for i: int in 6:      # исключение Гаусса с выбором строки
		var b: int = i
		for j: int in range(i + 1, 6):
			if absf(A[j][i]) > absf(A[b][i]):
				b = j
		var w: PackedFloat64Array = A[i]
		A[i] = A[b]
		A[b] = w
		if absf(A[i][i]) < 1.0e-12:
			return PackedFloat64Array()
		for j: int in 6:
			if j != i:
				var q: float = A[j][i] / A[i][i]
				for m: int in range(i, 7):
					A[j][m] -= q * A[i][m]
	var C: PackedFloat64Array = PackedFloat64Array()
	for i: int in 6:
		C.append(A[i][6] / A[i][i])
	return C


static func _bowd(c: PackedFloat64Array, p: Vector2) -> float:
	return c[0] + c[1] * p.x + c[2] * p.y + c[3] * p.x * p.x + c[4] * p.x * p.y + c[5] * p.y * p.y


## Как щётка лежит на гнутом стекле при разных углах: глубина у оси и наклон вдоль щётки; прогиб щётки делится поровну между зазором и прижимом
static func _ride(c: PackedFloat64Array, p: Vector2, r0: float, r1: float, a0: float, a1: float) -> PackedVector2Array:
	var T: PackedVector2Array = PackedVector2Array()
	for s: int in 17:
		var a: float = lerpf(a0, a1, s / 16.0)
		var D: PackedFloat64Array = PackedFloat64Array()
		var sd: float = 0.0
		var sr: float = 0.0
		for i: int in 9:
			var r: float = lerpf(r0, r1, i / 8.0)
			D.append(_bowd(c, p + Vector2(cos(a), sin(a)) * r))
			sd += D[i] / 9.0
			sr += r / 9.0
		var u: float = 0.0
		var w: float = 0.0
		for i: int in 9:
			var r: float = lerpf(r0, r1, i / 8.0) - sr
			u += r * (D[i] - sd)
			w += r * r
		var k1: float = u / w
		var over: float = 0.0
		for i: int in 9:
			over = maxf(over, sd + k1 * (lerpf(r0, r1, i / 8.0) - sr) - D[i])
		T.append(Vector2(sd - k1 * sr - over * 0.5, k1))
	return T


## Щётка с рычагом; ось — в нуле, щётка вдоль +X, стекло — плоскость z = 0
static func _arm(r0: float, r1: float) -> Node3D:
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = WiperModel.blade(r0, r1)
	mi.name = "wiper"
	mi.visibility_range_end = 130.0
	return mi


## Двигатель работает, человек за рулём
func _engine() -> bool:
	if host is WheeledVehicle:
		var w: WheeledVehicle = host
		return w.engine_on and not (w.parked and absf(w.linear_velocity.dot(w.global_basis.z)) < 0.1)
	var s: String = str(host.get("status"))
	if host is Excavator:
		return s != "broken" and s != "off"
	return host.get("moving") == true or s == "work" or absf(float(host.get("v_cur") if host.get("v_cur") != null else 0.0)) > 0.1


func _process(dt: float) -> void:
	step(dt)


## Перед снимком: мир замер, но погода и двигатели уже другие
static func settle() -> void:
	for w: Wipers in all:
		if is_instance_valid(w) and w.is_inside_tree():
			if not w._engine() or WeatherFront.me == null or maxf(WeatherFront.me.rain, WeatherFront.me.snow * 1.5) <= 0.05 + (w.k - 0.93) * 2.0:
				w.t = 0.0                  # сухо: давно в покое. При остановленном мире щётка «дожидалась» места покоя вечно и торчала посреди стекла (IMG_2842)
				w.on = false
				w._rest = true
				w.pose(0.0)
				continue
			w.step(0.0)
			if w.on:                       # щётки уже давно ходят: у каждой машины — своя точка хода, не у места покоя
				w.t = w.tc * (0.20 + 0.22 * fposmod(w.k * 37.0, 1.0))
				w.step(0.0)


func step(dt: float) -> void:
	if WeatherFront.me == null or host == null or not is_instance_valid(host):
		return
	var mm: float = maxf(WeatherFront.me.rain, WeatherFront.me.snow * 1.5)
	var run: bool = _engine()
	var want: bool = run and mm > 0.05 + (k - 0.93) * 2.0      # один водитель включает раньше, другой позже
	var c: float = (0.92 if mm > 8.0 else 1.33) * k
	var p: float = c if mm > 2.0 else lerpf(7.0, 2.2, clampf(mm / 2.0, 0.0, 1.0))
	if not is_equal_approx(c, tc) or not is_equal_approx(p, tp):
		t = t / tc * c if t < tc else minf(t, p - 0.001)
		tc = c
		tp = p
	if want or t < tc and t > 0.0 and on:                  # выключили — щётка доходит до места покоя
		t += dt
		if t >= (tp if want else tc):
			t = fmod(t, tp) if want else 0.0
		on = want or t > 0.0
	else:
		on = false
		t = t if want else (0.0 if dt > 0.0 or not run else t)
	if not on and _rest:                                    # стоит в покое: кадр не тратим
		return
	_rest = not on
	pose(0.5 - 0.5 * cos(TAU * t / tc) if on and t < tc else 0.0)


## u — доля хода от покоя до дальнего края
func pose(u: float) -> void:
	for e: Array in items:
		var a: float = lerpf(e[2], e[3], u)
		if e.size() > 5:                                    # пантограф
			for q: Array in e[0]:
				var b: float = a if float(q[4]) > 0.0 else PI - a
				var tip: Vector3 = Vector3(cos(b), sin(b), 0.0) * float(e[5])
				(q[0] as Node3D).transform = (q[3] as Transform3D) * Transform3D(Basis(Vector3.BACK, b), Vector3.ZERO)
				(q[1] as Node3D).transform = (q[3] as Transform3D) * Transform3D(Basis(Vector3.BACK, b), Vector3((q[5] as Vector2).x, (q[5] as Vector2).y, 0.0))
				(q[2] as Node3D).transform = (q[3] as Transform3D) * Transform3D(Basis(Vector3.BACK, PI * 0.5), tip)
			for g: MeshInstance3D in e[1]:
				g.set_instance_shader_parameter("wz_t", Vector4(t, tc, tp, 1.0 if on else 0.0))
			continue
		for i: int in e[0].size():
			var X: Transform3D = (e[4][i] as Transform3D) * Transform3D(Basis(Vector3.BACK, a), Vector3.ZERO)
			if (e[0][i] as Node3D).has_meta("bow"):      # гнутое стекло: щётка идёт по нему, а не по общей плоскости
				var T: PackedVector2Array = (e[0][i] as Node3D).get_meta("bow")
				var j: int = mini(int(u * (T.size() - 1)), T.size() - 2)
				var v: Vector2 = T[j].lerp(T[j + 1], u * (T.size() - 1) - j)
				X = X.translated_local(Vector3(0, 0, -v.x)) * Transform3D(Basis(Vector3.UP, atan(v.y)), Vector3.ZERO)
			(e[0][i] as Node3D).transform = X
		for g: MeshInstance3D in e[1]:
			g.set_instance_shader_parameter("wz_t", Vector4(t, tc, tp, 1.0 if on else 0.0))
