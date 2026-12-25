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
	"paz": [[Vector3(-1.08, 1.22, 2.85), Vector3(1.08, 2.70, 3.38), Vector3(0, 0.26, 0.97), [2, 0.98, -0.52, -0.03, 0.18, 0.84, 7.0, 112.0]]],
	"hilux": [[Vector3(-0.80, 1.28, 0.28), Vector3(0.80, 1.82, 1.20), Vector3(0, 0.88, 0.47), [2, 0.56, -0.72, -0.03, 0.12, 0.60, 4.0, 98.0]]],
	"l200": [[Vector3(-0.78, 1.26, 0.30), Vector3(0.78, 1.80, 1.16), Vector3(0, 0.87, 0.50), [2, 0.56, -0.72, -0.03, 0.12, 0.58, 4.0, 98.0]]],
	"patriot": [[Vector3(-0.83, 1.33, 0.38), Vector3(0.83, 1.95, 0.94), Vector3(0, 0.66, 0.75), [2, 0.60, -0.70, -0.03, 0.12, 0.56, 4.0, 100.0]]],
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


func _put(mi: MeshInstance3D, f: Array, L: Array, idx: int) -> void:
	var n: Vector3 = f[1]
	var up: Vector3 = (Vector3.UP - n * n.y).normalized()
	var hw: float = f[2]
	var h: float = f[3]
	var r1: float = minf(L[5], h * 1.02)
	var p: Vector2 = Vector2(float(L[2]) * hw, float(L[3]) * h if absf(L[3]) > 0.5 else float(L[3]))
	var X: Transform3D = Transform3D(Basis(up.cross(n), up, n), f[0])
	var B: Array[Node3D] = []
	for i: int in int(L[0]):
		var a: Node3D = _arm(float(L[4]), r1)
		mi.add_child(a)
		a.transform = X.translated_local(Vector3(p.x + float(L[1]) * i, p.y, 0.0))
		var bs: MeshInstance3D = MeshInstance3D.new()
		bs.mesh = WiperModel.base(float(L[4]), r1)
		bs.name = "wiper_base"
		bs.visibility_range_end = 60.0
		mi.add_child(bs)
		bs.transform = a.transform if p.y < 0.3 else a.transform.rotated_local(Vector3.BACK, PI)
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
	var u: float = 0.5 - 0.5 * cos(TAU * t / tc) if on and t < tc else 0.0
	for e: Array in items:
		var a: float = lerpf(e[2], e[3], u)
		for i: int in e[0].size():
			(e[0][i] as Node3D).transform = (e[4][i] as Transform3D) * Transform3D(Basis(Vector3.BACK, a), Vector3.ZERO)
		for g: MeshInstance3D in e[1]:
			g.set_instance_shader_parameter("wz_t", Vector4(t, tc, tp, 1.0 if on else 0.0))
