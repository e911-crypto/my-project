class_name TyreBeds
extends MachineKit
## Клумбы и оградка из списанных грузовых шин (идея 712): шина 14.00-20 лежит, верхняя боковина срезана, внутри земля и цветы;
## у площадки РМУ ряд шин вкопан на половину, чтобы техника не заезжала к лавке. Побелка каждую весну, к осени облезает.
const BEDS: Array = [[120.3, 88.9, 0.98], [118.7, 89.2, 0.86], [270.3, 231.7, 0.94], [277.9, 231.9, 0.98]]      # x, z, масштаб
const ROW: Array = [117.3, 126.2, 86.2, 1.27]                                                                # x0, x1, z, шаг
const SOIL: float = 0.300
const WR: float = 0.615

static func place(par: Node3D) -> void:
	var m: TyreBeds = TyreBeds.new()
	var root: Node3D = Node3D.new()
	root.name = "TyreBeds"
	par.add_child(root)
	m.M["rubber"] = _wash(Color(0.80, 0.80, 0.77), 0.365)
	m.M["soil"] = TownProps._p(Color(0.62, 0.50, 0.42), 0.97, 0.0, 0.0, "dirt", 1.1)
	m.F = Transform3D(Basis(Vector3.BACK, PI / 2.0), Vector3(0, 0.19, 0))
	m._tyre(true)
	m.F = Transform3D.IDENTITY
	m._soil()
	var bed: MeshInstance3D = m.k.build(null)
	m.k = Kit.new()
	m._tyre(false)
	var std: MeshInstance3D = m.k.build(null)
	for i: int in BEDS.size():
		var q: Array = BEDS[i]
		var n: MeshInstance3D = bed.duplicate()
		var s: float = q[2]
		n.transform = Transform3D(Basis(Vector3.UP, i * 1.7).scaled(Vector3(s, s, s)), Vector3(q[0], _g(q[0], q[1]) - 0.012, q[1]))
		n.visibility_range_end = 260.0
		root.add_child(n)
		_solid(root, n.position + Vector3(0, 0.19 * s, 0), WR * s, 0.38 * s, Vector3.ZERO)
	var x: float = ROW[0]
	var j: int = 0
	while x < float(ROW[1]):
		var n: MeshInstance3D = std.duplicate()
		var z: float = float(ROW[2]) + 0.05 * sin(j * 2.3)
		n.transform = Transform3D(Basis.from_euler(Vector3(j * 1.1, PI / 2.0 + 0.09 * sin(j * 1.9), 0.05 * sin(j * 3.1))), Vector3(x, _g(x, z) + 0.035 + 0.03 * sin(j * 5.0), z))
		n.visibility_range_end = 260.0
		if j % 2 == 1:
			n.material_override = m._second()
		root.add_child(n)
		_solid(root, n.position, WR, 0.36, Vector3(0, 0, PI / 2.0), n.rotation.y)
		x += float(ROW[3])
		j += 1
	bed.free()
	std.free()

var _blue: ShaderMaterial
func _second() -> ShaderMaterial:
	if _blue == null:
		_blue = _wash(Color(0.20, 0.36, 0.52), 0.385)
	return _blue

static func _g(x: float, z: float) -> float:
	return G.world.terrain.height_at(x, z) + TownGround.top(x, z) if G.world != null else 0.0

static func _wash(c: Color, peel: float) -> ShaderMaterial:
	var s: ShaderMaterial = TownProps._p(c, 0.86, 0.0, 0.75)
	s.set_shader_parameter("peel", peel)
	s.set_shader_parameter("under", Color(0.055, 0.054, 0.053))
	s.resource_name = "tyre_paint"
	return s

static func _solid(par: Node3D, p: Vector3, r: float, h: float, rot: Vector3, yaw: float = 0.0) -> void:
	var b: StaticBody3D = StaticBody3D.new()
	var c: CollisionShape3D = CollisionShape3D.new()
	var y: CylinderShape3D = CylinderShape3D.new()
	y.radius = r
	y.height = h
	c.shape = y
	c.rotation = rot
	b.position = p
	b.rotation.y = yaw
	b.add_child(c)
	par.add_child(b)

## Шина вдоль оси X, середина в нуле. cut — боковина со стороны +X срезана по r 0,50
func _tyre(cut: bool) -> void:
	var P: Array = [Vector2(0.262, 0.045), Vector2(0.30, 0.030), Vector2(0.38, 0.010), Vector2(0.455, 0.0), Vector2(0.520, 0.008), Vector2(0.560, 0.030), Vector2(0.582, 0.070), Vector2(0.590, 0.19), Vector2(0.582, 0.31), Vector2(0.560, 0.350)]
	if cut:
		P.append_array([Vector2(0.534, 0.366), Vector2(0.506, 0.374), Vector2(0.499, 0.372), Vector2(0.497, 0.366), Vector2(0.503, 0.360), Vector2(0.530, 0.351), Vector2(0.549, 0.330), Vector2(0.558, 0.29), Vector2(0.560, 0.22)])
	else:
		P.append_array([Vector2(0.520, 0.372), Vector2(0.455, 0.380), Vector2(0.38, 0.370), Vector2(0.30, 0.350), Vector2(0.262, 0.335), Vector2(0.256, 0.322), Vector2(0.268, 0.312), Vector2(0.38, 0.352), Vector2(0.50, 0.354), Vector2(0.548, 0.330), Vector2(0.562, 0.19), Vector2(0.548, 0.050), Vector2(0.50, 0.026), Vector2(0.38, 0.028), Vector2(0.268, 0.068), Vector2(0.256, 0.058), Vector2(0.262, 0.045)])
	turn("rubber", Vector3(-0.19, 0, 0), Vector3(0.19, 0, 0), P, 72)
	for i: int in 20:
		for sd: float in [-1.0, 1.0]:
			var a0: float = TAU * (i + (0.5 if sd > 0.0 else 0.0)) / 20.0
			var R: Array = []
			for q: Array in [[0.082, 0.0, WR, 0.050], [0.130, 0.030, WR, 0.054], [0.168, 0.045, 0.603, 0.056], [0.186, 0.050, 0.565, 0.052], [0.194, 0.050, 0.515, 0.040]]:
				var r: float = q[2]
				var tr: bool = r > 0.58
				var ri: float = 0.575 if tr else r - 0.030
				var x: float = sd * float(q[0])
				var xi: float = sd * (float(q[0]) if tr else float(q[0]) - 0.025)
				var h: float = float(q[3]) / r
				var c: float = a0 + float(q[1]) * 1.4
				R.append(PackedVector3Array([Vector3(xi, cos(c - h) * ri, sin(c - h) * ri), Vector3(x, cos(c - h * 0.86) * r, sin(c - h * 0.86) * r), Vector3(x, cos(c + h * 0.86) * r, sin(c + h * 0.86) * r), Vector3(xi, cos(c + h) * ri, sin(c + h) * ri)]))
			loft("rubber", R)
			var b0: float = TAU * (i + (0.25 if sd > 0.0 else 0.75)) / 20.0
			var Q: Array = []
			for r: float in [0.580, WR]:
				var o: PackedVector3Array = PackedVector3Array()
				for d: Vector2 in [Vector2(-0.034, 0.0), Vector2(-0.004, -0.044), Vector2(0.036, -0.010), Vector2(0.036, 0.024), Vector2(0.004, 0.046)]:
					var an: float = b0 + d.y * sd / r
					o.append(Vector3(sd * 0.040 + d.x * sd, cos(an) * r, sin(an) * r))
				Q.append(o)
			loft("rubber", Q)

## Земля: холмик с комками до самой резины
func _soil() -> void:
	var f: FastNoiseLite = FastNoiseLite.new()
	f.seed = 712
	f.frequency = 5.5
	f.fractal_octaves = 4
	var nr: int = 16
	var na: int = 56
	var V: PackedVector3Array = PackedVector3Array()
	var N: PackedVector3Array = PackedVector3Array()
	var U: PackedVector2Array = PackedVector2Array()
	var I: PackedInt32Array = PackedInt32Array()
	var hg: Callable = func(p: Vector2) -> float: return SOIL + 0.035 * (1.0 - p.length() / 0.56) + 0.026 * f.get_noise_2d(p.x, p.y) + 0.010 * f.get_noise_2d(p.x * 5.0 + 9.0, p.y * 5.0)
	for i: int in nr + 1:
		for j: int in na + 1:
			var a: float = TAU * j / na
			var p: Vector2 = Vector2(cos(a), sin(a)) * 0.561 * i / nr
			V.append(Vector3(p.x, hg.call(p), p.y))
			N.append(Vector3(hg.call(p - Vector2(0.01, 0)) - hg.call(p + Vector2(0.01, 0)), 0.02, hg.call(p - Vector2(0, 0.01)) - hg.call(p + Vector2(0, 0.01))).normalized())
			U.append(p)
	for i: int in nr:
		for j: int in na:
			var a: int = i * (na + 1) + j
			var b: int = a + na + 1
			I.append_array([a, b, a + 1, a + 1, b, b + 1])
	var A: Array = []
	A.resize(Mesh.ARRAY_MAX)
	A[Mesh.ARRAY_VERTEX] = V
	A[Mesh.ARRAY_NORMAL] = N
	A[Mesh.ARRAY_TEX_UV] = U
	A[Mesh.ARRAY_INDEX] = I
	add("soil", A, Transform3D.IDENTITY)
