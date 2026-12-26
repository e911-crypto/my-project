class_name WhipFlag
extends Node3D
## Флажок на высокой гибкой мачте (идеи 449 и 448): лёгкую машину видно водителю самосвала из-за вала и в слепой зоне. Прут стеклопластиковый, Ø 11 → 7 мм,
## длина 2,3 м от пружинного основания, флажок 0,40×0,30 м — ОЦЕНКА по каталогам сигнальных мачт. Изгиб — не нарисованная дуга, а расчёт упругого прута:
## три собственные формы (0,89, 5,4 и 15 Гц; tools_py/whip_modes.py) раскачиваются толчками кузова, наклоном и напором воздуха на каждый участок прута и на полотнище.
## Медленно ходит весь прут, по нему после кочки пробегает быстрая волна; длина прута при изгибе не меняется.
const LEN := 2.3
const N := 16                               # участков прута
const OM: Array[float] = [5.561, 34.154, 96.934]      # частоты форм, рад/с
const MM: Array[float] = [0.10995, 0.20958, 0.24158]  # модальные массы, кг
const ZE: Array[float] = [0.022, 0.016, 0.014]        # трение в стеклопластике; воздух гасит сверх этого сам
const PH: Array = [[0.0, 0.0166, 0.04, 0.0703, 0.1076, 0.1516, 0.2025, 0.2599, 0.3237, 0.3935, 0.4688, 0.5492, 0.634, 0.7225, 0.8136, 0.9064, 1.0],
	[0.0, -0.1184, -0.2746, -0.4557, -0.6469, -0.8319, -0.9938, -1.1155, -1.181, -1.1765, -1.0915, -0.9203, -0.6626, -0.3251, 0.0789, 0.5287, 1.0],
	[0.0, 0.2761, 0.6005, 0.8999, 1.1035, 1.154, 1.0184, 0.6965, 0.2259, -0.3198, -0.8394, -1.2206, -1.3611, -1.1917, -0.6964, 0.0755, 1.0]]
const SL: Array = [[0.0915, 0.1387, 0.1865, 0.2345, 0.2825, 0.3299, 0.3765, 0.4216, 0.4646, 0.5051, 0.5422, 0.5752, 0.6032, 0.6255, 0.641, 0.6493, 0.6515],
	[-0.6634, -0.9671, -1.188, -1.3123, -1.3283, -1.2279, -1.008, -0.6721, -0.231, 0.2962, 0.8817, 1.4894, 2.0762, 2.594, 2.9933, 3.2307, 3.3003],
	[1.5849, 2.1695, 2.2567, 1.8314, 0.9477, -0.2639, -1.6012, -2.8128, -3.634, -3.835, -3.2725, -1.9361, 0.025, 2.3047, 4.4849, 6.0704, 6.5967]]
const RHO := 1900.0
const R0 := 0.0056
const R1 := 0.0036
static var _mesh: ArrayMesh
var v: Node3D
var _m: ShaderMaterial
var q: PackedVector2Array = PackedVector2Array([Vector2.ZERO, Vector2.ZERO, Vector2.ZERO])      # отклонения по формам, м (оси машины x, z)
var _u: PackedVector2Array = PackedVector2Array([Vector2.ZERO, Vector2.ZERO, Vector2.ZERO])
var pt: PackedVector3Array = PackedVector3Array()      # точки прута
var _ms: PackedFloat64Array = PackedFloat64Array()     # масса участка у точки, кг
var _dr: PackedFloat64Array = PackedFloat64Array()     # лобовая площадь × сопротивление, м²
var _spring: Node3D
var _mi: MeshInstance3D
var _ph: float = 0.0
var _open: float = 0.0
var _fa: float = 0.0

## at — точка на борту кузова в осях par; k — набор деталей не нужен: крепление своё
static func fit(veh: Node3D, par: Node3D, at: Vector3) -> WhipFlag:
	var f: WhipFlag = WhipFlag.new()
	f.name = "WhipFlag"
	f.v = veh
	f.position = at
	par.add_child(f)
	CabMotion.of(par).add(f)
	return f

func _ready() -> void:
	var zn: Material = TownProps.mat("zinc")
	var st: Material = TownProps.mat("steel")
	var k: Kit = Kit.new()
	k.box(zn, Vector3(0.055, 0.005, 0.075), Vector3(0, 0.0025, 0))      # опорная пластина, болты, уголок к борту
	k.box(zn, Vector3(0.005, 0.045, 0.075), Vector3(-0.0275, -0.020, 0))
	for z: float in [-0.026, 0.026]:
		k.cyl(st, 0.0075, 0.0075, 0.005, Vector3(0, 0.0075, z), Vector3.ZERO, 6)
		k.cyl(st, 0.0035, 0.0035, 0.008, Vector3(0, 0.012, z), Vector3.ZERO, 8)
	k.cyl(st, 0.0125, 0.0125, 0.014, Vector3(0, 0.012, 0), Vector3.ZERO, 6)
	k.build(self)
	k = Kit.new()
	var L: Array = []      # пружина основания
	for i: int in 121:
		var a: float = TAU * 7.0 * i / 120.0
		L.append(Vector3(cos(a) * 0.0105, 0.052 * i / 120.0, sin(a) * 0.0105))
	k.tube(st, L, 0.0021, 7)
	k.cyl(zn, 0.0095, 0.0095, 0.030, Vector3(0, 0.065, 0), Vector3.ZERO, 16)
	_spring = Node3D.new()      # гнётся вместе с прутом
	_spring.position = Vector3(0, 0.019, 0)
	add_child(_spring)
	k.build(_spring)
	for i: int in N + 1:
		var r: float = lerpf(R0, R1, float(i) / N)
		var ds: float = LEN / N * (0.5 if i == 0 or i == N else 1.0)
		_ms.append(RHO * PI * r * r * ds + (0.045 / 3.0 if i >= N - 2 else 0.0) + (0.022 if i == N else 0.0))
		_dr.append(1.1 * 2.0 * r * ds)
		pt.append(Vector3(0, LEN * i / N, 0))
	if _mesh == null:
		_mesh = _build()
	_m = ShaderMaterial.new()
	_m.shader = load("res://shaders/whip_flag.gdshader")
	_m.set_shader_parameter("pt", pt)
	var mi: MeshInstance3D = MeshInstance3D.new()
	_mi = mi
	mi.name = "Whip"
	mi.mesh = _mesh
	mi.material_override = _m
	mi.position = Vector3(0, 0.085, 0)
	mi.custom_aabb = AABB(Vector3(-2.4, -0.6, -2.4), Vector3(4.8, LEN + 1.0, 4.8))
	mi.visibility_range_end = 400.0
	mi.set_meta("rt", false)
	add_child(mi)

static func _build() -> ArrayMesh:
	var P: PackedVector3Array = PackedVector3Array()
	var N: PackedVector3Array = PackedVector3Array()
	var U: PackedVector2Array = PackedVector2Array()
	var W: PackedVector2Array = PackedVector2Array()
	var I: PackedInt32Array = PackedInt32Array()
	const C: int = 10
	for i: int in 41:      # прут сужается к концу
		for j: int in C + 1:
			var n: Vector3 = Vector3(cos(TAU * j / C), 0, sin(TAU * j / C))
			P.append(n * lerpf(R0, R1, i / 40.0))
			N.append(n)
			U.append(Vector2(float(j) / C, i / 40.0))
			W.append(Vector2.ZERO)
	for i: int in 40:
		for j: int in C:
			var q: int = i * (C + 1) + j
			I.append_array([q, q + C + 1, q + C + 2, q, q + C + 2, q + 1])
	var o: int = P.size()
	for i: int in 9:      # огонёк на конце
		for j: int in C + 1:
			var h: float = PI * i / 8.0
			var n: Vector3 = Vector3(sin(h) * cos(TAU * j / C), -cos(h), sin(h) * sin(TAU * j / C))
			P.append(Vector3(n.x * 0.0085, 0.012 + n.y * 0.017, n.z * 0.0085))
			N.append(n)
			U.append(Vector2(0, 1.0))
			W.append(Vector2(0.5, 0))
	for i: int in 8:
		for j: int in C:
			var q: int = o + i * (C + 1) + j
			I.append_array([q, q + C + 1, q + C + 2, q, q + C + 2, q + 1])
	o = P.size()
	const X: int = 26
	const Y: int = 16
	for i: int in X + 1:
		for j: int in Y + 1:
			P.append(Vector3(0.4 * i / X, 2.0 + 0.3 * j / Y, 0))
			N.append(Vector3.BACK)
			U.append(Vector2(float(i) / X, float(j) / Y))
			W.append(Vector2(1, 0))
	for i: int in X:
		for j: int in Y:
			var q: int = o + i * (Y + 1) + j
			I.append_array([q, q + 1, q + Y + 2, q, q + Y + 2, q + Y + 1])
	var A: Array = []
	A.resize(Mesh.ARRAY_MAX)
	A[Mesh.ARRAY_VERTEX] = P
	A[Mesh.ARRAY_NORMAL] = N
	A[Mesh.ARRAY_TEX_UV] = U
	A[Mesh.ARRAY_TEX_UV2] = W
	A[Mesh.ARRAY_INDEX] = I
	var m: ArrayMesh = ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A)
	return m

func cab_rest(m: CabMotion) -> void:      # сразу в равновесие: вес на уклоне и ветер
	if G.world.env_ctrl == null:
		return
	for k: int in 3:
		_u[k] = Vector2.ZERO
	for it: int in 12:
		for k: int in 3:
			var f: Vector2 = _load(m, k)
			q[k] = q[k].lerp(f / (MM[k] * OM[k] * OM[k]), 0.4)
		_shape()
	_cloth(m, 1.0, true)

func cab_step(m: CabMotion, dt: float) -> void:
	if G.world.env_ctrl == null:
		return
	var cam: Camera3D = get_viewport().get_camera_3d()
	if not CabMotion.everywhere and (cam == null or cam.global_position.distance_squared_to(global_position) > 160000.0):
		return
	var n: int = clampi(ceili(dt / 0.0045), 1, 12)
	var h: float = dt / n
	for s: int in n:
		for k: int in 3:
			_u[k] += (_load(m, k) / MM[k] - q[k] * OM[k] * OM[k] - _u[k] * 2.0 * ZE[k] * OM[k]) * h
		for k: int in 3:
			q[k] += _u[k] * h
		_shape()
	_cloth(m, dt, false)

## Сила на форму k: на каждый участок прута — его вес и инерция, напор воздуха по его собственной скорости; на верхние — ещё полотнище
var _acc: PackedVector2Array = PackedVector2Array()
func _load(m: CabMotion, k: int) -> Vector2:
	if k == 0:      # один раз на шаг
		_acc.resize(N + 1)
		var gb: Basis = global_basis.orthonormalized()
		var air: Vector3 = gb.inverse() * ((G.world.env_ctrl.wind_now as Vector3) - m.vel)
		var wob: float = sin(_ph * TAU * 1.31) * 0.16 * _open      # хлопающее полотнище дёргает прут поперёк потока
		for i: int in N + 1:
			var y: float = LEN * i / N
			var at: Vector3 = position + Vector3(pt[i].x, 0.085 + pt[i].y, pt[i].z)
			var f: Vector3 = m.force_at(at)
			var r: Vector3 = at - m.position
			var w: Vector2 = Vector2(air.x, air.z) - Vector2((m.om.cross(r)).x, (m.om.cross(r)).z)
			for j: int in 3:
				w -= _u[j] * float(PH[j][i])
			var lean: float = 1.0 / (1.0 + Vector2(pt[i].x, pt[i].z).length_squared() / maxf(y * y, 0.01) * 1.6)      # лежащий по потоку прут ветер давит слабее
			var F: Vector2 = Vector2(f.x, f.z) * _ms[i] + w * w.length() * 0.6 * _dr[i] * lean
			if i >= N - 2:
				F += (w + w.orthogonal() * wob) * w.length() * 0.6 * (0.120 * 0.14 / 3.0) * (0.35 + 0.65 * _open) * lean
			_acc[i] = F
	var s: Vector2 = Vector2.ZERO
	for i: int in range(1, N + 1):
		s += _acc[i] * float(PH[k][i])
	return s

## Точки прута по наклонам: сумма форм даёт наклон каждого участка, участок длины не меняет
func _shape() -> void:
	var ds: float = LEN / N
	var p: Vector3 = Vector3.ZERO
	for i: int in N + 1:
		if i > 0:
			var g: Vector2 = Vector2.ZERO
			for k: int in 3:
				g += q[k] * (float(SL[k][i]) + float(SL[k][i - 1])) * 0.5
			var c: float = 1.0 / sqrt(1.0 + g.length_squared())
			p += Vector3(g.x * c, c, g.y * c) * ds
		pt[i] = p

func _cloth(m: CabMotion, dt: float, still: bool) -> void:
	var tip: Vector3 = Vector3.ZERO
	for k: int in 3:
		tip += Vector3(_u[k].x, 0, _u[k].y)
	var air: Vector3 = global_basis.orthonormalized().inverse() * ((G.world.env_ctrl.wind_now as Vector3) - m.vel) - tip
	var s: float = Vector2(air.x, air.z).length()
	_open = lerpf(_open, smoothstep(0.6, 6.0, s), 1.0 if still else 1.0 - exp(-dt * 3.0))
	if s > 0.3:
		_fa = lerp_angle(_fa, atan2(air.z, air.x), 1.0 if still else minf(1.0, dt * s))
	_ph = fposmod(_ph + dt * (0.5 + s * 0.45), 1000.0)
	# пружина основания берёт свою долю изгиба
	var g0: Vector2 = Vector2.ZERO
	for k: int in 3:
		g0 += q[k] * float(SL[k][0])
	var b: Basis = Basis(Vector3(g0.y, 0, -g0.x).normalized(), atan(g0.length()) * 0.75) if g0.length() > 1e-5 else Basis.IDENTITY
	_spring.basis = b
	_mi.position = _spring.position + b * Vector3(0, 0.066, 0)
	_m.set_shader_parameter("pt", pt)
	_m.set_shader_parameter("open", _open)
	_m.set_shader_parameter("fa", _fa)
	_m.set_shader_parameter("ph", _ph)
	_m.set_shader_parameter("lamp", 3.0 if v.get("engine_on") == true and G.world.env_ctrl.daylight < 0.4 else 0.0)
