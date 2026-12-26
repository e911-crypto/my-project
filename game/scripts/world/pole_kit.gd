class_name PoleKit
extends RefCounted
## Детали воздушных линий: стойки СВ, кронштейны, анкерные и подвесные зажимы, ленты со скрепами, скрутка СИП, вводные щитки.
## Модели — tools/town/pickup/poles.py (типовые узлы ВЛИ 0,4 кВ), здесь — материалы, бандажная лента по месту и сетки гнутых жил.
const DIR := "res://assets/models/props/poles/"
const WP := 0.0925
const WN := 0.085
static var _src: Dictionary = {}
static var _mt: Dictionary = {}

static func ready_() -> bool:
	if not _src.is_empty():
		return true
	if not ResourceLoader.exists(DIR + "poles.glb"):
		return false
	var r: Node = (load(DIR + "poles.glb") as PackedScene).instantiate()
	for q: MeshInstance3D in r.find_children("*", "MeshInstance3D", true, false):
		_src[str(q.name)] = q.mesh
		for i: int in q.mesh.get_surface_count():
			q.mesh.surface_set_material(i, mat(q.mesh.surface_get_material(i).resource_name))
	r.free()
	return true

static func mesh(n: String) -> Mesh:
	return _src.get(n)

static func mat(n: String) -> Material:
	if _mt.has(n):
		return _mt[n]
	var m: Material
	match n:
		"conc", "bit":
			var s: ShaderMaterial = ShaderMaterial.new()
			s.shader = load("res://shaders/pole.gdshader")
			s.set_shader_parameter("t_d", load(DIR + "conc_d.jpg"))
			s.set_shader_parameter("t_n", load(DIR + "conc_n.jpg"))
			s.set_shader_parameter("t_r", load(DIR + "conc_r.jpg"))
			s.set_shader_parameter("bitumen", 1.0 if n == "bit" else 0.0)
			m = s
		"steel":
			m = CarLook.metal(Color(0.40, 0.41, 0.42), 0.38, 0.20)
		"zinc":
			m = CarLook.metal(Color(0.42, 0.44, 0.45), 0.50, 0.30)
		"alu":
			m = CarLook.metal(Color(0.50, 0.51, 0.52), 0.48, 0.25)
		"sip", "plast":
			m = _p(Color(0.019, 0.019, 0.020), 0.46)
		"rub", "black":
			m = _p(Color(0.018, 0.018, 0.019), 0.72)
		"rust":
			m = _p(Color(0.115, 0.050, 0.025), 0.90)
		"porc":
			var g: StandardMaterial3D = _p(Color(0.105, 0.034, 0.014), 0.14)
			g.clearcoat_enabled = true
			g.clearcoat = 0.7
			g.clearcoat_roughness = 0.08
			m = g
		"glass":
			var g2: StandardMaterial3D = _p(Color(0.16, 0.34, 0.30, 0.80), 0.06)
			g2.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS
			g2.metallic_specular = 0.7
			m = g2
		"glass_":
			m = _p(Color(0.040, 0.050, 0.055), 0.08)
		"cab":
			m = _p(Color(0.50, 0.505, 0.49), 0.42)
		"marks":
			var t: StandardMaterial3D = _p(Color(1, 1, 1), 0.55)
			t.albedo_texture = load(DIR + "marks.png")
			t.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
			t.alpha_scissor_threshold = 0.5
			t.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
			m = t
		"stencil":
			var t2: StandardMaterial3D = _p(Color(1, 1, 1), 0.85)
			t2.albedo_texture = load(DIR + "marks.png")
			t2.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			t2.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
			m = t2
		_:
			m = _p(Color(0.2, 0.2, 0.2), 0.6)
	_mt[n] = m
	return m

static func _p(c: Color, rough: float) -> StandardMaterial3D:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = Color(c.linear_to_srgb(), c.a)
	m.roughness = rough
	return m

## Деталь на место; far — дальность показа
static func put(par: Node3D, n: String, x: Transform3D, far: float = 90.0) -> MeshInstance3D:
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.name = "pl_" + n
	mi.mesh = _src[n]
	mi.transform = x
	mi.visibility_range_end = far
	par.add_child(mi, true)
	return mi

## Полуразмер стойки вдоль своей оси z на глубине d от верха
static func half(d: float) -> float:
	return (0.165 + 0.01095 * d) * 0.5

## Контур стойки (x, z) на глубине d
static func section(d: float, off: float = 0.0) -> PackedVector2Array:
	var h: float = half(d) + off
	var o: PackedVector2Array = PackedVector2Array()
	for q: Array in [[WP + off, h, 0.014, 0.0], [-WP - off, h, 0.014, 90.0], [-WN - off, -h, 0.005, 180.0], [WN + off, -h, 0.005, 270.0]]:
		var c: Vector2 = Vector2(q[0] - signf(q[0]) * q[2], q[1] - signf(q[1]) * q[2])
		for i: int in 6:
			var a: float = deg_to_rad(q[3] + i * 18.0)
			o.append(c + Vector2(cos(a), sin(a)) * (q[2] as float))
	return o


## Сетка гнутых жил и лент одного узла: накапливает трубки, выдаёт ArrayMesh по материалам
class Rig:
	var V: Dictionary = {}
	var N: Dictionary = {}
	var I: Dictionary = {}

	func _slot(m: String) -> void:
		if not V.has(m):
			V[m] = PackedVector3Array()
			N[m] = PackedVector3Array()
			I[m] = PackedInt32Array()

	func tube(m: String, P: PackedVector3Array, r: float, n: int = 8, cap: bool = true) -> void:
		if P.size() < 2:
			return
		_slot(m)
		var v: PackedVector3Array = V[m]
		var nr: PackedVector3Array = N[m]
		var ix: PackedInt32Array = I[m]
		var b0: int = v.size()
		var u: Vector3 = Vector3.ZERO
		for i: int in P.size():
			var t: Vector3 = (P[mini(i + 1, P.size() - 1)] - P[maxi(i - 1, 0)]).normalized()
			if i == 0:
				u = t.cross(Vector3.UP if absf(t.y) < 0.9 else Vector3.RIGHT).normalized()
			else:
				u = (u - t * u.dot(t)).normalized()
			var w: Vector3 = t.cross(u)
			for k: int in n + 1:
				var a: float = TAU * k / n
				var q: Vector3 = u * cos(a) + w * sin(a)
				v.append(P[i] + q * r)
				nr.append(q)
		for i: int in P.size() - 1:
			for k: int in n:
				var a0: int = b0 + i * (n + 1) + k
				var a1: int = a0 + n + 1
				for e: int in [a0, a0 + 1, a1, a0 + 1, a1 + 1, a1]:
					ix.append(e)
		if cap:
			for e: int in 2:
				var c: int = v.size()
				var i: int = 0 if e == 0 else P.size() - 1
				var t: Vector3 = (P[0] - P[1]).normalized() if e == 0 else (P[i] - P[i - 1]).normalized()
				v.append(P[i])
				nr.append(t)
				for k: int in n + 1:
					v.append(v[b0 + i * (n + 1) + k])
					nr.append(t)
				for k: int in n:
					if e == 0:
						ix.append_array(PackedInt32Array([c, c + 2 + k, c + 1 + k]))
					else:
						ix.append_array(PackedInt32Array([c, c + 1 + k, c + 2 + k]))
		V[m] = v
		N[m] = nr
		I[m] = ix

	func quad(m: String, a: Vector3, b: Vector3, c: Vector3, d: Vector3, n: Vector3) -> void:
		_slot(m)
		var v: PackedVector3Array = V[m]
		var nr: PackedVector3Array = N[m]
		var ix: PackedInt32Array = I[m]
		var k: int = v.size()
		v.append_array(PackedVector3Array([a, b, c, d]))
		nr.append_array(PackedVector3Array([n, n, n, n]))
		var f: bool = (b - a).cross(c - a).dot(n) < 0.0      # лицевая сторона — по часовой стрелке
		ix.append_array(PackedInt32Array([k, k + 1, k + 2, k, k + 2, k + 3]) if f else PackedInt32Array([k, k + 2, k + 1, k, k + 3, k + 2]))
		V[m] = v
		N[m] = nr
		I[m] = ix

	## Лента F 20 вокруг контура (x, z) в осях x; y — середина ленты
	func strap(x: Transform3D, hull: PackedVector2Array, y: float, wd: float = 0.0202, th: float = 0.0008) -> void:
		var n: int = hull.size()
		for i: int in n:
			var p: Vector2 = hull[i]
			var q: Vector2 = hull[(i + 1) % n]
			if p.distance_to(q) < 1e-5:
				continue
			var e: Vector2 = (q - p).normalized()
			var o: Vector2 = Vector2(e.y, -e.x)
			if o.dot(p) < 0.0:
				o = -o
			var a: Vector3 = Vector3(p.x + o.x * th, y, p.y + o.y * th)
			var b: Vector3 = Vector3(q.x + o.x * th, y, q.y + o.y * th)
			var hv: Vector3 = Vector3(0, wd * 0.5, 0)
			var nn: Vector3 = Vector3(o.x, 0, o.y)
			quad("steel", x * (a - hv), x * (b - hv), x * (b + hv), x * (a + hv), x.basis * nn)
			quad("steel", x * (a + hv), x * (b + hv), x * (b + hv - nn * th), x * (a + hv - nn * th), x.basis * Vector3.UP)
			quad("steel", x * (a - hv), x * (b - hv), x * (b - hv - nn * th), x * (a - hv - nn * th), x.basis * Vector3.DOWN)

	func build(par: Node3D, far: float) -> void:
		if V.is_empty():
			return
		var ms: ArrayMesh = ArrayMesh.new()
		for m: String in V:
			var A: Array = []
			A.resize(Mesh.ARRAY_MAX)
			A[Mesh.ARRAY_VERTEX] = V[m]
			A[Mesh.ARRAY_NORMAL] = N[m]
			A[Mesh.ARRAY_INDEX] = I[m]
			ms.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A)
			ms.surface_set_material(ms.get_surface_count() - 1, PoleKit.mat(m))
		var mi: MeshInstance3D = MeshInstance3D.new()
		mi.name = "pl_wires"
		mi.mesh = ms
		mi.visibility_range_end = far
		par.add_child(mi, true)


## Гладкая линия через точки (центростремительный Кэтмулл — Ром), шаг st метров
static func curve(Q: Array, st: float = 0.012) -> PackedVector3Array:
	var o: PackedVector3Array = PackedVector3Array()
	var P: Array = [Q[0] * 2.0 - Q[1]] + Q + [Q[-1] * 2.0 - Q[-2]]
	for i: int in range(1, P.size() - 2):
		var p0: Vector3 = P[i - 1]
		var p1: Vector3 = P[i]
		var p2: Vector3 = P[i + 1]
		var p3: Vector3 = P[i + 2]
		var t1: float = maxf(sqrt(p0.distance_to(p1)), 1e-3)
		var t2: float = t1 + maxf(sqrt(p1.distance_to(p2)), 1e-3)
		var t3: float = t2 + maxf(sqrt(p2.distance_to(p3)), 1e-3)
		var n: int = maxi(1, int(ceilf(p1.distance_to(p2) / st)))
		for k: int in n:
			var t: float = lerpf(t1, t2, float(k) / n)
			var a1: Vector3 = p0 * ((t1 - t) / t1) + p1 * (t / t1)
			var a2: Vector3 = p1 * ((t2 - t) / (t2 - t1)) + p2 * ((t - t1) / (t2 - t1))
			var a3: Vector3 = p2 * ((t3 - t) / (t3 - t2)) + p3 * ((t - t2) / (t3 - t2))
			var b1: Vector3 = a1 * ((t2 - t) / t2) + a2 * (t / t2)
			var b2: Vector3 = a2 * ((t3 - t) / (t3 - t1)) + a3 * ((t - t1) / (t3 - t1))
			o.append(b1 * ((t2 - t) / (t2 - t1)) + b2 * ((t - t1) / (t2 - t1)))
	o.append(Q[-1])
	return o
