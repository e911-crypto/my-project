class_name WiperModel
extends RefCounted
## Стеклоочиститель спецтехники по устройству настоящего: литая головка на шлицах с гайкой, шарнир на пальце, рычаг-жёлоб с открытой пружиной прижима,
## плоский поводок с заклёпками и крюком, переходник, главное коромысло с окнами, два малых коромысла и лапки, две стальные пластины и резиновая лента с тонкой кромкой,
## шланг омывателя на скобах с форсункой; на кузове — резиновая шайба и крышка привода.
## Ось — в нуле, щётка вдоль +X, стекло — плоскость z = 0, кромка резинки касается стекла. Размеры сечений — ОЦЕНКА по обычным щёткам 450–700 мм.

static var _mesh: Dictionary = {}
static var _mt: Dictionary = {}


static func mats() -> Dictionary:
	if _mt.is_empty():
		var nz: NoiseTexture2D = NoiseTexture2D.new()      # краска поводка местами вытерта и запылена
		nz.width = 256
		nz.height = 256
		nz.seamless = true
		var fn: FastNoiseLite = FastNoiseLite.new()
		fn.frequency = 0.035
		fn.fractal_octaves = 5
		nz.noise = fn
		var g: Gradient = Gradient.new()
		g.offsets = PackedFloat32Array([0.0, 0.40, 0.66, 0.78, 1.0])
		g.colors = PackedColorArray([Color(0.62, 0.62, 0.64), Color(0.80, 0.80, 0.80), Color(1.0, 0.99, 0.96), Color(1.7, 1.55, 1.35), Color(2.6, 2.2, 1.8)])
		nz.color_ramp = g
		_mt["paint"] = _m(Color(0.036, 0.037, 0.040), 0.42, 0.0, nz)
		_mt["steel"] = _m(Color(0.42, 0.42, 0.42), 0.34, 0.9, nz)
		_mt["rubber"] = _m(Color(0.018, 0.018, 0.019), 0.62, 0.0, null)
		_mt["plastic"] = _m(Color(0.028, 0.028, 0.030), 0.50, 0.0, null)
	return _mt


static func _m(c: Color, r: float, me: float, t: Texture2D) -> StandardMaterial3D:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = r
	m.metallic = me
	if t != null:
		m.albedo_texture = t
		m.uv1_triplanar = true
		m.uv1_scale = Vector3(5, 5, 5)
	return m


## Сечение prof (y — поперёк щётки, x — от стекла), протянутое по пути P; k(u) — масштаб сечения вдоль пути
static func sweep(P: Array, prof: PackedVector2Array, k: Callable = Callable()) -> Array:
	var V: PackedVector3Array = PackedVector3Array()
	var N: PackedVector3Array = PackedVector3Array()
	var U: PackedVector2Array = PackedVector2Array()
	var I: PackedInt32Array = PackedInt32Array()
	var n: int = P.size()
	var m: int = prof.size()
	var area: float = 0.0
	for j: int in m:
		area += prof[j].cross(prof[(j + 1) % m])
	var sg: float = signf(area)
	for j: int in m:                                       # каждая грань сечения — своя полоса: рёбра острые, вдоль пути гладко
		var a: Vector2 = prof[j]
		var b: Vector2 = prof[(j + 1) % m]
		var e: Vector2 = (b - a).normalized()
		var nr: Vector2 = Vector2(e.y, -e.x) * sg
		var o: int = V.size()
		for i: int in n:
			var t: Vector3 = ((P[mini(i + 1, n - 1)] as Vector3) - (P[maxi(i - 1, 0)] as Vector3)).normalized()
			var up: Vector3 = (Vector3.BACK - t * t.z).normalized() if absf(t.z) < 0.98 else (Vector3.LEFT * signf(t.z) - t * (Vector3.LEFT * signf(t.z)).dot(t)).normalized()
			var sd: Vector3 = up.cross(t)
			var s: float = float(k.call(float(i) / (n - 1))) if k.is_valid() else 1.0
			for q: Vector2 in [a, b]:
				V.append((P[i] as Vector3) + (up * q.x + sd * q.y) * s)
				N.append((up * nr.x + sd * nr.y).normalized())
				U.append(Vector2(float(i) / n, q.length()))
		for i: int in n - 1:
			var c: int = o + i * 2
			if sg < 0.0:
				I.append_array([c, c + 2, c + 1, c + 1, c + 2, c + 3])
			else:
				I.append_array([c, c + 1, c + 2, c + 1, c + 3, c + 2])
	var tri: PackedInt32Array = Geometry2D.triangulate_polygon(prof)
	for z: int in 2:                                       # торцы
		var i: int = 0 if z == 0 else n - 1
		var t: Vector3 = ((P[1] as Vector3) - (P[0] as Vector3)).normalized() if z == 0 else ((P[n - 1] as Vector3) - (P[n - 2] as Vector3)).normalized()
		var up: Vector3 = (Vector3.BACK - t * t.z).normalized() if absf(t.z) < 0.98 else (Vector3.LEFT * signf(t.z)).normalized()
		var sd: Vector3 = up.cross(t)
		var s: float = float(k.call(float(z))) if k.is_valid() else 1.0
		var o: int = V.size()
		for q: Vector2 in prof:
			V.append((P[i] as Vector3) + (up * q.x + sd * q.y) * s)
			N.append(-t if z == 0 else t)
			U.append(q)
		for h: int in range(0, tri.size(), 3):
			var A: Vector2 = prof[tri[h]]
			var ccw: bool = (prof[tri[h + 1]] - A).cross(prof[tri[h + 2]] - A) > 0.0
			var fl: bool = ccw != (z == 1)
			I.append_array([o + tri[h], o + tri[h + (2 if fl else 1)], o + tri[h + (1 if fl else 2)]])
	var arr: Array = []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = V
	arr[Mesh.ARRAY_NORMAL] = N
	arr[Mesh.ARRAY_TEX_UV] = U
	arr[Mesh.ARRAY_INDEX] = I
	return arr


## П-образный жёлоб: ширина w, высота h, толщина стали t; открыт к стеклу
static func channel(w: float, h: float, t: float) -> PackedVector2Array:
	var a: float = w * 0.5
	var c: float = minf(0.0022, h * 0.3)
	return PackedVector2Array([Vector2(0, -a), Vector2(h - c, -a), Vector2(h, -a + c), Vector2(h, a - c), Vector2(h - c, a), Vector2(0, a), Vector2(0, a - t), Vector2(h - t - c * 0.5, a - t), Vector2(h - t, a - t - c * 0.5), Vector2(h - t, -a + t + c * 0.5), Vector2(h - t - c * 0.5, -a + t), Vector2(0, -a + t)])


static func rect(w: float, h: float, c := 0.0006) -> PackedVector2Array:
	var a: float = w * 0.5
	var b: float = h * 0.5
	return PackedVector2Array([Vector2(-b, -a + c), Vector2(-b + c, -a), Vector2(b - c, -a), Vector2(b, -a + c), Vector2(b, a - c), Vector2(b - c, a), Vector2(-b + c, a), Vector2(-b, a - c)])


static func arch(x0: float, x1: float, z0: float, z1: float, n := 14) -> Array:
	var o: Array = []
	for i: int in n + 1:
		var u: float = float(i) / n
		o.append(Vector3(lerpf(x0, x1, u), 0.0, z0 + (z1 - z0) * (1.0 - pow(absf(2.0 * u - 1.0), 2.2))))
	return o


static func _box(k: Kit, m: Material, s: Vector3, p: Vector3, c := 0.0012) -> void:
	var P: Array = [p - Vector3(s.x * 0.5, 0, 0), p - Vector3(s.x * 0.5 - c, 0, 0), p + Vector3(s.x * 0.5 - c, 0, 0), p + Vector3(s.x * 0.5, 0, 0)]
	var kk: Callable = func(u: float) -> float: return 1.0 if u > 0.01 and u < 0.99 else 1.0 - 2.0 * c / maxf(s.y, s.z)
	k._append(m, sweep(P, rect(s.y, s.z, c), kk), Transform3D.IDENTITY)


static func _rod(k: Kit, m: Material, a: Vector3, b: Vector3, r: float, seg := 14) -> void:
	k._append(m, MachineKit.tube([a, b], r, seg), Transform3D.IDENTITY)


## Заклёпка или гайка: ось — d
static func _head(k: Kit, m: Material, p: Vector3, d: Vector3, r: float, h: float, seg := 12) -> void:
	k._append(m, MachineKit.tube([p, p + d * h * 0.55], r, seg), Transform3D.IDENTITY)
	k._append(m, MachineKit.tube([p + d * h * 0.5, p + d * h], r * 0.72, seg), Transform3D.IDENTITY)


## Подвижная часть. r0, r1 — радиусы начала и конца щётки, м; wash — форсунка на поводке
static func blade(r0: float, r1: float, wash := true, arm := true, link := Vector2.ZERO) -> ArrayMesh:
	var id: String = "%.2f|%.2f|%d%d|%.3f|%.3f" % [r0, r1, int(wash), int(arm), link.x, link.y]
	if _mesh.has(id):
		return _mesh[id]
	var M: Dictionary = mats()
	var k: Kit = Kit.new()
	var T: Transform3D = Transform3D.IDENTITY
	var L: float = r1 - r0
	var mid: float = (r0 + r1) * 0.5
	var q: float = clampf(L / 0.52, 0.80, 1.45)            # у длинных щёток сечения крупнее
	# --- резина: головка, шейка, клин и тонкая кромка, отогнутая ходом щётки
	var rub: PackedVector2Array = PackedVector2Array([Vector2(0.0, 0.0022), Vector2(0.0030, 0.0009), Vector2(0.0056, 0.0021), Vector2(0.0062, 0.0036), Vector2(0.0070, 0.0036), Vector2(0.0072, 0.0010), Vector2(0.0082, 0.0010), Vector2(0.0084, 0.0045), Vector2(0.0112, 0.0045), Vector2(0.0112, -0.0045), Vector2(0.0084, -0.0045), Vector2(0.0082, -0.0010), Vector2(0.0072, -0.0010), Vector2(0.0070, -0.0036), Vector2(0.0062, -0.0036), Vector2(0.0056, -0.0021), Vector2(0.0030, 0.0001), Vector2(0.0, 0.0014)])
	k._append(M.rubber, sweep([Vector3(r0, 0, 0), Vector3(mid, 0, 0), Vector3(r1, 0, 0)], rub), T)
	for s: float in [-1.0, 1.0]:                           # стальные пластины в пазах и концевые колпачки
		k._append(M.steel, sweep([Vector3(r0 + 0.004, s * 0.0030, 0.0102), Vector3(r1 - 0.004, s * 0.0030, 0.0102)], rect(0.0046, 0.0011, 0.0002)), T)
		_box(k, M.plastic, Vector3(0.012, 0.0118, 0.0062), Vector3(mid + s * (L * 0.5 - 0.004), 0, 0.0100))
	# --- лапки и малые коромысла
	var long: bool = L > 0.42
	var h1: float = L * (0.31 if long else 0.0)
	var claw: PackedFloat32Array = PackedFloat32Array()
	if long:
		for s: float in [-1.0, 1.0]:
			var c: float = mid + s * h1
			var w: float = L * 0.150
			k._append(M.paint, sweep(arch(c - w, c + w, 0.0125, 0.0190 + 0.002 * q), channel(0.0118, 0.0060, 0.0011), func(u: float) -> float: return 0.80 + 0.20 * sin(PI * u)), T)
			claw.append(c - w)
			claw.append(c + w)
			_rod(k, M.steel, Vector3(c, -0.0078, 0.0245), Vector3(c, 0.0078, 0.0245), 0.0021, 10)
			for y: float in [-1.0, 1.0]:
				_head(k, M.steel, Vector3(c, y * 0.0076, 0.0245), Vector3(0, y, 0), 0.0033, 0.0015)
		claw.append(mid - L * 0.05)
		claw.append(mid + L * 0.05)
	else:
		claw = PackedFloat32Array([mid - L * 0.34, mid + L * 0.34])
	for x: float in claw:
		_box(k, M.paint, Vector3(0.0085, 0.0132, 0.0022), Vector3(x, 0, 0.0128), 0.0006)
		for s: float in [-1.0, 1.0]:
			_box(k, M.paint, Vector3(0.0085, 0.0016, 0.0056), Vector3(x, s * 0.0058, 0.0103), 0.0004)
	# --- главное коромысло: две боковины и верх с окнами
	var x0: float = mid - (h1 if long else L * 0.34) - 0.010
	var x1: float = mid + (h1 if long else L * 0.34) + 0.010
	var zt: float = 0.0225 if long else 0.0135
	var zm: float = zt + 0.0125 * q
	var W: float = 0.0150 * q
	var ap: Array = arch(x0, x1, zt, zm, 40)
	var hh: float = 0.0098 * q
	for s: float in [-1.0, 1.0]:
		var pr: PackedVector2Array = PackedVector2Array([Vector2(-hh * 0.35, s * W * 0.5), Vector2(hh * 0.65, s * W * 0.5), Vector2(hh * 0.65, s * (W * 0.5 - 0.0014)), Vector2(-hh * 0.35, s * (W * 0.5 - 0.0014))])
		k._append(M.paint, sweep(ap, pr, func(u: float) -> float: return 0.74 + 0.26 * sin(PI * u)), T)
	var cut: Array = [[0, 5], [9, 11], [15, 25], [29, 31], [35, 40]]      # между этими участками верх вырублен: окна
	for c: Array in cut:
		k._append(M.paint, sweep(ap.slice(c[0], c[1] + 1), PackedVector2Array([Vector2(hh * 0.65 - 0.0014, -W * 0.46), Vector2(hh * 0.65, -W * 0.46), Vector2(hh * 0.65, W * 0.46), Vector2(hh * 0.65 - 0.0014, W * 0.46)])), T)
	# --- переходник, палец и крюк поводка
	var zp: float = zm + 0.0030 * q
	_box(k, M.plastic, Vector3(0.040 * q, W * 0.80, 0.0125 * q), Vector3(mid, 0, zp), 0.0018)
	_box(k, M.plastic, Vector3(0.012 * q, W * 0.62, 0.004), Vector3(mid - 0.010 * q, 0, zp + 0.0075 * q), 0.0008)      # защёлка
	_rod(k, M.steel, Vector3(mid, -W * 0.62, zp), Vector3(mid, W * 0.62, zp), 0.0028, 14)
	for y: float in [-1.0, 1.0]:
		_head(k, M.steel, Vector3(mid, y * W * 0.60, zp), Vector3(0, y, 0), 0.0046, 0.0020)
	if not arm:                                            # пантограф: щётку держит планка на пальцах двух рычагов
		_plate(k, M, link, zp, q)
		var hb: Node3D = Node3D.new()
		_mesh[id] = k.build(hb).mesh
		hb.free()
		return _mesh[id]
	var za: float = zp + 0.0105 * q                        # высота поводка над пальцем
	var hx: float = 0.060 * q                              # шарнир рычага
	var hz: float = 0.034 * q
	var xs: float = lerpf(hx, mid, 0.44)                   # конец жёлоба
	var zs: float = maxf(za + 0.006, hz + 0.012)
	var pd: Array = MachineKit.bend([Vector3(xs - 0.055 * q, 0, zs - 0.001), Vector3(xs + 0.01, 0, zs), Vector3(mid - 0.055 * q, 0, za + 0.004), Vector3(mid + 0.004 * q, 0, za)], 0.06, 8)
	for i: int in 9:                                       # крюк вокруг пальца
		var a: float = PI * i / 8.0
		pd.append(Vector3(mid + 0.006 * q + sin(a) * 0.0078 * q, 0, zp + 0.0030 * q + cos(a) * 0.0075 * q))
	pd.append(Vector3(mid - 0.012 * q, 0, zp - 0.0045 * q))
	k._append(M.paint, sweep(pd, rect(0.0090 * q, 0.0030 * q, 0.0006)), T)
	# --- рычаг: жёлоб сужается к поводку, заклёпки, пружина на двух крючках
	var ar: Array = MachineKit.bend([Vector3(hx - 0.010 * q, 0, hz - 0.002), Vector3(hx + 0.035 * q, 0, hz + 0.004), Vector3(xs, 0, zs - 0.0030)], 0.05, 8)
	k._append(M.paint, sweep(ar, channel(0.0215 * q, 0.0135 * q, 0.0016), func(u: float) -> float: return lerpf(1.06, 0.56, u)), T)
	for i: int in 2:
		_head(k, M.steel, Vector3(xs - (0.014 + 0.022 * i) * q, 0, zs + 0.0044 * q), Vector3.BACK, 0.0034, 0.0016)
	var sp: Array = []
	var a0: Vector3 = Vector3(0.030 * q, 0, hz - 0.006 * q)
	var a1: Vector3 = Vector3(lerpf(hx, xs, 0.62), 0, lerpf(hz, zs, 0.62) + 0.001)
	var turns: float = roundf(a0.distance_to(a1) * 0.80 / 0.0042)
	for i: int in int(turns) * 10 + 1:
		var u: float = i / (turns * 10.0)
		var p: Vector3 = a0.lerp(a1, 0.10 + 0.80 * u)
		sp.append(p + Vector3(0, cos(u * TAU * turns), sin(u * TAU * turns)) * 0.0046 * q)
	k._append(M.steel, MachineKit.tube(sp, 0.00095 * q, 5), T)
	_rod(k, M.steel, a0, a0.lerp(a1, 0.11), 0.0011 * q, 6)
	_rod(k, M.steel, a0.lerp(a1, 0.89), a1, 0.0011 * q, 6)
	_rod(k, M.steel, a1 - Vector3(0, 0.0085 * q, 0), a1 + Vector3(0, 0.0085 * q, 0), 0.0020, 8)
	# --- литая головка: гайка на шлицевом хвостовике, щёки шарнира, палец
	k._append(M.paint, sweep(MachineKit.bend([Vector3(-0.0165 * q, 0, 0.021 * q), Vector3(0.012 * q, 0, 0.022 * q), Vector3(0.036 * q, 0, hz - 0.005 * q), Vector3(hx + 0.006 * q, 0, hz - 0.003 * q)], 0.03, 5), rect(0.0150 * q, 0.0180 * q, 0.0032), func(u: float) -> float: return lerpf(1.25, 0.80, smoothstep(0.0, 0.8, u))), T)
	_rod(k, M.paint, Vector3(0, 0, 0.008 * q), Vector3(0, 0, 0.036 * q), 0.0165 * q, 28)
	_rod(k, M.steel, Vector3(0, 0, 0.036 * q), Vector3(0, 0, 0.0375 * q), 0.0118 * q, 24)
	_rod(k, M.steel, Vector3(0, 0, 0.0375 * q), Vector3(0, 0, 0.0445 * q), 0.0082 * q, 6)
	_rod(k, M.steel, Vector3(0, 0, 0.0445 * q), Vector3(0, 0, 0.0485 * q), 0.0040 * q, 12)
	_rod(k, M.steel, Vector3(hx, -0.0135 * q, hz), Vector3(hx, 0.0135 * q, hz), 0.0036 * q, 14)
	for y: float in [-1.0, 1.0]:
		_head(k, M.steel, Vector3(hx, y * 0.0130 * q, hz), Vector3(0, y, 0), 0.0060 * q, 0.0026 * q)
	if wash:                                               # омыватель: шланг вдоль рычага на скобах, форсунка у конца поводка
		var y: float = 0.0125 * q
		var hs: Array = [Vector3(0.004, y + 0.012, 0.006), Vector3(0.022 * q, y + 0.007, 0.030 * q)]
		for i: int in 5:
			var u: float = 0.15 + 0.85 * i / 4.0
			var c: Vector3 = Vector3(hx, 0, hz + 0.004).lerp(Vector3(xs + (mid - xs) * 0.55, 0, za + 0.012), u)
			hs.append(c + Vector3(0, lerpf(y, 0.0085 * q, u), 0.002 * sin(i * 2.4)))
		k._append(M.rubber, MachineKit.tube(MachineKit.bend(hs, 0.03, 6), 0.0030, 10), T)
		for i: int in [2, 4, 6]:
			var c: Vector3 = hs[i]
			_box(k, M.plastic, Vector3(0.006, 0.0165 * q, 0.0105 * q), Vector3(c.x, c.y * 0.35, c.z - 0.001), 0.0014)
		var e: Vector3 = hs[6]
		_box(k, M.plastic, Vector3(0.020, 0.013, 0.011), e + Vector3(0.010, -0.002, -0.001), 0.0022)
		_rod(k, M.steel, e + Vector3(0.013, -0.001, -0.006), e + Vector3(0.013, -0.001, -0.0085), 0.0018, 10)
	var hold: Node3D = Node3D.new()
	_mesh[id] = k.build(hold).mesh
	hold.free()
	return _mesh[id]


## Планка пантографа: стальная полоса с закруглёнными концами, колодка под палец щётки, оси обоих рычагов с шайбами и стопорами
static func _plate(k: Kit, M: Dictionary, o: Vector2, zp: float, q: float) -> void:
	var z: float = zp + 0.0125 * q
	var d: Vector2 = o.normalized()
	var n: Vector2 = Vector2(-d.y, d.x)
	var P: PackedVector2Array = PackedVector2Array()
	var r: float = 0.0125
	for i: int in 13:
		var a: float = -PI * 0.5 + PI * i / 12.0
		P.append(o + d * cos(a) * r + n * sin(a) * r)
	for i: int in 13:
		var a: float = PI * 0.5 + PI * i / 12.0
		P.append(d * cos(a) * r + n * sin(a) * r)
	var Q: PackedVector2Array = PackedVector2Array()
	for e: Vector2 in P:
		Q.append(Vector2(e.x, e.y))
	var pr: PackedVector2Array = PackedVector2Array()      # сечение протяжки: x — вверх по касательной к щётке, y — поперёк
	for e: Vector2 in Q:
		pr.append(Vector2(-e.x, e.y))
	k._append(M.paint, sweep([Vector3(0, 0, z), Vector3(0, 0, z + 0.0035)], pr), Transform3D.IDENTITY)
	_box(k, M.paint, Vector3(0.030 * q, 0.0165 * q, 0.012 * q), Vector3(0, 0, z - 0.006 * q), 0.0020)
	for c: Vector2 in [Vector2.ZERO, o]:
		_rod(k, M.steel, Vector3(c.x, c.y, z - 0.002), Vector3(c.x, c.y, z + 0.0150), 0.0040, 14)
		_head(k, M.steel, Vector3(c.x, c.y, z + 0.0125), Vector3.BACK, 0.0075, 0.0048, 18)


static func tip_z(H: float) -> float:                      # высота планки над стеклом: сюда приходят оба рычага
	var q: float = clampf(H / 0.52, 0.80, 1.45)
	return 0.0225 + 0.0125 * q + 0.0030 * q + 0.0125 * q + 0.0070


## Ведущий рычаг пантографа: ось в нуле, вдоль +X, конец на пальце планки; литая головка на шлицах, шарнир с пружиной прижима, жёлоб, полоса, трубка омывателя
static func panto_arm(L: float, z1: float) -> ArrayMesh:
	var id: String = "pa|%.3f|%.4f" % [L, z1]
	if _mesh.has(id):
		return _mesh[id]
	var M: Dictionary = mats()
	var k: Kit = Kit.new()
	var T: Transform3D = Transform3D.IDENTITY
	var q: float = 1.30
	var hx: float = 0.072
	var hz: float = 0.040
	var xs: float = L * 0.52
	k._append(M.paint, sweep(MachineKit.bend([Vector3(-0.020, 0, 0.026), Vector3(0.014, 0, 0.027), Vector3(0.044, 0, hz - 0.006), Vector3(hx + 0.008, 0, hz - 0.004)], 0.03, 6), rect(0.0200, 0.0225, 0.0040), func(u: float) -> float: return lerpf(1.25, 0.80, smoothstep(0.0, 0.8, u))), T)
	_rod(k, M.paint, Vector3(0, 0, 0.006), Vector3(0, 0, 0.046), 0.0200, 32)
	_rod(k, M.steel, Vector3(0, 0, 0.046), Vector3(0, 0, 0.0480), 0.0145, 28)
	_rod(k, M.steel, Vector3(0, 0, 0.0480), Vector3(0, 0, 0.0560), 0.0100, 6)
	_rod(k, M.steel, Vector3(0, 0, 0.0560), Vector3(0, 0, 0.0610), 0.0050, 14)
	_rod(k, M.steel, Vector3(hx, -0.0170, hz), Vector3(hx, 0.0170, hz), 0.0046, 16)
	for y: float in [-1.0, 1.0]:
		_head(k, M.steel, Vector3(hx, y * 0.0165, hz), Vector3(0, y, 0), 0.0076, 0.0032)
	k._append(M.paint, sweep(MachineKit.bend([Vector3(hx - 0.013, 0, hz - 0.002), Vector3(hx + 0.050, 0, hz + 0.004), Vector3(xs, 0, z1 + 0.0005)], 0.06, 10), channel(0.0270, 0.0165, 0.0018), func(u: float) -> float: return lerpf(1.05, 0.58, u)), T)
	k._append(M.paint, sweep([Vector3(xs - 0.075, 0, z1 + 0.0040), Vector3(xs, 0, z1 + 0.0035), Vector3(L - 0.06, 0, z1), Vector3(L, 0, z1), Vector3(L + 0.011, 0, z1)], rect(0.0150, 0.0036, 0.0008)), T)
	k._append(M.paint, MachineKit.tube([Vector3(L, 0, z1 - 0.0024), Vector3(L, 0, z1 + 0.0034)], 0.0112, 22), T)
	for i: int in 3:
		_head(k, M.steel, Vector3(xs - 0.012 - 0.022 * i, 0, z1 + 0.0055), Vector3.BACK, 0.0036, 0.0018)
	var a0: Vector3 = Vector3(0.036, 0, hz - 0.008)
	var a1: Vector3 = Vector3(lerpf(hx, xs, 0.52), 0, lerpf(hz, z1, 0.52) + 0.001)
	var sp: Array = []
	var turns: float = roundf(a0.distance_to(a1) * 0.80 / 0.0052)
	for i: int in int(turns) * 12 + 1:
		var u: float = i / (turns * 12.0)
		sp.append(a0.lerp(a1, 0.10 + 0.80 * u) + Vector3(0, cos(u * TAU * turns), sin(u * TAU * turns)) * 0.0058)
	k._append(M.steel, MachineKit.tube(sp, 0.0012, 6), T)
	_rod(k, M.steel, a0, a0.lerp(a1, 0.11), 0.0014, 8)
	_rod(k, M.steel, a0.lerp(a1, 0.89), a1, 0.0014, 8)
	_rod(k, M.steel, a1 - Vector3(0, 0.0105, 0), a1 + Vector3(0, 0.0105, 0), 0.0026, 10)
	var hs: Array = [Vector3(0.004, 0.026, 0.004), Vector3(0.026, 0.022, 0.036)]      # шланг омывателя по рычагу на скобах, форсунка у планки
	for i: int in 6:
		var u: float = 0.12 + 0.86 * i / 5.0
		hs.append(Vector3(lerpf(hx, L - 0.05, u), lerpf(0.0165, 0.0095, u), lerpf(hz + 0.006, z1 + 0.004, minf(u * 1.6, 1.0)) + 0.0015 * sin(i * 2.4)))
	k._append(M.rubber, MachineKit.tube(MachineKit.bend(hs, 0.03, 6), 0.0032, 12), T)
	for i: int in [2, 3, 5, 6]:
		var c: Vector3 = hs[i]
		_box(k, M.plastic, Vector3(0.007, 0.0230 * lerpf(1.1, 0.75, float(i) / 6.0), 0.0100), Vector3(c.x, c.y * 0.35, c.z - 0.001), 0.0014)
	var e: Vector3 = hs[7]
	_box(k, M.plastic, Vector3(0.022, 0.014, 0.012), e + Vector3(0.010, -0.002, -0.001), 0.0024)
	_rod(k, M.steel, e + Vector3(0.013, -0.001, -0.006), e + Vector3(0.013, -0.001, -0.0090), 0.0019, 12)
	var hold: Node3D = Node3D.new()
	_mesh[id] = k.build(hold).mesh
	hold.free()
	return _mesh[id]


## Ведомый рычаг: пруток с расплющенными ушами, держит щётку в одном наклоне
static func panto_rod(L: float, z1: float) -> ArrayMesh:
	var id: String = "pr|%.3f|%.4f" % [L, z1]
	if _mesh.has(id):
		return _mesh[id]
	var M: Dictionary = mats()
	var k: Kit = Kit.new()
	var z0: float = 0.024
	k._append(M.paint, MachineKit.tube(MachineKit.bend([Vector3(0.020, 0, z0), Vector3(0.075, 0, z0 + 0.003), Vector3(L * 0.42, 0, z1 + 0.001), Vector3(L - 0.022, 0, z1)], 0.05, 8), 0.0042, 14), Transform3D.IDENTITY)
	for c: Array in [[0.0, z0, 0.026], [L, z1, -0.026]]:
		k._append(M.paint, sweep([Vector3(c[0], 0, c[1]), Vector3(float(c[0]) + float(c[2]), 0, c[1])] if float(c[2]) > 0.0 else [Vector3(float(c[0]) + float(c[2]), 0, c[1]), Vector3(c[0], 0, c[1])], rect(0.0130, 0.0036, 0.0010)), Transform3D.IDENTITY)
		k._append(M.paint, MachineKit.tube([Vector3(c[0], 0, float(c[1]) - 0.0026), Vector3(c[0], 0, float(c[1]) + 0.0032)], 0.0098, 20), Transform3D.IDENTITY)
	_rod(k, M.steel, Vector3(0, 0, 0.004), Vector3(0, 0, z0 + 0.010), 0.0050, 14)
	_rod(k, M.steel, Vector3(0, 0, z0 + 0.0040), Vector3(0, 0, z0 + 0.0100), 0.0085, 6)
	var hold: Node3D = Node3D.new()
	_mesh[id] = k.build(hold).mesh
	hold.free()
	return _mesh[id]


## Неподвижная часть на кузове: крышка привода, резиновая шайба, хвостовик оси, вывод шланга
static func base(r0: float, r1: float, flat: bool = false) -> ArrayMesh:      # flat — основание стоит на кромке гнутого стекла: ниже плоскости ничего нет, иначе колпачок вылезал в салон (IMG_2842)
	var q: float = clampf((r1 - r0) / 0.52, 0.80, 1.45)
	var id: String = "base%d|%.2f" % [int(flat), q]
	var zb: float = -0.002 if flat else -0.020
	if _mesh.has(id):
		return _mesh[id]
	var M: Dictionary = mats()
	var k: Kit = Kit.new()
	k.lathe(M.rubber, PackedVector2Array([Vector2(0.0, zb), Vector2(0.030, zb), Vector2(0.030, -0.001), Vector2(0.027, 0.002), Vector2(0.018, 0.0035), Vector2(0.0125, 0.007), Vector2(0.0, 0.007)]), Vector3.ZERO, 32, Vector3(0, -PI * 0.5, 0))
	_rod(k, M.steel, Vector3(0, 0, 0.004), Vector3(0, 0, 0.012 * q), 0.0075 * q, 18)
	k._append(M.rubber, MachineKit.tube(MachineKit.bend([Vector3(0.004, 0.044, 0.002 if flat else -0.015), Vector3(0.004, 0.040, 0.005), Vector3(0.004, 0.0245 * q, 0.006)], 0.01, 5), 0.0030, 10), Transform3D.IDENTITY)
	k.lathe(M.rubber, PackedVector2Array([Vector2(0.0, maxf(zb, -0.016)), Vector2(0.0085, maxf(zb, -0.016)), Vector2(0.0085, -0.0015), Vector2(0.0045, 0.002), Vector2(0.0, 0.002)]), Vector3(0.004, 0.044, 0.0), 18, Vector3(0, -PI * 0.5, 0))
	var hold: Node3D = Node3D.new()
	_mesh[id] = k.build(hold).mesh
	hold.free()
	return _mesh[id]
